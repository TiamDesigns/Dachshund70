"""Dress the wired FR4 plate with artwork: the FR4 art variant of the switch plate.

Takes the plain plate (hardware/Dachshund70-Wired-Plate/, which gen_plate.py generates from the
mainboard) and adds, on the top side only:

- a gold pinstripe that follows the whole plate outline, round every gasket branch;
- a paw print where each branch's neck meets the plate, and a trail of gold dots along each arm
  up to the gasket sock;
- the Doghouse Boards logo (left of the spacebar switch) and the Tiam Designs logo (right of it).

"Gold" is exposed copper with ENIG: copper on F.Cu with a solder mask opening 0.05 mm inside it, the
same way the plate's switch accent rings are made. Text is black silkscreen on the white mask. The
outline, every cutout, the switch rings, the gasket nubs and the sock marks are the plain plate's,
untouched, so the FR4 art plate and the plain plate (or a polycarbonate plate cut from its DXF) are
interchangeable.

Run with KiCad's own Python, from the repo root, with the Inter font installed (it's baked into
polygons here, so the board files don't need it):

    "C:/Program Files/KiCad/10.0/bin/python.exe" hardware/Dachshund70-Wired-Plate-FR4/gen_fr4_art.py

Rerun it after regenerating the plain plate. Edit the parameters below, not the generated board.
"""

import math
import os

import pcbnew

HERE = os.path.dirname(os.path.abspath(__file__))
# The plain plate this dresses. By default it is regenerated first by gen_plate.py from the wired mainboard, with
# this plate's own gasket branches and flex cuts (branches.json); FR4_SRC dresses an existing board instead.
SRC = os.environ.get("FR4_SRC")
REPO = os.path.join(HERE, "..", "..")
MAINBOARD = os.path.join(REPO, "hardware", "Dachshund70-Wired", "Dachshund70-Wired.kicad_pcb")
GEN_PLATE = os.path.join(REPO, "hardware", "Dachshund70-Plate", "gen_plate.py")
BRANCHES = os.path.join(HERE, "branches.json")
OUT = os.environ.get("FR4_OUT", os.path.join(HERE, "Dachshund70-Wired-Plate-FR4.kicad_pcb"))

# Plain plate geometry this relies on (mainboard mm): the plate's top and bottom edges, so the
# gasket branches are what sticks out past them, and the sock length.
PLATE_TOP = 39.0
PLATE_BOTTOM = 160.1
ARM_WIDTH = 2.8

COPPER_EDGE_CLEARANCE = 0.25  # copper to any routed edge, as the switch rings (branches.json); JLC's minimum is 0.2
MASK_INSET = 0.05            # mask opening inside the copper, so the mask edge draws the gold
SILK_INSET = 0.1             # silkscreen stays this far inside a masked area

# Pinstripe round the plate outline.
STRIPE_GAP = COPPER_EDGE_CLEARANCE + 0.01
STRIPE_WIDTH = 0.4

# Branch art.
PAW_HEIGHT = 3.4
DOT_PITCH = 1.6
DOT_MAX = 0.62               # dot diameter nearest the neck
DOT_MIN = 0.36               # dot diameter by the sock
DOT_FROM = 3.4               # first dot, from the nub centre
DOT_SOCK_CLEAR = 1.0         # last dot ends this far before the sock

# Logos: the two clear fields either side of the spacebar's switch cutout, between the
# stabiliser rings and the switch ring (KiCad mm).
DOGHOUSE_FIELD = (106.6, 139.6, 141.9, 159.2)
TIAM_FIELD = (159.3, 139.6, 196.3, 159.2)
FONT = "Inter SemiBold"
FONT_LIGHT = "Inter SemiBold"  # the small line too: at 1.3 mm caps Medium strokes get close to JLC's 0.15 mm silk minimum
# v02 (Tiam, 2026-12-07): logos a little smaller.
LOGO_SCALE = 0.8

MAX_ERROR = pcbnew.FromMM(0.003)
ROUND = pcbnew.CORNER_STRATEGY_ROUND_ALL_CORNERS


def mm(v):
    return int(round(v * 1e6))


def poly(points):
    p = pcbnew.SHAPE_POLY_SET()
    p.NewOutline()
    for x, y in points:
        p.Append(mm(x), mm(y))
    return p


