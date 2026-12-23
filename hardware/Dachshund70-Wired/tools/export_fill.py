# Dumps the GND pour fills, GND tracks/vias and GND pads (KiCad python). usage: export_fill.py board out.json
import pcbnew,sys,json
b=pcbnew.LoadBoard(sys.argv[1]); T=pcbnew.ToMM; gnd=b.FindNet('GND').GetNetCode()
out={'fill':{},'tracks':[],'vias':[],'pads':[]}
for z in b.Zones():
    if z.GetIsRuleArea(): continue
    L=z.GetLayer(); ps=z.GetFilledPolysList(L); polys=[]
    for i in range(ps.OutlineCount()):
        o=ps.Outline(i); polys.append({'o':[[T(o.CPoint(j).x),T(o.CPoint(j).y)] for j in range(o.PointCount())],
            'h':[[[T(ps.Hole(i,h).CPoint(j).x),T(ps.Hole(i,h).CPoint(j).y)] for j in range(ps.Hole(i,h).PointCount())] for h in range(ps.HoleCount(i))]})
    out['fill']['F' if L==pcbnew.F_Cu else 'B']=polys
for t in b.GetTracks():
    if t.GetNetCode()!=gnd: continue
    if t.GetClass()=='PCB_VIA': p=t.GetPosition(); out['vias'].append([T(p.x),T(p.y),T(t.GetWidth(pcbnew.F_Cu))])
    else: out['tracks'].append([T(t.GetStart().x),T(t.GetStart().y),T(t.GetEnd().x),T(t.GetEnd().y),T(t.GetWidth()),'F' if t.GetLayer()==pcbnew.F_Cu else 'B'])
for f in b.GetFootprints():
    for p in f.Pads():
        if p.GetNetCode()!=gnd: continue
        for L,n in ((pcbnew.F_Cu,'F'),(pcbnew.B_Cu,'B')):
            if p.IsOnLayer(L):
                ps=pcbnew.SHAPE_POLY_SET(); p.TransformShapeToPolygon(ps,L,0,pcbnew.FromMM(0.005),pcbnew.ERROR_INSIDE)
                o=ps.Outline(0); out['pads'].append([f.GetReference()+'.'+p.GetNumber(),n,[[T(o.CPoint(j).x),T(o.CPoint(j).y)] for j in range(o.PointCount())]])
json.dump(out,open(sys.argv[2],'w'))
