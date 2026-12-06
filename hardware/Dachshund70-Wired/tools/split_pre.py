# Splits geom.json copper into fixed pre copper and rippable nets for router.py. usage: split_pre.py net1,net2 prefix
# (writes <prefix>pre.json and <prefix>ex.json; GND links: NOPRETREE=1 RIPEX=1 MAXRIP=8 MARGS=40 router.py geom order out pre ex)
import json,sys
g=json.load(open(sys.argv[3] if len(sys.argv)>3 else 'geom.json')); R=set(sys.argv[1].split(','))
pre={'tracks':[[a,b,c,d,w,L,n] for a,b,c,d,w,L,n in g['tracks'] if L in(0,1) and n not in R],'vias':[[x,y,n] for x,y,w,n in g['vias'] if n not in R]}
ex={'tracks':[[a,b,c,d,w,L,n] for a,b,c,d,w,L,n in g['tracks'] if L in(0,1) and n in R],'vias':[[x,y,n] for x,y,w,n in g['vias'] if n in R]}
json.dump(pre,open(sys.argv[2]+'pre.json','w'));json.dump(ex,open(sys.argv[2]+'ex.json','w'))
