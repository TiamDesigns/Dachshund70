"""Build Dachshund70-Wired.kicad_pcb (placement, nets, outline; no copper yet) with KiCad's Python.

usage: python gen_pcb.py <template .kicad_pcb> <netlist from kicad-cli> <out.kicad_pcb>
Keys and diodes follow layout.py; the MCU block and any moved diode follow place_mcu.json. Everything but the
switches and stabilisers goes on the back.
"""
import sys, os, json, math, re
import pcbnew
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from sexp import parse, find
from layout import keys, EDGE_L, EDGE_T, EDGE_R, EDGE_B, TAB_R, TAB_T

tpl, netfile, out = sys.argv[1:4]
REPO = os.path.abspath(os.path.join(HERE, '..', '..', '..'))
LIBS = {'Keyswitch': os.path.join(REPO, 'hardware/Dachshund70/lib/keyswitch.pretty'),
        'Dachshund70': os.path.join(REPO, 'hardware/Dachshund70/lib/Dachshund70.pretty')}
def libpath(lib): return LIBS.get(lib, '/usr/share/kicad/footprints/%s.pretty' % lib)
F = pcbnew.FromMM
V = lambda x, y: pcbnew.VECTOR2I(F(x), F(y))

b = pcbnew.LoadBoard(tpl)
_all = list(b.GetFootprints()) + list(b.GetTracks()) + list(b.Zones()) + list(b.GetDrawings())
for it in _all: b.Remove(it)
tb = b.GetTitleBlock(); tb.SetTitle('Dachshund70 wired mainboard'); tb.SetRevision('3.4'); tb.SetDate('2026-12-22')
tb.SetCompany('Doghouse Boards')

# --- netlist ---
n = parse(open(netfile).read())
comps = {}
for c in find(n, 'components')[0][1:]:
    ref = find(c, 'ref')[0][1]
    fields = {f[1][1]: (f[2] if len(f) > 2 else '') for f in find(find(c, 'fields')[0], 'field')} if find(c, 'fields') else {}
    comps[ref] = dict(value=find(c, 'value')[0][1], fp=find(c, 'footprint')[0][1], fields=fields,
                      tstamp=find(c, 'tstamps')[0][1])
pinnet = {}
for ne in find(n, 'nets')[0][1:]:
    name = find(ne, 'name')[0][1]
    for nd in find(ne, 'node'):
        pinnet[(find(nd, 'ref')[0][1], find(nd, 'pin')[0][1])] = name
nets = {}
def net(name):
    if name not in nets:
        ni = pcbnew.NETINFO_ITEM(b, name); b.Add(ni); nets[name] = ni
    return nets[name]

# --- placement ---
ks = keys()
pos = {}   # ref -> (x, y, rot, back)
for k in ks:
    x, y = k['x'], k['y']; s = k['ref'][2:]
    pos[k['ref']] = (x, y, 0, False)
    pos['D' + s] = (x - 7.5, y + 4.0, 90, True)
st = 0
for k in ks:
    if k['stab']:
        st += 1; pos['ST%d' % st] = (k['x'], k['y'], k['stab'][1], False)
for ref, v in json.load(open(os.path.join(HERE, 'place_mcu.json'))).items():
    if ref.startswith('_'): continue
    pos[ref] = (v[0], v[1], v[2], True)

missing = sorted(set(comps) - set(pos))
assert not missing, missing
for ref, c in sorted(comps.items()):
    lib, name = c['fp'].split(':')
    fp = pcbnew.FootprintLoad(libpath(lib), name)
    assert fp, c['fp']
    b.Add(fp)
    fp.SetReference(ref); fp.SetValue(c['value'])
    fp.SetFPIDAsString(c['fp']) if hasattr(fp, 'SetFPIDAsString') else None
    for m in fp.Models():      # the shared keyswitch models live beside the Dachshund70 mainboard
        m.m_Filename = m.m_Filename.replace('${KIPRJMOD}/lib/', '${KIPRJMOD}/../Dachshund70/lib/')
    for k_, v_ in c['fields'].items():
        if k_ in ('LCSC', 'MPN') and v_:
            fp.SetField(k_, v_)
            fld = fp.GetField(k_)
            if fld: fld.SetVisible(False)
    fp.SetPath(pcbnew.KIID_PATH('/' + c['tstamp']))
    x, y, rot, back = pos[ref]
    fp.SetPosition(V(x, y))
    if back: fp.Flip(fp.GetPosition(), pcbnew.FLIP_DIRECTION_LEFT_RIGHT)
    fp.SetOrientationDegrees(rot)
    if ref.startswith('ST'):
        fp.SetAttributes(pcbnew.FP_EXCLUDE_FROM_POS_FILES | pcbnew.FP_EXCLUDE_FROM_BOM)
    for p in fp.Pads():
        nn = pinnet.get((ref, p.GetNumber()))
        if nn: p.SetNet(net(nn))
    # keep the crowd readable: references on the fab layer only for the per-key parts
    if ref[:2] in ('D1', 'D2', 'D3', 'D4', 'D5', 'D6') or ref.startswith('ST') or re.match(r'[CRLY]\d+$|U1$|TP[56]$', ref):
        fp.Reference().SetVisible(False)

