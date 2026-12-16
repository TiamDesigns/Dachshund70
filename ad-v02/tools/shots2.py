# Ad v02 shots, locked to music v03 (120 BPM, 2 s bars). Every shot is keyed on the GLOBAL timeline:
# frame = round(t * 24) + 1, so a shot renders frames F(t0)..F(t1)-1 and its events are in film seconds.
# Usage (Blender):  import shots2; shots2.setup('build')  ->  (frame_start, frame_end)
#                   shots2.EV  -> list of sound events for that shot
import bpy, math, json, os, random, zlib
from mathutils import Vector, Matrix
import look, scene
from shots import G, key, fcurves, leds, leds_key, screen

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FPS = int(os.environ.get('AD_FPS', '24')); DEG = math.pi / 180
# music v07 ("Funk Jazz Groove", BerryDeep): 103.33 BPM, first downbeat 0.200 s
BAR0, BEAT = 0.2, 0.58066
def bar(n): return round(BAR0 + n * 4 * BEAT, 4)
CUR = [0.0, 1.0, 0.0, 1.0]           # (old t0, old t1, new t0, new t1) of the shot being set up
def R(t):
    o0, o1, n0, n1 = CUR; return n0 + (t - o0) * (n1 - n0) / (o1 - o0)
def F(t): return int(round(R(t) * FPS)) + 1          # shot-local times are written on the old 120 BPM layout and remapped
def Fa(t): return int(round(t * FPS)) + 1            # absolute film time
def B(n): return CUR[2] + n * BEAT                   # n beats after the shot's first downbeat (absolute)
def k(n): return max(1, int(round(n * FPS / 24)))   # a duration given in 24 fps frames, at the render rate
KB = Vector((0.008, 0.002, 0.016)); KNOB = Vector((0.1532, 0.0545, 0.0265))
SCREEN = Vector((0.1532, 0.0085, 0.0215)); PORTS = Vector((0.002, 0.082, 0.008))

# shot name -> (t0, t1) seconds on the film timeline
OLD = dict(
    tease=(0, 4), edge=(4, 8), build=(8, 22), brk1=(22, 24),
    ignite=(24, 28), ripple=(28, 32), spin=(32, 36), orbit=(36, 40),
    ai1=(40, 46), ai2=(46, 51), ai3=(51, 56), set1=(56, 60), set2=(60, 64),
    hub=(64, 67), lift=(67, 70), under=(70, 72),
    stack=(72, 76), macro=(76, 80), reveal=(80, 84), end=(84, 90))
# film order on the v07 bar grid: intro 0-5, drop 1 bars 5-18, break 18-24 (bar 23 = stop), drop 2 24-36, outro
SHOTS = dict(
    tease=(0.0, bar(2)), build=(bar(2), bar(5)),
    ignite=(bar(5), bar(7)), ripple=(bar(7), bar(9)), spin=(bar(9), bar(11)), orbit=(bar(11), bar(13)),
    edge=(bar(13), bar(15)), hub=(bar(15), bar(17)), under=(bar(17), bar(18)),
    ai1=(bar(18), bar(20)), ai2=(bar(20), bar(22)), ai3=(bar(22), bar(23)), brk1=(bar(23), bar(24)),
    stack=(bar(24), bar(26)), set1=(bar(26), bar(28)), set2=(bar(28), bar(30)), lift=(bar(30), bar(32)),
    macro=(bar(32), bar(34)), reveal=(bar(34), bar(36)), end=(bar(36), 90.0))
CLIPS = dict(ai=40.52, set=61.0)      # film time where each screen clip starts (card 1 lands on the break's downbeat)

EV = []
def ev(t, kind, _abs=False, **kw): EV.append(dict(t=round(t if _abs else R(t), 4), kind=kind, **kw))

# ---------------------------------------------------------------- helpers
def interp(o, kind='BEZIER', easing='AUTO', path=None):
    for fc in fcurves(o):
        if path and fc.data_path != path: continue
        for kp in fc.keyframe_points: kp.interpolation = kind; kp.easing = easing
def seg(o, frame, kind, easing='AUTO', path=None):
    """set the interpolation of the segment that starts at `frame`"""
    for fc in fcurves(o):
        if path and fc.data_path != path: continue
        for kp in fc.keyframe_points:
            if abs(kp.co.x - frame) < 0.5: kp.interpolation = kind; kp.easing = easing

def cam(lens=50, fstop=None):
    co, tgt = look.camera(lens=lens, fstop=fstop)
    return co, tgt
def path(co, tgt, keys, kind='BEZIER'):
    """keys: (t, cam_loc, tgt_loc)"""
    for t, c, g in keys:
        key(co, F(t), location=Vector(c)); key(tgt, F(t), location=Vector(g))
    for o in (co, tgt):
        for fc in fcurves(o):
            for kp in fc.keyframe_points:
                kp.interpolation = kind; kp.handle_left_type = kp.handle_right_type = 'AUTO_CLAMPED'
def orbit(co, tgt, t0, t1, a0, a1, d0, d1, h0, h1, centre=KB, tz=(0, 0), step=0.5, ease=True):
    n = max(2, int((t1 - t0) / step) + 1); keys = []
    for i in range(n):
        u = i / (n - 1); e = (0.5 - 0.5 * math.cos(u * math.pi)) if ease else u
        a = (a0 + (a1 - a0) * e) * DEG; d = d0 + (d1 - d0) * e; h = h0 + (h1 - h0) * e
        keys.append((t0 + (t1 - t0) * u, centre + Vector((math.sin(a) * d, -math.cos(a) * d, h)),
                     centre + Vector((0, 0, tz[0] + (tz[1] - tz[0]) * e))))
    path(co, tgt, keys)
