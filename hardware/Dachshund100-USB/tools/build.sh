#!/bin/sh
# Regenerates the daughterboard's schematic and unrouted board. Needs Docker with kicad/kicad:10.0 (kpy wrapper)
# and the KiCad 10 symbol libraries Connector, Device and Power_Protection in $SYMLIB (default /tmp/work/symlib;
# copy them out of the image's /usr/share/kicad/symbols).
set -e
cd "$(dirname "$0")/.."
SYMLIB=${SYMLIB:-/tmp/work/symlib}
python3 tools/gen_sch.py "$SYMLIB" ../Dachshund70-Wired/Dachshund70-Wired.kicad_sch Dachshund100-USB.kicad_sch
kpy kicad-cli sch erc --severity-all -o /tmp/work/erc_usb.rpt Dachshund100-USB.kicad_sch | tail -1
kpy kicad-cli sch export netlist --format kicadsexpr -o /tmp/work/usb.net Dachshund100-USB.kicad_sch >/dev/null
python3 tools/empty_board.py ../Dachshund70-Wired/Dachshund70-Wired.kicad_pcb /tmp/work/usb_empty.kicad_pcb
kpy python3 tools/gen_pcb.py /tmp/work/usb_empty.kicad_pcb /tmp/work/usb.net Dachshund100-USB.kicad_pcb 2>&1 | grep -v -e handler -e leak
# saving the board rewrites the project file with the template's rules: put the mainboard's rules back
for e in kicad_pro kicad_dru; do sed 's/Dachshund100/Dachshund100-USB/g' ../Dachshund100/Dachshund100.$e > Dachshund100-USB.$e; done
