# Shot definitions. Usage (in Blender python):  shots.setup(name) -> (frame_start, frame_end)
import bpy, math, json
from mathutils import Vector, Matrix
import scene, look

DEG = math.pi / 180
KB = Vector((0.008, 0.002, 0.016))      # keyboard centre (m)
KNOB = Vector((0.1532, 0.0545, 0.0265))
SCREEN = Vector((0.1532, 0.0085, 0.0215))
PORTS = Vector((0.002, 0.082, 0.008))

def G():
    g = {}
    for o in bpy.data.objects:
        if o.name.startswith('G_'): g[o.name[2:]] = o
    return g

def key(obj, frame, **kw):
    for k, v in kw.items():
        setattr(obj, k, v); obj.keyframe_insert(k, frame=frame)

def fcurves(o):
    ad = o.animation_data
    if not (ad and ad.action): return []
    try: return list(ad.action.fcurves)
    except AttributeError:
        return [fc for l in ad.action.layers for s in l.strips for cb in s.channelbags for fc in cb.fcurves]

def snap(o, kind='BACK', easing='EASE_OUT'):
    for fc in fcurves(o):
        for kp in fc.keyframe_points: kp.interpolation = kind; kp.easing = easing
        o['custom_ease'] = 1

def ease_all(kind='BEZIER', easing='AUTO'):
    for o in bpy.data.objects:
        if o.get('custom_ease'): continue
        ad = o.animation_data
        if ad and ad.action:
            try:
                fcs = ad.action.fcurves
            except AttributeError:
                fcs = [fc for l in ad.action.layers for s in l.strips for cb in s.channelbags for fc in cb.fcurves]
            for fc in fcs:
                for kp in fc.keyframe_points:
                    kp.interpolation = kind; kp.easing = easing

def leds(strength, mode=0.0, t=0.0):
    m = bpy.data.materials['rgb'].node_tree.nodes
    m['STR'].outputs[0].default_value = strength; m['MODE'].outputs[0].default_value = mode; m['T'].outputs[0].default_value = t

def leds_key(frame, strength=None, mode=None, t=None):
    m = bpy.data.materials['rgb'].node_tree.nodes
    for nm, v in (('STR', strength), ('MODE', mode), ('T', t)):
        if v is not None:
            m[nm].outputs[0].default_value = v; m[nm].outputs[0].keyframe_insert('default_value', frame=frame)

def screen(strength=None, image=None):
    nodes = bpy.data.materials['screen_pic'].node_tree.nodes
    if strength is not None: nodes['SCRSTR'].outputs[0].default_value = strength
    if image: nodes['SCRTEX'].image = bpy.data.images.load(image)