def handheld(co, amp=0.0010, scale=36):
    for fc in fcurves(co):
        if fc.data_path != 'location': continue
        m = fc.modifiers.new('NOISE'); m.strength = amp; m.scale = scale; m.phase = random.uniform(0, 100)
def expo(t0, t1, v0, v1):
    s = bpy.context.scene
    s.view_settings.exposure = v0; s.view_settings.keyframe_insert('exposure', frame=F(t0))
    s.view_settings.exposure = v1; s.view_settings.keyframe_insert('exposure', frame=F(t1))
def energy(l, t, e):
    l.data.energy = e; l.data.keyframe_insert('energy', frame=F(t))
def light(name, loc, tgt, size, power, color='#FFF4E6', sx=None):
    return look.area(name, tuple(loc), tuple(tgt), size, power, color, sx=sx)

def cyc(color='#CDBDA6', rough=0.8, r=1.9, h=2.4):
    """seamless studio bowl: a cylinder with a curved floor joint, so no horizon in any direction"""
    for o in list(bpy.data.objects):
        if o.name == 'floor': o.hide_render = True
    m = scene.mat('cyc_' + color, color, rough=rough, spec=0.3, emit=color, estr=0.12)   # faint self-light evens the far wall
    bpy.ops.mesh.primitive_cylinder_add(vertices=160, radius=r, depth=h, location=(0, 0, h / 2 - 0.0012))
    o = bpy.context.active_object; o.name = 'cyc'
    bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='DESELECT'); bpy.ops.object.mode_set(mode='OBJECT')
    for p in o.data.polygons: p.select = p.normal.z > 0.5          # top cap
    bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.delete(type='FACE'); bpy.ops.mesh.select_all(action='DESELECT')
    bpy.ops.object.mode_set(mode='OBJECT')
    for e in o.data.edges:
        v = [o.data.vertices[i].co for i in e.vertices]
        e.select = all(abs(c.z + h / 2) < 1e-4 for c in v) and all(c.length > r * 0.9 for c in v)
    bpy.ops.object.mode_set(mode='EDIT')
    bpy.ops.mesh.bevel(offset=1.1, segments=32, affect='EDGES')
    bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.mesh.normals_make_consistent(inside=True)
    bpy.ops.object.mode_set(mode='OBJECT'); bpy.ops.object.shade_smooth()
    o.data.materials.append(m); return o

def rig_studio():
    look.world('#2A241E', 0.15); cyc('#CDBDA6')
    return dict(key=light('key', (-0.5, -0.4, 0.8), (0, 0, 0), 0.9, 34, '#FFF6EA'),
                rim=light('rim', (0.5, 0.7, 0.4), (0, 0, 0.02), 0.8, 22, '#FFE9D2'),
                fill=light('fill', (0.6, -0.6, 0.25), (0, 0, 0), 1.5, 1.5, '#FFFFFF'))

def caps_pairs():
    """cap objects with their legend parented to them (so a cap moves with its legend)"""
    g = G(); bpy.context.view_layer.update()
    kids = [o for o in bpy.data.objects if o.parent == g['caps']]
    caps = [o for o in kids if o.name.startswith('caps:cap')]
    legs = [o for o in kids if o.name.startswith('caps:legend')]
    def c(o): return sum((o.matrix_world @ Vector(b) for b in o.bound_box), Vector()) / 8
    cc = {o.name: c(o) for o in caps}
    for l in legs:
        lc = c(l); best = min(caps, key=lambda o: (cc[o.name].xy - lc.xy).length)
        mw = l.matrix_world.copy(); l.parent = best; l.matrix_world = mw
    return [(o, cc[o.name]) for o in caps]

def enter_cap(pairs):
    for o, c in pairs:
        if o.get('key') == 'Enter': return o
    return max(pairs, key=lambda p: p[1].x - abs(p[1].y - 0.006) * 3)[0]   # fallback: right end of the home row

def press(o, t, depth=3.8):
    z = o.location.z
    for f, dz in ((Fa(t) - k(2), 0), (Fa(t), -depth), (Fa(t) + k(3), -depth), (Fa(t) + k(7), 0)):
        loc = o.location.copy(); loc.z = z + dz; key(o, f, location=loc)
    ev(t, 'key_down', True, key=o.get('key', '')); ev(t + k(3) / FPS, 'key_up', True, key=o.get('key', ''))

def detents(t_list, dirs, step=30):       # absolute film times
    g = G(); w = g['wheel']; a = 0.0
    key(w, Fa(t_list[0]) - k(1) if t_list else 1, rotation_euler=(0, 0, 0))
    for t, d in zip(t_list, dirs):
        key(w, Fa(t) - k(1), rotation_euler=(a * DEG, 0, 0)); a += step * d
        key(w, Fa(t) + k(2), rotation_euler=(a * DEG, 0, 0)); ev(t, 'detent', True, dir=d)
    for fc in fcurves(w):
        for kp in fc.keyframe_points: kp.interpolation = 'BACK'; kp.easing = 'EASE_OUT'

