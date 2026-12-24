"""Turns the rev 3.4 board into rev 3.5 (already applied): capacitors C18, C19, C20 beside U1's 1.1 V pins 51, 32
and 10, C8 to 4.7 uF, and the few back-side tracks and vias that had to make room. Coordinates are KiCad mm.

usage: kpy python3 rev35_caps.py <rev 3.4 board> <out board>, then finalfill.py on the result and restore .kicad_pro"""
import pcbnew,sys,uuid
NS=uuid.UUID('5d0c9a39-6c7e-4d6b-9a52-0d1a1e0b1000'); U=lambda *k:str(uuid.uuid5(NS,'/'.join(k)))
src,dst=sys.argv[1:3]
b=pcbnew.LoadBoard(src); F=pcbnew.FromMM; T=pcbnew.ToMM; V=lambda x,y:pcbnew.VECTOR2I(F(x),F(y))
nets={str(k):v for k,v in b.GetNetsByName().items()}
key=lambda a,c:tuple(sorted([(round(a[0],2),round(a[1],2)),(round(c[0],2),round(c[1],2))]))
DEL=[ # B.Cu pieces replaced below: net, (x1,y1,x2,y2)
('/ROW3',166.25,139.35,166.25,135.45),('/ROW3',168.25,141.65,168.25,141.35),('/ROW3',168.45,141.85,168.25,141.65),('/ROW3',168.45,142.05,168.45,141.85),('/ROW3',168.25,141.35,166.25,139.35),
('/ROW4',166.85,139.45,168.65,141.25),('/ROW4',166.85,138.85,166.85,139.45),('/ROW4',168.65,141.55,168.85,141.75),('/ROW4',168.85,141.75,168.85,142.05),('/ROW4',168.65,141.25,168.65,141.55),
('+3V3',165.75,154.35,165.95,154.55),('+3V3',166.05,154.55,166.35,154.85),('+3V3',166.35,154.85,166.35,155.05),('+3V3',166.35,154.613,167.65,153.313),('+3V3',165.95,154.55,166.05,154.55),('+3V3',165.55,154.55,165.75,154.35),
('+1V1',167.25,152.813,167.25,152.613),('+1V1',166.85,153.213,167.25,152.813),
('/XIN',172.2,147.16,173.2,147.16),('/XIN',173.2,147.16,174.19,148.15),('/XIN',174.19,148.15,176.8,148.15),
('/XOUT_R',175.1,149.66,175.1,150.19),('/XOUT_R',173.0,147.56,175.1,149.66),('/XOUT_R',172.2,147.56,173.0,147.56),
('/RUN',173.15,149.95,173.85,150.65),('/RUN',173.85,151.85,174.15,152.15),('/RUN',173.85,150.65,173.85,151.85),('/RUN',174.15,152.15,174.15,152.55),
('+3V3',163.25,155.15,163.25,155.05),('+3V3',163.25,155.05,163.85,154.45),('+3V3',163.85,154.45,164.25,154.45),('+3V3',164.25,154.45,164.35,154.55),('+3V3',164.35,154.55,164.55,154.35),('+3V3',164.55,154.35,164.75,154.55),('+3V3',164.75,154.55,165.55,154.55),('+3V3',166.35,155.05,168.35,157.05),
('GND',165.85,155.15,165.95,155.25),('GND',165.95,155.25,165.95,156.25),('GND',165.95,156.25,162.95,159.25),('GND',165.85,155.05,165.85,155.15)]
want={(n,key((a,c),(d,e))):0 for n,a,c,d,e in DEL}
kill=[]
VM={('/ROW4',166.85,138.85):(167.85,138.85),('+1V1',166.85,153.213):(166.3,153.313)}
moved=0
for t in b.GetTracks():
    n=t.GetNetname()
    if t.GetClass()=='PCB_VIA':
        p=t.GetPosition();k=(n,round(T(p.x),3),round(T(p.y),3))
        for q,to in VM.items():
            if q[0]==n and abs(q[1]-k[1])<.01 and abs(q[2]-k[2])<.01: t.SetPosition(V(*to)); moved+=1
    elif t.GetLayer()==pcbnew.B_Cu:
        s,e=t.GetStart(),t.GetEnd(); k=(n,key((T(s.x),T(s.y)),(T(e.x),T(e.y))))
        if k in want: want[k]+=1; kill.append(t)
