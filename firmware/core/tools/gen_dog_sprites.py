#!/usr/bin/env python3
"""Generate studio-grade paletted flat-editorial dachshund sprites from studio artwork.

Reads the four studio illustrations from firmware/core/assets/studio/:
  - biscuit_trot.png  (425x298)
  - biscuit_run.png   (448x197) — full-stretch airborne gallop
  - biscuit_sit.png   (385x364)
  - biscuit_sleep.png (403x231)

Segments each illustration into semantic palette slots (1..15) using
luminance/saturation thresholds + morphological smoothing, synthesizes natural
organic multi-octave pattern masks (Dapple merle, Piebald white/patches, Tuxedo
bib/socks), renders 3D worn accessories occluded by the near floppy ear with
cast fur shadows, and writes 4x-supersampled key-coloured PNGs into
firmware/core/assets/icons/ alongside m_shuffle.png.
"""

import math
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage

CORE = Path(__file__).resolve().parent.parent
STUDIO = CORE / "assets" / "studio"
ICONS = CORE / "assets" / "icons"
SCALE = 4

PAL_KEYS = {
    1: (255, 0, 0),
    2: (0, 255, 0),
    3: (0, 0, 255),
    4: (255, 255, 0),
    5: (255, 0, 255),
    6: (0, 255, 255),
    7: (128, 64, 0),
    8: (128, 0, 255),
    9: (0, 128, 255),
    10: (0, 128, 64),
    11: (255, 128, 0),
    12: (128, 255, 128),
    13: (0, 64, 128),
    14: (128, 128, 0),
    15: (128, 0, 64),
}


def c_of(slot):
    r, g, b = PAL_KEYS[slot]
    return (r, g, b, 255)


def segment_studio(
    im,
    pad_top=24,
    pad_bottom=4,
    pad_left=8,
    pad_right=8,
    eye_roi=None,
    shade_lum=89.0,
    tan_lum=120.0,
    ink_lum=60.0,
    ink_exclude=(),
):
    """Pad and quantize a studio RGBA illustration into clean slot indices (H, W), alpha, lum, and offset."""
    pw = im.width + pad_left + pad_right
    ph = im.height + pad_top + pad_bottom
    padded = Image.new("RGBA", (pw, ph), (0, 0, 0, 0))
    padded.alpha_composite(im, (pad_left, pad_top))

    arr = np.array(padded)
    alpha = arr[..., 3] >= 160
    rgb = arr[..., :3].astype(np.float32)
    lum = 0.299 * rgb[..., 0] + 0.587 * rgb[..., 1] + 0.114 * rgb[..., 2]
    sat = rgb.max(axis=2) - rgb.min(axis=2)

    slots = np.zeros((ph, pw), dtype=np.uint8)
    slots[alpha & (lum >= shade_lum) & (lum < tan_lum)] = 1  # Base coat
    slots[alpha & (lum >= ink_lum) & (lum < shade_lum)] = 2  # Coat shade (ear, far legs, shadow)
    # Anti-aliased light border halos have low saturation; treat warm brights as tan
    warm_tan = alpha & (lum >= tan_lum) & ((sat >= 34.0) | (lum < 172.0))
    slots[warm_tan] = 3
    ink_mask = alpha & (lum < ink_lum)
    if ink_exclude:
        yy, xx = np.mgrid[0:ph, 0:pw]
        for x0, y0, x1, y1 in ink_exclude:
            excl = (xx >= pad_left + x0) & (xx <= pad_left + x1) & (yy >= pad_top + y0) & (yy <= pad_top + y1)
            slots[ink_mask & excl] = 2
            ink_mask &= ~excl
    slots[ink_mask] = 4  # Dark ink (eyes, smile, nose, creases)

    if eye_roi is not None:
        ex0, ey0, ex1, ey1 = eye_roi
        yy, xx = np.mgrid[0:ph, 0:pw]
        in_eyes = (xx >= pad_left + ex0) & (xx <= pad_left + ex1) & (yy >= pad_top + ey0) & (yy <= pad_top + ey1)
        slots[alpha & in_eyes & (lum >= 172.0) & (sat < 48.0)] = 5

    holes = alpha & (slots == 0)
    if np.any(holes):
        slots[holes] = 1

    for s_id in (1, 2, 3):
        mask = slots == s_id
        med = ndimage.median_filter(slots, size=3)
        replace = mask & (med != s_id) & ((med == 1) | (med == 2) | (med == 3))
        slots[replace] = med[replace]

    slots[~alpha] = 0
    return slots, alpha, lum, (pad_left, pad_top)


def extract_near_ear_mask(slots, lum, alpha, pose_kind, ox, oy):
    """Isolate the near floppy ear silhouette per pose for realistic Z-occlusion over worn straps."""
    h, w = slots.shape
    yy, xx = np.mgrid[0:h, 0:w]

    def largest_in_box(mask, x0, y0, x1, y1):
        sub = mask & (xx >= ox + x0) & (xx <= ox + x1) & (yy >= oy + y0) & (yy <= oy + y1)
        lbl, n = ndimage.label(sub)
        if n == 0:
            return np.zeros((h, w), dtype=bool)
        sizes = ndimage.sum(sub, lbl, range(1, n + 1))
        k = int(np.argmax(sizes)) + 1
        out = ndimage.binary_fill_holes(lbl == k)
        return ndimage.binary_closing(out, iterations=1) & alpha

    if pose_kind == "trot":
        return largest_in_box(slots == 2, 205, 16, 304, 146)
    if pose_kind == "run":
        ear_cand = alpha & (xx >= ox + 250) & (xx <= ox + 338) & (yy >= oy + 20) & (yy <= oy + 63) & (
            (lum < 109.0) | (xx < ox + 324)
        )
        return largest_in_box(ear_cand, 250, 20, 338, 63)
    if pose_kind == "sit":
        return largest_in_box(slots == 2, 180, 18, 268, 154)
    # sleep
    ear_cand = (slots == 2) & (xx < ox + 104) & (yy >= oy + 70) & (yy <= oy + 174) & ~((xx >= ox + 72) & (yy >= oy + 162))
    return largest_in_box(ear_cand, 4, 70, 104, 174)


