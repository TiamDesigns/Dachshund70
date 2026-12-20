# Removes tracks lying wholly on another track of the same net and layer (leftovers after re-routing a net
# over its old copper). usage: dedupe.py board net1,net2   (KiCad python)
import pcbnew,sys
b=pcbnew.LoadBoard(sys.argv[1]); S=set(sys.argv[2].split(',')); F=pcbnew.FromMM
tr=[t for t in b.GetTracks() if t.GetNetname() in S and t.GetClass()!='PCB_VIA']
dead=set()
for i,a in enumerate(tr):
    if i in dead: continue
    for j,o in enumerate(tr):
        if i==j or j in dead or o.GetNetCode()!=a.GetNetCode() or o.GetLayer()!=a.GetLayer(): continue
        if o.HitTest(a.GetStart(),F(0.003)) and o.HitTest(a.GetEnd(),F(0.003)) and a.GetLength()<=o.GetLength():
            dead.add(i); break
for i in dead: b.Remove(tr[i])
b.Save(sys.argv[1]); print('deduped',len(dead))
