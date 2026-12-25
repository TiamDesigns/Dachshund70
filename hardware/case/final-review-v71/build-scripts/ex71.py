import sys;sys.path.insert(0,'r6')
from sc67 import run
w=sys.argv[1]
src,old,new={'top':('v71/z_1.sc','Top_Shell_v71','Top_Shell_v71'),'bot':('v70/botF.sc','Bottom_Shell_v70','Bottom_Shell_v71'),'knob':('v70/knobF.sc','Encoder_Knob_v70','Encoder_Knob_v71')}[w]
st=[('component.activate',dict(component=1))]+([('body.rename',dict(body=old,name=new))] if old!=new else [])+[('inspect.measure',{})]
o=run(st,inp=src,save=f'v71/{w}F.sc',outs=[f'v71/{new}.step',f'v71/{new}.stl'],tag='x71_'+w,to=590,chord=.02)
print(str(o)[-400:])
