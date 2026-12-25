import sys;sys.path.insert(0,'r9');import bt67;from bt67 import *
import json,glob
RN=0;FOAMN=sys.argv[1] if len(sys.argv)>1 else 'foam70: Foam_2.8mm_v70'
PLN=open('v70/plname.txt').read().strip()
A='SC/';S='WORK/'
r=json.load(open('v67/m.out.json',encoding='utf8'));r=r.get('results',r) if isinstance(r,dict) else r;B=r[-1]['bodies'];nm=[b['name'] for b in B]
rm=[n for n in nm if n.startswith(('Art plate','Dachshund70-Wired-Plate','Wired-r4_PCB','JST_','SOIC','Dachshund70-Wired_PCB','Cable plug USB board','Cable plug SCREEN','Cable plug KNOB','Cable_KNOB'))];print('removed',len(rm))
st=bt67.st;a=st.append;nx=N.tolist()
a(('solid.remove',dict(bodies=rm)))
BB={b['name']:np.array([b['bbox']['min'],b['bbox']['max']]) for b in B}
XA=(-158.2,-50.1,58.0,166.1);FX=(-104.15,3.95,112.05);SF=(-148.88,-92.13,-32.88,32.12,86.12,142.87);SB=(-148.88,-92.13,-40.38,24.62,67.12,124.12)   # sock middles, pushed right on (closed end 1.5 past the arm tip)
def to(n,ref,u,dv=0,dh=0):
    c=BB[ref].mean(0);c=np.array([u,c[1],c[2]])+dv*Y+dh*N-BB[n].mean(0);a(('solid.move',dict(bodies=[n],translate=[float(x) for x in c])))
for k,x in enumerate(XA):
    for r_ in 'FR':
        to(f'Screw_M3x6_CSK_{r_}{k+1}',f'Screw_M3x6_CSK_{r_}2',x);to(f'Insert M3x4x3 {r_}{k+1}',f'Insert M3x4x3 {r_}2',x)
for k,x in enumerate(FX):
    for r_ in 'FR':to(f'Rubber foot 30x9x2 {r_}{k+1}',f'Rubber foot 30x9x2 {r_}{k+1}',x)
vc=lambda n:(BB[n].mean(0)-O)@Y
for k,x in enumerate(SF):to(f'Gasket sock F{k+1}',f'Gasket sock F{k+1}',x,-63.9-vc(f'Gasket sock F{k+1}'))
for k,x in enumerate(SB):to(f'Gasket sock B{k+1}',f'Gasket sock B{k+1}',x,64.0-vc(f'Gasket sock B{k+1}'))
SD=(-1,)*6   # v72: the 6 socks facing the other way were already right in the base file; turning them again was the fault
for r_,X_,v_ in(('F',SF,-63.9),('B',SB,64.0)):
    for k,x in enumerate(X_):
        if SD[k]>0:
            c_=O+x*np.array([1.,0,0])+v_*Y+5.345*N;a(('solid.move',dict(bodies=[f'Gasket sock {r_}{k+1}'],axis=nx,angle=180,origin=[float(q) for q in c_])))
a(('solid.remove',dict(bodies=['Case foam 2.8 mm sheet'])))
imp=lambda p:a(('file.insert_step',dict(path=p,link=False,flatten=True)))
for n,bn in zip(('Top_Shell','Bottom_Shell','Encoder_Knob'),json.load(open('v72/nm.json'))):imp(S+f'v72/{n}_v72.step');a(('body.rename',dict(body=bn,name=f'{n}_v72')))
imp(S+'v70/foam70.step');a(('body.rename',dict(body='Foam_2.8mm_v70: Foam_2.8mm_v70' if 0 else FOAMN,name='Case foam 2.8 mm sheet')));imp(S+'v67/mbs.step');imp(S+'v70/plate15_seat.step')
a(('component.create',dict(name='Screen Waveshare 2.8 (real size)')))
def bx(name,u0,u1,v0,v1,h0,h1,rr=0):
    i=len(st);box(name,u0,u1,v0,v1,h0,h1,'new',rr);st[-1][1]['body_name']=name
def cy(name,u,v,h0,h1,r,op='new',**k):
    d=dict(radius=r,height=h1-h0,base=W(u,v,h0),axis=nx,operation=op,name=name,**k)
    if op=='new':d['body_name']=name
    a(('solid.cylinder',d))
