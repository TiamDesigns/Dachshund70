import pcbnew, math, sys, json
from pcbnew import VECTOR2I, FromMM as M
SRC, DST = sys.argv[1], sys.argv[2]
b = pcbnew.LoadBoard(SRC)
NET = lambda n: b.FindNet(n)
def P(x, y): return VECTOR2I(M(x), M(y))

# ---------- 4 layers ----------
FP = {f.GetReference(): f for f in b.GetFootprints()}

# ---------- rip up ----------
RIP = {'VBUS','VBUS_RAW','VBUS_PORTS','GND','/CC1','/CC2','/CC1_P4','/CC2_P4','/ISET'}
kill = []
for t in b.GetTracks():
    n = t.GetNetname()
    if n in RIP or '_DP' in n or '_DM' in n: kill.append(t); continue
    if n in ('/XI', '/XO'): kill.append(t)
for t in kill: b.Delete(t)

print("STEP outline",flush=True)
# ---------- outline: R5 corners like the mainboard ----------
for d in list(b.GetDrawings()):
    if d.GetLayer() == pcbnew.Edge_Cuts: b.Remove(d)
W, H, R = 80.0, 22.0, 5.0
def seg(x0, y0, x1, y1):
    s = pcbnew.PCB_SHAPE(b); s.SetShape(pcbnew.SHAPE_T_SEGMENT); s.SetStart(P(x0, y0)); s.SetEnd(P(x1, y1))
    s.SetLayer(pcbnew.Edge_Cuts); s.SetWidth(M(0.05)); b.Add(s)
def arc(sx, sy, mx, my, ex, ey):
    s = pcbnew.PCB_SHAPE(b); s.SetShape(pcbnew.SHAPE_T_ARC); s.SetArcGeometry(P(sx, sy), P(mx, my), P(ex, ey))
    s.SetLayer(pcbnew.Edge_Cuts); s.SetWidth(M(0.05)); b.Add(s)
k = R * (1 - math.sqrt(0.5))
seg(R, 0, W - R, 0); seg(W, R, W, H - R); seg(W - R, H, R, H); seg(0, H - R, 0, R)
arc(W - R, 0, W - k, k, W, R); arc(W, H - R, W - k, H - k, W - R, H)
arc(R, H, k, H - k, 0, H - R); arc(0, R, k, k, R, 0)

print("STEP placement",flush=True)
# ---------- placement ----------
def place(ref, x, y, rot):
    f = FP[ref]; f.SetPosition(P(x, y)); f.SetOrientationDegrees(rot)
place('U2', 64.5, 11.05, 90); place('U6', 40.5, 11.05, 90)
place('R1', 66.7, 9.1, 270); place('R2', 67.7, 9.6, 270)
place('R5', 42.7, 9.1, 90); place('R6', 43.7, 9.6, 90)
place('U4', 9.0, 16.6, 90); place('U5', 26.0, 16.6, 90)
place('U3', 32.0, 17.0, 0); place('R4', 28.9, 18.6, 180); place('C8', 34.6, 17.0, 90)
place('C1', 37.0, 18.4, 0); place('C2', 40.5, 18.4, 0); place('C7', 44.0, 18.4, 0)
place('C3', 57.4, 11.4, 0); place('Y1', 48.9, 10.4, 270); place('C4', 56.3, 12.6, 0)

# ---------- primitives ----------
def trk(net, pts, w=0.2, layer=pcbnew.F_Cu):
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        if abs(x0 - x1) < 1e-6 and abs(y0 - y1) < 1e-6: continue
        t = pcbnew.PCB_TRACK(b); t.SetStart(P(x0, y0)); t.SetEnd(P(x1, y1)); t.SetWidth(M(w))
        t.SetLayer(layer); t.SetNet(NET(net)); b.Add(t)
def via(net, x, y, d=0.6, dr=0.3):
    v = pcbnew.PCB_VIA(b); v.SetPosition(P(x, y)); v.SetViaType(pcbnew.VIATYPE_THROUGH)
    v.SetLayerPair(pcbnew.F_Cu, pcbnew.B_Cu); v.SetWidth(M(d)); v.SetDrill(M(dr)); v.SetNet(NET(net)); b.Add(v)