print('moved',moved,'missing',[k for k,v in want.items() if not v],'removed',len(kill))
for t in b.GetTracks():
    if t.GetClass()=='PCB_TRACK' and t.GetNetname()=='+1V1' and t.GetLayer()==pcbnew.F_Cu and key((T(t.GetStart().x),T(t.GetStart().y)),(T(t.GetEnd().x),T(t.GetEnd().y)))==key((166.75,153.313),(166.85,153.213)): kill.append(t)
P=[ # net, width, points (B.Cu)
('/ROW3',.15,[(166.25,135.45),(166.25,139.15),(166.45,139.35),(167.95,139.35),(168.45,139.85),(168.45,142.05)]),
('/ROW4',.15,[(167.85,138.85),(168.0,138.85),(168.775,139.625),(168.775,141.7),(168.85,141.775),(168.85,142.05)]),
('+1V1',.15,[(167.3,142.2),(167.3,141.93),(167.16,141.79),(167.16,141.2),(167.49,140.87),(167.65,140.87)]),
('GND',.2,[(167.05,139.9),(167.65,139.91)]),
('+3V3',.2,[(165.3,156.042),(165.3,156.2),(166.15,157.05),(168.35,157.05)]),
('+1V1',.2,[(167.25,152.6),(167.25,153.2),(167.05,153.4)]),
('+1V1',.25,[(167.05,153.4),(166.387,153.4),(166.3,153.313)]),
('GND',.2,[(166.42,154.065),(167.05,154.38)]),
('/XIN',.15,[(172.2,147.16),(173.35,147.16),(174.34,148.15),(176.8,148.15)]),
('/XOUT_R',.15,[(172.2,147.56),(173.31,147.56),(175.1,149.35),(175.1,150.19)]),
('+1V1',.15,[(172.2,147.96),(173.28,147.96),(174.15,148.83),(174.15,149.52)]),
('/RUN',.15,[(173.15,149.95),(173.5,150.3),(173.5,151.65),(174.15,152.3),(174.15,152.55)]),
('GND',.2,[(174.15,150.48),(174.15,151.4)]),
]
for n,w,pts in P:
    for a,c in zip(pts,pts[1:]):
        t=pcbnew.PCB_TRACK(b);t.SetStart(V(*a));t.SetEnd(V(*c));t.SetWidth(F(w));t.SetLayer(pcbnew.B_Cu);t.SetNet(nets[n]);b.Add(t)
for x,y in ((167.05,139.9),(166.42,154.065),(174.15,151.4)):
    v=pcbnew.PCB_VIA(b);v.SetPosition(V(x,y));v.SetDrill(F(.3));v.SetWidth(F(.6));v.SetNet(nets['GND']);b.Add(v)
# the three capacitors
for ref,x,y,up in (('C18',167.05,153.9,1),('C19',174.15,150.0,1),('C20',167.65,140.39,0)):
    f=pcbnew.FootprintLoad('/usr/share/kicad/footprints/Capacitor_SMD.pretty','C_0402_1005Metric'); b.Add(f)
    f.SetFPIDAsString('Capacitor_SMD:C_0402_1005Metric'); f.SetValue('100nF')
    for k_,v_ in (('LCSC','C1525'),('MPN','Samsung CL05B104KO5NNNC')): f.SetField(k_,v_); f.GetField(k_).SetVisible(False)
    f.SetPath(pcbnew.KIID_PATH('/'+U('sym',ref))); f.Reference().SetVisible(False)
    f.SetPosition(V(x,y)); f.Flip(f.GetPosition(),pcbnew.FLIP_DIRECTION_LEFT_RIGHT)
    for p in f.Pads(): p.SetNet(nets['+1V1' if p.GetNumber()=='1' else 'GND'])
    f.SetReference(ref); f.SetPosition(V(x,y))
    f.SetOrientationDegrees(270 if up else 90)
    print(ref,[(p.GetNumber(),p.GetNetname(),round(T(p.GetPosition().x),2),round(T(p.GetPosition().y),2)) for p in f.Pads()])
for t in kill: b.Remove(t)
c=b.FindFootprintByReference('C8')
c.SetValue('4.7uF'); c.SetField('LCSC','C23733'); c.SetField('MPN','Samsung CL05A475MP5NRNC')
for k in ('LCSC','MPN'): c.GetField(k).SetVisible(False)
tb=b.GetTitleBlock(); tb.SetRevision('3.5'); tb.SetDate('2026-12-24')
n=0
for d in b.GetDrawings():
    if d.GetClass()=='PCB_TEXT' and 'rev 3.4' in d.GetText(): d.SetText(d.GetText().replace('3.4','3.5')); n+=1
b.Save(dst)
