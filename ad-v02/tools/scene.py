# Builds the Dachshund70 assembly in Blender from meshes made by step2mesh.py.
# Units: parts in mm under ROOT (scale 0.001). Frames: W = bottom-shell frame, S = seam frame (tilted 4 deg).
import bpy, json, math, os, colorsys
from mathutils import Matrix, Vector, Euler

MESH = os.environ.get('MESH', '/home/user/work/mesh')
DEG = math.pi / 180

def hexc(h, a=1.0):
    h = h.lstrip('#'); c = [int(h[i:i+2], 16) / 255 for i in (0, 2, 4)]
    c = [x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in c]
    return (*c, a)

PAL = dict(cream='#F6EFE4', espresso='#2A1F19', terracotta='#A84A26', ochre='#C4922F', sage='#56693F',
           case='#EFE6D6', green='#2F7F4F', taupe='#D8CBB5')

def mat(name, color, rough=0.5, metal=0.0, coat=0.0, sss=0.0, spec=0.5, emit=None, estr=0.0, transm=0.0):
    m = bpy.data.materials.get(name)
    if m: return m
    m = bpy.data.materials.new(name); m.use_nodes = True
    b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = hexc(color) if isinstance(color, str) else color
    b.inputs['Roughness'].default_value = rough
    b.inputs['Metallic'].default_value = metal
    b.inputs['Coat Weight'].default_value = coat
    b.inputs['Specular IOR Level'].default_value = spec
    if sss:
        b.inputs['Subsurface Weight'].default_value = sss
        b.inputs['Subsurface Radius'].default_value = (1.0, 0.8, 0.6)
        b.inputs['Subsurface Scale'].default_value = 0.0015
    if transm: b.inputs['Transmission Weight'].default_value = transm
    if emit:
        b.inputs['Emission Color'].default_value = hexc(emit) if isinstance(emit, str) else emit
        b.inputs['Emission Strength'].default_value = estr
    return m

def noise_bump(m, scale=4000, strength=0.08):
    nt = m.node_tree; b = nt.nodes['Principled BSDF']
    tc = nt.nodes.new('ShaderNodeTexCoord'); n = nt.nodes.new('ShaderNodeTexNoise')
    n.inputs['Scale'].default_value = scale; n.inputs['Detail'].default_value = 2
    bp = nt.nodes.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = strength; bp.inputs['Distance'].default_value = 0.0002
    nt.links.new(tc.outputs['Object'], n.inputs['Vector']); nt.links.new(n.outputs['Fac'], bp.inputs['Height'])
    nt.links.new(bp.outputs['Normal'], b.inputs['Normal'])

def softbreak(radius=0.00035):
    # KeyShot-style edge rounding at render time: a Bevel node on every surface material.
    for m in bpy.data.materials:
        if not m.use_nodes or 'Principled BSDF' not in m.node_tree.nodes or m.get('sb'): continue
        nt = m.node_tree; b = nt.nodes['Principled BSDF']
        bv = nt.nodes.new('ShaderNodeBevel'); bv.samples = 6; bv.inputs['Radius'].default_value = radius
        bumps = [n for n in nt.nodes if n.type == 'BUMP']
        if bumps: nt.links.new(bv.outputs['Normal'], bumps[0].inputs['Normal'])
        else: nt.links.new(bv.outputs['Normal'], b.inputs['Normal'])
        m['sb'] = 1

GERB = '/home/user/work/gerb'

