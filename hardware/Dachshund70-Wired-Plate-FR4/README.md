# Dachshund70 wired plate, FR4 art edition

A dressed-up version of the wired switch plate (`hardware/Dachshund70-Wired-Plate/`, v06), ordered from JLC as a
plain 2-layer 1.6 mm FR4 PCB with **black solder mask, white silkscreen and ENIG**. The outline, every switch and
stabiliser cutout, the gasket branches and the sock marks are the v06 plate's, unchanged, so this plate, the plain
FR4 plate and a polycarbonate plate cut from `Dachshund70-Wired-Plate-outline-v06.dxf` all fit the same case.

On top of v06's gold accent ring round every switch and stabiliser cutout, the top side gets:

- **Pinstripe:** a 0.4 mm gold line 0.41 mm inside the whole outline, round every gasket branch and slot.
- **Branches:** a paw print where each branch's neck meets the plate, and a trail of gold dots along both arms,
  shrinking from 0.62 to 0.36 mm, that stops 1 mm short of the sock.
- **Doghouse Boards logo**, left of the spacebar's switch: the partner of the Tiam Designs tile (same tile shape and
  size), white silkscreen with the doghouse as negative space and its arched door as a gold trace, and
  "DOGHOUSE / BOARDS" in white Inter with a gold rule between the words.
- **Tiam Designs logo**, right of the spacebar's switch: the tile mark (`tiamdesigns-mark-on-light.svg`) redone for
  FR4: the tile in white silkscreen, the T as negative space (black mask) and the two slashes as gold traces, and "TIAM / DESIGNS" set the
  same way as the Doghouse wordmark.

The logos sit under the spacebar, so they show with the keycaps off, like most plate art.

"Gold" is exposed copper: F.Cu with the solder mask opened 0.05 mm inside it, as for the switch rings. All copper
stays 0.41 mm from every routed edge. Silkscreen only sits on mask, 0.1 mm clear of any gold. Text is Inter
(SemiBold, 2.0 mm and 1.28 mm caps; each logo's mark is 10 mm tall), baked into polygons, so the board files don't need the font.
DRC clean (KiCad 10.0.8).

## Regenerating

`Dachshund70-Wired-Plate-FR4.kicad_pcb` is generated from the plain plate. Don't edit it by hand: change the
parameters at the top of `gen_fr4_art.py` and rerun it with KiCad's Python from the repo root, with Inter installed
(rsms.me/inter, OFL):

    "C:/Program Files/KiCad/10.0/bin/python.exe" hardware/Dachshund70-Wired-Plate-FR4/gen_fr4_art.py

Rerun it whenever the plain plate is regenerated.

## Ordering at JLCPCB

`python hardware/export_fab.py <out> Dachshund70-Wired-Plate-FR4` writes `Dachshund70-Wired-Plate-FR4-v04-gerbers.zip`
(bump the tag in `TAGS` for each new export). Order it as a standard PCB: 2 layers, FR4, 1.6 mm, solder mask
**black** (matte black looks closest to the references), silkscreen white, surface finish **ENIG** (HASL would
leave the art lumpy and silver), no assembly, Remove Order Number: **Specify a location** (the JLCJLCJLCJLC marker on the back, under the
number row, is the only thing on the back). The board is 314 × 131 mm with no holes but the cutouts.

STEP: `hardware/step/Dachshund70-Wired-Plate-FR4-v04.step`.

## Versions

v01 (2026-12-07): first FR4 art plate, from plain plate v06 (mainboard rev 3.0).

v02 (2026-12-07, Tiam): both logos 80 % of v01's size (small line now SemiBold to keep its strokes thick enough
for JLC's silkscreen), and the label on the back is gone; only JLC's order-number marker is left there.

v03 (2026-12-07, Tiam): Tiam Designs mark inverted: white silkscreen tile, negative-space T, gold slashes.
v04 (2026-12-07, Tiam): Doghouse Boards mark redrawn to match the Tiam tile: silkscreen tile, negative-space doghouse, gold door.
