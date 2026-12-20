"""Build Dachshund100-USB.kicad_pcb (placement, nets, outline) with KiCad's Python.

usage: python gen_pcb.py <empty 2-layer .kicad_pcb from empty_board.py> <netlist from kicad-cli> <out.kicad_pcb>
Board 18 x 18.6 mm. The USB-C receptacle and the four M2 holes (14 x 12.5 mm) sit where they do on a Unified
Daughterboard (UDB-C), so a case cut for one fits this board's port and screws; the board runs 2.1 mm longer
to fit the 8-pin JST-SH below the bottom holes (19.0 mm long in all). Everything is on the top side.
"""
import sys, os, math
import pcbnew
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from sexp import parse, find

tpl, netfile, out = sys.argv[1:4]
F = pcbnew.FromMM
V = lambda x, y: pcbnew.VECTOR2I(F(x), F(y))
X0, Y0, W, H, R = 100.0, 100.0, 18.0, 19.0, 1.0
CX = X0 + W / 2

b = pcbnew.LoadBoard(tpl)
tb = b.GetTitleBlock(); tb.SetTitle('Dachshund100 USB-C daughterboard'); tb.SetRevision('1.0'); tb.SetDate('2026-12-05')
tb.SetCompany('Doghouse Boards')
FPS = {}

n = parse(open(netfile).read())
comps = {}
for c in find(n, 'components')[0][1:]:
    ref = find(c, 'ref')[0][1]
    fields = {f[1][1]: (f[2] if len(f) > 2 else '') for f in find(find(c, 'fields')[0], 'field')} if find(c, 'fields') else {}
    comps[ref] = dict(value=find(c, 'value')[0][1], fp=find(c, 'footprint')[0][1], fields=fields, tstamp=find(c, 'tstamps')[0][1])
pinnet = {}
for ne in find(n, 'nets')[0][1:]:
    name = find(ne, 'name')[0][1]
    for nd in find(ne, 'node'): pinnet[(find(nd, 'ref')[0][1], find(nd, 'pin')[0][1])] = name
for ref, c in comps.items():
    lib, name = c['fp'].split(':')
    FPS[ref] = pcbnew.FootprintLoad('/usr/share/kicad/footprints/%s.pretty' % lib, name)
    assert FPS[ref], c['fp']
    FPS[ref].SetFPID(pcbnew.LIB_ID(lib, name))
nets = {}
def net(name):
    if name not in nets:
        ni = pcbnew.NETINFO_ITEM(b, name); b.Add(ni); nets[name] = ni
    return nets[name]

# receptacle: signal pads 7.0 mm from the top edge, shell front 0.7 mm past it (as on the UDB-C)
pos = {'J1': (CX, Y0 + 2.955, 180),
       'J2': (CX, Y0 + H - 3.325, 0),            # mouth 0.75 mm in, so the tabs keep the 0.5 mm edge clearance
       'H1': (X0 + 2, Y0 + 2, 0), 'H2': (X0 + 16, Y0 + 2, 0), 'H3': (X0 + 2, Y0 + 14.5, 0), 'H4': (X0 + 16, Y0 + 14.5, 0),
       'U1': (CX - 0.4, Y0 + 10.3, 90),
       'F1': (X0 + 3.4, Y0 + 9.9, 270),
       'C1': (X0 + 11.0, Y0 + 11.1, 90),
       'R1': (X0 + 12.9, Y0 + 10.3, 90), 'R2': (X0 + 6.2, Y0 + 10.6, 90)}
for ref, c in sorted(comps.items()):
    fp = FPS[ref]
    b.Add(fp); fp.SetReference(ref); fp.SetValue(c['value'])
    for k_, v_ in c['fields'].items():
        if k_ in ('LCSC', 'MPN') and v_:
            fp.SetField(k_, v_); fp.GetField(k_).SetVisible(False)
    fp.SetPath(pcbnew.KIID_PATH('/' + c['tstamp']))
    x, y, rot = pos[ref]
    fp.SetPosition(V(x, y)); fp.SetOrientationDegrees(rot)
    if ref.startswith('H'): fp.SetAttributes(pcbnew.FP_EXCLUDE_FROM_POS_FILES | pcbnew.FP_EXCLUDE_FROM_BOM)
    fp.Reference().SetVisible(False)
    for p in fp.Pads():
        nn = pinnet.get((ref, p.GetNumber()))
        if nn: p.SetNet(net(nn))

def seg(a, c):
    s = pcbnew.PCB_SHAPE(b); s.SetShape(pcbnew.SHAPE_T_SEGMENT); s.SetStart(V(*a)); s.SetEnd(V(*c))
    s.SetLayer(pcbnew.Edge_Cuts); s.SetWidth(F(0.1)); b.Add(s)
def arc(cx, cy, a0):
    s = pcbnew.PCB_SHAPE(b); s.SetShape(pcbnew.SHAPE_T_ARC); s.SetCenter(V(cx, cy))
    s.SetStart(V(cx + R * math.cos(math.radians(a0)), cy + R * math.sin(math.radians(a0))))
    s.SetArcAngleAndEnd(pcbnew.EDA_ANGLE(90, pcbnew.DEGREES_T), True)
    s.SetLayer(pcbnew.Edge_Cuts); s.SetWidth(F(0.1)); b.Add(s)
x0, y0, x1, y1 = X0, Y0, X0 + W, Y0 + H
seg((x0 + R, y0), (x1 - R, y0)); seg((x1, y0 + R), (x1, y1 - R)); seg((x1 - R, y1), (x0 + R, y1)); seg((x0, y1 - R), (x0, y0 + R))
arc(x1 - R, y0 + R, 270); arc(x1 - R, y1 - R, 0); arc(x0 + R, y1 - R, 90); arc(x0 + R, y0 + R, 180)

def text(s, x, y, size, layer=pcbnew.F_SilkS):
    t = pcbnew.PCB_TEXT(b); t.SetText(s); t.SetPosition(V(x, y)); t.SetLayer(layer)
    t.SetTextSize(V(size, size)); t.SetTextThickness(F(size * 0.15)); b.Add(t)
text('Dachshund100 USB', CX, Y0 + 16.6, 0.8, pcbnew.B_SilkS)
text('Rev 1.0', CX, Y0 + 17.8, 0.8, pcbnew.B_SilkS)
for t in b.GetDrawings():
    if isinstance(t, pcbnew.PCB_TEXT) and t.GetLayer() == pcbnew.B_SilkS: t.SetMirrored(True)
b.Save(out)
print('footprints', len(b.GetFootprints()), 'nets', len(nets))