def offset(pts, d):
    """offset polyline by d to the LEFT of travel (screen coords, y down: left of +x is -y), mitred."""
    out = []
    n = len(pts)
    def nrm(a, b_):
        dx, dy = b_[0] - a[0], b_[1] - a[1]; L = math.hypot(dx, dy); return (dy / L, -dx / L)
    for i in range(n):
        if i == 0: nx, ny = nrm(pts[0], pts[1]); out.append((pts[0][0] + d * nx, pts[0][1] + d * ny)); continue
        if i == n - 1: nx, ny = nrm(pts[-2], pts[-1]); out.append((pts[-1][0] + d * nx, pts[-1][1] + d * ny)); continue
        n1 = nrm(pts[i - 1], pts[i]); n2 = nrm(pts[i], pts[i + 1])
        bx, by = n1[0] + n2[0], n1[1] + n2[1]; L = math.hypot(bx, by); bx, by = bx / L, by / L
        c = bx * n1[0] + by * n1[1]
        out.append((pts[i][0] + d * bx / c, pts[i][1] + d * by / c))
    return out
def pair(pts, left, right, d=0.25):
    return offset(pts, d), offset(pts, -d)
def bumps(pl, x0, n, bw, h, gap):
    """insert n square bumps (height h, +h = +y) into the horizontal segment of polyline pl that contains x0,
    starting at x0 and going in the segment's direction."""
    for i in range(len(pl) - 1):
        (xa, ya), (xb, yb) = pl[i], pl[i + 1]
        if abs(ya - yb) < 1e-6 and min(xa, xb) - 1e-6 <= x0 <= max(xa, xb) + 1e-6:
            s = 1 if xb > xa else -1; y = ya; ins = []; x = x0
            for _ in range(n):
                ins += [(x, y), (x, y + h), (x + s * bw, y + h), (x + s * bw, y)]; x += s * (bw + gap)
            return pl[:i + 1] + ins + pl[i + 1:]
    raise Exception('no segment at %s' % x0)
def L(pl): return sum(math.hypot(b_[0] - a[0], b_[1] - a[1]) for a, b_ in zip(pl, pl[1:]))
HS = 0.3
lengths = {}
def emit(net, pl, w=HS):
    trk(net, pl, w); lengths[net] = lengths.get(net, 0) + L(pl)

print("STEP upstream",flush=True)
# ===== upstream: J1 -> U2 (64.5,11.05) -> U1 pins 15/14 =====
emit('/UP_DP', [(64.25, 6.42), (64.25, 7.5), (63.55, 8.2), (63.55, 9.913)])
emit('/UP_DM', [(64.75, 6.42), (64.75, 7.5), (65.45, 8.2), (65.45, 9.913)])
trk('/UP_DP', [(64.25, 6.0), (64.25, 5.35), (65.25, 5.35), (65.25, 6.0)], 0.2)        # B6 - A6 over the top
trk('/UP_DM', [(65.75, 6.42), (65.75, 7.9), (65.15, 7.9)], 0.2)                       # B7 - A7 underneath
trk('VBUS_RAW', [(64.5, 9.913), (64.5, 8.8)], 0.4); via('VBUS_RAW', 64.5, 8.8)          # U2 pin 5
emit('/UP_DP', [(63.55, 12.187), (63.55, 13.6), (64.25, 14.3)])
emit('/UP_DM', [(65.45, 12.187), (65.45, 13.6), (64.75, 14.3)])
trk('GND', [(64.5, 12.187), (64.5, 13.45)], 0.4); via('GND', 64.5, 13.45)               # U2 pin 2
c = [(64.5, 14.3), (64.5, 14.6), (56.8, 14.6), (55.9, 15.5), (54.962, 15.5)]
dm, dp = pair(c, None, None)          # heading south: left = east = DM
dp = bumps(dp, 62.6, 1, 0.5, -0.4, 0.6)
emit('/UP_DP', dp); emit('/UP_DM', dm)
# J1 other pins
trk('VBUS_RAW', [(62.55, 6.42), (62.55, 7.45), (62.4, 7.85)], 0.4); via('VBUS_RAW', 62.4, 7.85)
trk('VBUS_RAW', [(67.45, 6.42), (67.45, 7.15), (70.9, 10.6), (71.5, 10.9)], 0.5)
trk('VBUS_RAW', [(62.4, 7.85), (62.4, 8.8), (64.5, 8.8), (65.6, 9.9), (65.6, 11.4), (70.2, 11.4)], 0.5, pcbnew.B_Cu)
via('VBUS_RAW', 70.2, 11.4); trk('VBUS_RAW', [(70.2, 11.4), (71.0, 11.0)], 0.5)
trk('/CC1', [(66.25, 6.42), (66.25, 7.6), (66.7, 8.05), (66.7, 8.59)], 0.2)
trk('/CC2', [(63.25, 6.42), (63.25, 7.3), (63.15, 7.65)], 0.2); via('/CC2', 63.15, 7.65, 0.5)
trk('/CC2', [(63.15, 7.65), (63.45, 7.95), (67.25, 7.95), (67.7, 8.4)], 0.2, pcbnew.B_Cu); via('/CC2', 67.7, 8.4, 0.5)
trk('/CC2', [(67.7, 8.4), (67.7, 9.09)], 0.2)
trk('GND', [(66.7, 9.61), (66.7, 10.3)], 0.3); via('GND', 66.7, 10.3)
trk('GND', [(67.7, 10.11), (68.35, 10.11)], 0.3); via('GND', 68.35, 10.11)
trk('GND', [(61.75, 6.42), (61.75, 7.2), (61.3, 7.65)], 0.3); via('GND', 61.3, 7.65)
trk('GND', [(68.25, 6.42), (68.25, 6.9), (68.9, 7.3)], 0.3); via('GND', 68.9, 7.3)
for y in (7.75, 8.45): via('VBUS', 72.95, y)
trk('VBUS', [(71.5, 8.1), (72.95, 8.1)], 0.6); trk('VBUS', [(72.95, 7.75), (72.95, 8.45)], 0.5)

