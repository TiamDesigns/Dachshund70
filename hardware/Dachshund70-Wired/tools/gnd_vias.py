"""Fixed GND vias beside the ground pads round the RP2350B, added to the router's pre-routes.

The GND pours are the board's ground, but tracks round the MCU can wall a cap's ground pad into a pour island
on its own layer. A via beside every ground pad there (and a short stub to it) ties the pad to the other layer's
pour too, before any signal is routed. Each via goes where it clears every other net's pad, hole and rail.
usage: gnd_vias.py geom.json pre.json [REF ...]   (adds to pre.json in place; only those parts if named)
"""
import json, sys, math
from shapely.geometry import Point, Polygon, LineString
from shapely.ops import unary_union
g = json.load(open(sys.argv[1])); pre = json.load(open(sys.argv[2])); ONLY = set(sys.argv[3:])
CX, CY, RX, RY = 179.0, 147.4, 17.0, 13.0          # the MCU block
VIA_R, CLR, HOLE_CLR, STUB = 0.3, 0.2, 0.3, 0.3
obs = []
for p in g['pads']:
    if p['drill']:
        obs.append(Point(p['x'], p['y']).buffer(p['drill'] / 2 + HOLE_CLR))
    if p['net'] == 'GND': continue
    for L, polys in p['poly'].items():
        for poly in polys:
            if len(poly) > 2: obs.append(Polygon(poly).buffer(CLR))
for x1, y1, x2, y2, w, L, n in pre['tracks']:
    if n != 'GND': obs.append(LineString([(x1, y1), (x2, y2)]).buffer(w / 2 + CLR))
for x, y, n in pre['vias']:
    obs.append(Point(x, y).buffer(VIA_R + CLR))
OB = unary_union(obs)
added = 0
for p in g['pads']:
    if p['net'] != 'GND' or p['drill'] or (not ONLY and (abs(p['x'] - CX) > RX or abs(p['y'] - CY) > RY)): continue
    if p['ref'] == 'U1' or (ONLY and p['ref'] not in ONLY): continue                     # the exposed pad gets its own vias
    L = p['layers'][0]
    pad = unary_union([Polygon(q) for q in p['poly'][str(L)] if len(q) > 2]) if str(L) in p['poly'] else \
        unary_union([Polygon(q) for q in p['poly'][L] if len(q) > 2])
    best = None
    for r in (0.0, 0.5, 0.7, 0.9, 1.1, 1.4):
        for k in range(16):
            a = 2 * math.pi * k / 16
            vx, vy = p['x'] + r * math.cos(a), p['y'] + r * math.sin(a)
            # nearest point of the pad to the via: the stub runs from there
            v = Point(vx, vy)
            if r and pad.contains(v): continue
            if r == 0 and not pad.buffer(-0.29).contains(v): continue      # via in pad only if it fits inside
            stub = LineString([(p['x'], p['y']), (vx, vy)]).buffer(STUB / 2)
            if OB.intersects(v.buffer(VIA_R)) or OB.intersects(stub.difference(pad)):
                continue
            best = (vx, vy); break
        if best: break
    if not best:
        print('no via spot for', p['ref'], p['num']); continue
    vx, vy = round(best[0], 3), round(best[1], 3)
    if (vx, vy) != (p['x'], p['y']):
        pre['tracks'].append([round(p['x'], 3), round(p['y'], 3), vx, vy, STUB, L, 'GND'])
    pre['vias'].append([vx, vy, 'GND'])
    OB = OB.union(Point(vx, vy).buffer(VIA_R * 2 + CLR)).union(LineString([(p['x'], p['y']), (vx, vy)]).buffer(STUB / 2 + CLR))
    added += 1
json.dump(pre, open(sys.argv[2], 'w'))
print('GND vias', added)
