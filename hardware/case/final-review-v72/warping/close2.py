import sys;sys.path.insert(0,'warp');from base import *
from scipy.optimize import lsq_linear
import json
from scipy.spatial import cKDTree as cKD
def ld(t,n):
    Z=[np.load(f'warp/fx_{t}_{k}.npz') for k in range(n)];N=len(Z[0]['pts']);F=np.zeros((N,N));U=np.zeros((N,Z[0]['U'].shape[1]),'f4')
    for z in Z:F[z['I']]=z['F'];U[z['I']]=z['U']
    print(t,'flexibility asymmetry %.3f'%(abs(F-F.T).max()/abs(F).max()));return (F+F.T)/2,U,Z[0]
FT,UT,ZT=ld('top',2);FB,UB,ZB=ld('bot',3);pt=ZB['pts'];kd=ZB['kind'];J=np.flatnonzero(kd!='f');s=np.flatnonzero(kd=='s');r=np.flatnonzero(kd=='r');ft=np.flatnonzero(kd=='f');nj=len(J)
print('front wall pushed in and out by 1 N: top %.4f bottom %.4f mm'%(abs(ZT['side'][0]),abs(ZB['side'][0])))
W=8.5;KF=60.   # N weight of the finished keyboard (estimate); N/mm per silicone foot (estimate)
n=len(pt);cx,cy=pt[J].mean(0)
def close(wT,wB,feet=True):
    """q: joint forces pushing the shells apart (screws: either sign, contacts >=0), then foot forces >=0"""
    ST=np.zeros((nj,n));ST[:,:nj]=np.eye(nj);SB=np.zeros((n,n));SB[:nj,:nj]=-np.eye(nj);SB[nj:,nj:]=np.eye(n-nj)
    C=ST.T@FT@ST+SB.T@FB@SB;C[nj:,nj:]+=np.eye(n-nj)/KF
    lb=np.where(kd=='s',W/8*0,0.);fg=np.zeros(n);fg[s]=-W/8   # weight on the bottom shell at the screws
    g=np.r_[wT[:nj]-wB[:nj],wB[nj:]]+SB.T@FB@fg
    RT=np.c_[np.ones(nj),pt[J]-[cx,cy]];RB=np.c_[np.ones(n),pt-[cx,cy]]
    A=np.r_[RT.T@ST/[[1],[100],[100]],RB.T@SB/[[1],[100],[100]]];b=np.r_[np.zeros(3),-(RB.T@fg)/[1,100,100]]
    if not feet:   # in the air: no feet, no weight
        k=nj;C=C[:k,:k];g=(np.r_[wT[:nj]-wB[:nj]]);A=A[:,:k];b=b*0
    m=len(C);L=np.linalg.cholesky((C+C.T)/2+1e-9*np.eye(m));rho=3e2;M=np.r_[L.T,np.sqrt(rho)*A];y=np.r_[-np.linalg.solve(L,g),np.sqrt(rho)*b]
    lo=np.where(kd[:m]=='s',-np.inf,0.);q=lsq_linear(M,y,bounds=(lo,np.full(m,np.inf)),method='bvls',tol=1e-12,max_iter=3000).x
    mu=rho*(A@q-b);Q=np.zeros(n);Q[:m]=q;sc=np.array([1,.01,.01]);rT,rB=mu[:3]*sc,mu[3:]*sc
    uT=wT[:nj]+FT@(ST@Q)+RT@rT;fB=SB@Q+(fg if feet else 0);uB=wB+FB@fB+RB@rB
    return Q,uT,uB,ST@Q,fB,abs(A@q-b).max()
X=(pt[:,0]-9.45)/182;Y=(pt[:,1]-1.3)/78
bow=X**2;bowy=Y**2;tw=X*Y/2      # height range 1 mm corner to corner / edge to middle
sim={}
for t,z in(('T',ZT),('B',ZB)):
    for i,nm in enumerate(('above','below','skin')):sim[t+nm]=z[f'w{i}']
