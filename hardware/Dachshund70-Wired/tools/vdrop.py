"""LED_5V voltage drop on the routed copper (tracks and vias only; the GND return is in the pours).

usage: kpy python3 vdrop.py export <board> <out.json>    (KiCad python: dumps LED_5V copper)
       python3 vdrop.py solve <out.json> [amps]            (numpy/scipy: solves the resistor network)
Each LED draws amps/100 at its pad 3; the source is Q1's drain. 1 oz copper (35 um), 20 C.
"""
import sys, json
if sys.argv[1] == 'export':
    import pcbnew
    b = pcbnew.LoadBoard(sys.argv[2]); T = pcbnew.ToMM
    out = {'tracks': [], 'vias': [], 'pads': []}
    for t in b.GetTracks():
        if t.GetNetname() != 'LED_5V': continue
        if t.GetClass() == 'PCB_VIA':
            out['vias'].append([T(t.GetPosition().x), T(t.GetPosition().y)])
        else:
            out['tracks'].append([T(t.GetStart().x), T(t.GetStart().y), T(t.GetEnd().x), T(t.GetEnd().y), T(t.GetWidth()),
                                  0 if t.GetLayer() == pcbnew.F_Cu else 1])
    for f in b.GetFootprints():
        for p in f.Pads():
            if p.GetNetname() == 'LED_5V':
                bb = p.GetBoundingBox()
                out['pads'].append([f.GetReference(), p.GetNumber(), T(p.GetPosition().x), T(p.GetPosition().y),
                                    T(bb.GetWidth()) / 2, T(bb.GetHeight()) / 2, [0, 1] if p.HasHole() else [0 if p.IsOnLayer(pcbnew.F_Cu) else 1]])
    json.dump(out, open(sys.argv[3], 'w')); sys.exit()

import numpy as np
from scipy.sparse import lil_matrix
from scipy.sparse.linalg import spsolve
d = json.load(open(sys.argv[2])); I = float(sys.argv[3]) if len(sys.argv) > 3 else 1.9
RHO, TH = 1.72e-8, 35e-6
nodes = {}
def node(x, y, L):
    k = (round(x, 2), round(y, 2), L)
    if k not in nodes: nodes[k] = len(nodes)
    return nodes[k]
edges = []
def join(a, b): edges.append((a, b, 1e-6))
TR = d['tracks']
# points where something touches each track: its ends, vias and pads on it, other tracks' ends on it, and
# where another track of the same layer crosses or overlaps it. Each track becomes a chain through its points.
on = [[0.0, 1.0] for _ in TR]
def seg_t(t, x, y):
    x1, y1, x2, y2 = t[:4]; dx, dy = x2 - x1, y2 - y1; ll = dx * dx + dy * dy
    u = 0.0 if ll == 0 else min(1.0, max(0.0, ((x - x1) * dx + (y - y1) * dy) / ll))
    return u, ((x - x1 - u * dx) ** 2 + (y - y1 - u * dy) ** 2) ** 0.5
def at(t, u): return t[0] + u * (t[2] - t[0]), t[1] + u * (t[3] - t[1])
probes = []   # (x, y, layer, radius, kind, id)
for i, t in enumerate(TR):
    probes += [(t[0], t[1], t[5], t[4] / 2, 'end', i), (t[2], t[3], t[5], t[4] / 2, 'end', i)]
for j, (x, y) in enumerate(d['vias']):
    probes += [(x, y, 0, 0.3, 'via', j), (x, y, 1, 0.3, 'via', j)]
for j, p in enumerate(d['pads']):
    for L in p[6]: probes.append((p[2], p[3], L, max(p[4], p[5]), 'pad', j))
links = []   # (track i, u, probe)
for i, t in enumerate(TR):
    xmin, xmax = min(t[0], t[2]) - 2, max(t[0], t[2]) + 2; ymin, ymax = min(t[1], t[3]) - 2, max(t[1], t[3]) + 2
    for pr in probes:
        if pr[2] != t[5] or not (xmin < pr[0] < xmax and ymin < pr[1] < ymax) or (pr[4] == 'end' and pr[5] == i): continue
        u, dist = seg_t(t, pr[0], pr[1])
        if dist <= t[4] / 2 + pr[3] + 0.005:
            if pr[4] == 'pad':      # the pad is a rectangle: check the track's closest point against it
                hx, hy = d['pads'][pr[5]][4:6]; cx, cy = at(t, u)
                if abs(cx - pr[0]) > hx + t[4] / 2 or abs(cy - pr[1]) > hy + t[4] / 2: continue
            on[i].append(u); links.append((i, u, pr))
    # crossings with other tracks of the layer: sample this track every 0.1 mm against the others' centre lines
for i, t in enumerate(TR):
    L = ((t[2] - t[0]) ** 2 + (t[3] - t[1]) ** 2) ** 0.5
    for k, t2 in enumerate(TR):
        if k <= i or t2[5] != t[5]: continue
        if max(t[0], t[2]) + 1 < min(t2[0], t2[2]) or max(t2[0], t2[2]) + 1 < min(t[0], t[2]): continue
        if max(t[1], t[3]) + 1 < min(t2[1], t2[3]) or max(t2[1], t2[3]) + 1 < min(t[1], t[3]): continue
        n = max(2, int(L / 0.1))
        for m in range(n + 1):
            x, y = at(t, m / n); u2, dist = seg_t(t2, x, y)
            if dist <= (t[4] + t2[4]) / 2:
                on[i].append(m / n); on[k].append(u2)
                links.append((i, m / n, ('trk', k, u2))); break