def circle(cx, cy, r, n=48):
    return poly([(cx + r * math.cos(2 * math.pi * i / n), cy + r * math.sin(2 * math.pi * i / n)) for i in range(n)])


def ellipse(cx, cy, rx, ry, angle=0.0, n=48):
    a = math.radians(angle)
    pts = []
    for i in range(n):
        t = 2 * math.pi * i / n
        x, y = rx * math.cos(t), ry * math.sin(t)
        pts.append((cx + x * math.cos(a) - y * math.sin(a), cy + x * math.sin(a) + y * math.cos(a)))
    return poly(pts)


def union(*polys):
    out = pcbnew.SHAPE_POLY_SET()
    for p in polys:
        out.BooleanAdd(p)
    out.Simplify()
    return out


def minus(a, *bs):
    out = pcbnew.SHAPE_POLY_SET(a)
    for b in bs:
        out.BooleanSubtract(b)
    out.Simplify()
    return out


def grown(p, d):
    out = pcbnew.SHAPE_POLY_SET(p)
    out.Inflate(mm(d), ROUND, MAX_ERROR)
    out.Simplify()
    return out


def quad(p0, c, p1, n=12):
    """Points of a quadratic Bezier, p0 excluded."""
    return [((1 - t) ** 2 * p0[0] + 2 * (1 - t) * t * c[0] + t * t * p1[0],
             (1 - t) ** 2 * p0[1] + 2 * (1 - t) * t * c[1] + t * t * p1[1]) for t in (i / n for i in range(1, n + 1))]


def text_poly(board, text, x, y, height, font=FONT, align="left", spacing=0.0):
    """Text as polygons, cap height `height` mm, baseline-left (or centre) at x, y.
    `spacing` adds letter spacing in mm (each glyph is placed on its own)."""
    def shape(s, size):
        t = pcbnew.PCB_TEXT(board)
        t.SetText(s)
        t.SetLayer(pcbnew.F_SilkS)
        t.SetTextSize(pcbnew.VECTOR2I(mm(size), mm(size)))
        t.SetUnresolvedFontName(font)
        t.ResolveFont(None)
        t.SetHorizJustify(pcbnew.GR_TEXT_H_ALIGN_LEFT)
        t.SetVertJustify(pcbnew.GR_TEXT_V_ALIGN_BOTTOM)
        t.SetPosition(pcbnew.VECTOR2I(0, 0))
        p = pcbnew.SHAPE_POLY_SET()
        t.TransformTextToPolySet(p, 0, MAX_ERROR, pcbnew.ERROR_INSIDE)
        return p, t

    # Scale the font size so the capital H measures `height`.
    h, _ = shape("H", 10.0)
    size = 10.0 * height / (h.BBox().GetHeight() / 1e6)
    out = pcbnew.SHAPE_POLY_SET()
    if spacing == 0.0:
        out, _ = shape(text, size)
    else:
        pen = 0.0
        for ch in text:
            if ch == " ":
                sp, _ = shape("H", size)
                pen += sp.BBox().GetWidth() / 1e6 * 0.55 + spacing
                continue
            g, _ = shape(ch, size)
            bb = g.BBox()
            g.Move(pcbnew.VECTOR2I(mm(pen) - bb.GetLeft(), 0))
            out.BooleanAdd(g)
            pen += bb.GetWidth() / 1e6 + spacing
    out.Simplify()
    bb = out.BBox()
    hb = shape("H", size)[0].BBox()
    # Align: baseline = bottom of the H.
    dx = mm(x) - bb.GetLeft() if align == "left" else mm(x) - (bb.GetLeft() + bb.GetRight()) // 2
    dy = mm(y) - hb.GetBottom()
    out.Move(pcbnew.VECTOR2I(dx, dy))
    return out


def width_of(p):
    return p.BBox().GetWidth() / 1e6


# --- artwork ---------------------------------------------------------------

def paw(cx, cy, h):
    """A paw print h mm tall, centred on cx, cy: one pad and four toes."""
    s = h / 3.4
    pad = union(ellipse(cx, cy + 0.75 * s, 1.0 * s, 0.82 * s),
                ellipse(cx - 0.55 * s, cy + 1.05 * s, 0.55 * s, 0.6 * s),
                ellipse(cx + 0.55 * s, cy + 1.05 * s, 0.55 * s, 0.6 * s))
    toes = [(-1.18, -0.28, 0.36, 0.48, -25), (-0.43, -1.05, 0.38, 0.52, -8),
            (0.43, -1.05, 0.38, 0.52, 8), (1.18, -0.28, 0.36, 0.48, 25)]
    return union(pad, *[ellipse(cx + dx * s, cy + dy * s, rx * s, ry * s, a) for dx, dy, rx, ry, a in toes])


