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
FEs={}
for t,p in(('top','v72/Top_Shell_v72.stl'),('bot','v72/Bottom_Shell_v72.stl')):
    m,S,lo=fill(p,np.array([1.5,1.5,.675]));FEs[t]=FE(S,lo,np.array([1.5,1.5,.675]))
out={}
def rng(p,w):return float(np.ptp(flat(np.c_[p,p[:,0]],w)))
for nm,(a,b) in C_.items():
    res=[]
    for feet in(False,True):
        Q,uT,uB,fT,fB,err=close(a[:n],b,feet);gap=uT-uB[:nj]
        d=dict(screw=float(-Q[s].min()),screw_push=float(max(0,Q[s].max())),gap=float(gap[r].max()),final=rng(pt[r],uB[r]),err=float(err))
        if feet:d['foot_min_N']=float(Q[ft].min());d['foot_lift']=float(max(0,(uB[ft]).max()))
        else:
            for t,U,f in(('top',UT,fT),('bot',UB,fB)):
                fe=FEs[t];u=(f[:,None]*U).sum(0).astype(float);st=fe.stress(u);P=pt[:len(f)][np.abs(f)>1e-6];near=cKD(P).query(fe.cen[:,:2])[0]<7 if len(P) else np.zeros(len(st),bool)
                d['MPa_'+t]=float(np.sort(st[~near])[-5]);d['MPa_joint_'+t]=float(np.percentile(st[near],99.5)) if near.any() else 0.
        res.append(d)
    out[nm]=dict(start_top=rng(pt[r],a[r]),start_bot=rng(pt[r],b[r]),air=res[0],desk=res[1])
    e=out[nm];print(f"{nm:42s} start T {e['start_top']:.2f} B {e['start_bot']:.2f} | closed {res[0]['final']:.2f} gap {res[0]['gap']:.2f} screw pull {res[0]['screw']:.0f}/{res[0]['screw_push']:.0f} N  MPa T {res[0]['MPa_top']:.1f}({res[0]['MPa_joint_top']:.1f}) B {res[0]['MPa_bot']:.1f}({res[0]['MPa_joint_bot']:.1f}) | desk: shape {res[1]['final']:.2f} lightest foot {res[1]['foot_min_N']:.2f} N lift {res[1]['foot_lift']:.2f} err {res[0]['err']:.1e} {res[1]['err']:.1e}",flush=True)
json.dump(out,open('warp/close.json','w'),indent=1)