def clip_events(name):
    p = os.path.join(ROOT, 'ui2', name, 'events.json')
    if os.path.exists(p):
        raw = json.load(open(p)); evs = raw.get('events', raw)
        out = []
        for e in evs:
            k = e.get('kind') or e.get('type') or ''; t_ = float(e.get('t', e.get('time', 0)))
            if k == 'knob':
                d = -1 if str(e.get('dir', 'cw')) in ('ccw', '-1') else 1
                for j in range(int(e.get('detents', 1))): out.append(dict(t=t_ + 0.09 * j, kind='detent', dir=d))
            elif k == 'key': out.append(dict(t=t_, kind='ok' if str(e.get('key', '')).lower() == 'enter' else 'key'))
            elif k in ('card_in', 'toast_in', 'toast'): out.append(dict(t=t_, kind='card'))
            elif k in ('result_in', 'tab', 'toggle', 'tab_switch'): out.append(dict(t=t_, kind='ui'))
            elif k == 'value': out.append(dict(t=t_, kind='value'))
            elif k == 'detent': out.append(dict(t=t_, kind='detent', dir=int(e.get('dir', 1))))
            elif k in ('tap', 'touch', 'press', 'swipe', 'drag', 'swipe_left', 'swipe_right'):
                x0 = float(e.get('x', e.get('x0', 120))); y0 = float(e.get('y', e.get('y0', 200)))
                d = str(e.get('dir', '')).lower()
                if k == 'swipe_left' or d in ('left', 'deny', '-1'): dx = -110
                elif k == 'swipe_right' or d in ('right', 'allow', 'accept', '1'): dx = 110
                else: dx = 0
                x1 = float(e.get('x1', x0 + dx)); y1 = float(e.get('y1', y0))
                pr = float(e.get('press', t_)); rl = float(e.get('release', pr)); ae = e.get('at_end')
                dur = (float(ae) - pr) if ae is not None else float(e.get('dur', 0.35 if x1 != x0 else 0.0) or 0.0)
                hold = max(0.0, rl - pr - dur) if 'release' in e else float(e.get('hold', 0.0) or 0.0)
                out.append(dict(t=pr, kind='tap', x=x0, y=y0, x1=x1, y1=y1, dur=dur, hold=hold))
        return out
    if name == 'ai':
        return [dict(t=1.5, kind='card'), dict(t=4.0, kind='detent', dir=1), dict(t=4.6, kind='detent', dir=1),
                dict(t=6.5, kind='ok'), dict(t=9.0, kind='card'), dict(t=11.0, kind='detent', dir=1),
                dict(t=12.5, kind='ok'), dict(t=14.0, kind='card')]
    return [dict(t=0.5 + 0.8 * i, kind='detent', dir=1) for i in range(6)] + \
           [dict(t=5.0, kind='tab'), dict(t=6.0, kind='detent', dir=1), dict(t=6.5, kind='detent', dir=1), dict(t=7.0, kind='toggle')]

def screen_clip(name):
    """map the UI clip onto the screen, clip t=0 at CLIPS[name]; falls back to the home still"""
    d = os.path.join(ROOT, 'ui2', name)
    nodes = bpy.data.materials['screen_pic'].node_tree.nodes; tx = nodes['SCRTEX']
    nodes['SCRSTR'].outputs[0].default_value = 1.5
    mp4 = os.path.join(d, f'{name}{FPS}.mp4')
    if not os.path.exists(mp4): mp4 = os.path.join(d, name + '.mp4')
    seq = sorted(f for f in os.listdir(d) if f.endswith('.png')) if os.path.isdir(d) else []
    if os.path.exists(mp4):
        img = bpy.data.images.load(mp4); img.source = 'MOVIE'; n = img.frame_duration
    elif seq:
        img = bpy.data.images.load(os.path.join(d, seq[0])); img.source = 'SEQUENCE'; n = len(seq)
    else:
        home(); return
    tx.image = img; u = tx.image_user
    u.frame_start = Fa(CLIPS[name]); u.frame_duration = n; u.frame_offset = 0; u.use_auto_refresh = True; u.use_cyclic = False
    for e in clip_events(name):
        if e['kind'] in ('card', 'notify', 'tab', 'toggle', 'ui', 'value'): ev(CLIPS[name] + e['t'], 'ui_' + e['kind'], True)

def home():
    p = os.path.join(ROOT, 'home@3x-v01.png')
    if os.path.exists(p): screen(1.5, p)

def hide(keys):
    g = G()
    for k in keys:
        for o in bpy.data.objects:
            p = o.parent
            while p is not None:
                if p == g[k]: o.hide_render = True; break
                p = p.parent

def clip_inputs(name, t0, t1, pairs):
    """animate the knob and Enter for the clip's input events that fall inside [t0, t1)"""
    evs = [e for e in clip_events(name) if t0 <= CLIPS[name] + e['t'] < t1]
    ts = [CLIPS[name] + e['t'] for e in evs if e['kind'] == 'detent']
    ds = [e.get('dir', 1) for e in evs if e['kind'] == 'detent']
    if ts: detents(ts, ds)
    ent = enter_cap(pairs)
    for e in evs:
        if e['kind'] in ('ok', 'enter', 'confirm', 'press'): press(ent, CLIPS[name] + e['t'])
    return evs

