# step-based: import finished v71 shape, apply v72 change
import sys;sys.path.insert(0,'r7');from top71 import *
w,k=sys.argv[1],sys.argv[2];VW=float(sys.argv[3]) if len(sys.argv)>3 else 63.6;RB=float(sys.argv[4]) if len(sys.argv)>4 else 1.;import math;UB=math.sqrt(4.8**2-(68.05-VW)**2);S='WORK/'
nm={'top':'Top_Shell','bot':'Bottom_Shell'}[w]
BN={'top':'Top_Shell','bot':'Bottom_Shell'}[w]
import json
bn=json.load(open('v71/nm.json'))[0 if w=='top' else 1]
st.append(('file.insert_step',dict(path=S+f'v71/{nm}_v71.step',link=False,flatten=True)))
st.append(('component.activate',dict(component=1)));st.append(('body.rename',dict(body=bn,name=nm+'_v72')))
F=lambda n,e,r:st.append(('solid.fillet',dict(edges=[W(*p) for p in e],radius=r,name=n)))
if w=='bot':
    box('v72_B_PinCradle',174.35,176.45,46.0,54.1,11.0,12.25,'join',1.0)
    st.append(('solid.cylinder',dict(radius=1.8,height=2.6,base=W(174.2,50.05,13.009),axis='X',operation='cut',name='v72_B_PinCradleSeat')))
    if 'f' in k:F('v72_B_CradleLips',[(175.4,50.05+s*1.6365,12.25) for s in(-1,1)],.4)
else:
    box('v72_T_CradleRoom',173.4,176.75,45.0,55.1,11.0,12.55,'cut')
    r=.45
    for n,c,f in((('B1',-158.2,-152.78),('B3',-50.1,-44.18),('B5',58.,63.32)) if 'W' in k else ()):
        w_=f-2.2;V0=63.25;q=.70710678*r;L=lambda a,b:st.append(('sketch.line',dict(points=[a,b])))
        st.append(('sketch.create',dict(plane=dict(origin=W(0,0,3.3),x_dir=[1.,0.,0.],y_dir=Y.tolist()),name=f'v72_Web_{n}')))
        L([c,V0],[w_-r,V0]);st.append(('sketch.arc.three_point',dict(start=[w_-r,V0],through=[w_-r+q,V0-r+q],end=[w_,V0-r])))
        L([w_,V0-r],[f-1.1,V0-r]);L([f-1.1,V0-r],[f-1.1,67.2]);L([f-1.1,67.2],[c,67.2]);L([c,67.2],[c,V0]);st.append(('sketch.finish',{}))
        st.append(('solid.extrude',dict(sketch=f'v72_Web_{n}',distance=4.45,operation='join',name=f'v72_T_Web_{n}')))
    for ch,rr in(('A',.5),('B',.4),('C',.3)):
        if ch in k:F('v72_T_CradleRoomCorners',[(175.3,45.0,12.55),(175.3,55.1,12.55),(176.75,47.5,12.55),(176.75,52.6,12.55),(176.75,45.,12.),(176.75,55.1,12.)],rr)
    if 'i' in k:F('v72_T_CradleRoomEnd',[(176.75,47.5,12.55),(176.75,52.6,12.55)],.4)
    if 's' in k:F('v72_T_CradleRoomSides',[(176.75,45.,12.),(176.75,55.1,12.)],.5)
    if 'e' in k:F('v72_T_WebCeiling',[(c+3.,63.25,7.595) for c in(-157.2,-49.6,58.5)],.4)
    if 'c' in k:F('v72_T_WebCorners',[(f-2.2,VW,5.5) for f in(-152.78,-44.18,63.32)],RB)
    if 'b' in k:F('v72_T_WebBossCorners',[(c+UB,VW,5.5) for c in(-158.2,-50.1,58.)],RB)
    if 'r' in k:F('v72_T_CradleRoomCorners',[(175.3,45.0,12.55),(175.3,55.1,12.55)],.5)
T_='_'.join(sys.argv[2:]);go('s72'+w+T_,None,f'v72/{w}_{T_}.sc',[f'v72/{w}_{T_}.stl',f'v72/{w}_{T_}.step'],chord=.02)
