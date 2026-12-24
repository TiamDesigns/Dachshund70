"""Turns the rev 3.6 board into rev 3.8: moves every via whose hole touches a solder pad, or comes closer to one than GAP, to
clear board beside it, so solder can't run down the hole during assembly. (Rev 3.7 was the same change but missed one at
U1's pins 68 and 69.) The exposed-pad vias under U1 stay; they are meant to be there. Each via keeps its net and drill, and
its size unless only a 0.5 mm one fits; short tracks join its new place to the old one on the layers that need it.

usage: kpy python3 rev38_vias_off_pads.py <rev 3.6 board> <out board>, then finalfill.py on the result and restore .kicad_pro"""
import math, sys
import pcbnew
src, dst = sys.argv[1:3]
b = pcbnew.LoadBoard(src); F, T = pcbnew.FromMM, pcbnew.ToMM
FC, BC, VIA = pcbnew.F_Cu, pcbnew.B_Cu, 'PCB_VIA'
GAP = 0.10          # mm, hole edge to any solder pad (the mask opening is 0.05 wider than the pad)
CLR, HOLE, EDGE = 0.15, 0.25, 0.5   # mm: copper to other nets, hole to hole, copper to board edge
NPTH_CU = 0.25      # mm, copper to unplated holes
pads = [(f.GetReference(), p) for f in b.GetFootprints() for p in f.Pads()]
smd = [(r, p) for r, p in pads if p.GetAttribute() == pcbnew.PAD_ATTRIB_SMD and p.IsOnCopperLayer()]
vias = [t for t in b.GetTracks() if t.GetClass() == VIA]
outline = pcbnew.SHAPE_POLY_SET(); b.GetBoardPolygonOutlines(outline, False)
rim = outline.Outline(0); edges = [rim.CSegment(i) for i in range(rim.SegmentCount())]
reg = [z for z in b.Zones() if z.GetIsRuleArea()]
P, TR = pads, []     # pads and copper near the via being moved


def under_chip(r, p): return r == 'U1' and p.GetNumber() in ('81', '')     # exposed pad and its paste windows


def pad_gap(p, pos, r):
    """Hole edge to pad copper, mm; negative when the hole cuts into the pad."""
    poly = p.GetEffectivePolygon(BC if p.IsOnLayer(BC) else FC, 0)
    return -1 if poly.Contains(pos) else T(int(poly.Outline(0).Distance(pos))) - r


def clear(a, z, w, layer, net, skip):
    """True if a round-ended track of width w (KiCad units) from a to z, or a disc when a == z, clears everything on the layer."""
    s = pcbnew.SEG(a, z); h = w // 2
    for r, p in P:
        if p.GetAttribute() == pcbnew.PAD_ATTRIB_NPTH and s.Distance(p.GetPosition()) < h + p.GetDrillSize().x // 2 + F(NPTH_CU): return False
        if p.GetNetCode() != net and p.IsOnLayer(layer) and p.GetAttribute() != pcbnew.PAD_ATTRIB_NPTH and p.GetEffectiveShape(layer).Collide(s, h + F(CLR)): return False
    for t in TR:
        if t is not skip and t.GetNetCode() != net and t.IsOnLayer(layer) and t.GetEffectiveShape(layer).Collide(s, h + F(CLR)): return False
    return not any(o.IsOnLayer(layer) and o.Outline().Collide(s, h) for o in reg)


def near(item, c, d): return abs(item.GetPosition().x - c.x) < d and abs(item.GetPosition().y - c.y) < d


def fits(v, pos):
    rad = T(v.GetDrillValue()) / 2; w = T(v.GetWidth(FC))
    if not outline.Contains(pos) or min(e.Distance(pos) for e in edges) < F(EDGE + w / 2): return False
    for r, p in smd:
        if near(p, pos, F(4)) and pad_gap(p, pos, rad) < GAP: return False
    for o in vias:
        if o is not v and near(o, pos, F(2)) and (o.GetPosition() - pos).EuclideanNorm() < F(HOLE) + (o.GetDrillValue() + v.GetDrillValue()) // 2: return False
    for r, p in P:
        if p.HasHole() and (p.GetPosition() - pos).EuclideanNorm() < F(HOLE) + (p.GetDrillSize().x + v.GetDrillValue()) // 2: return False
    return all(clear(pos, pos, F(w), L, v.GetNetCode(), v) for L in (FC, BC))


