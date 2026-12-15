import bpy, math
from mathutils import Vector
import scene
hexc = scene.hexc

def cycles(samples=24, res=(1920, 1080), pct=100):
    s = bpy.context.scene
    s.render.engine = 'CYCLES'; s.cycles.device = 'CPU'
    s.cycles.samples = samples; s.cycles.use_adaptive_sampling = True; s.cycles.adaptive_threshold = 0.03
    s.cycles.use_denoising = True; s.cycles.denoiser = 'OPENIMAGEDENOISE'
    try: s.cycles.denoising_input_passes = 'RGB_ALBEDO_NORMAL'
    except Exception: pass
    s.cycles.max_bounces = 20; s.cycles.diffuse_bounces = 2; s.cycles.glossy_bounces = 4
    s.cycles.transmission_bounces = 16; s.cycles.transparent_max_bounces = 8
    s.cycles.caustics_reflective = False; s.cycles.caustics_refractive = False
    s.cycles.blur_glossy = 1.0
    s.render.use_persistent_data = True
    s.render.resolution_x, s.render.resolution_y = res; s.render.resolution_percentage = pct
    s.view_settings.view_transform = 'AgX'; s.view_settings.look = 'AgX - Medium High Contrast'
    s.render.image_settings.file_format = 'PNG'; s.render.image_settings.color_depth = '8'
    s.render.fps = 24
    s.render.film_transparent = False

def area(name, loc, tgt, size, power, color='#FFF4E6', shape='RECTANGLE', sx=None):
    l = bpy.data.lights.new(name, 'AREA'); l.energy = power; l.shape = shape
    l.size = size; l.size_y = sx or size; l.color = hexc(color)[:3]
    o = bpy.data.objects.new(name, l); bpy.context.scene.collection.objects.link(o)
    o.location = loc; d = Vector(tgt) - Vector(loc); o.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()
    return o

def world(color, strength=1.0):
    w = bpy.data.worlds.new('w'); w.use_nodes = True
    bg = w.node_tree.nodes['Background']; bg.inputs['Color'].default_value = hexc(color); bg.inputs['Strength'].default_value = strength
    bpy.context.scene.world = w
    return w

def floor(color, rough=0.4, z=-0.0012, size=8, curve=True):
    m = scene.mat('floor_' + color, color, rough=rough, spec=0.4)
    bpy.ops.mesh.primitive_plane_add(size=size, location=(0, 0, z))
    f = bpy.context.active_object; f.name = 'floor'; f.data.materials.append(m)
    if curve:  # seamless cyc: plane + curved back
        bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.object.mode_set(mode='OBJECT')
    return f

def rig_dark():
    world('#050403', 1.0)
    floor('#0E0C0B', rough=0.35)
    area('key', (-0.6, 0.5, 0.55), (0, 0, 0), 0.6, 22, '#FFE2C4', sx=0.25)
    area('rim', (0.45, 0.6, 0.2), (0, 0, 0.02), 0.8, 18, '#FFD7B0', sx=0.08)
    area('fill', (0.2, -0.7, 0.35), (0, 0, 0), 1.2, 4, '#FFF1E2')
    area('top', (0, 0, 0.9), (0, 0, 0), 1.0, 5, '#FFFFFF')

def rig_cream():
    # warm sand sweep a few stops below the cream case, so the case separates and nothing clips
    world('#E9DFCF', 0.08)
    floor('#CDBDA6', rough=0.8)
    area('key', (-0.5, -0.4, 0.8), (0, 0, 0), 0.9, 34, '#FFF6EA')
    area('rim', (0.5, 0.7, 0.4), (0, 0, 0.02), 0.8, 22, '#FFE9D2')
    area('fill', (0.6, -0.6, 0.25), (0, 0, 0), 1.5, 1.5, '#FFFFFF')

def rig_black_void():
    world('#000000', 0.0)
    area('rim', (0.0, 0.8, 0.25), (0, 0, 0.02), 1.6, 30, '#FFDDB8', sx=0.06)
    area('top', (0, 0, 0.9), (0, 0, 0), 1.0, 8, '#FFFFFF')

def camera(lens=50, fstop=None, focus=None):
    s = bpy.context.scene
    cam = bpy.data.cameras.new('cam'); cam.lens = lens; cam.sensor_width = 36
    co = bpy.data.objects.new('cam', cam); s.collection.objects.link(co); s.camera = co
    tgt = bpy.data.objects.new('tgt', None); s.collection.objects.link(tgt)
    c = co.constraints.new('TRACK_TO'); c.target = tgt; c.track_axis = 'TRACK_NEGATIVE_Z'; c.up_axis = 'UP_Y'
    if fstop:
        cam.dof.use_dof = True; cam.dof.aperture_fstop = fstop; cam.dof.focus_object = focus or tgt
    return co, tgt
