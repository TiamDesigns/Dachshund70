"""How evenly the Dachshund100 types on its 20 gasket socks: a plate-on-springs model.

The plate and the mainboard (held together by the switches) are modelled as one plate (a beam grillage on a
2 mm grid) floating on the socks, with free edges. A 1 N press on each key centre gives that key's deflection;
the spread of those 100 numbers is how uneven the board feels. Used to place the gasket nubs (gen_plate.py).

usage: python flex_model.py            (prints the comparison of nub layouts)
Needs numpy and scipy only.
"""
import sys, os, math
import numpy as np
from scipy import sparse
from scipy.sparse.linalg import splu
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'Dachshund100', 'tools'))
from layout import keys, BOARD

NU = 0.3
# Bending stiffness per unit width, N*mm. FR4 1.6 mm, E 20 GPa, about 85 % left after the switch and socket
# holes; polycarbonate 1.5 mm, E 2.3 GPa, about 35 % left between the 14 mm switch cutouts. The two only share
# the switches, so their stiffnesses add.
D_PCB = 20000 * 1.6 ** 3 / (12 * (1 - NU ** 2)) * 0.85
D_PLATE = 2300 * 1.5 ** 3 / (12 * (1 - NU ** 2)) * 0.35
D = D_PCB + D_PLATE
K_SOCK = 10.0      # N/mm per silicone sock (5 x 5 mm, 2.8 mm pocket); only the ratios below depend on it weakly
H = 2.0            # grid, mm

def solve(socks, d=D, k=K_SOCK):
    x0, y0, x1, y1 = BOARD
    nx, ny = int(round((x1 - x0) / H)) + 1, int(round((y1 - y0) / H)) + 1
    N = nx * ny
    idx = lambda i, j: (j * nx + i) * 3          # dofs: w, theta_x (dw/dy), theta_y (dw/dx)
    rows, cols, vals = [], [], []
    EI = d * H; GJ = d * (1 - NU) * H
    kb = EI / H ** 3 * np.array([[12, 6 * H, -12, 6 * H], [6 * H, 4 * H * H, -6 * H, 2 * H * H],
                                 [-12, -6 * H, 12, -6 * H], [6 * H, 2 * H * H, -6 * H, 4 * H * H]])
    kt = GJ / H * np.array([[1, -1], [-1, 1]])
    def add(dofs, K):
        for a, da in enumerate(dofs):
            for c, dc in enumerate(dofs):
                rows.append(da); cols.append(dc); vals.append(K[a, c])
    for j in range(ny):
        for i in range(nx):
            if i + 1 < nx:   # beam along x: bending uses theta_y, torsion theta_x
                a, b = idx(i, j), idx(i + 1, j)
                add([a, a + 2, b, b + 2], kb); add([a + 1, b + 1], kt)
            if j + 1 < ny:   # along y: bending theta_x, torsion theta_y
                a, b = idx(i, j), idx(i, j + 1)
                add([a, a + 1, b, b + 1], kb); add([a + 2, b + 2], kt)
    def node(x, y):
        return idx(int(round((x - x0) / H)), int(round((y - y0) / H)))
    for (x, y) in socks:
        n = node(x, y); rows.append(n); cols.append(n); vals.append(k)
    K = sparse.coo_matrix((vals, (rows, cols)), shape=(3 * N, 3 * N)).tocsc()
    lu = splu(K)
    ks = keys(); out = []
    F = np.zeros((3 * N, len(ks)))
    for c, kk in enumerate(ks): F[node(kk['x'], kk['y']), c] = 1.0
    W = lu.solve(F)
    for c, kk in enumerate(ks): out.append(W[node(kk['x'], kk['y']), c])
    solve.reactions = np.array([[k * W[node(x, y), c] for (x, y) in socks] for c in range(len(ks))])
    return np.array(out), ks

def socks_for(nubs, arm_offset):
    """nubs: (x, y, axis) with axis 'h' (top/bottom edge, socks left and right of the neck) or 'v' (ends)."""
    s = []
    for x, y, ax in nubs:
        if ax == 'h': s += [(x - arm_offset, y), (x + arm_offset, y)]
        else: s += [(x, y - arm_offset), (x, y + arm_offset)]
    return s

def chosen():
    """The nub layout gen_plate.py draws: 4 + 4 on the long edges, evenly spaced, outer socks' far ends
    20 mm from the corners, plus one centred on each end."""
    x0, y0, x1, y1 = BOARD
    off = 6 / 2 + 5.5 + 3.25                 # nub centre to sock centre (neck half + arm + half prong)
    reach = 6 / 2 + 5.5 + 8.0
    a, b = x0 + 20 + reach, x1 - 20 - reach
    xs = [a + (b - a) * i / 3 for i in range(4)]
    yc = (y0 + y1) / 2
    nubs = [(x, y0, 'h') for x in xs] + [(x, y1, 'h') for x in xs] + [(x0, yc, 'v'), (x1, yc, 'v')]
    return socks_for(nubs, off)

if __name__ == '__main__' and '--chosen' in sys.argv:
    w, ks = solve(chosen())
    R = solve.reactions
    print('deflection per N: %.3f to %.3f mm (max/min %.2f, spread %.1f%%)' % (w.min(), w.max(), w.max() / w.min(), 100 * w.std() / w.mean()))
    print('stiffest keys', [ks[i]['label'] for i in np.argsort(w)[:4]], 'softest', [ks[i]['label'] for i in np.argsort(w)[-4:]])
    print('largest share of one key press on one sock: %.2f' % R.max())
    sys.exit()

if __name__ == '__main__':
    x0, y0, x1, y1 = BOARD
    W_, Hh = x1 - x0, y1 - y0
    off = 6 / 2 + 5.5 + 3.25       # neck half width + free arm + half the prong: sock centre from the nub centre
    def even(n, a, b):            # n nub centres spread so the outer socks sit `a`/`b` in from the corners
        return [a + (b - a) * i / (n - 1) for i in range(n)] if n > 1 else [(a + b) / 2]
    layouts = {}
    for top in (4, 5):
        ends = (10 - 2 * top) // 2
        for inset in (20, 30, 40, 50):
            xs = even(top, x0 + inset + off, x1 - inset - off)
            nubs = [(x, y0, 'h') for x in xs] + [(x, y1, 'h') for x in xs]
            if ends: nubs += [(x0, (y0 + y1) / 2, 'v'), (x1, (y0 + y1) / 2, 'v')]
            layouts['%d top + %d bottom + %d per end, outer socks %d mm from corners' % (top, top, ends, inset)] = nubs
    res = []
    for name, nubs in layouts.items():
        w, ks = solve(socks_for(nubs, off))
        res.append((w.max() / w.min(), np.std(w) / np.mean(w), w.min(), w.max(), name))
    for r in sorted(res):
        print('max/min %.2f  spread %.1f%%  %.3f-%.3f mm/N  %s' % (r[0], 100 * r[1], r[2], r[3], r[4]))
    print('D = %.0f N*mm (PCB %.0f, plate %.0f)' % (D, D_PCB, D_PLATE))
