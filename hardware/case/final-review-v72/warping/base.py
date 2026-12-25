# shared voxel FE (hex8 + incompatible modes, same element as fescr.py, checked there) for warp work
import trimesh,numpy as np,scipy.sparse as sp,scipy.sparse.linalg as sl,time,sys
from scipy import ndimage as nd
import pyamg
O=np.array([0,0.00011097700597728632,9.670901459065533]);R=np.array([[1.,0,0],[0,0.9975640502598243,0.06975647374412532],[0,-0.06975647374412532,0.9975640502598243]])
X8=np.array([[-1,-1,-1],[1,-1,-1],[1,1,-1],[-1,1,-1],[-1,-1,1],[1,-1,1],[1,1,1],[-1,1,1]],float)
def fill(path,h,rotm=None):
    m=trimesh.load(path);m.vertices=(m.vertices-O)@R.T if rotm is None else m.vertices@rotm.T
    lo,hi=m.bounds;n=np.ceil((hi-lo)/h).astype(int);lo=(lo+hi)/2-n*h/2
    gx,gy,gz=[lo[k]+(np.arange(n[k])+.5)*h[k] for k in range(3)];V=np.zeros(n)
    for dx,dy in((-.25,-.25),(.25,-.25),(-.25,.25),(.25,.25)):
        X,Y=np.meshgrid(gx+dx*h[0]+1e-4,gy+dy*h[1]+1e-4,indexing='ij');o=np.c_[X.ravel(),Y.ravel(),np.full(X.size,lo[2]-5)]
        l,i,_=m.ray.intersects_location(o,np.tile([0,0,1.],(len(o),1)),multiple_hits=True)
        s=np.argsort(l[:,2]+i*1e4);i=i[s];z=l[s,2];st=np.searchsorted(i,np.arange(len(o)+1))
        for k in np.unique(i):
            q=z[st[k]:st[k+1]]
            if len(q)%2:continue
            a,b=divmod(k,n[1])
            for u,v in zip(q[::2],q[1::2]):V[a,b]+=np.clip((np.minimum(v,gz+h[2]/2)-np.maximum(u,gz-h[2]/2))/h[2],0,1)/4
    S=V>=.5;lab,c=nd.label(S);sz=nd.sum(S,lab,range(1,c+1));return m,lab==1+int(np.argmax(sz)),lo
