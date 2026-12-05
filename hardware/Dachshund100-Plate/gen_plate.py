"""Generate the Dachshund100 polycarbonate switch plate (outline, cutouts, gasket branches).

Run with KiCad's Python from the repo root (Docker: kicad/kicad:10.0):
    python hardware/Dachshund100-Plate/gen_plate.py
Reads the key layout from hardware/Dachshund100/tools/layout.py and writes Dachshund100-Plate.kicad_pcb
(Edge.Cuts = the plate; Cmts.User = the socks). DXF and STEP are exported from that with kicad-cli.

Gasket mount: 20 silicone socks on 10 T-shaped nubs. Each nub leaves the plate edge as a short neck and splits
into two arms that run along the edge, a slot away from it; each arm ends in a prong the sock slides over.
A branch (arm + prong) is 12 mm. Nub positions come from flex_model.py: four on the back edge, four on the
front edge, evenly spaced with the outer socks about 20 mm from the corners, and one centred on each end.
That layout keeps every key's deflection within 1.75x of the stiffest key (5 + 5 on the long edges only: 3.6x).
"""
import math, os, sys
import pcbnew
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'Dachshund100', 'tools'))
from layout import keys, BOARD
OUT = os.environ.get('PLATE_OUT', os.path.join(HERE, 'Dachshund100-Plate.kicad_pcb'))

THICKNESS = 1.5            # polycarbonate; MX switches clip into 1.5 mm
SWITCH_CUTOUT, CUTOUT_RADIUS = 14.0, 0.5
STAB_CUTOUT_WIDTH, STAB_CUTOUT_TOP, STAB_CUTOUT_BOTTOM = 7.0, 6.5, 8.2   # as the Dachshund70 plates
STAB_X = {'Stabilizer_Cherry_MX_2.00u': 11.938, 'Stabilizer_Cherry_MX_6.25u': 50.0}
PLATE_CORNER_RADIUS = 1.5

# Gasket nubs
NECK_WIDTH = 6.0           # along the plate edge
SLOT = 2.0                 # plate edge to arm; its closed end is a full R1.0 round (no sharp root)
ARM_WIDTH = 4.5            # arm, in plane; wider than the prong to keep the root stress down
ARM_LENGTH = 5.5           # neck side face to the prong
TAB_WIDTH, TAB_LENGTH = 2.8, 6.5   # the prong the sock (2.8 x 6.5 mm pocket) slides over
BRANCH = ARM_LENGTH + TAB_LENGTH   # 12.0
SOCK_LENGTH, SOCK_WIDTH = 8.0, 5.0
SHOULDER_RADIUS = 0.8      # arm-to-prong step
OUTLINE_INSIDE_RADIUS = 0.5    # prong shoulders and the neck's root on the plate edge
OUTLINE_OUTSIDE_RADIUS = 0.6
CORNER_INSET = 20.0        # outer socks' far ends this far from the plate's corners
END_NUBS = True

MAX_ERROR = pcbnew.FromMM(0.002)
ROUND = pcbnew.CORNER_STRATEGY_ROUND_ALL_CORNERS
mm = pcbnew.FromMM

def rect(x0, y0, x1, y1):
    p = pcbnew.SHAPE_POLY_SET(); p.NewOutline()
    for x, y in ((x0, y0), (x1, y0), (x1, y1), (x0, y1)): p.Append(mm(x), mm(y))
    return p
def union(polys):
    out = pcbnew.SHAPE_POLY_SET()
    for p in polys: out.BooleanAdd(p)
    out.Simplify(); return out
def rounded_rect(x0, y0, x1, y1, r):
    p = rect(x0 + r, y0 + r, x1 - r, y1 - r); p.Inflate(mm(r), ROUND, MAX_ERROR); return p
def close(p, r): p.Inflate(mm(r), ROUND, MAX_ERROR); p.Inflate(-mm(r), ROUND, MAX_ERROR)
def opening(p, r): p.Inflate(-mm(r), ROUND, MAX_ERROR); p.Inflate(mm(r), ROUND, MAX_ERROR)

def nub(edge_pt, along, out):
    """T nub at a point on the plate edge. along/out: unit vectors along the edge and away from the plate.
    Returns (polys, slot polys to cut, sock rectangles as corner lists, prong centres)."""
    (ex, ey), (ax, ay), (ox, oy) = edge_pt, along, out
    def box(a0, a1, o0, o1):   # rectangle in (along, out) coordinates
        pts = [(ex + ax * a + ox * o, ey + ay * a + oy * o) for a, o in ((a0, o0), (a1, o0), (a1, o1), (a0, o1))]
        xs = [p[0] for p in pts]; ys = [p[1] for p in pts]
        return rect(min(xs), min(ys), max(xs), max(ys)), pts
    arm_mid = SLOT + ARM_WIDTH / 2
    polys, socks, prongs = [], [], []
    reach = NECK_WIDTH / 2 + ARM_LENGTH
    body = box(-reach, reach, -1.0, SLOT + ARM_WIDTH)[0]                                                # neck + arms
    for s in (-1, 1):   # the slot between each arm and the plate edge, its closed end a full round at the neck
        r = SLOT / 2; a_end = s * (NECK_WIDTH / 2 + r)
        a0, a1 = sorted((a_end, s * (reach + 1.0)))
        body.BooleanSubtract(box(a0, a1, 0.0, SLOT)[0])
        c = box(a_end - 0.001, a_end + 0.001, r - 0.001, r + 0.001)[0]
        c.Inflate(mm(r - 0.001), ROUND, MAX_ERROR)
        body.BooleanSubtract(c)
    body.BooleanSubtract(box(-reach - 1, reach + 1, -2.0, 0.0)[0])   # keep the plate's own edge straight
    body.BooleanAdd(box(-NECK_WIDTH / 2, NECK_WIDTH / 2, -1.0, SLOT)[0])
    polys.append(body)
    for s in (-1, 1):
        a0, a1 = sorted((s * (reach - 0.5), s * (reach + TAB_LENGTH)))
        polys.append(box(a0, a1, arm_mid - TAB_WIDTH / 2, arm_mid + TAB_WIDTH / 2)[0])                  # prong
        b0, b1 = sorted((s * reach, s * (reach + SOCK_LENGTH)))
        socks.append(box(b0, b1, arm_mid - SOCK_WIDTH / 2, arm_mid + SOCK_WIDTH / 2)[1])
        c = s * (reach + TAB_LENGTH / 2)
        prongs.append((ex + ax * c + ox * arm_mid, ey + ay * c + oy * arm_mid))
    return polys, socks, prongs

