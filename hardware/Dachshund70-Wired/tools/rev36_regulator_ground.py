"""Turns the rev 3.5 board into rev 3.6 (already applied): clears the ground path from the core regulator to the chip's
exposed pad, as RP2350 datasheet section 6.3.8 asks. COL6, TP_SDA, ROW5, TP_SCL and the +1V1 link no longer cross under
the regulator on the front, C9/C10/VREG_PGND join the main ground only through their two vias, and the second 4.7 uF
moves from C8 to C19, at pin 32. Coordinates are KiCad mm.

usage: kpy python3 rev36_regulator_ground.py <rev 3.5 board> <out board>, then finalfill.py on the result and restore .kicad_pro"""
import pcbnew, sys
src, dst = sys.argv[1:3]
b = pcbnew.LoadBoard(src); F, T = pcbnew.FromMM, pcbnew.ToMM; V = lambda x, y: pcbnew.VECTOR2I(F(x), F(y))
nets = {str(k): v for k, v in b.GetNetsByName().items()}
inn = lambda p, w: w[0] <= T(p.x) <= w[2] and w[1] <= T(p.y) <= w[3]
FC, BC, VI = pcbnew.F_Cu, pcbnew.B_Cu, 'via'
# (net, layer or via, box): every track with both ends in the box, or via in it, goes
CUT = [('/ROW5', FC, (149.6, 150.6, 165.8, 152.8)), ('/TP_SDA', FC, (157.0, 145.7, 164.3, 150.4)), ('/TP_SDA', VI, (164, 150, 164.4, 150.5)),
       ('/TP_SDA', BC, (164, 150, 165.1, 152.8)), ('/COL6', FC, (157.6, 145.6, 169.8, 149.5)), ('/COL6', FC, (168.2, 144.6, 170, 146.8)),
       ('/COL6', BC, (169, 146, 170, 149.5)), ('/COL6', VI, (169, 146, 170, 149.5)),
       ('+1V1', FC, (156.0, 153.2, 166.8, 154.1)),
       ('GND', FC, (162.5, 151.9, 164.9, 153.1)), ('GND', VI, (162.8, 152.8, 163.1, 153.1)), ('GND', BC, (162.1, 152.5, 163.0, 154.4)),
       ('GND', BC, (162.5, 150.7, 163.3, 152.8)), ('GND', BC, (163.9, 146.9, 165.9, 148.9))]
kill = []
for t in b.GetTracks():
    v = t.GetClass() == 'PCB_VIA'; n = t.GetNetname()
    p, q = (t.GetPosition(),) * 2 if v else (t.GetStart(), t.GetEnd())
    if any(n == N and (v if L == VI else not v and t.GetLayer() == L) and inn(p, w) and inn(q, w) for N, L, w in CUT) \
            or n == '/TP_SCL' and inn(p, (150, 150, 175.2, 160)) and inn(q, (150, 150, 175.2, 160)) and min(T(p.x), T(q.x)) < 164.9 \
            or n == '/ROW5' and not v and t.GetLayer() == FC and T(min(p.x, q.x)) < 156 < T(max(p.x, q.x)) + 1 and inn(p, (149, 152, 157, 153)) and inn(q, (149, 152, 157, 153)):
        kill.append(t)
TRACKS = [
    ('/COL6', FC, .15, [(157.85, 145.75), (157.6, 146.0), (157.6, 152.6), (157.75, 152.75), (162.75, 152.75), (164.15, 151.35), (164.15, 150.85), (164.25, 150.75)]),
    ('/COL6', BC, .15, [(164.25, 150.75), (165.3, 149.7), (165.3, 145.45), (166.55, 144.2), (166.55, 142.95)]),
    ('/TP_SDA', FC, .15, [(157.25, 145.85), (157.28, 145.88), (157.28, 152.9), (157.43, 153.05), (162.9, 153.05), (164.65, 151.3)]),
    ('/TP_SDA', BC, .15, [(164.65, 151.3), (164.9, 151.55), (164.9, 152.1)]),
    ('/ROW5', FC, .15, [(149.35, 152.55), (155.45, 152.55), (156.25, 153.35), (163.3, 153.35), (165.15, 151.5), (165.15, 151.25), (165.65, 150.75)]),
    ('+1V1', FC, .15, [(156.45, 154.012), (156.812, 153.65), (163.43, 153.65), (163.88, 153.2), (166.187, 153.2), (166.3, 153.313), (166.65, 153.313)]),
    ('/TP_SCL', BC, .15, [(164.5, 152.3), (164.45, 152.9), (164.45, 154.2)]),
    ('/TP_SCL', FC, .15, [(164.45, 154.2), (163.95, 154.7), (163.95, 157.25), (165.05, 158.35), (165.25, 158.35)])]
for n, L, w, pts in TRACKS:
    for p, q in zip(pts, pts[1:]):
        t = pcbnew.PCB_TRACK(b); t.SetStart(V(*p)); t.SetEnd(V(*q)); t.SetWidth(F(w)); t.SetLayer(L); t.SetNet(nets[n]); b.Add(t)
for n, x, y in (('/COL6', 164.25, 150.75), ('/TP_SDA', 164.65, 151.3), ('/TP_SCL', 164.45, 154.2)):
    v = pcbnew.PCB_VIA(b); v.SetPosition(V(x, y)); v.SetDrill(F(.3)); v.SetWidth(F(.5)); v.SetNet(nets[n]); b.Add(v)
# keep the back pour off the regulator's own ground (C9, C10, pin 62): it joins the main ground at the two vias only
z = pcbnew.ZONE(b); z.SetLayer(BC); z.SetIsRuleArea(True); z.SetZoneName('VREG_PGND'); z.SetDoNotAllowZoneFills(True)
for f in ('Tracks', 'Vias', 'Pads', 'Footprints'): getattr(z, 'SetDoNotAllow' + f)(False)
o = z.Outline(); o.NewOutline()
for x, y in ((159.9, 150.5), (163.2, 150.5), (163.2, 151.05), (162.1, 151.05), (162.1, 152.0), (159.9, 152.0)): o.Append(F(x), F(y))
b.Add(z)
C = {'100nF': ('C1525', 'Samsung CL05B104KO5NNNC'), '4.7uF': ('C23733', 'Samsung CL05A475MP5NRNC')}
for ref, val in (('C8', '100nF'), ('C19', '4.7uF')):
    c = b.FindFootprintByReference(ref); c.SetValue(val)
    for k, x in zip(('LCSC', 'MPN'), C[val]): c.SetField(k, x); c.GetField(k).SetVisible(False)
b.GetTitleBlock().SetRevision('3.6')
for d in b.GetDrawings():
    if d.GetClass() == 'PCB_TEXT' and 'rev 3.5' in d.GetText(): d.SetText(d.GetText().replace('3.5', '3.6'))
print('removed', len(kill), {n: sum(t.GetNetname() == n for t in kill) for n in {t.GetNetname() for t in kill}})
for t in kill: b.Remove(t)
b.Save(dst)
