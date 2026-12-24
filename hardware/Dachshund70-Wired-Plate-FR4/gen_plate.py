"""Generate the Dachshund70 FR4 switch plate from the mainboard PCB.

Run with KiCad's own Python (it ships the pcbnew module), from the repo root:

    "C:/Program Files/KiCad/10.0/bin/python.exe" hardware/Dachshund70-Plate/gen_plate.py

Everything is read from hardware/Dachshund70/Dachshund70.kicad_pcb, so rerun
this after moving a switch, stabilizer or the indicator LEDs.
The output overwrites Dachshund70-Plate.kicad_pcb; edit the parameters below,
not the generated board.
"""

import json
import math
import os

import pcbnew

HERE = os.path.dirname(os.path.abspath(__file__))
# PLATE_MAINBOARD / PLATE_OUT / PLATE_LED_REFS build the same plate for another mainboard (the wired one).
MAINBOARD = os.environ.get("PLATE_MAINBOARD", os.path.join(HERE, "..", "Dachshund70", "Dachshund70.kicad_pcb"))
OUT = os.environ.get("PLATE_OUT", os.path.join(HERE, "Dachshund70-Plate.kicad_pcb"))

# Plate stock. MX switches clip into 1.5 mm plates; 1.6 mm FR4 is the usual
# substitute and the top end of what the gasket socks take (1.2-1.6 mm).
THICKNESS = 1.6

# MX switch cutout: 14 x 14 mm. The router can't cut a sharp inside corner,
# so the corners get an explicit 0.5 mm radius.
SWITCH_CUTOUT = 14.0
CUTOUT_RADIUS = 0.5

# Stabilizer cutouts, for PCB-mount (screw-in) stabilizers of any brand.
# Cherry's plate-mount cutout is 6.65-6.75 x 12.3 mm, from 5.53 mm above the
# key centre to 6.77 mm below, plus a 3 x 1.2 mm notch at the bottom. Housings
# fill that almost exactly, and clones vary, so each side gets clearance:
# 0.125-0.175 mm on each long side, ~1 mm at the top (the wire end) and
# 0.23 mm below the notch, which the full width now covers. Plate-mount
# stabilizers no longer clip in. Each cutout is centred on the x of the
# footprint's Eco1.User rectangle (11.938 mm out for a 2u stabilizer).
STAB_CUTOUT_WIDTH = 7.0
STAB_CUTOUT_TOP = 6.5     # above the key centre
STAB_CUTOUT_BOTTOM = 8.2  # below the key centre

# Exposed-copper accent ring around every switch and stabilizer cutout (top
# side only), following the cutout 0.45 mm out so the router never touches
# copper. A stabilizer cutout is only 1.44 mm from its switch cutout, too close
# for two separate rings, so the copper fills that web and one ring outlines
# the switch and both stabilizers together.
ACCENT_GAP = 0.45
ACCENT_WIDTH = 0.7
COPPER_EDGE_CLEARANCE = 0.4
# The solder mask opening sits 0.05 mm inside the copper, so the mask edge,
# not the etched copper edge, draws the accent.
MASK_INSET = 0.05
MIN_ACCENT_AREA = 2.0  # mm²

