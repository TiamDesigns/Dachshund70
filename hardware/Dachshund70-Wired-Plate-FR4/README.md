# Dachshund70 wired plate, FR4 art edition

A dressed-up version of the wired switch plate (`hardware/Dachshund70-Wired-Plate/`, v06), ordered from JLC as a
plain 2-layer 1.6 mm FR4 PCB with **white solder mask, black silkscreen and OSP** (bare copper art). The
outline is the v06 plate's, with the right edge beside the screen moved 0.4 mm; the switch and stabiliser cutouts are the
mainboard's (rev 3.4: a 6.25u or a 2.25u + 1.75u + 2.25u spacebar). Since v05 the **gasket branches differ** (tuned for FR4, see "Flex and
gaskets") so the case's sock pockets for this plate are not the polycarbonate plate's.

Both sides get a gold accent ring round every switch and stabiliser cutout (0.25 mm from the cut; JLC's minimum
copper-to-routed-edge is 0.2 mm), the pinstripe and the branch art. The logos are on the top only:

- **Pinstripe:** a 0.4 mm gold line 0.26 mm inside the whole outline, round every gasket branch and slot.
- **Branches:** a paw print where each branch's neck meets the plate, and a trail of gold dots along both arms,
  shrinking from 0.62 to 0.36 mm, that stops 1 mm short of the sock.
- **Doghouse Boards logo**, left of the spacebar's middle switch, between the split spacebar's cutouts: its own house-shaped badge, the same height and visual
  weight as the Tiam Designs tile: black silkscreen roof and walls, a negative-space line under the eaves and an
  arched negative-space door, and a gold bone on the gable; "DOGHOUSE / BOARDS" in black Inter with a gold rule
  between the words.
- **Tiam Designs logo**, right of it: the tile mark (`tiamdesigns-mark-on-light.svg`) redone for
  FR4: the tile in black silkscreen, the T as negative space (white mask) and the two slashes as gold traces, and "TIAM / DESIGNS" set the
  same way as the Doghouse wordmark.

The logos sit under the spacebar, so they show with the keycaps off, like most plate art.

"Gold" is exposed copper: F.Cu with the solder mask opened 0.05 mm inside it, as for the switch rings. All copper
stays 0.25 mm from every routed edge. Silkscreen only sits on mask, 0.1 mm clear of any gold. Text is Inter
(SemiBold, 1.5 mm and 1.28 mm caps; each logo stacks its 10 mm mark over the words), baked into polygons, so the board files don't need the font.
DRC clean (KiCad 10.0.8).

## Flex and gaskets (v14)

v14 (Tiam, 2026-12-24) brings the gasket arms 1 mm closer in and fits them round the case's evenly spaced screws (case v68:
KiCad x 19.24, 131.57, 243.90, 356.23 on both rows). Rules: 5.5 mm clear round every screw centre, sock centres at least 11 mm
from a screw's x, no back sock over the hub's right screw opening (KiCad x 215.05 to 224.55), arms at most 20 mm.

- **Eleven gaskets:** five at the back, six at the front, one per arm. A sixth at the back, tried in each stretch between
  screws, crowds the arms and makes the softest key 2.7 to 3.3 times the stiffest.
