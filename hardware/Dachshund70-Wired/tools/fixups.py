"""Small hand fixes after routing (run after post.sh): the router's 0.2 mm GND links narrowed to 0.15 mm where
they pass pads, a via pair it left 0.12 mm apart.
usage: fixups.py board drc.json"""
import pcbnew, sys, json
b = pcbnew.LoadBoard(sys.argv[1]); d = json.load(open(sys.argv[2])); F, T = pcbnew.FromMM, pcbnew.ToMM
near = lambda p, x, y, e=0.02: abs(T(p.x) - x) < e and abs(T(p.y) - y) < e
n = {'narrow': 0, 'via': 0}
for v in d['violations']:
    if v['type'] != 'clearance': continue
    for it in v['items']:
        if it['description'].startswith('Track ['):
            for t in b.GetTracks():
                if t.GetClass() == 'PCB_TRACK' and t.HitTest(pcbnew.VECTOR2I(F(it['pos']['x']), F(it['pos']['y'])), 0) \
                        and t.GetNetname() in ('GND', 'LED_5V') and T(t.GetWidth()) <= 0.6:
                    t.SetWidth(F(0.15 if t.GetNetname() == 'GND' else 0.55)); n['narrow'] += 1
# ROW5 via at (179.65, 125.35) 0.72 mm from ROW2's: move it 0.1 left and down, with its two tracks
for t in b.GetTracks():
    if t.GetNetname() != '/ROW5': continue
    if t.GetClass() == 'PCB_VIA' and near(t.GetPosition(), 179.65, 125.35):
        t.SetPosition(pcbnew.VECTOR2I(F(179.55), F(125.45))); n['via'] += 1
    elif t.GetClass() == 'PCB_TRACK':
        for get, set_ in ((t.GetStart, t.SetStart), (t.GetEnd, t.SetEnd)):
            if near(get(), 179.65, 125.35): set_(pcbnew.VECTOR2I(F(179.55), F(125.45)))
pcbnew.ZONE_FILLER(b).Fill(b.Zones()); b.Save(sys.argv[1]); print(n)
