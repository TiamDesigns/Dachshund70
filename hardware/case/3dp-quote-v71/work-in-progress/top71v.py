import sys;sys.path.insert(0,'r7');from top71b import *
NR=float(sys.argv[5]);act();mode=sys.argv[3]
for n,f,d,s in WL:
    t=2.58 if n=='B6' else TH;fil(f'v71_T_StopNose_{n}',[(f,61.7*s,5.),(f+.4*d,61.7*s,3.85)]+([] if n=='F1' else [(f+d*t,61.7*s,5.)]),NR)
fil('v71_T_StopBossV',[(-154.98,64.49,5.45),(-46.38,65.02,5.45),(61.12,64.41,5.45)],.8)
RC=float(sys.argv[4]);RL=.7
if 'c' in mode:
    for n,f,d,s in WL:fil(f'v71_T_StopCeiling_{n}',[(f,64.3*s,7.595)],RC)
if 'o' in mode:
    for n,f,d,s in WL:
        if n in('B2','B4','F2','F3','F4','F5','F6'):fil(f'v71_T_StopRootOut_{n}',[(f+d*TH,(66.55 if s>0 else 66.45)*s,5.)],.8)
if 'r' in mode:
    for n,f,d,s in WL:fil(f'v71_T_StopRoot_{n}',[(f,(66.85 if s>0 else 66.75)*s,5.)],.8)
if 'l' in mode:
    for n,f,d,s in WL:fil(f'v71_T_StopLeadIn_{n}',[(f,64.3*s,3.3)],RL)
if 'x' in mode:
    for n,f,d,s in WL:
        u=TIP[n]-d*3.75;v=(66.5-PV+.8) if s>0 else -(66.4-PV+.8)
        st.append(('solid.cylinder',dict(radius=.8,height=3.3,base=W(u,v,4.4),axis=N.tolist(),operation='join',name=f'v71_T_SideRib_{n}')))
        st.append(('solid.cone',dict(radius=.15,top_radius=.8,height=1.1,base=W(u,v,3.3),axis=N.tolist(),operation='join',name=f'v71_T_SideRibLeadIn_{n}')))
go('t71v'+mode+sys.argv[4],sys.argv[1],sys.argv[2],[sys.argv[2][:-3]+'.step'])
