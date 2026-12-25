import sys;sys.path.insert(0,'r7');from top71b import *
import sc67
act()
LO=(-54.0,-32.08,-10.16,11.76,33.68)
for i,v in enumerate(LO):
    box(f'v71_T_FillL{i+1}',-168.55,-165.85,v-.1,v+20.42,0,7.1,'join');box(f'v71_T_FillR{i+1}',184.35,187.45,v-.1,v+20.42,0,7.6,'join')
st.append(('inspect.measure',{}))
def profv(name,v0,v1,pts):sk(W(0,v1,0),[1,0,0],N,[('sketch.line',dict(points=[list(p) for p in pts],closed=True))],v1-v0,'cut',name)
PL=[(-168.42,-.5),(-168.36,4.6),(-166.85,6.4),(-166.12,6.4),(-166.0,-.5)];PR=[(187.32,-.5),(187.25,4.6),(185.33,6.9),(184.6,6.9),(184.5,-.5)]
for i,v in enumerate(LO):profv(f'v71_T_LeftPocket_{i+1}',v,v+20.32,PL);profv(f'v71_T_RightPocket_{i+1}',v,v+20.32,PR)
st.append(('inspect.measure',{}))
E=[(x,vv) for v in LO for vv in(v,v+20.32) for x in((-168.39,2.05),(-166.06,2.95))];F=[(x,vv) for v in LO for vv in(v,v+20.32) for x in((187.285,2.05),(184.55,3.2))]
fil('v71_T_LeftPocketR',[(x[0],v,x[1]) for x,v in E],.6);fil('v71_T_RightPocketR',[(x[0],v,x[1]) for x,v in F],.6)
fil('v71_T_BossCorners',[(-54.841,-66.75,3.8),(-45.359,-66.75,3.8),(161.11,-66.75,3.8)],1.0)
fil('v71_T_BossCornerR4',[(170.66,66.55,3.1)],1.0);fil('v71_T_BayCorners',[(133.1,44.1,12.4),(133.1,56.0,12.4)],.8);fil('v71_T_BayCorner2',[(173.85,60.07,9.3)],1.0)
fil('v71_T_ScreenCorners',[(128.93,-33.87,9.5),(128.93,39.79,9.3),(180.07,-33.87,9.5)],.5)
st.append(('inspect.measure',{}))
r=sc67.run(st,tag='t71c',inp=sys.argv[1],save=sys.argv[2],outs=[sys.argv[2][:-3]+'.step'],to=590);r=r.get('results',r) if isinstance(r,dict) else r
if isinstance(r,list):
    for x in r:
        if isinstance(x,dict) and x.get('warning'):print(str(x['warning'])[:200])
        if isinstance(x,dict) and x.get('bodies') and isinstance(x['bodies'][0],dict) and 'volume_mm3' in x['bodies'][0]:print([(b['name'],round(b['volume_mm3'],2),b['faces'],b['closed']) for b in x['bodies']])
else:print(str(r)[:1500])