pt_node = {}
def tnode(i, u):
    x, y = at(TR[i], u); return node(x, y, TR[i][5])
for i, t in enumerate(TR):
    us = sorted(set(round(u, 6) for u in on[i])); L = ((t[2] - t[0]) ** 2 + (t[3] - t[1]) ** 2) ** 0.5
    for u0, u1 in zip(us, us[1:]):
        edges.append((tnode(i, u0), tnode(i, u1), RHO * max((u1 - u0) * L, 1e-3) * 1e-3 / (t[4] * 1e-3 * TH)))
for j, (x, y) in enumerate(d['vias']):
    edges.append((node(x, y, 0), node(x, y, 1), 0.001))
for j, p in enumerate(d['pads']):
    n0 = node(p[2], p[3], p[6][0])
    for L in p[6][1:]: join(n0, node(p[2], p[3], L))
for i, u, pr in links:
    a_ = tnode(i, u)
    if pr[0] == 'trk': join(a_, tnode(pr[1], pr[2]))
    elif pr[4] == 'end': join(a_, node(pr[0], pr[1], pr[2]))
    elif pr[4] == 'via': join(a_, node(pr[0], pr[1], pr[2]))
    else: p = d['pads'][pr[5]]; join(a_, node(p[2], p[3], p[6][0]))
N = len(nodes)
G = lil_matrix((N, N)); Iv = np.zeros(N)
for a, b, r in edges:
    g = 1 / r; G[a, a] += g; G[b, b] += g; G[a, b] -= g; G[b, a] -= g
src = [node(p[2], p[3], p[6][0]) for p in d['pads'] if p[0] == 'Q1']
leds = [(p[0], node(p[2], p[3], p[6][0])) for p in d['pads'] if p[0].startswith('LED')]
for _, n in leds: Iv[n] -= I / len(leds)
# fix the source at 0 V
from scipy.sparse.csgraph import connected_components
s = src[0]; G = G.tocsr()
_, lab = connected_components(G, directed=False)
cut = [r for r, n in leds if lab[n] != lab[s]]
if cut: print('NOT CONNECTED to Q1:', cut)
leds = [(r, n) for r, n in leds if lab[n] == lab[s]]
keep = [i for i in range(N) if i != s and lab[i] == lab[s]]
V = np.zeros(N); V[keep] = spsolve(G[keep][:, keep].tocsc(), Iv[keep])
# nodes not connected to the source come out singular/NaN
drop = sorted(((-V[n], r) for r, n in leds), reverse=True)
print('LEDs %d, total %.2f A: worst drop %.3f V (%s), median %.3f V, best %.3f V' % (
    len(leds), I, drop[0][0], drop[0][1], drop[len(drop) // 2][0], drop[-1][0]))
print('worst five', [(r, round(v, 3)) for v, r in drop[:5]])
if '--debug' in sys.argv:
    inv = {v: k for k, v in nodes.items()}
    comp = {}
    for i in range(N): comp.setdefault(lab[i], []).append(inv[i])
    for c, ks in sorted(comp.items(), key=lambda kv: -len(kv[1]))[:4]:
        xs = [k[0] for k in ks]; ys = [k[1] for k in ks]
        print('comp', c, len(ks), 'x %.1f-%.1f y %.1f-%.1f' % (min(xs), max(xs), min(ys), max(ys)), 'src' if c == lab[s] else '')
    a = np.array([inv[i][:2] for i in range(N) if lab[i] == 0]); al = [inv[i] for i in range(N) if lab[i] == 0]
    bpts = [inv[i] for i in range(N) if lab[i] == lab[s]]
    from scipy.spatial import cKDTree
    tr = cKDTree(a)
    best = sorted((tr.query(p[:2])[0], p, al[tr.query(p[:2])[1]]) for p in bpts)[:5]
    for b_ in best: print(b_)
    for k in [(20.6, 79.58, 0), (381.75, 79.58, 0), (20.6, 60.52, 0), (20.6, 133.4, 0), (381.75, 133.4, 0)]:
        print(k, lab[nodes[k]] if k in nodes else 'missing')
    for r, n in [(p[0], node(p[2], p[3], p[6][0])) for p in d['pads'] if p[0] in ('LED85', 'LED30', 'C21', 'C20')]: print(r, lab[n], inv[n])
if '--where' in sys.argv:
    inv = {v: k for k, v in nodes.items()}
    worst = {}
    for a_, b_, r in edges:
        if r > 1e-5 and lab[a_] == lab[s]:
            i_ = abs(V[a_] - V[b_]) / r
            worst[(inv[a_], inv[b_])] = (abs(V[a_] - V[b_]), i_, r)
    for k, v in sorted(worst.items(), key=lambda kv: -kv[1][0])[:12]:
        print('%-45s drop %.4f V  %.2f A  %.1f mOhm' % (k, v[0], v[1], v[2] * 1e3))
    for k in [(20.6, 79.58, 0), (381.75, 79.58, 0), (20.6, 133.4, 0), (381.75, 133.4, 0), (20.6, 60.52, 0)]:
        print(k, round(-V[nodes[k]], 3))
