# Writes the routing order for router.py: MCU-local nets, switch-diode links, matrix, power.
import json, sys
g = json.load(open(sys.argv[1]))
nets = sorted({p['net'] for p in g['pads'] if p['net'] and not p['net'].startswith('unconnected')})
def pri(n):
    if n.startswith(('/QSPI', '/XIN', '/XOUT', '/VREG', '/USB', '/RUN', '/SW', '/BOOT', '/CC')) or n == '+1V1': return 0
    if n in ('VBUS', '/USB_DP', '/USB_DM'): return 0.5   # the long runs from J1 at the right edge
    if n.startswith('/KD'): return 1
    if n.startswith(('/ROW', '/COL', '/ENC', '/LCD', '/TP')): return 2
    if n == '+3V3': return 4
    return 9   # GND: pours
# +3V3: a 0.4 mm trunk from the regulator (U3) to the chip's caps, the flash and the screen socket, then the pins.
order = [['+1V1', None, None], ['/VREG_LX', None, None], ['/VREG_AVDD', None, None],
         ['+3V3', ['U1', 'C1', 'C2', 'C3', 'C4', 'C5', 'C6', 'C9', 'C11', 'C12', 'C24', 'C25', 'C26', 'R11'], None]]
order += [[n, None, None] for n in nets if n.startswith(('/QSPI', '/XIN', '/XOUT', '/USB_D')) and not n.endswith(('USB_DP', 'USB_DM'))]
order += [['+3V3', ['U3', 'C23', 'C17', 'C12', 'C26', 'C15', 'TP2', 'J4'], None, 0.4]]
done = {o[0] for o in order} - {'+3V3'}
order += [[n, None, None] for n in sorted(nets, key=lambda n: (pri(n), n)) if pri(n) < 9 and n not in done]
json.dump(order, open(sys.argv[2], 'w')); print(len(order), 'nets')
# The matrix's long runs above the bottom two rows go down first and stay put (route.sh adds them to the fixed
# copper), so clearing the way near the chip never rips a whole column.
refs = lambda n, a: sorted({p['ref'] for p in g['pads'] if p['net'] == n and p['ref'].startswith(a)})
trunk = [[n, [r for r in refs(n, 'SW') if len(r) == 5 and r[2] in '12345'], None] for n in nets if n.startswith('/COL')]
trunk += [[n, refs(n, 'D'), None] for n in nets if n in ('/ROW0', '/ROW1', '/ROW2', '/ROW3')]
trunk += [[n, None, None] for n in nets if n.startswith('/KD') and n[3] in '1234']
json.dump(trunk, open(sys.argv[2].replace('.json', '_trunk.json'), 'w'))
