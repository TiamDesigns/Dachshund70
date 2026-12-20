"""Build Dachshund100.kicad_pcb (placement, nets, outline; no copper yet) with KiCad's Python.

usage: python gen_pcb.py <template 4-layer .kicad_pcb> <netlist from kicad-cli> <out.kicad_pcb>
Keys, LEDs, diodes and their caps follow layout.py; the MCU block follows place_mcu.json. Everything but the
switches and stabilisers goes on the back.
"""
import sys, os, json, math
import pcbnew
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from sexp import parse, find
from layout import keys, BOARD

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
tb = b.GetTitleBlock(); tb.SetTitle('Dachshund100 mainboard'); tb.SetRevision('1.0'); tb.SetDate('2026-12-05')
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
    pos['LED%d' % k['led']] = (x, y + 5.08, k['led_rot'], True)
    pos['C%d' % (100 + k['led'])] = (x + 5.0, y + 5.08, 90, True)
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
    if ref[:2] in ('D1', 'D2', 'D3', 'D4', 'D5', 'D6') or ref.startswith(('LED', 'ST')) or (ref.startswith('C') and len(ref) == 4 and ref[1] in '12'):
        fp.Reference().SetVisible(False)

# --- outline: the key grid plus 1 mm, R5 corners ---
x0, y0, x1, y1 = BOARD; R = 5.0
def seg(a, c):
    s = pcbnew.PCB_SHAPE(b); s.SetShape(pcbnew.SHAPE_T_SEGMENT); s.SetStart(V(*a)); s.SetEnd(V(*c))
    s.SetLayer(pcbnew.Edge_Cuts); s.SetWidth(F(0.1)); b.Add(s)
def arc(cx, cy, a0):
    s = pcbnew.PCB_SHAPE(b); s.SetShape(pcbnew.SHAPE_T_ARC); s.SetCenter(V(cx, cy))
    s.SetStart(V(cx + R * math.cos(math.radians(a0)), cy + R * math.sin(math.radians(a0))))
    s.SetArcAngleAndEnd(pcbnew.EDA_ANGLE(90, pcbnew.DEGREES_T), True)
    s.SetLayer(pcbnew.Edge_Cuts); s.SetWidth(F(0.1)); b.Add(s)
seg((x0 + R, y0), (x1 - R, y0)); seg((x1, y0 + R), (x1, y1 - R)); seg((x1 - R, y1), (x0 + R, y1)); seg((x0, y1 - R), (x0, y0 + R))
arc(x1 - R, y0 + R, 270); arc(x1 - R, y1 - R, 0); arc(x0 + R, y1 - R, 90); arc(x0 + R, y0 + R, 180)

b.Save(out)
print('footprints', len(b.GetFootprints()), 'nets', len(nets))
