# Render ad v02 shots. Run from Blender:
#   blender -b -P tools/render2.py -- <shot|all> <w> <h> <spp> [step] [gpu|cpu] [outdir]
# Writes <outdir>/<shot>/<frame>.png (skips frames already on disk) and <outdir>/<shot>/events.json.
import bpy, sys, os, json, time
TOOLS = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(TOOLS); sys.path.insert(0, TOOLS)
a = sys.argv[sys.argv.index('--') + 1:]
which, W, H, SPP = a[0], int(a[1]), int(a[2]), int(a[3])
STEP = int(a[4]) if len(a) > 4 else 1
DEV = a[5] if len(a) > 5 else 'gpu'
OUT = a[6] if len(a) > 6 else os.path.join(ROOT, 'frames2')
BLEND = os.path.join(ROOT, 'Dachshund70-ad-scene-v01.blend')
if not os.path.exists(BLEND): BLEND = os.path.join(ROOT, 'base.blend')
import shots2
names = list(shots2.SHOTS) if which == 'all' else which.split(',')
for name in names:
    bpy.ops.wm.open_mainfile(filepath=BLEND)
    import importlib, look, shots; importlib.reload(shots2)
    look.cycles(samples=SPP, res=(W, H))
    bpy.context.scene.cycles.adaptive_threshold = float(os.environ.get('AD_THRESH', '0.03'))
    s = bpy.context.scene
    if DEV == 'gpu':
        p = bpy.context.preferences.addons['cycles'].preferences
        p.compute_device_type = 'HIP'
        try: p.use_hiprt = False   # HIP-RT draws black strips inside the clear switch housings
        except Exception: pass
        p.refresh_devices()
        cpu = os.environ.get('AD_CPU', '0').strip() == '1'      # also use the CPU cores alongside the GPU
        for d in p.devices: d.use = (d.type == 'HIP' and '9070' in d.name) or (cpu and d.type == 'CPU')
        s.cycles.device = 'GPU'
        try: s.cycles.denoising_use_gpu = True                   # OIDN on the GPU instead of the CPU between frames
        except Exception: pass
    f0, f1 = shots2.setup(name)
    od = os.path.join(OUT, name); os.makedirs(od, exist_ok=True)
    json.dump(dict(shot=name, t=shots2.SHOTS[name], frames=[f0, f1], events=shots2.EV), open(os.path.join(od, 'events.json'), 'w'), indent=1)
    if W == 0: continue          # events only
    for f in range(f0, f1 + 1, STEP):
        pth = os.path.join(od, f'{f:04d}.png')
        if os.path.exists(pth): continue
        t = time.time(); s.frame_set(f); s.render.filepath = pth; bpy.ops.render.render(write_still=True)
        print('FRAME', name, f, round(time.time() - t, 1), flush=True)