pad=lambda w:np.r_[w,np.zeros(n-len(w))] if len(w)<n else w
Zr=np.zeros(n);C_={'top bowed 1 mm':(bow,Zr),'bottom bowed 1 mm':(Zr,bow),'both bowed 1 mm, same way':(bow,bow),'both bowed 1 mm, opposite ways':(bow,-bow),'top twisted 1 mm':(tw,Zr),'bottom twisted 1 mm':(Zr,tw),'both twisted 1 mm, same way':(tw,tw),'both twisted 1 mm, opposite ways':(tw,-tw),
 'simulated, skin 0.1 %, lit from outside':(pad(sim['Tabove']),sim['Bbelow']),'simulated, skin 0.1 %, lit from inside':(pad(sim['Tbelow']),sim['Babove']),'simulated, skin 0.1 %, all round':(pad(sim['Tskin']),sim['Bskin'])}

rng=lambda p,w:float(np.ptp(flat(np.c_[p,p[:,0]],w)))
corner=[ft[0],ft[2],ft[3],ft[5]]
def show(nm,a,b):
    air=close(a[:n],b,False);dk=close(a[:n],b,True);Q,uT,uB=dk[:3];Q0,uT0,uB0=air[:3]
    print(f"{nm:46s} closed in the air {rng(pt[r],uB0[r]):.2f} joint gap {(uT0-uB0[:nj])[r].max():.2f} screw {-Q0[s].min():.0f} N | on the desk: feet N {np.round(Q[ft],1).tolist()} feet off the desk mm {np.round(np.maximum(uB[ft],0),2).tolist()}",flush=True)
    return dict(joint_gap=float((uT0-uB0[:nj])[r].max()),screw=float(-Q0[s].min()),shape_air=rng(pt[r],uB0[r]),feet_N=Q[ft].round(2).tolist(),feet_lift=np.maximum(uB[ft],0).round(3).tolist())
O={}
for A_ in(1,2,3,4):
    for nm,a,b in(('ends up, both',bow,bow),('ends down, both',-bow,-bow),('opposite: ends up top, down bottom',bow,-bow),('opposite: ends down top, up bottom',-bow,bow),('twist, both the same',tw,tw),('twist, opposite',tw,-tw),('only bottom: ends up',Zr,bow),('only bottom: twist',Zr,tw)):
        k=f'{A_} mm {nm}';O[k]=show(k,a*A_,b*A_)
json.dump(O,open('warp/close2.json','w'),indent=1)
# in-plane: how the key opening and the joint walls move sideways, per 0.1 %
for t,z,files in(('top',ZT,('r_top_base','r_top_baseL')),('bot',ZB,('r_bot_base','r_bot_baseL'))):
    for fl_ in files:
        q=np.load(f'warp/{fl_}.npz');P=q['P']
        for k,nm in enumerate(q['names']):
            u=q[f'u{k}'].reshape(-1,3);m=abs(P[:,2])<1.5
            f_=lambda x,y0,y1:u[m&(abs(P[:,0]-x)<8)&(P[:,1]>y0)&(P[:,1]<y1),1].mean()
            w=[f_(x,68,80)-f_(x,-77,-66) for x in(-140,9,158)];print(t,nm,'width change mm at left, middle, right',np.round(w,3),'middle pinched by %.3f'%((w[0]+w[2])/2-w[1]))
            if t=='bot':
                w=flat(P,u[:,2]);fz=[w[(abs(P[:,0]-9)<10)&(abs(P[:,1]-y)<6)&(P[:,2]<-6 if y<0 else P[:,2]<-9)].mean() for y in(0,)];rm=[w[m&(abs(P[:,0]-9)<10)&(abs(P[:,1])>66)].mean()];print('   floor centre above the front and back rims at mid length: %.2f'%(fz[0]-rm[0]))