# --- outline: the key area plus a tab under the right arrow; R5 outer corners, R1 inside the tab's corner ---
def seg(a, c):
    s = pcbnew.PCB_SHAPE(b); s.SetShape(pcbnew.SHAPE_T_SEGMENT); s.SetStart(V(*a)); s.SetEnd(V(*c))
    s.SetLayer(pcbnew.Edge_Cuts); s.SetWidth(F(0.05)); b.Add(s)
def arc(a, m, c):
    s = pcbnew.PCB_SHAPE(b); s.SetShape(pcbnew.SHAPE_T_ARC); s.SetArcGeometry(V(*a), V(*m), V(*c))
    s.SetLayer(pcbnew.Edge_Cuts); s.SetWidth(F(0.05)); b.Add(s)
def corner(cx, cy, r, a0, a1):
    """Arc of radius r round (cx, cy) from angle a0 to a1 (degrees, KiCad's y down); returns its end points."""
    P = lambda a: (cx + r * math.cos(math.radians(a)), cy + r * math.sin(math.radians(a)))
    arc(P(a0), P((a0 + a1) / 2), P(a1)); return P(a0), P(a1)
R, r = 5.0, 1.0
L, T, Rr, B, TR, TT = EDGE_L, EDGE_T, EDGE_R, EDGE_B, TAB_R, TAB_T
seg((L + R, T), (Rr - R, T)); corner(Rr - R, T + R, R, 270, 360)
seg((Rr, T + R), (Rr, TT - r)); corner(Rr + r, TT - r, r, 180, 90)
seg((Rr + r, TT), (TR - R, TT)); corner(TR - R, TT + R, R, 270, 360)
seg((TR, TT + R), (TR, B - R)); corner(TR - R, B - R, R, 0, 90)
seg((TR - R, B), (L + R, B)); corner(L + R, B - R, R, 90, 180)
seg((L, B - R), (L, T + R)); corner(L + R, T + R, R, 180, 270)

# --- back silkscreen labels and the no-pour area under the core regulator's coil and switching track ---
def text(s, x, y, ang, size=1.5):
    t = pcbnew.PCB_TEXT(b); t.SetText(s); t.SetLayer(pcbnew.B_SilkS); t.SetPosition(V(x, y)); t.SetMirrored(True)
    t.SetTextSize(V(size, size)); t.SetTextThickness(F(size * 0.15)); t.SetTextAngleDegrees(ang); b.Add(t)
TEXTS = [('KNOB', 303.15, 66.8, 0, 1.0), ('USB', 303.15, 86.1, 0), ('SCREEN', 296.2, 112.0, 90),
         ('DIO', 170.4, 157.4, 0, 0.8), ('CLK', 173.1, 157.4, 0, 0.8),      # SWD test pads TP5, TP6
         ('Dachshund70 Wired rev 3.4', 238.0, 157.8, 0, 1.0)]
for a_ in TEXTS: text(*a_)
l1 = json.load(open(os.path.join(HERE, 'place_mcu.json')))['L1']
z = pcbnew.ZONE(b); z.SetLayer(pcbnew.B_Cu); z.SetIsRuleArea(True); z.SetZoneName('VREG')
z.SetDoNotAllowZoneFills(True)
for f_ in ('Tracks', 'Vias', 'Pads', 'Footprints'): getattr(z, 'SetDoNotAllow' + f_)(False)
o = z.Outline(); o.NewOutline()
for dx, dy in ((-1.1, -1.4), (3.1, -1.4), (3.1, 1.35), (-1.1, 1.35)): o.Append(F(l1[0] + dx), F(l1[1] + dy))
b.Add(z)

b.Save(out)
print('footprints', len(b.GetFootprints()), 'nets', len(nets))