print("STEP port 4",flush=True)
# ===== port 4: J5 -> U6 (40.5,11.05) -> U1 pins 6/5 =====
emit('/P4_DP', [(40.25, 6.42), (40.25, 7.5), (39.55, 8.2), (39.55, 9.913)])
emit('/P4_DM', [(40.75, 6.42), (40.75, 7.5), (41.45, 8.2), (41.45, 9.913)])
trk('/P4_DP', [(40.25, 6.0), (40.25, 5.35), (41.25, 5.35), (41.25, 6.0)], 0.2)
trk('/P4_DM', [(41.75, 6.42), (41.75, 7.9), (41.15, 7.9)], 0.2)
trk('VBUS_PORTS', [(40.5, 9.913), (40.5, 8.8)], 0.4); via('VBUS_PORTS', 40.5, 8.8)
emit('/P4_DP', [(39.55, 12.187), (39.55, 13.6), (40.25, 14.3)])
emit('/P4_DM', [(41.45, 12.187), (41.45, 13.6), (40.75, 14.3)])
trk('GND', [(40.5, 12.187), (40.5, 13.45)], 0.4); via('GND', 40.5, 13.45)
c = [(40.5, 14.3), (40.5, 16.0), (51.038, 16.0)]
dm, dp = pair(c, None, None)          # heading south: left = east = DM
dm = bumps(dm, 43.2, 1, 0.5, -0.4, 0.6)
emit('/P4_DP', dp); emit('/P4_DM', dm)
trk('VBUS_PORTS', [(38.55, 6.42), (38.55, 7.45), (38.4, 7.85)], 0.4); via('VBUS_PORTS', 38.4, 7.85)
trk('VBUS_PORTS', [(43.45, 6.42), (43.45, 7.15), (43.9, 7.6)], 0.4); via('VBUS_PORTS', 43.9, 7.6)
trk('/CC1_P4', [(42.25, 6.42), (42.25, 7.4), (42.7, 7.85), (42.7, 8.59)], 0.2)
trk('/CC2_P4', [(39.25, 6.42), (39.25, 7.3), (39.15, 7.65)], 0.2); via('/CC2_P4', 39.15, 7.65, 0.5)
trk('/CC2_P4', [(39.15, 7.65), (39.45, 7.95), (43.2, 7.95), (43.7, 8.45)], 0.2, pcbnew.B_Cu); via('/CC2_P4', 43.7, 8.45, 0.5)
trk('/CC2_P4', [(43.7, 8.4), (43.7, 8.45), (43.7, 9.09)], 0.2)
trk('VBUS_PORTS', [(42.7, 9.61), (42.7, 10.3)], 0.3); via('VBUS_PORTS', 42.7, 10.3)
trk('VBUS_PORTS', [(43.7, 10.11), (44.35, 10.11)], 0.3); via('VBUS_PORTS', 44.35, 10.11)
trk('GND', [(37.75, 6.42), (37.75, 7.2), (37.3, 7.65)], 0.3); via('GND', 37.3, 7.65)
trk('GND', [(44.25, 6.42), (44.25, 6.9), (44.9, 7.3)], 0.3); via('GND', 44.9, 7.3)