def setup(name, preview_image=None):
    s = bpy.context.scene
    g = G()
    leds(0.0); screen(0.0 if not preview_image else 1.4, preview_image)
    s.frame_start = 1
    for o in bpy.data.objects:  # the encoder sits under the cover; only the exploded view shows it
        if o.parent == g['encoder']: o.hide_render = (name != 'explode')
    if name == 'tease':      # macro on the knurl, dark
        look.rig_black_void()
        area = look.area('spot', (0.20, 0.10, 0.09), KNOB, 0.15, 3.0, '#FFE6C8', sx=0.02)
        co, tgt = look.camera(lens=100, fstop=8)
        key(co, 1, location=KNOB + Vector((0.05, -0.09, 0.05))); key(tgt, 1, location=KNOB + Vector((-0.006, -0.004, 0.003)))
        key(co, 96, location=KNOB + Vector((0.035, -0.085, 0.045))); key(tgt, 96, location=KNOB + Vector((0.004, -0.004, 0.003)))
        key(g['wheel'], 1, rotation_euler=(0, 0, 0)); key(g['wheel'], 96, rotation_euler=(70 * DEG, 0, 0))
        s.frame_end = 96
    elif name == 'edge':     # rim light slides along the front edge
        look.rig_black_void()
        l = look.area('sweep', (-0.35, -0.25, 0.03), (0, 0, 0.0), 0.12, 6.0, '#FFE2C4', sx=0.4)
        key(l, 1, location=(-0.45, -0.22, 0.05)); key(l, 96, location=(0.45, -0.22, 0.05))
        co, tgt = look.camera(lens=60, fstop=5.6)
        key(co, 1, location=(-0.30, -0.24, 0.035)); key(tgt, 1, location=(0.0, -0.06, 0.008))
        key(co, 96, location=(-0.22, -0.26, 0.03)); key(tgt, 96, location=(0.05, -0.06, 0.008))
        s.frame_end = 96
    elif name == 'explode':  # 10 s: exploded, orbit, parts settle in order
        look.rig_cream()
        co, tgt = look.camera(lens=45, fstop=11)
        N = 240
        for f, ang, h, d, tz in ((1, -40, 0.45, 0.98, 0.095), (150, -8, 0.40, 0.86, 0.06), (N, 18, 0.30, 0.62, 0.02)):
            a = ang * DEG
            key(co, f, location=KB + Vector((math.sin(a) * d, -math.cos(a) * d, h))); key(tgt, f, location=KB + Vector((0, 0, tz)))
        order = ['bottom', 'hub', 'ring', 'main', 'leds', 'switches', 'plate', 'screen', 'encoder', 'knob', 'top', 'caps']
        off = scene.explode_offsets()
        t0, step, dur = 50, 12, 23
        for i, k in enumerate(order):
            e = g[k]; v = Vector(off[k])
            land = t0 + dur + i * step - (8 if k in ('leds',) else 0)
            if k == 'leds': land = t0 + dur + order.index('main') * step
            key(e, 1, location=v); key(e, land - 16, location=v)
            key(e, land, location=(0, 0, 0))
            for fc in fcurves(e):
                for kp in fc.keyframe_points: kp.interpolation = 'EXPO'; kp.easing = 'EASE_IN_OUT'
            e['custom_ease'] = 1
        s.frame_end = N
    elif name == 'caps':     # keycaps lift in a wave, revealing switches and plate
        look.rig_dark()
        co, tgt = look.camera(lens=60, fstop=7)
        key(co, 1, location=(-0.20, -0.26, 0.17)); key(tgt, 1, location=(-0.05, 0.0, 0.025))
        key(co, 96, location=(-0.15, -0.25, 0.15)); key(tgt, 96, location=(-0.03, 0.0, 0.025))
        caps = [o for o in bpy.data.objects if o.parent == g['caps']]
        for o in caps:
            x = o.matrix_world.translation.x if False else 0
        bpy.context.view_layer.update()
        for o in caps:
            bb = sum((o.matrix_world @ Vector(c) for c in o.bound_box), Vector()) / 8
            d = (bb.x + 0.16) / 0.33
            f0 = 8 + int(d * 30)
            key(o, 1, location=o.location.copy()); key(o, f0, location=o.location.copy())
            up = o.location.copy(); up.z += 45
            key(o, f0 + 18, location=up)
        s.frame_end = 96
    elif name == 'rgb':      # LEDs wake up in a wave, dark room
        look.rig_black_void()
        for l in [o for o in bpy.data.objects if o.type == 'LIGHT']: l.data.energy *= 0.35
        co, tgt = look.camera(lens=50, fstop=8)
        key(co, 1, location=(0.10, -0.40, 0.30)); key(tgt, 1, location=KB)
        key(co, 96, location=(0.03, -0.37, 0.27)); key(tgt, 96, location=KB + Vector((-0.01, 0, 0)))
        leds_key(1, strength=0.0, mode=0.0, t=0.0)
        leds_key(20, strength=0.0); leds_key(40, strength=40.0)
        leds_key(96, t=-1.5)
        s.frame_end = 96
    elif name == 'knob':     # knob turning, dark
        look.rig_dark()
        co, tgt = look.camera(lens=85, fstop=4)
        key(co, 1, location=KNOB + Vector((0.11, -0.12, 0.08))); key(tgt, 1, location=KNOB)
        key(co, 120, location=KNOB + Vector((0.07, -0.13, 0.06))); key(tgt, 120, location=KNOB + Vector((-0.005, -0.01, 0)))
        key(g['wheel'], 1, rotation_euler=(0, 0, 0)); key(g['wheel'], 120, rotation_euler=(-200 * DEG, 0, 0))
        s.frame_end = 120
    elif name == 'screen':   # screen hero, slight push (screen composited in post)
        look.rig_dark()
        co, tgt = look.camera(lens=70, fstop=5.6)
        key(co, 1, location=SCREEN + Vector((-0.05, -0.20, 0.17))); key(tgt, 1, location=SCREEN + Vector((-0.012, 0, 0)))
        s.frame_end = 1
    elif name == 'ai':       # screen + knob close, cream
        look.rig_cream()
        co, tgt = look.camera(lens=65, fstop=6)
        key(co, 1, location=SCREEN + Vector((0.07, -0.17, 0.20))); key(tgt, 1, location=SCREEN + Vector((0.0, 0.018, 0)))
        s.frame_end = 1
    elif name == 'hub':      # back ports
        look.rig_dark()
        l = look.area('portlight', (0.05, 0.35, 0.12), PORTS, 0.3, 2.5, '#FFE9D2')
        # raking light along the back wall so the engraved port icons read
        look.area('rake', tuple(PORTS + Vector((0.32, 0.012, 0.02))), tuple(PORTS), 0.05, 6.0, '#FFF1E2')
        co, tgt = look.camera(lens=60, fstop=9)
        key(co, 1, location=PORTS + Vector((-0.13, 0.22, 0.06))); key(tgt, 1, location=PORTS + Vector((0.0, 0, 0)))
        s.frame_end = 1
    elif name == 'plate':    # plate + switches + mainboard sandwich, no case, no caps; macro on the plate art
        look.rig_dark()
        for k in ('top', 'caps', 'knob', 'screen', 'ring', 'bottom', 'hub', 'encoder'):
            for o in bpy.data.objects:
                if o.parent == g[k] or (o.parent and o.parent.parent == g[k]): o.hide_render = True
        for o in bpy.data.objects:
            if o.name == 'floor': o.location.z = -0.004
        P = Vector((-0.040, -0.050, 0.0138))
        co, tgt = look.camera(lens=50, fstop=6)
        key(co, 1, location=P + Vector((-0.10, -0.15, 0.085))); key(tgt, 1, location=P + Vector((0.0, 0.02, 0)))
        s.frame_end = 1
    elif name == 'pcb':      # underside of the mainboard: sockets, LEDs, chip
        look.rig_dark()
        for k in ('top', 'caps', 'knob', 'screen', 'ring', 'bottom', 'hub', 'encoder', 'plate'):
            for o in bpy.data.objects:
                if o.parent == g[k] or (o.parent and o.parent.parent == g[k]): o.hide_render = True
        for o in bpy.data.objects:
            if o.name == 'floor': o.hide_render = True
        g['main'].location.z = 250; g['switches'].location.z = 250
        l = look.area('under', (-0.35, -0.35, 0.05), (0.0, 0.0, 0.25), 0.6, 14.0, '#F4F2EE')
        l2 = look.area('under2', (0.35, 0.25, 0.08), (0.0, 0.0, 0.25), 0.5, 8.0, '#FFF1E2')
        co, tgt = look.camera(lens=40, fstop=8)
        key(co, 1, location=(0.13, -0.15, 0.03)); key(tgt, 1, location=(0.06, -0.03, 0.25))
        s.frame_end = 1
    elif name == 'hero':     # orbit, cream, warm LEDs
        look.rig_cream()
        co, tgt = look.camera(lens=50, fstop=8)
        N = 192
        for f, ang in ((1, -35), (N, 25)):
            a = ang * DEG
            key(co, f, location=KB + Vector((math.sin(a) * 0.55, -math.cos(a) * 0.55, 0.30))); key(tgt, f, location=KB)
        leds(6.0, mode=1.0, t=0.0); leds_key(1, t=0.0); leds_key(N, t=-0.6)
        s.frame_end = N
    ease_all()
    # per-shot exposure so the cream case never clips (checked: no more than a few highlight pixels at 1.0)
    s.view_settings.exposure = dict(hub=-0.7, hero=-1.1, explode=-0.9, edge=-1.1, tease=-1.0, ai=-0.4, screen=-0.2, caps=-0.2, knob=-0.2).get(name, 0.0)
    return s.frame_start, s.frame_end
