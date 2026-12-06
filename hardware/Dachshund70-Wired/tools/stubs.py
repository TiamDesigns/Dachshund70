"""Straight escape stubs from the edge connectors' signal pins (fixed copper for the router).

The router leaves a pad from whichever corner is nearest its target, so a diagonal from one pin of a fine-pitch
connector can wall in the next pin. A short straight track from each signal pin towards the board (−x, the
connectors' mouths face +x) keeps the escapes parallel.
usage: stubs.py geom.json stubs.json [REF ...]   (default J1 J4 J5)
"""
import json, sys
g = json.load(open(sys.argv[1])); refs = set(sys.argv[3:] or ['J1', 'J4', 'J5'])
LEN, W = 1.6, 0.15
tracks = []
for p in g['pads']:
    if p['ref'] not in refs or p['num'] == 'MP' or not p['net'] or p['net'] in ('GND',) or p['net'].startswith('unconnected'):
        continue
    xs = [q[0] for polys in p['poly'].values() for poly in polys for q in poly]
    x0 = min(xs)
    tracks.append([round(p['x'], 4), round(p['y'], 4), round(x0 - LEN, 4), round(p['y'], 4), W, 1, p['net']])
json.dump({'tracks': tracks, 'vias': []}, open(sys.argv[2], 'w'))
print(len(tracks), 'stubs')
