# Dachshund70 encoder module

The roller encoder on its own small board, cabled to the mainboard. Introduced with mainboard Rev 1.1,
which no longer carries the encoder. KiCad 10 project, 2 layers, 1.6 mm FR4.

**Rev 4.1 (2026-12-05):** rev 4.0 didn't fit under the smaller EC10E encoder cover, so the board is redrawn to the
cover's stand-in board. It is now an L: an 8.0 × 22.0 mm block under the encoder (KiCad x 99.485 to 107.475,
y 80 to 102) and a 6.6 mm arm along the back edge out to x 124.395 that carries J1 on its underside, under the knob.
R1.5 outer corners. SW1 at (103.175, 91.0) rotated −90 (pins C, B, A at y 88.5, 91.0, 93.5; bore face at x 106.175).
M2 holes at (103.975, 82.695) and (103.975, 99.295). J1 at (119.395, 83.3), same orientation and pinout. A GND via at
(102.5, 86.4) ties the pour pocket between ENC_B and SW1. Case position: x_case = x_KiCad + 31.605,
y_case = 141.725 − y_KiCad. The knob's lowest point clears the arm's top face by about 0.6 mm at the arm's inner edge.
STEP `Dachshund70-Encoder-v07.step`, fab `Dachshund70-Encoder-rev4.1-v01-*`. DRC 0, parity clean.

**Rev 4.0 (2026-12-05, superseded by rev 4.1):** Tiam wanted the knob at least as wide as its cover, so SW1 becomes the **Alps EC10E1220501**
mouse-wheel encoder (JLC/LCSC C160889, 2,610 in stock on 2026-12-05): 24 detents, 12 pulses (2 steps per detent),
mounted upright with its axis 9 mm above the board, only 4.4 mm thick along the axis. It has no shaft: the knob's
own hex axle (2.98 across corners, 1.7 deep) plugs into its bore, and the axle's other end needs a bearing in the case.
No push switch, so J1 pins 1 (ENC_SW) and 5 (COL14) are unused again. Footprint
`Dachshund70:RotaryEncoder_Alps_EC10E_Horizontal_H9mm` (in the board), at (112.3, 92.5) rotated −90: the bore's face
is at x 115.3, toward +x (the knob side). J1 and the two M2 holes stay where rev 3.0 had them. 3D model:
`../3dmodels/Alps_EC10E1220501_standin.step` (dimensioned stand-in). STEP `Dachshund70-Encoder-v06.step`, fab
`Dachshund70-Encoder-rev4.0-v01-*`. ERC 0, DRC 0, parity clean.

**Rev 3.0 (2026-12-04, superseded by rev 4.0):** Tiam asked for parts JLC stocks. The PEC09-2225F-N0012 isn't stocked anywhere at JLC (no
switchless PEC09 is), so SW1 is now the **Bourns PEC09-2320F-S0015** (JLC/LCSC C22402590, 132 in stock on
2026-12-04, about $6): the same 9 mm PEC09 body and A/C/B pin row, with **30 detents and 15 pulses** (still half a
quadrature cycle per click: 2 steps per detent), a **20 mm** flatted shaft (Ø6, D-flat 4.5) on a **7 mm** M7 bushing,
and a 0.5 mm push switch. The switch makes the body 13.3 mm deep (was 7.05), so the case's encoder cover and opening
grow about 2 mm to the left. The switch is wired: S1 to COL14 (J1 pin 5), S2 to ENC_SW (J1 pin 1), which the mainboard
reads as the row 0 / col 14 key through D114. J1 moves to the back edge (its old place is under the switch pins).
3D model: `../3dmodels/Bourns_PEC09-2x20F-S_standin.step` (dimensioned stand-in; the 10 mm flat length is approximate).

**Rev 2.1 (2026-12-04):** the two M2 holes move in under the separate drop-in encoder cover (below).

