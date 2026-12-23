"""Hub rev 1.4 -> rev 1.5: the four ports 20.5 mm apart (were 17.5, 14.0 and 24.0), and their
mouths further back (USB-C 1.1 mm, USB-A 1.9 mm; the board's back edge moves 1.1 mm, holes and front edge stay),
so a plug's moulded body reaches the port through the case wall.
Text edit of the .kicad_pcb; run once on rev 1.4, then `kicad-cli pcb drc --refill-zones --save-board`.
usage: rev15_port_spacing.py in.kicad_pcb out.kicad_pcb"""
import re, sys, uuid, math
s = open(sys.argv[1], encoding='utf8').read()
assert '(rev "1.4")' in s
f = lambda v: ('%.6f' % v).rstrip('0').rstrip('.')

# ---------- parts ----------
NEW = dict(J3=(9.5, 0.6), J4=(30, 0.6), U5=(29, 16.6), U3=(35, 17), R4=(31.9, 18.6), C8=(37.6, 17), C1=(40, 18.4), C2=(43.5, 18.4), C7=(47, 18.4),
           J5=(50.5, 1.275), U6=(50, 11.05), R6=(47.7, 9.1), R5=(46.75, 9.6),
           U1=(58, 15), Y1=(53.9, 10.4), C3=(62.4, 11.4), C4=(61.3, 12.6), C5=(57.4, 11), C6=(59.9, 11),
           J1=(71, 1.275), U2=(70.5, 11.05), R1=(72.7, 9.1), R2=(73.7, 9.6), F1=(64.5, 8.3), FB1=(78, 7.4), J2=(65.6, 18.5))
def fp(m):
    t = m[0]; r = re.search(r'"Reference" "([^"]*)"', t)[1]
    if r not in NEW: return t
    def at(k):
        a = k[1].split(); return '\n\t\t(at %s)' % ' '.join([f(NEW[r][0]), f(NEW[r][1])] + a[2:])
    t = re.sub(r'\n\t\t\(at ([^)]*)\)', at, t, count=1)
    if r == 'Y1':   # label to the other side, off U6
        t = re.sub(r'("Reference" "Y1"\s*\(at )(\S+) (\S+)', lambda k: k[1] + f(float(k[2]) * -.7) + ' ' + f(float(k[3]) * -.7), t, count=1)
    return t
s = re.sub(r'\n\t\(footprint .*?\n\t\)(?=\n)', fp, s, flags=re.S)

# ---------- outline: the second USB-A notch moves 3 mm ----------
def edge(m):
    t = m[0]
    if 'Edge.Cuts' not in t: return t
    def p(k):
        x, y = map(float, k[2].split())
        return '(%s %s %s)' % (k[1], f(x + 3 if 20 < x < 34 else x), f(y - 1.9 if 9 < y < 11 else y - 1.1 if y < 6 else y))
    return re.sub(r'\((start|mid|end) ([^)]*)\)', p, t)
s = re.sub(r'\n\t\(gr_(?:line|arc)\n.*?\n\t\)', edge, s, flags=re.S)

# ---------- copper that only shifts ----------
def shift(n, x, y, kind):
    if n == '/P3_DP' or n == '/P3_DM': return 5 if x > 45 else 3
    if n == '/P2_DP' or n == '/P2_DM': return 5 if x > 45 else 0
    if n in ('/XI', '/XO', '+3V3H'): return 5
    if n in ('/P1_DM', '/P1_DP'): return 5 if x < 60 else 1.6
    if n == '/ISET': return 3
    if n == 'VBUS': return 3 if x < 40 else 5 if 54 < x < 58 else None
    if n == 'VBUS_PORTS': return 0 if x < 20 else 3 if y > 12 else None
    if n == 'GND':
        if x > 60 and y > 16: return 1.6
        if x < 20: return 0
        if x < 46 and (y > 13.9 or x < 35): return 3
        if x < 46: return 9.5
        if x < 60: return 5
        return 6
    if n == 'SHIELD':
        if x < 20: return 3 if 19 < x else 0
        if x < 36: return 3
        if x < 45.5: return 9.5
        return 6
    return None