- **Arms** (`branches.json`): slot 1.0 mm (JLC's smallest unplated slot; was 2.0) and a 0.5 mm notch in the plate behind each
  sock. Arms stick out 3.8 mm (was 4.8), socks 4.9 mm (was 5.9).

| 20 mm arms, plate model as below | v13 | **v14** |
| --- | --- | --- |
| mean deflection | 101 µm/N | **101 µm/N** |
| stiffest / softest key | 71 / 132 (1.85×) | **72 / 128 (1.79×)** |
| spread over all keys | 13.0 % | **10.8 %** |
| arm root stress, 10 N | 92 MPa | **94 MPa** |
| softest key (`\`) at 10 N | 1.32 mm | **1.28 mm** |

Shorter arms are firmer but less even (16 mm: 88 µm/N, 2.17×; 12 mm: 77 µm/N, 2.56×). The thinnest wall is 1.86 mm (was 2.36),
17 MPa at 10 N. Model results only; nothing is measured on a real plate. Study: project files `fab/plate-fr4-flex-study-v04/`.

## Earlier flex study (v09 to v13)

Chosen from a plate FEA (Kirchhoff plate, Morley triangles; FR4 E 20 GPa, 1.6 mm; the mainboard under the keys
counted as a second 1.6 mm layer moving with the plate through the switches, not bonded to it (hotswap sockets);
each silicone sock a 70 N/mm spring on its prong, at the prong positions `gen_plate.py` writes; branch arms, necks
and prongs meshed with the plate). Each key's 1 N load is spread round its cutout's edge, where the switch clips
grip the plate. The measure is how far a key moves under 1 N.

| | v08 (24 mm arms + relief slots) | 20 mm arms, v08 spots | **v09: 20 mm arms, tuned spots** |
| --- | --- | --- | --- |
| mean deflection | 117 µm/N | 101 µm/N | **99 µm/N** |
| softest / stiffest key | 154 / 81 (1.91×) | 144 / 70 (2.07×) | **129 / 69 (1.86×)** |
| arm root stress, 10 N on the worst key | 112 MPa | 106 MPa | **93 MPa** |
| first mode | 69 Hz | 76 Hz | 77 Hz |

- **Branches** (`branches.json`, Tiam, 2026-12-07: v08 had too much flex, arms no longer than needed): arms at most
  20 mm. Back nubs x 49, 170.75, 275.25 (the middle one 7.5 mm right of the old spot, the right one 5 mm), front nubs
  x 49, 178.25, 302.25. Arms (outer, inner): back left 11/20, middle 20/20, right 20 inner, 12 outer; front left
  11/20, middle 20/20, right 16 inner, 11 outer. Positions and per-arm lengths were tuned together (coordinate
  search) for the most even feel at about 100 µm/N.
- **Flex cuts: none.** Tested: 27 slot layouts by the necks and edges, 13 patterns between the switch cutouts (slits
  between every key, brick, alphas only, short slits, row slots bridged every key or two, middle rows, top and bottom
  rows, centre block, end columns, full grid) at 16, 18 and 20 mm arms, and a search over 215 single slot spots.
  None evened the feel out; cuts only add flex (short slits and brick slits 3-10 % without hurting evenness; long
  bridged rows and centre cuts make the middle up to 2.7× softer than the edges).
- **Also no help:** mixing sock firmness by position (under 1 %), 2.0 mm FR4 (stiffer arms, less even), a gasket on
  the left end only (lopsided). Side gaskets on both ends would fix the remaining soft end columns (Caps, Enter)
  but there's no room beside the screen.
- **PCB coupling** is the model's biggest unknown: if the switches tie plate and PCB together harder, every
  option is 20-45 % firmer and a little more even; the ranking doesn't change.
- **Arm strength:** FR4's flexural strength is about 400 MPa (safety factor above 4 at a 10 N slam). Arms stay
  2.8 mm wide (the sock's pocket).
- The polycarbonate plate keeps v06's branches: PC is about 9× softer than FR4.
- Study files (scripts, results, pressure maps): project files `fab/plate-fr4-flex-study-v01..v04/`; they need
  scikit-fem, triangle and shapely, so they aren't in the repo.

The plain plate is regenerated with these branches by `gen_plate.py` (`PLATE_BRANCHES`), then dressed.

## Regenerating

`Dachshund70-Wired-Plate-FR4.kicad_pcb` is generated: `gen_fr4_art.py` first runs `gen_plate.py` on the wired
mainboard with `branches.json`, then adds the artwork. Don't edit it by hand: change the
parameters at the top of `gen_fr4_art.py` and rerun it with KiCad's Python from the repo root, with Inter installed
(rsms.me/inter, OFL):

    "C:/Program Files/KiCad/10.0/bin/python.exe" hardware/Dachshund70-Wired-Plate-FR4/gen_fr4_art.py

Rerun it whenever the plain plate is regenerated.

## Ordering at JLCPCB

`python hardware/export_fab.py <out> Dachshund70-Wired-Plate-FR4` writes `Dachshund70-Wired-Plate-FR4-v14-gerbers.zip`
(bump the tag in `TAGS` for each new export). Order it as a standard PCB: 2 layers, FR4, 1.6 mm, solder mask
**white**, silkscreen black, surface finish **OSP** (Tiam, 2026-12-22: the art shows as bare
copper and may patina; free, where ENIG gold adds about US$21; HASL would leave the art lumpy and silver), no assembly, Mark on PCB: **Remove Mark** (free). JLC no longer offers "Specify a location", so a JLCJLCJLCJLC
marker would be printed as it is; it was taken off the back on 2026-12-22, and v11 on never have it. The board is about 312 × 129 mm with no holes but the cutouts.

STEP: `hardware/step/Dachshund70-Wired-Plate-FR4-v14.step`.

## Versions

v01 (2026-12-07): first FR4 art plate, from plain plate v06 (mainboard rev 3.0).

v02 (2026-12-07, Tiam): both logos 80 % of v01's size (small line now SemiBold to keep its strokes thick enough
for JLC's silkscreen), and the label on the back is gone; only JLC's order-number marker is left there.

v03 (2026-12-07, Tiam): Tiam Designs mark inverted: white silkscreen tile, negative-space T, gold slashes.
v04 (2026-12-07, Tiam): Doghouse Boards mark redrawn to match the Tiam tile: silkscreen tile, negative-space doghouse, gold door.
v05 (2026-12-07, Tiam): gasket branches tuned by FEA (left nubs out 10 mm, 24 mm arms), relief slots by each neck; JLC marker moved to x 108.6. Outline DXF `Dachshund70-Wired-Plate-FR4-outline-v05.dxf`.
v06 (2026-12-07, Tiam): the front-right relief slot ran 0.5 mm under the plate's step beside the arrows (too thin to
route); it now spans x 265.25-303.25, 3.7 mm from the edge. Same simulated feel (122 µm/N, 9.9 % spread).
v07 (2026-12-07, Tiam): white mask with black silkscreen; gold rings 0.25 mm from the cutouts (was 0.45); rings,
pinstripe and branch art repeated on the back (logos front only).
v08 (2026-12-07, Tiam): Doghouse mark gets its own identity (house-shaped badge with a gold bone instead of the Tiam
tile); paws and dot trails centred on each branch's neck, not its arms (the outer branches have unequal arms).
v09 (2026-12-07, Tiam): gasket branches re-tuned for less flex (20 mm arms max, tuned spots: 99 µm/N, 1.86×);
relief slots removed (no flex cuts helped in the re-run study). The case's sock pockets must follow.
v10 (2026-12-12): right edge beside the screen moved 0.4 mm left (KiCad x 306.325), with its pinstripe, because the
real screen module overlapped v09 by 0.1 mm (0.3 mm clear now, 0.1 mm still under the bezel). Edited in the board file; `NOTCH_LEFT` matches for the next regeneration.
v11: the JLC marker text removed; OSP instead of gold from 2026-12-22. v12 was only an order-file export, since deleted.
v13 (2026-12-22, Tiam): cutouts for the split spacebar beside the 6.25u one (mainboard rev 3.4): two more switch cutouts and
two more stabiliser slots; the outer slots moved 0.04 mm. Logos stacked and narrower to fit between them. Outline and
branches unchanged, so the case's sock pockets are too. The v09 plate model gives 100 µm/N mean, 130 / 70 (1.87×), the same
93 MPa at the arm roots, and 87 MPa at most round the spacebar (80 before) at 10 N; moving the front middle branch
(x 165.8, 170) gains nothing.
v14 (2026-12-24, Tiam): gasket arms 1 mm closer in, eleven separate arms round the case's evenly spaced screws (see "Flex and
gaskets"). Switch and stabiliser cutouts, logos and the plate's body are unchanged. Needs case v68 or later.
