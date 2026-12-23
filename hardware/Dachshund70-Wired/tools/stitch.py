# One GND via per cut-off pour area. Finds the islands of the two GND pours, joins them through the existing GND
# vias and plated holes, and puts one via in each island that is still cut off, where it overlaps a joined island
# on the other layer. Repeats until nothing more can be joined, refilling each time.
import pcbnew, sys
b = pcbnew.LoadBoard(sys.argv[1])
F, T = pcbnew.FromMM, pcbnew.ToMM
gnd = b.FindNet('GND')
LAYERS = (pcbnew.F_Cu, pcbnew.B_Cu)

def shrunk(ps, d):
    c = pcbnew.SHAPE_POLY_SET(ps)
    c.Deflate(F(d), pcbnew.CORNER_STRATEGY_ROUND_ALL_CORNERS, F(0.01))
    return c

total = []
FORB = {}

def forbidden(L, gap):
    # every non-GND copper item on layer L, and every hole, grown by gap: a via centre must stay outside it
    ps = pcbnew.SHAPE_POLY_SET()
    for t in b.GetTracks():
        if t.GetNetCode() != gnd.GetNetCode() and t.IsOnLayer(L):
            t.TransformShapeToPolygon(ps, L, F(gap), F(0.005), pcbnew.ERROR_OUTSIDE)
    for f in b.GetFootprints():
        for p in f.Pads():
            if p.IsOnLayer(L) and p.GetNetCode() != gnd.GetNetCode() and p.GetAttribute() != pcbnew.PAD_ATTRIB_NPTH:
                p.TransformShapeToPolygon(ps, L, F(gap), F(0.005), pcbnew.ERROR_OUTSIDE)
            if p.HasHole():
                r = max(p.GetDrillSize().x, p.GetDrillSize().y) // 2
                ps.AddOutline(_circ(p.GetPosition(), r + F(gap)))
    ps.Simplify()
    return ps

def _circ(c, r, n=24):
    import math
    ch = pcbnew.SHAPE_LINE_CHAIN()
    for k in range(n):
        a = 2 * math.pi * k / n
        ch.Append(int(c.x + r * math.cos(a)), int(c.y + r * math.sin(a)))
    ch.SetClosed(True)
    return ch

def bridge(members, main, fill, find, safe):
    # last resort: a via in the island and a short straight 0.25 mm track on the other layer to that layer's
    # main pour, clear of other nets
    import math
    fv, ft = FORB['v'], FORB['t']
    for (L, i) in members:
        other = pcbnew.B_Cu if L == pcbnew.F_Cu else pcbnew.F_Cu
        mainpoly = [fill[other].Outline(j) for j in range(fill[other].OutlineCount()) if find((other, j)) == main]
        ol = fill[L].Outline(i); bb = ol.BBox(); step = F(0.2)
        best = None
        x = bb.GetLeft()
        while x < bb.GetRight():
            y = bb.GetTop()
            while y < bb.GetBottom():
                q = pcbnew.VECTOR2I(x, y)
                if ol.PointInside(q) and safe[L].Contains(q) and not fv[other].Contains(q):
                    for k in range(24):
                        a = 2 * math.pi * k / 48
                        for rr in [0.4 + 0.2 * n for n in range(15)]:
                            r = pcbnew.VECTOR2I(int(q.x + F(rr) * math.cos(a)), int(q.y + F(rr) * math.sin(a)))
                            ok = all(not ft[other].Contains(pcbnew.VECTOR2I(int(q.x + (r.x - q.x) * t / 20), int(q.y + (r.y - q.y) * t / 20))) for t in range(21))
                            if not ok: break
                            if safe[other].Contains(r) and any(p.PointInside(r) for p in mainpoly):
                                if best is None or rr < best[2]: best = (q, r, rr)
                                break
                y += step
            x += step
        if best:
            q, r, _ = best
            v = pcbnew.PCB_VIA(b); v.SetPosition(q); v.SetDrill(F(0.3)); v.SetWidth(F(0.6)); v.SetNet(gnd); b.Add(v)
            t = pcbnew.PCB_TRACK(b); t.SetStart(q); t.SetEnd(r); t.SetWidth(F(0.25)); t.SetLayer(other); t.SetNet(gnd); b.Add(t)
            total.append((round(T(q.x), 2), round(T(q.y), 2), 'bridge %.1f' % best[2]))
            return True
    return False

