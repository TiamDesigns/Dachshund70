import pickle,numpy as np
P=pickle.load(open('r10/parts68.pkl','rb'));L=pickle.load(open('r10/lab68.pkl','rb'));C=[L[i][0] for i in range(len(P))]
SC={1,2,3,4,1454}|set(range(5,14));U={0,14}|set(range(1455,1462))
HB={i for i in range(len(P)) if C[i] in('hub part','USB port','hub board')}|set(range(49,53))
ST={i for i in range(len(P)) if i>970 or C[i] in('keycap','gasket','plate','mainboard')}-U-SC-HB
K=lambda i:(np.asarray(P[i][0]).min(0).round(1).tolist(),np.asarray(P[i][0]).max(0).round(1).tolist())
print(len(ST),'cables',[(i,C[i],K(i)) for i in(27,28,29,32,1373)])
import collections;print(collections.Counter(C[i] for i in ST));print('not moved, other',[(i,K(i)) for i in range(len(P)) if i not in ST and C[i]=='other'][:40])
Q=[]
for i,(v,f) in enumerate(P):
    v=np.asarray(v,float).copy()
    if i in ST:v[:,0]-=.38
    elif i in(27,28,29):   # ribbon cables: the end at the mainboard moves, the far end stays
        a,b=v[:,0].min(),v[:,0].max();t=(v[:,0]-a)/(b-a);v[:,0]-=.38*({27:1-0*t,28:1-t,29:t}[i])
    Q.append((v,f))
pickle.dump(Q,open('r11/parts68.pkl','wb'));pickle.dump(sorted(ST),open('r11/moved.pkl','wb'))