# Gasket nubs for silicone socks (6.5 mm deep, 2.8 mm wide pocket, 8 x 5 x 5 mm
# outside). Six branched nubs: three on the top edge, three on the bottom, none
# on the ends. Each nub leaves the plate edge as one short neck, then splits into
# two arms that run back along the plate edge in opposite directions (a T). A slot
# SLOT wide separates each arm from the plate edge, so the arm is a cantilever
# spring held only by the neck and the material flexes. Each arm's free end carries
# one prong (the 2.8 x 6.5 mm tab the sock slides over): twelve gaskets on six nubs.
# A branches file with an "arms" list (the FR4 plate, v14 on) replaces the nubs with separate arms.
# The prongs continue the arms along the plate edge (parallel to it, not pointing
# outward), so a sock lies along the edge and the nub reaches only ~5 mm past the plate
# edge, which is what fits the case's bezel. The sock's open end sits against the arm's end.
# Everything stays outside the plate outline, so no switch cutout is touched.
NECK_WIDTH = 24.0       # Tiam, 2026-11-10: a 24 mm neck joins the arms to the plate
SLOT = 2.0               # between the plate edge and the arm (the sock, 5 wide, centred on the arm, then clears the plate edge)
ARM_WIDTH = 2.8          # in plane; the arm bends in this direction. Same as TAB_WIDTH, so arm and prong are one uniform 2.8 branch
ARM_LENGTH = 12.0        # from the neck's side face to the arm's free end
TAB_WIDTH = 2.8          # one prong
TAB_LENGTH = 6.5
SOCK_LENGTH = 8.0
SOCK_WIDTH = 5.0
# Nub centres, in mm from the middle of the plate (x = 0 is the USB-C connector
# on the top, back edge). Front: even thirds, symmetric. Back: the plate's top
# edge ends at the encoder notch (x = +127.75 here) and the USB-C sits at x = 0,
# so the three nubs are spread evenly over the edge that is left (the centre
# one 15 mm left of the connector) instead.
FRONT_NUBS = (-114.0, 0.0, 124.0)   # rev 3: outer nubs pushed toward the corners (left: up to the front-left case screw)
BACK_NUBS = (-114.0, -15.0, 92.0)   # back right: up to the encoder notch; centre stays clear of the USB-C
# Case rev 3 (Tiam, 2026-11-16: the plate flexed at the ends): one more branched nub
# on the left edge, centred on it, the same T as the others. The right edge only has
# plate in front of the sidebar notch (about 18 mm, beside the right arrow), so it
# gets a one-sided nub instead: a RIGHT_NECK-wide neck by the front corner and one
# RIGHT_ARM-long arm running back along the edge to a single prong and sock.
LEFT_NUBS = ()              # rev 3 (Tiam, 2026-11-16): end nubs dropped again; the outer nubs moved out instead
RIGHT_NUB = False
RIGHT_NECK = 5.0
RIGHT_NECK_FROM_FRONT = 1.0  # from the front edge's corner arc to the neck
RIGHT_ARM = 3.0              # from the neck's side face to the arm's free end (the prong starts there)
# A prong continues its arm past the arm's end, along the plate edge, centred on the arm's width.
PRONG_START = NECK_WIDTH / 2 + ARM_LENGTH      # from the nub centre: the arm's end, where the prong and the sock start
# Distance from the plate edge to the arms' outer face, where the prongs start.
ARM_OUTER = SLOT + ARM_WIDTH

# Reliefs for the encoder module's two M2 screws: the case's encoder cover has a
# Ø3.6 boss round each of the module's holes (mainboard mm) that reaches 0.575 mm
# past the notch's left edge, so each relief is Ø3.9 on the hole (0.15 mm clear),
# open to the edge where the circle would leave a sliver.
POST_RELIEFS = ((309.66, 41.24), (309.66, 57.84))   # case rev 3 v22: module screws moved with the knob (M x 131.41)
POST_RELIEF_D = 3.9

# The plate's own outside corners. Case rev 3: R1.5, concentric with the case lip's R1.0
# inner corner (the lip overlaps the plate edge 0.53 mm), so no gap shows at the corners
# from above (Tiam, 2026-11-19: R5.5 showed a gap; the top shell's corners were cut back
# to clear R1.5 instead). The mainboard keeps its R5 corners.
PLATE_CORNER_RADIUS = 1.5

# PLATE_BRANCHES names a JSON file that overrides the gasket branches and adds flex-cut slots (the FR4 art
# plate's simulated layout, hardware/Dachshund70-Wired-Plate-FR4/branches.json):
#   "back_x" / "front_x": nub centres (mainboard mm) on the top / bottom edge, replacing BACK_NUBS / FRONT_NUBS;
#   "back_arms" / "front_arms": [left, right] arm length (neck side face to the prong) for each nub;
#   or "arms" (v14): every arm on its own, {"edge": "back"/"front", "neck": [x0, x1], "side": -1 left / 1 right,
#   "length": neck side face to the prong}; necks that touch become one;
#   "arm_slot": plate edge to arm, replacing SLOT; "sock_notch": how far the plate edge is cut back beside each sock,
#   0.5 mm longer than the sock at both ends;
#   "slots": [x0, y, x1] centrelines of SLOT_WIDTH-wide slots with round ends (flex cuts).
BRANCHES = json.load(open(os.environ["PLATE_BRANCHES"])) if os.environ.get("PLATE_BRANCHES") else None
SLOT_WIDTH = 1.0
if BRANCHES:
    # The FR4 art plate brings its gold rings closer to the cutouts (Tiam: no visible gap); JLC's minimum is 0.2.
    ACCENT_GAP = BRANCHES.get("accent_gap", ACCENT_GAP)
    COPPER_EDGE_CLEARANCE = BRANCHES.get("copper_edge_clearance", COPPER_EDGE_CLEARANCE)
    SLOT = BRANCHES.get("arm_slot", SLOT)
    ARM_OUTER = SLOT + ARM_WIDTH