# ---------------------------------------------------------------- shots
def setup(name):
    EV.clear(); random.seed(zlib.crc32(name.encode()))   # same seed in every process, so resumed renders match
    s = bpy.context.scene; g = G(); t0, t1 = SHOTS[name]
    CUR[:] = [OLD[name][0], OLD[name][1], t0, t1]
    s.render.fps = FPS
    s.frame_start, s.frame_end = Fa(t0), Fa(t1) - 1
    leds(0.0); home()
    for o in bpy.data.objects:
        if o.parent == g['encoder']: o.hide_render = name not in ('build',)
    pairs = caps_pairs()
    s.view_settings.exposure = -0.6
    s.render.use_motion_blur = True; s.render.motion_blur_shutter = 0.5

    if name == 'tease':      # black void, light rakes across the knob's knurl, rack focus onto it
        look.rig_black_void(); screen(0.0)
        sw = light('sweep', KNOB + Vector((-0.25, -0.05, 0.10)), KNOB, 0.04, 2.0, '#FFE6C8', sx=0.3)
        light('kicker', KNOB + Vector((0.05, 0.20, 0.08)), KNOB, 0.15, 2.5, '#FFDDB8')
        key(sw, F(0.3), location=KNOB + Vector((-0.25, -0.06, 0.10))); key(sw, F(3.8), location=KNOB + Vector((0.12, -0.08, 0.12)))
        sw.constraints.new('TRACK_TO').target = g['wheel']
        co, tgt = cam(lens=85, fstop=5.6)
        path(co, tgt, [(0, KNOB + Vector((0.075, -0.115, 0.045)), KNOB + Vector((-0.004, 0.0, 0.002))),
                       (4, KNOB + Vector((0.050, -0.100, 0.036)), KNOB + Vector((0.002, 0.0, 0.002)))])
        key(g['wheel'], F(0), rotation_euler=(0, 0, 0)); key(g['wheel'], F(4), rotation_euler=(80 * DEG, 0, 0))
        expo(0, 1.2, -5.0, -1.0); handheld(co, 0.0004)
        ev(0.0, 'whoosh_in', dur=2.0)
    elif name == 'edge':     # low and fast along the front edge, a rim light racing the camera
        look.rig_black_void(); leds(18.0, 0.0, 0.0); leds_key(F(4), t=0.0); leds_key(F(8), t=-1.5)
        l = light('sweep', (-0.45, -0.22, 0.05), (0, 0, 0.0), 0.12, 7.0, '#FFE2C4', sx=0.4)
        key(l, F(4), location=(-0.45, -0.25, 0.04)); key(l, F(8), location=(0.45, -0.25, 0.04))
        co, tgt = cam(lens=40, fstop=4)
        path(co, tgt, [(4, (-0.32, -0.20, 0.022), (-0.10, -0.03, 0.010)),
                       (6.5, (-0.02, -0.25, 0.030), (0.06, -0.02, 0.012)),
                       (8, (0.20, -0.30, 0.14), (0.04, 0.0, 0.010))])
        expo(4, 4.3, -2.5, -1.1); handheld(co)
        ev(4.0, 'whoosh', dur=1.2); ev(6.6, 'whoosh', dur=1.2)
    elif name == 'build':    # everything floats exploded; parts land on the beat while the camera orbits
        R = rig_studio(); s.view_settings.exposure = -1.0
        co, tgt = cam(lens=45, fstop=11)
        orbit(co, tgt, 8, 22, -55, 30, 1.45, 0.62, 0.60, 0.30, tz=(0.20, 0.02), ease=False)
        handheld(co, 0.0006)
        off = scene.explode_offsets()
        land = dict(bottom=1, hub=2, ring=3, main=4, leds=4, switches=5, plate=6, screen=7, encoder=7.5, knob=8, top=9)
        for pk, nb in land.items():
            L = B(nb); e = g[pk]; v = Vector(off[pk]) * 1.5 + Vector((0, 0, 40))
            key(e, F(8), location=v * 1.15); key(e, Fa(L) - k(10), location=v); key(e, Fa(L), location=(0, 0, 0))
            seg(e, Fa(L) - k(10), 'EXPO', 'EASE_IN_OUT')
            if pk != 'leds': ev(L, 'land', True, part=pk, weight={'bottom': 1.0, 'top': 0.9, 'main': 0.6, 'plate': 0.6}.get(pk, 0.4))
        # the caps rain in: diagonal order from Esc, quantised to 16th notes, from 17.0 to 20.5 s
        for o, c in pairs:
            u = ((c.x + 0.16) / 0.31) * 0.75 + ((0.05 - c.y) / 0.10) * 0.25
            L = B(9.5 + round(u * 2.25 * 4) / 4)
            z = o.location.z; hi = o.location.copy(); hi.z = z + 330 + random.uniform(-15, 15)   # above the whole stack
            rest = o.location.copy(); bump = o.location.copy(); bump.z = z + 0.8
            key(o, F(8), location=hi); key(o, Fa(L) - k(9), location=hi); key(o, Fa(L), location=rest)
            key(o, Fa(L) + k(2), location=bump); key(o, Fa(L) + k(4), location=rest)
            seg(o, Fa(L) - k(9), 'EXPO', 'EASE_IN')
            ev(L, 'cap_land', True, x=round(c.x, 3))
        for o in (g['encoder'],):
            pass
    elif name == 'brk1':     # the break: the room drains to black, the camera creeps in low
        R = rig_studio(); s.view_settings.exposure = -1.0
        for _k, l in R.items(): energy(l, 22, l.data.energy); energy(l, 23.8, l.data.energy * 0.05)
        rim = light('rim2', (0.0, 0.7, 0.18), (0, 0, 0.02), 1.4, 0.0, '#FFDDB8', sx=0.05)
        energy(rim, 22, 0.0); energy(rim, 23.5, 30.0)
        co, tgt = cam(lens=55, fstop=5.6)
        path(co, tgt, [(22, (0.06, -0.55, 0.10), (0.0, 0.0, 0.012)), (24, (0.02, -0.36, 0.05), (0.0, 0.0, 0.012))])
        handheld(co, 0.0005); ev(22.0, 'riser', dur=2.0)
    elif name == 'ignite':   # drop: every LED fires on the downbeat, camera blasts back from the keys
        look.rig_dark()
        co, tgt = cam(lens=35, fstop=5.6)
        path(co, tgt, [(24, (-0.02, -0.07, 0.07), (-0.02, 0.02, 0.020)),
                       (25.5, (0.10, -0.42, 0.30), (0.0, 0.0, 0.015)),
                       (28, (0.04, -0.40, 0.26), (-0.01, 0.0, 0.015))])
        seg(co, F(24), 'EXPO', 'EASE_OUT'); seg(tgt, F(24), 'EXPO', 'EASE_OUT')
        leds_key(F(24) - k(1), strength=0.0, mode=0.0, t=0.0); leds_key(F(24) + k(1), strength=50.0); leds_key(F(28), t=-2.0)
        expo(24, 24.15, 0.1, -0.4)
        ev(24.0, 'impact'); ev(24.0, 'whoosh', dur=1.5); ev(24.0, 'led_on')
    elif name == 'ripple':   # waves of keycaps pop up across the board, on the beat
        look.rig_dark(); leds(22.0, 0.0, 0.0); leds_key(F(28), t=0.0); leds_key(F(32), t=-1.2)
        for o in [o for o in bpy.data.objects if o.type == 'LIGHT']: o.data.energy *= 0.7
        co, tgt = cam(lens=65, fstop=4.5)
        path(co, tgt, [(28, (-0.20, -0.22, 0.09), (-0.10, 0.0, 0.025)), (32, (0.10, -0.24, 0.10), (0.06, 0.0, 0.025))], kind='LINEAR')
        handheld(co, 0.0006)
        waves = [(B(0), 1), (B(2), -1), (B(4), 1), (B(6), -1)]
        tracks = {o.name: [] for o, c in pairs}
        for (w0, d) in waves:
            for o, c in pairs:
                u = (c.x + 0.16) / 0.31; u = u if d > 0 else 1 - u
                tp = w0 + u * 1.5 * BEAT
                tracks[o.name].append(tp)
        for o, c in pairs:
            z = o.location.z
            for tp in tracks[o.name]:
                for f, dz in ((Fa(tp) - k(1), 0), (Fa(tp) + k(2), 5.5), (Fa(tp) + k(6), 0)):
                    loc = o.location.copy(); loc.z = z + dz; key(o, f, location=loc)
                ev(tp + k(6) / FPS, 'cap_tap', True, x=round(c.x, 3))
            interp(o, 'SINE', 'EASE_IN_OUT')
    elif name == 'spin':     # knob macro: detent steps on the 8ths, 16ths in the last bar
        look.rig_dark()
        sw = light('streak', KNOB + Vector((-0.1, -0.06, 0.05)), KNOB, 0.02, 0.8, '#FFE2C4', sx=0.25)
        key(sw, F(32), location=KNOB + Vector((-0.12, -0.05, 0.06))); key(sw, F(36), location=KNOB + Vector((0.12, -0.05, 0.06)))
        co, tgt = cam(lens=90, fstop=6.3)
        orbit(co, tgt, 32, 36, 30, 75, 0.16, 0.12, 0.05, 0.035, centre=KNOB, step=0.25)
        ts = [B(0.5 * i) for i in range(8)] + [B(4 + 0.25 * i) for i in range(16)]
        detents(ts, [1] * len(ts)); s.view_settings.exposure = -0.9
    elif name == 'orbit':    # fast low orbit, rainbow running
        look.rig_dark(); leds(40.0, 0.0, 0.0); leds_key(F(36), t=0.0); leds_key(F(40), t=-3.0)
        co, tgt = cam(lens=28, fstop=6.3)
        orbit(co, tgt, 36, 40, -70, 35, 0.42, 0.36, 0.06, 0.10, tz=(0.012, 0.012), step=0.25)
        handheld(co, 0.0006); ev(36.0, 'whoosh', dur=3.5)
    elif name in ('ai1', 'ai2', 'ai3'):
        R = rig_studio(); s.view_settings.exposure = -0.8
        leds(4.0, 1.0, 0.0); screen_clip('ai')
        if name == 'ai1': ev(40.0, 'screen_on')
        if name == 'ai1':    # push in on the screen as the first card arrives
            co, tgt = cam(lens=60, fstop=4.5)
            path(co, tgt, [(40, SCREEN + Vector((-0.06, -0.27, 0.24)), SCREEN + Vector((-0.02, 0.0, 0.0))),
                           (46, SCREEN + Vector((-0.02, -0.16, 0.17)), SCREEN + Vector((0.0, 0.004, 0.0)))])
        elif name == 'ai2':  # low over the right hand: knob, Enter, screen in one frame
            co, tgt = cam(lens=55, fstop=6.3)
            path(co, tgt, [(46, SCREEN + Vector((0.08, -0.15, 0.15)), SCREEN + Vector((-0.01, 0.008, 0.0))),
                           (51, SCREEN + Vector((0.06, -0.17, 0.16)), SCREEN + Vector((-0.015, 0.01, 0.0)))])
        else:                # high three-quarter, slow arc across the whole board
            co, tgt = cam(lens=40, fstop=8)
            orbit(co, tgt, 51, 56, 25, 5, 0.42, 0.38, 0.42, 0.40, centre=KB + Vector((0.05, 0, 0)))
        handheld(co, 0.0005)
        clip_inputs('ai', *SHOTS[name], pairs); touches('ai', *SHOTS[name])
    elif name in ('set1', 'set2'):
        look.rig_dark(); screen_clip('set')
        evs = clip_inputs('set', *SHOTS[name], pairs); touches('set', *SHOTS[name])
        # each knob detent in the Lights tab steps the board's effect
        states = [(30, 0, 1.5), (30, 0, 0.3), (14, 1, 0.1), (40, 1, 0.1), (45, 0, 3.0), (20, 0, 0.6), (35, 1, 0.2), (45, 0, 1.0)]
        m = bpy.data.materials['rgb'].node_tree.nodes
        tt = SHOTS[name][0]; T = 0.0; st = states[0]
        leds_key(Fa(tt), strength=st[0], mode=st[1], t=T)
        for i, e in enumerate([e for e in clip_events('set') if e['kind'] in ('value', 'detent')] if not any(e['kind'] == 'value' for e in clip_events('set')) else [e for e in clip_events('set') if e['kind'] == 'value']):
            te = CLIPS['set'] + e['t']
            if not (SHOTS[name][0] <= te < SHOTS[name][1]): continue
            T -= st[2] * (te - tt); tt = te; leds_key(Fa(te), t=T)
            st = states[(i + 1) % len(states)]; leds_key(Fa(te), strength=st[0], mode=st[1])
        T -= st[2] * (SHOTS[name][1] - tt); leds_key(Fa(SHOTS[name][1]), t=T)
        for nm in ('STR', 'MODE'):
            fc = None
        nt = bpy.data.materials['rgb'].node_tree
        if nt.animation_data and nt.animation_data.action:
            for fc in fcurves(nt):
                const = ('STR' in fc.data_path) or ('MODE' in fc.data_path)
                for kp in fc.keyframe_points: kp.interpolation = 'CONSTANT' if const else 'LINEAR'
        if name == 'set1':
            co, tgt = cam(lens=45, fstop=7)
            orbit(co, tgt, 56, 60, -20, 10, 0.40, 0.36, 0.34, 0.30)
        else:
            co, tgt = cam(lens=70, fstop=4.5)
            path(co, tgt, [(60, SCREEN + Vector((0.05, -0.20, 0.14)), SCREEN + Vector((0.0, 0.01, 0.0))),
                           (64, SCREEN + Vector((0.02, -0.15, 0.12)), SCREEN + Vector((0.0, 0.01, 0.0)))])
        handheld(co, 0.0005)
    elif name == 'hub':      # slide along the back wall, raking light picks out the port icons
        look.rig_dark()
        light('portlight', PORTS + Vector((0.05, 0.35, 0.12)), PORTS, 0.3, 2.5, '#FFE9D2')
        rk = light('rake', PORTS + Vector((0.32, 0.012, 0.02)), PORTS, 0.05, 6.0, '#FFF1E2')
        co, tgt = cam(lens=60, fstop=6.3)
        path(co, tgt, [(64, PORTS + Vector((0.12, 0.20, 0.04)), PORTS + Vector((0.04, 0, 0))),
                       (67, PORTS + Vector((-0.12, 0.19, 0.06)), PORTS + Vector((-0.02, 0, 0)))])
        handheld(co, 0.0004); ev(64.0, 'whoosh', dur=2.5)
    elif name == 'lift':     # the top case, caps and knob lift away; the camera dives onto the switches
        look.rig_dark(); leds(8.0, 1.0, 0.0)
        for pk, dz in (('caps', 140), ('top', 95), ('knob', 110), ('screen', 80)):
            e = g[pk]; key(e, F(67.5), location=(0, 0, 0)); key(e, F(68.5), location=(0, 0, dz))
            seg(e, F(67.5), 'EXPO', 'EASE_IN_OUT')
        ev(67.5, 'lift')
        co, tgt = cam(lens=50, fstop=3.5)
        P = Vector((-0.040, -0.030, 0.0138))
        path(co, tgt, [(67, P + Vector((-0.10, -0.22, 0.16)), P + Vector((0.0, 0.03, 0))),
                       (70, P + Vector((-0.06, -0.11, 0.055)), P + Vector((0.01, 0.025, 0)))])
        handheld(co, 0.0004); ev(68.0, 'whoosh', dur=1.5)
    elif name == 'under':    # break: the bare mainboard turns over in low light
        look.rig_dark(); hide(['top', 'caps', 'knob', 'screen', 'ring', 'bottom', 'hub', 'encoder', 'plate'])
        for o in bpy.data.objects:
            if o.name == 'floor': o.hide_render = True
        for pk in ('main', 'switches', 'leds'): g[pk].location.z = 250
        light('under', (-0.35, -0.35, 0.05), (0.0, 0.0, 0.25), 0.6, 10.0, '#F4F2EE')
        light('under2', (0.35, 0.25, 0.08), (0.0, 0.0, 0.25), 0.5, 6.0, '#FFF1E2')
        co, tgt = cam(lens=40, fstop=6)
        path(co, tgt, [(70, (0.16, -0.17, 0.05), (0.05, -0.03, 0.25)), (72, (0.08, -0.14, 0.02), (0.02, -0.02, 0.25))])
        handheld(co, 0.0005); ev(70.0, 'riser', dur=2.0)
    elif name == 'stack':    # drop 2: the board hangs exploded, then slams together part by part on the beats
        look.rig_dark(); leds(6.0, 0.0, 0.0); leds_key(F(72), strength=6.0, t=0.0); leds_key(Fa(B(4)) - k(1), strength=6.0); leds_key(Fa(B(4)) + k(1), strength=45.0); leds_key(F(76), t=-2.5)
        off = scene.explode_offsets()
        order = [('caps', 'top', 'knob'), ('screen', 'encoder'), ('plate', 'switches'), ('main', 'leds', 'ring', 'hub')]
        beats = [B(4), B(3), B(2), B(1)]
        for grp_, L in zip(order, beats):
            for pk in grp_:
                v = Vector(off[pk]) * 1.3
                key(g[pk], F(72), location=v); key(g[pk], Fa(L) - k(6), location=v); key(g[pk], Fa(L), location=(0, 0, 0))
                seg(g[pk], Fa(L) - k(6), 'EXPO', 'EASE_IN')
            ev(L, 'land', True, part=grp_[0], weight=0.8)
        for o in bpy.data.objects:
            if o.parent == g['encoder']: o.hide_render = False
        co, tgt = cam(lens=35, fstop=8)
        orbit(co, tgt, 72, 76, 50, -10, 0.95, 0.55, 0.50, 0.26, tz=(0.13, 0.015), step=0.25)
        handheld(co, 0.0006); ev(72.0, 'impact'); ev(72.0, 'whoosh', dur=2.0); ev(B(4), 'led_on', True)
    elif name == 'macro':    # low macro slide over the caps, shallow focus, colour drifting under them
        look.rig_dark(); leds(30.0, 0.0, 0.0); leds_key(F(76), t=0.3); leds_key(F(80), t=-1.0)
        co, tgt = cam(lens=85, fstop=11)
        path(co, tgt, [(76, (-0.17, -0.12, 0.05), (-0.10, -0.012, 0.027)), (80, (0.04, -0.13, 0.055), (0.07, -0.012, 0.027))], kind='LINEAR')
        handheld(co, 0.0004)
    elif name == 'reveal':   # big pull back in the cream studio
        R = rig_studio(); s.view_settings.exposure = -1.0; leds(5.0, 1.0, 0.0); leds_key(F(80), t=0.0); leds_key(F(84), t=-0.5)
        co, tgt = cam(lens=40, fstop=8)
        path(co, tgt, [(80, KB + Vector((0.10, -0.18, 0.10)), KB + Vector((0.06, 0.0, 0.0))),
                       (84, KB + Vector((-0.22, -0.55, 0.36)), KB)])
        seg(co, F(80), 'SINE', 'EASE_IN_OUT'); seg(tgt, F(80), 'SINE', 'EASE_IN_OUT')
        handheld(co, 0.0005); ev(80.0, 'whoosh', dur=2.0)
    elif name == 'end':      # quiet top-down hold for the end card
        R = rig_studio(); s.view_settings.exposure = -1.0; leds(3.0, 1.0, 0.0)
        co, tgt = cam(lens=50, fstop=11)
        path(co, tgt, [(84, KB + Vector((0.0, -0.30, 0.62)), KB + Vector((0, 0.01, 0))), (90, KB + Vector((0.0, -0.27, 0.56)), KB + Vector((0, 0.01, 0)))])
        expo(88.5, 90, -1.0, -6.0); ev(85.0, 'logo')
    EV[:] = sorted([e for e in EV if t0 <= e['t'] < t1 or (e['kind'] == 'key_up' and t0 <= e['t'] < t1 + 0.3)], key=lambda e: e['t'])
    return s.frame_start, s.frame_end

