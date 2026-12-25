import sys;sys.path.insert(0,'v72');import numpy as np,trimesh,manifold3d as mf
O=np.array([0,0.00011097700597728632,9.670901459065533]);R=np.array([[1.,0,0],[0,0.9975640502598243,0.06975647374412532],[0,-0.06975647374412532,0.9975640502598243]])
def L(p):
    m=trimesh.load(p);return mf.Manifold(mf.Mesh(((m.vertices-O)@R.T).astype('f4'),m.faces.astype('u4')))
from scipy.interpolate import PchipInterpolator,make_interp_spline
r=.45;W=mf.Manifold();ln=[]
for k in(-1,0,1):
    P=np.array([(128.8,38.8+k*1.0,-2.15),(129.9,38.9+k*1.0,-2.1),(130.45,40.2+k*.95,-1.2),(130.5+0*k,43.0+k*1.0,1.0),(130.6,46.6+k*1.5,3.0),(131.0,49.4+k*2.3,4.1),(131.3,50.1+k*2.5,4.2)])
    t=np.r_[0,np.cumsum(np.linalg.norm(np.diff(P,axis=0),axis=1))];S=PchipInterpolator(t,P)(np.linspace(0,t[-1],50));ln.append(t[-1])
    for a,b in zip(S[:-1],S[1:]):
        W+=mf.Manifold.batch_hull([mf.Manifold.sphere(r,16).translate(a.tolist()),mf.Manifold.sphere(r,16).translate(b.tolist())])
print('length',ln)
T,B=L('v72/Top_Shell_v72.stl'),L('v72/bot_f.stl')
print('overlap top,bottom',(W^T).volume(),(W^B).volume(),'gap',W.min_gap(T,3),W.min_gap(B,3))
m=W.to_mesh();trimesh.Trimesh(m.vert_properties[:,:3]@R+O,m.tri_verts).export('v72/Cable_KNOB_v72.stl')
box=lambda a,b:mf.Manifold.cube((np.array(b)-a).tolist()).translate(list(a))
for n,a,b in(('encoder board',(128.5,39.8,4.65),(141,60.4,6.2)),('mainboard to its edge',(100,30,-.45),(128,66,1.1)),('socket',(122,34.6,-3.4),(127,43,-.5)),('screen board',(129.5,-31.5,4.6),(179.5,37.5,6.2)),('encoder pins',(135.1,46.8,2.7),(135.9,53.3,4.6)),('screen standoff',(131.5,30.4,.6),(136.5,35.5,4.6))):print(n,round((W^box(a,b)).volume(),3))
