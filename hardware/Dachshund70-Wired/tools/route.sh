#!/bin/sh
# Routes the board from scratch: fixed copper (chip block, connector stubs, ground vias), then the grid router.
# usage: tools/route.sh   (after build.sh; $W, default /tmp/work, holds the intermediate files). Then post.sh $W/routes.json
set -e
W=${W:-/tmp/work}; T="$(cd "$(dirname "$0")" && pwd)"; B="$T/../Dachshund70-Wired.kicad_pcb"
kpy python3 "$T/export_geom.py" "$B" "$W/geom.json" | tail -1
python3 "$T/mcu_pre.py" "$W/geom.json" "$W/pre.json"
python3 "$T/stubs.py" "$W/geom.json" "$W/stubs.json"
python3 -c "
import json;a=json.load(open('$W/pre.json'));b=json.load(open('$W/stubs.json'))
a['tracks']+=b['tracks'];json.dump(a,open('$W/pre.json','w'))"
python3 "$T/gnd_vias.py" "$W/geom.json" "$W/pre.json" C5 C6 C7 C11 C12 C13 C14 C15 C16 C17 C23 C26 C30 C31 Y1 U2 U3
python3 "$T/plan.py" "$W/geom.json" "$W/order.json"
MAXRIP=0 python3 "$T/router.py" "$W/geom.json" "$W/order_trunk.json" "$W/trunk.json" "$W/pre.json" | grep -E "done|FAIL"
python3 -c "
import json;a=json.load(open('$W/pre.json'));b=json.load(open('$W/trunk.json'))
a['tracks']+=b['tracks'];a['vias']+=b['vias'];json.dump(a,open('$W/pre.json','w'))"
python3 "$T/router.py" "$W/geom.json" "$W/order.json" "$W/routes.json" "$W/pre.json"
