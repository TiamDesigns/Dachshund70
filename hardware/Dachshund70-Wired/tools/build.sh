#!/bin/sh
# Regenerates the schematic and the unrouted board from layout.py / circuit.py / place_mcu.json.
# Needs Docker with kicad/kicad:10.0 (kpy wrapper: python with pcbnew) and /tmp/work/symlib (KiCad's
# Connector_Generic_MountingPin and Device symbol libraries copied out of the image). The schematic's own
# lib_symbols are the symbol source, so it reads the previous Dachshund70-Wired.kicad_sch ($SRC to override).
set -e
cd "$(dirname "$0")/.."
SRC=${SRC:-Dachshund70-Wired.kicad_sch}; TPL=${TPL:-Dachshund70-Wired.kicad_pcb}
cp "$SRC" /tmp/work/sym_src.kicad_sch; cp "$TPL" /tmp/work/tpl.kicad_pcb
python3 tools/gen_sch.py /tmp/work/sym_src.kicad_sch /tmp/work/symlib/Connector_Generic_MountingPin.kicad_sym Dachshund70-Wired.kicad_sch
kpy kicad-cli sch erc --severity-all -o /tmp/work/erc.rpt Dachshund70-Wired.kicad_sch | tail -1
kpy kicad-cli sch export netlist --format kicadsexpr -o /tmp/work/wired.net Dachshund70-Wired.kicad_sch >/dev/null
kpy python3 tools/gen_pcb.py /tmp/work/tpl.kicad_pcb /tmp/work/wired.net Dachshund70-Wired.kicad_pcb 2>&1 | grep -v -e handler -e leak
git checkout -q Dachshund70-Wired.kicad_pro   # the board save rewrites it from the template
