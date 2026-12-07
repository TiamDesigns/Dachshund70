"""Dress the wired FR4 plate with artwork: the FR4 art variant of the switch plate.

Takes the plain plate (hardware/Dachshund70-Wired-Plate/, which gen_plate.py generates from the
mainboard) and adds, on the top side only:

- a gold pinstripe that follows the whole plate outline, round every gasket branch;
- a paw print where each branch's neck meets the plate, and a trail of gold dots along each arm
  up to the gasket sock;
- the Doghouse Boards logo (left of the spacebar switch) and the Tiam Designs logo (right of it).

"Gold" is exposed copper with ENIG: copper on F.Cu with a solder mask opening 0.05 mm inside it, the
same way the plate's switch accent rings are made. White text is silkscreen on the black mask. The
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
SRC = os.environ.get("FR4_SRC", os.path.join(HERE, "..", "Dachshund70-Wired-Plate", "Dachshund70-Wired-Plate.kicad_pcb"))
OUT = os.environ.get("FR4_OUT", os.path.join(HERE, "Dachshund70-Wired-Plate-FR4.kicad_pcb"))

# Plain plate geometry this relies on (mainboard mm): the plate's top and bottom edges, so the
# gasket branches are what sticks out past them, and the sock length.
PLATE_TOP = 39.0
PLATE_BOTTOM = 160.1
ARM_WIDTH = 2.8
PRONG_START = 24.0          # nub centre to the arm's end, where the sock starts

COPPER_EDGE_CLEARANCE = 0.4  # copper to any routed edge (same as the switch rings)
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
    (black mask showing through the silkscreen) and the slashes are gold traces."""
    k = size / 88.0

    def P(pts):
        return poly([(x0 + (x - 4) * k, y0 + (y - 4) * k) for x, y in pts])

    tile = [(18, 4), (78, 4), (92, 18), (92, 78)] + quad((92, 78), (92, 92), (78, 92)) + \
        [(18, 92), (4, 78), (4, 18)] + quad((4, 18), (4, 4), (18, 4))[:-1]
    t = [(18, 26), (46, 26), (46, 36), (37, 36), (37, 70), (27, 70), (27, 36), (18, 36)]
    s1 = [(48, 70), (56, 70), (66, 26), (58, 26)]
    s2 = [(60, 70), (68, 70), (78, 26), (70, 26)]
    return P(tile), P(t), union(P(s1), P(s2))


def doghouse(x0, y0, h):
    """A doghouse h mm tall, top-left at x0, y0, as (gold, cut): a gold house with a roof band
    and an arched door, a bone over the door cut back to the black mask."""
    s = h / 14.0
    X = lambda v: x0 + v * s  # noqa: E731
    Y = lambda v: y0 + v * s  # noqa: E731
    w = 15.0
    # Roof: a thick chevron with eaves overhanging the walls.
    roof = poly([(X(w / 2), Y(0)), (X(w), Y(6.2)), (X(w - 1.35), Y(7.3)), (X(w / 2), Y(2.35)),
                 (X(1.35), Y(7.3)), (X(0), Y(6.2))])
    # Walls: a gabled body under the roof with a 0.5-unit black gap to it.
    body = poly([(X(w / 2), Y(3.45)), (X(w - 2.1), Y(8.15)), (X(w - 2.1), Y(14)), (X(2.1), Y(14)),
                 (X(2.1), Y(8.15))])
    # Arched door.
    dw, dtop = 5.0, 8.3
    door_pts = [(X(w / 2 - dw / 2), Y(14.5)), (X(w / 2 - dw / 2), Y(dtop + dw / 2))]
    for i in range(1, 24):
        a = math.pi - math.pi * i / 24
        door_pts.append((X(w / 2 + dw / 2 * math.cos(a)), Y(dtop + dw / 2 - dw / 2 * math.sin(a))))
    door_pts += [(X(w / 2 + dw / 2), Y(dtop + dw / 2)), (X(w / 2 + dw / 2), Y(14.5))]
    door = poly(door_pts)
    # Bone nameplate between the roof and the door.
    by, bl, bt, br = 6.2, 2.0, 0.42, 0.5
    bone = union(poly([(X(w / 2 - bl), Y(by - bt)), (X(w / 2 + bl), Y(by - bt)),
                       (X(w / 2 + bl), Y(by + bt)), (X(w / 2 - bl), Y(by + bt))]),
                 *[circle(X(w / 2 + sx * bl), Y(by + sy * 0.42), br * s) for sx in (-1, 1) for sy in (-1, 1)])
    gold = union(roof, body)
    return gold, union(door, bone), (X(0), Y(0), X(w), Y(14))


