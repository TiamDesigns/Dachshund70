# One pass of dangling-track removal for the given nets (run until it prints "pruned 0"; a fresh process each
# pass, since SWIG objects break after deletions). usage: prune.py board net1,net2  (XMIN env: only x >= XMIN)
import pcbnew,sys
b=pcbnew.LoadBoard(sys.argv[1]); S=set(sys.argv[2].split(',')); F=pcbnew.FromMM
def key(p): return (round(p.x/1000),round(p.y/1000))
def pos(t): return t.GetStart()
removed=0
while True:
    tr=[t for t in b.GetTracks() if t.GetNetname() in S]
    import os
    XMIN=float(os.environ.get('XMIN','-1e9'))
    pads=[p for f in b.GetFootprints() for p in f.Pads() if p.GetNetname() in S]
    dead=[]
    for t in tr:
        if t.GetClass()=='PCB_VIA':
            # via dangling if fewer than 1 track touches on each layer used... keep if any track or pad touches
            hits=[o for o in tr if o is not t and o.GetClass()!='PCB_VIA' and o.GetNetCode()==t.GetNetCode() and (key(o.GetStart())==key(pos(t)) or key(o.GetEnd())==key(pos(t)) or o.HitTest(pos(t),F(0.01)))]
            if not hits: dead.append(t)
            continue
        for e in (t.GetStart(),t.GetEnd()):
            ok=False
            for o in tr:
                if o is t or o.GetNetCode()!=t.GetNetCode(): continue
                if o.GetClass()=='PCB_VIA':
                    if key(pos(o))==key(e) or o.HitTest(e,F(0.01)): ok=True;break
                elif o.GetLayer()==t.GetLayer() and o.HitTest(e,F(0.005)): ok=True;break
            if not ok:
                for p in pads:
                    if p.GetNetCode()==t.GetNetCode() and p.IsOnLayer(t.GetLayer()) and p.HitTest(e,F(0.005)): ok=True;break
            if not ok and min(t.GetStart().x,t.GetEnd().x)/1e6>=XMIN: dead.append(t);break
    for t in dead: b.Remove(t)
    removed+=len(dead)
    break
b.Save(sys.argv[1]); print('pruned',removed)
