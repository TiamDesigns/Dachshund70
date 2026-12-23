"""Routes a short ground link from each boxed-in GND pad to the main pour, moving neighbouring tracks where needed.

usage: gnd_link.py geom.json pre.json routes.json st.json out_pre.json out_routes.json REF [REF ...]
(st.json: stitch_plan.py's last output.) The links join the fixed copper (out_pre.json); pour and stitch again after.
"""
import json, math, os, subprocess, sys, tempfile
from shapely.geometry import Polygon, box
from shapely.ops import unary_union
geom, pre_p, routes_p, fill_p, opre, orout = sys.argv[1:7]; HERE = os.path.dirname(os.path.abspath(__file__)); tmp = tempfile.mkdtemp()
SECTOR = int(os.environ.get('SECTOR', 0))      # 1-6: only aim into that 60 degree sector (clockwise from +x), to try other ways out
fill = json.load(open(fill_p)); pre = json.load(open(pre_p)); rt = json.load(open(routes_p))
main = {L: unary_union([Polygon(o, h).buffer(0) for o, h in fill['main'][L]]) for L in 'FB'}
pos = {p['ref']: (p['x'], p['y']) for p in json.load(open(geom))['pads'] if p['net'] == 'GND'}
for ref in sys.argv[7:]:
    x, y = pos[ref]; best = None
    for L, k in (('F', 0), ('B', 1)):          # the nearest 0.8 mm square that lies well inside the main pour
        safe = main[L].buffer(-0.2)
        for i in range(-60, 61):
            for j in range(-60, 61):
                cx, cy = x + i * 0.2, y + j * 0.2; d = (i * i + j * j) ** 0.5
                if SECTOR and int((math.degrees(math.atan2(j, i)) % 360) // 60) + 1 != SECTOR: continue
                if (best is None or d < best[0]) and safe.contains(box(cx - .4, cy - .4, cx + .4, cy + .4)): best = (d, [cx - .4, cy - .4, cx + .4, cy + .4, k])
    json.dump(pre, open(tmp + '/pre.json', 'w')); json.dump(rt, open(tmp + '/ex.json', 'w')); json.dump([['GND', [ref], best[1]]], open(tmp + '/o.json', 'w'))
    r = subprocess.run([sys.executable, HERE + '/router.py', geom, tmp + '/o.json', tmp + '/r.json', tmp + '/pre.json', tmp + '/ex.json'],
                       capture_output=True, text=True, env=dict(os.environ, MAXRIP='20', HISTW='10', RIPEX='1'))
    if r.returncode: raise SystemExit(r.stderr[-600:])
    res = json.load(open(tmp + '/r.json')); print(ref, [round(v, 1) for v in best[1]], [l for l in r.stdout.split('\n') if 'rips' in l or 'FAIL' in l])
    if res['fails']: print(ref, 'not linked, left as it was'); continue
    for k in ('tracks', 'vias'):
        pre[k] += [t for t in res[k] if t[-1] == 'GND']; rt[k] = [t for t in res[k] if t[-1] != 'GND']
rt['fails'] = []
json.dump(pre, open(opre, 'w')); json.dump(rt, open(orout, 'w'))