DROP = {'/P4_DP', '/P4_DM', '/UP_DP', '/UP_DM', 'VBUS_RAW', '/CC1', '/CC2', '/CC1_P4', '/CC2_P4'}
def dropped(n, pts, layer):
    if n in DROP: return True
    if n == 'VBUS' and (any(x > 60 for x, y in pts) or any(abs(x - 47.2) < .01 for x, y in pts)): return True
    if n == 'VBUS_PORTS' and all(x > 36 and y < 11 for x, y in pts): return True
    if n == 'SHIELD':
        key = {(45.75, 4.85), (51.25, 4.85), (55.05, 4.85), (55.75, 5.55), (57.65, 7.45), (72.95, 5.85), (72.25, 8.75), (72.25, 11.75), (74.55, 14.05), (69.75, 6.25)}
        if any((round(x, 2), round(y, 2)) in key for x, y in pts): return True
    if n == 'GND' and any((round(x, 2), round(y, 2)) in {(37.75, 7.2), (37.3, 7.65), (58.3, 10.3), (61.6, 20.4)} for x, y in pts): return True
    return False
def cu(m):
    t = m[0]; n = re.search(r'\(net "([^"]*)"\)', t)[1]; ly = re.search(r'\(layers? "([^"]*)"', t)[1]
    pts = [tuple(map(float, k.split())) for k in re.findall(r'\((?:start|end|at) ([^)]*)\)', t)]
    if dropped(n, pts, ly): return ''
    def p(k):
        x, y = map(float, k[2].split()); d = shift(n, x, y, k[1]); assert d is not None, (n, x, y)
        if n == 'SHIELD': y -= 1.9 if x < 35.5 and y < 12 else 0 if x < 20 else 1.1
        elif abs(y - 12.45) < .001: y -= 1.9                      # J3, J4 pads
        elif n == 'GND' and abs(y - 6.42) < .001: y -= 1.1        # J1, J5 pads
        return '(%s %s %s)' % (k[1], f(x + d), f(y))
    return re.sub(r'\((start|end|at) ([^)]*)\)', p, t)
s = re.sub(r'\n\t\((?:segment|via)\n.*?\n\t\)', cu, s, flags=re.S)

# ---------- new copper ----------
out = []; length = {}
def trk(net, pts, w=0.2, layer='F.Cu'):
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        if abs(x0 - x1) < 1e-6 and abs(y0 - y1) < 1e-6: continue
        out.append('\n\t(segment\n\t\t(start %s %s)\n\t\t(end %s %s)\n\t\t(width %s)\n\t\t(layer "%s")\n\t\t(net "%s")\n\t\t(uuid "%s")\n\t)' % (f(x0), f(y0), f(x1), f(y1), f(w), layer, net, uuid.uuid5(uuid.NAMESPACE_URL, 'hub15%d' % len(out))))
def via(net, x, y, d=0.6, dr=0.3):
    out.append('\n\t(via\n\t\t(at %s %s)\n\t\t(size %s)\n\t\t(drill %s)\n\t\t(layers "F.Cu" "B.Cu")\n\t\t(net "%s")\n\t\t(uuid "%s")\n\t)' % (f(x), f(y), f(d), f(dr), net, uuid.uuid5(uuid.NAMESPACE_URL, 'hub15%d' % len(out))))
def offset(pts, d):
    r = []; nrm = lambda a, b: ((b[1] - a[1]) / math.dist(a, b), -(b[0] - a[0]) / math.dist(a, b))
    for i, p in enumerate(pts):
        n1 = nrm(pts[i - 1], p) if i else nrm(p, pts[1]); n2 = nrm(p, pts[i + 1]) if i < len(pts) - 1 else n1
        bx, by = n1[0] + n2[0], n1[1] + n2[1]; q = math.hypot(bx, by); bx /= q; by /= q; c = bx * n1[0] + by * n1[1]
        r.append((p[0] + d * bx / c, p[1] + d * by / c))
    return r
