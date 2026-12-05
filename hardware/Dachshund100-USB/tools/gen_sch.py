"""Write Dachshund100-USB.kicad_sch from circuit.py (labels on every pin, like the mainboard's generator).

usage: python gen_sch.py <symlib dir (KiCad 10 .kicad_sym files)> <wired.kicad_sch> <out.kicad_sch>
"""
import sys, uuid, re, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from circuit import parts, POWER
from sexp import parse, find

symdir, src_sch, out = sys.argv[1:4]
PROJECT = 'Dachshund100-USB'
NS = uuid.UUID('6a1f3c55-2b7e-4f0e-8d1c-1d00b0a10000')
U = lambda *k: str(uuid.uuid5(NS, '/'.join(map(str, k))))
ROOT = U('root')

def sym_blocks(text):
    out = {}
    for m in re.finditer(r'\n(\t+)\(symbol "([^"]+)"\n', text):
        ind, name = m.group(1), m.group(2)
        if len(ind) not in (1, 2): continue
        start = m.start() + 1; depth = 0; i = start
        while True:
            c = text[i]
            if c == '"':
                i += 1
                while text[i] != '"': i += 2 if text[i] == '\\' else 1
            elif c == '(': depth += 1
            elif c == ')':
                depth -= 1
                if depth == 0: break
            i += 1
        out[name] = text[start:i + 1]
    return out

raw = open(src_sch).read()
SYMS = {k: v for k, v in sym_blocks(raw[raw.index('(lib_symbols'):]).items() if ':' in k}
def take(lib, name, as_name=None):
    blocks = sym_blocks(open(os.path.join(symdir, lib + '.kicad_sym')).read())
    v = blocks[name]; new = as_name or name
    v = v.replace('(symbol "%s"' % name, '(symbol "%s:%s"' % (lib, new), 1)
    if as_name: v = v.replace('"%s_' % name, '"%s_' % as_name)
    SYMS['%s:%s' % (lib, new)] = v
take('Connector', 'USB_C_Receptacle_USB2.0_16P')
take('Device', 'Polyfuse_Small'); take('Device', 'C_Small'); take('Device', 'R_Small')
# USBLC6-2SC6 only 'extends' the P6 drawing: flatten it (P6 graphics and pins, SC6 properties) as KiCad does
_pp = sym_blocks(open(os.path.join(symdir, 'Power_Protection.kicad_sym')).read())
_props = lambda blk: re.findall(r'\n\t\t\(property .*?\n\t\t\)', blk, re.S)
_p6, _sc6 = _pp['USBLC6-2P6'], _pp['USBLC6-2SC6']
_flat = _p6.replace('"USBLC6-2P6_', '"USBLC6-2SC6_')
for pr in _props(_p6): _flat = _flat.replace(pr, '', 1)
_head = _flat.index('\n', _flat.index('(symbol "USBLC6-2P6"'))
_flat = '(symbol "Power_Protection:USBLC6-2SC6"' + _flat[_flat.index('"USBLC6-2P6"') + len('"USBLC6-2P6"'):_head] + ''.join(_props(_sc6)) + _flat[_head:]
SYMS['Power_Protection:USBLC6-2SC6'] = _flat

def pins_of(lib):
    res = {}
    def walk(n):
        for c in n:
            if isinstance(c, list) and c and c[0] == 'symbol': walk(c)
            elif isinstance(c, list) and c and c[0] == 'pin':
                at = find(c, 'at')[0]; num = find(c, 'number')[0][1]
                res.setdefault(num, (float(at[1]), float(at[2]), int(float(at[3]))))
    walk(parse(SYMS[lib]))
    return res

PS = parts()
used = sorted({p['lib'] for p in PS} | {'power:PWR_FLAG'})
assert all(l in SYMS for l in used), [l for l in used if l not in SYMS]
def q(s): return '"' + str(s).replace('\\', '\\\\').replace('"', '\\"') + '"'
def eff(hide=False, just=None):
    return '(effects (font (size 1.27 1.27))%s)%s' % (' (justify %s)' % just if just else '', ' (hide yes)' if hide else '')
