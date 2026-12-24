# Dachshund70 wired mainboard

Rev 3.8 (2026-12-24). A wired-only mainboard next to the tri-mode one (`hardware/Dachshund70/`, unchanged): no
radio, no battery, an RP2350B and hot-swap sockets on every key. KiCad 10, 2 layers, every part on the back. The
spacebar is either one 6.25u key or a 2.25u + 1.75u + 2.25u split, on the same board. There are no per-key LEDs. The
RP2350B and its parts sit under the spacebar and the outline stops at the keys: x 19 to 306.2, y 39 to 160.1, plus a tab
under the bottom row out to x 326 (below y 140) for the arrow cluster. The screen and encoder sit right of the keys in
the case, cabled to three connectors on the board's right edge.

Status: schematic ERC 0 errors; board DRC 0 errors, 0 unconnected, schematic parity clean (kicad-cli 10.0 in Docker; the
only warnings are library-footprint mismatches). 3D models: `hardware/step/Dachshund70-Wired-rev3.6.step` (bare board) and
`-rev3.6-assembly.step` (with parts; the RP2350B and the two buttons have no model); rev 3.8 has the same shape. Order files:
`python hardware/export_fab.py` (`Dachshund70-Wired-rev3.8-v01-*`). Not ordered, not tested. No firmware yet: the RP2350
port is in `SCHEDULED_TASKS.md`.

**Rev 3.8 (2026-12-24)** moves 113 vias off the solder pads. 96 of them had holes cutting into a pad (6 in the middle: U3, C16, C23, U2
and both of Y1's ground pads; one at U1's pins 68 and 69; most of the rest at the row diodes) and 17 came closer than 0.10 mm, where
solder can run down the hole during assembly. Every hole now stays 0.10 mm or more off every pad, except the ones under U1's exposed
pad (`tools/rev38_vias_off_pads.py`). KiCad's DRC doesn't flag this, so check it after any reroute. The CLK and DIO labels are 1.0 mm
high. Outline, unplated holes, masks, paste, parts, placement and pin map are rev 3.6's. Never ordered: rev 3.7, which missed U1's.

**Rev 3.6 (2026-12-24)** follows the RP2350 datasheet's own regulator layout rules (section 6.3.8). Four signal tracks (COL6,
TP_SDA, ROW5, TP_SCL) crossed the front under the regulator and cut its two ground vias off from the chip's exposed pad;
they now go round it, so that ground is one solid area. The regulator's ground (C9, C10, VREG_PGND) joins the main
ground only at those two vias (rule area VREG_PGND; a second thin link is gone). The second 4.7 µF is now C19, at pin 32 on
the edge across from the regulator, and C8 is 100 nF again. `tools/rev36_regulator_ground.py` made the change. Outline,
holes, part positions and pin map are rev 3.5's. Never ordered: rev 3.5.

**Rev 3.5 (2026-12-24)** puts a 100 nF capacitor beside each of the RP2350B's three 1.1 V core supply pins (C20 at pin 10,
C19 at pin 32, C18 at pin 51: 1.5, 3.0 and 0.6 mm of copper, no via; the nearest was 11 to 23 mm away) and makes C8 4.7 µF,
Raspberry Pi's second bulk capacitor, across the chip from the regulator. A few back-side tracks and two vias next to the
chip moved to make room (`tools/rev35_caps.py`). Everything else is rev 3.4: outline, holes, switches, connectors, pin map.
Point-by-point check: `design-guide-check-v02.md`.

