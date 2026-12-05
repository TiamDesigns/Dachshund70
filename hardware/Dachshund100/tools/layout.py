"""Dachshund100 key layout: the Lofree Flow100's 100 keys on a gapless 19 x 6 grid (MX spacing).

Every other script (schematic, board, plate, keyboard.json) reads KEYS from here.
Units: u = 19.05 mm. KiCad origin: the grid's top-left corner is at (X0, Y0).
A key: (label, x_u, y_u, w_u, h_u), x/y = top-left corner in u. Matrix: row = the key's top row,
col = floor(centre x); every (row, col) is unique (checked below).
"""
U = 19.05
X0, Y0 = 20.0, 40.0
MARGIN = 1.0             # board edge beyond the key grid

def row(y, keys, x=0.0):
    out = []
    for k in keys:
        lab, w = (k, 1.0) if isinstance(k, str) else (k[0], k[1])
        h = k[2] if not isinstance(k, str) and len(k) > 2 else 1.0
        if lab is not None:
            out.append((lab, x, y, w, h))
        x += w
    return out

KEYS = (
    row(0, ['Esc', 'F1', 'F2', 'F3', 'F4', 'F5', 'F6', 'F7', 'F8', 'F9', 'F10', 'F11', 'F12',
            'PrtSc', 'Del', 'Home', 'End', 'PgUp', 'PgDn'])
    + row(1, ['`', '1', '2', '3', '4', '5', '6', '7', '8', '9', '0', '-', '=', ('Backspace', 2),
              'NumLock', 'KP/', 'KP*', 'KP-'])
    + row(2, [('Tab', 1.5), 'Q', 'W', 'E', 'R', 'T', 'Y', 'U', 'I', 'O', 'P', '[', ']', ('\\', 1.5),
              'KP7', 'KP8', 'KP9', ('KP+', 1, 2)])
    + row(3, [('Caps', 1.75), 'A', 'S', 'D', 'F', 'G', 'H', 'J', 'K', 'L', ';', "'", ('Enter', 2.25),
              'KP4', 'KP5', 'KP6'])
    + row(4, [('LShift', 2.25), 'Z', 'X', 'C', 'V', 'B', 'N', 'M', ',', '.', '/', ('RShift', 1.75), 'Up',
              'KP1', 'KP2', 'KP3', ('KPEnter', 1, 2)])
    + row(5, [('LCtrl', 1.25), ('LWin', 1.25), ('LAlt', 1.25), ('Space', 6.25), 'RAlt', 'Fn', 'RCtrl',
              'Left', 'Down', 'Right', 'KP0', 'KP.'])
)

COLS, ROWS = 19, 6

def keys():
    """List of dicts with centre (mm), size, matrix position, switch/stabiliser footprints and LED chain index."""
    out = []
    for lab, x, y, w, h in KEYS:
        cx, cy = x + w / 2, y + h / 2
        k = dict(label=lab, x=X0 + cx * U, y=Y0 + cy * U, w=w, h=h, row=int(y), col=int(cx))
        k['ref'] = 'SW%d%02d' % (k['row'] + 1, k['col'])
        k['sw_fp'] = 'SW_Hotswap_Kailh_MX_%.2fu' % (w if h == 1 else 1.0)
        if h == 2:
            k['stab'] = ('Stabilizer_Cherry_MX_2.00u', 270)         # vertical 2u: stabiliser turned (big holes inboard), switch not
        elif w >= 6:
            k['stab'] = ('Stabilizer_Cherry_MX_6.25u', 0)
        elif w >= 2:
            k['stab'] = ('Stabilizer_Cherry_MX_2.00u', 0)
        else:
            k['stab'] = None
        out.append(k)
    pos = [(k['row'], k['col']) for k in out]
    assert len(set(pos)) == len(pos), 'matrix clash'
    assert len(out) == 100, len(out)
    # LED chain: serpentine from the bottom row (next to the MCU under the spacebar), bottom row left to right,
    # the next row up right to left, and so on.
    n = 0
    for r in range(5, -1, -1):
        ks = sorted([k for k in out if k['row'] == r], key=lambda k: k['x'], reverse=(5 - r) % 2 == 1)
        for k in ks:
            n += 1; k['led'] = n; k['led_rot'] = 0 if (5 - r) % 2 == 0 else 180
    return out

BOARD = (X0 - MARGIN, Y0 - MARGIN, X0 + COLS * U + MARGIN, Y0 + ROWS * U + MARGIN)

if __name__ == '__main__':
    ks = keys()
    for k in ks: print(k['ref'], k['label'], round(k['x'], 3), round(k['y'], 3), k['w'], k['h'], k['led'], k['stab'])
    print('board', BOARD, BOARD[2] - BOARD[0], BOARD[3] - BOARD[1])
