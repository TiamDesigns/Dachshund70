# Ad v02 render scripts (transfer branch, not for merging)

Copy `tools/` over `ad-render/tools/` next to `Dachshund70-ad-scene-v01.blend`, then from that folder:

    blender -b -P tools/render2.py -- all 640 360 16 1 gpu      # animatic
    set AD_FPS=60 && blender -b -P tools/render2.py -- all 3840 2160 512 1 gpu frames60   # final (60 fps)

Frames go to `frames2/<shot>/NNNN.png` on the global 24 fps timeline (frame = t*24+1).
Screen clips: put `ui2/ai/ai.mp4` (or PNGs) + `events.json`, and `ui2/set/...`, next to the .blend.
