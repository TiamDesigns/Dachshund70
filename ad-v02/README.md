# Ad v02 render scripts (transfer branch, not for merging)

Copy `tools/` over `ad-render/tools/` next to `Dachshund70-ad-scene-v01.blend`, then from that folder:

    blender -b -P tools/render2.py -- all 640 360 16 1 gpu      # animatic
    blender -b -P tools/render2.py -- all 1920 1080 160 1 gpu   # final

Frames go to `frames2/<shot>/NNNN.png` on the global 24 fps timeline (frame = t*24+1).
Screen clips: put `ui2/ai/ai.mp4` (or PNGs) + `events.json`, and `ui2/set/...`, next to the .blend.
