"""LED_5V rails and trunks for the 2-layer board (fixed copper the router builds on).

A rail per key row on the front copper, 11 mm below the row's key centres (row 4: 7.675 mm, above the MCU's
fan-out), between the stabiliser holes and the next row's socket holes, plus a trunk down the left edge (the right
edge carries the connectors; the router joins the rails there).
Wherever a rail would come too close to a hole, cutout or other copper it is cut, and the router joins the pieces.
usage: rails.py geom.json pre.json
"""
import json, sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from shapely.geometry import LineString, Point, Polygon
from shapely.ops import unary_union
from layout import Y0, U, EDGE_L, EDGE_R

RAIL_W, TRUNK_W = 0.8, 1.0
CLR, HOLE_CLR, CUT_CLR, EDGE_CLR = 0.2, 0.3, 0.35, 0.55   # a little over the router's own, for margin
g = json.load(open(sys.argv[1]))
NET = 'LED_5V'
obs = []
for p in g['pads']:
    if p.get('npth') or (p['drill'] and not p['layers']):
        obs.append(Point(p['x'], p['y']).buffer(p['drill'] / 2 + HOLE_CLR)); continue
    if p['net'] == NET: continue
    if 0 in p['layers'] or '0' in p['poly']:
        for poly in p['poly'].get('0', p['poly'].get(0, [])):
            if len(poly) > 2: obs.append(Polygon(poly).buffer(CLR))
for h in g['holes']:
    obs.append(Polygon(h).buffer(CUT_CLR))
board = Polygon(g['outline'][0]).buffer(-EDGE_CLR)
OB = unary_union(obs)

rows = [Y0 + 0.5 * U + 11.0] + [Y0 + (r + 0.75) * U + 11.0 for r in range(1, 4)] + [Y0 + 4.75 * U + 7.675]
xL, xR = EDGE_L + 1.6, EDGE_R - 1.2
tracks = []
def lay(line, w):
    keep = line.difference(OB.buffer(w / 2)).intersection(board.buffer(-w / 2))
    parts = [keep] if keep.geom_type == 'LineString' else list(getattr(keep, 'geoms', []))
    for s in parts:
        if s.length < 1.0: continue
        (x1, y1), (x2, y2) = s.coords[0], s.coords[-1]
        tracks.append([round(x1, 3), round(y1, 3), round(x2, 3), round(y2, 3), w, 0, NET])
for y in rows:
    lay(LineString([(xL, y), (xR, y)]), RAIL_W)
lay(LineString([(xL, rows[0]), (xL, rows[4])]), TRUNK_W)
# The row-4 rail meets the left Shift's stabiliser holes: two U-shaped detours under them keep the rail whole,
# so the left trunk is fed straight from Q1 instead of the long way round through the other rows.
BRIDGES = [[(26.0, 138.163), (26.0, 141.663), (33.0, 141.663), (33.0, 138.163)],
           [(50.2, 138.163), (50.2, 141.663), (56.6, 141.663), (56.6, 138.163)]]
for b_ in BRIDGES:
    for (x1, y1), (x2, y2) in zip(b_, b_[1:]):
        tracks.append([x1, y1, x2, y2, RAIL_W, 0, NET])
json.dump({'tracks': tracks, 'vias': []}, open(sys.argv[2], 'w'))
print(len(tracks), 'rail pieces', round(sum(((t[2]-t[0])**2+(t[3]-t[1])**2)**.5 for t in tracks)), 'mm')