def pcb_material(name, prefix, mask='#141414', silk='#F2F2F2', mask_rough=0.5, fr4='#B8A57A', copper_tint=0.06):
    meta = json.load(open(f'{GERB}/{prefix}_meta.json'))
    (x0, y0), (x1, y1) = meta['bounds']
    m = bpy.data.materials.new(name); m.use_nodes = True; m['sb'] = 1
    nt = m.node_tree; nodes = nt.nodes; L = nt.links
    b = nodes['Principled BSDF']
    tc = nodes.new('ShaderNodeTexCoord')
    sep = nodes.new('ShaderNodeSeparateXYZ'); L.new(tc.outputs['Object'], sep.inputs[0])
    mu = nodes.new('ShaderNodeMapRange'); mu.inputs[1].default_value = x0; mu.inputs[2].default_value = x1
    mv = nodes.new('ShaderNodeMapRange'); mv.inputs[1].default_value = y0; mv.inputs[2].default_value = y1
    L.new(sep.outputs['X'], mu.inputs[0]); L.new(sep.outputs['Y'], mv.inputs[0])
    comb = nodes.new('ShaderNodeCombineXYZ'); L.new(mu.outputs[0], comb.inputs[0]); L.new(mv.outputs[0], comb.inputs[1])
    nsep = nodes.new('ShaderNodeSeparateXYZ'); L.new(tc.outputs['Normal'], nsep.inputs[0])
    top = nodes.new('ShaderNodeMath'); top.operation = 'GREATER_THAN'; top.inputs[1].default_value = 0.0
    L.new(nsep.outputs['Z'], top.inputs[0])
    def tex(layer):
        outs = []
        for side in ('top', 'bottom'):
            path = f'{GERB}/{prefix}_{side}_{layer}.png'
            t = nodes.new('ShaderNodeTexImage'); t.extension = 'CLIP'
            if os.path.exists(path):
                t.image = bpy.data.images.load(path); t.image.colorspace_settings.name = 'Non-Color'
            L.new(comb.outputs[0], t.inputs['Vector']); outs.append(t)
        mx = nodes.new('ShaderNodeMix'); mx.data_type = 'FLOAT'
        L.new(top.outputs[0], mx.inputs['Factor'])
        L.new(outs[1].outputs['Color'], mx.inputs[2]); L.new(outs[0].outputs['Color'], mx.inputs[3])
        return mx.outputs[0]
    cu, op, sk = tex('copper'), tex('mask'), tex('silk')
    def mixc(fac, a, bcol):
        mx = nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'; L.new(fac, mx.inputs['Factor'])
        for i, c in ((6, a), (7, bcol)):
            if isinstance(c, tuple): mx.inputs[i].default_value = c
            else: L.new(c, mx.inputs[i])
        return mx.outputs[2]
    def mixf(fac, a, bv):
        mx = nodes.new('ShaderNodeMix'); mx.data_type = 'FLOAT'; L.new(fac, mx.inputs['Factor'])
        for i, c in ((2, a), (3, bv)):
            if isinstance(c, float): mx.inputs[i].default_value = c
            else: L.new(c, mx.inputs[i])
        return mx.outputs[0]
    mc = hexc(mask); cu_under = tuple(min(1, x * (1 + copper_tint * 6) + copper_tint * 0.15) for x in mc[:3]) + (1,)
    gold = hexc('#D9AE5A')
    # opening: copper -> gold, else bare FR4
    opening_col = mixc(cu, hexc(fr4), gold)
    masked_col = mixc(cu, mc, cu_under)
    col = mixc(op, masked_col, opening_col)
    col = mixc(sk, col, hexc(silk))
    L.new(col, b.inputs['Base Color'])
    metal = nodes.new('ShaderNodeMath'); metal.operation = 'MULTIPLY'; L.new(op, metal.inputs[0]); L.new(cu, metal.inputs[1])
    L.new(metal.outputs[0], b.inputs['Metallic'])
    r1 = mixf(metal.outputs[0], mask_rough, 0.28); r2 = mixf(sk, r1, 0.65)
    nz = nodes.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 0.08; L.new(tc.outputs['Object'], nz.inputs['Vector'])
    rr = nodes.new('ShaderNodeMath'); rr.operation = 'MULTIPLY_ADD'; L.new(nz.outputs['Fac'], rr.inputs[0]); rr.inputs[1].default_value = 0.18
    L.new(r2, rr.inputs[2]); L.new(rr.outputs[0], b.inputs['Roughness'])
    b.inputs['Coat Weight'].default_value = 0.15
    # relief: copper under mask and silk ink stand proud a few microns
    h = nodes.new('ShaderNodeMath'); h.operation = 'ADD'; L.new(mixf(op, cu, 0.0), h.inputs[0]); L.new(sk, h.inputs[1])
    bp = nodes.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = 0.35; bp.inputs['Distance'].default_value = 0.00004
    L.new(h.outputs[0], bp.inputs['Height'])
    bv = nodes.new('ShaderNodeBevel'); bv.samples = 6; bv.inputs['Radius'].default_value = 0.0002
    L.new(bv.outputs['Normal'], bp.inputs['Normal']); L.new(bp.outputs['Normal'], b.inputs['Normal'])
    return m

def empty(name, parent=None, mtx=None):
    e = bpy.data.objects.new(name, None); bpy.context.scene.collection.objects.link(e)
    e.empty_display_size = 10
    if parent: e.parent = parent
    if mtx is not None: e.matrix_basis = mtx
    return e

def load_dir(d, parent, matfn, local=Matrix(), skip=lambda p: False):
    parts = json.load(open(os.path.join(MESH, d, 'parts.json'))); objs = []
    for p in parts:
        if skip(p): continue
        bpy.ops.wm.stl_import(filepath=os.path.join(MESH, d, p['file']))
        o = bpy.context.selected_objects[0]
        o.name = f"{d}:{p['name']}"[:60]
        o['pname'] = p['name']; o['ppath'] = '/'.join(p['path'])
        o.parent = parent; o.matrix_basis = local
        m = matfn(p, o)
        if m: o.data.materials.append(m)
        objs.append(o)
    return objs

def smooth(objs, angle=30):
    for o in objs:
        for poly in o.data.polygons: poly.use_smooth = True
        try:
            o.data.set_sharp_from_angle(angle=angle * DEG)
        except Exception:
            mod = o.modifiers.new('ws', 'WEIGHTED_NORMAL')

