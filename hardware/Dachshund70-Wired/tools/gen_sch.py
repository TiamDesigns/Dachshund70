"""Write Dachshund70-Wired.kicad_sch from circuit.py. Every pin gets a label (signals), a global label (power
nets) or a no-connect flag, so the drawing is a tidy grid rather than a wiring diagram.

usage: python gen_sch.py <wired.kicad_sch (symbol source)> <Connector_Generic_MountingPin.kicad_sym> <out.kicad_sch>
"""
import sys, uuid, re
from circuit import parts, POWER
sys.path.insert(0, __file__.rsplit('/', 1)[0])
from sexp import parse, find

src_sch, conn_lib, out = sys.argv[1:4]
dev_lib = conn_lib.replace('Connector_Generic_MountingPin', 'Device')   # C_Small comes from the current Device library
PROJECT = 'Dachshund70-Wired'
NS = uuid.UUID('5d0c9a39-6c7e-4d6b-9a52-0d1a1e0b1000')
U = lambda *k: str(uuid.uuid5(NS, '/'.join(map(str, k))))
ROOT = U('root')

raw_src = open(src_sch).read()
def sym_blocks(text):
    """Top-level (symbol "Lib:Name" ...) blocks inside lib_symbols / a .kicad_sym file, as raw text."""
    out = {}
    for m in re.finditer(r'\n(\t+)\(symbol "([^"]+)"\n', text):
        ind, name = m.group(1), m.group(2)
        if len(ind) not in (1, 2): continue
        start = m.start() + 1; depth = 0; i = start
        while True:
            c = text[i]
            if c == '"':
                i += 1
                while text[i] != '"':
                    i += 2 if text[i] == '\\' else 1
            elif c == '(': depth += 1
            elif c == ')':
                depth -= 1
                if depth == 0: break
            i += 1
        out[name] = text[start:i + 1]
    return out
ls_start = raw_src.index('(lib_symbols'); ls_end = raw_src.index('\n\t(no_connect') if '\n\t(no_connect' in raw_src else None
SYMS = {k: v for k, v in sym_blocks(raw_src[ls_start:]).items() if ':' in k}
for k, v in sym_blocks(open(conn_lib).read()).items():
    if k in ('Conn_01x04_MountingPin', 'Conn_01x08_MountingPin', 'Conn_01x13_MountingPin'):
        SYMS['Connector_Generic_MountingPin:' + k] = v.replace('(symbol "%s"' % k, '(symbol "Connector_Generic_MountingPin:%s"' % k, 1)

for k, v in sym_blocks(open(dev_lib).read()).items():
    if k in ('C_Small',):
        SYMS['Device:' + k] = v.replace('(symbol "%s"' % k, '(symbol "Device:%s"' % k, 1)

def pins_of(lib):
    tree = parse(SYMS[lib])
    res = {}
    def walk(n):
        for c in n:
            if isinstance(c, list) and c and c[0] == 'symbol': walk(c)
            elif isinstance(c, list) and c and c[0] == 'pin':
                at = find(c, 'at')[0]; num = find(c, 'number')[0][1]
                res.setdefault(num, (float(at[1]), float(at[2]), int(float(at[3]))))
    walk(tree)
    return res

PS = parts()
used = sorted({p['lib'] for p in PS} | {'power:PWR_FLAG'})
missing = [l for l in used if l not in SYMS]
assert not missing, missing

def q(s): return '"' + str(s).replace('\\', '\\\\').replace('"', '\\"') + '"'
def eff(hide=False, just=None):
    return '(effects (font (size 1.27 1.27))%s)%s' % (' (justify %s)' % just if just else '', ' (hide yes)' if hide else '')

items = []
def prop(name, val, x, y, hide=True, ang=0):
    return '(property %s %s (at %.2f %.2f %d) %s)' % (q(name), q(val), x, y, ang, eff(hide))

