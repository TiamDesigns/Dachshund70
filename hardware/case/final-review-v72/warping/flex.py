# flexibility of each free shell at joint contacts, screws and feet (vertical), plus side push. argv: tag stl part nparts
import sys;sys.path.insert(0,'warp');from base import *
tag,path,part,np_=sys.argv[1],sys.argv[2],int(sys.argv[3]),int(sys.argv[4]);h=np.array([1.5,1.5,.675]);m,S,lo=fill(path,h);fe=FE(S,lo,h);sv=Solver(fe);P=fe.P
SX=[-158.2,-50.1,58.0,166.1];SC=[(x,y) for y in(-66.01,68.04) for x in SX]
# joint contacts: a ring of points on the outer land
cx,cy=(P[:,0].min()+P[:,0].max())/2,(P[:,1].min()+P[:,1].max())/2
near=P[abs(P[:,2])<.7];xl,xh,yl,yh=near[:,0].min(),near[:,0].max(),near[:,1].min(),near[:,1].max()
RP=[(x,y) for y in(yl+3,yh-3) for x in np.linspace(xl+22,xh-22,17)]+[(x,y) for x in(xl+3,xh-3) for y in np.linspace(yl+25,yh-25,6)]
FT=[(x,y) for y in(-66.0,68.05) for x in(-104.1,3.9,112.0)]
def pick(p,z0,z1,r):
    d=np.hypot(P[:,0]-p[0],P[:,1]-p[1]);q=(d<r)&(P[:,2]>z0)&(P[:,2]<z1)
    return np.flatnonzero(q)
pts=[('s',p) for p in SC]+[('r',p) for p in RP]+([('f',p) for p in FT] if tag=='bot' else [])
sets=[]
for t,p in pts:
    r=5. if t=='s' else 4. if t=='r' else 7.
    if t=='f':
        a=pick(p,-99,99,r);zmin=P[a,2].min();a=a[P[a,2]<zmin+1.5]
    elif t=='s':
        a=pick(p,-4,1 if tag=='bot' else 3,r)
    else:a=pick(p,-1.4,1.4,r)
    sets.append(a)
if part==0:print(tag,'sizes',[len(a) for a in sets],'land',[round(float(v),1) for v in(xl,xh,yl,yh)],flush=True)
A=np.zeros((len(pts),0));I=list(range(part,len(pts),np_));out=[];F=[]
def avg(u):return np.array([u[3*a+2].mean() for a in sets])
for k in I:
    f=np.zeros(3*fe.nn);f[3*sets[k]+2]=1/len(sets[k]);u=sv(f);out.append(avg(u));F.append(u.astype('f4'))
z={}
if part==0:
    for v in('base',):
        r=np.load(f'warp/r_{tag}_{v}.npz');z={f'w{a}':avg(r[f'u{a}']) for a in range(3)};z['wn']=r['names'][:3]
    # side push in the middle of the long front wall against the two front corners
    a=pick((4,yl+3),-1.4,1.4,6);f=np.zeros(3*fe.nn);f[3*a+1]=.5/len(a);b=pick((4,yh-3),-1.4,1.4,6);f[3*b+1]=-.5/len(b);u=sv(f);z['side']=np.array([u[3*a+1].mean()-u[3*b+1].mean()])
np.savez(f'warp/fx_{tag}_{part}.npz',I=I,F=np.array(out),U=np.array(F),pts=np.array([p for _,p in pts]),kind=np.array([t for t,_ in pts]),P=P,**z);print(tag,part,'done',flush=True)
