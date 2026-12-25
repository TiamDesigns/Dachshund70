# warp per 0.1 % shrink for one shell. argv: name stl variant
import sys;sys.path.insert(0,'warp');from base import *
import json
tag,path,var=sys.argv[1:4];h=np.array([1.5,1.5,.675]);t0=time.time();SKIP=len(sys.argv)>4
if tag=='slab':
    S=np.ones((101,101,9),bool);lo=np.array([-75.75,-75.75,0.]);h=np.array([1.5,1.5,.7056]);vm=0
else:
    m,S,lo=fill(path,h);vm=m.volume/1e3
    gx,gy,gz=[lo[k]+(np.arange(S.shape[k])+.5)*h[k] for k in range(3)];GX,GY=np.meshgrid(gx,gy,indexing='ij')
    low=np.where(S.any(2),S.argmax(2),-1);v0=S.sum()
    if var=='bars':   # two break-out bars, 5 wide x 4 tall, over the key opening, level with the joint
        k0=int((0-lo[2])/h[2])
        for x in(-90,20):
            b=(abs(GX-x)<3)&(abs(GY)<66)&~S.any(2);S[b,k0:k0+6]=True
        b=(abs(GY+5)<3)&(GX>-150)&(GX<120)&~S[:,:,k0:k0+6].any(2);S[b,k0:k0+6]=True
    if var=='thick':  # one voxel (0.675 mm) more floor, on the inside
        for a,b in np.argwhere((abs(GX-9)<172)&(abs(GY)<60)&S.any(2)):
            k=low[a,b];c=S[a,b,k:]
            if c.argmin()<=4 and c.argmin()>0:S[a,b,k+c.argmin()]=True
    if var=='ribs':  # 1.5 wide x 2.7 tall ribs on the floor, 40 mm grid (would need the foam cut into squares)
        g=((abs((GX+180)%42-21)<.8)|(abs((GY+63)%42-21)<.8))&(abs(GX-9)<172)&(abs(GY)<62)
        for a,b in np.argwhere(g&S.any(2)):
            k=low[a,b];c=S[a,b,k:];q=c.argmin()
            if 0<q<=4:S[a,b,k+q:k+q+4]=True
fe=FE(S,lo,h);sv=Solver(fe);print(tag,var,'elements',len(fe.e),'cm3 %.1f mesh %.1f'%(len(fe.e)*h.prod()/1e3,vm),'%.0fs'%(time.time()-t0),flush=True)
d=1.0;EP=-1e-3
Sp=np.pad(S,1);dist=nd.distance_transform_edt(Sp,sampling=h)[1:-1,1:-1,1:-1]
i,j,k=fe.e.T;dskin=dist[i,j,k]-h[2]/2
top=S.shape[2]-1-S[:,:,::-1].argmax(2);bot=S.argmax(2)
E_={'light from above':EP*np.exp(-((top[i,j]-k)*h[2]+h[2]/2)/d),'light from below':EP*np.exp(-((k-bot[i,j])*h[2]+h[2]/2)/d),'skin shrinks more than core':EP*np.exp(-np.maximum(dskin,0)/d)}
out={}
rim=(abs(fe.P[:,2])<.5) if tag!='slab' else np.ones(fe.nn,bool)
if rim.sum()<200:rim=(abs(fe.P[:,2])<1.)
W={}
for n,e in E_.items():
    if SKIP:break
    u=sv(fe.load(e));w=flat(fe.P,u[2::3]);wr=flat(fe.P[rim],u[2::3][rim]);x,y=fe.P[rim,0],fe.P[rim,1]
    X=(x-x.mean())/np.ptp(x)*2;Y=(y-y.mean())/np.ptp(y)*2;A=np.c_[X**2,Y**2,X*Y,X,Y,np.ones(len(X))];c=np.linalg.lstsq(A,wr,rcond=None)[0]
    st=fe.stress(u,e);out[n]=dict(flat_all=float(np.ptp(w)),flat_rim=float(np.ptp(wr)),bow_x=float(c[0]),bow_y=float(c[1]),twist=float(2*c[2]),stress=float(np.percentile(st,99.9)));W[n]=u
    print(' ',n,{a:round(b,3) for a,b in out[n].items()},'%.0fs'%(time.time()-t0),flush=True)
if tag!='slab' and len(sys.argv)>4:
  for bn,ax in(('built on its long edge',1),('built flat, joint down',2)):
    if ax==2 and '2' not in sys.argv[4]:continue
    L=16 if ax==1 else 12;q=fe.cen[:,ax];q=-q if ax==2 and tag=='bot' else q;ed=np.linspace(q.min()-1e-6,q.max()+1e-6,L+1);lay=np.digitize(q,ed)-1
    base=np.unique(fe.con[lay==0]);U=np.zeros(3*fe.nn);res=np.zeros(3*fe.nn);D=np.zeros(3*fe.nn);D[(base[:,None]*3+np.arange(3)).ravel()]=1e5
    for l in range(L):
        el=np.flatnonzero(lay<=l);act=np.unique(fe.con[el]);el_new=lay==l
        # keep only pieces tied to the base; loose islands wait on soft supports
        dd=D.copy();dd[(act[:,None]*3+np.arange(3)).ravel()]+=1e-2;K=fe.K(el,dd);s2=Solver(fe,K,pin=False,active=act)
        du=s2(fe.load(np.where(el_new,EP,0.)),1e-5);U+=du;res+=dd*du
    u=sv(res)   # let go of the base: the held forces are released on the free body
    U+=u;w=flat(fe.P,U[2::3]);wr=flat(fe.P[rim],U[2::3][rim]);x,y=fe.P[rim,0],fe.P[rim,1]
    X=(x-x.mean())/np.ptp(x)*2;Y=(y-y.mean())/np.ptp(y)*2;c=np.linalg.lstsq(np.c_[X**2,Y**2,X*Y,X,Y,np.ones(len(X))],wr,rcond=None)[0]
    out[bn]=dict(flat_all=float(np.ptp(w)),flat_rim=float(np.ptp(wr)),bow_x=float(c[0]),bow_y=float(c[1]),twist=float(2*c[2]));W[bn]=U
    print(' ',bn,{a:round(b,3) for a,b in out[bn].items()},'%.0fs'%(time.time()-t0),flush=True)
json.dump(out,open(f'warp/r_{tag}_{var}{"L" if SKIP else ""}.json','w'),indent=1)
np.savez_compressed(f'warp/r_{tag}_{var}{"L" if SKIP else ""}.npz',P=fe.P,con=fe.con,rim=rim,**{'u'+str(a):b.astype('f4') for a,b in enumerate(W.values())},names=list(W))
