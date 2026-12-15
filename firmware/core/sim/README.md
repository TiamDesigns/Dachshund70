# Screen simulator

`ui_sim` runs the keyboard's colour screen UI (`kb/ui.h`, the same C code the
firmware runs) on a PC from a script of timed events, and writes the frames as
raw 240×320 RGB24. It's how the screen mockups and demo videos are made, and a
quick way to try UI changes without a board.

Build it with the core:

```
cmake -S firmware/core -B firmware/core/build && cmake --build firmware/core/build --target ui_sim
```

Then:

```
# a video of the bare screen
firmware/core/build/ui_sim firmware/core/sim/scripts/doghouse-demo.txt 30 \
  | ffmpeg -f rawvideo -pix_fmt rgb24 -s 240x320 -r 30 -i - -vf scale=960:1280:flags=neighbor demo.mp4
# one frame, 22 s in
firmware/core/build/ui_sim --still 22000 firmware/core/sim/scripts/doghouse-demo.txt > frame.rgb
```

The script commands are listed at the top of `ui_sim.c`. `tap`, `drag`, `knob`
and `key` play the user's input; `card` uploads an AI card as the computer
would (`id`, `src`, `kind`, `title`, `detail`, `body`, `opts`, `timeout`,
`flags`, `sel`, and `info` for the details behind a tap, lines split by
`\n`); `swipe` drags with a set duration; `poll` collects an answer. Fingertips are drawn over the UI
so videos show where a touch lands.

`firmware/core/tools/compose_demo.py` (Pillow and ffmpeg) turns a script into
presentation media: a 1920×1080 video with captions and a terminal pane (the
script's `caption` and `terminal` lines), the bare screen at 4×, PNG stills
at 1× and 3×, and a labelled mockup board. Its docstring has the commands.

`scripts/doghouse-demo.txt` is the demo: home, lights, settings, and cards
from Claude Code, Codex and Antigravity (allow, deny a risky command, pick
from a question, a notification, Always allow, a card that times out back
to the computer, a tap into a card's details, and a card swiped up to the
Inbox and answered from there).

`scripts/ad-ai.txt` and `scripts/ad-set.txt` are the clips for the product
ad, rendered with `UI_SIM_FROM` set to skip their warm-up (see their headers).

The design rules the UI follows (grid, type scale, colour tokens, components,
motion) are in `DESIGN.md`.

## Fonts and icons

`tools/gen_ui_assets.py` packs Fredoka and JetBrains Mono (SIL OFL 1.1, in
`assets/fonts/`) and the icons in `assets/icons/` into
`include/kb/ui_assets.h` and `src/ui_assets.c`. `tools/render_icons.mjs`
draws the icons from SVG with Playwright. Both are development tools: their
output is committed, and the builds never run them.