SOCK_NOTCH = (BRANCHES or {}).get("sock_notch", 0.0)
SOCK_NOTCH_END = 0.5
SLOT_MIN_WEB = 2.0   # slot to plate edge

# Every inside corner of the outline gets at least this radius (tab roots).
# Under half the arm slot, or the rounding would close the slot.
OUTLINE_INSIDE_RADIUS = min(0.5, SLOT / 2 - 0.02)
# Every outside corner gets at least this radius (tab tips, notch ends). Rounding is a morphological opening,
# so anything thinner than twice this vanishes: it must stay under half the arm width (ARM_WIDTH 2.8).
OUTLINE_OUTSIDE_RADIUS = 0.7

# Encoder notch: the plate stops short of the roller. The encoder is on its own
# module board since mainboard Rev 1.1, so the mainboard has no encoder to
# measure; ENCODER_BOX is the courtyard (x0, y0, x1, y1, in mainboard mm) the
# old on-board encoder had, which fixed the notch's bottom edge. Its left edge
# (the Delete cutout's right edge is at x 303.25) leaves a 2.0 mm web next to the
# Delete cutout (1.45 mm at the two post reliefs) and leaves the whole shaft and
# a wheel on it clear; the module's own board, below the plate, runs under the web.
ENCODER_BOX = (308.105, 41.33, 328.595, 55.7)
NOTCH_LEFT = 306.325       # plate v10 (case rev 3 v10): 0.4 left of the v22 value, clear of the real screen module; M x 128.075, still 0.1 under the bezel edge (127.975), so no gap shows from above
NOTCH_BELOW_COURTYARD = 1.3
NOTCH_RADIUS = 2.0
# The notch runs on forward, from NOTCH_LEFT to the right-hand edge, down to
# SIDEBAR_WEB above the right arrow's cutout: the whole sidebar beside the screen
# and the indicator LEDs has no plate (Tiam, 2026-11-12: that piece had no job
# once the LEDs moved past the plate's edge). That keeps the encoder cover's front
# ear, its screw and boss clear of the floating plate, and leaves room for the
# Sharp panel's tail, which loops down through here into the mainboard's J4
# (KiCad x 312-316, y 106-115) beside the panel's 5 V boost.
SIDEBAR_WEB = 2.0           # plate left above the right arrow's switch cutout
# Case rev 3 v22: the plate's edges follow the bezel openings with a 0.5 mm overlap, no more: the sidebar
# notch's bottom edge sits 0.5 under the lane above the right arrow (bezel edge M y -39.97), and in the
# bottom row the plate stops 0.5 past the right arrow's opening (M x 147.025). None = old rule.
SIDEBAR_BOTTOM = 139.02
BOTTOM_ROW_RIGHT = 325.775

# Light windows over the reverse-mount indicator LEDs.
# From mainboard rev 1.3 the other five (layer, battery) are on the screen board, over the sidebar notch.
LED_REFS = tuple(r for r in os.environ.get("PLATE_LED_REFS", "D2").split(",") if r)
LED_WINDOW = 4.0
# The mainboard outline's right edge (KiCad mm), not counting its LED tab.
MAIN_RIGHT_EDGE = 337.5

MAX_ERROR = pcbnew.FromMM(0.002)
ROUND = pcbnew.CORNER_STRATEGY_ROUND_ALL_CORNERS


def mm(v):
    return pcbnew.FromMM(v)


def rect(x0, y0, x1, y1):
    p = pcbnew.SHAPE_POLY_SET()
    p.NewOutline()
    for x, y in ((x0, y0), (x1, y0), (x1, y1), (x0, y1)):
        p.Append(mm(x), mm(y))
    return p


def rounded_rect(x0, y0, x1, y1, r):
    """Axis-aligned rectangle with all four corners rounded to radius r."""
    p = rect(x0 + r, y0 + r, x1 - r, y1 - r)
    p.Inflate(mm(r), ROUND, MAX_ERROR)
    return p


def union(polys):
    out = pcbnew.SHAPE_POLY_SET()
    for p in polys:
        out.BooleanAdd(p)
    out.Simplify()
    return out


def round_inside_corners(p, r):
    """Morphological closing: concave corners get radius r."""
    p.Inflate(mm(r), ROUND, MAX_ERROR)
    p.Inflate(-mm(r), ROUND, MAX_ERROR)


def round_outside_corners(p, r):
    """Morphological opening: convex corners get radius r."""
    p.Inflate(-mm(r), ROUND, MAX_ERROR)
    p.Inflate(mm(r), ROUND, MAX_ERROR)