def place(p, X, Y):
    pins = pins_of(p['lib'])
    ref = p['ref']
    fields = [prop('Reference', ref, X, Y - 6.35, hide=False), prop('Value', p.get('value') or '', X, Y + 6.35, hide=False),
              prop('Footprint', p.get('fp') or '', X, Y), prop('Datasheet', '', X, Y), prop('Description', '', X, Y)]
    for f in ('LCSC', 'MPN'):
        if p.get(f): fields.append(prop(f, p[f], X, Y))
    bom = 'no' if p.get('bom') is False else 'yes'
    s = ('(symbol (lib_id %s) (at %.2f %.2f 0) (unit 1) (exclude_from_sim no) (in_bom %s) (on_board yes) (dnp no) (uuid %s) %s %s '
         '(instances (project %s (path %s (reference %s) (unit 1)))))') % (
        q(p['lib']), X, Y, bom, q(U('sym', ref)), ' '.join(fields),
        ' '.join('(pin %s (uuid %s))' % (q(n), q(U('pin', ref, n))) for n in pins), q(PROJECT), q('/' + ROOT), q(ref))
    items.append(s)
    for num, (px, py, ang) in pins.items():
        x, y = round(X + px, 2), round(Y - py, 2)
        net = p['pins'].get(num)
        if net is None:
            items.append('(no_connect (at %.2f %.2f) (uuid %s))' % (x, y, q(U('nc', ref, num))))
            continue
        # text direction: away from the body
        la = {0: 180, 180: 0, 90: 270, 270: 90}[ang]
        if net in POWER:
            just = 'right' if la in (180, 270) else 'left'
            items.append('(global_label %s (shape passive) (at %.2f %.2f %d) (fields_autoplaced yes) %s (uuid %s))' % (
                q(net), x, y, la, eff(just=just), q(U('gl', ref, num))))
        else:
            just = ('right' if la in (180, 270) else 'left') + ' bottom'
            items.append('(label %s (at %.2f %.2f %d) (fields_autoplaced yes) %s (uuid %s))' % (
                q(net), x, y, la, eff(just=just), q(U('lb', ref, num))))

G = 2.54
def snap(v): return round(round(v / G) * G, 2)

# --- layout of the sheet ---
mcu = [p for p in PS if p['ref'] == 'D114' or not re.match(r'^(SW\d{3}|D\d{3}|LED\d+|ST\d+|C1\d\d|C200)$', p['ref'])]
keys_ = {p['ref']: p for p in PS if re.match(r'^(SW\d{3}|D\d{3})$', p['ref']) and p['ref'] != 'D114'}
leds = [p for p in PS if re.match(r'^LED\d+$', p['ref'])]
ledc = {p['ref']: p for p in PS if re.match(r'^(C1\d\d|C200)$', p['ref'])}
stabs = [p for p in PS if p['ref'].startswith('ST')]

# MCU block, top left
place([p for p in mcu if p['ref'] == 'U1'][0], snap(60), snap(110))
x, y = snap(130), snap(30)
for i, p in enumerate([p for p in mcu if p['ref'] != 'U1']):
    place(p, x, y)
    y += snap(22)
    if y > 200: y = snap(30); x += snap(40)
# Power flags
for i, net in enumerate(['VBUS', 'GND', 'LED_5V', '+1V1', 'VREG_AVDD']):
    X, Y = snap(30 + 20 * i), snap(215)
    place(dict(ref='#FLG0%d' % (i + 1), lib='power:PWR_FLAG', pins={'1': net}, value='PWR_FLAG', fp=None), X, Y)

# Key matrix: one cell per switch (diode's anode pin sits on the switch's pin 1)
for ref, p in sorted(keys_.items()):
    if not ref.startswith('SW'): continue
    r, c = int(ref[2]) - 1, int(ref[3:])
    X, Y = snap(40 + c * 33.02), snap(260 + r * 25.4)
    place(p, X, Y)
    place(keys_['D' + ref[2:]], X - 8.89, Y)
# LEDs 10 per row
for i, p in enumerate(sorted(leds, key=lambda p: int(p['ref'][3:]))):
    X, Y = snap(40 + (i % 10) * 60.96), snap(440 + (i // 10) * 30.48)
    place(p, X, Y)
    place(ledc['C%d' % (100 + int(p['ref'][3:]))], X + 20.32, Y)
for i, p in enumerate(stabs):
    place(p, snap(380 + i * 15.24), snap(30))

hdr = '(kicad_sch (version 20250610) (generator "eeschema") (generator_version "10.0") (uuid %s) (paper "A0")\n' % q(ROOT)
lib = '(lib_symbols\n' + '\n'.join(SYMS[l] for l in used) + '\n)\n'
tb = '(title_block (title "Dachshund70 wired mainboard") (rev "3.1") (date "2026-12-07") (comment 1 "Generated by hardware/Dachshund70-Wired/tools/gen_sch.py from circuit.py and layout.py"))\n'
body = hdr + tb + lib + '\n'.join(items) + '\n(sheet_instances (path "/" (page "1")))\n(embedded_fonts no)\n)\n'
open(out, 'w').write(body)
print('wrote', out, len(items), 'items')
