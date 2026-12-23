"""Fixed copper for the RP2350B block (rev 3.4), written as the router's pre-routes.

usage: mcu_pre.py geom.json pre.json
mcu_copper.json holds the block's hand-checked copper from rev 3.3, relative to U1's centre: the core regulator
(L1, C9, C10, C27, R11, laid out like Raspberry Pi's minimal board), the +1V1 net and the +3V3 / GND links
between the chip and the decoupling capacitors that moved with it;
'hand' adds the QSPI bus to the flash and the USB pair to R1/R2 (KiCad mm), planar on the back. The exposed pad's ground vias are added here.
Any piece that would come too close to another net's copper or a hole is an error, not dropped silently.
"""
import json, os, sys
from shapely.geometry import LineString, Point, Polygon
from shapely.ops import unary_union
from shapely.strtree import STRtree
HERE = os.path.dirname(os.path.abspath(__file__))
g = json.load(open(sys.argv[1])); d = json.load(open(os.path.join(HERE, 'mcu_copper.json')))
u = json.load(open(os.path.join(HERE, 'place_mcu.json')))['U1']
R = lambda v: round(v, 3)
tracks = [[R(a + u[0]), R(b + u[1]), R(c + u[0]), R(e + u[1]), w, L, n] for a, b, c, e, w, L, n in d['tracks']]
for L, w, n, pts in d['hand']:
    tracks += [[*a, *b, w, L, n] for a, b in zip(pts, pts[1:])]
vias = [[R(x + u[0]), R(y + u[1]), n] for x, y, n in d['vias']]
vias += [[R(u[0] + x), R(u[1] + y), 'GND'] for x, y in ((0, 0), (-1.2, -1.2), (1.2, -1.2), (-1.2, 1.2), (1.2, 1.2))]
items = [(LineString([t[:2], t[2:4]]).buffer(t[4] / 2), {t[5]}, t[6]) for t in tracks]
items += [(Point(v[:2]).buffer(0.3), {0, 1}, v[2]) for v in vias]
bad = 0
for p in g['pads']:
    if p['drill']:
        h = Point(p['x'], p['y']).buffer(p['drill'] / 2)
        for s, L, n in items:
            if s.distance(h) < 0.25: print('hole', p['ref'], n, s.centroid); bad += 1
    for L, polys in p['poly'].items():
        q = unary_union([Polygon(x) for x in polys if len(x) > 2])
        for s, LL, n in items:
            if int(L) in LL and n != p['net'] and s.distance(q) < 0.147:
                print('pad', p['ref'], p['num'], p['net'], n, [round(v, 2) for v in s.bounds], round(s.distance(q), 3)); bad += 1
for i, (s, L, n) in enumerate(items):
    for s2, L2, n2 in items[i + 1:]:
        if n != n2 and L & L2 and s.distance(s2) < 0.147: print('copper', n, n2, [round(v, 2) for v in s.bounds]); bad += 1
if bad and '--force' not in sys.argv: raise SystemExit('%d clearance problems' % bad)
json.dump({'tracks': tracks, 'vias': vias}, open(sys.argv[2], 'w'))
print(len(tracks), 'tracks', len(vias), 'vias fixed')