def bbox_mm(box):
    return (pcbnew.ToMM(box.GetX()), pcbnew.ToMM(box.GetY()),
            pcbnew.ToMM(box.GetRight()), pcbnew.ToMM(box.GetBottom()))


def read_mainboard():
    board = pcbnew.LoadBoard(MAINBOARD)

    x0, y0, x1, y1 = bbox_mm(board.GetBoardEdgesBoundingBox())
    # The plate's right edge is fixed by the case, not by the mainboard: rev 1.2 ran the board on
    # to x 349.3, and rev 1.3 stops it at x 326 (the keys' edge plus the electronics column).
    x1 = MAIN_RIGHT_EDGE + 0.025
    # Only the arcs in the outline's four corners count: the mainboard also has
    # an inner cut-out (the encoder cable slot) whose ends are arcs of their own.
    def in_corner(d):
        cx, cy = pcbnew.ToMM(d.GetCenter().x), pcbnew.ToMM(d.GetCenter().y)
        return min(abs(cx - x0), abs(cx - x1)) < 8 and min(abs(cy - y0), abs(cy - y1)) < 8
    radii = {round(pcbnew.ToMM(d.GetRadius()), 3) for d in board.GetDrawings()
             if d.GetLayer() == pcbnew.Edge_Cuts and d.GetShape() == pcbnew.SHAPE_T_ARC and in_corner(d)}
    if not radii:
        raise SystemExit("no corner arcs found on the mainboard outline")
    # rev 1.2 mixes R5 and R6 corners; only the largest is reported
    radii = {max(radii)}
    # The bounding box includes the line width; the outline itself is 0.025 mm in.
    edge = (round(x0 + 0.025, 3), round(y0 + 0.025, 3), round(x1 - 0.025, 3), round(y1 - 0.025, 3))

    switches, stabs = [], []
    for fp in board.GetFootprints():
        ref = fp.GetReference()
        if ref.startswith("SW"):
            # Every MX footprint has the 4 mm centre-post hole at the key centre.
            # The stock plate-mount footprints have their origin on pin 1.
            posts = [p for p in fp.Pads() if abs(pcbnew.ToMM(p.GetDrillSize().x) - 4.0) < 0.01]
            if posts:
                c = posts[0].GetPosition()
                switches.append((ref, pcbnew.ToMM(c.x), pcbnew.ToMM(c.y)))
        elif ref.startswith("ST"):
            if fp.GetOrientationDegrees() % 360:
                raise SystemExit(f"{ref}: rotated stabilizers aren't handled")
            # The perigoso stabilizer footprints carry their Cherry plate
            # cutouts on Eco1.User: one rectangle each side of the key centre.
            # Only their x centres are used; the size comes from STAB_CUTOUT_*.
            cx = pcbnew.ToMM(fp.GetPosition().x)
            cy = pcbnew.ToMM(fp.GetPosition().y)
            sides = {}
            for g in fp.GraphicalItems():
                if g.GetLayer() != pcbnew.Eco1_User:
                    continue
                for pt in (g.GetStart(), g.GetEnd()):
                    x, y = pcbnew.ToMM(pt.x), pcbnew.ToMM(pt.y)
                    b = sides.setdefault(x < cx, [x, y, x, y])
                    b[0], b[1] = min(b[0], x), min(b[1], y)
                    b[2], b[3] = max(b[2], x), max(b[3], y)
            if len(sides) != 2:
                raise SystemExit(f"{ref}: no Eco1.User plate cutouts found")
            w = STAB_CUTOUT_WIDTH / 2
            for b in sides.values():
                sx = (b[0] + b[2]) / 2
                stabs.append((ref, sx - w, cy - STAB_CUTOUT_TOP, sx + w, cy + STAB_CUTOUT_BOTTOM))

    def courtyard(ref):
        fp = board.FindFootprintByReference(ref)
        layer = pcbnew.B_CrtYd if fp.IsFlipped() else pcbnew.F_CrtYd
        return bbox_mm(fp.GetCourtyard(layer).BBox())

    def position(ref):
        p = board.FindFootprintByReference(ref).GetPosition()
        return pcbnew.ToMM(p.x), pcbnew.ToMM(p.y)

    return {
        "edge": edge,
        "corner_radius": radii.pop(),
        "switches": sorted(switches),
        "stabs": sorted(stabs),
        "encoder": ENCODER_BOX,
        "leds": [(ref, *position(ref)) for ref in LED_REFS],
    }