def join(objs, name):
    if len(objs) <= 1:
        if objs: objs[0].name = name
        return objs[0] if objs else None
    bpy.ops.object.select_all(action='DESELECT')
    for o in objs: o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    bpy.ops.object.join(); objs[0].name = name
    return objs[0]

def box(name, size, loc, m, parent, bevel=0.0):
    bpy.ops.mesh.primitive_cube_add(size=1)
    o = bpy.context.active_object; o.name = name
    o.scale = size; o.location = loc; o.parent = parent
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    if bevel:
        bm = o.modifiers.new('bv', 'BEVEL'); bm.width = bevel; bm.segments = 3
    o.data.materials.append(m)
    return o

BUTTONS = [(206.6, -143.762), (206.6, -152.762)]
MODS = ('Esc', 'Tab', 'Caps', 'Shift', 'Ctrl', 'Alt', 'Win', 'Fn', 'Enter', 'Backspace', 'Bksp', 'Menu', 'Del', 'Ins',
        'PgUp', 'PgDn', 'Home', 'End', 'Up', 'Down', 'Left', 'Right', 'Super', 'Cmd', 'Opt', 'Prt', 'Gui', 'Mo', 'Pause')

# KeyGeek Y2X-style switches (clear PC housings, pink POM stem/slider, gold leaf, steel spring)
# and Knight-style stabs. Each switch STEP part is split into loose pieces and each piece gets a material.
SW_PARTS = {58456: 'spring', 5939: 'bottom', 2895: 'top', 2108: 'leaf', 2049: 'slider', 1081: 'stem'}
STAB_PARTS = {7536: 'stab_stem', 1531: 'stab_house', 1092: 'stab_wire'}

def sw_mats():
    def clear(name, color, rough):
        # Clear polycarbonate, matched to KeyGeek Y2X product photos in a one-switch lookdev scene
        # (tools/lookdev.py): real refraction (IOR 1.586), no tint, near-zero roughness.
        # Shadow rays pass (stands in for caustics, so the pink slider inside stays lit), rays deeper than
        # 5 glass hits pass (no black from trapped paths), and a camera ray that meets a back face before
        # entering any glass passes (the STEP tessellation leaves a few open patches).
        m = mat(name, color, rough=rough, transm=1.0, spec=0.5)
        m['sb'] = 1; m['imp'] = 1
        nt = m.node_tree; b = nt.nodes['Principled BSDF']; out = nt.nodes['Material Output']
        b.inputs['IOR'].default_value = 1.586
        bv = nt.nodes.new('ShaderNodeBevel'); bv.samples = 6; bv.inputs['Radius'].default_value = 0.00025
        tc = nt.nodes.new('ShaderNodeTexCoord'); nz = nt.nodes.new('ShaderNodeTexNoise')
        nz.inputs['Scale'].default_value = 9000; nz.inputs['Detail'].default_value = 2
        bp = nt.nodes.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = 0.004; bp.inputs['Distance'].default_value = 0.0002
        nt.links.new(tc.outputs['Object'], nz.inputs['Vector']); nt.links.new(nz.outputs['Fac'], bp.inputs['Height'])
        nt.links.new(bv.outputs['Normal'], bp.inputs['Normal']); nt.links.new(bp.outputs['Normal'], b.inputs['Normal'])
        lp = nt.nodes.new('ShaderNodeLightPath')
        def op(o, a_, b_):
            n = nt.nodes.new('ShaderNodeMath'); n.operation = o
            for i, v in enumerate((a_, b_)):
                if isinstance(v, float): n.inputs[i].default_value = v
                else: nt.links.new(v, n.inputs[i])
            return n.outputs[0]
        geo = nt.nodes.new('ShaderNodeNewGeometry')
        deep = op('GREATER_THAN', lp.outputs['Transmission Depth'], 5.0)
        stray = op('MULTIPLY', geo.outputs['Backfacing'], op('LESS_THAN', lp.outputs['Transmission Depth'], 0.5))
        fac = op('MAXIMUM', op('MAXIMUM', deep, lp.outputs['Is Shadow Ray']), stray)
        tr = nt.nodes.new('ShaderNodeBsdfTransparent'); mx = nt.nodes.new('ShaderNodeMixShader')
        nt.links.new(fac, mx.inputs[0]); nt.links.new(b.outputs[0], mx.inputs[1]); nt.links.new(tr.outputs[0], mx.inputs[2])
        nt.links.new(mx.outputs[0], out.inputs['Surface'])
        return m
    return dict(
        top=clear('y2x_top_pc', '#FFFFFF', 0.0), bottom=clear('y2x_bottom_pc', '#FFFFFF', 0.01),
        stem=mat('y2x_stem_pom', '#D9668C', rough=0.38, sss=0.25, spec=0.4),
        slider=mat('y2x_slider_pom', '#D9668C', rough=0.38, sss=0.25, spec=0.4),
        leaf=mat('y2x_leaf_gold', '#D9AE55', rough=0.22, metal=1.0),
        spring=mat('y2x_spring_steel', '#C9C6C0', rough=0.28, metal=1.0),
        stab_house=clear('knight_house_pc', '#FFFFFF', 0.02),
        stab_stem=mat('knight_stem_pom', '#F4F1EA', rough=0.4, sss=0.2, spec=0.4),
        stab_wire=mat('knight_wire_gold', '#D6AE5A', rough=0.2, metal=1.0),
    )

