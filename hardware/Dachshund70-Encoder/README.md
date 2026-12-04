# Dachshund70 encoder module

The roller encoder on its own small board, cabled to the mainboard. Introduced with mainboard Rev 1.1,
which no longer carries the encoder. KiCad 10 project, 2 layers, 1.6 mm FR4.

**Rev 2.1 (2026-12-04):** the two M2 holes move in under the separate drop-in encoder cover (below).

**Rev 2.0 (2026-12-04):** a 9 mm Bourns PEC09 replaces the 12 mm PEC12R so the case's encoder dome can be
machined from aluminium as part of the top shell (the PEC12R's square body came within 0.43 mm of the
Ø19.2 dome's outside, leaving no room for a wall). The board is smaller and the push switch is gone.

- **Encoder:** SW1, Bourns PEC09-2225F-N0012: shaft parallel to the board, 24 detents, 12 pulses per turn
  (half a quadrature cycle per click, so the firmware's steps per detent is 2), 25 mm flatted shaft (Ø6, D-flat
  4.5 across), M7 × 0.75 bushing, **no push switch** (the S/T switch versions are 13.3/12.05 deep and don't fit
  under the dome). Footprint `Rotary_Encoder:RotaryEncoder_Bourns_Horizontal_PEC09-2xxxF-Nxxxx`; 3D model is a
  dimensioned stand-in (`../3dmodels/Bourns_PEC09-2x25F-N_standin.step`). No LCSC listing and long lead times
  (no authorised stock seen on 2026-12-03; 14 to 23 weeks quoted for nearby variants), so order early and solder
  by hand.
- **Cable port:** J1, JST SH 1.0 mm, 5 pins, side entry (SM05B-SRSS-TB), on the **bottom** side, its mouth facing
  +u (toward the shaft), same pinout as before so the mainboard and the reversed 5-wire cable are unchanged.
  Pins 1 (ENC_SW) and 5 (COL14) are now unused. Trim the encoder's pins to 0.5 mm or less on the bottom: the
  cable runs right under them.
- **Nothing else.** The 10 nF debounce capacitors on A and B stay on the mainboard.

| J1 pin (module) | Net | Encoder pad |
| --- | --- | --- |
| 1 | (unused, was ENC_SW) | |
| 2 | ENC_B | B |
| 3 | GND | C (common) |
| 4 | ENC_A | A |
| 5 | (unused, was COL14) | |

## Geometry

Module coordinates: u runs along the shaft, toward the knob; v runs across it; (0, 0) is the board's
front-left corner. Z is measured up from the PCB's top face. In the KiCad file the board spans x 100.0 to
116.2, y 80.0 to 102.0.

- Outline 16.2 (u) × 22.0 (v) mm, 1.5 mm corner radius.
- Encoder pads A, C, B at u = 10.2, v = 13.5, 11.0, 8.5. Body rear face u ≈ 8.15, front face u = 15.2
  (1.0 mm in from the right edge), M7 bushing 10 mm on from there, shaft tip at u = 40.2. Shaft axis at
  v = 11.0 and 6.5 mm above the PCB top (the datasheet's mounting-surface height).
- Two M2 holes (2.2 mm) at (5.4, 3.52) and (5.4, 18.42) (rev 2.0: (2.5, 2.7) and (2.5, 19.3)). The board hangs
  from the encoder cover, a separate CNC aluminium part in the accent colour that drops into the top shell and is
  screwed to it from inside (2 × M2 × 6 countersunk). Two M2 × 5 socket-head screws go up from below into Ø1.6
  tapped holes in the cover; the heads clear J1's mounting pads by 1.3 mm. The cover's end wall has a 7.1 mm slot
  that locates the PEC09's M7 bushing, so the knob is centred by the cover, not by these holes. Fit the cover
  and its screws first, then this board.
- J1's pad row at u = 1.6, v = 9 (pin 1) to 13 (pin 5); its body runs to u ≈ 6.1 and its mounting pads are at
  u ≈ 5.5, v 7.7 and 14.3.
- In the case (Fusion "Dachshund70 case rev2", 2026-12-04) the board's left edge is at case x 128.8, 0.33 mm
  from the plate, and its underside is 4.9 mm above the mainboard; the cover rail of rev 1.x is gone.

## Status

ERC 0, DRC 0 (kicad-cli 10, with schematic parity; run as a user with KiCad's library tables, or root shows
two "library not in configuration" warnings). STEP: `hardware/step/Dachshund70-Encoder-v04.step`.
Not ordered, made or fitted. Rev 1.x (PEC12R-2230F-S0024, 22.5 × 22.0, push switch) is in git history and
`hardware/step/Dachshund70-Encoder-v01.step`.
