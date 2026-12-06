# Lists GND copper groups cut off from the main pour (pads they hold, bbox). usage: gnd_islands.py fill.json (from export_fill.py)
import json,sys
from shapely.geometry import Polygon,LineString,Point
from shapely.ops import unary_union
d=json.load(open(sys.argv[1]))
items=[]
for L in 'FB':
    for p in d['fill'].get(L,[]): items.append((L,Polygon(p['o'],p['h']),'zone'))
for t in d['tracks']: items.append((t[5],LineString([(t[0],t[1]),(t[2],t[3])]).buffer(t[4]/2),'track'))
for r,L,pts in d['pads']: items.append((L,Polygon(pts),r))
vias=[Point(v[0],v[1]).buffer(v[2]/2) for v in d['vias']]
n=len(items); par=list(range(n+len(vias)))
def f(a):
    while par[a]!=a: par[a]=par[par[a]]; a=par[a]
    return a
from shapely.strtree import STRtree
geoms=[g for _,g,_ in items]+vias; lay=[l for l,_,_ in items]+['V']*len(vias)
tree=STRtree(geoms)
for i,g in enumerate(geoms):
    for j in tree.query(g):
        j=int(j)
        if j<=i: continue
        if (lay[i]==lay[j] or lay[i]=='V' or lay[j]=='V') and g.intersects(geoms[j]): par[f(i)]=f(j)
# PTH pads: pads with both layers same ref -> join
byref={}
for i,(L,g,r) in enumerate(items):
    if r not in ('zone','track'): byref.setdefault(r,[]).append(i)
for r,ii in byref.items():
    for a in ii[1:]: par[f(a)]=f(ii[0])
from collections import defaultdict
grp=defaultdict(list)
for i in range(len(geoms)): grp[f(i)].append(i)
main=max(grp,key=lambda k: sum(geoms[i].area for i in grp[k] if i<n and items[i][2]=='zone'))
for k,v in grp.items():
    if k==main: continue
    zs=[i for i in v if i<n and items[i][2]=='zone']; ps=sorted({items[i][2] for i in v if i<n and items[i][2] not in('zone','track')})
    b=unary_union([geoms[i] for i in v]).bounds
    print('GROUP area %.1f'%sum(geoms[i].area for i in zs),'bbox',[round(x,1) for x in b],'pads',ps[:10],'nz',len(zs))