**Rev 2.0 (2026-12-04, superseded by rev 3.0 above):** a 9 mm Bourns PEC09 replaces the 12 mm PEC12R so the case's encoder dome can be
machined from aluminium as part of the top shell (the PEC12R's square body came within 0.43 mm of the
Ø19.2 dome's outside, leaving no room for a wall). The board is smaller and the push switch is gone.

- **Encoder:** SW1, Bourns PEC09-2225F-N0012: shaft parallel to the board, 24 detents, 12 pulses per turn
  (half a quadrature cycle per click, so the firmware's steps per detent is 2), 25 mm flatted shaft (Ø6, D-flat
  4.5 across), M7 × 0.75 bushing, **no push switch** (the S/T switch versions are 13.3/12.05 deep and don't fit
  under the dome). Footprint `Rotary_Encoder:RotaryEncoder_Bourns_Horizontal_PEC09-2xxxF-Nxxxx`; 3D model is a
  dimensioned stand-in (`../3dmodels/Bourns_PEC09-2x25F-N_standin.step`). No LCSC listing and long lead times
  (no authorised stock seen on 2026-12-03; 14 to 23 weeks quoted for nearby variants), so order early and solder
  by hand.
- **Cable port:** J1, JST SH 1.0 mm, 5 pins, side entry (SM05B-SRSS-TB), on the **bottom** side, same pinout as
  before so the mainboard and the reversed 5-wire cable are unchanged. Rev 2.x had its mouth facing +u with pins 1
  and 5 unused; rev 3.0 turns it to face the front edge and uses pins 1 and 5 for the push switch.
- **Nothing else.** The 10 nF debounce capacitors on A and B stay on the mainboard.

| J1 pin (module) | Net | Encoder pad |
| --- | --- | --- |
| 1 | ENC_SW | S2 (switch) |
| 2 | ENC_B | B |
| 3 | GND | C (common) |
| 4 | ENC_A | A |
| 5 | COL14 | S1 (switch) |

## Geometry (rev 3.0; rev 4.1 values are above)

Module coordinates: u runs along the shaft, toward the knob; v runs across it; (0, 0) is the board's
front-left corner. Z is measured up from the PCB's top face. In the KiCad file the board spans x 100.0 to
116.2, y 80.0 to 102.0.

- Outline 16.2 (u) × 22.0 (v) mm, 1.5 mm corner radius.
- Encoder pads A, C, B at u = 10.2, v = 13.5, 11.0, 8.5; switch pads S1, S2 at u = 3.95, v = 13.5, 8.5. Body rear
  face u ≈ 1.9, front face u = 15.2 (1.0 mm in from the right edge), M7 bushing 7 mm on from there, shaft tip at
  u = 35.2 (rev 2.x: 7.05 deep body, 10 mm bushing, tip at u = 40.2). Shaft axis at
  v = 11.0 and 6.5 mm above the PCB top (the datasheet's mounting-surface height).
- Two M2 holes (2.2 mm) at (5.4, 3.52) and (5.4, 18.42) (rev 2.0: (2.5, 2.7) and (2.5, 19.3)). The board hangs
  from the encoder cover, a separate CNC aluminium part in the accent colour that drops into the top shell and is
  screwed to it from inside (2 × M2 × 6 countersunk). Two M2 × 5 socket-head screws go up from below into Ø1.6
  tapped holes in the cover; the heads clear J1's mounting pads by 1.3 mm. The cover's end wall has a 7.1 mm slot
  that locates the PEC09's M7 bushing, so the knob is centred by the cover, not by these holes. Fit the cover
  and its screws first, then this board.
- J1 (bottom side) at the back edge: pads at v = 5.45, u = 9.3 (pin 1) to 13.3 (pin 5), mounting pads at v 1.58,
  u 8.0 and 14.6; the plug goes in from the front (v = 0) edge, 0.7 mm in from it. COL14 crosses to the top side by a via
  at (13.3, 6.4). Rev 2.x had J1 on the left edge.
- In the case (Fusion "Dachshund70 case rev2", 2026-12-04) the board's left edge is at case x 128.8, 0.33 mm
  from the plate, and its underside is 4.9 mm above the mainboard; the cover rail of rev 1.x is gone.

## Status

ERC 0, DRC 0 (kicad-cli 10, with schematic parity; run as a user with KiCad's library tables, or root shows
two "library not in configuration" warnings). STEP: `hardware/step/Dachshund70-Encoder-v07.step`.
Not ordered, made or fitted. Rev 1.x (PEC12R-2230F-S0024, 22.5 × 22.0, push switch) is in git history and
`hardware/step/Dachshund70-Encoder-v01.step`.