def _fbm_field(h, w, seed, sigmas_weights):
    """Generate a smooth deterministic 2D multi-octave noise field normalized to mean=0, std=1."""
    rng = np.random.default_rng(seed)
    acc = np.zeros((h, w), dtype=np.float32)
    for sig, wt in sigmas_weights:
        noise = rng.standard_normal((h, w)).astype(np.float32)
        acc += ndimage.gaussian_filter(noise, sigma=sig, mode="reflect") * wt
    acc -= acc.mean()
    std = acc.std()
    if std > 1e-6:
        acc /= std
    return acc


def ellipse_soft(h, w, cx, cy, rx, ry, angle_deg=0.0):
    """Normalized elliptical distance (<= 1.0 inside ellipse)."""
    yy, xx = np.mgrid[0:h, 0:w]
    dx = xx - cx
    dy = yy - cy
    if angle_deg:
        a = math.radians(-angle_deg)
        ca, sa = math.cos(a), math.sin(a)
        rx_x = dx * ca - dy * sa
        ry_y = dx * sa + dy * ca
    else:
        rx_x, ry_y = dx, dy
    return (rx_x / rx) ** 2 + (ry_y / ry) ** 2


def compute_pattern_masks(slots, lum, alpha, near_ear, pose_kind, ox, oy):
    """Build natural organic pattern masks (dapple_light, dapple_dark, piebald_white, tuxedo_white).

    Shared directly between gen_dog_sprites.py and trace_studio_svg.py so firmware sprites
    and app Bezier SVGs render matching breed markings.
    """
    h, w = slots.shape
    yy, xx = np.mgrid[0:h, 0:w]
    ux = xx - ox
    uy = yy - oy

    # Two-scale deterministic organic turbulence fields so edges are naturally irregular/ragged
    f_broad = _fbm_field(h, w, seed=42, sigmas_weights=[(11.0, 1.0), (4.5, 0.50)])
    f_fleck = _fbm_field(h, w, seed=137, sigmas_weights=[(5.0, 1.0), (2.2, 0.48)])
    f_warp = _fbm_field(h, w, seed=314, sigmas_weights=[(14.0, 1.0), (5.5, 0.35)])

    non_face = (slots != 0) & (slots != 4) & (slots != 5)

    # --- 1. Natural Merle / Dapple: flowing mottled patches across body, loin, shoulder, ear ---
    if pose_kind == "trot":
        dapple_zone = (
            ((ux >= 44) & (ux <= 268) & (uy >= 100) & (uy <= 232))
            | (near_ear & (uy >= 42) & (uy <= 135))
        )
        nose_tail_fade = ((ux >= 28) & (ux <= 282)) & ~((uy > 246) & (ux < 180))
    elif pose_kind == "run":
        dapple_zone = (
            ((ux >= 72) & (ux <= 316) & (uy >= 66) & (uy <= 156))
            | (near_ear & (ux >= 256) & (ux <= 318))
        )
        nose_tail_fade = (ux >= 52) & (ux <= 332)
    elif pose_kind == "sit":
        dapple_zone = (
            ((ux >= 58) & (ux <= 258) & (uy >= 150) & (uy <= 305))
            | (near_ear & (uy >= 50) & (uy <= 145))
        )
        nose_tail_fade = (ux >= 44) & (ux <= 272)
    else:  # sleep
        dapple_zone = (
            ((ux >= 78) & (ux <= 355) & (uy >= 18) & (uy <= 155))
            | (near_ear & (uy >= 84) & (uy <= 172))
        )
        nose_tail_fade = (ux >= 28) & (ux <= 372)

    dapple_zone &= nose_tail_fade
    lit_coat = (slots == 1) | (slots == 2)
    merle_lit = lit_coat & dapple_zone & ((f_broad > 0.72) | ((f_broad > 0.28) & (f_fleck > 0.78)))
    merle_dark = (slots == 1) & ~near_ear & dapple_zone & (f_broad < -0.22) & (f_fleck < -0.95)
    merle_lit = ndimage.binary_opening(merle_lit, iterations=1) & lit_coat
    merle_dark = ndimage.binary_opening(merle_dark, iterations=1) & (slots == 1)

    # --- 2. Natural Piebald: mostly warm-white body with organic coat-colored head, saddle & rump ---
    w4 = f_warp * 4.5
    if pose_kind == "trot":
        head_keep = (ellipse_soft(h, w, ox + 322, oy + 68, 92, 68, -6) + f_warp * 0.22 <= 1.0) | near_ear
        saddle_keep = (ellipse_soft(h, w, ox + 138, oy + 146, 56, 36, -6) + f_warp * 0.30 <= 1.0) & (uy + w4 <= 178)
        rump_keep = (ellipse_soft(h, w, ox + 46, oy + 152, 34, 34, 10) + f_warp * 0.26 <= 1.0) & (uy + w4 <= 185)
        tail_tip_white = (uy <= 78) & (ux <= 24)
        white_force = (uy + w4 >= 184) | (ellipse_soft(h, w, ox + 290, oy + 170, 58, 48, 0) + f_warp * 0.16 <= 1.0)
    elif pose_kind == "run":
        far_ear_keep = (ux >= 278) & (ux <= 360) & (uy <= 34)
        head_keep = (ellipse_soft(h, w, ox + 372, oy + 46, 74, 48, -4) + f_warp * 0.20 <= 1.0) | near_ear | far_ear_keep
        saddle_keep = (ellipse_soft(h, w, ox + 198, oy + 96, 60, 28, 2) + f_warp * 0.28 <= 1.0) & (uy + w4 <= 122)
        rump_keep = (ellipse_soft(h, w, ox + 104, oy + 98, 32, 24, -4) + f_warp * 0.25 <= 1.0) & (uy + w4 <= 118)
        tail_tip_white = (ux <= 34) & (uy <= 74)
        white_force = (uy + w4 >= 124) | (ellipse_soft(h, w, ox + 340, oy + 114, 48, 36, 0) + f_warp * 0.16 <= 1.0)
    elif pose_kind == "sit":
        head_keep = (ellipse_soft(h, w, ox + 276, oy + 68, 86, 66, -4) + f_warp * 0.20 <= 1.0) | near_ear
        saddle_keep = (ellipse_soft(h, w, ox + 156, oy + 206, 50, 44, -28) + f_warp * 0.28 <= 1.0)
        rump_keep = (ellipse_soft(h, w, ox + 78, oy + 266, 36, 36, -15) + f_warp * 0.24 <= 1.0)
        tail_tip_white = (ux <= 30) & (uy <= 248)
        white_force = (uy + w4 >= 286) | (ellipse_soft(h, w, ox + 268, oy + 186, 54, 56, 0) + f_warp * 0.16 <= 1.0)
    else:  # sleep
        head_keep = (ellipse_soft(h, w, ox + 128, oy + 112, 86, 62, 12) + f_warp * 0.20 <= 1.0) | near_ear
        saddle_keep = (ellipse_soft(h, w, ox + 244, oy + 66, 62, 40, 8) + f_warp * 0.26 <= 1.0)
        rump_keep = (ellipse_soft(h, w, ox + 340, oy + 116, 40, 32, 20) + f_warp * 0.24 <= 1.0)
        tail_tip_white = (ux >= 200) & (ux <= 290) & (uy >= 198)
        white_force = (
            (ellipse_soft(h, w, ox + 112, oy + 184, 58, 22, 4) + f_warp * 0.16 <= 1.0)
            | (ellipse_soft(h, w, ox + 245, oy + 174, 34, 20, -6) + f_warp * 0.16 <= 1.0)
        )

    coat_patches = ((head_keep & ~white_force) | saddle_keep | rump_keep) & ~tail_tip_white
    coat_patches = ndimage.binary_closing(ndimage.binary_opening(coat_patches, iterations=1), iterations=2)
    piebald_white = non_face & ~coat_patches
    piebald_white &= ~((slots == 3) & head_keep & ~white_force)

    # --- 3. Natural Tuxedo: contiguous white chest/belly blaze + chin tip + contoured paw socks + tail tip ---
    if pose_kind == "trot":
        chin_tip = ellipse_soft(h, w, ox + 356, oy + 112, 24, 9, -8) + f_warp * 0.14 <= 1.0
        bib_core = (
            (ellipse_soft(h, w, ox + 310, oy + 158, 22, 32, 12) + f_warp * 0.15 <= 1.0)
            | (ellipse_soft(h, w, ox + 292, oy + 196, 28, 20, -10) + f_warp * 0.15 <= 1.0)
            | (ellipse_soft(h, w, ox + 236, oy + 216, 46, 12, -8) + f_warp * 0.18 <= 1.0)
        )
        belly_trim = (uy >= 196) & (ellipse_soft(h, w, ox + 245, oy + 214, 72, 16, -6) + f_warp * 0.15 <= 1.0)
        paws = (
            (ellipse_soft(h, w, ox + 318, oy + 266, 26, 20, -8) + f_warp * 0.14 <= 1.0)
            | (ellipse_soft(h, w, ox + 246, oy + 258, 26, 16, 6) + f_warp * 0.14 <= 1.0)
            | (ellipse_soft(h, w, ox + 128, oy + 266, 26, 18, 4) + f_warp * 0.14 <= 1.0)
            | (ellipse_soft(h, w, ox + 20, oy + 268, 22, 18, -6) + f_warp * 0.14 <= 1.0)
        )
        tail_tip = ellipse_soft(h, w, ox + 16, oy + 62, 14, 22, -14) <= 1.0
        tuxedo_raw = bib_core | belly_trim | (chin_tip & (uy >= 104)) | paws | tail_tip
    elif pose_kind == "run":
        chin_tip = ellipse_soft(h, w, ox + 408, oy + 86, 20, 8, 4) + f_warp * 0.14 <= 1.0
        bib_core = (
            (ellipse_soft(h, w, ox + 356, oy + 106, 22, 24, 18) + f_warp * 0.15 <= 1.0)
            | (ellipse_soft(h, w, ox + 322, oy + 132, 34, 16, -6) + f_warp * 0.15 <= 1.0)
            | (ellipse_soft(h, w, ox + 256, oy + 146, 48, 12, 6) + f_warp * 0.18 <= 1.0)
        )
        paws = (
            (ellipse_soft(h, w, ox + 382, oy + 174, 28, 16, 14) + f_warp * 0.14 <= 1.0)
            | (ellipse_soft(h, w, ox + 402, oy + 146, 22, 12, 8) + f_warp * 0.14 <= 1.0)
            | (ellipse_soft(h, w, ox + 36, oy + 168, 28, 22, -18) + f_warp * 0.14 <= 1.0)
        )
        tail_tip = ellipse_soft(h, w, ox + 18, oy + 54, 20, 18, -28) <= 1.0
        tuxedo_raw = bib_core | (chin_tip & (uy >= 80)) | paws | tail_tip
    elif pose_kind == "sit":
        chin_tip = ellipse_soft(h, w, ox + 318, oy + 114, 24, 9, -4) + f_warp * 0.14 <= 1.0
        bib_core = (
            (ellipse_soft(h, w, ox + 276, oy + 150, 22, 28, 4) + f_warp * 0.15 <= 1.0)
            | (ellipse_soft(h, w, ox + 266, oy + 206, 28, 42, -4) + f_warp * 0.16 <= 1.0)
            | (ellipse_soft(h, w, ox + 248, oy + 258, 20, 24, 8) + f_warp * 0.16 <= 1.0)
        )
        paws = (
            (ellipse_soft(h, w, ox + 242, oy + 340, 26, 20, 0) + f_warp * 0.14 <= 1.0)
            | (ellipse_soft(h, w, ox + 298, oy + 322, 26, 18, 0) + f_warp * 0.14 <= 1.0)
            | (ellipse_soft(h, w, ox + 140, oy + 332, 32, 16, 0) + f_warp * 0.14 <= 1.0)
        )
        tail_tip = ellipse_soft(h, w, ox + 16, oy + 216, 14, 24, -10) <= 1.0
        tuxedo_raw = bib_core | (chin_tip & (uy >= 108)) | paws | tail_tip
    else:  # sleep
        chin_tip = ellipse_soft(h, w, ox + 152, oy + 178, 18, 9, 10) + f_warp * 0.14 <= 1.0
        bib_core = ellipse_soft(h, w, ox + 126, oy + 186, 24, 14, -6) + f_warp * 0.14 <= 1.0
        paws = (
            (ellipse_soft(h, w, ox + 104, oy + 190, 28, 15, 2) + f_warp * 0.14 <= 1.0)
            | (ellipse_soft(h, w, ox + 248, oy + 176, 24, 13, -4) + f_warp * 0.14 <= 1.0)
        )
        tail_tip = ellipse_soft(h, w, ox + 228, oy + 212, 28, 10, -8) <= 1.0
        tuxedo_raw = bib_core | chin_tip | paws | tail_tip

    tuxedo_white = ndimage.binary_closing(tuxedo_raw & non_face, iterations=1) & non_face
    return {
        "dapple_light": merle_lit,
        "dapple_dark": merle_dark,
        "piebald_white": piebald_white,
        "tuxedo_white": tuxedo_white,
    }