def build(mb):
    x0, y0, x1, y1 = mb["edge"]
    half = SWITCH_CUTOUT / 2

    # --- cutouts -----------------------------------------------------------
    key_holes = [rect(x - half, y - half, x + half, y + half) for _, x, y in mb["switches"]]
    key_holes += [rect(*b) for _, *b in mb["stabs"]]
    key_holes = union(key_holes)
    round_outside_corners(key_holes, CUTOUT_RADIUS)

    holes = [key_holes]
    slots = []
    for sx0, sy, sx1 in (BRANCHES or {}).get("slots", []):
        slot = rect(sx0, sy - 0.001, sx1, sy + 0.001)
        slot.Inflate(mm(SLOT_WIDTH / 2), ROUND, MAX_ERROR)
        holes.append(slot)
        slots.append(((sx0, sy, sx1), slot))

    def in_switch_cutout(x, y):
        return any(abs(x - sx) < half and abs(y - sy) < half for _, sx, sy in mb["switches"])

    w = LED_WINDOW / 2
    led_windows, led_notches = [], []
    for ref, x, y in mb["leds"]:
        if in_switch_cutout(x, y):
            continue  # under a key: the switch cutout already lets the light through
        if x + w > x1 - 1.0:
            # at or past the plate's right edge: a notch in the edge instead of a window
            led_notches.append(rect(x - w, y - w, x1 + 10, y + w))
        else:
            holes.append(rect(x - w, y - w, x + w, y + w))
        led_windows.append(ref)

    # Overlapping layouts (the split and 6.25u spacebars) merge into one hole.
    holes = union(holes)
    round_outside_corners(holes, CUTOUT_RADIUS)

    # --- outline -----------------------------------------------------------
    outline = rounded_rect(x0, y0, x1, y1, PLATE_CORNER_RADIUS)

    cx = (x0 + x1) / 2
    # Arms: the top edge is y0 (the keyboard's back), the bottom edge y1 (its front). One entry per arm:
    # (on the top edge, neck x0, neck x1, side, length from the neck's side face to the prong).
    if BRANCHES and "arms" in BRANCHES:
        arms = [(a["edge"] == "back", *a["neck"], a["side"], a["length"]) for a in BRANCHES["arms"]]
    else:
        top = BRANCHES["back_x"] if BRANCHES else [cx + f for f in BACK_NUBS]
        bottom = BRANCHES["front_x"] if BRANCHES else [cx + f for f in FRONT_NUBS]
        top_arms = BRANCHES["back_arms"] if BRANCHES else [[ARM_LENGTH, ARM_LENGTH]] * len(top)
        bottom_arms = BRANCHES["front_arms"] if BRANCHES else [[ARM_LENGTH, ARM_LENGTH]] * len(bottom)
        arms = [(is_top, *sorted((n, n + s * NECK_WIDTH / 2)), s, lengths[0 if s < 0 else 1])
                for is_top, nubs, per in ((True, top, top_arms), (False, bottom, bottom_arms))
                for n, lengths in zip(nubs, per) for s in (-1, 1)]

    reach = PRONG_START
    arm_mid = SLOT + ARM_WIDTH / 2                  # the arm's (and the prong's) centre line, past the plate edge
    tabs, notches, socks = [], [], []
    for is_top, n0, n1, s, length in arms:
        out = -1 if is_top else 1
        edge = y0 if is_top else y1
        root = n0 if s < 0 else n1                  # the neck face the arm leaves from
        start = root + s * length                   # the arm's end, where the prong and the sock start

        def band(xa, xb, d0, d1):                   # a rectangle between two distances past the plate edge
            return rect(min(xa, xb), min(edge + out * d0, edge + out * d1), max(xa, xb), max(edge + out * d0, edge + out * d1))

        # Overlaps of 0.5-1 mm between the pieces keep the union free of seams.
        tabs.append(band(n0, n1, -1, ARM_OUTER))                                                         # neck
        tabs.append(band(root - s * 0.5, start, SLOT, ARM_OUTER))                                        # arm
        tabs.append(band(start - s * 0.5, start + s * (TAB_LENGTH + 0.5), arm_mid - TAB_WIDTH / 2, arm_mid + TAB_WIDTH / 2))   # prong
        socks.append((start, start + s * SOCK_LENGTH, edge + out * arm_mid))   # x start, x end, y centre
        if SOCK_NOTCH:
            notches.append(band(start - s * SOCK_NOTCH_END, start + s * (SOCK_LENGTH + SOCK_NOTCH_END), -SOCK_NOTCH, SLOT / 2))
    # Left edge (x0): the same T, turned to run along y.
    cy = (y0 + y1) / 2
    left_nubs = [cy + f for f in LEFT_NUBS]
    left_prongs = [n + s * (PRONG_START + TAB_LENGTH / 2) for n in left_nubs for s in (-1, 1)]
    for n in left_nubs:
        tabs.append(rect(x0 - ARM_OUTER, n - NECK_WIDTH / 2, x0 + 1, n + NECK_WIDTH / 2))
        tabs.append(rect(x0 - ARM_OUTER, n - reach, x0 - SLOT, n + reach))
    for ty in left_prongs:
        tabs.append(rect(x0 - arm_mid - TAB_WIDTH / 2, ty - TAB_LENGTH / 2 - 0.5, x0 - arm_mid + TAB_WIDTH / 2, ty + TAB_LENGTH / 2 + 0.5))
    # Right edge (x1), in front of the sidebar notch: neck by the front corner, one arm back to one prong.
    neck_front = y1 - PLATE_CORNER_RADIUS - RIGHT_NECK_FROM_FRONT
    neck_back = neck_front - RIGHT_NECK
    arm_end = neck_back - RIGHT_ARM
    right_prong = arm_end - TAB_LENGTH / 2
    if RIGHT_NUB:
        tabs.append(rect(x1 - 1, neck_back, x1 + ARM_OUTER, neck_front))
        tabs.append(rect(x1 + SLOT, arm_end, x1 + ARM_OUTER, neck_front))
        tabs.append(rect(x1 + arm_mid - TAB_WIDTH / 2, right_prong - TAB_LENGTH / 2, x1 + arm_mid + TAB_WIDTH / 2, arm_end + 0.5))
    if notches:
        outline.BooleanSubtract(union(notches))
    outline = union([outline] + tabs)

    ex0, ey0, ex1, ey1 = mb["encoder"]
    notch_bottom = round(ey1 + NOTCH_BELOW_COURTYARD, 2)
    if not NOTCH_LEFT < ex0:
        raise SystemExit("encoder courtyard is left of the notch")
    # The right arrow is the rightmost switch; the sidebar notch stops SIDEBAR_WEB above it.
    _, ax, ay = max(mb["switches"], key=lambda s: s[1])
    if ax - half < NOTCH_LEFT:
        raise SystemExit("the right arrow's cutout starts left of the notch")
    sidebar_bottom = round(ay - half - SIDEBAR_WEB, 2) if SIDEBAR_BOTTOM is None else SIDEBAR_BOTTOM
    if sidebar_bottom > ay - half - 1.0:
        raise SystemExit("the sidebar notch comes too close to the right arrow's cutout")
    # Oversize the notch past the outline so only its inside corner is real.
    notch = union([rect(NOTCH_LEFT, y0 - 10, x1 + 10, notch_bottom),
                   rect(NOTCH_LEFT, y0 - 10, x1 + 10, sidebar_bottom)])
    round_outside_corners(notch, NOTCH_RADIUS)
    outline.BooleanSubtract(notch)
    if BOTTOM_ROW_RIGHT is not None:
        if BOTTOM_ROW_RIGHT < ax + half + 1.0:
            raise SystemExit("the plate's right edge comes too close to the right arrow's cutout")
        # Stops in the slot between the plate edge and the front nubs' arms, so the arms and prongs stay.
        outline.BooleanSubtract(rect(BOTTOM_ROW_RIGHT, y0 - 10, x1 + 10, y1 + SLOT / 2))
    for n in led_notches:
        outline.BooleanSubtract(n)
    # Relief round each of the encoder module's posts; the one by the top edge is
    # a slot open to that edge (a circle there would leave a 0.1 mm sliver).
    for k, (rx, ry) in enumerate(POST_RELIEFS):
        c = rect(rx - 0.05, ry - 0.05, rx + 0.05, ry + 0.05)
        c.Inflate(mm(POST_RELIEF_D / 2 - 0.05), ROUND, MAX_ERROR)
        outline.BooleanSubtract(c)
        if ry - POST_RELIEF_D / 2 - y0 < 0.5:
            outline.BooleanSubtract(rect(rx - POST_RELIEF_D / 2, y0 - 1, rx + POST_RELIEF_D / 2, ry))
    outline.Simplify()

    round_inside_corners(outline, OUTLINE_INSIDE_RADIUS)
    round_outside_corners(outline, OUTLINE_OUTSIDE_RADIUS)
    # A flex-cut slot must leave a web of at least SLOT_MIN_WEB to the plate's edge (thinner breaks in routing).
    for xyx, slot in slots:
        reach = pcbnew.SHAPE_POLY_SET(slot)
        reach.Inflate(mm(SLOT_MIN_WEB), ROUND, MAX_ERROR)
        reach.BooleanSubtract(outline)
        if reach.OutlineCount():
            raise SystemExit(f"flex-cut slot {xyx} is closer than {SLOT_MIN_WEB} mm to the plate edge")

    plate = pcbnew.SHAPE_POLY_SET(outline)
    plate.BooleanSubtract(holes)
    plate.Simplify()

    # --- copper accents ----------------------------------------------------
    copper = pcbnew.SHAPE_POLY_SET(key_holes)
    copper.Inflate(mm(ACCENT_GAP + ACCENT_WIDTH), ROUND, MAX_ERROR)
    inner = pcbnew.SHAPE_POLY_SET(key_holes)
    inner.Inflate(mm(ACCENT_GAP), ROUND, MAX_ERROR)
    copper.BooleanSubtract(inner)
    # Keep copper clear of every routed edge, including the merged spacebar holes.
    # The extra 0.01 mm covers the arc-to-polygon error, so DRC sees >= 0.4 mm.
    keepout = pcbnew.SHAPE_POLY_SET(holes)
    keepout.Inflate(mm(COPPER_EDGE_CLEARANCE + 0.01), ROUND, MAX_ERROR)
    copper.BooleanSubtract(keepout)
    inside = pcbnew.SHAPE_POLY_SET(outline)
    inside.Inflate(-mm(COPPER_EDGE_CLEARANCE + 0.01), ROUND, MAX_ERROR)
    copper.BooleanIntersection(inside)
    copper.Simplify()
    # Clipping the overlapping spacebar rings leaves a few slivers that would
    # peel off; drop any copper island smaller than MIN_ACCENT_AREA.
    kept = pcbnew.SHAPE_POLY_SET()
    for i in range(copper.OutlineCount()):
        if abs(copper.Outline(i).Area()) < mm(1) * mm(1) * MIN_ACCENT_AREA:
            continue
        n = kept.AddOutline(copper.Outline(i))
        for j in range(copper.HoleCount(i)):
            kept.AddHole(copper.Hole(i, j), n)
    copper = kept

    mask = pcbnew.SHAPE_POLY_SET(copper)
    mask.Inflate(-mm(MASK_INSET), ROUND, MAX_ERROR)
    mask.Simplify()

    # (y start, y end, x centre) for the socks on the end edges
    end_socks = []
    for n in left_nubs:
        for s in (-1, 1):
            end_socks.append((n + s * PRONG_START, n + s * (PRONG_START + SOCK_LENGTH), x0 - arm_mid))
    if RIGHT_NUB:
        end_socks.append((arm_end, arm_end - SOCK_LENGTH, x1 + arm_mid))
    if RIGHT_NUB and arm_end - SOCK_LENGTH < sidebar_bottom - 0.01:
        raise SystemExit("the right-hand sock reaches past the sidebar notch")

    return {
        "end_socks": end_socks, "left_nubs": left_nubs, "left_prongs": left_prongs, "right_prong": right_prong,
        "right_neck": (neck_back, neck_front),
        "plate": plate, "copper": copper, "mask": mask, "socks": socks, "arms": arms,
        "notch_bottom": notch_bottom, "sidebar_bottom": sidebar_bottom, "led_windows": led_windows,
    }


