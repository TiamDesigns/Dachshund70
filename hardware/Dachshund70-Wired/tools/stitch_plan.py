"""One GND via per cut-off pour area (no via grid), from the filled pours. 

usage: stitch_plan.py geom.json routes.json fill.json out.json     (fill.json from export_fill.py; out for addcu.py)
Islands of the two pours are joined through the GND vias and plated holes; each island still apart from the main pour
gets a via where it overlaps the main pour on the other layer, or where the other layer has room and the pour will
reach it, or as a last resort a via with a short 0.25 mm track on the other layer. Prints the islands it can't join that
hold a GND pad; empty ones are removed by finalfill.py. Repeat (refilling between) until it plans nothing.
"""
import json, math, sys
from shapely.geometry import LineString, Point, Polygon
from shapely.ops import nearest_points, unary_union
from shapely.strtree import STRtree
geom, routes, fill = (json.load(open(p)) for p in sys.argv[1:4]); L2 = ('F', 'B')
isl = [(L, Polygon(q['o'], q['h']).buffer(0)) for L in L2 for q in fill['fill'][L] if len(q['o']) > 2]
trees = {L: STRtree([p for l, p in isl if l == L]) for L in L2}; idx = {L: [i for i, (l, _) in enumerate(isl) if l == L] for L in L2}
def at(L, p): return [idx[L][k] for k in trees[L].query(p, predicate='intersects')]
par = list(range(len(isl)))
def find(a):
    while par[a] != a: par[a] = par[par[a]]; a = par[a]
    return a
def join(ids):
    for a in ids[1:]: par[find(a)] = find(ids[0])
pth = [p for p in geom['pads'] if p['net'] == 'GND' and p['drill'] and p['layers']]
for x, y in [v[:2] for v in fill['vias']] + [(p['x'], p['y']) for p in pth]:
    c = Point(x, y).buffer(0.32); join(at('F', c) + at('B', c))
for x1, y1, x2, y2, w, L in fill['tracks']: join(at(L, LineString([(x1, y1), (x2, y2)]).buffer(w / 2 + 0.01)))
for ref, L, poly in fill['pads']: join(at(L, Polygon(poly).buffer(0.01)))
groups = {}
for i in range(len(isl)): groups.setdefault(find(i), []).append(i)
main = max(groups, key=lambda g: sum(isl[i][1].area for i in groups[g]))
M = {L: unary_union([isl[i][1] for i in groups[main] if isl[i][0] == L]) for L in L2}; Msafe = {L: M[L].buffer(-0.36) for L in L2}
P06 = ('GND', '+3V3', '+1V1', 'VBUS')
obst = {L: [] for L in L2}; holes = []
for x1, y1, x2, y2, w, L, n in routes['tracks']:
    if n != 'GND': obst[L2[L]].append(LineString([(x1, y1), (x2, y2)]).buffer(w / 2))
for v in routes['vias']:
    holes.append(Point(v[:2]).buffer(0.15))
    if v[2] != 'GND': [obst[L].append(Point(v[:2]).buffer(0.3 if v[2] in P06 else 0.25)) for L in L2]
holes += [Point(v[:2]).buffer(0.15) for v in fill['vias']]
pads = []
for p in geom['pads']:
    if p['drill']: holes.append(Point(p['x'], p['y']).buffer(p['drill'] / 2))
    for k, polys in p['poly'].items():
        q = unary_union([Polygon(a) for a in polys if len(a) > 2])
        if p['net'] != 'GND': obst[L2[int(k)]].append(q)
        pads.append(q)
edge = Polygon(geom['outline'][0]).buffer(-0.85)
to, th, tp = {L: STRtree(obst[L]) for L in L2}, STRtree(holes), STRtree(pads)
def grown(tree, items, area, d): return unary_union([items[k].buffer(d) for k in tree.query(area.buffer(d + 0.1))])
def big(g):
    ps = [q for q in getattr(g, 'geoms', [g]) if q.geom_type == 'Polygon' and q.area > 1e-5]
    return max(ps, key=lambda q: q.area) if ps else None
gpads = [(r, L, Polygon(q)) for r, L, q in fill['pads']]
new = {'tracks': [], 'vias': []}; left = []
for g, mem in groups.items():
    if g == main: continue
    done = False
    for kind in ('over', 'room', 'bridge'):
        for i in sorted(mem, key=lambda i: -isl[i][1].area):
            L, p = isl[i]; o = L2[L == 'F']; a = p.buffer(-0.36)
            if a.is_empty: continue
            a = a.intersection(edge).difference(grown(th, holes, a, 0.42)).difference(grown(tp, pads, a, 0.31))
            if kind == 'over': a = a.intersection(Msafe[o])
            else:
                a = a.difference(grown(to[o], obst[o], a, 0.52))
                if kind == 'room': a = a.intersection(M[o].buffer(0.25))
            q = big(a)
            if q is None: continue
            c = q.representative_point()
            if kind == 'bridge':
                best = None
                free = grown(to[o], obst[o], q.buffer(3.2), 0.33)
                for s in [c] + [Point(z) for z in q.simplify(0.05).exterior.coords]:
                    for t in range(48):
                        for r in (0.6, 0.9, 1.2, 1.6, 2.0, 2.5, 3.0):
                            e = Point(s.x + r * math.cos(t * math.pi / 24), s.y + r * math.sin(t * math.pi / 24))
                            if best and r >= best[0]: break
                            if Msafe[o].contains(e) and not LineString([s, e]).intersects(free): best = (r, s, e); break
                if not best: continue
                c = best[1]; e = best[2]; new['tracks'].append([round(c.x, 3), round(c.y, 3), round(e.x, 3), round(e.y, 3), 0.25, 1 if o == 'B' else 0, 'GND'])
            new['vias'].append([round(c.x, 3), round(c.y, 3), 'GND']); holes.append(c.buffer(0.15)); th = STRtree(holes); done = True; break
        if done: break
    if not done:
        ps = [r for r, L, q in gpads if any(isl[i][0] == L and isl[i][1].buffer(0.02).intersects(q) for i in mem)]
        if ps: left.append((ps, [round(v, 1) for v in isl[mem[0]][1].bounds]))
print('islands', len(groups) - 1, 'vias planned', len(new['vias']), 'bridges', len(new['tracks']), 'pads left on islands', left)
new['main'] = {L: [[list(isl[i][1].exterior.coords), [list(h.coords) for h in isl[i][1].interiors]] for i in groups[main] if isl[i][0] == L and isl[i][1].geom_type == 'Polygon'] for L in L2}   # for gnd_link.py
json.dump(new, open(sys.argv[4], 'w'))