def tiam_mark(x0, y0, size):
    """The Tiam Designs tile mark (tiamdesigns-mark-on-light.svg, 96-unit grid, tile 4..92)
    as (tile, T, slashes). On the plate (Tiam, 2026-12-07): the tile is silkscreen, the T is negative space
    (white mask showing through the silkscreen) and the slashes are gold traces."""
    k = size / 88.0

    def P(pts):
        return poly([(x0 + (x - 4) * k, y0 + (y - 4) * k) for x, y in pts])

    tile = [(18, 4), (78, 4), (92, 18), (92, 78)] + quad((92, 78), (92, 92), (78, 92)) + \
        [(18, 92), (4, 78), (4, 18)] + quad((4, 18), (4, 4), (18, 4))[:-1]
    t = [(18, 26), (46, 26), (46, 36), (37, 36), (37, 70), (27, 70), (27, 36), (18, 36)]
    s1 = [(48, 70), (56, 70), (66, 26), (58, 26)]
    s2 = [(60, 70), (68, 70), (78, 26), (70, 26)]
    return P(tile), P(t), union(P(s1), P(s2))


def doghouse_mark(x0, y0, size):
    """The Doghouse Boards mark, on the Tiam tile's 96-unit grid so the two weigh the same, but its own shape
    (Tiam, 2026-12-07): the doghouse itself is the badge. Returns (silk, gold): the roof and walls in silkscreen
    with a thin negative-space line between them and an arched negative-space door, and a gold bone nameplate
    on the gable."""
    k = size / 88.0

    def P(pts):
        return poly([(x0 + (x - 4) * k, y0 + (y - 4) * k) for x, y in pts])

    roof = P([(48, 5), (92, 44), (84.5, 52), (48, 19.5), (11.5, 52), (4, 44)])
    body = P([(48, 24.5), (76, 49), (76, 91), (20, 91), (20, 49)])
    r, cx, cy = 10.5, 48, 67
    pts = [(cx - r, 92), (cx - r, cy)]
    pts += [(cx - r * math.cos(math.pi * i / 24), cy - r * math.sin(math.pi * i / 24)) for i in range(1, 24)]
    pts += [(cx + r, cy), (cx + r, 92)]
    door = P(pts)
    silk = minus(union(roof, body), door)
    silk = grown(grown(silk, -0.12), 0.12)   # soften the points
    # Bone: a bar with two round knobs at each end.
    bl, bt, br, by = 7.5, 2.6, 3.4, 40.0
    bone = union(P([(48 - bl, by - bt), (48 + bl, by - bt), (48 + bl, by + bt), (48 - bl, by + bt)]),
                 *[circle(x0 + (48 + sx * bl - 4) * k, y0 + (by + sy * 2.6 - 4) * k, br * k)
                   for sx in (-1, 1) for sy in (-1, 1)])
    return silk, bone