def bumps(pl, x0, n, bw, h, gap):
    for i in range(len(pl) - 1):
        (xa, ya), (xb, yb) = pl[i], pl[i + 1]
        if abs(ya - yb) < 1e-6 and min(xa, xb) <= x0 <= max(xa, xb):
            k = 1 if xb > xa else -1; ins = []; x = x0
            for _ in range(n): ins += [(x, ya), (x, ya + h), (x + k * bw, ya + h), (x + k * bw, ya)]; x += k * (bw + gap)
            return pl[:i + 1] + ins + pl[i + 1:]
    raise SystemExit('no segment at %s' % x0)
def emit(net, pl, w=0.3):
    trk(net, pl, w); length[net] = length.get(net, 0) + sum(math.dist(a, b) for a, b in zip(pl, pl[1:]))

for pre, x, c, bump in (('/P4', 50.0, [(50, 14.3), (50, 16), (56.038, 16)], ('dm', 50.9)),
                        ('/UP', 70.5, [(70.5, 14.3), (70.5, 14.6), (61.4, 14.6), (60.5, 15.5), (59.962, 15.5)], ('dp', 68.6))):
    dm, dp = offset(c, .25), offset(c, -.25)
    if bump[0] == 'dm': dm = bumps(dm, bump[1], 1, .5, -.4, .6)
    else: dp = bumps(dp, bump[1], 1, .5, -.4, .6)
    emit(pre + '_DP', [(x - .25, 5.32), (x - .25, 7.5), (x - .95, 8.2), (x - .95, 13.6), (x - .25, 14.3)] + dp[1:])
    emit(pre + '_DM', [(x + .25, 5.32), (x + .25, 7.5), (x + .95, 8.2), (x + .95, 13.6), (x + .25, 14.3)] + dm[1:])
    trk(pre + '_DP', [(x - .25, 4.9), (x - .25, 4.25), (x + .75, 4.25), (x + .75, 4.9)])
    trk(pre + '_DM', [(x + 1.25, 5.32), (x + 1.25, 7.9), (x + .65, 7.9)])
