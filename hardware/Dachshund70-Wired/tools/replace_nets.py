# replnets.py board routes.json net1,net2,...: delete every track/via of the nets, then add all routes.json items
import pcbnew,sys,json
b=pcbnew.LoadBoard(sys.argv[1]); r=json.load(open(sys.argv[2])); R=set(sys.argv[3].split(','))
nets={str(k):v for k,v in b.GetNetsByName().items()}
F=pcbnew.FromMM
dead=[t for t in b.GetTracks() if t.GetNetname() in R]
for t in dead: b.Remove(t)
for x1,y1,x2,y2,w,L,n in r['tracks']:
    t=pcbnew.PCB_TRACK(b);t.SetStart(pcbnew.VECTOR2I(F(x1),F(y1)));t.SetEnd(pcbnew.VECTOR2I(F(x2),F(y2)));t.SetWidth(F(w));t.SetLayer(pcbnew.F_Cu if L==0 else pcbnew.B_Cu);t.SetNet(nets[n]);b.Add(t)
for x,y,n in r['vias']:
    v=pcbnew.PCB_VIA(b);v.SetPosition(pcbnew.VECTOR2I(F(x),F(y)));v.SetDrill(F(0.3));v.SetWidth(F(0.6));v.SetNet(nets[n]);b.Add(v)
b.Save(sys.argv[1]);print('removed',len(dead),'added',len(r['tracks']),len(r['vias']))
