import sys;sys.path.insert(0,'r7');from top71b import *
act();k=sys.argv[1];inp,out=sys.argv[2],sys.argv[3]
if k=='v':
    r=float(sys.argv[4])
    fil('v71_T_StopBossV',[(-154.98,64.49,5.45),(-46.38,65.02,5.45),(61.12,64.41,5.45)],.8)
    fil('v71_T_BossUnderStop',[(-153.459,-66.75,1.65),(-45.452,66.85,1.65),(62.648,66.85,1.65)],.5)
    fil('v71_T_BossCorners',[(-54.841,-66.75,3.8),(-45.359,-66.75,3.8),(161.11,-66.75,3.8),(-54.748,66.85,3.8),(53.352,66.85,3.8),(161.452,66.85,3.12),(53.259,-66.75,3.8),(62.741,-66.75,3.8)],r)
if k=='c':
    fil('v71_T_CeilingEdge',[(-7.5,66.85,7.595),(0,-66.75,7.595),(96,66.85,7.595),(-120.12,66.85,7.595),(114.87,-66.75,7.595),(-120.12,-66.75,7.595)],float(sys.argv[4]))
if k=='r':
    for n,f,d,s in WL:
        u=TIP[n]-d*3.75;v=(66.5-PV+.8) if s>0 else -(66.4-PV+.8)
        st.append(('solid.cylinder',dict(radius=.8,height=3.3,base=W(u,v,4.4),axis=N.tolist(),operation='join',name=f'v71_T_SideRib_{n}')))
        st.append(('solid.cone',dict(radius=.15,top_radius=.8,height=1.1,base=W(u,v,3.3),axis=N.tolist(),operation='join',name=f'v71_T_SideRibLeadIn_{n}')))
go('f'+k+out[4:-3],inp,out,[out[:-3]+'.stl'])
