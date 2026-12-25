import trimesh,numpy as np,pickle
O=np.array([0,0.00011097700597728632,9.670901459065533]);R=np.array([[1.,0,0],[0,0.9975640502598243,0.06975647374412532],[0,-0.06975647374412532,0.9975640502598243]])
def L(p):
    m=trimesh.load(p);m.vertices=(m.vertices-O)@R.T;return m
T,B,K=[L(f'v72/{n}_v72.stl') for n in('Top_Shell','Bottom_Shell','Encoder_Knob')]
a=np.radians(np.arange(0,360,15));D=np.c_[np.cos(a),np.sin(a),0*a]
def rad(m,c,d=D):
    l,i,_=m.ray.intersects_location(np.tile(c,(len(d),1)),d,multiple_hits=False);return np.linalg.norm(l-c,axis=1)
for y in(-66.01,68.04):
    for x in(-158.2,-50.1,58.,166.1):
        q=[]
        for z in np.arange(-12,3,.5):
            r=rad(B,np.array([x,y,z]));
            if len(r)==24 and np.ptp(r)<.15:q.append((float(z),round(float(r.mean()),2)))
        print('case screw hole in bottom',x,y,'narrowest radius',min(q,key=lambda t:t[1]) if q else None)
for x,y in((129,37),):pass
E3=np.c_[0*a,np.cos(a),np.sin(a)]
for m,n,c in((K,'knob pin bore',(172,50.05,12.709)),(K,'knob encoder bore',(144,50.05,12.709)),(K,'knob encoder bore deep',(148,50.05,12.709)),(T,'top pin slot (upper half)',(175.2,50.05,12.709))):
    r=rad(m,np.array(c),E3);print(n,'radius min/med',r.min().round(3),np.median(r).round(3),len(r))
p=pickle.load(open('r12/parts68.pkl','rb'));ks=list(p) if hasattr(p,'keys') else [];print([k for k in ks if any(s in str(k).lower() for s in('scr','glass','lcd','amol','enc','shaft'))][:20],len(ks),ks[:10])