class FE:
    def __init__(s,S,lo,h,E=2600.,nu=.35):
        s.S,s.lo,s.h=S,lo,h;D=np.zeros((6,6));l_=E*nu/((1+nu)*(1-2*nu));G=E/2/(1+nu);D[:3,:3]=l_;D[[0,1,2],[0,1,2]]+=2*G;D[[3,4,5],[3,4,5]]=G;s.D=D
        q=1/np.sqrt(3);uu=np.zeros((24,24));ua=np.zeros((24,9));aa=np.zeros((9,9));fe=np.zeros(24);w=h.prod()/8;iso=np.array([1,1,1,0,0,0.])
        for a in(-q,q):
            for b in(-q,q):
                for c in(-q,q):
                    B,I=s.gr((a,b,c));uu+=w*B.T@D@B;ua+=w*B.T@D@I;aa+=w*I.T@D@I;fe+=w*B.T@D@iso
        s.T=-np.linalg.solve(aa,ua.T);s.Ke=uu+ua@s.T;s.fe=fe   # nodal load of a unit isotropic eigenstrain (incompatible part is zero for constant strain)
        s.e=np.argwhere(S);N=np.array(S.shape)+1;off=((X8+1)/2).astype(int);s.N=N
        nid=np.stack([(s.e[:,0]+o[0])*N[1]*N[2]+(s.e[:,1]+o[1])*N[2]+s.e[:,2]+o[2] for o in off],1)
        s.un,inv=np.unique(nid,return_inverse=True);s.con=inv.reshape(nid.shape);s.nn=len(s.un)
        s.P=np.c_[s.un//(N[1]*N[2]),s.un//N[2]%N[1],s.un%N[2]]*h+lo;s.cen=lo+(s.e+.5)*h
        s.dof=(s.con[:,:,None]*3+np.arange(3)).reshape(len(s.e),24)
    def gr(s,p):
        h=s.h
        def Bm(g):
            B=np.zeros((6,len(g)*3))
            for a,(x,y,z) in enumerate(g):B[:,3*a:3*a+3]=[[x,0,0],[0,y,0],[0,0,z],[y,x,0],[0,z,y],[z,0,x]]
            return B
        g=np.array([[X8[a,0]*(1+X8[a,1]*p[1])*(1+X8[a,2]*p[2]),X8[a,1]*(1+X8[a,0]*p[0])*(1+X8[a,2]*p[2]),X8[a,2]*(1+X8[a,0]*p[0])*(1+X8[a,1]*p[1])] for a in range(8)])/8*2/h
        return Bm(g),Bm(np.diag(-2*np.array(p)*2/h))
    def K(s,el=None,diag=None):
        d=s.dof if el is None else s.dof[el];n=3*s.nn
        K=sp.coo_matrix((np.tile(s.Ke.ravel(),len(d)),(np.repeat(d,24,1).ravel(),np.tile(d,(1,24)).ravel())),shape=(n,n)).tocsr();K=(K+K.T)/2
        return K if diag is None else (K+sp.diags(diag)).tocsr()
    def rbm(s,P=None):
        P=s.P if P is None else P;n=len(P);B=np.zeros((3*n,6));c=P-P.mean(0)
        for k in range(3):B[k::3,k]=1
        B[0::3,3]=-c[:,1];B[1::3,3]=c[:,0];B[1::3,4]=-c[:,2];B[2::3,4]=c[:,1];B[0::3,5]=c[:,2];B[2::3,5]=-c[:,0];return B
    def load(s,eps):
        f=np.zeros(3*s.nn);np.add.at(f,s.dof.ravel(),(eps[:,None]*s.fe).ravel());return f
    def stress(s,u,eps=0.):
        U=u[s.dof];best=np.zeros(len(U))
        for p in((0,0,-1),(0,0,1),(0,-1,0),(0,1,0),(-1,0,0),(1,0,0)):
            B,I=s.gr(p);st=((B+I@s.T)@U.T).T-np.outer(np.broadcast_to(eps,len(U)),[1,1,1,0,0,0.]);t=st@s.D
            M=np.zeros((len(U),3,3));M[:,0,0],M[:,1,1],M[:,2,2]=t[:,0],t[:,1],t[:,2];M[:,0,1]=M[:,1,0]=t[:,3];M[:,1,2]=M[:,2,1]=t[:,4];M[:,0,2]=M[:,2,0]=t[:,5]
            best=np.maximum(best,np.linalg.eigvalsh(M)[:,2])
        return best
class Solver:
    """free body (pinned 3-2-1 at far nodes) or sprung K"""
    def __init__(s,fe,K=None,pin=True,active=None):
        s.fe=fe;n=3*fe.nn;K=fe.K() if K is None else K;P=fe.P;act=np.arange(fe.nn) if active is None else active;fix=[]
        if pin:
            Q=P[act];c=Q.mean(0);a=act[np.argmin(((Q-[Q[:,0].min(),c[1],c[2]])**2).sum(1))];b=act[np.argmax(((Q-P[a])**2).sum(1))]
            d=P[b]-P[a];k=act[np.argmax(np.linalg.norm(np.cross(Q-P[a],d),axis=1))]
            ax=np.argsort(-abs(d));nrm=np.cross(d,P[k]-P[a]);w=np.argmax(abs(nrm));fix=[3*a,3*a+1,3*a+2]+[3*b+i for i in range(3) if i!=ax[0]]+[3*k+w]
        dofs=(act[:,None]*3+np.arange(3)).ravel();s.free=np.setdiff1d(dofs,fix);s.K=K[s.free][:,s.free];B=fe.rbm()[s.free]
        s.ml=pyamg.smoothed_aggregation_solver(s.K,B=B,max_coarse=400,strength=('symmetric',{'theta':0.}));s.M=s.ml.aspreconditioner();s.n=n
    def __call__(s,f,tol=1e-6):
        x,i=sl.cg(s.K,f[s.free],rtol=tol,maxiter=800,M=s.M);u=np.zeros(s.n);u[s.free]=x;s.info=i;return u
def flat(P,w):
    A=np.c_[P[:,0],P[:,1],np.ones(len(P))];c=np.linalg.lstsq(A,w,rcond=None)[0];return w-A@c
