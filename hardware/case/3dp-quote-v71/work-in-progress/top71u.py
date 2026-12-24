import sys;sys.path.insert(0,'r7');from top71b import *
act()
box('v71_T_KnobNotchFill',179.3,181.6,63.2,65.6,6.25,8.4,'join')
if sys.argv[3]=='f':fil('v71_T_KnobNotchR',[(179.6,63.2,7.2)],.5)
go('t71u'+sys.argv[3],sys.argv[1],sys.argv[2],[sys.argv[2][:-3]+'.step'])
