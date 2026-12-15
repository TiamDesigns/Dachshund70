#!/usr/bin/env python3
"""Render the screen simulator into presentation media.

    python firmware/core/tools/compose_demo.py video  SCRIPT OUT.mp4   # 1920x1080 with captions and a terminal
    python firmware/core/tools/compose_demo.py screen SCRIPT OUT.mp4   # the bare screen, 4x, nearest neighbour
    python firmware/core/tools/compose_demo.py stills SCRIPT OUTDIR name=t_ms ...  # PNGs, native and 3x
    python firmware/core/tools/compose_demo.py board  OUT.png name=PNG ...         # a labelled mockup board

The screen frames come from the ui_sim binary (build firmware/core first;
UI_SIM names it, default firmware/core/build/ui_sim), so they are exactly
what the panel draws. Captions and terminal lines come from the script's
"caption" and "terminal" events ("terminal !clear" empties the terminal).

A development tool: needs Pillow and ffmpeg. Fonts: Fredoka and JetBrains Mono
from firmware/core/assets/fonts.
"""

import os
import re
import shlex
import subprocess
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont

CORE = Path(__file__).resolve().parent.parent
FONTS = CORE / "assets" / "fonts"
UI_SIM = os.environ.get("UI_SIM", str(CORE / "build" / "ui_sim"))
W, H = 240, 320
FPS = 30

CREAM = (246, 239, 228)
CREAM_2 = (238, 228, 212)
ESPRESSO = (42, 31, 25)
TERRACOTTA = (168, 74, 38)
OCHRE = (196, 146, 47)
SAGE = (86, 105, 63)
DANGER = (194, 70, 50)
INK = (242, 230, 214)
MUTED = (150, 130, 112)


def font(name, size, weight=None):
    f = ImageFont.truetype(str(FONTS / name), size)
    if weight is not None:
        try:
            axes = f.get_variation_axes()
            f.set_variation_by_axes([weight if a["name"] == b"Weight" else a["default"] for a in axes])
        except OSError:
            pass
    return f


def fredoka(size, weight=600):
    return font("Fredoka-Variable.ttf", size, weight)


def mono(size, weight=500):
    return font("JetBrainsMono-Variable.ttf", size, weight)