moved, stuck = [], []
for v in vias:
    old = v.GetPosition(); rad = T(v.GetDrillValue()) / 2
    hit = [(r, p) for r, p in smd if not under_chip(r, p) and near(p, old, F(4)) and pad_gap(p, old, rad) < GAP - 0.001]
    if any(under_chip(r, p) and near(p, old, F(4)) and pad_gap(p, old, rad) < 0 for r, p in smd): continue   # a ground pad via
    if not hit: continue
    box = pcbnew.BOX2I(old, pcbnew.VECTOR2I(0, 0)); box.Inflate(F(5))
    P = [(r, p) for r, p in pads if p.GetBoundingBox().Intersects(box)]; TR = [t for t in b.GetTracks() if t.GetBoundingBox().Intersects(box)]
    tried = False
    links = []          # (layer, width) the old place needs joining on
    for L in (FC, BC):
        ws = [t.GetWidth() for t in TR if t.GetClass() != VIA and t.GetLayer() == L and t.GetNetCode() == v.GetNetCode() and t.HitTest(old)]
        pad = any(p.IsOnLayer(L) for _, p in hit)
        if ws or pad: links.append((L, max(ws + [F(0.4) if v.GetNetname() in ('GND', '+3V3', '+1V1', 'VBUS') and pad else F(0.15)])))
    best = None
    for k in [*range(1, 31), *range(1, 61)]:        # rings of 0.05 mm; past 1.5 mm, start again with the smaller 0.5 mm via
        if k == 1 and tried: v.SetWidth(F(.5))
        tried = True
        for a in range(0, 360, 15):
            q = pcbnew.VECTOR2I(int(old.x + F(k * .05) * math.cos(math.radians(a))), int(old.y + F(k * .05) * math.sin(math.radians(a))))
            if not fits(v, q): continue
            for f in (1, .6, .4):       # narrower link if the full width doesn't fit
                ls = [(L, max(F(0.15), int(w * f))) for L, w in links]
                if all(clear(old, q, w, L, v.GetNetCode(), v) for L, w in ls): best = (q, ls); break
            if best: break
        if best: break
    name = f"{hit[0][0]}.{hit[0][1].GetNumber()} {v.GetNetname()}"
    if not best: stuck.append(name); continue
    q, ls = best
    for L, w in ls:
        t = pcbnew.PCB_TRACK(b); t.SetStart(old); t.SetEnd(q); t.SetWidth(w); t.SetLayer(L); t.SetNetCode(v.GetNetCode()); b.Add(t)
    v.SetPosition(q); moved.append((name, round(T(int((q - old).EuclideanNorm())), 2), [round(T(w), 2) for _, w in ls]))
# a 0.3 mm stub that only the old C24 via covered; the wider tracks beside it do the work
for t in [t for t in b.GetTracks() if t.GetNetname() == '+3V3' and t.GetClass() != VIA and T(t.GetStart().x) == 160.55 and T(t.GetEnd().x) == 160.25]: b.Remove(t)
print('moved', len(moved), 'stuck', stuck)
for m in moved: print(' ', *m)
b.GetTitleBlock().SetRevision('3.8')
for d in b.GetDrawings():
    if d.GetClass() == 'PCB_TEXT':
        if 'rev 3.6' in d.GetText(): d.SetText(d.GetText().replace('3.6', '3.8'))
        if d.GetText() in ('CLK', 'DIO'): d.SetTextSize(pcbnew.VECTOR2I(F(1), F(1))); d.SetTextThickness(F(.15)); d.Move(pcbnew.VECTOR2I(F(.55 if d.GetText() == 'CLK' else -.55), F(-.25)))
b.Save(dst)
