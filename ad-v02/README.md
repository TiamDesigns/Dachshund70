# Ad v02 render scripts (transfer branch, not for merging)

Copy `tools/` over `ad-render/tools/` next to `Dachshund70-ad-scene-v01.blend`, then from that folder:

    blender -b -P tools/render2.py -- all 640 360 16 1 gpu      # animatic
    set AD_FPS=30 && set AD_THRESH=0.004 && blender -b -P tools/render2.py -- all 2560 1440 1500 1 gpu frames30   # final

Frames go to `frames2/<shot>/NNNN.png` on the global 24 fps timeline (frame = t*24+1).
Screen clips: put `ui2/ai/ai.mp4` (or PNGs) + `events.json`, and `ui2/set/...`, next to the .blend.
