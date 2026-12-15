# Draw touch indicators (a soft circle where the finger presses, following drags, a ring on release)
# onto the UI clip frames. Usage: python touch_overlay.py <clip dir with png/ and events.json> <out mp4>
import json, sys, os, glob, subprocess, tempfile
from PIL import Image, ImageDraw, ImageFilter
src, out = sys.argv[1], sys.argv[2]
ev = json.load(open(os.path.join(src, 'events.json')))['events']
pngs = sorted(glob.glob(os.path.join(src, 'png', '*.png'))); FPS = 24; S = 3
touch = [e for e in ev if e.get('type') in ('tap', 'drag', 'swipe')]
def ease(u): return u * u * (3 - 2 * u)
tmp = tempfile.mkdtemp()
for i, p in enumerate(pngs):
    t = i / FPS; im = Image.open(p).convert('RGBA'); ov = Image.new('RGBA', im.size, (0, 0, 0, 0)); d = ImageDraw.Draw(ov)
    for e in touch:
        pr = e.get('press', e['t']); rl = e.get('release', pr + 0.1); ae = e.get('at_end', pr)
        x0, y0 = e['x'], e['y']; x1, y1 = e.get('x1', x0), e.get('y1', y0)
        if pr - 0.06 <= t <= rl:                       # finger down: filled soft dot
            u = 0 if ae <= pr else min(1, max(0, (t - pr) / (ae - pr)))
            if e.get('motion') == 'ease-in-out': u = ease(u)
            x = (x0 + (x1 - x0) * u) * S; y = (y0 + (y1 - y0) * u) * S
            a = min(1, (t - pr + 0.06) / 0.06); r = 17 * S * (0.85 + 0.15 * a)
            d.ellipse((x - r, y - r, x + r, y + r), fill=(42, 31, 25, int(55 * a)), outline=(42, 31, 25, int(150 * a)), width=2 * S // 2 + 1)
            if x1 != x0:                               # drag trail
                for k in range(1, 6):
                    uu = max(0, u - k * 0.06); xx = (x0 + (x1 - x0) * uu) * S; yy = (y0 + (y1 - y0) * uu) * S; rr = r * (1 - k * 0.12)
                    d.ellipse((xx - rr, yy - rr, xx + rr, yy + rr), fill=(42, 31, 25, int(22 * a * (1 - k / 6))))
        elif rl < t <= rl + 0.35:                       # release: ring expands and fades
            u = (t - rl) / 0.35; r = 17 * S * (1 + 0.8 * u)
            d.ellipse((x1 * S - r, y1 * S - r, x1 * S + r, y1 * S + r), outline=(42, 31, 25, int(140 * (1 - u))), width=S)
    sh = ov.filter(ImageFilter.GaussianBlur(1.2))
    Image.alpha_composite(im, sh).convert('RGB').save(f'{tmp}/{i:04d}.png')
subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-framerate', '24', '-i', f'{tmp}/%04d.png', '-c:v', 'libx264', '-crf', '10', '-pix_fmt', 'yuv420p', out], check=True)
print('wrote', out, len(pngs))
