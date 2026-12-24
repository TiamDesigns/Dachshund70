# way in for the foam: straight down, and back edge tucked first then lowered (rotation about the back edge)
import trimesh,numpy as np,manifold3d as mf,pickle
from trimesh.transformations import rotation_matrix as RM
O=np.array([0,0.00011097700597728632,9.670901459065533]);R=np.array([[1.,0,0],[0,0.9975640502598243,0.06975647374412532],[0,-0.06975647374412532,0.9975640502598243]])
M=lambda t:mf.Manifold(mf.Mesh(((t.vertices-O)@R.T).astype('f4'),t.faces.astype('u4')))
B=M(trimesh.load('v70/Bottom_Shell_v70.stl'));f=trimesh.load('v70/foam70.stl') if __import__('os').path.exists('v70/foam70.stl') else None
if f is None:
    v,F=pickle.load(open('r10/parts68.pkl','rb'))[32];f=trimesh.Trimesh(np.asarray(v),np.asarray(F))
f=M(f);b=f.bounding_box();print('foam box',np.round(b,2),'vol',f.volume()/1e3,'seated overlap',(f^B).volume())
def hit(m):
    x=m^B;v=x.volume()
    if v<.05:return None
    c=[p.bounding_box() for p in x.decompose() if p.volume()>.05];d=max(q[4]-q[1] for q in c);return round(v,1),'deepest front-back %.2f'%d,[tuple(np.round(q,1).tolist()) for q in c[:3]]
print('straight down');
for z in(.5,1,2,3,4,5,6,7,8,9,10,12,14,16,18,20,24):print(z,hit(f.translate([0,0,z])))
def tr(a,dy,dz):
    T=RM(np.radians(a),(1,0,0),(0,b[4],b[5]));T[1,3]+=dy;T[2,3]+=dz;return f.transform(T[:3,:4].tolist())
for a in(2,4,6,8,10,15,20,25):
    best=[(dy,dz) for dy in(0,-.5,-1,-1.5,-2) for dz in(0,.3,.6,1,1.5) if hit(tr(-a,dy,dz)) is None] 
    print('tilt',a,'clear at back shift/lift',best[:3],'| at 0,0:',hit(tr(-a,0,0)))
