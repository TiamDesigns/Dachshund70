# Dachshund70 wired plate, FR4 art edition

A dressed-up version of the wired switch plate (`hardware/Dachshund70-Wired-Plate/`, v06), ordered from JLC as a
plain 2-layer 1.6 mm FR4 PCB with **white solder mask, black silkscreen and ENIG**. The switch and stabiliser
cutouts and the outline are the v06 plate's. Since v05 the **gasket branches differ** (tuned for FR4, see "Flex and
gaskets") and there are flex-cut slots, so the case's sock pockets for this plate are not the polycarbonate plate's.

Both sides get a gold accent ring round every switch and stabiliser cutout (0.25 mm from the cut; JLC's minimum
copper-to-routed-edge is 0.2 mm), the pinstripe and the branch art. The logos are on the top only:

- **Pinstripe:** a 0.4 mm gold line 0.26 mm inside the whole outline, round every gasket branch and slot.
- **Branches:** a paw print where each branch's neck meets the plate, and a trail of gold dots along both arms,
  shrinking from 0.62 to 0.36 mm, that stops 1 mm short of the sock.
- **Doghouse Boards logo**, left of the spacebar's switch: its own house-shaped badge, the same height and visual
  weight as the Tiam Designs tile: black silkscreen roof and walls, a negative-space line under the eaves and an
  arched negative-space door, and a gold bone on the gable; "DOGHOUSE / BOARDS" in black Inter with a gold rule
  between the words.
- **Tiam Designs logo**, right of the spacebar's switch: the tile mark (`tiamdesigns-mark-on-light.svg`) redone for
  FR4: the tile in black silkscreen, the T as negative space (white mask) and the two slashes as gold traces, and "TIAM / DESIGNS" set the
  same way as the Doghouse wordmark.

The logos sit under the spacebar, so they show with the keycaps off, like most plate art.

"Gold" is exposed copper: F.Cu with the solder mask opened 0.05 mm inside it, as for the switch rings. All copper
stays 0.25 mm from every routed edge. Silkscreen only sits on mask, 0.1 mm clear of any gold. Text is Inter
(SemiBold, 2.0 mm and 1.28 mm caps; each logo's mark is 10 mm tall), baked into polygons, so the board files don't need the font.
DRC clean (KiCad 10.0.8).

## Flex and gaskets (v05)

Chosen from a plate FEA (Kirchhoff plate, Morley triangles; FR4 E 20 GPa, 1.6 mm; the mainboard under the keys
counted as a second 1.6 mm layer coupled through the switches; each silicone sock a 70 N/mm spring on its prong;
branch arms, necks and prongs meshed with the plate). The measure is how far a key moves under 1 N on it.

| | v06 branches (12 mm arms) | v05 branches | v05 branches + relief slots |
| --- | --- | --- | --- |
| mean deflection | 84 µm/N | 121 µm/N | 124 µm/N |
| spread (coefficient of variation) | 30 % | 10 % | 10 % |
| softest / stiffest key | 199 / 48 | 162 / 86 | 169 / 87 |
| first modes | 94, 109, 143 Hz | 69, 96, 131 Hz | 69, 95, 129 Hz |

- **Branches** (`branches.json`): the left nubs move 10 mm out (x 64.25 → 54) so their outer socks prop the free
  left end; arms are 24 mm except the outer-left (12), back-right outer (15, the encoder notch) and front-right
  outer (12). Longer arms are what makes it bouncy and even: the stiff keys used to be the ones next to a neck.
- **Arm strength:** a 10 N press on the worst key bends an arm to about 118 MPa at its root; FR4's flexural
  strength is about 400 MPa (safety factor about 3.5). Arms stay 2.8 mm wide (the sock's pocket).
- **Flex cuts:** short 1 mm relief slots (about 38 mm) in the row gap next to each gasket neck, F-row gap at the
  back and the bottom-row gap at the front (Tiam chose these). A search over 220 candidate slot positions found no
  cut that evens the feel out further, and long row cuts from the edges (the common style) make the ends up to 3×
  softer than the middle. Slots stay 1.6 mm from every cutout, so the gold rings keep their clearance, and at least 2 mm from the
  plate's edge (`SLOT_MIN_WEB`; `gen_plate.py` refuses a slot that comes closer).
- The polycarbonate plate keeps v06's branches: PC is about 9× softer than FR4, so 24 mm arms would be far too
  floppy there.

The plain plate is regenerated with these branches by `gen_plate.py` (`PLATE_BRANCHES`), then dressed.

## Regenerating

`Dachshund70-Wired-Plate-FR4.kicad_pcb` is generated: `gen_fr4_art.py` first runs `gen_plate.py` on the wired
mainboard with `branches.json`, then adds the artwork. Don't edit it by hand: change the
parameters at the top of `gen_fr4_art.py` and rerun it with KiCad's Python from the repo root, with Inter installed
(rsms.me/inter, OFL):

    "C:/Program Files/KiCad/10.0/bin/python.exe" hardware/Dachshund70-Wired-Plate-FR4/gen_fr4_art.py

Rerun it whenever the plain plate is regenerated.

## Ordering at JLCPCB

`python hardware/export_fab.py <out> Dachshund70-Wired-Plate-FR4` writes `Dachshund70-Wired-Plate-FR4-v08-gerbers.zip`
(bump the tag in `TAGS` for each new export). Order it as a standard PCB: 2 layers, FR4, 1.6 mm, solder mask
**white**, silkscreen black, surface finish **ENIG** (HASL would
leave the art lumpy and silver), no assembly, Remove Order Number: **Specify a location** (the JLCJLCJLCJLC marker on the back, in the
F-row gap, is the only thing on the back). The board is 314 × 131 mm with no holes but the cutouts.

STEP: `hardware/step/Dachshund70-Wired-Plate-FR4-v08.step`.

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