def add_contour(board, chain, layer, width=0.05):
    pts = [chain.CPoint(i) for i in range(chain.PointCount())]
    s = pcbnew.PCB_SHAPE(board, pcbnew.SHAPE_T_POLY)
    s.SetPolyPoints([pcbnew.VECTOR2I(p.x, p.y) for p in pts])
    s.SetLayer(layer)
    s.SetWidth(mm(width))
    s.SetFilled(False)
    board.Add(s)


def add_fill(board, poly, layer):
    poly = pcbnew.SHAPE_POLY_SET(poly)
    poly.Fracture()
    for i in range(poly.OutlineCount()):
        s = pcbnew.PCB_SHAPE(board, pcbnew.SHAPE_T_POLY)
        one = pcbnew.SHAPE_POLY_SET()
        one.AddOutline(poly.Outline(i))
        s.SetPolyShape(one)
        s.SetLayer(layer)
        s.SetWidth(0)
        s.SetFilled(True)
        board.Add(s)


def add_text(board, text, x, y, layer, size=1.2, mirror=False):
    t = pcbnew.PCB_TEXT(board)
    t.SetText(text)
    t.SetPosition(pcbnew.VECTOR2I(mm(x), mm(y)))
    t.SetLayer(layer)
    t.SetTextSize(pcbnew.VECTOR2I(mm(size), mm(size)))
    t.SetTextThickness(mm(size * 0.15))
    t.SetMirrored(mirror)
    board.Add(t)


