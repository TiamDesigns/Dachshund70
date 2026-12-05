#!/bin/sh
# Routes the daughterboard with the mainboard's grid router and pours GND (tools in ../Dachshund100/tools).
# usage: tools/route.sh   (scratch files in $W, default /tmp/work/usb)
set -e
D="$(cd "$(dirname "$0")/.." && pwd)"; T="$D/../Dachshund100/tools"; W=${W:-/tmp/work/usb}; mkdir -p "$W"
kpy python3 "$T/export_geom.py" "$D/Dachshund100-USB.kicad_pcb" "$W/geom.json" 2>&1 | grep pads
echo '[["/USB_DN",null,null],["/USB_DP",null,null],["GND",["U1","C1"],null],["/CC1",null,null],["/CC2",null,null],["VBUS",null,null]]' > "$W/plan.json"
python3 -c "import json,sys; d=json.load(open(sys.argv[1])); d.pop('_note'); json.dump(d, open(sys.argv[2], 'w'))" "$D/tools/pre.json" "$W/pre.json"
python3 "$T/router.py" "$W/geom.json" "$W/plan.json" "$W/r.json" "$W/pre.json" | tail -1
W="$W" B="$D/Dachshund100-USB.kicad_pcb" sh "$T/post.sh" "$W/r.json"
