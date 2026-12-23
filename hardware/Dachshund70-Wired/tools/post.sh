#!/bin/sh
# Puts router output on the board: merge with the fixed copper, prune dead ends, add tracks and vias,
# pour GND on both layers, one via per cut-off pour island, refill, DRC, drop dangling vias, DRC again.
# usage: tools/post.sh <routes.json>   (geom.json and pre.json in $W, default /tmp/work; PRE another fixed-copper file; board $B, default the mainboard;
# $FIXED: the copper prune must keep even where its ends touch nothing, default pre.json)
set -e
W=${W:-/tmp/work}; T="$(cd "$(dirname "$0")" && pwd)"; B=${B:-"$T/../Dachshund70-Wired.kicad_pcb"}
q(){ grep -v -e handler -e leak || true; }
python3 -c "
import json,sys;a=json.load(open('${PRE:-$W/pre.json}'));b=json.load(open(sys.argv[1]))
json.dump({'tracks':a['tracks']+b['tracks'],'vias':a['vias']+b['vias']},open('$W/r_all.json','w'))" "$1"
python3 "$T/snap.py" "$W/geom.json" "$W/r_all.json"
python3 "$T/smooth.py" "$W/geom.json" "$W/r_all.json" "$W/r_all.json"
python3 "$T/prune_json.py" "$W/geom.json" "$W/r_all.json" "$W/r_pruned.json" "${FIXED:-${PRE:-$W/pre.json}}"
kpy python3 "$T/apply_routes.py" "$B" "$W/r_pruned.json" --clear 2>&1 | q
kpy python3 "$T/pour.py" "$B" 2>&1 | q
for k in 1 2 3 4 5 6; do   # one via per cut-off pour area, refilling between passes
  kpy python3 "$T/export_fill.py" "$B" "$W/fill.json" 2>&1 | q
  python3 "$T/stitch_plan.py" "$W/geom.json" "$W/r_pruned.json" "$W/fill.json" "$W/st.json"
  grep -q '"vias": \[\[' "$W/st.json" || break
  kpy python3 "$T/addcu.py" "$B" "$W/st.json" 2>&1 | q
done   # pads still on islands: gnd_link.py, then run this again
[ -z "$STOP" ] || exit 0
kpy python3 "$T/finalfill.py" "$B" 2>&1 | q
# saving the board rewrites the .kicad_pro from KiCad's template (Default 0.2 mm, no Power class): restore it
(cd "$T/.." && git checkout -q Dachshund70-Wired.kicad_pro)
kpy kicad-cli pcb drc --severity-all --schematic-parity --format json -o "$W/drc.json" "$B" >/dev/null 2>&1 || true
kpy python3 "$T/rmvias.py" "$B" "$W/drc.json" 2>&1 | q
kpy kicad-cli pcb drc --severity-all --schematic-parity --format json -o "$W/drc.json" "$B" >/dev/null 2>&1 || true
python3 "$T/drcsum.py" "$W/drc.json"