def write(mb, geo):
    board = pcbnew.CreateEmptyBoard()
    ds = board.GetDesignSettings()
    ds.SetBoardThickness(mm(THICKNESS))
    ds.m_CopperEdgeClearance = mm(COPPER_EDGE_CLEARANCE)

    tb = board.GetTitleBlock()
    tb.SetTitle("Dachshund70 plate")
    tb.SetRevision("A")
    tb.SetCompany("Dachshund70")
    tb.SetComment(0, f"FR4 {THICKNESS} mm, 2 layers (B.Cu empty), exposed-copper accents on F.Cu")
    tb.SetComment(1, "Generated by gen_plate.py from the mainboard; don't edit by hand")

    plate = geo["plate"]
    for i in range(plate.OutlineCount()):
        add_contour(board, plate.Outline(i), pcbnew.Edge_Cuts)
        for j in range(plate.HoleCount(i)):
            add_contour(board, plate.Hole(i, j), pcbnew.Edge_Cuts)

    add_fill(board, geo["copper"], pcbnew.F_Cu)
    add_fill(board, geo["mask"], pcbnew.F_Mask)

    # Sock outlines on Cmts.User, for designing the case pockets.
    # Keep each rectangle in a variable: Outline() returns a view into it, and a temporary
    # SHAPE_POLY_SET can be freed before add_contour reads it (garbage points in the output).
    for xa, xb, yc in geo["socks"]:
        sock = rect(min(xa, xb), yc - SOCK_WIDTH / 2, max(xa, xb), yc + SOCK_WIDTH / 2)
        add_contour(board, sock.Outline(0), pcbnew.Cmts_User, 0.1)
    for ya, yb, xc in geo["end_socks"]:
        sock = rect(xc - SOCK_WIDTH / 2, min(ya, yb), xc + SOCK_WIDTH / 2, max(ya, yb))
        add_contour(board, sock.Outline(0), pcbnew.Cmts_User, 0.1)

    # Bottom-side text faces the PCB, so it's never seen. "JLCJLCJLCJLC" tells
    # JLCPCB where to print its order number instead of somewhere on the top.
    x0, y0, x1, _ = mb["edge"]
    add_text(board, "Dachshund70 plate rev A  FR4 1.6 mm", 90.0, 61.4, pcbnew.B_SilkS, mirror=True)
    add_text(board, "JLCJLCJLCJLC", 160.0, 61.4, pcbnew.B_SilkS, mirror=True)

    pcbnew.SaveBoard(OUT, board)


