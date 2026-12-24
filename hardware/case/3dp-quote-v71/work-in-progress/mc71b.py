# chance that a keycap touches the bezel: print scale, wall errors, bezel edge errors, plate shift and turn
import sys;sys.path.insert(0,'r7');import numpy as np;from loc70 import *
from concurrent.futures import ProcessPoolExecutor
def job(a):
    seed,sc0,n=a;g=np.random.default_rng(seed);o=[]
    for _ in range(n):
        sc=g.uniform(-.003,.003) if sc0 is None else sc0;x,_p=rest(sc,g.uniform(-.15,.15,(2,12)));o.append((sc,*x,*g.uniform(-.15,.15,8)))
    return o
# key edges: name, u of the bezel edge, v range, gap at v70, direction, index of its bezel-edge error
E_=[('right of the five',127.9,(-40,60),.55,1,0),('right of the arrows',148,(-60,-42),.93,1,1),('left column',-159.2,(-60,60),.93,-1,2),('left of the arrow block',92,(-60,-42),.93,-1,3),('left of Delete',109.5,(44,60),.94,-1,4),('right of Ctrl',82,(-60,-42),.93,1,5)]
if __name__=='__main__':
    for sc0 in(None,-.003,.003):
        with ProcessPoolExecutor(8) as ex:M=np.array(sum(ex.map(job,[(k,sc0,500) for k in range(8)]),[]))
        sc,du,dv,a=M[:,0],M[:,1],M[:,2],M[:,3]
        print('scale','random' if sc0 is None else sc0,len(M),'kits')
        rg=np.random.default_rng(9);wob=rg.uniform(-.3,.3,(len(M),6));ext=rg.uniform(-.1,.1,(len(M),6))
        for tag,gr in(('v70',.55),('v71',.93)):
          for w,nm in((0,'cap still'),(1,'cap wobble up to 0.3 and plate/cap error 0.1 too')):
            ALL=np.full(len(M),9.);L=[]
            for n,u,vr,g0,d,k in E_:
                g0=gr if k==0 else .93
                g=np.min([g0+d*sc*u-d*(du-a*v) for v in vr],0)+M[:,4+k]+w*(wob[:,k]+ext[:,k]);ALL=np.minimum(ALL,g);L.append(f'{n} min {g.min():.2f}')
            print(' ',tag,nm,'touch %.2f%% smallest %.2f 1%% %.2f |'%(100*(ALL<0).mean(),ALL.min(),np.quantile(ALL,.01)),'; '.join(L))
