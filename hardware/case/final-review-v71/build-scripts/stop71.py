# 12 gasket walls, each one smooth plan shape: inner root follows the round end of the sock, fully round nose, lead-in slope below
import sys;sys.path.insert(0,'r7');from top71 import *
import math
RI=2.3;T=2.2;RN=1.1;RO=.8
st.append(('component.activate',dict(component=1)));st.append(('body.rename',dict(body='Top_Shell_v69',name='Top_Shell_v71')));st.append(('solid.fillet',dict(edges=[W(-153.55,66.85,3.)],radius=.5,name='v71_T_BossUnderStop_B1')))
def plan(name,k,f,d,s,h,sh):
    w=66.85 if s>0 else 66.75;Y0=w-61.7;x0=sh;rn=RN-sh/2;t=T
    P=lambda x,y:[round(f+d*x,6),round(s*(w-y),6)]
    q=lambda c,r,a:P(c[0]+r*math.cos(math.radians(a)),c[1]+r*math.sin(math.radians(a)))
    st.append(('sketch.create',dict(plane=dict(origin=W(0,0,h),x_dir=[1.,0.,0.],y_dir=Y.tolist()),name=name)))
    ln=lambda a,b:st.append(('sketch.line',dict(points=[a,b])))
    arc=lambda c,r,a,m,b:st.append(('sketch.arc.three_point',dict(start=q(c,r,a),through=q(c,r,m),end=q(c,r,b))))
    c=(x0-RI,RI);arc(c,RI,-90,-45,0)
    ln(P(x0,RI),P(x0,Y0-rn))
    if k=='F1':
        arc((x0+rn,Y0-rn),rn,180,135,90);ln(P(x0+rn,Y0),P(3.97,Y0));ln(P(3.97,Y0),P(3.97,-.4));e=3.97
    else:
        arc((x0+rn,Y0-rn),rn,180,90,0)
        if k in('B1','B3','B5'):ln(P(t,Y0-rn),P(t,-.4));e=t
        else:ln(P(t,Y0-rn),P(t,RO));arc((t+RO,RO),RO,180,225,270);ln(P(t+RO,0),P(t+RO,-.4));e=t+RO
    ln(P(e,-.4),P(x0-RI,-.4));ln(P(x0-RI,-.4),P(x0-RI,0))
    st.append(('sketch.finish',{}))
only=sys.argv[1].split(',') if len(sys.argv)>1 else list(TIP)
for k,f,d,s in WL:
    if k not in only:continue
    plan(f'S{k}a',k,f,d,s,3.3,.8);plan(f'S{k}b',k,f,d,s,4.4,0);plan(f'S{k}c',k,f,d,s,4.4,0)
    st.append(('solid.loft',dict(sections=[dict(sketch=f'S{k}a'),dict(sketch=f'S{k}b')],operation='new',body_name=f'St{k}L',name=f'v71_T_SockWallLeadIn_{k}')))
    st.append(('solid.extrude',dict(sketch=f'S{k}c',distance=3.35,operation='new',body_name=f'St{k}',name=f'v71_T_SockWall_{k}')))
    st.append(('solid.combine',dict(target='Top_Shell_v71',tools=[f'St{k}',f'St{k}L'],operation='join',name=f'v71_T_SockWallJoin_{k}')))
go('t71a','v71/open.sc','v71/a.sc',['v71/a.step','v71/a.stl'])
