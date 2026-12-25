import sys,json,os;sys.path.insert(0,'r6');from sc67 import run
A='WORK/v72/live/';os.makedirs(A,exist_ok=True)
st=[('file.export_stl',dict(path=A+f'{r}{k}.stl',bodies=[f'Gasket sock {r}{k}'],chord=.02)) for r in 'BF' for k in range(1,7)]+[('file.export_stl',dict(path=A+'plate.stl',bodies=['Dachshund70-Wired-Plate-FR4-v15'],chord=.02))]
st+=[('file.export_stl',dict(path=A+n+'.stl',bodies=[b],chord=.03)) for n,b in(('pcb','mb36: Dachshund70-Wired_PCB'),('wires','Cable_KNOB_v72'),('screencable','Cable_SCREEN_v71'))]
sh=['Top_Shell_v72','Bottom_Shell_v72','Encoder_Knob_v72','Dowel pin 3x6']
st.append(('inspect.interference',dict(budget_s=420,exclude_pairs=[['Bottom_Shell_v72','Case foam 2.8 mm sheet','checked by itself']])))
o=run(st,inp='v72/Dachshund70-Case-rev4-v29-3dp.sc',tag='clash',to=580)
