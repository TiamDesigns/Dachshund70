import sys;sys.path.insert(0,'r7');from top71b import *
act();r=float(sys.argv[3])
fil('v71_T_StopRootOutFront',[(x,-66.45,5.2) for x in(-86.13,-38.88,38.12,80.12,148.97)],r)
if sys.argv[4]=='6':fil('v71_T_StopRootOutB6',[(130.6,66.55,4.78)],r)
go('t71z'+sys.argv[5],sys.argv[1],sys.argv[2],[sys.argv[2][:-3]+'.step'])
