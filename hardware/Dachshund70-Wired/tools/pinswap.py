"""Finishes a routing run that is only stuck at the chip: like retry.py, but a net that fails may also move to a free
GPIO pad (matrix columns and rows, and the screen's CS, DC, RST and BL; SPI, I2C, encoder and debug pins stay).

usage: pinswap.py dir routes.json out_dir [rounds] [tries]
dir holds geom.json, pre.json and order.json; out_dir gets routes.json, geom.json and pins.json (net -> U1 pad) of the
best board so far. Copy pins.json's changes into circuit.py's PINMAP.
"""
import json, os, random, re, subprocess, sys, tempfile
d, src, out = sys.argv[1:4]
rounds, tries = (int(v) for v in (sys.argv[4:6] + ['20', '4'][len(sys.argv[4:6]):]))
HERE = os.path.dirname(os.path.abspath(__file__)); tmp = tempfile.mkdtemp(); os.makedirs(out, exist_ok=True)
GPIO = set(range(77, 81)) | (set(range(1, 59)) - {5, 10, 15, 24, 29, 30, 31, 32, 33, 34, 35, 41, 50, 51})
movable = re.compile(r'/(COL\d+|ROW\d|LCD_(CS|DC|RST|BL))$').match
plan = {}
for e in json.load(open(d + '/order.json')): plan.setdefault(e[0], []).append(e)
geom0 = json.load(open(d + '/geom.json'))
pins0 = {p['net']: int(p['num']) for p in geom0['pads'] if p['ref'] == 'U1' and p['num'] and int(p['num']) in GPIO and p['net'][:1] == '/'}
def geom_for(pins, path):
    by = {str(v): k for k, v in pins.items()}; g = json.loads(json.dumps(geom0))
    for p in g['pads']:
        if p['ref'] == 'U1' and p['num'] and int(p['num']) in GPIO: p['net'] = by.get(p['num'], 'unconnected-(%s)' % p['num'])
    json.dump(g, open(path, 'w'))
bad_of = lambda r: sorted({f[0] for f in r['fails']})
score = lambda s: (len(bad_of(s[1])), len(s[1]['fails']))
if len(sys.argv) > 6: pins0 = json.load(open(sys.argv[6]))
pool = [(pins0, json.load(open(src)))]; seen = 0
for rnd in range(rounds):
    if not bad_of(pool[0][1]): break
    jobs = []
    for s in range(tries):
        pins, base = pool[s % len(pool)]; pins = dict(pins); rng = random.Random(rnd * 100 + s + 7); bad = bad_of(base)
        free = sorted(GPIO - set(pins.values()))
        for n in bad:
            if movable(n) and s and rng.random() < 0.7: pins[n] = rng.choice(free); free = sorted(GPIO - set(pins.values()))
        os.makedirs(f'{tmp}/{s}', exist_ok=True); geom_for(pins, f'{tmp}/{s}/geom.json'); json.dump(json.load(open(d + '/order.json')), open(f'{tmp}/{s}/order.json', 'w'))
        json.dump({k: [t for t in base[k] if t[-1] not in bad] for k in ('tracks', 'vias')}, open(f'{tmp}/{s}/ex.json', 'w')); rng.shuffle(bad)
        json.dump([e for n in bad for e in plan.get(n, [[n, None, None]])], open(f'{tmp}/{s}/o.json', 'w'))
        jobs.append((pins, subprocess.Popen([sys.executable, HERE + '/router.py', f'{tmp}/{s}/geom.json', f'{tmp}/{s}/o.json', f'{tmp}/{s}/r.json', d + '/pre.json', f'{tmp}/{s}/ex.json'],
                     stdout=open(f'{tmp}/{s}/log', 'w'), stderr=subprocess.STDOUT, env=dict(os.environ, MAXRIP=os.environ.get('MAXRIP', '25'), HISTW=os.environ.get('HISTW', '10'), OMP_NUM_THREADS='1'))))
    res = [(p, json.load(open(f'{tmp}/{s}/r.json'))) for s, (p, j) in enumerate(jobs) if j.wait() == 0]
    pool = sorted(res + (pool if rnd else []), key=score)[:3]
    p, r = pool[0]; print('round', rnd, [len(bad_of(x[1])) for x in res], bad_of(r), {k: v for k, v in p.items() if pins0[k] != v}, flush=True)
    json.dump(r, open(out + '/routes.json', 'w')); json.dump(p, open(out + '/pins.json', 'w')); geom_for(p, out + '/geom.json')