def frames(script, fps=FPS):
    """Yield the simulator's frames as PIL images."""
    proc = subprocess.Popen([UI_SIM, str(script), str(fps)], stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
    size = W * H * 3
    try:
        while True:
            raw = proc.stdout.read(size)
            if len(raw) < size:
                break
            yield Image.frombytes("RGB", (W, H), raw)
    finally:
        proc.stdout.close()
        proc.wait()


def still(script, t_ms):
    raw = subprocess.run([UI_SIM, "--still", str(t_ms), str(script)], capture_output=True, check=True).stdout
    return Image.frombytes("RGB", (W, H), raw)


def timeline(script):
    """(t_ms, kind, text) for every caption and terminal event."""
    out = []
    for line in Path(script).read_text(encoding="utf-8").splitlines():
        m = re.match(r"^\s*(\d+)\s+(caption|terminal)\s+(.*)$", line)
        if m:
            text = shlex.split(m[3])[0] if m[3].strip() else ""
            out.append((int(m[1]), m[2], text))
    return out


def rounded_mask(size, radius):
    m = Image.new("L", size, 0)
    ImageDraw.Draw(m).rounded_rectangle((0, 0, size[0] - 1, size[1] - 1), radius, fill=255)
    return m


def shadow(canvas, box, radius, blur, offset, alpha):
    x0, y0, x1, y1 = box
    pad = blur * 3
    layer = Image.new("RGBA", (x1 - x0 + pad * 2, y1 - y0 + pad * 2), (0, 0, 0, 0))
    ImageDraw.Draw(layer).rounded_rectangle(
        (pad, pad, pad + x1 - x0, pad + y1 - y0), radius, fill=(60, 35, 20, alpha)
    )
    layer = layer.filter(ImageFilter.GaussianBlur(blur))
    canvas.alpha_composite(layer, (x0 - pad + offset[0], y0 - pad + offset[1]))


# --------------------------------------------------------------- video

SCALE = 3
DEV_PAD = 22
DEV_W, DEV_H = W * SCALE + DEV_PAD * 2, H * SCALE + DEV_PAD * 2
DEV_X, DEV_Y = 1920 - 120 - DEV_W, (1080 - DEV_H) // 2
TERM = (120, 420, 1000, 960)
CAP_W = 880


def background():
    bg = Image.new("RGBA", (1920, 1080), CREAM + (255,))
    d = ImageDraw.Draw(bg)
    for y in range(1080):  # a soft warm gradient
        t = y / 1079
        c = tuple(int(a + (b - a) * t) for a, b in zip(CREAM, CREAM_2))
        d.line((0, y, 1920, y), fill=c + (255,))
    # the device
    shadow(bg, (DEV_X, DEV_Y, DEV_X + DEV_W, DEV_Y + DEV_H), 46, 28, (0, 22), 110)
    d.rounded_rectangle((DEV_X, DEV_Y, DEV_X + DEV_W, DEV_Y + DEV_H), 46, fill=ESPRESSO + (255,))
    d.rounded_rectangle(
        (DEV_X + 3, DEV_Y + 3, DEV_X + DEV_W - 4, DEV_Y + DEV_H - 4), 44, outline=(74, 56, 44, 255), width=2
    )
    # the terminal window
    x0, y0, x1, y1 = TERM
    shadow(bg, TERM, 22, 22, (0, 16), 80)
    d.rounded_rectangle(TERM, 22, fill=(36, 27, 22, 255))
    d.rounded_rectangle((x0, y0, x1, y0 + 52), 22, fill=(52, 40, 32, 255))
    d.rectangle((x0, y0 + 30, x1, y0 + 52), fill=(52, 40, 32, 255))
    for i, c in enumerate([(201, 110, 80), (214, 168, 76), (128, 150, 96)]):
        d.ellipse((x0 + 24 + i * 30, y0 + 18, x0 + 40 + i * 30, y0 + 34), fill=c + (255,))
    d.text((x0 + 130, y0 + 13), "terminal", font=mono(22), fill=MUTED + (255,))
    # brand line
    d.text((120, 96), "D O G H O U S E   B O A R D S", font=fredoka(24, 600), fill=TERRACOTTA + (255,))
    return bg


def wrap(d, text, f, width):
    words, lines = text.split(), [""]
    for w in words:
        trial = (lines[-1] + " " + w).strip()
        if d.textlength(trial, font=f) <= width or not lines[-1]:
            lines[-1] = trial
        else:
            lines.append(w)
    return "\n".join(lines)


def line_colour(text):
    if text.startswith("$"):
        return OCHRE
    if text.startswith(">"):
        return (232, 200, 150)
    if text.startswith("*"):
        return (226, 128, 92)
    if "Denied" in text:
        return (230, 110, 90)
    if "Allowed" in text or "allowed" in text or "Answer:" in text or "passing" in text:
        return (160, 190, 120)
    if "No answer" in text or "[y/n]" in text:
        return (230, 190, 100)
    return INK


def render_video(script, out):
    events = timeline(script)
    bg = background()
    cap_font = fredoka(58, 600)
    term_font = mono(26)
    step = 1000 / FPS
    ff = subprocess.Popen(
        ["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", "1920x1080",
         "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-preset", "slow", "-crf", "16", "-pix_fmt", "yuv420p",
         "-movflags", "+faststart", str(out)],
        stdin=subprocess.PIPE,
    )
    caption, prev_caption, cap_t = "", "", -10_000
    term = []  # (t_shown, text)
    ei = 0
    for n, screen in enumerate(frames(script)):
        t = n * step
        while ei < len(events) and events[ei][0] <= t:
            _, kind, text = events[ei]
            if kind == "caption":
                prev_caption, caption, cap_t = caption, text, events[ei][0]
            elif text == "!clear":
                term = []
            else:
                term.append((events[ei][0], text))
            ei += 1
        frame = bg.copy()
        d = ImageDraw.Draw(frame, "RGBA")  # blends, for the fades
        # caption: the old one fades out, the new one fades and rises in
        k = min(1.0, (t - cap_t) / 350)
        if prev_caption and k < 1:
            d.multiline_text((120, 150 - 10 * k), wrap(d, prev_caption, cap_font, CAP_W), font=cap_font,
                             fill=ESPRESSO + (int(255 * (1 - k)),), spacing=10)
        if caption:
            d.multiline_text((120, 160 - 10 * k), wrap(d, caption, cap_font, CAP_W), font=cap_font,
                             fill=ESPRESSO + (int(255 * k),), spacing=10)
        # terminal: each line types in
        x0, y0, x1, y1 = TERM
        for i, (ts, text) in enumerate(term[-12:]):
            chars = int(max(0, t - ts) / 18) + 1
            shown = text[:chars]
            d.text((x0 + 32, y0 + 76 + i * 38), shown, font=term_font, fill=line_colour(text) + (255,))
            if chars < len(text) or (i == len(term[-12:]) - 1 and int(t / 500) % 2 == 0):
                cx = x0 + 32 + d.textlength(shown, font=term_font) + 4
                d.rectangle((cx, y0 + 80 + i * 38, cx + 13, y0 + 106 + i * 38), fill=(226, 128, 92, 200))
        # the screen, its real pixels at 3x
        big = screen.resize((W * SCALE, H * SCALE), Image.NEAREST)
        frame.paste(big, (DEV_X + DEV_PAD, DEV_Y + DEV_PAD), rounded_mask(big.size, 18))
        ff.stdin.write(frame.convert("RGB").tobytes())
    ff.stdin.close()
    ff.wait()


def render_screen(script, out, scale=4):
    ff = subprocess.Popen(
        ["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
         "-r", str(FPS), "-i", "-", "-vf", f"scale={W * scale}:{H * scale}:flags=neighbor",
         "-c:v", "libx264", "-preset", "slow", "-crf", "14", "-pix_fmt", "yuv420p", "-movflags", "+faststart",
         str(out)],
        stdin=subprocess.PIPE,
    )
    for f in frames(script):
        ff.stdin.write(f.tobytes())
    ff.stdin.close()
    ff.wait()


def render_stills(script, outdir, shots, version):
    outdir = Path(outdir)
    outdir.mkdir(parents=True, exist_ok=True)
    for shot in shots:
        name, t = shot.split("=")
        im = still(script, int(t))
        im.save(outdir / f"{name}-{version}.png")
        im.resize((W * 3, H * 3), Image.NEAREST).save(outdir / f"{name}@3x-{version}.png")


def render_board(out, items, title, subtitle):
    """A labelled board of screens: items are (label, png path)."""
    cols = 6
    cell_w, cell_h = W * 2 + 60, H * 2 + 110
    rows = (len(items) + cols - 1) // cols
    bw, bh = cols * cell_w + 120, rows * cell_h + 240
    board = Image.new("RGBA", (bw, bh), CREAM + (255,))
    d = ImageDraw.Draw(board)
    d.text((80, 60), title, font=fredoka(60, 600), fill=ESPRESSO)
    d.text((82, 140), subtitle, font=fredoka(28, 500), fill=MUTED)
    for i, (label, path) in enumerate(items):
        x = 60 + (i % cols) * cell_w + 30
        y = 220 + (i // cols) * cell_h
        shadow(board, (x - 12, y - 12, x + W * 2 + 12, y + H * 2 + 12), 30, 14, (0, 10), 80)
        d.rounded_rectangle((x - 12, y - 12, x + W * 2 + 12, y + H * 2 + 12), 30, fill=ESPRESSO)
        im = Image.open(path).convert("RGB").resize((W * 2, H * 2), Image.NEAREST)
        board.paste(im, (x, y), rounded_mask(im.size, 14))
        d.text((x + W, y + H * 2 + 40), label, font=fredoka(26, 600), fill=ESPRESSO, anchor="mm")
    board.convert("RGB").save(out)


def main(argv):
    if len(argv) < 3:
        print(__doc__)
        return 2
    cmd = argv[1]
    if cmd == "video":
        render_video(argv[2], argv[3])
    elif cmd == "screen":
        render_screen(argv[2], argv[3])
    elif cmd == "stills":
        version = os.environ.get("VERSION", "v01")
        render_stills(argv[2], argv[3], argv[4:], version)
    elif cmd == "board":
        items = [(a.split("=", 1)[0], a.split("=", 1)[1]) for a in argv[3:]]
        render_board(argv[2], items, os.environ.get("TITLE", "Doghouse screen"), os.environ.get("SUBTITLE", ""))
    else:
        print(__doc__)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