def build(board):
    edges = [d for d in board.GetDrawings() if d.GetLayer() == pcbnew.Edge_Cuts]
    outer = max(edges, key=lambda d: d.GetBoundingBox().GetArea())
    outline = pcbnew.SHAPE_POLY_SET(outer.GetPolyShape())
    holes = pcbnew.SHAPE_POLY_SET()
    for d in edges:
        if d is not outer:
            holes.BooleanAdd(pcbnew.SHAPE_POLY_SET(d.GetPolyShape()))
    bb = outline.BBox()

    socks = [(d.GetBoundingBox().GetLeft() / 1e6, d.GetBoundingBox().GetTop() / 1e6,
              d.GetBoundingBox().GetRight() / 1e6, d.GetBoundingBox().GetBottom() / 1e6)
             for d in board.GetDrawings() if d.GetLayer() == pcbnew.Cmts_User]
    existing = pcbnew.SHAPE_POLY_SET()  # the plain plate's switch rings
    for d in board.GetDrawings():
        if d.GetLayer() == pcbnew.F_Cu:
            existing.BooleanAdd(pcbnew.SHAPE_POLY_SET(d.GetPolyShape()))

    gold = pcbnew.SHAPE_POLY_SET()
    black = pcbnew.SHAPE_POLY_SET()   # cut back out of the gold (mask over bare FR4)
    white = pcbnew.SHAPE_POLY_SET()   # silkscreen

    # Pinstripe.
    a = grown(outline, -STRIPE_GAP)
    gold.BooleanAdd(minus(a, grown(outline, -(STRIPE_GAP + STRIPE_WIDTH))))

    # Branches: everything past the plate's top and bottom edges.
    body = poly([(bb.GetLeft() / 1e6 - 1, PLATE_TOP), (bb.GetRight() / 1e6 + 1, PLATE_TOP),
                 (bb.GetRight() / 1e6 + 1, PLATE_BOTTOM), (bb.GetLeft() / 1e6 - 1, PLATE_BOTTOM)])
    nubs = minus(outline, body)
    branch_count = 0
    for i in range(nubs.OutlineCount()):
        nb = nubs.Outline(i).BBox()
        if nb.GetWidth() < mm(40):
            continue  # a sliver, not a branch
        branch_count += 1
        top = nb.GetBottom() <= mm(PLATE_TOP) + 10
        # Centre the art on the neck (where the branch leaves the plate), not on the arms:
        # outer arms are shorter than inner ones, so the bbox centre sits off the neck.
        band = poly([(nb.GetLeft() / 1e6 - 1, PLATE_TOP - 0.6 if top else PLATE_BOTTOM + 0.1),
                     (nb.GetRight() / 1e6 + 1, PLATE_TOP - 0.6 if top else PLATE_BOTTOM + 0.1),
                     (nb.GetRight() / 1e6 + 1, PLATE_TOP - 0.1 if top else PLATE_BOTTOM + 0.6),
                     (nb.GetLeft() / 1e6 - 1, PLATE_TOP - 0.1 if top else PLATE_BOTTOM + 0.6)])
        neck = pcbnew.SHAPE_POLY_SET(nubs.Outline(i))
        neck.BooleanIntersection(band)
        neck_bb = neck.BBox()
        cx = (neck_bb.GetLeft() + neck_bb.GetRight()) / 2e6
        print(f"branch {'top' if top else 'bottom'}: neck centre x {cx:.2f}, bbox centre "
              f"{(nb.GetLeft() + nb.GetRight()) / 2e6:.2f}")
        sgn = -1 if top else 1
        tip = nb.GetTop() / 1e6 if top else nb.GetBottom() / 1e6
        arm_mid = tip - sgn * ARM_WIDTH / 2
        paw_cy = tip - sgn * (STRIPE_GAP + STRIPE_WIDTH + 0.35 + PAW_HEIGHT / 2)
        gold.BooleanAdd(paw(cx, paw_cy, PAW_HEIGHT) if top else rot180(paw(0, 0, PAW_HEIGHT), cx, paw_cy))
        for side in (-1, 1):
            # The dots stop DOT_SOCK_CLEAR short of this arm's sock (its outline is on Cmts.User).
            ins = [abs((sx0 if side > 0 else sx1) - cx) for sx0, sy0, sx1, sy1 in socks
                   if (sy1 < PLATE_TOP) == top and (sx0 - cx) * side > 0]
            reach = min(ins)
            n = int((reach - DOT_SOCK_CLEAR - DOT_MAX / 2 - DOT_FROM) / DOT_PITCH) + 1
            for j in range(n):
                f = j / max(1, n - 1)
                d = DOT_MAX + (DOT_MIN - DOT_MAX) * f
                gold.BooleanAdd(circle(cx + side * (DOT_FROM + j * DOT_PITCH), arm_mid, d / 2, 24))
    gold.Simplify()
    pattern = pcbnew.SHAPE_POLY_SET(gold)   # pinstripe and branch art: on both sides (the logos are front only)

    k = LOGO_SCALE
    # Doghouse Boards, left of the spacebar switch.
    x0, y0, x1, y1 = DOGHOUSE_FIELD
    words = text_poly(board, "DOGHOUSE", 0, 0, 2.5 * k, FONT, spacing=0.32 * k)
    sub = text_poly(board, "BOARDS", 0, 0, 1.6 * k, FONT_LIGHT, spacing=0.62 * k)
    ms = 12.6 * k
    gap = 2.4 * k
    total = ms + gap + max(width_of(words), width_of(sub))
    lx = (x0 + x1) / 2 - total / 2
    cy = (y0 + y1) / 2
    house, bone = doghouse_mark(lx, cy - ms / 2, ms)
    white.BooleanAdd(house)
    gold.BooleanAdd(bone)   # the silkscreen is cut back round it below
    iw = ms
    tx = lx + iw + gap
    white.BooleanAdd(text_poly(board, "DOGHOUSE", tx, cy - 0.25 * k, 2.5 * k, FONT, spacing=0.32 * k))
    white.BooleanAdd(text_poly(board, "BOARDS", tx + 0.05, cy + 3.0 * k, 1.6 * k, FONT_LIGHT, spacing=0.62 * k))
    # Thin gold rule between the two words.
    rule_w = width_of(words)
    gold.BooleanAdd(poly([(tx, cy + 0.55 * k), (tx + rule_w, cy + 0.55 * k), (tx + rule_w, cy + 0.55 * k + 0.3), (tx, cy + 0.55 * k + 0.3)]))

    # Tiam Designs, right of the spacebar switch.
    x0, y0, x1, y1 = TIAM_FIELD
    ms = 12.6 * k
    words = text_poly(board, "TIAM", 0, 0, 2.5 * k, FONT, spacing=0.5 * k)
    sub = text_poly(board, "DESIGNS", 0, 0, 1.6 * k, FONT_LIGHT, spacing=0.62 * k)
    total = ms + gap + max(width_of(words), width_of(sub))
    lx = (x0 + x1) / 2 - total / 2
    cy = (y0 + y1) / 2
    tile, tee, slashes = tiam_mark(lx, cy - ms / 2, ms)
    gold.BooleanAdd(slashes)
    white.BooleanAdd(minus(tile, tee))   # the gold slashes are cut out of it below, with SILK_INSET round them
    tx = lx + ms + gap
    white.BooleanAdd(text_poly(board, "TIAM", tx, cy - 0.25 * k, 2.5 * k, FONT, spacing=0.5 * k))
    white.BooleanAdd(text_poly(board, "DESIGNS", tx + 0.05, cy + 3.0 * k, 1.6 * k, FONT_LIGHT, spacing=0.62 * k))
    rule_w = max(width_of(words), width_of(sub))
    # Two short terracotta-style slashes become a gold rule here too, matching the Doghouse side.
    gold.BooleanAdd(poly([(tx, cy + 0.55 * k), (tx + rule_w, cy + 0.55 * k), (tx + rule_w, cy + 0.55 * k + 0.3), (tx, cy + 0.55 * k + 0.3)]))

    # Cut the black details back out of the gold, keep all copper clear of every edge and away
    # from the existing rings (they're separate islands, 0.3 mm apart at least).
    gold = minus(gold, black)
    keep = grown(outline, -STRIPE_GAP)
    gold.BooleanIntersection(keep)
    gold = minus(gold, grown(holes, STRIPE_GAP))
    gold.Simplify()
    pattern.BooleanIntersection(keep)
    pattern = minus(pattern, grown(holes, STRIPE_GAP))
    clash = pcbnew.SHAPE_POLY_SET(gold)
    clash.BooleanIntersection(grown(existing, 0.25))
    if clash.OutlineCount():
        raise SystemExit("artwork copper runs into a switch ring")

    mask = grown(gold, -MASK_INSET)
    # Silkscreen only on mask: off the gold (and its 0.1 mm surround) and off the edges.
    white = minus(white, grown(gold, SILK_INSET), grown(holes, 0.3))
    white.BooleanIntersection(grown(outline, -0.3))
    white.Simplify()
    return gold, mask, white, branch_count, pattern, grown(pattern, -MASK_INSET)


