# Dachshund100 switch plate

A 1.5 mm polycarbonate plate for the 100-key Dachshund100, gasket-mounted on 20 silicone socks.

`Dachshund100-Plate.kicad_pcb` is generated: change the parameters at the top of `gen_plate.py` and rerun it
with KiCad's Python from the repo root (`python hardware/Dachshund100-Plate/gen_plate.py`). It reads the key
layout from `hardware/Dachshund100/tools/layout.py`, the same file the mainboard is generated from, so the two
can't drift apart. Exports (version bumped on every export):

- `Dachshund100-Plate-v01.dxf`: the cut outline (Edge.Cuts), in mm
- `hardware/step/Dachshund100-Plate-v01.step`: the plate as a 1.5 mm solid

## Geometry

- **Outline:** 363.95 × 116.3 mm (the key grid plus 1 mm), R1.5 corners.
- **Switches:** 100 cutouts, 14 × 14 mm, R0.5 corners (a cutter can't make a sharp inside corner).
- **Stabilizers:** 7.0 mm wide, 6.5 mm above to 8.2 mm below the key centre, for PCB-mount (screw-in)
  stabilizers: 2u on Backspace, Enter and left Shift, and vertical 2u on numpad + and numpad Enter;
  6.25u on the spacebar. There is only one bottom row (6.25u spacebar).

## Gaskets

20 socks (8 × 5 mm, 2.8 × 6.5 mm pocket) on 10 T-shaped nubs. Each nub leaves the plate edge as a 6 mm neck
and splits into two arms that run along the edge, 2 mm away from it; each arm ends in a prong the sock
slides over. A branch (arm + prong) is 12 mm. The slot between arm and plate ends in a full round, and the
neck, shoulders and prongs are filleted, so nothing has a sharp inside corner to crack from.

Nub positions: four on the back edge and four on the front edge, evenly spaced with the outer socks about
20 mm from the corners (x = 55.5, 152.5, 249.5, 346.5 mm), and one centred on each end.

### Even feel (`flex_model.py`)

A grillage model of the plate + PCB stack on a 2 mm grid (bending stiffness dominated by the PCB), with the
socks as 10 N/mm springs. Run `python flex_model.py --chosen` for the numbers of this layout.

| Layout | Deflection per N | Softest / stiffest key |
| --- | --- | --- |
| 4 back + 4 front + 1 each end (chosen) | 0.036 to 0.068 mm | 1.9× |
| 5 back + 5 front, none on the ends | | 3.6× |

The softest keys are the corners (Esc, PgDn, LCtrl, Down); the stiffest are next to a sock (numpad +, Tab,
Caps, LWin). One key press puts at most 51% of its force on one sock.

### Branch strength

The arm is a 4.5 mm wide, 1.5 mm thick cantilever, 9.5 mm from the neck to the sock's centre. Root stress
σ = 6·F·a / (b·t²) with a stress concentration of about 1.4 at the filleted root:

- A hard 1.5 N key press puts about 0.77 N on one sock: about 6 MPa peak, under polycarbonate's
  fatigue limit (about 10 MPa), so typing never fatigues the branches.
- 5 N pushed on one sock (handling, assembly) gives about 40–44 MPa, under polycarbonate's 60 MPa yield.
- The neck sees about 3.6 MPa per N in bending and 3.3 MPa per N in torsion.

Have it CNC-routed rather than laser cut: a laser leaves micro-cracks along the cut edge of polycarbonate,
which is where a branch would break.
