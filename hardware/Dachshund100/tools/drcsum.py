import json, sys, collections
d = json.load(open(sys.argv[1]))
print('violations', collections.Counter(v['type'] for v in d['violations']))
print('unconnected', len(d['unconnected_items']), 'parity', len(d['schematic_parity']))