print("STEP port 2",flush=True)
# ===== port 2: J3 -> U4 (9,16.6) -> U1 pins 10/9 =====
emit('/P2_DP', [(8.0, 13.0), (8.0, 14.4), (8.05, 14.8), (8.05, 15.463)], 0.38)
emit('/P2_DM', [(10.0, 13.0), (10.0, 14.4), (9.95, 14.8), (9.95, 15.463)], 0.38)
trk('VBUS_PORTS', [(9.0, 15.463), (9.0, 14.3)], 0.4); via('VBUS_PORTS', 9.0, 14.3)
emit('/P2_DP', [(8.05, 17.737), (8.05, 19.0), (8.75, 19.7)])
emit('/P2_DM', [(9.95, 17.737), (9.95, 19.0), (9.25, 19.7)])
trk('GND', [(9.0, 17.737), (9.0, 18.9)], 0.4); via('GND', 9.0, 18.9)
c = [(9.0, 19.7), (9.0, 21.0), (52.2, 21.0), (53.0, 20.2), (53.0, 16.962)]
dm, dp = pair(c, None, None)          # heading south: left = east = DM
dm = bumps(dm, 13.0, 2, 0.5, -0.4, 0.6)
emit('/P2_DP', dp); emit('/P2_DM', dm)

print("STEP port 3",flush=True)
# ===== port 3: J4 -> U5 (26,16.6) -> U1 pins 8/7 =====
emit('/P3_DP', [(25.0, 13.0), (25.0, 14.4), (25.05, 14.8), (25.05, 15.463)], 0.38)
emit('/P3_DM', [(27.0, 13.0), (27.0, 14.4), (26.95, 14.8), (26.95, 15.463)], 0.38)
trk('VBUS_PORTS', [(26.0, 15.463), (26.0, 14.3)], 0.4); via('VBUS_PORTS', 26.0, 14.3)
trk('GND', [(26.0, 17.737), (26.0, 18.95)], 0.4); via('GND', 26.0, 18.95)
c = [(52.0, 16.962), (52.0, 17.7), (49.75, 19.95), (27.45, 19.95)]
dp, dm = pair(c, None, None)          # heading south: left = east = DP
dp = dp[:-1] + [(25.05, dp[-1][1]), (25.05, 17.737)]
dm = dm[:-1] + [(26.95, dm[-1][1]), (26.95, 17.737)]
dm = bumps(dm, 34.5, 4, 0.5, -0.4, 0.6)
emit('/P3_DP', dp); emit('/P3_DM', dm)

print("STEP port 1",flush=True)
# ===== port 1 (keyboard, full speed): U1 pins 12/11 -> J2 pins 3/2 =====
trk('/P1_DP', [(54.25, 16.962), (54.25, 17.7), (54.65, 18.1), (54.65, 19.0), (63.5, 19.0), (63.5, 16.5)], 0.2)
trk('/P1_DM', [(53.75, 16.962), (53.75, 17.9), (54.0, 18.15), (54.0, 18.45)], 0.2); via('/P1_DM', 54.0, 18.45, 0.5)
trk('/P1_DM', [(54.0, 18.45), (62.5, 18.45)], 0.2, pcbnew.B_Cu); via('/P1_DM', 62.5, 18.45, 0.5)
trk('/P1_DM', [(62.5, 18.45), (62.5, 16.5)], 0.2)
trk('VBUS', [(61.5, 16.5), (60.6, 16.5)], 0.4); via('VBUS', 60.6, 16.5)
trk('GND', [(64.5, 16.5), (64.5, 17.6)], 0.3); via('GND', 64.5, 17.6, 0.5)

print("STEP U1",flush=True)
# ===== U1 =====
for x in (52.55, 53.45):
    for y in (14.55, 15.45): via('GND', x, y, 0.5)
trk('GND', [(54.96, 13.75), (54.2, 13.75), (54.0, 13.95)], 0.25)
trk('VBUS', [(54.25, 13.04), (54.25, 12.75), (54.4, 12.6), (55.82, 12.6)], 0.25)
trk('VBUS', [(55.82, 12.6), (55.2, 12.05)], 0.3); via('VBUS', 55.2, 12.05)
trk('GND', [(56.78, 12.6), (57.5, 12.9)], 0.3); via('GND', 57.5, 12.9)
trk('VBUS', [(56.625, 11.4), (56.7, 10.3)], 0.4); via('VBUS', 56.7, 10.3)
trk('GND', [(58.175, 11.4), (58.3, 10.3)], 0.4); via('GND', 58.3, 10.3)
trk('GND', [(52.88, 11.0), (53.45, 11.6)], 0.3); via('GND', 53.45, 11.6)
trk('GND', [(55.38, 11.0), (55.9, 10.35)], 0.3); via('GND', 55.9, 10.35)
# crystal (turned 180 deg so both signals reach U1 without boxing in a ground pad)
trk('/XO', [(49.75, 11.5), (49.75, 14.3), (50.2, 14.75), (51.038, 14.75)], 0.15)
trk('/XI', [(48.05, 9.3), (47.1, 9.3), (47.1, 14.0), (48.35, 15.25), (51.038, 15.25)], 0.15)
trk('GND', [(49.75, 9.3), (50.6, 9.3)], 0.3); via('GND', 50.6, 9.3)
trk('GND', [(48.05, 11.5), (48.05, 12.6)], 0.3); via('GND', 48.05, 12.6)

