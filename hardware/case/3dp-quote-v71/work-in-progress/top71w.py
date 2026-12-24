import sys;sys.path.insert(0,'r7');from top71b import *
act();ri=float(sys.argv[3]);ro=float(sys.argv[4]);ch=sys.argv[5]=='1'
def fl(name,p,r):st.append(('solid.fillet',dict(edges=[W(*p)],radius=r,name=name,**({} if ch else {'tangent_chain':False}))))
for n,f,d,s in WL:
    if ri:fl(f'v71_T_StopRoot_{n}',(f,(66.85 if s>0 else 66.75)*s,4.5),ri)
    if ro and n in('B2','B4','F2','F3','F4','F5','F6'):fl(f'v71_T_StopRootOut_{n}',(f+d*TH,(66.55 if s>0 else 66.45)*s,4.5),ro)
go('t71w'+sys.argv[6],sys.argv[1],sys.argv[2],[sys.argv[2][:-3]+'.step'])