def prop(name, val, x, y, hide=True): return '(property %s %s (at %.2f %.2f 0) %s)' % (q(name), q(val), x, y, eff(hide))
items = []
def place(p, X, Y):
    pins = pins_of(p['lib']); ref = p['ref']
    fields = [prop('Reference', ref, X, Y - 6.35, False), prop('Value', p.get('value') or '', X, Y + 6.35, False),
              prop('Footprint', p.get('fp') or '', X, Y), prop('Datasheet', '', X, Y), prop('Description', '', X, Y)]
    for f in ('LCSC', 'MPN'):
        if p.get(f): fields.append(prop(f, p[f], X, Y))
    bom = 'no' if p.get('bom') is False else 'yes'
    items.append(('(symbol (lib_id %s) (at %.2f %.2f 0) (unit 1) (exclude_from_sim no) (in_bom %s) (on_board yes) (dnp no) (uuid %s) %s %s '
                  '(instances (project %s (path %s (reference %s) (unit 1)))))') % (
        q(p['lib']), X, Y, bom, q(U('sym', ref)), ' '.join(fields),
        ' '.join('(pin %s (uuid %s))' % (q(n), q(U('pin', ref, n))) for n in pins), q(PROJECT), q('/' + ROOT), q(ref)))
    seen = set()
    for num, (px, py, ang) in pins.items():
        x, y = round(X + px, 2), round(Y - py, 2)
        net = p['pins'].get(num)
        if (x, y) in seen: continue          # stacked pins (USB-C VBUS/GND) share one label
        seen.add((x, y))
        if net is None:
            items.append('(no_connect (at %.2f %.2f) (uuid %s))' % (x, y, q(U('nc', ref, num)))); continue
        la = {0: 180, 180: 0, 90: 270, 270: 90}[ang]
        if net in POWER:
            just = 'right' if la in (180, 270) else 'left'
            items.append('(global_label %s (shape passive) (at %.2f %.2f %d) (fields_autoplaced yes) %s (uuid %s))' % (
                q(net), x, y, la, eff(just=just), q(U('gl', ref, num))))
        else:
            just = ('right' if la in (180, 270) else 'left') + ' bottom'
            items.append('(label %s (at %.2f %.2f %d) (fields_autoplaced yes) %s (uuid %s))' % (
                q(net), x, y, la, eff(just=just), q(U('lb', ref, num))))

pos = {'J1': (50.8, 76.2), 'F1': (101.6, 50.8), 'U1': (101.6, 81.28), 'R1': (88.9, 111.76), 'R2': (101.6, 111.76),
       'C1': (114.3, 50.8), 'J2': (152.4, 76.2), 'H1': (50.8, 127), 'H2': (63.5, 127), 'H3': (76.2, 127), 'H4': (88.9, 127)}
for p in PS: place(p, *pos[p['ref']])
for i, net in enumerate(['VBUS_IN', 'VBUS', 'GND']):
    place(dict(ref='#FLG0%d' % (i + 1), lib='power:PWR_FLAG', pins={'1': net}, value='PWR_FLAG'), 127 + 15.24 * i, 127)

hdr = '(kicad_sch (version 20250610) (generator "eeschema") (generator_version "10.0") (uuid %s) (paper "A4")\n' % q(ROOT)
tb = '(title_block (title "Dachshund100 USB-C daughterboard") (rev "1.0") (company "Doghouse Boards") (comment 1 "Generated by hardware/Dachshund100-USB/tools/gen_sch.py from circuit.py"))\n'
lib = '(lib_symbols\n' + '\n'.join(SYMS[l] for l in used) + '\n)\n'
open(out, 'w').write(hdr + tb + lib + '\n'.join(items) + '\n(sheet_instances (path "/" (page "1")))\n(embedded_fonts no)\n)\n')
print('wrote', out, len(items), 'items')