def rot180(p, cx, cy):
    out = pcbnew.SHAPE_POLY_SET(p)
    out.Rotate(pcbnew.EDA_ANGLE(180, pcbnew.DEGREES_T), pcbnew.VECTOR2I(0, 0))
    out.Move(pcbnew.VECTOR2I(mm(cx), mm(cy)))
    return out


def add_fill(board, p, layer):
    p = pcbnew.SHAPE_POLY_SET(p)
    p.Fracture()
    for i in range(p.OutlineCount()):
        s = pcbnew.PCB_SHAPE(board, pcbnew.SHAPE_T_POLY)
        one = pcbnew.SHAPE_POLY_SET()
        one.AddOutline(p.Outline(i))
        s.SetPolyShape(one)
        s.SetLayer(layer)
        s.SetWidth(0)
        s.SetFilled(True)
        board.Add(s)


STACKUP = """\t\t(stackup
\t\t\t(layer "F.SilkS" (type "Top Silk Screen") (color "Black"))
\t\t\t(layer "F.Paste" (type "Top Solder Paste"))
\t\t\t(layer "F.Mask" (type "Top Solder Mask") (color "White") (thickness 0.01))
\t\t\t(layer "F.Cu" (type "copper") (thickness 0.035))
\t\t\t(layer "dielectric 1" (type "core") (thickness 1.51) (material "FR4") (epsilon_r 4.5) (loss_tangent 0.02))
\t\t\t(layer "B.Cu" (type "copper") (thickness 0.035))
\t\t\t(layer "B.Mask" (type "Bottom Solder Mask") (color "White") (thickness 0.01))
\t\t\t(layer "B.Paste" (type "Bottom Solder Paste"))
\t\t\t(layer "B.SilkS" (type "Bottom Silk Screen") (color "Black"))
\t\t\t(copper_finish "ENIG")
\t\t\t(dielectric_constraints no)
\t\t)
"""