def _classify(o, table):
    n = len(o.data.vertices)
    k = min(table, key=lambda c: abs(c - n))
    return table[k] if abs(k - n) <= 0.05 * k else None

def split_switch_parts(parent):
    SM = sw_mats()
    objs = [o for o in parent.children if o.type == 'MESH']
    bpy.ops.object.select_all(action='DESELECT')
    for o in objs: o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT')
    bpy.ops.mesh.separate(type='LOOSE'); bpy.ops.object.mode_set(mode='OBJECT')
    pieces = [o for o in parent.children if o.type == 'MESH']
    by, unknown = {}, []
    for o in pieces:
        isstab = o.data.materials[0].name == 'switch_base'
        role = _classify(o, STAB_PARTS if isstab else SW_PARTS)
        if role is None:
            unknown.append((o.name, len(o.data.vertices))); role = 'stab_house' if isstab else 'bottom'
        o.data.materials.clear(); o.data.materials.append(SM[role])
        by.setdefault(role, []).append(o)
    print('switch pieces:', {k: len(v) for k, v in by.items()}, 'unclassified:', unknown[:10], len(unknown))
    for k, v in by.items(): join(v, 'sw_' + k)
    for k in ('top', 'bottom', 'stab_house'):  # clean the clear parts so refraction sees closed solids
        o = bpy.data.objects.get('sw_' + k)
        if not o: continue
        bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); bpy.context.view_layer.objects.active = o
        bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT')
        bpy.ops.mesh.remove_doubles(threshold=0.0001); bpy.ops.mesh.normals_make_consistent(inside=False)
        bpy.ops.object.mode_set(mode='OBJECT')

def imperfect():
    # every surface gets a texture map: fine noise varies roughness a little and adds micro bump,
    # so nothing renders as a perfect CG surface.
    for m in bpy.data.materials:
        if not m.use_nodes or 'Principled BSDF' not in m.node_tree.nodes or m.get('imp'): continue
        nt = m.node_tree; b = nt.nodes['Principled BSDF']
        clear = b.inputs['Transmission Weight'].default_value > 0.5
        if not any(n.type in ('TEX_NOISE', 'TEX_IMAGE') for n in nt.nodes):
            noise_bump(m, 9000, 0.006 if clear else 0.03)
        if not b.inputs['Roughness'].is_linked:
            r = b.inputs['Roughness'].default_value
            tc = nt.nodes.new('ShaderNodeTexCoord'); n = nt.nodes.new('ShaderNodeTexNoise')
            n.inputs['Scale'].default_value = 600; n.inputs['Detail'].default_value = 4
            mr = nt.nodes.new('ShaderNodeMapRange')
            lo, hi = (0.01, 0.02) if clear else (0.04, 0.05)
            mr.inputs['To Min'].default_value = max(0.0, r - lo); mr.inputs['To Max'].default_value = min(1.0, r + hi)
            nt.links.new(tc.outputs['Object'], n.inputs['Vector']); nt.links.new(n.outputs['Fac'], mr.inputs['Value'])
            nt.links.new(mr.outputs['Result'], b.inputs['Roughness'])
        m['imp'] = 1

def check_materials():
    bad = [o.name for o in bpy.data.objects if o.type == 'MESH' and
           (len(o.data.materials) == 0 or any(s is None for s in o.data.materials))]
    print('objects without material:', bad)
    assert not bad, bad

def cyl(name, r, h, loc, m, parent, verts=48):
    bpy.ops.mesh.primitive_cylinder_add(radius=r, depth=h, vertices=verts, location=loc)
    o = bpy.context.active_object; o.name = name; o.parent = parent
    o.data.materials.append(m); return o

