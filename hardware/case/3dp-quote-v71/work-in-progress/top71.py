import sys;sys.path.insert(0,'r6');import json
from lib68 import *
import sc67
st=bt68.st
def go(tag,inp,save,outs=[],chord=None):
    st.append(('inspect.measure',{}));r=sc67.run(st,tag=tag,inp=inp,save=save,outs=outs,to=300,chord=chord);r=r.get('results',r) if isinstance(r,dict) else r
    if not isinstance(r,list):print(tag,str(r)[:1500]);return False
    for x in r:
        if isinstance(x,dict) and x.get('warning'):print(str(x['warning'])[:300])
    for x in r:
        if isinstance(x,dict) and 'bodies' in x and x['bodies'] and isinstance(x['bodies'][0],dict) and 'volume_mm3' in x['bodies'][0]:print([(b['name'],round(b['volume_mm3'],2),b['faces'],b['closed']) for b in x['bodies']])
    return True
# (name, face next to the sock, direction to the outside, side +1 back -1 front)
TIP=dict(B1=-151,B2=-89.25,B3=-42.5,B4=27.5,B5=65,B6=127,F1=-151,F2=-89.25,F3=-35,F4=35,F5=84,F6=145.75)
DIR=dict(B1=-1,B2=1,B3=-1,B4=1,B5=-1,B6=1,F1=-1,F2=1,F3=-1,F4=1,F5=-1,F6=1)
PU={k:(.10 if k in('B1','B6','F1','F6') else .20) for k in TIP};PV=.20   # light press on the sock, mm
TIP={k:round(x-.38,3) for k,x in TIP.items()}
WL=[(k,round(TIP[k]+DIR[k]*(1.5-PU[k]),3),DIR[k],1 if k[0]=='B' else -1) for k in TIP]
TH=2.2;HB=3.3
if __name__=='__main__':
    st.append(('component.activate',dict(component=1)));st.append(('body.rename',dict(body='Top_Shell_v69',name='Top_Shell_v71')))
    for n,f,d,s in WL:
        a,b=sorted((f,f+d*TH));v=sorted((61.7*s,(67.0 if s>0 else 66.95)*s));box(f'v71_T_SockStop_{n}',a,b,*v,HB,7.75,'join')
    go('t71a','v69/top_c.sc','v71/a.sc',['v71/a.step','v71/a.stl'])