def apply_patterns(slots, masks):
    """Assign exact 1..15 base palette slots without cross-pattern collisions."""
    out = slots.copy()
    orig = slots
    dl = masks["dapple_light"]
    dd = masks["dapple_dark"]
    pw = masks["piebald_white"]
    tw = masks["tuxedo_white"]
    sh = orig == 2
    tan_px = orig == 3

    # Start with dark dapple flecks inside lit coat outside piebald/tuxedo
    out[dd & ~pw & ~tw] = 11

    # Dapple lit (not on white patches)
    out[dl & ~sh & ~pw & ~tw] = 6
    out[dl & sh & ~pw & ~tw] = 10

    # Piebald white (not on tuxedo patches)
    out[pw & ~sh & ~dl & ~tw] = 8
    out[pw & sh & ~dl & ~tw] = 9
    out[pw & ~sh & dl & ~tw] = 13
    # (pw & sh & dl & ~tw keeps slot 9 so Piebald shade stays pure white_shade)

    # Tuxedo white markings
    out[tw & sh] = 12
    out[tw & ~sh & tan_px] = 14
    out[tw & ~sh & ~tan_px & dl] = 15
    out[tw & ~sh & ~tan_px & ~dl] = 7
    return out


def make_trot_frame_b(slots):
    """Create a gentle trot stride-B frame from studio trot pose."""
    h, w = slots.shape
    out = np.zeros_like(slots)
    lift = 3
    out[: h - lift, :] = slots[lift:, :]
    leg_y = 242
    tail_band = out[leg_y:, :].copy()
    out[leg_y:, : w // 2] = np.roll(tail_band[:, : w // 2], 6, axis=1)
    out[leg_y:, :6] = 0
    out[leg_y:, w // 2 :] = np.roll(tail_band[:, w // 2 :], -5, axis=1)
    out[leg_y:, -5:] = 0
    ty0, ty1, tx1 = 30, 155, 100
    out[ty0:ty1, :tx1] = np.roll(out[ty0:ty1, :tx1], -2, axis=0)
    return out


def make_run_frame_b(slots):
    """Create gathered/push-off running stride-B from full-stretch studio run pose."""
    h, w = slots.shape
    out = np.zeros_like(slots)
    # 1. Whole body lifts slightly at push-off peak (4 px)
    lift = 4
    out[: h - lift, :] = slots[lift:, :]
    # 2. Front stretched legs tuck slightly inward & downward; hind legs tuck slightly forward
    leg_y = 132
    band = out[leg_y:, :].copy()
    # Hind left third shifts forward (+10px)
    mid_x = 200
    out[leg_y:, :mid_x] = np.roll(band[:, :mid_x], 9, axis=1)
    out[leg_y:, :9] = 0
    # Front right portion pulls slightly back toward chest (-9px)
    out[leg_y:, mid_x:] = np.roll(band[:, mid_x:], -9, axis=1)
    out[leg_y:, -9:] = 0
    # 3. tail whips slightly upward in left slice
    ty0, ty1, tx1 = 18, 95, 110
    out[ty0:ty1, :tx1] = np.roll(out[ty0:ty1, :tx1], -3, axis=0)
    return out


def draw_studio_accessories(base_alpha, near_ear, pose_kind, ox, oy, lift_y=0):
    """Draw 3D-worn, near-ear-occluded accessories with cast fur shadows into slots 1..15."""
    h, w = base_alpha.shape
    oy_s = oy - lift_y

    # Helper to rasterize into an independent binary mask, optionally clip, and composite into acc_slots
    acc_slots = np.zeros((h, w), dtype=np.uint8)
    vis_mask = base_alpha & (~near_ear)
    body_hug = ndimage.binary_dilation(base_alpha, iterations=1) & (~near_ear)

    def paint(draw_fn, slot_id, clip=None):
        tmp = Image.new("L", (w, h), 0)
        d = ImageDraw.Draw(tmp)
        draw_fn(d)
        m = np.array(tmp) > 128
        if clip is not None:
            m &= clip
        acc_slots[m] = slot_id

    def quad_pts(p0, pc, p1, steps=18):
        pts = []
        for i in range(steps + 1):
            t = i / steps
            mt = 1.0 - t
            pts.append((mt * mt * p0[0] + 2 * mt * t * pc[0] + t * t * p1[0],
                        mt * mt * p0[1] + 2 * mt * t * pc[1] + t * t * p1[1]))
        return pts

    def rot_ell_pts(cx, cy, rx, ry, ang=0.0, steps=28):
        rad = math.radians(ang)
        ca, sa = math.cos(rad), math.sin(rad)
        pts = []
        for i in range(steps):
            t = 2 * math.pi * i / steps
            lx, ly = rx * math.cos(t), ry * math.sin(t)
            pts.append((cx + lx * ca - ly * sa, cy + lx * sa + ly * ca))
        return pts

    if pose_kind == "trot":
        n0, nc, n1 = (ox + 266, oy_s + 112), (ox + 306, oy_s + 144), (ox + 338, oy_s + 128)
        neck_w = 13
        band_pts = [
            (ox + 278, oy_s + 126),
            (ox + 314, oy_s + 144),
            (ox + 338, oy_s + 131),
            (ox + 341, oy_s + 158),
            (ox + 341, oy_s + 188),
            (ox + 324, oy_s + 178),
            (ox + 302, oy_s + 156),
        ]
        tag_c = (ox + 316, oy_s + 158)
        bow_c = (ox + 314, oy_s + 147)
        cr_x, cr_y, cr_ang = ox + 314, oy_s + 14, 7
        ex0, ey0, rx0, ry0 = ox + 322, oy_s + 52, 16, 14
        ex1, ey1, rx1, ry1 = ox + 358, oy_s + 43, 11, 13
        temple_p = (ox + 270, oy_s + 56)
        bridge_c = (ox + 341, oy_s + 40)
        gog_p0, gog_p1 = (ox + 272, oy_s + 40), (ox + 356, oy_s + 26)
        g0, g1, g_ang = (ox + 315, oy_s + 25, 19, 12), (ox + 349, oy_s + 20, 14, 10), -8
    elif pose_kind == "run":
        n0, nc, n1 = (ox + 320, oy_s + 72), (ox + 352, oy_s + 98), (ox + 382, oy_s + 84)
        neck_w = 11
        band_pts = [
            (ox + 326, oy_s + 80),
            (ox + 356, oy_s + 98),
            (ox + 380, oy_s + 86),
            (ox + 378, oy_s + 108),
            (ox + 368, oy_s + 128),
            (ox + 350, oy_s + 116),
            (ox + 334, oy_s + 98),
        ]
        tag_c = (ox + 359, oy_s + 108)
        bow_c = (ox + 357, oy_s + 99)
        cr_x, cr_y, cr_ang = ox + 368, oy_s + 21, 9
        ex0, ey0, rx0, ry0 = ox + 377, oy_s + 46, 14, 13
        ex1, ey1, rx1, ry1 = ox + 406, oy_s + 41, 8, 11
        temple_p = (ox + 316, oy_s + 50)
        bridge_c = (ox + 394, oy_s + 37)
        gog_p0, gog_p1 = (ox + 320, oy_s + 36), (ox + 400, oy_s + 28)
        g0, g1, g_ang = (ox + 368, oy_s + 28, 17, 10), (ox + 396, oy_s + 26, 12, 8.5), -6
    elif pose_kind == "sit":
        n0, nc, n1 = (ox + 224, oy_s + 104), (ox + 264, oy_s + 132), (ox + 298, oy_s + 116)
        neck_w = 13
        band_pts = [
            (ox + 236, oy_s + 118),
            (ox + 272, oy_s + 134),
            (ox + 296, oy_s + 118),
            (ox + 300, oy_s + 148),
            (ox + 298, oy_s + 178),
            (ox + 280, oy_s + 168),
            (ox + 256, oy_s + 144),
        ]
        tag_c = (ox + 274, oy_s + 144)
        bow_c = (ox + 272, oy_s + 134)
        cr_x, cr_y, cr_ang = ox + 278, oy_s + 14, 7
        ex0, ey0, rx0, ry0 = ox + 287, oy_s + 48, 16, 14
        ex1, ey1, rx1, ry1 = ox + 323, oy_s + 39, 11, 13
        temple_p = (ox + 234, oy_s + 54)
        bridge_c = (ox + 306, oy_s + 36)
        gog_p0, gog_p1 = (ox + 236, oy_s + 38), (ox + 320, oy_s + 23)
        g0, g1, g_ang = (ox + 281, oy_s + 22, 18, 12), (ox + 313, oy_s + 17, 13, 10), -8
    else:  # sleep
        n0, nc, n1 = (ox + 102, oy_s + 150), (ox + 130, oy_s + 174), (ox + 158, oy_s + 180)
        neck_w = 12
        band_pts = [
            (ox + 114, oy_s + 158),
            (ox + 134, oy_s + 176),
            (ox + 156, oy_s + 182),
            (ox + 155, oy_s + 196),
            (ox + 148, oy_s + 206),
            (ox + 135, oy_s + 196),
            (ox + 124, oy_s + 180),
        ]
        tag_c = (ox + 136, oy_s + 182)
        bow_c = (ox + 134, oy_s + 175)
        cr_x, cr_y, cr_ang = ox + 122, oy_s + 52, -13
        ex0 = None
        gog_p0, gog_p1 = (ox + 76, oy_s + 98), (ox + 182, oy_s + 78)
        g0, g1, g_ang = (ox + 123, oy_s + 86, 20, 13), (ox + 161, oy_s + 80, 16, 11), -10

    strap_curve = quad_pts(n0, nc, n1, steps=22)

    # 1. Cast neck fur shadow beneath strap (slot 14) clipped to fur outside near ear
    shadow_curve = [(px, py + 4) for px, py in strap_curve]
    paint(lambda d: d.line(shadow_curve, fill=255, width=neck_w + 2, joint="curve"), 14, clip=vis_mask)

    # 2. Bandana (slot 11 cloth, slot 12 subtle dots, shadow already in 14 above; dark strap fold in slot 8)
    paint(lambda d: d.polygon(band_pts, fill=255), 11, clip=None)
    bx = sum(p[0] for p in band_pts) / len(band_pts)
    by = sum(p[1] for p in band_pts) / len(band_pts)
    paint(lambda d: d.ellipse((bx - 4, by - 2, bx + 4, by + 6), fill=255), 12)
    paint(lambda d: d.ellipse((bx - 12, by - 12, bx - 6, by - 6), fill=255), 12)
    paint(lambda d: d.ellipse((bx + 6, by + 8, bx + 11, by + 13), fill=255), 12)

    # 3. Neck strap (slot 8) clipped smoothly to neck silhouette and tucked UNDER near_ear!
    paint(lambda d: d.line(strap_curve, fill=255, width=neck_w, joint="curve"), 8, clip=body_hug)
    paint(lambda d: d.ellipse((tag_c[0] - 8, tag_c[1] - 8, tag_c[0] + 8, tag_c[1] + 8), fill=255), 13)

    # 4. Bowtie (slot 10 sculpted pleated wings, slot 9 center knot)
    btx, bty = bow_c
    left_wing = [(btx, bty), (btx - 16, bty - 11), (btx - 21, bty - 3), (btx - 19, bty + 9), (btx - 11, bty + 11)]
    right_wing = [(btx, bty), (btx + 16, bty - 11), (btx + 21, bty - 3), (btx + 19, bty + 9), (btx + 11, bty + 11)]
    paint(lambda d: (d.polygon(left_wing, fill=255), d.polygon(right_wing, fill=255)), 10)
    paint(lambda d: d.ellipse((btx - 7, bty - 6, btx + 7, bty + 7), fill=255), 9)

    # 5. Crown with curved skull-hugging base + skull cast shadow (slot 15 shadow, slot 6 gold, slot 7 band/gems)
    ca, sa = math.cos(math.radians(cr_ang)), math.sin(math.radians(cr_ang))

    def cr_pt(lx, ly):
        return (cr_x + lx * ca - ly * sa, cr_y + lx * sa + ly * ca)

    # Curved 3D bottom rim follows dome arc (-26 -> 0 -> +26)
    base_arc = [cr_pt(lx, 5 - 3.5 * (1.0 - (lx / 26.0) ** 2)) for lx in range(-26, 27, 4)]
    crown_body = [
        cr_pt(-26, 4),
        cr_pt(-29, -19),
        cr_pt(-12, -8),
        cr_pt(0, -29),
        cr_pt(12, -8),
        cr_pt(29, -19),
        cr_pt(26, 4),
    ] + list(reversed(base_arc))
    band_arc_top = [cr_pt(lx, -1 - 3.5 * (1.0 - (lx / 26.0) ** 2)) for lx in range(-26, 27, 4)]
    crown_band = band_arc_top + list(reversed(base_arc))
    crown_shadow = [cr_pt(lx, 8 - 3.5 * (1.0 - (lx / 26.0) ** 2)) for lx in range(-26, 27, 4)]

    paint(lambda d: d.line(crown_shadow, fill=255, width=7, joint="curve"), 15, clip=base_alpha)
    paint(lambda d: d.polygon(crown_body, fill=255), 6)
    paint(lambda d: d.polygon(crown_band, fill=255), 7)
    for jx, jy, jr in [(0, -13, 4.6), (-13, -8, 3.3), (13, -8, 3.3)]:
        px, py = cr_pt(jx, jy)
        paint(lambda d, px=px, py=py, jr=jr: d.ellipse((px - jr, py - jr, px + jr, py + jr), fill=255), 7)

    # 6. Forehead Aviator Goggles (strap masked by ~near_ear, padded rim 3, lens 4, glint 5)
    g_strap = quad_pts(gog_p0, ((gog_p0[0] + gog_p1[0]) * 0.5, (gog_p0[1] + gog_p1[1]) * 0.5 - 5), gog_p1, steps=16)
    paint(lambda d: d.line(g_strap, fill=255, width=7, joint="curve"), 3, clip=body_hug)
    for gx, gy, grx, gry in (g0, g1):
        rim_pts = rot_ell_pts(gx, gy, grx + 2.5, gry + 2.5, g_ang)
        lens_pts = rot_ell_pts(gx, gy, grx - 1.5, gry - 1.5, g_ang)
        glint_pts = rot_ell_pts(gx - grx * 0.28, gy - gry * 0.25, grx * 0.34, gry * 0.24, g_ang)
        paint(lambda d, pts=rim_pts: d.polygon(pts, fill=255), 3)
        paint(lambda d, pts=lens_pts: d.polygon(pts, fill=255), 4)
        paint(lambda d, pts=glint_pts: d.polygon(pts, fill=255), 5)

    # 7. Round 3/4 Perspective Glasses (temple masked by ~near_ear, arched bridge, foreshortened far rim)
    if ex0 is not None:
        temple_pts = [temple_p, (ex0 - rx0 + 1, ey0 - 1)]
        bridge_pts = quad_pts((ex0 + rx0 - 2, ey0 - 4), bridge_c, (ex1 - rx1 + 1, ey1 - 2), steps=12)
        far_out = rot_ell_pts(ex1, ey1, rx1 + 2.5, ry1 + 2.5, 4)
        far_in = rot_ell_pts(ex1, ey1, rx1 - 1.8, ry1 - 1.8, 4)
        near_out = rot_ell_pts(ex0, ey0, rx0 + 2.5, ry0 + 2.5, -4)
        near_in = rot_ell_pts(ex0, ey0, rx0 - 2.2, ry0 - 2.2, -4)
        paint(lambda d: d.polygon(far_in, fill=255), 2)
        paint(lambda d: d.polygon(near_in, fill=255), 2)
        paint(lambda d: d.line(temple_pts, fill=255, width=4), 1, clip=body_hug)
        paint(lambda d: d.line(bridge_pts, fill=255, width=4, joint="curve"), 1)
        paint(lambda d: (d.polygon(far_out, fill=255), d.polygon(near_out, fill=255)), 1)
        # Re-carve translucent lens interiors inside outer frame rings
        paint(lambda d: (d.polygon(far_in, fill=255), d.polygon(near_in, fill=255)), 2)

    return slots_to_key_image(acc_slots)


def slots_to_key_image(slots):
    """Map slot IDs (0..15) cleanly to PAL_KEYS RGB pixels (nearest-neighbour resize safe)."""
    h, w = slots.shape
    out = np.zeros((h, w, 4), dtype=np.uint8)
    for s_id, (r, g, b) in PAL_KEYS.items():
        m = slots == s_id
        if np.any(m):
            out[m] = (r, g, b, 255)
    return Image.fromarray(out, "RGBA")


def pack_pose(slots, acc_im, target_w, target_h, out_prefix, align_bottom=4):
    """Scale padded studio layers cleanly into exact 4x paletted PNG canvas without blurring keys."""
    tw4, th4 = target_w * SCALE, target_h * SCALE
    base_im = slots_to_key_image(slots)
    merged_alpha = np.maximum(np.array(base_im)[..., 3], np.array(acc_im)[..., 3])
    ys, xs = np.where(merged_alpha > 0)
    x0, x1 = int(xs.min()), int(xs.max()) + 1
    y0, y1 = int(ys.min()), int(ys.max()) + 1
    base_crop = base_im.crop((x0, y0, x1, y1))
    acc_crop = acc_im.crop((x0, y0, x1, y1))

    cw, ch = base_crop.size
    avail_w = tw4 - 8
    avail_h = th4 - align_bottom * SCALE
    scale = min(avail_w / cw, avail_h / ch)
    nw, nh = max(4, round(cw * scale)), max(4, round(ch * scale))

    b_res = base_crop.resize((nw, nh), Image.Resampling.NEAREST)
    a_res = acc_crop.resize((nw, nh), Image.Resampling.NEAREST)

    ox = (tw4 - nw) // 2
    oy = th4 - align_bottom * SCALE - nh
    c_base = Image.new("RGBA", (tw4, th4), (0, 0, 0, 0))
    c_acc = Image.new("RGBA", (tw4, th4), (0, 0, 0, 0))
    c_base.alpha_composite(b_res, (ox, oy))
    c_acc.alpha_composite(a_res, (ox, oy))
    c_base.save(ICONS / f"p_dog_{out_prefix}.png")
    c_acc.save(ICONS / f"p_dog_{out_prefix}_acc.png")


def recolour_preview(base_im, acc_im, coat_pal, pattern_idx, neck_idx, head_idx, accent_rgb):
    """Simulate C build_dog_palettes() for local preview & reel rendering (slots 1..15)."""
    coat, shade, tan = coat_pal
    dark = (0x2A, 0x1A, 0x10)
    light = (0xFF, 0xFA, 0xF3)
    white = (0xFA, 0xF4, 0xEA)
    w_shade = (0xDC, 0xD3, 0xC6)
    SHOW = lambda rgb: rgb + (255,)
    HIDE = (0, 0, 0, 0)

    def mix(a, b, t):
        return tuple(int(a[i] + (b[i] - a[i]) * t / 255) for i in range(3))

    merle_lit = mix(coat, (0xEC, 0xE2, 0xD6), 155)
    merle_shade = mix(shade, (0xD6, 0xCC, 0xC0), 145)
    merle_dark = mix(coat, shade, 190)

    bpal = {0: HIDE, 1: SHOW(coat), 2: SHOW(shade), 4: SHOW(dark), 5: SHOW(light)}
    if pattern_idx == 0:  # Solid
        s_tan = mix(coat, tan, 35)
        bpal.update({3: SHOW(s_tan), 6: SHOW(coat), 7: SHOW(coat), 8: SHOW(coat),
                     9: SHOW(shade), 10: SHOW(shade), 11: SHOW(coat), 12: SHOW(shade),
                     13: SHOW(coat), 14: SHOW(s_tan), 15: SHOW(coat)})
    elif pattern_idx == 1:  # Tan Points
        bpal.update({3: SHOW(tan), 6: SHOW(coat), 7: SHOW(coat), 8: SHOW(coat),
                     9: SHOW(shade), 10: SHOW(shade), 11: SHOW(coat), 12: SHOW(shade),
                     13: SHOW(coat), 14: SHOW(tan), 15: SHOW(coat)})
    elif pattern_idx == 2:  # Dapple (merle)
        bpal.update({3: SHOW(tan), 6: SHOW(merle_lit), 7: SHOW(coat), 8: SHOW(coat),
                     9: SHOW(shade), 10: SHOW(merle_shade), 11: SHOW(merle_dark), 12: SHOW(shade),
                     13: SHOW(merle_lit), 14: SHOW(tan), 15: SHOW(merle_lit)})
    elif pattern_idx == 3:  # Piebald
        bpal.update({3: SHOW(tan), 6: SHOW(coat), 7: SHOW(white), 8: SHOW(white),
                     9: SHOW(w_shade), 10: SHOW(shade), 11: SHOW(coat), 12: SHOW(w_shade),
                     13: SHOW(white), 14: SHOW(white), 15: SHOW(white)})
    else:  # Tuxedo
        t_tan = mix(coat, tan, 70)
        bpal.update({3: SHOW(t_tan), 6: SHOW(coat), 7: SHOW(white), 8: SHOW(coat),
                     9: SHOW(shade), 10: SHOW(shade), 11: SHOW(coat), 12: SHOW(w_shade),
                     13: SHOW(coat), 14: SHOW(white), 15: SHOW(white)})

    apal = {i: HIDE for i in range(16)}
    if neck_idx == 1:
        apal[8] = SHOW(accent_rgb)
        apal[13] = SHOW((0xE8, 0xC1, 0x5A))
        apal[14] = (30, 18, 10, 88)
    elif neck_idx == 2:
        apal[8] = SHOW(mix(accent_rgb, (0, 0, 0), 55))
        apal[11] = SHOW(accent_rgb)
        apal[12] = SHOW(light)
        apal[14] = (30, 18, 10, 88)
    elif neck_idx == 3:
        apal[9] = SHOW(mix(accent_rgb, (0, 0, 0), 55))
        apal[10] = SHOW(accent_rgb)
        apal[14] = (30, 18, 10, 88)

    if head_idx == 1:
        apal[1] = SHOW((0x56, 0x43, 0x36))
        apal[2] = (0xE8, 0xF4, 0xFA, 112)
    elif head_idx == 2:
        apal[3] = SHOW((0x3A, 0x2A, 0x1F))
        apal[4] = SHOW((0x7D, 0xC2, 0xD4))
        apal[5] = SHOW(light)
    elif head_idx == 3:
        apal[6] = SHOW((0xED, 0xB8, 0x3D))
        apal[7] = SHOW(accent_rgb)
        apal[15] = (30, 18, 10, 88)

    def map_im(im, pal):
        arr = np.array(im)
        out = np.zeros_like(arr)
        alpha = arr[..., 3] > 0
        rgb32 = (arr[..., 0].astype(np.uint32) << 16) | (arr[..., 1].astype(np.uint32) << 8) | arr[..., 2].astype(np.uint32)
        for s_id, (kr, kg, kb) in PAL_KEYS.items():
            col = pal.get(s_id, HIDE)
            if col[3] == 0:
                continue
            k32 = (kr << 16) | (kg << 8) | kb
            m = alpha & (rgb32 == k32)
            if np.any(m):
                out[m] = (col[0], col[1], col[2], col[3])
        return Image.fromarray(out, "RGBA")

    merged = map_im(base_im, bpal)
    merged.alpha_composite(map_im(acc_im, apal))
    return merged


def draw_shuffle_icon():
    im = Image.new("RGBA", (16, 16), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    col = (255, 255, 255, 255)
    d.line([(2, 4), (6, 4), (10, 12), (14, 12)], fill=col, width=2, joint="curve")
    d.polygon([(12, 9), (15, 12), (12, 15)], fill=col)
    d.line([(2, 12), (6, 12), (10, 4), (14, 4)], fill=col, width=2, joint="curve")
    d.polygon([(12, 1), (15, 4), (12, 7)], fill=col)
    im.save(ICONS / "m_shuffle.png")


def process_pose(img_name, pose_kind, **seg_kw):
    im = Image.open(STUDIO / img_name).convert("RGBA")
    slots, alpha, lum, (ox, oy) = segment_studio(im, **seg_kw)
    near_ear = extract_near_ear_mask(slots, lum, alpha, pose_kind, ox, oy)
    masks = compute_pattern_masks(slots, lum, alpha, near_ear, pose_kind, ox, oy)
    p_slots = apply_patterns(slots, masks)
    acc_im = draw_studio_accessories(alpha, near_ear, pose_kind, ox, oy, lift_y=0)
    return p_slots, alpha, near_ear, masks, acc_im, (ox, oy)


def main():
    # 1. Trot (76x46 calm typing, 120x68 preview, 48x30 splash)
    t_slots, t_alpha, t_ear, _, t_acc, (tox, toy) = process_pose(
        "biscuit_trot.png", "trot",
        pad_top=30, pad_bottom=8, pad_left=10, pad_right=10,
        eye_roi=(305, 25, 372, 72), ink_exclude=[(342, 112, 392, 150)],
    )
    tb_slots = make_trot_frame_b(t_slots)
    tb_acc = draw_studio_accessories(np.roll(t_alpha, -3, axis=0), np.roll(t_ear, -3, axis=0), "trot", tox, toy, lift_y=3)

    # 2. Full-Stretch Run (76x46 fast typing)
    r_slots, r_alpha, r_ear, _, r_acc, (rox, roy) = process_pose(
        "biscuit_run.png", "run",
        pad_top=32, pad_bottom=8, pad_left=10, pad_right=10,
        eye_roi=(360, 32, 412, 60), shade_lum=95.5, tan_lum=124.0, ink_lum=64.0,
        ink_exclude=[(308, 22, 346, 52)],
    )
    rb_slots = make_run_frame_b(r_slots)
    rb_acc = draw_studio_accessories(np.roll(r_alpha, -4, axis=0), np.roll(r_ear, -4, axis=0), "run", rox, roy, lift_y=4)

    # 3. Sit (72x48)
    si_slots, _, _, _, si_acc, _ = process_pose(
        "biscuit_sit.png", "sit",
        pad_top=32, pad_bottom=8, pad_left=12, pad_right=12,
        eye_roi=(270, 22, 338, 66), ink_exclude=[(305, 108, 355, 148)],
    )

    # 4. Sleep (56x34 & 120x68)
    sl_slots, _, _, _, sl_acc, _ = process_pose(
        "biscuit_sleep.png", "sleep",
        pad_top=22, pad_bottom=8, pad_left=10, pad_right=10,
        eye_roi=None, tan_lum=126.0, ink_exclude=[(42, 65, 108, 156), (175, 120, 215, 165)],
    )

    pack_pose(t_slots, t_acc, 120, 68, "120", align_bottom=2)
    pack_pose(t_slots, t_acc, 76, 46, "trot_76_a", align_bottom=2)
    pack_pose(tb_slots, tb_acc, 76, 46, "trot_76_b", align_bottom=2)
    pack_pose(r_slots, r_acc, 76, 46, "run_a", align_bottom=2)
    pack_pose(rb_slots, rb_acc, 76, 46, "run_b", align_bottom=2)
    pack_pose(t_slots, t_acc, 48, 30, "trot_a", align_bottom=1)
    pack_pose(tb_slots, tb_acc, 48, 30, "trot_b", align_bottom=1)
    pack_pose(si_slots, si_acc, 72, 48, "sit_72", align_bottom=2)
    pack_pose(sl_slots, sl_acc, 56, 34, "sleep_44", align_bottom=2)
    pack_pose(sl_slots, sl_acc, 120, 68, "sleep_120", align_bottom=2)

    draw_shuffle_icon()
    print(f"Generated 20 studio paletted dog PNGs + m_shuffle.png in {ICONS}")


if __name__ == "__main__":
    main()