def build():
    x0, y0, x1, y1 = BOARD
    half = SWITCH_CUTOUT / 2
    holes = []
    for k in keys():
        x, y = k['x'], k['y']
        holes.append(rect(x - half, y - half, x + half, y + half))
        if k['stab']:
            sx = STAB_X[k['stab'][0]]; w = STAB_CUTOUT_WIDTH / 2
            for s in (-1, 1):
                if k['stab'][1] == 0:
                    holes.append(rect(x + s * sx - w, y - STAB_CUTOUT_TOP, x + s * sx + w, y + STAB_CUTOUT_BOTTOM))
                else:   # turned 270: (u, v) -> (-v, u), so the cutout's long side runs along x
                    holes.append(rect(x - STAB_CUTOUT_BOTTOM, y + s * sx - w, x + STAB_CUTOUT_TOP, y + s * sx + w))
    holes = union(holes); opening(holes, CUTOUT_RADIUS)

    outline = rounded_rect(x0, y0, x1, y1, PLATE_CORNER_RADIUS)
    reach = NECK_WIDTH / 2 + ARM_LENGTH + SOCK_LENGTH          # nub centre to a sock's far end
    a, b = x0 + CORNER_INSET + reach, x1 - CORNER_INSET - reach
    xs = [a + (b - a) * i / 3 for i in range(4)]
    nubs = [((x, y0), (1, 0), (0, -1)) for x in xs] + [((x, y1), (1, 0), (0, 1)) for x in xs]
    if END_NUBS:
        yc = (y0 + y1) / 2
        nubs += [((x0, yc), (0, 1), (-1, 0)), ((x1, yc), (0, 1), (1, 0))]
    tabs, socks, prongs = [], [], []
    for n in nubs:
        p, s, pr = nub(*n); tabs += p; socks += s; prongs += pr
    outline = union([outline] + tabs)
    close(outline, OUTLINE_INSIDE_RADIUS)        # under half the slot, so the 2 mm slot stays open
    opening(outline, OUTLINE_OUTSIDE_RADIUS)
    plate = pcbnew.SHAPE_POLY_SET(outline); plate.BooleanSubtract(holes); plate.Simplify()
    return plate, socks, nubs, prongs

def add_contour(board, chain, layer, width=0.05):
    s = pcbnew.PCB_SHAPE(board, pcbnew.SHAPE_T_POLY)
    s.SetPolyPoints([pcbnew.VECTOR2I(chain.CPoint(i).x, chain.CPoint(i).y) for i in range(chain.PointCount())])
    s.SetLayer(layer); s.SetWidth(mm(width)); s.SetFilled(False); board.Add(s)

def main():
    plate, socks, nubs, prongs = build()
    board = pcbnew.CreateEmptyBoard()
    board.GetDesignSettings().SetBoardThickness(mm(THICKNESS))
    tb = board.GetTitleBlock(); tb.SetTitle('Dachshund100 plate'); tb.SetRevision('A'); tb.SetCompany('Doghouse Boards')
    tb.SetComment(0, 'Polycarbonate %.1f mm, CNC or laser cut from the DXF; no copper' % THICKNESS)
    tb.SetComment(1, "Generated by gen_plate.py from layout.py; don't edit by hand")
    for i in range(plate.OutlineCount()):
        add_contour(board, plate.Outline(i), pcbnew.Edge_Cuts)
        for j in range(plate.HoleCount(i)): add_contour(board, plate.Hole(i, j), pcbnew.Edge_Cuts)
    for pts in socks:
        s = pcbnew.SHAPE_POLY_SET(); s.NewOutline()
        for x, y in pts: s.Append(mm(x), mm(y))
        add_contour(board, s.Outline(0), pcbnew.Cmts_User, 0.1)
    pcbnew.SaveBoard(OUT, board)
    print('plate %.2f x %.2f mm, %d socks on %d nubs, branch %.1f mm' % (BOARD[2] - BOARD[0], BOARD[3] - BOARD[1], len(socks), len(nubs), BRANCH))
    for (pt, _, _) in nubs: print('nub at (%.2f, %.2f)' % pt)

if __name__ == '__main__':
    main()