UC,VC,F=154.5,2.96,10.61
bx('Screen glass',UC-25.27,UC+25.27,VC-36.53,VC+36.53,F-.7,F,2);bx('Screen panel',UC-24,UC+24,VC-34,VC+34,F-3.6,F-.7,.5);bx('Screen board',UC-24.95,UC+24.95,VC-34.5,VC+34.5,F-6,F-4.4,1)
bx('Screen connector 13-pin',UC-9.75,UC+9.75,-27.33,-23.0,F-10.25,F-6);bx('Cable plug SCREEN screen end',UC-8.75,UC+8.75,-30.43,-27.33,F-10.2,F-6.05)
bx('Cable plug SCREEN board end',126.93,130.02,-21.15,-3.65,-4.6,-.45);bx('Cable plug KNOB board end',127.36,129.35,35.3,42.3,-3.55,-.75);bx('Cable plug USB board end',127.36,129.35,3.5,10.5,-3.55,-.75)
i=0
for u in(134.0,175.0):
    for v in(-27.034,32.966):
        i+=1;cy(f'Screen standoff {i}',u,v,F-10,F-6,2.5)
        cy(f'Screw M2.5x10 screen {i}',u,v,-4.7,4.0,1.25);a(('solid.cone',dict(radius=2.4,top_radius=1.25,height=1.35,base=W(u,v,-6.0),axis=nx,operation='join')))
a(('solid.cylinder',dict(radius=1.5,height=6,base=W(170.69,50.05,12.709),axis='X',operation='new',body_name='Dowel pin 3x6',name='Dowel pin 3x6')))
for f in[S+'v71/Cable_SCREEN_v71.stl',S+'v72/Cable_KNOB_v72.stl']+[S+x[0] for x in json.load(open('v67/pic2/list.json'))]+[S+'v71/Dachshund70-Keycap-Legends-v02.stl']:a(('file.insert_mesh',dict(path=f)))
col=lambda b,c:a(('appearance.assign',dict(bodies=b,color=c)))
col(['Top_Shell_v72','Bottom_Shell_v72','Encoder_Knob_v72'],'#eceae5');col(['Screen glass'],'#0d0d0f');col(['Screen panel'],'#55595f');col(['Screen board'],'#1b4f8a');col(['Dowel pin 3x6']+[f'Screen standoff {k}' for k in(1,2,3,4)]+[f'Screw M2.5x10 screen {k}' for k in(1,2,3,4)],'#b9bcc0')
col([n for n in nm if n.startswith('Keycap')],'#f7f8fa');col(['Screen connector 13-pin','Cable plug SCREEN screen end','Cable plug SCREEN board end','Cable plug KNOB board end','Cable plug USB board end'],'#e9e2cc')
col(['mb36: Dachshund70-Wired_PCB'],'#1f5f3a');col(['Cable_KNOB_v72'],'#c0392b')
for f,h,_ in json.load(open('v67/pic2/list.json')):col([f.split('/')[-1][:-4]],h)
col(['Dachshund70-Keycap-Legends-v02'],'#2a2f3a')
a(('body.rename',dict(body=PLN,name='Dachshund70-Wired-Plate-FR4-v15')));col(['Dachshund70-Wired-Plate-FR4-v15'],'#f4f3ee')
mv=[n for n in nm if n not in rm and n.startswith(('Keycap','Stabilizer','Cable_KNOB'))]+['mb36: Dachshund70-Wired_PCB','Dachshund70-Wired-Plate-FR4-v15','Cable plug SCREEN board end','Cable plug KNOB board end','Cable plug USB board end'];print('moved',len(mv))
mv+=json.load(open('v71/mbparts.json'))
a(('solid.move',dict(bodies=mv,translate=[-.38,0,0])))
a(('inspect.measure',{}))
r=run(st,tag='asm72',inp='v67/parts.sc',save='v72/Dachshund70-Case-rev4-v29-3dp.sc',to=300)
r=r.get('results',r) if isinstance(r,dict) else r
if isinstance(r,list):
    x=r[-1].get('result',r[-1]);
    if isinstance(x,dict) and x.get('bodies') and isinstance(x['bodies'][0],dict):
        print(len(x['bodies']));print([b['name'] for b in x['bodies']][-60:])
    else:print(str(x)[:900])
