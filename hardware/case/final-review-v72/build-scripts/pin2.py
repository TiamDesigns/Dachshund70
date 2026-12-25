import sys;sys.path.insert(0,'v71');import numpy as np,trimesh,manifold3d as mf
import matplotlib;matplotlib.use('Agg');import matplotlib.pyplot as plt
O=np.array([0,0.00011097700597728632,9.670901459065533]);R=np.array([[1.,0,0],[0,0.9975640502598243,0.06975647374412532],[0,-0.06975647374412532,0.9975640502598243]])
def L(p):
    m=trimesh.load(p);return mf.Manifold(mf.Mesh(((m.vertices-O)@R.T).astype('f4'),m.faces.astype('u4')))
V=lambda v:[L(f'{v}/{n}_{v}.stl') for n in('Top_Shell','Bottom_Shell','Encoder_Knob')]
D={v:V(v) for v in('v71','v72')}
pin=lambda r=1.5:mf.Manifold.cylinder(6,r,r,180).rotate([0,90,0]).translate([170.69,50.05,12.709])
def free(M,p,d,mx=3):
    lo,hi=0,mx;d=np.array(d,float);hit=lambda k:max((p.translate((d*k).tolist())^m).volume() for m in M)>2e-3
    if hit(0):return -1
    if not hit(mx):return 99
    while hi-lo>.002:
        c=(lo+hi)/2
        if hit(c):hi=c
        else:lo=c
    return round(lo,3)
for v,(T,B,K) in D.items():
    p=pin();print(v,'pin overlap top,bottom,knob',[round((p^m).volume(),4) for m in(T,B,K)],'top/bottom',round((T^B).volume(),4),'knob/bottom',round((K^B).volume(),4))
    q=p.trim_by_plane([1,0,0],173.8)   # part outside the knob, against the case alone
    for n,d in(('up',(0,0,1)),('down',(0,0,-1)),('back',(0,1,0)),('front',(0,-1,0)),('out',(1,0,0))):print('  pin may move',n,free((T,B),q,d))
    print('  pin into the knob',free((K,),p,(-1,0,0)))
    # wrap: share of the pin's rim with shell within 0.35 mm at mid cradle
    a=np.linspace(0,2*np.pi,721)[:-1]
    from shapely.geometry import Polygon,Point;from shapely.ops import unary_union
    g=Polygon()
    for M in(T,B):
        X=M.transform(np.array([[0,1,0,0],[0,0,1,0],[1,0,0,0]],float))
        for s in X.slice(175.3).to_polygons():g=g.symmetric_difference(Polygon(s))
    w=[g.distance(Point(50.05+1.5*np.cos(t),12.709+1.5*np.sin(t))) for t in a];print('  rim within .1/.35 mm:',round(np.mean(np.array(w)<.1)*100),round(np.mean(np.array(w)<.35)*100),'% | clearances post to top shell',round(D[v][0].min_gap(D[v][1].trim_by_plane([0,0,1],9).trim_by_plane([-1,0,0],-179).trim_by_plane([1,0,0],173),3),3))
T,B,K=D['v72']
for dv in(-.25,-.2,0,.2,.25):
    for dh in(-.1,0,.1):
        k=0
        b=B.translate([0,dv,dh]);q=pin().trim_by_plane([1,0,0],173.8)
        lift=[l for l in np.arange(0,.4,.01) if (b^q.translate([0,0,l])).volume()<2e-3][:1];print('shift',dv,dh,'overlap with pin',round((b^q).volume(),3),'pushes pin up by',lift,'hits top',round((b.trim_by_plane([0,0,1],9).trim_by_plane([1,0,0],173)^T.trim_by_plane([1,0,0],160)).volume(),3))
f,A=plt.subplots(2,3,figsize=(27,18))
for r,v in enumerate(D):
    T,B,K=D[v]
    for a,(ax,c) in zip(A[r],((0,175.3),(0,176.3),(1,50.05))):
        for M,col in((B,'#c08030'),(T,'k'),(K,'#9080c0')):
            X=M.transform(np.array([[0,1,0,0],[0,0,1,0],[1,0,0,0]] if ax==0 else [[0,0,1,0],[1,0,0,0],[0,1,0,0]],float))
            for q in X.slice(c).to_polygons():
                q=np.vstack([q,q[:1]]);q=q[:,::-1] if ax else q;a.plot(q[:,0],q[:,1],color=col,lw=2)
        a.set_aspect('equal');a.set_title(f'{v} {"uvh"[ax]}={c}')
        if ax==0:a.set_xlim(43,57);a.set_ylim(6,18);a.add_patch(plt.Circle((50.05,12.709),1.5,fill=False,color='r'))
        else:a.set_xlim(168,182);a.set_ylim(6,18);a.add_patch(plt.Rectangle((170.69,11.209),6,3,fill=False,color='r'))
plt.tight_layout();plt.savefig('v72/pin2.png',dpi=45)
