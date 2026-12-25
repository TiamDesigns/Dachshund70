import sys;sys.path.insert(0,'r7');from top71 import *
st.append(('component.activate',dict(component=1)));C,T=7.595,12.709;S_=.38
J=lambda n,*a:box('v71_T_'+n,*a,'join')
J('RefillMain',-159.4,127.95,-60.35,36.65,C,T);J('RefillArrow',127.0,147.4,-60.35,-39.933,C,T);J('RefillArrowTop',127.0,147.4,-40.2,-39.55,12.2,T);J('RefillFRow',-159.4,127.95,39.66,60.47,C,T)
L,R_,B0,B1=-158.735-S_,127.6,-59.956,36.264
P=[(L,B0),(80.36-S_,B0),(80.36-S_,-40.883),(88.915-S_,-40.883),(88.915-S_,B0),(147.035-S_,B0),(147.035-S_,-39.933),(R_,-39.933),(R_,B1),(L,B1)]
F=[(-158.735-S_,-138.715-S_),(-134.923-S_,-57.753-S_),(-53.96-S_,23.21-S_),(27.002-S_,104.172-S_),(107.965-S_,R_)]
sk(W(0,0,7.2),[1,0,0],Y,[('sketch.line',dict(points=[list(p) for p in P],closed=True))],5.209,'new','v71_T_KeyOpening',body_name='OpenTool')
st.append(('solid.fillet',dict(edges=[W(*p,10.) for p in P],radius=1.0,name='v71_T_KeyOpeningR1',body='OpenTool')))
st.append(('solid.extrude',dict(face=W(-30,0,12.409),face_body='OpenTool',distance=.5,taper=45,operation='join',name='v71_T_KeyOpeningFlare')))
st.append(('solid.combine',dict(target='Top_Shell_v69',tools=['OpenTool'],operation='cut',name='v71_T_KeyOpeningCut')))
for i,(a,b) in enumerate(F):st.append(('sketch.create',dict(plane=dict(origin=W(a,40.057,7.2),x_dir=[1.,0.,0.],y_dir=Y.tolist()),name=f'KF{i}')));st.append(('sketch.rectangle.rounded',dict(p0=[0,0],p1=[b-a,20.02],radius=1.0)));st.append(('sketch.finish',{}));st.append(('solid.extrude',dict(sketch=f'KF{i}',distance=6,operation='cut',name=f'v71_T_KeyOpeningF{i+1}')))
cham('v71_T_KeyOpeningChamfer',[((a+b)/2,40.057,T) for a,b in F],.3)
XA=(-158.2,-50.1,58.0,166.1);nx=N.tolist()
def flat(n,u0,u1,v0,v1,h1,bs):
    st.append(('solid.box' if 0 else 'component.activate',dict(component=1)))
    box(f'v71_T_{n}',u0,u1,v0,v1,0,h1,'new');st[-1][1]['body_name']=n
    for i,(x,v,r) in enumerate(bs):st.append(('solid.cylinder',dict(radius=r,height=12,base=W(x,v,-2),axis=nx,operation='cut',targets=[n],name=f'v71_T_{n}_keep{i}')))
    st.append(('solid.combine',dict(target='Top_Shell_v69',tools=[n],operation='cut',name=f'v71_T_{n}Cut')))
for i in range(3):
    a,b=XA[i],XA[i+1];flat(f'FlatWallF{i+1}',a+2,b-2,-66.75,-66.0,7.595,[(a,-66.0,4.8),(b,-66.0,5.04556 if i==2 else 4.8)])
    flat(f'FlatWallB{i+1}',a+2,129.6 if i==2 else b-2,66.1,66.85,7.595,[(a,68.05,4.8)]+([] if i==2 else [(b,68.05,4.8)]))
flat('FlatWallB4',129.0,XA[3]-2,66.1,66.85,6.25,[(XA[3],68.05,4.8)])
go('t71o','v69/top_c.sc','v71/open.sc',['v71/open.step','v71/open.stl'])