def main():
    mb = read_mainboard()
    geo = build(mb)
    write(mb, geo)
    x0, y0, x1, y1 = mb["edge"]
    print(f"plate outline {x1 - x0:.2f} x {y1 - y0:.2f} mm, corner radius {PLATE_CORNER_RADIUS} mm "
          f"(mainboard {mb['corner_radius']} mm)")
    print(f"{len(mb['switches'])} switch cutouts, {len(mb['stabs'])} stabilizer cutouts, "
          f"LED windows over {', '.join(geo['led_windows'])}")
    for (is_top, n0, n1, _, length), (xa, xb, yc) in zip(geo["arms"], geo["socks"]):
        print(f"{'top' if is_top else 'bottom'} arm: neck x {n0:.2f}..{n1:.2f}, length {length:g}, "
              f"sock x {min(xa, xb):.2f}..{max(xa, xb):.2f}, y {yc:.2f}")
    print("nub, left edge (x = %s): y = " % x0 + ", ".join(f"{y:.2f}" for y in geo["left_nubs"])
          + "; prongs y = " + ", ".join(f"{y:.2f}" for y in geo["left_prongs"]))
    print("nub, right edge (x = %s): neck y %.2f..%.2f, prong centre y %.2f" % (x1, *geo["right_neck"], geo["right_prong"]))
    print("end socks (y from, y to, x centre): " + "; ".join("%.2f %.2f %.2f" % s for s in geo["end_socks"]))
    print(f"encoder notch: x >= {NOTCH_LEFT}, y <= {geo['notch_bottom']} (sidebar: y <= {geo['sidebar_bottom']})")
    print(f"wrote {os.path.relpath(OUT)}")


if __name__ == "__main__":
    main()
