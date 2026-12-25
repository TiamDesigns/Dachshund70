import sys;sys.path.insert(0,'r7');from top71b import *
act();r=float(sys.argv[3]);ch=sys.argv[4]=='1'
for n,f,d,s in WL:
    u=TIP[n]-d*3.75;w=(66.85 if s>0 else 66.75);c=(66.5-PV+.8) if s>0 else (66.4-PV+.8);h=(.64-(c-w)**2)**.5
    st.append(('solid.fillet',dict(edges=[W(u-h,w*s,5.5),W(u+h,w*s,5.5)],radius=r,name=f'v71_T_SideRibRoot_{n}',**({} if ch else {'tangent_chain':False}))))
go('t71y'+sys.argv[5],sys.argv[1],sys.argv[2],[sys.argv[2][:-3]+'.step'])
