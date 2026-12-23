"""Straightens the router's 0.1 mm sawtooth runs (its way of going against a layer's preferred direction).

usage: smooth.py geom.json routes.json out.json     A run is replaced only if the straight one keeps 0.155 mm to
every other net's copper and 0.255 mm to every hole, and only between points where nothing else joins it."""
import json, math, sys
from collections import defaultdict
from shapely.geometry import LineString, Point, Polygon
from shapely.ops import unary_union
from shapely.strtree import STRtree
g, r = (json.load(open(p)) for p in sys.argv[1:3]); P06 = ('GND', '+3V3', '+1V1', 'VBUS')
K = lambda x, y: (round(x, 2), round(y, 2))
obs = [(unary_union([Polygon(a) for a in ps if len(a) > 2]), int(L), p['net']) for p in g['pads'] for L, ps in p['poly'].items()]
obs += [(LineString([t[:2], t[2:4]]).buffer(t[4] / 2), t[5], t[6]) for t in r['tracks']]
obs += [(Point(v[:2]).buffer(0.3 if v[2] in P06 else 0.25), L, v[2]) for v in r['vias'] for L in (0, 1)]
holes = [Point(p['x'], p['y']).buffer(p['drill'] / 2) for p in g['pads'] if p['drill']]
T, TH = STRtree([o[0] for o in obs]), STRtree(holes)
def clear(pts, w, L, n):
    s = LineString(pts).buffer(w / 2)
    if any(holes[k].distance(s) < 0.255 for k in TH.query(s.buffer(0.3))): return False
    return all(obs[k][2] == n or obs[k][1] != L or obs[k][0].distance(s) >= 0.155 for k in T.query(s.buffer(0.2)))
at = defaultdict(list); fixed = {K(v[0], v[1]) for v in r['vias']}
for i, t in enumerate(r['tracks']):
    for a in (t[:2], t[2:4]): at[(t[5], t[6]) + K(*a)].append(i)
small = lambda t: abs(math.hypot(t[2] - t[0], t[3] - t[1]) - 0.1414) < 0.002
dead, new, used = set(), [], set()
for i, t in enumerate(r['tracks']):
    if i in used or not small(t): continue
    L, n, w = t[5], t[6], t[4]; chain = [K(*t[:2]), K(*t[2:4])]; ids = [i]; used.add(i)
    for end in (1, 0):                      # grow both ways while the steps alternate
        while True:
            a, b = (chain[-2], chain[-1]) if end else (chain[1], chain[0]); js = [j for j in at[(L, n) + b] if j != ids[-1 if end else 0]]
            if len(js) != 1 or b in fixed or js[0] in used or not small(r['tracks'][js[0]]) or r['tracks'][js[0]][4] != w: break
            u = r['tracks'][js[0]]; c = K(*u[2:4]) if K(*u[:2]) == b else K(*u[:2]); d1 = (b[0] - a[0], b[1] - a[1]); d2 = (c[0] - b[0], c[1] - b[1])
            if abs(d1[0] * d2[0] + d1[1] * d2[1]) > 0.002: break      # a right-angle turn is a tooth
            if end: chain.append(c); ids.append(js[0])
            else: chain.insert(0, c); ids.insert(0, js[0])
            used.add(js[0])
    if len(ids) < 3: continue
    A, B = chain[0], chain[-1]; h = abs(A[0] - B[0]) > abs(A[1] - B[1]); ways = []
    lo, hi = sorted({p[1 if h else 0] for p in chain})[0], sorted({p[1 if h else 0] for p in chain})[-1]
    if hi - lo > 0.12: continue
    sg = 0.1 if (B[0] - A[0] if h else B[1] - A[1]) > 0 else -0.1
    for lv in (A[1 if h else 0], B[1 if h else 0], lo, hi):           # run along one edge of the teeth
        p = [A]; a2 = (A[0] + sg, lv) if h else (lv, A[1] + sg); b2 = (B[0] - sg, lv) if h else (lv, B[1] - sg)
        if A[1 if h else 0] != lv: p.append(a2)
        if B[1 if h else 0] != lv: p.append(b2)
        ways.append(p + [B])
    for p in ways:
        if clear(p, w, L, n):
            dead |= set(ids); new += [[*a, *b, w, L, n] for a, b in zip(p, p[1:])]; break
r['tracks'] = [t for i, t in enumerate(r['tracks']) if i not in dead] + new
json.dump(r, open(sys.argv[3], 'w')); print('sawtooth pieces', len(dead), '->', len(new))
