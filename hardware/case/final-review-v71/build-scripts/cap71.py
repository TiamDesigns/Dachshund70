import sys;sys.path.insert(0,'r7');import numpy as np,pickle,trimesh,manifold3d as mf
O=np.array([0,0.00011097700597728632,9.670901459065533]);R=np.array([[1.,0,0],[0,0.9975640502598243,0.06975647374412532],[0,-0.06975647374412532,0.9975640502598243]])
P=pickle.load(open('r11/parts68.pkl','rb'));L=pickle.load(open('r9/lab68.pkl','rb'))
F=lambda v:(np.asarray(v)-O)@R.T
M=lambda v,f:mf.Manifold(mf.Mesh(np.asarray(v,np.float32),np.asarray(f,np.uint32)))
T=trimesh.load('v71/Top_Shell_v71.stl');tv=F(T.vertices);t=M(tv,T.faces)
from shapely.geometry import MultiPoint
from shapely.ops import unary_union
caps=[]
for i,l in L.items():
    if l[0]=='keycap':
        v=F(P[i][0]);caps.append((i,v,P[i][1]))
kn=[i for i,l in L.items() if l[0]=='knob']
print(len(caps),'caps')
# plan outlines: bezel opening edge near each cap = top shell material between h 7.6 and 12.71 ; use sections every 0.5
res={}
secs=[]
for h in np.arange(8.2,12.7,.5):
    s=t.slice(float(h));secs.append((h,s))
import shapely
from shapely.geometry import Polygon
def cs(s):
    g=Polygon()
    for q in s.to_polygons():g=g.symmetric_difference(Polygon(q).buffer(0))
    return g
G=unary_union([cs(s) for h,s in secs])
C=[(i,MultiPoint(v[(v[:,2]>8)&(v[:,2]<12.8)][:,:2]).convex_hull) for i,v,f in caps]
C=[c for c in C if not c[1].is_empty]
al=unary_union([c for _,c in C])
from shapely.affinity import translate
g0=al.distance(G);print('smallest gap keycap to top shell at rest %.2f'%g0)
def side(dx,dy):
    # travel until first touch in that direction
    lo,hi=0,8
    for _ in range(24):
        m=(lo+hi)/2
        if translate(al,dx*m,dy*m).distance(G)>0 and not translate(al,dx*m,dy*m).intersects(G):lo=m
        else:hi=m
    return lo
for n,d in dict(left=(-1,0),right=(1,0),front=(0,-1),back=(0,1)).items():
    k=side(*d);print(n,'free travel before a keycap touches %.2f'%k,'| gap with the plate pushed 0.1 %.2f, 0.2 %.2f'%(translate(al,d[0]*.1,d[1]*.1).distance(G),translate(al,d[0]*.2,d[1]*.2).distance(G)))
kk=F(P[kn[0]][0]);kp=MultiPoint(kk[kk[:,2]>8][:,:2]).convex_hull;print('knob to nearest cap %.2f'%kp.distance(al))
print('--- gaps by side')
from shapely.geometry import box as bx
import collections
D=collections.defaultdict(list)
for i,c in C:
    x0,y0,x1,y1=c.bounds
    for n,s in dict(left=bx(x0-3,y0+3,x0,y1-3),right=bx(x1,y0+3,x1+3,y1-3),front=bx(x0+3,y0-3,x1-3,y0),back=bx(x0+3,y1,x1-3,y1+3)).items():
        g=G.intersection(s)
        if not g.is_empty:
            D[n].append((round(c.distance(g),2),round((x0+x1)/2,1),round((y0+y1)/2,1)))
for n,l in D.items():
    print(n,collections.Counter(a for a,_,_ in l));print('   ',sorted(l)[:4])
