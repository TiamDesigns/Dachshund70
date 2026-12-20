# Writes the routing order for router.py: MCU-local nets, switch-diode links, matrix, LED chain, power.
import json, sys
g = json.load(open(sys.argv[1]))
nets = sorted({p['net'] for p in g['pads'] if p['net'] and not p['net'].startswith('unconnected')})
def pri(n):
    if n.startswith(('/QSPI', '/XIN', '/XOUT', '/VREG', '/USB', '/RUN', '/SW', '/BOOT', '/CC')) or n == '+1V1': return 0
    if n in ('VBUS', '/USB_DP', '/USB_DM'): return 0.5   # the long runs from J1 at the right edge
    if n.startswith('/KD'): return 1
    if n.startswith(('/ROW', '/COL', '/ENC', '/EPD')): return 2
    if n.startswith(('/LED_D', '/LED_DIN', '/LED_DATA', '/LED_EN', '/Q1', '/Q2')): return 3
    if n in ('LED_5V', 'VBUS', '+3V3'): return 4
    return 9   # GND: pours
order = [['+1V1', None, None], ['+3V3', ['U1', 'C1', 'C2', 'C3', 'C4', 'C5', 'C6', 'C9', 'C11', 'C12', 'C24', 'C25', 'C26', 'R11'], None],
         ['/VREG_LX', None, None], ['/VREG_AVDD', None, None]]
order += [[n, None, None] for n in sorted(nets, key=lambda n: (pri(n), n)) if pri(n) < 9 and n not in ('+1V1', '/VREG_LX', '/VREG_AVDD')]
json.dump(order, open(sys.argv[2], 'w')); print(len(order), 'nets')
