# everything after the ceiling edge, in one run
import sys,re;sys.path.insert(0,'r7');from top71b import *
act()
a=open('r7/fin71.py').read();exec("if 1:\n"+a.split("if k=='r':\n")[1].split("go('f'")[0])
s=open('r7/top71y.py').read();i=s.index('for n,f,d,s in WL');exec("r=.3;ch=True\n"+s[i:].split("go(")[0])
s=open('r7/top71c.py').read();s=s[s.index('LO=('):s.index("r=sc67.run")];s='\n'.join(l for l in s.splitlines() if not l.startswith("fil('v71_T_BossCorners'"));exec(s)
s=open('r7/top71s.py').read();exec(s[s.index('G={'):s.index('act()')])
for g in 'KSP':
    for f in G[g]:fil(*f)
box('v71_T_KnobNotchFill',179.3,181.6,63.2,65.6,6.25,8.4,'join');fil('v71_T_KnobNotchR',[(179.6,63.2,7.2)],.5)
if __name__=='__main__':
    print(len(st),[q.get('name') for c,q in st if c=='solid.fillet'][-12:]);st.append(('inspect.measure',{}))
    r=sc67.run(st,tag='all71',inp='v71/c.4.sc',save='v71/z_1.sc',outs=['v71/z_1.step','v71/z_1.stl'],to=560)
    r=r.get('results',r) if isinstance(r,dict) else r
    if isinstance(r,list):
        for x in r:
            if isinstance(x,dict) and x.get('warning'):print(str(x['warning'])[:200])
        print([(b['name'],round(b['volume_mm3'],2),b['faces'],b['closed']) for b in r[-1]['bodies']])
    else:print(str(r)[:900])
