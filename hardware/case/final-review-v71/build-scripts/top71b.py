import sys;sys.path.insert(0,'r7');from top71 import *
V=lambda n:float(n)
def act():st.append(('component.activate',dict(component=1)))
def walls():
    act();st.append(('body.rename',dict(body='Top_Shell_v69',name='Top_Shell_v71')))
    fil('v71_T_BossUnderStop_B1',[(-153.55,66.85,3.)],.5)
    for n,f,d,s in WL:
        b=f+d*(3.97 if n=='F1' else 2.58 if n=='B6' else TH);v0,v1=sorted((61.7*s,(67.0 if s>0 else 66.95)*s))
        P=[(f,7.75),(f,4.4),(f+.8*d,3.3),(b,3.3),(b,7.75)]
        sk(W(0,v1,0),[1,0,0],N,[('sketch.line',dict(points=[list(p) for p in P],closed=True))],v1-v0,'join',f'v71_T_SockStop_{n}')
def fw(n,f,d,s):
    t=2.0 if n=='B6' else TH;b=f+d*t;v0=61.7*s;h=5.0
    fil(f'v71_T_StopNose_{n}',[(f,v0,h),(b,v0,h)],.9)
    vr=(66.85 if s>0 else 66.75)*s;fil(f'v71_T_StopRoot_{n}',[(f,vr,h)],.8)
def pockets(us,hh):
    e=[]
    for lo in(-54.0,-32.08,-10.16,11.76,33.68):
        for v in(lo,lo+20.32):
            for u,h in us:e.append((u,v,h))
    return e
if __name__=='__main__':
    k=sys.argv[1]
    if k=='a':walls();go('t71a','v71/open.sc','v71/a.sc',['v71/a.step'])
    if k=='w':
        act()
        for w in WL:fw(*w)
        go('t71w','v71/a.sc','v71/w.sc',['v71/w.step'])
    if k=='p':
        act();fil('v71_T_PocketsLeft',pockets([(-168.39,2.4),(-166.06,3.2)],0),.5);go('t71p','v71/a.sc','v71/p.sc')
    if k=='q':
        act();fil('v71_T_PocketsRight',pockets([(184.69,3.7),(187.28,2.4)],0),.5);go('t71q','v71/a.sc','v71/q.sc')
    if k=='b':
        act()
        fil('v71_T_BossCorners',[(-54.88,-66.45,3.8),(-45.32,-66.45,3.8),(161.07,-66.45,3.8)],1.0)
        go('t71b','v71/a.sc','v71/b.sc')
    if k=='c':
        act();fil('v71_T_BossCornerR4',[(170.66,66.55,3.1)],1.0);go('t71c','v71/a.sc','v71/c.sc')
    if k=='d':
        act();fil('v71_T_BayCorners',[(133.1,44.1,12.4),(133.1,56.0,12.4)],.8);go('t71d','v71/a.sc','v71/d.sc')
    if k=='e':
        act();fil('v71_T_BayCorner2',[(173.85,60.07,9.3)],1.0);go('t71e','v71/a.sc','v71/e.sc')
    if k=='f':
        act();fil('v71_T_ScreenCorners',[(128.93,-33.87,9.5),(128.93,39.79,9.3),(180.07,-33.87,9.5)],.5);go('t71f','v71/a.sc','v71/f.sc')