# J5: supply, CC pull-ups now to the left of the ESD array
trk('VBUS_PORTS', [(50, 9.913), (50, 8.8)], .4); via('VBUS_PORTS', 50, 8.8)
trk('VBUS_PORTS', [(48.05, 5.32), (48.05, 7.15), (47.6, 7.6)], .4); via('VBUS_PORTS', 47.6, 7.6)
trk('VBUS_PORTS', [(52.95, 5.32), (52.95, 7.15), (53.4, 7.6)], .4); via('VBUS_PORTS', 53.4, 7.6)
trk('/CC2_P4', [(48.75, 5.32), (48.75, 7.4), (47.7, 8.45), (47.7, 8.59)])
trk('VBUS_PORTS', [(47.7, 9.61), (47.7, 10.3)], .3); via('VBUS_PORTS', 47.7, 10.3)
trk('/CC1_P4', [(51.75, 5.32), (51.75, 7.3), (51.85, 7.65)]); via('/CC1_P4', 51.85, 7.65, .5)
trk('/CC1_P4', [(51.85, 7.65), (51.3, 8.2), (47.15, 8.2), (46.85, 8.5), (46.75, 8.5)], layer='B.Cu'); via('/CC1_P4', 46.75, 8.5, .5)
trk('/CC1_P4', [(46.75, 8.5), (46.75, 9.09)])
trk('VBUS_PORTS', [(46.75, 10.11), (46.1, 10.11)], .3); via('VBUS_PORTS', 46.1, 10.11)
trk('GND', [(47.1, 5.32), (47.1, 7), (46.6, 7.5)], .2); via('GND', 46.6, 7.5); trk('GND', [(63.175, 11.4), (63.175, 12.4)], .4); via('GND', 63.175, 12.4)
# J1: supply through the fuse, now on the left of the port
trk('VBUS_RAW', [(68.55, 5.32), (68.55, 7.45), (68.4, 7.85)], .4); via('VBUS_RAW', 68.4, 7.85)
trk('VBUS_RAW', [(73.45, 5.32), (73.45, 7.15), (73.9, 7.6)], .4); via('VBUS_RAW', 73.9, 7.6)
trk('VBUS_RAW', [(70.5, 9.913), (70.5, 8.8)], .4); via('VBUS_RAW', 70.5, 8.8)
trk('VBUS_RAW', [(68.4, 7.85), (68.4, 8.2)], .5); trk('VBUS_RAW', [(68.4, 8.2), (66.9, 9.7), (64.5, 9.7)], .8)
trk('VBUS_RAW', [(68.4, 7.85), (68.4, 8.8), (70.5, 8.8), (71.05, 9.35), (74.2, 9.35), (74.8, 8.75), (74.8, 8.2), (74.2, 7.6), (73.9, 7.6)], .4, 'B.Cu')
for y in (6.5, 7.3): via('VBUS', 62.8, y); trk('VBUS', [(64.5, 6.9), (62.8, y)], .5)
trk('/CC1', [(72.25, 5.32), (72.25, 7.6), (72.7, 8.05), (72.7, 8.59)])
trk('/CC2', [(69.25, 5.32), (69.25, 7.3), (69.15, 7.65)]); via('/CC2', 69.15, 7.65, .5)
trk('/CC2', [(69.15, 7.65), (69.45, 7.95), (73.25, 7.95), (73.7, 8.4)], layer='B.Cu'); via('/CC2', 73.7, 8.4, .5)
trk('/CC2', [(73.7, 8.4), (73.7, 9.09)])
# VBUS: keyboard plug, and the feed of the port switch to the plane right of the new split
trk('VBUS', [(63.1, 16.5), (63.1, 17.75)], .4); via('VBUS', 63.1, 17.75)
trk('VBUS', [(37.6, 18.5), (54.4, 18.5), (55.6, 17.3)], .8, 'B.Cu'); via('VBUS', 55.6, 17.3)
# shield: port to port, ferrite, right screw hole
trk('SHIELD', [(55.25, 3.75), (66.25, 3.75)], .3)
trk('SHIELD', [(75.75, 5.1), (76.6, 6.9), (76.6, 8.0), (77.06, 8.46), (78, 8.46)], .3); trk('SHIELD', [(75.75, 5.05), (75.75, 13.5)], .3, 'B.Cu')
trk('GND', [(61.8, 20.4), (63.2, 20.4)], .5); via('GND', 63.2, 20.4); trk('GND', [(69.4, 20.4), (68, 20.4)], .5); via('GND', 68, 20.4)
trk('GND', [(78, 6.34), (78, 5.2)], .4); via('GND', 78, 5.2)
i = s.index('\n\t(zone'); s = s[:i] + ''.join(out) + s[i:]

# ---------- plane split, labels, revision ----------
def zone(m):
    t = m[0]
    i = t.find('(filled_polygon'); head = t if i < 0 else t[:i]
    head = head.replace(' -0.025)', ' -1.125)').replace(' -1)', ' -2.1)'); t = head + ('' if i < 0 else '\n\t)')
    if '"In2.Cu"' not in t: return t
    t = re.sub(r'\(xy 46\.6 ', '(xy 55.2 ', t); t = re.sub(r'\(xy 46 ', '(xy 54.6 ', t)
    return t
s = re.sub(r'\n\t\(zone\n.*?\n\t\)', zone, s, flags=re.S)
def text(m):
    t = m[0]
    for k, p in (('"USB-C"', '58 2.7 90'), ('"KEYBOARD"', '71.4 17.1 90'), ('"PC"', '64.6 1.4 90'), ('Hub rev', '45 21.1 0')):
        if k in t: t = re.sub(r'\(at [^)]*\)', '(at %s)' % p, t, count=1)
    if '"KEYBOARD"' in t: t = re.sub(r'\(size [^)]*\)', '(size 1 1)', t).replace('(thickness 0.18)', '(thickness 0.15)')
    return t.replace('Hub rev 1.4', 'Hub rev 1.5')
s = re.sub(r'\n\t\(gr_text .*?\n\t\)', text, s, flags=re.S).replace('(rev "1.4")', '(rev "1.5")')
open(sys.argv[2], 'w', encoding='utf8', newline='\n').write(s)
print({k: round(v, 2) for k, v in length.items()})