def set_stackup(path):
    """White mask, black silkscreen, ENIG: what the plate is ordered with (and what the
    3D render shows). pcbnew's Python can't build a stackup, so it goes into the saved file."""
    with open(path, encoding="utf-8") as f:
        s = f.read()
    if "(stackup" not in s:
        s = s.replace("\t(setup\n", "\t(setup\n" + STACKUP, 1)
    with open(path, "w", encoding="utf-8") as f:
        f.write(s)


def plain_plate():
    """Regenerate the plain plate with this plate's branches and flex cuts, into a temporary file."""
    import subprocess
    import sys
    import tempfile
    out = os.path.join(tempfile.mkdtemp(), "plain.kicad_pcb")
    env = dict(os.environ, PLATE_MAINBOARD=MAINBOARD, PLATE_OUT=out, PLATE_LED_REFS="", PLATE_BRANCHES=BRANCHES)
    subprocess.run([sys.executable, GEN_PLATE], env=env, check=True)
    return out


def main():
    board = pcbnew.LoadBoard(SRC or plain_plate())
    # The plain plate's switch rings go on the back as well (Tiam: the pattern on both sides, logos front only).
    for d in list(board.GetDrawings()):
        if d.GetLayer() in (pcbnew.F_Cu, pcbnew.F_Mask):
            twin = d.Duplicate()
            twin.SetLayer(pcbnew.B_Cu if d.GetLayer() == pcbnew.F_Cu else pcbnew.B_Mask)
            board.Add(twin)
    gold, mask, silk, branches, pattern, pattern_mask = build(board)
    add_fill(board, gold, pcbnew.F_Cu)
    add_fill(board, mask, pcbnew.F_Mask)
    add_fill(board, silk, pcbnew.F_SilkS)
    add_fill(board, pattern, pcbnew.B_Cu)
    add_fill(board, pattern_mask, pcbnew.B_Mask)
    for d in list(board.GetDrawings()):
        # Tiam, 2026-12-07: no label on the back; keep only JLC's order-number marker.
        if d.GetLayer() == pcbnew.B_SilkS and isinstance(d, pcbnew.PCB_TEXT) and "plate rev" in d.GetText():
            board.Remove(d)
        # JLC's order-number marker: in the F-row gap, clear of the flex-cut slots there.
        elif d.GetLayer() == pcbnew.B_SilkS and isinstance(d, pcbnew.PCB_TEXT) and "JLC" in d.GetText():
            d.SetPosition(pcbnew.VECTOR2I(mm(108.6), mm(61.4)))
    pro = os.path.splitext(OUT)[0] + ".kicad_pro"
    rules = open(pro, encoding="utf-8").read() if os.path.exists(pro) else None
    board.Save(OUT)
    if rules is not None:   # Save rewrites the project file with default rules; keep ours
        with open(pro, "w", encoding="utf-8") as f:
            f.write(rules)
    set_stackup(OUT)
    print("branches dressed:", branches, "->", OUT)


if __name__ == "__main__":
    main()
