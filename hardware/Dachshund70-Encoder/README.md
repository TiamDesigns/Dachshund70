# Dachshund70 encoder module

The roller encoder on its own small board, cabled to the mainboard. Introduced with mainboard Rev 1.1,
which no longer carries the encoder. KiCad 10 project, 2 layers, 1.6 mm FR4.

**Rev 5.5 (2026-12-22): bare board.** JLC only assembles one side of a board affordably, and this was the only board with
parts on both sides; the PEC09 is hand-soldered anyway. So J1 (the JST SH on the bottom) is now **3 solder pads** on the
bottom, 2.4 x 1.4 mm at 2.5 mm pitch, labelled A, G and B, at (99.2, 89.845 / 92.345 / 94.845). Nothing is assembled:
order a bare PCB (no BOM or CPL) and hand-solder the PEC09 and 3 wires.
- Wiring: plug a ready-made JST SH cable into the mainboard's J5, cut it to length and solder three wires. Mainboard rev
  3.4 has a 6-pin J5 (the same cable as the hub's): pin 2 (ENC_A) to A, pin 3 (ENC_B) to B, pin 4 (GND) to G; 1, 5 and 6
  aren't used. Up to rev 3.3 J5 had 5 pins: 2 (ENC_A) to A, 3 (GND) to G, 4 (ENC_B) to B. If the knob counts the wrong way,
  swap A and B. One cable cut in half does two boards.
- The left edge moved in 1.2 mm (x 95.2 to **96.4**), so the board is 12.5 x 20.8 mm and clears the FR4 art plate in
  case rev4-v8. The two signal traces run straight from their vias to the pads.
- Schematic: J1 is a 3-pin connector (pin 1 ENC_B, 2 GND, 3 ENC_A) on the same wires; footprint
  `Dachshund70:WirePads_1x03_P2.50mm_SMD`, drawn in the board (the library isn't installed, hence a DRC/ERC warning).
- Checks: DRC 0 errors, 0 unconnected, schematic parity clean; ERC 0 errors. Fab file
  `../fab/Dachshund70-Encoder-rev5.5-v01-gerbers.zip`, STEP `../step/Dachshund70-Encoder-rev5.5.step`.

**Rev 5.4 (2026-12-22):** the case (rev4-v6, resin) now holds this board with two M2 x 3 brass inserts, so both
holes are M2 (Ø2.2, non-plated), each moved so the insert keeps at least 0.8 mm of resin round it:
- H1: the M3 hole at (104.595, 85.095) became an M2 hole at **(104.595, 83.905)**, 1.19 mm toward the back edge.
- H2: (104.595, 99.945) to **(104.595, 100.545)**, 0.6 mm toward the front edge. At the old place its insert broke
  into the case's encoder well, next to the PEC09 body.
- The front edge moved 0.6 mm out (y 102.2 to **102.8**), so the board is 13.7 x 20.8 mm and H2 keeps 1.15 mm to the
  edge. The ground zones were extended to match.
Screws: 2 x M2 x 5 pan head, from below. The rev 5.3 file had a second, stale copy of the board appended after the
end of the real one: duplicate H2, SW1 and J1, the old rev 5.1 L-shaped outline and its zones. KiCad ignored it. That
copy is gone, the zones are refilled, and the 3 GND vias that showed as unconnected now connect.
Checks: DRC 0 errors and 0 unconnected; the warnings are only clipped silkscreen and J1's library copy. Schematic
parity is clean (J1's description synced) and ERC shows 0. Fab files are `../fab/Dachshund70-Encoder-rev5.4-v01-*`
and the STEP is `../step/Dachshund70-Encoder-rev5.4.step`.
The art-plate overlap is fixed in rev 5.5.

**Rev 5.0 (2026-12-06):** Tiam dropped the EC10E (its knob needs a bearing at the far end) for the simplest
knob: held on the encoder's own shaft only. The JLC-stocked PEC09 with a push switch (rev 3.0) is 13.3 mm deep, so
its cover would take 15.2 of the 28.5 mm opening and leave a 12.7 mm knob gripping 5.7 mm of shaft. Tiam chose the
**switchless Bourns PEC09-2220F-N0012**: 24 detents, 12 pulses (2 steps per detent), 20 mm D shaft (Ø6, 4.5 flat,
12 mm long), M7 × 0.75 bushing 7 mm long, body 7.05 deep. JLC doesn't stock it (no LCSC number), so it is
**hand-soldered**: leave SW1 out of the JLC order (its BOM row has no LCSC number) and order it from Digi-Key or
Mouser. Cut the shaft to 19.0 mm from the mounting face; the knob grips 10.7 mm of the flat. No push switch, so J1
pins 1 and 5 stay unused.

- Outline 9.45 (x) × 19.0 (y): KiCad x 99.475 to 108.925, y 82.845 to 101.845. Back corners R1.5, front corners R0.8
  (J1's mounting pads need the room). Front = larger KiCad y.
- SW1 at (103.375, 94.845), rotation 0 (pads A, C, B at y 94.845, 92.345, 89.845; shaft axis over C, 6.5 above
  the board; mounting face at x 108.425, shaft toward +x). Model `../3dmodels/Bourns_PEC09-2x20F-N_standin.step`.
- M2 holes (Ø2.2, for 2 × M2 × 5 up into the cover) at (102.195, 85.595) and (106.995, 85.595), on the back side.
- J1 on the bottom at (104.375, 98.495), rotation 180, mouth facing the front edge; pin 4 (ENC_A) sits right under
  SW1's pad A. Pins 2 (ENC_B) and 3 (GND) are routed on B.Cu; a GND via ties the top pour in.
- In the case (Fusion "Dachshund70 case rev2", 2026-12-06): board x 131.08 to 140.53 (x_case = x_KiCad + 31.605),
  shaft axis y 48.947 z 27.198, mounting face x 140.03, screw holes at case x 133.8 / 138.6, y 56.13. Cover v8 is
  8.90 wide (x 132.08 to 140.98) and the knob 19.00 (x 141.28 to 160.28), with 0.30 gaps; nothing collides. J1's
  plug drops about 5 mm to the mainboard's J5 in front of and below it.
- DRC: 0 unconnected, parity clean. Remaining reports are accepted: the M2 holes' courtyards overlap each other
  and SW1's (the screw heads are under the board, 1 mm apart), SW1's pad A is inside J1's courtyard (same net; the
  lead is 0.8 mm from J1's housing, trim it flush), and clipped silkscreen. Library-table warnings only appear
  when kicad-cli runs without KiCad's user config.
- STEP `Dachshund70-Encoder-v08.step`, fab `Dachshund70-Encoder-rev5.0-v01-*`. Not ordered, made or fitted.

**Rev 4.1 (2026-12-05, superseded by rev 5.0):** rev 4.0 didn't fit under the smaller EC10E encoder cover, so the board is redrawn to the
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

Rev 5.0: see above. STEP: `hardware/step/Dachshund70-Encoder-v08.step`.
Not ordered, made or fitted. Rev 1.x (PEC12R-2230F-S0024, 22.5 × 22.0, push switch) is in git history and
`hardware/step/Dachshund70-Encoder-v01.step`.
