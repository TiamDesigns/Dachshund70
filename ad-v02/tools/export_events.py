import json, glob, os, sys
sys.path.insert(0, '/home/user/work/tools')
import glob as _g
SHOTS = {json.load(open(f))['shot']: tuple(json.load(open(f))['t']) for f in _g.glob('/home/user/work/frames2/*/events.json')}
SHOTS = dict(sorted(SHOTS.items(), key=lambda kv: kv[1][0]))
MAT = dict(bottom='plastic', top='plastic', ring='plastic', knob='plastic', hub='pcb', main='pcb', plate='pcb', switches='plastic',
           screen='glass', encoder='pcb', caps='plastic')
out = []
for name, (t0, t1) in SHOTS.items():
    if t0 > 0: out.append(dict(t=t0, type='cut', shot=name))
    p = f'/home/user/work/frames2/{name}/events.json'
    for e in json.load(open(p))['events']:
        k = e['kind']; d = dict(t=e['t'], shot=name)
        pan = max(-1, min(1, e['x'] / 0.16)) if 'x' in e else 0.0
        if k == 'land': d.update(type='part_land', id=e['part'], material=MAT.get(e['part'], 'plastic'), intensity=e.get('weight', .5))
        elif k == 'cap_land': d.update(type='keycap_seat', intensity=0.35, pan=round(pan, 2))
        elif k == 'cap_tap': d.update(type='keycap_seat', intensity=0.2, pan=round(pan, 2), id='ripple')
        elif k == 'detent': d.update(type='knob_detent', intensity=0.5, pan=0.6)
        elif k in ('key_down', 'key_up'): d.update(type=k, id=(e.get('key') or 'enter').lower(), pan=0.5)
        elif k.startswith('ui_'): d.update(type={'ui_card': 'ui_card', 'ui_tab': 'ui_tap', 'ui_toggle': 'ui_tap'}.get(k, 'ui_tap'))
        elif k in ('whoosh', 'whoosh_in', 'riser'): d.update(type='riser' if k == 'riser' else 'whoosh', dur=e.get('dur', 1.0))
        elif k == 'impact': d.update(type='impact', intensity=1.0)
        elif k in ('led_on', 'logo', 'screen_on'): d.update(type=k)
        elif k == 'tap': d.update(type='touch_down', id='finger', pan=0.5)
        elif k == 'release': d.update(type='touch_up', id='finger', pan=0.5)
        elif k == 'swipe': d.update(type='swipe', id='finger', dur=e.get('dur', 0.4), pan=0.5)
        elif k == 'lift': d.update(type='whoosh', dur=1.0, id='lift')
        else: continue
        out.append(d)
out.sort(key=lambda d: d['t'])
v = sys.argv[1]
json.dump(dict(version=int(v), fps=24, duration=90.0, shots=SHOTS, events=out), open(f'/mnt/project-files/video/events/ad-events-v{v}.json', 'w'), indent=1)
print(len(out), 'events')
