# hex8 FE of the bottom shell on a voxel grid, incompatible modes, matrix-free assembly via scipy, PCG+AMG
import trimesh,numpy as np,scipy.sparse as sp,scipy.sparse.linalg as sl,time,json,sys
A='SC/'
E,nu=3200.,.35;h=np.array([1.3,1.3,.6])
O=np.array([0,0.00011097700597728632,9.670901459065533]);R=np.array([[1.,0,0],[0,0.9975640502598243,0.06975647374412532],[0,-0.06975647374412532,0.9975640502598243]])
m=trimesh.load(A+'v72/Top_Shell_v72.stl');m.vertices=(m.vertices-O)@R.T   # seam plane level
lo,hi=m.bounds;n=np.ceil((hi-lo)/h).astype(int);lo=(lo+hi)/2-n*h/2
gx=lo[0]+(np.arange(n[0])+.5)*h[0];gy=lo[1]+(np.arange(n[1])+.5)*h[1];gz=lo[2]+(np.arange(n[2])+.5)*h[2]
# parity fill by vertical rays, 2x2 per column to reduce aliasing
V=np.zeros(n,float)
for dx,dy in((-.25,-.25),(.25,-.25),(-.25,.25),(.25,.25)):
    X,Y=np.meshgrid(gx+dx*h[0]+1e-4,gy+dy*h[1]+1e-4,indexing='ij');o=np.c_[X.ravel(),Y.ravel(),np.full(X.size,lo[2]-5)]
    l,i,_=m.ray.intersects_location(o,np.tile([0,0,1.],(len(o),1)),multiple_hits=True)
    s=np.argsort(l[:,2]+i*1e4);i=i[s];z=l[s,2]
    st=np.searchsorted(i,np.arange(len(o)+1))
    for k in np.unique(i):
        q=z[st[k]:st[k+1]]
        if len(q)%2: continue
        a,b=divmod(k,n[1])
        for u,v in zip(q[::2],q[1::2]): V[a,b]+=np.clip((np.minimum(v,gz+h[2]/2)-np.maximum(u,gz-h[2]/2))/h[2],0,1)/4
S=V>=.5
from scipy import ndimage as nd
lab,c=nd.label(S);sz=nd.sum(S,lab,range(1,c+1));S=lab==1+int(np.argmax(sz));print('elements',S.sum(),'of comps',c,'vol',S.sum()*h.prod()/1e3,'mesh',m.volume/1e3)
# element matrix with 9 incompatible modes
D=np.zeros((6,6));l_=E*nu/((1+nu)*(1-2*nu));G=E/2/(1+nu);D[:3,:3]=l_;D[[0,1,2],[0,1,2]]+=2*G;D[[3,4,5],[3,4,5]]=G
X8=np.array([[-1,-1,-1],[1,-1,-1],[1,1,-1],[-1,1,-1],[-1,-1,1],[1,-1,1],[1,1,1],[-1,1,1]],float)
def Bm(g):
    B=np.zeros((6,len(g)*3))
    for a,(x,y,z) in enumerate(g): B[:,3*a:3*a+3]=[[x,0,0],[0,y,0],[0,0,z],[y,x,0],[0,z,y],[z,0,x]]
    return B
def grads(p):
    g=np.array([[X8[a,0]*(1+X8[a,1]*p[1])*(1+X8[a,2]*p[2]),X8[a,1]*(1+X8[a,0]*p[0])*(1+X8[a,2]*p[2]),X8[a,2]*(1+X8[a,0]*p[0])*(1+X8[a,1]*p[1])] for a in range(8)])/8*2/h
    i=np.diag(-2*np.array(p)*2/h);return Bm(g),Bm(i)
q=1/np.sqrt(3);Kuu=np.zeros((24,24));Kua=np.zeros((24,9));Kaa=np.zeros((9,9));w=h.prod()/8
for a in(-q,q):
    for b in(-q,q):
        for c_ in(-q,q):
            B,I=grads((a,b,c_));Kuu+=w*B.T@D@B;Kua+=w*B.T@D@I;Kaa+=w*I.T@D@I