def build(board):
    edges = [d for d in board.GetDrawings() if d.GetLayer() == pcbnew.Edge_Cuts]
    outer = max(edges, key=lambda d: d.GetBoundingBox().GetArea())
    outline = pcbnew.SHAPE_POLY_SET(outer.GetPolyShape())
    holes = pcbnew.SHAPE_POLY_SET()
    for d in edges:
        if d is not outer:
            holes.BooleanAdd(pcbnew.SHAPE_POLY_SET(d.GetPolyShape()))
    bb = outline.BBox()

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
        cx = (nb.GetLeft() + nb.GetRight()) / 2e6
        top = nb.GetBottom() <= mm(PLATE_TOP) + 10
        sgn = -1 if top else 1
        tip = nb.GetTop() / 1e6 if top else nb.GetBottom() / 1e6
        arm_mid = tip - sgn * ARM_WIDTH / 2
        paw_cy = tip - sgn * (STRIPE_GAP + STRIPE_WIDTH + 0.35 + PAW_HEIGHT / 2)
        gold.BooleanAdd(paw(cx, paw_cy, PAW_HEIGHT) if top else rot180(paw(0, 0, PAW_HEIGHT), cx, paw_cy))
        n = int((PRONG_START - DOT_SOCK_CLEAR - DOT_MAX / 2 - DOT_FROM) / DOT_PITCH) + 1
        for side in (-1, 1):
            for j in range(n):
                f = j / max(1, n - 1)
                d = DOT_MAX + (DOT_MIN - DOT_MAX) * f
                gold.BooleanAdd(circle(cx + side * (DOT_FROM + j * DOT_PITCH), arm_mid, d / 2, 24))
    gold.Simplify()

    k = LOGO_SCALE
    # Doghouse Boards, left of the spacebar switch.
    x0, y0, x1, y1 = DOGHOUSE_FIELD
    words = text_poly(board, "DOGHOUSE", 0, 0, 2.5 * k, FONT, spacing=0.32 * k)
    sub = text_poly(board, "BOARDS", 0, 0, 1.6 * k, FONT_LIGHT, spacing=0.62 * k)
    ih = 12.6 * k
    iw = ih * 15 / 14
    gap = 2.4 * k
    total = iw + gap + max(width_of(words), width_of(sub))
    lx = (x0 + x1) / 2 - total / 2
    cy = (y0 + y1) / 2
    hg, hc, _ = doghouse(lx, cy - ih / 2, ih)
    gold.BooleanAdd(hg)
    black.BooleanAdd(hc)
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
    clash = pcbnew.SHAPE_POLY_SET(gold)
    clash.BooleanIntersection(grown(existing, 0.25))
    if clash.OutlineCount():
        raise SystemExit("artwork copper runs into a switch ring")

    mask = grown(gold, -MASK_INSET)
    # Silkscreen only on mask: off the gold (and its 0.1 mm surround) and off the edges.
    white = minus(white, grown(gold, SILK_INSET), grown(holes, 0.3))
    white.BooleanIntersection(grown(outline, -0.3))
    white.Simplify()
    return gold, mask, white, branch_count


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
\t\t\t(layer "F.SilkS" (type "Top Silk Screen") (color "White"))
\t\t\t(layer "F.Paste" (type "Top Solder Paste"))
\t\t\t(layer "F.Mask" (type "Top Solder Mask") (color "Black") (thickness 0.01))
\t\t\t(layer "F.Cu" (type "copper") (thickness 0.035))
\t\t\t(layer "dielectric 1" (type "core") (thickness 1.51) (material "FR4") (epsilon_r 4.5) (loss_tangent 0.02))
\t\t\t(layer "B.Cu" (type "copper") (thickness 0.035))
\t\t\t(layer "B.Mask" (type "Bottom Solder Mask") (color "Black") (thickness 0.01))
\t\t\t(layer "B.Paste" (type "Bottom Solder Paste"))
\t\t\t(layer "B.SilkS" (type "Bottom Silk Screen") (color "White"))
\t\t\t(copper_finish "ENIG")
\t\t\t(dielectric_constraints no)
\t\t)
"""


def set_stackup(path):
    """Black matte mask, white silkscreen, ENIG: what the plate is ordered with (and what the
    3D render shows). pcbnew's Python can't build a stackup, so it goes into the saved file."""
    with open(path, encoding="utf-8") as f:
        s = f.read()
    if "(stackup" not in s:
        s = s.replace("\t(setup\n", "\t(setup\n" + STACKUP, 1)
    with open(path, "w", encoding="utf-8") as f:
        f.write(s)


def main():
    board = pcbnew.LoadBoard(SRC)
    gold, mask, white, branches = build(board)
    add_fill(board, gold, pcbnew.F_Cu)
    add_fill(board, mask, pcbnew.F_Mask)
    add_fill(board, white, pcbnew.F_SilkS)
    for d in list(board.GetDrawings()):
        # Tiam, 2026-12-07: no label on the back; keep only JLC's order-number marker.
        if d.GetLayer() == pcbnew.B_SilkS and isinstance(d, pcbnew.PCB_TEXT) and "plate rev" in d.GetText():
            board.Remove(d)
    board.Save(OUT)
    set_stackup(OUT)
    print("branches dressed:", branches, "->", OUT)


if __name__ == "__main__":
    main()
