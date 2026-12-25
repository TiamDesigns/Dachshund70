import sys;sys.path.insert(0,'r7');from top71 import *
import sc67
u0,u1=174.35,176.25
st.append(('component.activate',dict(component=1)));st.append(('body.rename',dict(body='Bottom_Shell_v71',name='Bottom_Shell_v72')))
import math
L=lambda a,b:st.append(('sketch.line',dict(points=[a,b])))
A=lambda c,r,t0:st.append(('sketch.arc.three_point',dict(zip(('start','through','end'),[[c[0]+r*math.cos(math.radians(t0+k)),c[1]+r*math.sin(math.radians(t0+k))] for k in(0,45,90)]))))
a,b,v0,v1,p,q=u0,u1,46.0,54.1,1.0,.8
st.append(('sketch.create',dict(plane=dict(origin=W(0,0,11.0),x_dir=[1.,0.,0.],y_dir=Y.tolist()),name='v72_PinCradle')))
A((a+p,v0+p),p,180);L([a+p,v0],[b-q,v0]);A((b-q,v0+q),q,270);L([b,v0+q],[b,v1-q]);A((b-q,v1-q),q,0);L([b-q,v1],[a+p,v1]);A((a+p,v1-p),p,90);L([a,v1-p],[a,v0+p])
st.append(('sketch.finish',{}));st.append(('solid.extrude',dict(sketch='v72_PinCradle',distance=1.25,operation='join',name='v72_B_PinCradle')))
st.append(('solid.cylinder',dict(radius=1.8,height=2.6,base=W(174.2,50.05,13.009),axis='X',operation='cut',name='v72_B_PinCradleSeat')))
if 'f' in sys.argv[1]:st.append(('solid.fillet',dict(edges=[W(175.3,50.05+s*1.6365,12.25) for s in(-1,1)],radius=.4,name='v72_B_CradleLips')))
go('b72'+sys.argv[1],'v71/botF.sc',f'v72/botb_{sys.argv[1]}.sc',[f'v72/botb_{sys.argv[1]}.stl',f'v72/botb_{sys.argv[1]}.step'],chord=.02)