# ---------------------------------------------------------------- touch: a fingertip that taps the screen
def skin_mats():
    sk = scene.mat('skin', '#D2A086', rough=0.42, sss=0.6, spec=0.4)
    b = sk.node_tree.nodes['Principled BSDF']
    b.inputs['Subsurface Radius'].default_value = (1.0, 0.35, 0.2); b.inputs['Subsurface Scale'].default_value = 0.0025
    nl = scene.mat('nail', '#E3B4A4', rough=0.22, sss=0.15, spec=0.5, coat=0.4)
    return sk, nl

def finger():
    """an organic index finger built from metaballs; tip pad at the origin, finger running up local +Z"""
    mb = bpy.data.metaballs.new('finger'); mb.resolution = 0.0008; mb.render_resolution = 0.0005; mb.threshold = 0.6
    def el(kind, co, r, size_x=None, rot=None):
        e = mb.elements.new(type=kind); e.co = co; e.radius = r
        if kind == 'ELLIPSOID': e.size_x = e.size_y = e.size_z = 1.0
        if size_x is not None: e.size_x = size_x
        if rot is not None: e.rotation = rot
    from mathutils import Quaternion
    q = Quaternion((0, 1, 0), math.pi / 2)            # capsules run along their local X; turn them to Z
    # an adult index finger is ~16-18 mm wide at the tip pad, wider and a little flattened at each joint
    el('ELLIPSOID', (0, 0.0, 0.0090), 0.0095, None, None); mb.elements[-1].size_x = 1.0; mb.elements[-1].size_y = 0.82; mb.elements[-1].size_z = 1.15
    el('CAPSULE', (0, 0.0003, 0.024), 0.0098, 0.011, q)
    el('ELLIPSOID', (0, 0.0002, 0.036), 0.0108, None, None); mb.elements[-1].size_y = 0.85     # middle knuckle
    el('CAPSULE', (0, -0.002, 0.052), 0.0106, 0.012, Quaternion((1, 0, 0), -0.10) @ q)
    el('ELLIPSOID', (0, -0.004, 0.068), 0.0118, None, None); mb.elements[-1].size_y = 0.86     # second knuckle
    el('CAPSULE', (0, -0.009, 0.100), 0.0122, 0.028, Quaternion((1, 0, 0), -0.20) @ q)
    el('ELLIPSOID', (0.016, -0.02, 0.150), 0.035, None, None); mb.elements[-1].size_y = 0.45   # start of the hand, off frame
    ob = bpy.data.objects.new('finger_mb', mb); bpy.context.scene.collection.objects.link(ob)
    bpy.context.view_layer.objects.active = ob; ob.select_set(True)
    bpy.ops.object.convert(target='MESH'); f = bpy.context.active_object; f.name = 'finger'
    bpy.ops.object.shade_smooth()
    sk, nl = skin_mats(); f.data.materials.append(sk)
    # nail: a thin curved shell on the back of the last joint
    bpy.ops.mesh.primitive_uv_sphere_add(segments=48, ring_count=24, radius=1, location=(0, 0.0071, 0.0135))
    n = bpy.context.active_object; n.name = 'nail'; n.scale = (0.0064, 0.0011, 0.0082); n.rotation_euler = (-0.18, 0, 0)
    bpy.ops.object.shade_smooth(); n.data.materials.append(nl); n.parent = f
    # skin pores / fine wrinkles
    tex = bpy.data.textures.new('skin_bump', 'CLOUDS'); tex.noise_scale = 0.0006
    d = f.modifiers.new('pores', 'DISPLACE'); d.texture = tex; d.strength = 0.00006; d.texture_coords = 'GLOBAL'
    rig = bpy.data.objects.new('finger_rig', None); bpy.context.scene.collection.objects.link(rig); f.parent = rig
    return rig

