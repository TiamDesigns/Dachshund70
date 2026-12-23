# Adds router output (routes.json tracks/vias, several files) to a board without clearing it, then refills.
# usage: addcu.py board routes.json [more.json ...]   (KiCad python)
import pcbnew,sys,json
VIA=lambda n: 0.6 if n in ('GND','+3V3','+1V1','VBUS') else 0.5   # as router.py's via_d
b=pcbnew.LoadBoard(sys.argv[1]); F=pcbnew.FromMM
nets={str(k):v for k,v in b.GetNetsByName().items()}
n_t=n_v=0
for fn in sys.argv[2:]:
    r=json.load(open(fn))
    for x1,y1,x2,y2,w,L,n in r['tracks']:
        t=pcbnew.PCB_TRACK(b);t.SetStart(pcbnew.VECTOR2I(F(x1),F(y1)));t.SetEnd(pcbnew.VECTOR2I(F(x2),F(y2)));t.SetWidth(F(w));t.SetLayer(pcbnew.F_Cu if L==0 else pcbnew.B_Cu);t.SetNet(nets[n]);b.Add(t);n_t+=1
    for v in r['vias']:
        x,y,n=v[0],v[1],v[-1]
        vv=pcbnew.PCB_VIA(b);vv.SetPosition(pcbnew.VECTOR2I(F(x),F(y)));vv.SetDrill(F(0.3));vv.SetWidth(F(VIA(n)));vv.SetNet(nets[n]);b.Add(vv);n_v+=1
f=pcbnew.ZONE_FILLER(b); f.Fill(b.Zones())
b.Save(sys.argv[1]); print('added',n_t,'tracks',n_v,'vias; refilled',len(list(b.Zones())))
