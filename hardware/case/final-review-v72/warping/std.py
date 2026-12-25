import sys;sys.path.insert(0,'warp');import trimesh,numpy as np
from scipy.spatial import cKDTree
O=np.array([0,0.00011097700597728632,9.670901459065533]);R=np.array([[1.,0,0],[0,0.9975640502598243,0.06975647374412532],[0,-0.06975647374412532,0.9975640502598243]])
M={}
for n in('Top_Shell','Bottom_Shell','Encoder_Knob'):
    m=trimesh.load(f'v72/{n}_v72.stl');m.vertices=(m.vertices-O)@R.T;M[n]=m
    p,f=trimesh.sample.sample_surface(m,150000,seed=1);nr=m.face_normals[f]
    l,i,t=m.ray.intersects_location(p-nr*1e-3,-nr,multiple_hits=False);d=np.full(len(p),np.nan);d[i]=np.linalg.norm(l-p[i],axis=1)
    par=np.zeros(len(p),bool);par[i]=(m.face_normals[t]*nr[i]).sum(1)<-.9
    q=par&np.isfinite(d);c=lambda a:100*(d[q]<a).sum()/len(p)
    print(n,'surface with a wall under 0.8/1.0/1.5/2.0 mm behind it: %.2f%% %.2f%% %.1f%% %.1f%%'%tuple(map(c,(.795,1,1.5,2))),'median wall %.2f'%np.median(d[q]))
    for a,b in((0,.795),(.795,1.0),(1.0,1.5)):
        w=q&(d>=a)&(d<b);T=cKDTree(p[w]);
        if w.sum()==0:continue
        from scipy import ndimage as nd
        H,ex,ey=np.histogram2d(p[w,0],p[w,1],bins=[np.arange(-180,200,10),np.arange(-85,90,10)]);k=np.argsort(-H.ravel())[:7]
        print('  %.1f-%.1f'%(a,b),'min %.2f'%d[w].min(),[(int(ex[z//H.shape[1]]+5),int(ey[z%H.shape[1]]+5),int(H.ravel()[z])) for z in k])
    if n=='Bottom_Shell':
        X,Y=np.meshgrid(np.arange(-160,176,8.),np.arange(-56,57,8.),indexing='ij');o=np.c_[X.ravel(),Y.ravel(),np.full(X.size,40.)]
        l,i,_=m.ray.intersects_location(o,np.tile([0,0,-1.],(len(o),1)),multiple_hits=True);T=np.full(len(o),np.nan)
        for k in range(len(o)):
            z=np.sort(l[i==k,2]);
            if len(z)==2:T[k]=z[1]-z[0]
        T=T.reshape(X.shape);print('  floor by y',[(int(y),round(float(np.nanmin(T[:,j])),2),round(float(np.nanmedian(T[:,j])),2)) for j,y in enumerate(Y[0])])
# side clearance tongue / groove
a,b=M['Top_Shell'],M['Bottom_Shell'];p,f=trimesh.sample.sample_surface(b,400000,seed=2);nr=b.face_normals[f];w=(abs(nr[:,2])<.3)&(p[:,2]>0.05)&(p[:,2]<2.2)
l,i,_=a.ray.intersects_location(p[w],nr[w],multiple_hits=False);d=np.linalg.norm(l-p[w][i],axis=1);print('side gap tongue-groove 1/5/50 pct',np.percentile(d[d<1.5],[1,5,50]).round(2))
# engraved icon: narrowest groove, via outward rays in the back wall
p,f=trimesh.sample.sample_surface(b,900000,seed=3);nr=b.face_normals[f];w=(p[:,1]>77)&(abs(nr[:,1])<.3)&(abs(p[:,0])<80);l,i,_=b.ray.intersects_location(p[w]+nr[w]*1e-3,nr[w],multiple_hits=False);d=np.linalg.norm(l-p[w][i],axis=1)
for x in range(-60,80,10):
    q=(p[w][i][:,0]>=x)&(p[w][i][:,0]<x+10)&(d<6)
    if q.sum()>10:print('  back wall groove x',x,'5%% width %.2f median %.2f'%tuple(np.percentile(d[q],[5,50])))
# height of slim free columns: knob post, screen posts
for nm,x,y in(('pin post',176,50),('encoder post',140,50),('screen post',129,37)):
    q=(np.hypot(b.vertices[:,0]-x,b.vertices[:,1]-y)<9);print(nm,'z range',b.vertices[q,2].min().round(1),b.vertices[q,2].max().round(1))