def bottom_side_parts(K, parent):
    # Parts the KiCad export has no 3D model for (all on the board's bottom side, hanging below z=0):
    # U1 RP2350B QFN-80 10x10x0.85 P0.4, SW1/SW2 XKB TS-1187A 5.1x5.1x1.5 tact switches.
    epoxy = mat('qfn_epoxy', '#1E1E1F', rough=0.55, spec=0.4)
    tin = mat('tin', '#CFCFCB', rough=0.3, metal=1.0)
    mark = mat('laser_mark', '#5A5A5C', rough=0.8)
    cx, cy = 179.0, -147.362
    box('U1_body', (10.0, 10.0, 0.85), K @ Vector((cx, cy, -0.425)), epoxy, parent, 0.06)
    for i in range(20):
        o = (i - 9.5) * 0.4
        for (x, y, sx, sy) in ((cx - 4.97, cy + o, 0.42, 0.2), (cx + 4.97, cy + o, 0.42, 0.2),
                               (cx + o, cy - 4.97, 0.2, 0.42), (cx + o, cy + 4.97, 0.2, 0.42)):
            box('U1_pad', (sx, sy, 0.2), K @ Vector((x, y, -0.75)), tin, parent)
    cyl('U1_pin1', 0.35, 0.03, K @ Vector((cx - 3.9, cy + 3.9, -0.86)), mark, parent)
    for txt, dy, size in (('RP2350B', 0.9, 1.15), ('RP2350B-A4', -0.9, 0.8), ('2551 TW', -2.2, 0.7)):
        bpy.ops.object.text_add(location=K @ Vector((cx, cy + dy, -0.857)), rotation=(math.pi, 0, 0))
        t = bpy.context.active_object; t.name = 'U1_mark'; t.parent = parent
        t.data.body = txt; t.data.size = size; t.data.align_x = 'CENTER'; t.data.align_y = 'CENTER'
        t.data.extrude = 0.004; t.data.materials.append(mark)
    plastic = mat('tact_base', '#1A1A1A', rough=0.6)
    cover = mat('tact_cover', '#BDBDBA', rough=0.3, metal=1.0)
    stem = mat('tact_actuator', '#202020', rough=0.5)
    for (bx, by) in BUTTONS:
        box('SW_base', (5.1, 5.1, 0.85), K @ Vector((bx, by, -0.425)), plastic, parent, 0.08)
        box('SW_cover', (5.1, 5.1, 0.2), K @ Vector((bx, by, -0.95)), cover, parent, 0.05)
        cyl('SW_actuator', 1.25, 0.45, K @ Vector((bx, by, -1.27)), stem, parent)
        for sx in (-1, 1):
            for sy in (-1, 1):
                box('SW_leg', (0.8, 0.6, 0.15), K @ Vector((bx + sx * 2.95, by + sy * 1.85, -0.08)), tin, parent)