# ===== SY6280 port power switch (U3 at 32,17) =====
trk('VBUS_PORTS', [(30.86, 16.05), (30.86, 15.2)], 0.5); via('VBUS_PORTS', 30.86, 15.2)
trk('VBUS_PORTS', [(30.86, 15.2), (31.7, 15.2)], 0.5); via('VBUS_PORTS', 31.7, 15.2)
trk('VBUS', [(33.14, 16.05), (33.14, 17.95), (33.9, 17.95), (34.6, 17.48), (34.6, 18.5)], 0.4); via('VBUS', 34.6, 18.5)
trk('VBUS', [(34.6, 18.5), (47.2, 18.5)], 0.5, pcbnew.B_Cu); via('VBUS', 47.2, 18.5)
trk('GND', [(34.6, 16.52), (34.6, 15.6)], 0.3); via('GND', 34.6, 15.6)
trk('GND', [(30.86, 17.0), (29.75, 17.0)], 0.4); via('GND', 29.75, 17.0)
trk('GND', [(28.39, 18.6), (28.39, 17.8), (29.19, 17.0), (29.75, 17.0)], 0.25)
trk('/ISET', [(30.86, 17.95), (30.1, 17.95), (29.45, 18.6)], 0.2)
for xc in (37.0, 40.5, 44.0):
    trk('VBUS_PORTS', [(xc - 0.95, 18.4), (xc - 0.95, 17.25)], 0.5); via('VBUS_PORTS', xc - 0.95, 17.25)
    trk('GND', [(xc + 0.95, 18.4), (xc + 0.95, 17.25)], 0.5); via('GND', xc + 0.95, 17.25)
# remaining GND vias
via('GND', 61.6, 20.4)  # near J2 MP (pour joins)

print("STEP inner planes",flush=True)
for xc, yc in ((64.5, 11.05), (40.5, 11.05), (9.0, 16.6), (26.0, 16.6)):
    pre = {64.5: '/UP', 40.5: '/P4', 9.0: '/P2', 26.0: '/P3'}[xc]
    trk(pre + '_DP', [(xc - 0.95, yc - 1.137), (xc - 0.95, yc + 1.137)], 0.3)
    trk(pre + '_DM', [(xc + 0.95, yc - 1.137), (xc + 0.95, yc + 1.137)], 0.3)
for x0 in (0, 17):
    trk('VBUS_PORTS', [(12.0 + x0, 13.0), (12.0 + x0, 14.4)], 0.5); via('VBUS_PORTS', 12.0 + x0, 14.4)
    trk('GND', [(6.0 + x0, 13.0), (6.0 + x0, 14.4)], 0.5); via('GND', 6.0 + x0, 14.4)
# ---------- inner planes ----------
b.SetCopperLayerCount(4)

def zone(net, layer, x0, y0, x1, y1, prio=0):
    z = pcbnew.ZONE(b); z.SetLayer(layer); z.SetNet(NET(net))
    o = pcbnew.SHAPE_POLY_SET(); o.NewOutline()
    for x, y in ((x0, y0), (x1, y0), (x1, y1), (x0, y1)): o.Append(M(x), M(y))
    z.SetOutline(o)
    z.SetLocalClearance(M(0.2)); z.SetMinThickness(M(0.2)); z.SetAssignedPriority(prio)
    z.SetPadConnection(pcbnew.ZONE_CONNECTION_FULL); z.SetIslandRemovalMode(pcbnew.ISLAND_REMOVAL_MODE_ALWAYS)
    b.Add(z); return z
zone('GND', pcbnew.In1_Cu, -1, -1, 81, 23)
zone('VBUS_PORTS', pcbnew.In2_Cu, -1, -1, 46.0, 23)
zone('VBUS', pcbnew.In2_Cu, 46.6, -1, 81, 23)
print('fill done',flush=True)
b.Save(DST)
print('saved',flush=True)
print(json.dumps({k: round(v, 3) for k, v in sorted(lengths.items())}))