**Rev 3.4 (2026-12-22, Tiam)** cuts the 77 LEDs with everything that only served them (level shifter U4, power switch
Q1/Q2, R6-R9, 82 capacitors) and brings back the split spacebar: two more hot-swap sockets, one more 2u stabiliser and no
6.25u one of its own (its holes are the outer holes of the split's two 2u stabilisers, 0.03 mm off). The outline, the
other 77 switches and the connectors' places are rev 3.3's. The chip block moved 11.5 mm left, between the split's middle
and right switches, with rev 3.3's regulator copper as it was. J5 is now the same 6-pin part as J1, and the pin map changed (both below).

Rev 3.2 (2026-12-12) kept the schematic, outline, parts and plug positions of rev 3.1. It widens the supply tracks, adds
270 ground vias, joins up starved ground pads and prints SCREEN, KNOB and USB beside J4, J5 and J1. DRC: 0 unconnected, 0
parity, 11 warnings (10 dangling rail or stub ends, 1 library mismatch).

Rev 1.0 had an RP2040 and a small SPI TFT; rev 1.1 swaps in the RP2350B so the screen can be a 2.41" AMOLED
(450 × 600, RM690B0 driver) on quad SPI, which the RP2040 couldn't drive at a useful frame rate. Rev 1.2 adds the
touch version of that screen: J4 grows to 16 pins for its touch controller's I2C, interrupt and reset. Rev 1.3
switches the screen to e-paper with capacitive touch, since the screen is mostly for changing settings; rev 1.4
picks the panel: Good Display's 2.7" GDEY027T91-FT11 (264 × 176, capacitive touch, front light), which fits the
column between the knob and the arrows (the 3.7" made the keyboard too wide, the 2.9" was too long). Both keep rev
1.2's copper and GPIOs, with the screen lines renamed. Rev 1.5 moves the RP2350B's decoupling capacitors from a
corner 35 to 45 mm away to the chip itself and gives its exposed pad more ground vias (layout notes below). Rev 1.6 moves the BOOT resistor R4 next to the flash
and tents and plugs the exposed-pad vias on the front. Rev 1.7 splits the spacebar, keeping hot-swap on
every key; rev 1.9 brings the 6.25u spacebar back beside a 2.25u + 1.75u + 2.25u split (below). Rev 1.8, a
stepped Caps Lock, was dropped: next to the normal Caps Lock its switch holes collide. Rev 2.0 swaps the screen for
WeAct Studio's 2.13" e-paper module (250 × 122, its own driver board, no touch or front light), so J4 becomes an
8-pin 1.25 mm wafer for the module's cable and the touch and front-light lines and their pull-ups (R12, R13) go. Rev 3.0 (2026-12-06) drops the split spacebar, moves the RP2350B
block under the spacebar and cuts the board back to the keys (below). Rev 3.1 (2026-12-07) swaps the screen for
Waveshare's 2.8" Capacitive Touch LCD (240 × 320 IPS, ST7789T3, CST328 touch, 13-pin GH1.25 cable): J4 becomes a
13-pin GH1.25 socket with the touch controller's I2C added (below); the rest of the board is unchanged. Rev 3.3
(2026-12-22) follows Raspberry Pi's *Hardware design with RP2350* for the core regulator: the recommended polarised
inductor and the regulator's parts beside the chip ("Core regulator" below). Keys, outline and connectors are unchanged.

## What's on it

- **RP2350B** (U1, QFN-80, 10 × 10 mm, at (167.5, 147.4) under the spacebar) with a 16 MB W25Q128JVSIQ flash (U2), 12 MHz
  crystal (Y1, ABM8-272-T3, 15 pF, 1k on XOUT), its own 1.1 V switching regulator (L1 Abracon AOTA-B201610S3R3-101-T
  3.3 µH, C42411119, C9/C10 4.7 µF, VREG_AVDD through R11 33 Ω with C27), 100 nF on the power pins, BOOT (SW1) and RESET (SW2)
  buttons right of the chip, and SWDIO/SWCLK test pads. The ROM has a UF2 bootloader (hold BOOT at reset). The
  regulator, supply and crystal copper round the chip is rev 3.3's.
- **77 keys** with the 6.25u spacebar, 79 with the split one: 79 Kailh-pattern hot-swap sockets (HanElectricity
  CPG151101S11-2, C49352235), a 1N4148W per key, COL2ROW. Row 5's spacebar places: SW604 "Space L" (2.25u, x 112.87),
  SW606 "Space" (the 6.25u bar's switch and the split's 1.75u middle key, x 150.97) and SW608 "Space R" (2.25u, x 189.07).
  Switch refs are SW<row+1><col>. For a 6.25u bar, fit its stabiliser in the outermost pair of holes (100.93 and 201.01)
  and leave SW604 and SW608 empty. Other 2u stabilisers: Backspace, Enter, LShift.
- **3.3 V** from an ME6211C33 (U3) on VBUS.
- **Connectors**, all on the back at the right edge (x 303), mouths facing +x into the screen/encoder column of
  the case, pin 1 at the top (smallest y):
  - J5 (JST SH 6P, SM06B-SRSS-TB, C160405, the same part as J1) at y 60.8, beside Delete: the encoder. 1 not connected,
    2 ENC_A, 3 ENC_B, 4 GND, 5 COL14, 6 ENC_SW (through D114 into row 0, col 14; unused with the switchless encoder).
    10 nF (C30, C31) on A and B. It was a 5-pin part up to rev 3.3. J1 and J5 now take the same cable, and a swap does
    no harm: the hub's VBUS lands on J5's unconnected pin 1. The bare encoder board's three wires go to pins 2 (A), 3 (B) and 4 (G).
  - J1 (JST SH 6P, SM06B-SRSS-TB, C160405) at y 92.6: to the hub board's J2 (or the old USB-C board): 1 VBUS,
    2 D−, 3 D+, 4 GND, 5-6 not connected.
  - J4 (13P GH1.25, JST SM13B-GHS-TB footprint; Lingqiang LQ-GH1.25-13PWT, C54618752) at (302.7, 112.0): the
    Waveshare 2.8" Capacitive Touch LCD, in its own pin order: 1 +3V3, 2 GND, 3 not connected (MISO, unused),
    4 LCD_MOSI, 5 LCD_SCK, 6 LCD_CS, 7 LCD_DC, 8 LCD_RST, 9 LCD_BL, 10 TP_SDA, 11 TP_SCL, 12 not connected (TP_INT),
    13 LCD_RST (TP_RST). Cable: GH1.25 13P with a plug on both ends, pin 1 to pin 1 (see Cables); the cable in
    the box ends in jumper sockets. The module has its own level shifters and 4.7k I2C pull-ups.

### Cables

| Mainboard | Goes to | Cable | Mapping |
|---|---|---|---|
| J1 | Hub J2 | JST SH 1.0 mm, 6-pin, plug on both ends | **Pin 1 to pin 1**, 2 to 2, and so on |
| J4 | Waveshare 2.8" screen, 13-pin connector | GH 1.25 mm, 13-pin, plug on both ends | **Pin 1 to pin 1**, 2 to 2, and so on |
| J5 | Bare encoder board | JST SH 1.0 mm, 6-pin, cut in half | Any: the cut end is soldered, counting from J5's pin 1 |

J1 and hub J2 are the same part with the same net on each pin number, and J4 follows the numbers in Waveshare's schematic.
The hub's J2 is on the front of its board and J1 is on the back of this one; that doesn't change the mapping, because
turning a connector over doesn't renumber its pins. On all four, pin 1 is on the left when you look at the part from
above its board with its mouth toward you.

**Don't buy by the words "same" and "reverse".** Sellers describe how the plugs sit on a flat cable, not the pin numbers,
and the AliExpress sellers checked on 2026-12-22 call a pin 1 to pin 1 cable "reverse"; their "same" cable joins pin 1
to the last pin. Go by the picture:

- **Right (pin 1 to pin 1):** cable flat, wires not crossing, the two plugs show *opposite* faces (one latch side up, one
  latch side down). Fold it so both plugs point the same way with the same face up: the colours run in the *same* order.
- **Wrong (pin 1 to the last pin):** cable flat, wires not crossing, both plugs show the *same* face. Folded the same
  way, the colours run in *opposite* orders.

Before connecting anything, check with a meter that pin 1 of one plug reaches pin 1 of the other. With the wrong cable
the hub gets no ground and USB doesn't work. The screen gets 3.3 V on its touch reset pin and no ground, which could damage it.
For J5, find GND first: with the half cable plugged in, pin 4's wire has continuity to the connector's metal tabs.

## Pin map (RP2350B)

| GPIO | Net | | GPIO | Net |
|---|---|---|---|---|
| 0-3 | not connected | | 36 | ENC_A |
| 4-10 | COL0-COL6 | | 37 | ENC_B |
| 11-15 | ROW0-ROW4 | | 38 | COL14 (right arrow, encoder) |
| 16, 17 | COL7, COL8 | | 40 | LCD_BL (backlight PWM) |
| 19-22 | COL10-COL13 | | 43 | ROW5 |
| 24 | LCD_CS (GPIO chip select) | | 44 | LCD_DC |
| 26 | LCD_SCK (SPI1 SCK) | | 45 | COL9 |
| 27 | LCD_MOSI (SPI1 TX) | | 46, 47 | TP_SDA, TP_SCL (I2C1) |
| 32 | LCD_RST (the LCD and the touch controller) | | | |

Most of it moved from rev 3.3, so use this table only. A few signals (COL9, COL14, ROW5, the encoder, LCD_CS, LCD_DC)
sit out of order because that is where they route on two layers. The rest are not connected. The touch controller's interrupt
isn't wired, so the firmware polls it over I2C. `tools/circuit.py` is the source (PINMAP). Scan the matrix with pull-ups (drive
rows low, read columns): the RP2350's erratum E9 makes its internal pull-downs unreliable.