T=-np.linalg.solve(Kaa,Kua.T);Ke=Kuu+Kua@T
e=np.argwhere(S);N=n+1;off=((X8+1)/2).astype(int)
nid=np.stack([(e[:,0]+o[0])*N[1]*N[2]+(e[:,1]+o[1])*N[2]+e[:,2]+o[2] for o in off],1)
un,inv=np.unique(nid,return_inverse=True);inv=inv.reshape(nid.shape);nn=len(un)
P=np.c_[un//(N[1]*N[2]),un//N[2]%N[1],un%N[2]]*h+lo
dof=(inv[:,:,None]*3+np.arange(3)).reshape(len(e),24)
K=sp.coo_matrix((np.tile(Ke.ravel(),len(e)),(np.repeat(dof,24,1).ravel(),np.tile(dof,(1,24)).ravel())),shape=(3*nn,3*nn)).tocsr();K=(K+K.T)/2
print('dof',3*nn)
import pyamg
z=np.zeros(nn);one=np.ones(nn)
def rbm():
    B=np.zeros((3*nn,6));c=P-P.mean(0)
    for k in range(3):B[k::3,k]=1
    B[0::3,3]=-c[:,1];B[1::3,3]=c[:,0];B[1::3,4]=-c[:,2];B[2::3,4]=c[:,1];B[0::3,5]=c[:,2];B[2::3,5]=-c[:,0];return B
def solve(fix,f):
    free=np.setdiff1d(np.arange(3*nn),fix);Kf=K[free][:,free].tobsr()if 0 else K[free][:,free]
    ml=pyamg.smoothed_aggregation_solver(Kf,B=rbm()[free],max_coarse=400,strength=('symmetric',{'theta':.0}));res=[]
    x,info=sl.cg(Kf,f[free],rtol=1e-6,maxiter=600,M=ml.aspreconditioner());u=np.zeros(3*nn);u[free]=x
    print('cg',info,'resid',np.linalg.norm(Kf@x-f[free])/np.linalg.norm(f[free]));return u
def stress(u):
    U=u[dof];best=np.zeros((len(e),));
    for p in((0,0,-1),(0,0,1),(0,0,0),(-.0,-1,0),(0,1,0),(-1,0,0),(1,0,0)):
        B,I=grads(p);s=(D@((B+I@T)@U.T)).T
        M=np.zeros((len(e),3,3));M[:,0,0],M[:,1,1],M[:,2,2]=s[:,0],s[:,1],s[:,2];M[:,0,1]=M[:,1,0]=s[:,3];M[:,1,2]=M[:,2,1]=s[:,4];M[:,0,2]=M[:,2,0]=s[:,5]
        best=np.maximum(best,np.linalg.eigvalsh(M)[:,2])
    return best
# exposed top/bottom node sets
def surf(mask2,side):
    r=[]
    for a,b in np.argwhere(mask2):
        k=np.flatnonzero(S[a,b])
        if len(k):
            kk=k[0] if side<0 else k[-1]+1
            for i in(0,1):
                for j in(0,1): r.append((a+i)*N[1]*N[2]+(b+j)*N[2]+kk)
    return np.searchsorted(un,np.array(r))
GX,GY=np.meshgrid(gx,gy,indexing='ij')
wy=lambda v:v
out={}
def run(name,fixn,loadn,F,fz=True):
    fix=np.r_[fixn*3+2]; a=fixn[np.argmin(P[fixn,0])];b=fixn[np.argmax(P[fixn,0])];fix=np.unique(np.r_[fix,a*3,a*3+1,b*3+1])
    f=np.zeros(3*nn);c=np.bincount(loadn,minlength=nn).astype(float);f[2::3]=F*c/c.sum()
    t=time.time();u=solve(fix,f);s=stress(u);cen=lo+(e+.5)*h
    near=np.zeros(len(e),bool)
    k=np.argsort(-s)[:6];print(name,'max |w| %.3f mm'%abs(u[2::3]).max(),'peak %.1f MPa'%s.max(),'p99.9 %.1f'%np.percentile(s,99.9),'at',cen[k].round(0).tolist(),'%.0fs'%(time.time()-t))
    np.savez_compressed('v72/fe_'+name+'.npz',s=s,c=cen,w=u[2::3],P=P);out[name]=dict(w=float(abs(u[2::3]).max()),peak=float(s.max()),p999=float(np.percentile(s,99.9)),at=cen[k[0]].round(1).tolist())

rim0=np.array([[S[a,b].any() and gz[np.flatnonzero(S[a,b])[0]]<1.0 for b in range(n[1])] for a in range(n[0])])
cs=[(u,v) for u in(-158.2,-50.1,58.,166.1) for v in(-66.,68.05)]
rim=rim0&np.any([np.hypot(GX-u,GY-v)<4.6 for u,v in cs],0);rn=np.unique(surf(rim,-1));print('held at the 8 screws only',rim.sum(),flush=True)
q=(GX>173.9)&(GX<176.7)&(abs(GY-50.05)<1.3)&S.any(2)
r=[]
for a,b in np.argwhere(q):
    k=np.flatnonzero(S[a,b]);k=k[gz[k]>12]
    if len(k):r+=[(a+i)*N[1]*N[2]+(b+j)*N[2]+k[0] for i in(0,1) for j in(0,1)]
run('pinup',rn,np.searchsorted(un,np.array(r)),30.)