def screen_point(px, py, W=240, H=320):
    """panel pixel -> world point on the screen glass"""
    g = G(); bpy.context.view_layer.update()
    pic = bpy.data.objects['scr_pic']
    u, v = px / W, py / H
    loc = Vector(((u - 0.5), (0.5 - v), 0.0))       # scr_pic is a unit plane scaled to the picture size (scale applied)
    bb = [pic.matrix_world @ Vector(c) for c in pic.bound_box]
    xs = [p.x for p in bb]; ys = [p.y for p in bb]; zs = [p.z for p in bb]
    lo = Vector((min(xs), min(ys), max(zs))); hi = Vector((max(xs), max(ys), max(zs)))
    return Vector((lo.x + (hi.x - lo.x) * u, hi.y - (hi.y - lo.y) * v, hi.z + 0.0013))  # glass top sits ~1.2 mm above the picture

def touches(name, t0, t1):
    taps = [e for e in clip_events(name) if e['kind'] == 'tap' and t0 - 0.6 <= CLIPS[name] + e['t'] < t1 + 0.6]
    if not taps: return
    SHOW_FINGER = False   # Tiam: no 3D finger; touches are drawn as circles in the UI clip (touch_overlay.py)
    rig = finger() if SHOW_FINGER else bpy.data.objects.new('finger_rig', None)
    away = Vector((0.03, -0.09, 0.07))               # finger rests out of shot, toward the viewer and above
    aim = Vector((0.0, 0.55, -0.83)).normalized()    # pointing down and away, about 34 degrees off the glass
    rig.rotation_euler = aim.to_track_quat('-Z', 'Y').to_euler()
    for i, e in enumerate(taps):
        tt = CLIPS[name] + e['t']; p = screen_point(e.get('x', 120), e.get('y', 200)); hold = max(e.get('hold', 0.0), 1 / 24)
        q = screen_point(e.get('x1', e.get('x', 120)), e.get('y1', e.get('y', 200))); sd = e.get('dur', 0.0)
        prev_gap = tt - (CLIPS[name] + taps[i - 1]['t']) if i else 9
        ev(tt, 'tap', True)
        hover = p + Vector((0, -0.012, 0.016))
        if prev_gap > 1.2: key(rig, Fa(tt - 0.55), location=p + away)
        key(rig, Fa(tt - 0.12), location=hover); key(rig, Fa(tt), location=p)
        if sd > 0:   # swipe: slide across the glass, slightly fast in the middle, then lift
            mid = p.lerp(q, 0.5); key(rig, Fa(tt + sd * 0.5), location=mid); key(rig, Fa(tt + sd), location=q)
            key(rig, Fa(tt + sd + hold), location=q); p = q; tt = tt + sd
            ev(tt - sd, 'swipe', True, dir=1 if q.x > mid.x - 1e-6 else -1, dur=sd)
        else:
            key(rig, Fa(tt + hold), location=p)
        hover = p + Vector((0, -0.012, 0.016))
        key(rig, Fa(tt + hold + 0.14), location=hover); ev(tt + hold, 'release', True)
        nxt = (CLIPS[name] + taps[i + 1]['t']) - tt if i + 1 < len(taps) else 9
        if nxt > 1.2: key(rig, Fa(tt + hold + 0.6), location=p + away)
    for fc in fcurves(rig):
        for kp in fc.keyframe_points: kp.interpolation = 'BEZIER'; kp.easing = 'AUTO'
