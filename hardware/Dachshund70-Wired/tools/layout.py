"""Dachshund70 wired mainboard key layout (rev 3.4): 79 switch positions, MX spacing, a 6.25u spacebar or a split
one (2.25u + 1.75u + 2.25u), and no per-key LEDs.

Every other script (schematic, board) reads keys() from here. Units: u = 19.05 mm; KiCad origin of the key grid's
top-left corner at (X0, Y0). The function row sits 0.25u above the rest and is grouped (Esc, F1-F4, F5-F8, F9-F12,
Delete). The matrix (row, column) is the one in boards/Dachshund70/: the reference SW<row+1><col> carries it.
Row 0 column 14 is the encoder's push switch (on the encoder board, diode D114 here).
"""
U = 19.05
X0, Y0 = 20.0, 40.0

# (ref, label, centre x in u, centre y in u, width in u)
_R = lambda r: 0.5 if r == 0 else r + 0.75
KEYS = [
    ('SW100', 'Esc', 0.5, 0), ('SW101', 'F1', 1.75, 0), ('SW102', 'F2', 2.75, 0), ('SW103', 'F3', 3.75, 0),
    ('SW104', 'F4', 4.75, 0), ('SW105', 'F5', 6.0, 0), ('SW106', 'F6', 7.0, 0), ('SW107', 'F7', 8.0, 0),
    ('SW108', 'F8', 9.0, 0), ('SW109', 'F9', 10.25, 0), ('SW110', 'F10', 11.25, 0), ('SW111', 'F11', 12.25, 0),
    ('SW112', 'F12', 13.25, 0), ('SW113', 'Delete', 14.5, 0),
] + [('SW2%02d' % i, l, i + 0.5, 1) for i, l in enumerate(['`', '1', '2', '3', '4', '5', '6', '7', '8', '9', '0', '-', '='])] + [
    ('SW213', 'Backspace', 14.0, 1, 2.0),
    ('SW300', 'Tab', 0.75, 2, 1.5)] + [('SW3%02d' % (i + 1), l, 2.0 + i, 2) for i, l in enumerate(['Q', 'W', 'E', 'R', 'T', 'Y', 'U', 'I', 'O', 'P', '[', ']'])] + [
    ('SW313', '\\', 14.25, 2, 1.5),
    ('SW400', 'Caps Lock', 0.875, 3, 1.75)] + [('SW4%02d' % (i + 1), l, 2.25 + i, 3) for i, l in enumerate(['A', 'S', 'D', 'F', 'G', 'H', 'J', 'K', 'L', ';', "'"])] + [
    ('SW413', 'Enter', 13.875, 3, 2.25),
    ('SW500', 'LShift', 1.125, 4, 2.25)] + [('SW5%02d' % (i + 1), l, 2.75 + i, 4) for i, l in enumerate(['Z', 'X', 'C', 'V', 'B', 'N', 'M', ',', '.', '/'])] + [
    ('SW512', 'RShift', 13.125, 4, 1.75), ('SW513', 'Up', 14.5, 4),
    ('SW600', 'LCtrl', 0.625, 5, 1.25), ('SW601', 'Win', 1.875, 5, 1.25), ('SW603', 'LAlt', 3.125, 5, 1.25),
    # One board takes either spacebar. 6.25u: SW606 alone. Split: 2.25u (SW604) + 1.75u (SW606's position) + 2.25u
    # (SW608), each 2.25u key 2u from the centre, so its 2u stabiliser's outer holes are the 6.25u stabiliser's
    # (0.03 mm apart): ST4 and ST5 hold either set, and SW606 has no stabiliser footprint of its own.
    ('SW604', 'Space L', 4.875, 5, 2.25), ('SW606', 'Space', 6.875, 5, 6.25), ('SW608', 'Space R', 8.875, 5, 2.25),
    ('SW610', 'Fn', 10.625, 5, 1.25), ('SW611', 'RCtrl', 11.875, 5, 1.25),
    ('SW612', 'Left', 13.5, 5), ('SW613', 'Down', 14.5, 5), ('SW614', 'Right', 15.5, 5),
]

COLS, ROWS = 15, 6

def keys():
    """List of dicts with centre (mm), width, matrix position, and switch/stabiliser footprints."""
    out = []
    for e in KEYS:
        ref, lab, cx, r = e[:4]; w = e[4] if len(e) > 4 else 1.0
        k = dict(ref=ref, label=lab, x=round(X0 + cx * U, 3), y=round(Y0 + _R(r) * U, 3), w=w, h=1.0,
                 row=int(ref[2]) - 1, col=int(ref[3:]))
        k['sw_fp'] = 'SW_Hotswap_Kailh_MX_%.2fu' % w
        k['stab'] = ('Stabilizer_Cherry_MX_2.00u', 0) if 2 <= w < 6 else None
        out.append(k)
    pos = [(k['row'], k['col']) for k in out]
    assert len(set(pos)) == len(pos), 'matrix clash'
    assert len(out) == 79, len(out)
    return out

# Board outline (KiCad mm): the key area x 19-306.2, y 39-160.1, plus a tab under the right arrow out to x 326
# (the screen sits above the keys' right edge, so the old MCU column beside Backspace-Up is gone).
EDGE_L, EDGE_T, EDGE_R, EDGE_B = 19.0, 39.0, 306.2, 160.1
TAB_R, TAB_T = 326.0, 140.0
BOARD = (EDGE_L, EDGE_T, TAB_R, EDGE_B)

if __name__ == '__main__':
    ks = keys()
    for k in ks: print(k['ref'], k['label'], k['x'], k['y'], k['w'], k['stab'])