def build(screen_tex=None, screen_seq=None):
    sc = bpy.context.scene
    G = {}
    root = empty('ROOT'); root.scale = (0.001,) * 3
    G['root'] = root
    S_m = Matrix.Rotation(4 * DEG, 4, 'X') @ Matrix.Translation((0, 0.72, 8.04))
    W = empty('W', root)  # world (bottom shell) frame
    S = empty('S', root, S_m)
    G['W'], G['S'] = W, S
    # group empties (explode handles). groups in S local z.
    def grp(name, parent): e = empty('G_' + name, parent); G[name] = e; return e

    M = dict(
        case=mat('case', PAL['case'], rough=0.62, sss=0.15, spec=0.35),
        ring=mat('accent_matte', PAL['terracotta'], rough=0.72, sss=0.05, spec=0.3),
        alu=mat('accent_matte', PAL['terracotta'], rough=0.72, sss=0.05, spec=0.3),
        cap_alpha=mat('cap_cream', PAL['cream'], rough=0.55, sss=0.2, spec=0.3),
        cap_mod=mat('cap_mod', PAL['sage'], rough=0.55, sss=0.1, spec=0.3),
        cap_acc=mat('cap_terra', PAL['terracotta'], rough=0.5, sss=0.1, spec=0.3),
        leg_dark=mat('legend_dark', PAL['espresso'], rough=0.6),
        leg_light=mat('legend_light', PAL['cream'], rough=0.6),
        pcb=mat('pcb_black', '#141414', rough=0.5, coat=0.15, spec=0.5),
        plate=mat('plate_white', '#F4F1EA', rough=0.3, coat=0.4, sss=0.05),
        gold=mat('enig', '#D9A94A', rough=0.25, metal=1.0),
        chip=mat('chip', '#1B1B1B', rough=0.45),
        steel=mat('steel', '#C8C8C8', rough=0.25, metal=1.0),
        sw_house=mat('switch_house', '#EDEAE4', rough=0.35, transm=0.0, spec=0.5),
        sw_stem=mat('switch_stem', PAL['terracotta'], rough=0.35),
        sw_base=mat('switch_base', '#2B2522', rough=0.5),
        jst=mat('jst', '#F1EDE3', rough=0.5),
        led=mat('led_body', '#F2F2F2', rough=0.3),
        glass=mat('glass_black', '#050505', rough=0.05, coat=1.0, spec=0.8),
        foam=mat('foam', '#3C3633', rough=0.95),
    )
    noise_bump(M['case'], 6000, 0.06)
    noise_bump(M['ring'], 7000, 0.05)
    for k in ('cap_alpha', 'cap_mod', 'cap_acc'): noise_bump(M[k], 12000, 0.05)  # PBT grain
    G['M'] = M

    # ---- bottom shell (W)
    g_bot = grp('bottom', W)
    bot = load_dir('bottom', g_bot, lambda p, o: M['case']); smooth(bot)
    G['bottom_obj'] = bot[0]
    # ---- hub (W)
    g_hub = grp('hub', W)
    hub_m = Matrix.Translation((-34.0, 78.4, 3.66))  # sits on the bottom shell's hub pocket floor (z 3.66)
    def hubmat(p, o):
        n = p['name']
        if 'PCB' in n: return pcb_material('pcb_hub', 'hub')
        if 'TYPE-C' in n: return M['steel']
        if 'JST' in n: return M['jst']
        return M['chip']
    hub = load_dir('hub', g_hub, hubmat, hub_m); smooth(hub, 40)
    # USB-A receptacles J3/J4 (no KiCad model). Centred on the case openings measured from the bottom
    # shell (x -24.98 / -7.98, z 6.75..12.2): hollow steel shell, black cavity, tongue with gold contacts.
    tongue_m = mat('usb_tongue', '#1C1C1C', rough=0.5); goldm = M['gold']
    for cx in (-24.98, -7.98):
        W_, H_, D_, t = 12.45, 5.05, 14.0, 0.3; zc = 9.475; yf = 79.9; yc = yf - D_ / 2
        for (sx, sz, ox, oz) in ((W_, t, 0, H_ / 2 - t / 2), (W_, t, 0, -H_ / 2 + t / 2),
                                 (t, H_, W_ / 2 - t / 2, 0), (t, H_, -W_ / 2 + t / 2, 0)):
            box('usbA_shell', (sx, D_, sz), (cx + ox, yc, zc + oz), M['steel'], g_hub)
        box('usbA_back', (W_ - 2 * t, 0.6, H_ - 2 * t), (cx, yf - D_ + 0.3, zc), M['chip'], g_hub)
        box('usbA_cavity', (W_ - 2 * t - 0.02, D_ - 0.7, 0.05), (cx, yc + 0.3, zc - H_ / 2 + t + 0.03), M['chip'], g_hub)
        box('usbA_tongue', (10.0, D_ - 1.6, 1.8), (cx, yc - 0.8, zc + 0.75), tongue_m, g_hub, 0.1)
        for k in range(4):
            box('usbA_pin', (1.0, 5.0, 0.08), (cx - 3.5 + k * 2.33, yf - 3.6, zc + 0.75 - 0.94), goldm, g_hub)
        for ox in (-W_ / 2 + 0.6, W_ / 2 - 0.6):
            box('usbA_leg', (0.8, 1.2, 1.2), (cx + ox, yf - 9.0, 3.66 + 1.6 + 0.6), M['steel'], g_hub)
    # ---- seam frame groups
    g_ring = grp('ring', S)
    load_dir('ring', g_ring, lambda p, o: M['ring'])
    g_top = grp('top', S)
    top_m = Matrix.Translation((-173.825, 80.12, 14.3)) @ Matrix.Rotation(math.pi, 4, 'X')
    top = load_dir('top', g_top, lambda p, o: M['case'], top_m); smooth(top)
    G['top_obj'] = top[0]
    # mainboard (KiCad frame)
    K = Matrix.Translation((-178.32, 99.63, 2.7))
    g_main = grp('main', S)
    g_sw = grp('switches', S)
    def mainmat(p, o):
        n = p['name']; path = p['ppath'] if 'ppath' in p else '/'.join(p['path'])
        if n.endswith('_PCB'): return pcb_material('pcb_main', 'main')
        if n == 'SW_Cherry_MX_PCB_cp': return M['sw_house']
        if n.startswith('Stabilizer'): return M['sw_base']
        if n == 'SW_Hotswap_Kailh_cp': return M['chip']
        if n == 'Body': return M['led']
        if n.startswith('Pin'): return M['gold']
        if n.startswith('JST'): return M['jst']
        if n.startswith('C_'): return mat('cap_smd', '#8A6A4A', rough=0.5)
        if n.startswith('R_'): return M['chip']
        if n.startswith('Crystal'): return mat('xtal_lid', '#C9C9C6', rough=0.3, metal=1.0)
        if n.startswith('L_'): return mat('inductor', '#2E2E30', rough=0.6)
        if n.startswith('D_'): return mat('diode_body', '#1C1C1C', rough=0.45)
        return M['chip']
    mobjs = load_dir('main', g_main, mainmat, K)
    sws = [o for o in mobjs if o['pname'] in ('SW_Cherry_MX_PCB_cp',) or o['pname'].startswith('Stabilizer')]
    for o in sws: o.parent = g_sw
    smooth(mobjs, 40)
    G['switch_objs'] = [o for o in sws if o['pname'] == 'SW_Cherry_MX_PCB_cp']
    # parts with no KiCad 3D model: the RP2350B and the two buttons (bottom side)
    bottom_side_parts(K, g_main)
    # merge small SMD parts per material to keep the scene light
    rest = [o for o in mobjs if o.parent == g_main and not o['pname'].endswith('_PCB')]
    bymat = {}
    for o in rest: bymat.setdefault(o.data.materials[0].name, []).append(o)
    for k, v in bymat.items(): join(v, 'main_' + k)
    swj = {}
    for o in sws: swj.setdefault(o.data.materials[0].name, []).append(o)
    G['switch_centers'] = [((o.matrix_world @ Vector(o.bound_box[0])) + (o.matrix_world @ Vector(o.bound_box[6]))) / 2 for o in G['switch_objs']]
    bpy.context.view_layer.update()
    sw_local = []
    for o in G['switch_objs']:
        bb = [Vector(c) for c in o.bound_box]; c = sum(bb, Vector()) / 8
        sw_local.append(o.matrix_basis @ c)  # in S frame
    G['sw_local'] = sw_local
    for k, v in swj.items(): join(v, 'sw_' + k)
    split_switch_parts(g_sw)
    # plate
    g_plate = grp('plate', S)
    plate_m = pcb_material('pcb_plate', 'plate', mask='#F1EFE9', silk='#1A1714', mask_rough=0.33, copper_tint=-0.025)
    load_dir('plate', g_plate, lambda p, o: plate_m, K @ Matrix.Translation((0, 0, 5.0)))
    # per-key RGB emitters: small planes on the PCB under each switch, plus a glow card under each cap
    g_led = grp('leds', S)
    rgb = bpy.data.materials.new('rgb'); rgb.use_nodes = True
    nt = rgb.node_tree; nt.nodes.clear()
    out = nt.nodes.new('ShaderNodeOutputMaterial'); em = nt.nodes.new('ShaderNodeEmission')
    oi = nt.nodes.new('ShaderNodeObjectInfo'); sep = nt.nodes.new('ShaderNodeSeparateXYZ')
    t = nt.nodes.new('ShaderNodeValue'); t.name = 'T'; t.label = 'T'
    st = nt.nodes.new('ShaderNodeValue'); st.name = 'STR'
    md = nt.nodes.new('ShaderNodeValue'); md.name = 'MODE'  # 0 rainbow wave, 1 warm brand
    mul = nt.nodes.new('ShaderNodeMath'); mul.operation = 'MULTIPLY'; mul.inputs[1].default_value = 4.0
    add = nt.nodes.new('ShaderNodeMath'); add.operation = 'ADD'
    fr = nt.nodes.new('ShaderNodeMath'); fr.operation = 'FRACT'
    hsv = nt.nodes.new('ShaderNodeCombineColor'); hsv.mode = 'HSV'
    hsv.inputs[1].default_value = 0.85; hsv.inputs[2].default_value = 1.0
    warm = nt.nodes.new('ShaderNodeValToRGB')
    cr = warm.color_ramp; cr.elements[0].color = hexc('#FF8A3D'); cr.elements[1].color = hexc('#FFC96B')
    e2 = cr.elements.new(0.5); e2.color = hexc('#E0562A')
    mix = nt.nodes.new('ShaderNodeMix'); mix.data_type = 'RGBA'
    nt.links.new(oi.outputs['Location'], sep.inputs[0])
    nt.links.new(sep.outputs['X'], mul.inputs[0]); nt.links.new(mul.outputs[0], add.inputs[0]); nt.links.new(t.outputs[0], add.inputs[1])
    nt.links.new(add.outputs[0], fr.inputs[0]); nt.links.new(fr.outputs[0], hsv.inputs[0]); nt.links.new(fr.outputs[0], warm.inputs[0])
    nt.links.new(md.outputs[0], mix.inputs['Factor']); nt.links.new(hsv.outputs[0], mix.inputs['A']); nt.links.new(warm.outputs[0], mix.inputs['B'])
    nt.links.new(mix.outputs['Result'], em.inputs['Color']); nt.links.new(st.outputs[0], em.inputs['Strength'])
    # the emitter planes sit inside every switch housing: an Emission-only surface is opaque black to
    # refracted rays when the LEDs are off, so add a Transparent BSDF and let rays pass through it
    trn = nt.nodes.new('ShaderNodeBsdfTransparent'); addn = nt.nodes.new('ShaderNodeAddShader')
    nt.links.new(em.outputs[0], addn.inputs[0]); nt.links.new(trn.outputs[0], addn.inputs[1])
    nt.links.new(addn.outputs[0], out.inputs[0])
    G['rgb'] = rgb
    for i, c in enumerate(sw_local):
        bpy.ops.mesh.primitive_plane_add(size=1)
        o = bpy.context.active_object; o.name = f'led{i}'; o.parent = g_led
        o.scale = (13.0, 13.0, 1); o.location = (c.x, c.y, 2.7 + 1.5 + 5.0 + 1.6)  # just above plate top
        o.data.materials.append(rgb)
        o.visible_camera = False  # light only, not seen directly
    # ---- keycaps (W frame data, moved into S)
    g_caps = grp('caps', S)
    Sinv = S_m.inverted()
    def capmat(p, o):
        key = p['path'][-2].split(' (')[0] if len(p['path']) >= 2 else ''
        o['key'] = key
        acc = key in ('Esc', 'Enter')
        mod = any(key.startswith(m) for m in MODS) and not acc
        if p['name'].startswith('legend'):
            return M['leg_light'] if (acc or mod) else M['leg_dark']
        return M['cap_acc'] if acc else (M['cap_mod'] if mod else M['cap_alpha'])
    # the keycap STEP sits 1.0 mm proud of the switch stems (cap post 1.0 above the stem body, 1.16 gap
    # between stem tip and socket ceiling); seat it 0.8 mm lower so the stem is fully in the socket.
    CAP_SEAT = Matrix.Translation((0, 0, -0.8))
    caps = load_dir('caps', g_caps, capmat, CAP_SEAT @ Sinv); smooth(caps, 35)
    G['caps_objs'] = caps
    # ---- knob cover, knob, encoder board (seam frame)
    g_knob = grp('knob', S)
    C = Matrix.Translation((153.2, 50.1, 7.7))
    load_dir('cover', g_knob, lambda p, o: M['alu'], C)
    g_wheel = empty('G_wheel', g_knob, C @ Matrix.Translation((0, 0, 6.6))); G['wheel'] = g_wheel
    kn = load_dir('knob', g_wheel, lambda p, o: M['alu'], Matrix.Translation((-12.1, 0, 0))); smooth(kn, 30)
    g_enc = grp('encoder', S)
    def encmat(p, o):
        n = p['name']
        if 'PCB' in n: return pcb_material('pcb_enc', 'enc')
        if n in ('shaft', 'bushing'): return M['steel']
        if 'JST' in n: return M['jst']
        if n.startswith('pin'): return M['gold']
        return mat('enc_body', '#3A3A3A', rough=0.4)
    load_dir('encb', g_enc, encmat, C @ Matrix.Translation((-126.4, 92.3, -1.5)))
    # ---- screen module (seam frame): glass with picture, frame, board
    g_scr = grp('screen', S)
    cx, cy = 153.2, 7.65
    box('scr_glass', (50.54, 73.06, 1.2), (cx, cy, 13.3 - 0.6), M['glass'], g_scr, 0.2)
    box('scr_board', (49.9, 69.0, 1.6), (cx, cy, 13.3 - 1.2 - 3.0), M['pcb'], g_scr)
    box('scr_lcd', (47.0, 62.0, 1.8), (cx, cy, 13.3 - 1.2 - 0.9), M['chip'], g_scr)
    bpy.ops.mesh.primitive_plane_add(size=1)
    pic = bpy.context.active_object; pic.name = 'scr_pic'; pic.parent = g_scr
    pic.scale = (43.2, 57.6, 1); pic.location = (cx, cy, 13.3 + 0.01)
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    pm = bpy.data.materials.new('screen_pic'); pm.use_nodes = True
    nt = pm.node_tree; nt.nodes.clear()
    out = nt.nodes.new('ShaderNodeOutputMaterial'); em = nt.nodes.new('ShaderNodeEmission')
    gl = nt.nodes.new('ShaderNodeBsdfGlossy'); gl.inputs['Roughness'].default_value = 0.04
    gl.inputs['Color'].default_value = (0.04, 0.04, 0.04, 1)
    addsh = nt.nodes.new('ShaderNodeAddShader')
    tx = nt.nodes.new('ShaderNodeTexImage'); tx.name = 'SCRTEX'; tx.interpolation = 'Cubic'
    sv = nt.nodes.new('ShaderNodeValue'); sv.name = 'SCRSTR'; sv.outputs[0].default_value = 1.6
    uv = nt.nodes.new('ShaderNodeTexCoord')
    nt.links.new(uv.outputs['UV'], tx.inputs['Vector'])
    nt.links.new(tx.outputs['Color'], em.inputs['Color']); nt.links.new(sv.outputs[0], em.inputs['Strength'])
    nt.links.new(em.outputs[0], addsh.inputs[0]); nt.links.new(gl.outputs[0], addsh.inputs[1])
    nt.links.new(addsh.outputs[0], out.inputs[0])
    pic.data.materials.append(pm)
    G['screen_mat'] = pm
    if screen_seq:
        img = bpy.data.images.load(screen_seq); img.source = 'SEQUENCE'; tx.image = img
        tx.image_user.use_auto_refresh = True; tx.image_user.frame_duration = 100000; tx.image_user.frame_start = 1
    elif screen_tex:
        tx.image = bpy.data.images.load(screen_tex)
    imperfect(); softbreak()
    check_materials()
    return G

def explode_offsets():
    # S-local z offsets (mm) and W offsets for the exploded view
    return dict(bottom=(0, 0, 0), hub=(0, 0, 24), ring=(0, 0, 46), main=(0, 0, 70), switches=(0, 0, 96),
                leds=(0, 0, 70), plate=(0, 0, 96), screen=(0, 0, 118), encoder=(0, 0, 150), knob=(0, 0, 162),
                top=(0, 0, 134), caps=(0, 0, 196))

def set_explode(G, f, keys=None, frame=None, stagger=None):
    off = explode_offsets()
    for k, v in off.items():
        if keys and k not in keys: continue
        e = G[k]; ff = f if stagger is None else stagger(k, f)
        e.location = (v[0] * ff, v[1] * ff, v[2] * ff)
        if frame is not None: e.keyframe_insert('location', frame=frame)
