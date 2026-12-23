"""Finishes a routing run: re-routes the nets with failed links from scratch on top of the others, which may be
ripped, and repeats until nothing fails. Several tries run side by side; the best few boards so far feed the next round.

usage: retry.py geom.json pre.json routes.json out.json [rounds] [tries]     (order.json from plan.py beside geom.json)
"""
import json, os, random, subprocess, sys, tempfile
geom, pre, src, out = sys.argv[1:5]
rounds, tries = (int(v) for v in (sys.argv[5:7] + ['6', '4'][len(sys.argv[5:7]):]))
HERE = os.path.dirname(os.path.abspath(__file__)); tmp = tempfile.mkdtemp()
plan = {}
for e in json.load(open(os.path.join(os.path.dirname(os.path.abspath(geom)), 'order.json'))): plan.setdefault(e[0], []).append(e)
bad_of = lambda r: sorted({f[0] for f in r['fails']})
score = lambda r: (len(bad_of(r)), len(r['fails']))
pool = [json.load(open(src))]
for rnd in range(rounds):
    if not bad_of(pool[0]): break
    jobs = []
    for s in range(tries):
        base = pool[s % len(pool)]; bad = bad_of(base); rng = random.Random(rnd * 100 + s)
        if rnd: bad = bad + rng.sample(sorted({t[-1] for t in base['tracks']} - set(bad) - {'GND', '+3V3'}), 2 * (s // 2))   # shake
        json.dump({k: [t for t in base[k] if t[-1] not in bad] for k in ('tracks', 'vias')}, open(f'{tmp}/ex{s}.json', 'w'))
        rng.shuffle(bad)
        json.dump([e for n in bad for e in plan.get(n, [[n, None, None]])], open(f'{tmp}/o{s}.json', 'w'))
        jobs.append(subprocess.Popen([sys.executable, HERE + '/router.py', geom, f'{tmp}/o{s}.json', f'{tmp}/r{s}.json', pre,
                                      f'{tmp}/ex{s}.json'], stdout=open(f'{tmp}/l{s}.log', 'w'), stderr=subprocess.STDOUT,
                                     env=dict(os.environ, MAXRIP=os.environ.get('MAXRIP', '25'), OMP_NUM_THREADS='1')))
    res = []
    for s, j in enumerate(jobs):
        if j.wait() == 0: res.append(json.load(open(f'{tmp}/r{s}.json')))
        else: print(open(f'{tmp}/l{s}.log').read()[-400:])
    pool = sorted(res + (pool if rnd else []), key=score)[:3]       # new boards first among equals
    print('round', rnd, [len(bad_of(r)) for r in res], bad_of(pool[0]), flush=True)
    json.dump(pool[0], open(out, 'w'))
