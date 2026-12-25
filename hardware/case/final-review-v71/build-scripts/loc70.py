# where the plate ends up: 12 end walls + 12 side ribs as one-sided springs, over print scale, random part errors and a side push; then keycap gaps
import numpy as np,pickle,trimesh,sys
from scipy.optimize import minimize
from scipy.spatial import cKDTree
sys.path.insert(0,'r7')
TIP=dict(B1=-151,B2=-89.25,B3=-42.5,B4=27.5,B5=65,B6=127,F1=-151,F2=-89.25,F3=-35,F4=35,F5=84,F6=145.75)
D=np.array([-1,1,-1,1,-1,1]*2);U=np.array(list(TIP.values()));S=np.array([1]*6+[-1]*6);K=list(TIP)
PU=np.array([.10 if k in('B1','B6','F1','F6') else .20 for k in K]);PV=.20
pp=np.array([0,.05,.1,.2,.3,.4,.55,1.2]);ft=np.array([0,.156,.357,.862,1.419,2.092,3.077,8.5]);fr=np.array([0,.106,.335,.711,1.385,2.06,2.777,7.5])
def en(p,f):return np.interp(p,np.linspace(0,1.2,241),np.concatenate([[0],np.cumsum((np.interp(np.linspace(0,1.2,241),pp,f)[1:]+np.interp(np.linspace(0,1.2,241),pp,f)[:-1])/2*.005)]))
Vc=np.where(S>0,64.0,-63.9)
def press(x,sc,e):
    du,dv,a=x                         # plate shift and turn
    pu=PU+e[0]+D*(du-a*Vc)-D*sc*U     # end walls (both move out with the print's scale)
    pv=PV+e[1]+S*(dv+a*U)-S*sc*Vc
    return pu,pv
def rest(sc,e,F=(0,0),E=2.5):
    fn=lambda x:E*(en(np.clip(press((x[0],x[1],x[2]/150),sc,e)[0],0,1.2),ft).sum()+en(np.clip(press((x[0],x[1],x[2]/150),sc,e)[1],0,1.2),fr).sum())-F[0]*x[0]-F[1]*x[1]
    r=minimize(fn,[0,0,0],method='Nelder-Mead',options=dict(xatol=1e-4,fatol=1e-6,maxiter=900));x=r.x
    return np.array([x[0],x[1],x[2]/150]),press((x[0],x[1],x[2]/150),sc,e)
if __name__=='__main__':
    O=np.array([0,0.00011097700597728632,9.670901459065533]);R=np.array([[1.,0,0],[0,0.9975640502598243,0.06975647374412532],[0,-0.06975647374412532,0.9975640502598243]])
    z=np.zeros((2,12));rng=np.random.default_rng(1)
    for sc in(-.003,0,.003):
        for F in((0,0),(10,0),(-10,0),(0,10),(0,-10)):
            x,(pu,pv)=rest(sc,z,F);print('scale %+.1f%%'%(sc*100),'push',F,'moves u %.2f v %.2f'%(x[0],x[1]),'end press %.2f..%.2f'%(pu.min(),pu.max()),'side press %.2f..%.2f'%(pv.min(),pv.max()),'end walls touching',int((pu>0).sum()),'side ribs touching',int((pv>0).sum()))
    M=[]
    for k in range(120):
        sc=rng.uniform(-.003,.003);e=rng.uniform(-.15,.15,(2,12));x,(pu,pv)=rest(sc,e);M.append((abs(x[0]),abs(x[1]),pu.max(),pv.max(),(pu>0).sum(),(pv>0).sum()))
    M=np.array(M);print('120 random kits: shift u max %.2f v max %.2f; hardest end press %.2f, side press %.2f; fewest walls touching %d, ribs %d'%tuple([M[:,0].max(),M[:,1].max(),M[:,2].max(),M[:,3].max(),M[:,4].min(),M[:,5].min()]))
    P=pickle.load(open('r9/parts68.pkl','rb'));L=pickle.load(open('r9/lab68.pkl','rb'))
    import collections;print(collections.Counter(v[0] for v in L.values()))