## Power budget

Bus-powered through the hub. The chip and the screen (its backlight is the largest load) stay far under USB's 500 mA; the
hub shares the PC's port with the back ports.

## Layout notes

- Two layers. Matrix mostly horizontal on the front, vertical on the back. The chip block sits between the split
  spacebar's middle and right switches, the 3.3 V regulator (U3) right of it. `tools/mcu_copper.json` holds rev 3.3's
  regulator, supply and crystal copper relative to U1, plus the hand-drawn flash bus and USB pair, which stay on one layer.
- VBUS and USB D+/D− run from J1 at the right edge to the chip, about 200 mm as routed, +3V3 to J4 likewise (0.4 mm).
  D+/D− are ordinary 0.15 mm tracks, fine for 12 Mbit/s full speed.
- The connector pins escape on short straight back-side stubs (`tools/stubs.py`) so the router can reach them.
- Ground: a pour on both layers with one via per cut-off pour area (no via grid), plus short ground links where a
  pad sat in a cut-off island (the MCU's exposed pad, the crystal, a few caps).
- **Core regulator (since rev 3.3).** L1, C9 (4.7 µF in), C10 (4.7 µF out), C27 and R11 sit where Raspberry Pi's RP2350
  minimal board has them, mirrored for the back side. VREG_LX runs between C9's and C10's pads straight to L1 pad 2,
  with no via; it used to go through two. C9 is 1.2 mm from the VREG_VIN pin (13 mm in rev 3.2), C10 2.2 mm from
  VREG_LX (6.6 mm). C9 and C10 use the reference board's pad spacing so the track fits. L1 is polarised: its dot is
  pad 1, the +1V1 end, marked on the silkscreen. The B.Cu pour is kept out from under L1 and the switching track
  (rule area VREG). The two capacitors' grounds go to VREG_PGND first, then down two vias.
- Signal vias are 0.5 mm with a 0.3 mm hole (0.6 up to rev 3.3) so they fit between the chip's pins; supply and ground vias
  are 0.6 mm. Both are JLC standard, at no extra charge.
- Netclasses: Default 0.15 mm track and clearance, Power (VBUS) 0.5 mm.

## How it was made

Generated with the Dachshund100's tools, in `tools/`, run in Docker (`kicad/kicad:10.0`; `kpy` runs python with
pcbnew): `layout.py` (keys, outline) and `circuit.py` (parts and nets) → `gen_sch.py` (schematic, a label on
every pin) → netlist → `gen_pcb.py` (placement from the layout and `place_mcu.json`); `tools/build.sh` does these.
Then
`tools/route.sh`: `export_geom.py`, the fixed copper (`mcu_pre.py`, `stubs.py`, `gnd_vias.py`), `plan.py` (net order) and
`router.py` (0.1 mm grid Dijkstra on both layers), matrix trunks first. `retry.py` re-routes the nets that failed, several
tries side by side, letting them push others aside, and `pinswap.py` may also move a stuck signal to a free GPIO (then copy
its pins into `circuit.py`). `post.sh` finishes (snap, prune, apply, pour, stitch, refill, DRC, drop
one-sided vias). Lessons:
never let the router rip or
re-route GND. Ground: `post.sh` puts one via in each cut-off pour area
(`stitch_plan.py`) and names pads still on an island; `gnd_link.py` routes those a short link, then run `post.sh` again with
`PRE` set to its fixed copper. `smooth.py` straightens the router's sawtooth runs. Saving the board rewrites
`Dachshund70-Wired.kicad_pro` from KiCad's template, so `git checkout` it afterwards (the scripts do).

## Open checks

- **Screen:** Waveshare 2.8" Capacitive Touch LCD (SKU 27579), bought separately, plus a GH1.25 13P cable
  with a plug on both ends, pin 1 to pin 1. With the module in hand, confirm its connector's pin order against J4 and that the cable reaches J4.
  Rev 3.1's J4 routing was added to the rev 3.0 board (the J4 nets, COL13/COL14 by J4 and the 3V3 feed only).
- **1.1 V rail:** check its ripple at bring-up.
- **Placement at JLC:** L1's dot must land on the silkscreen dot (the end near U2's lower right corner, +1V1).
- **Split spacebar:** no board has been built; try both layouts' stabilisers in the shared holes on the first one.
