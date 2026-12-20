#!/bin/sh
# Regenerates the schematic and the unrouted board from layout.py / circuit.py / place_mcu.json.
# Needs Docker with kicad/kicad:10.0 (kpy wrapper: python with pcbnew) and /tmp/work/symlib (KiCad's
# Connector_Generic_MountingPin and Device symbol libraries copied out of the image).
set -e
cd "$(dirname "$0")/.."
python3 tools/gen_sch.py ../Dachshund70-Wired/Dachshund70-Wired.kicad_sch /tmp/work/symlib/Connector_Generic_MountingPin.kicad_sym Dachshund100.kicad_sch
kpy kicad-cli sch erc --severity-all -o /tmp/work/erc.rpt Dachshund100.kicad_sch | tail -1
kpy kicad-cli sch export netlist --format kicadsexpr -o /tmp/work/d100.net Dachshund100.kicad_sch >/dev/null
kpy python3 tools/gen_pcb.py ../Dachshund70-Wired/Dachshund70-Wired.kicad_pcb /tmp/work/d100.net Dachshund100.kicad_pcb 2>&1 | grep -v -e handler -e leak