def fallback(groups, main, fill, find, safe):
    # an island with no spot over the other layer's pour: put the via in the island where the other layer has
    # room for its pad (0.3 radius + 0.2 clearance) and the other layer's main pour reaches within 0.25 of it
    added = 0
    FORB['v'] = forb = {L: forbidden(L, 0.52) for L in LAYERS}
    FORB['t'] = {L: forbidden(L, 0.33) for L in LAYERS}
    for g, members in groups.items():
        if g == main: continue
        done = False
        for (L, i) in members:
            other = pcbnew.B_Cu if L == pcbnew.F_Cu else pcbnew.F_Cu
            ol = fill[L].Outline(i); bb = ol.BBox(); step = F(0.1)
            best = None
            x = bb.GetLeft()
            while x < bb.GetRight():
                y = bb.GetTop()
                while y < bb.GetBottom():
                    q = pcbnew.VECTOR2I(x, y)
                    if ol.PointInside(q) and safe[L].Contains(q) and not forb[other].Contains(q):
                        for j in range(fill[other].OutlineCount()):
                            if find((other, j)) == main and fill[other].Outline(j).PointInside(q, F(0.25)):
                                best = q; break
                    if best: break
                    y += step
                if best: break
                x += step
            if best:
                v = pcbnew.PCB_VIA(b); v.SetPosition(best); v.SetDrill(F(0.3)); v.SetWidth(F(0.6))
                v.SetNet(gnd); b.Add(v); total.append((round(T(best.x), 2), round(T(best.y), 2))); done = True; break
        if not done:
            done = bridge(members, main, fill, find, safe)
        if not done:
            print('no spot for island', [(L, round(T(fill[L].Outline(i).BBox().GetLeft()), 1), round(T(fill[L].Outline(i).BBox().GetTop()), 1)) for (L, i) in members])
        added += done
    return added
for it in range(12):
    zones = {z.GetLayer(): z for z in b.Zones() if not z.GetIsRuleArea()}
    fill = {L: zones[L].GetFilledPolysList(L) for L in LAYERS}
    boxes = {}
    for L in LAYERS:
        boxes[L] = [(i, fill[L].Outline(i).BBox()) for i in range(fill[L].OutlineCount())]
        for _, bb in boxes[L]: bb.Inflate(F(0.02))
    nodes = [(L, i) for L in LAYERS for i in range(fill[L].OutlineCount())]
    parent = {n: n for n in nodes}
    def find(a):
        while parent[a] != a: parent[a] = parent[parent[a]]; a = parent[a]
        return a
    def where(L, p):
        for i, bb in boxes[L]:
            if bb.Contains(p) and fill[L].Outline(i).PointInside(p, F(0.01)): return (L, i)
    links = [t.GetPosition() for t in b.GetTracks() if t.GetClass() == 'PCB_VIA' and t.GetNetCode() == gnd.GetNetCode()]
    links += [p.GetPosition() for f in b.GetFootprints() for p in f.Pads()
              if p.GetNetCode() == gnd.GetNetCode() and p.GetAttribute() == pcbnew.PAD_ATTRIB_PTH]
    for p in links:
        a, c = where(pcbnew.F_Cu, p), where(pcbnew.B_Cu, p)
        if a and c: parent[find(a)] = find(c)
    # outline area as a size measure; the biggest group is the main pour
    area = {n: abs(fill[n[0]].Outline(n[1]).Area()) for n in nodes}
    groups = {}
    for n in nodes: groups.setdefault(find(n), []).append(n)
    main = max(groups, key=lambda g: sum(area[n] for n in groups[g]))
    safe = {L: shrunk(fill[L], 0.36) for L in LAYERS}
    added = 0
    for g, members in groups.items():
        if g == main: continue
        placed = False
        for (L, i) in sorted(members, key=lambda n: -area[n]):
            other = pcbnew.B_Cu if L == pcbnew.F_Cu else pcbnew.F_Cu
            ol = fill[L].Outline(i); bb = ol.BBox(); step = F(0.25)
            x = bb.GetLeft()
            while x < bb.GetRight() and not placed:
                y = bb.GetTop()
                while y < bb.GetBottom():
                    q = pcbnew.VECTOR2I(x, y)
                    if ol.PointInside(q) and safe[L].Contains(q) and safe[other].Contains(q):
                        w = where(other, q)
                        if w and find(w) == main:
                            v = pcbnew.PCB_VIA(b); v.SetPosition(q); v.SetDrill(F(0.3)); v.SetWidth(F(0.6))
                            v.SetNet(gnd); b.Add(v); total.append((round(T(q.x), 2), round(T(q.y), 2))); placed = True; break
                    y += step
                x += step
            if placed: break
        added += placed
    if not added:
        added = fallback(groups, main, fill, find, safe)
    print('pass', it, 'islands', len(groups) - 1, 'vias added', added)
    pcbnew.ZONE_FILLER(b).Fill(b.Zones())
    if not added: break
b.Save(sys.argv[1])
print('total vias', len(total))
