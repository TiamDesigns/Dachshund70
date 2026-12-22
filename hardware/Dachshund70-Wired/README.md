# Dachshund70 wired mainboard

Rev 3.3 (2026-12-22). A wired-only mainboard next to the tri-mode one (`hardware/Dachshund70/`, unchanged): no
radio, no battery, an RP2350B, an SK6812MINI-EA under every key and hot-swap sockets on every key. KiCad 10, 2 layers,
every part on the back. Rev 3.0 has a 6.25u spacebar only (77 keys), the RP2350B and its parts under the spacebar,
and an outline that stops at the keys: x 19 to 306.2, y 39 to 160.1, plus a tab under the bottom row out to x 326
(below y 140) for the arrow cluster. The old MCU column right of Delete/Backspace/Enter/Up is gone; the screen and
encoder sit there in the case, cabled to three connectors on the board's right edge.

Status: schematic ERC 0; board DRC 0 unconnected, 0 clearance errors, schematic parity clean (kicad-cli 10.0 in
Docker; the remaining warnings are library-footprint mismatches, silkscreen, dangling LED_5V rail ends and starved
thermals). 3D model: `hardware/step/Dachshund70-Wired-v11.step` (the RP2350B and the two buttons have no model in
KiCad's library, so they're missing). Order files: `python hardware/export_fab.py` (`Dachshund70-Wired-rev3.3-*`).
Not ordered, not tested. No firmware yet: the RP2350 port is in `SCHEDULED_TASKS.md`.

Rev 3.2 (2026-12-12) keeps the schematic, outline, parts and plug positions of rev 3.1. It widens the supply tracks, adds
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

- **RP2350B** (U1, QFN-80, 10 × 10 mm, at (179, 147.4) under the spacebar) with a 16 MB W25Q128JVSIQ flash (U2), 12 MHz
  crystal (Y1, ABM8-272-T3, 15 pF, 1k on XOUT), its own 1.1 V switching regulator (L1 Abracon AOTA-B201610S3R3-101-T
  3.3 µH, C42411119, C9/C10 4.7 µF, VREG_AVDD through R11 33 Ω with C27), 100 nF on the power pins, BOOT (SW1) and RESET (SW2)
  buttons right of the chip, and SWDIO/SWCLK test pads. The ROM has a UF2 bootloader (hold BOOT at reset). The
  block is the Dachshund100's (`hardware/Dachshund100/`), copper and all, shifted 4.76 mm down.
- **77 keys**, 6.25u spacebar only (row 5, col 6, one 6.25u stabiliser; 2u stabilisers under Backspace, Enter and
  LShift), Kailh-pattern hot-swap sockets (HanElectricity CPG151101S11-2, C49352235) on every key, a 1N4148W per
  key, COL2ROW. Same key positions and matrix as rev 2.0 (switch refs SW<row+1><col>).
- **77 SK6812MINI-EA** reverse-mount LEDs (same pinout as the -E, but MSL 3, so JLC can use Economic assembly), one under each key at the switch's LED window, each with a 100 nF cap.
  The chain is serpentine from the bottom-left: LED1 is Left Ctrl, the bottom row runs left to right to LED9 (Right
  arrow), the next row right to left, and so on; LED77 is Esc.
- **LED power:** Q1 (AO3401A) switches VBUS to LED_5V, driven by Q2 (2N7002) from LED_EN (100k pull-down), slow
  turn-on through R6/C19; U4 (74AHCT1G125) on LED_5V lifts the data to 5 V (33 Ω out). LED_5V runs along each row
  on 0.6-0.8 mm rails fed from a trunk at the left edge.
- **3.3 V** from an ME6211C33 (U3) on VBUS.
- **Connectors**, all on the back at the right edge (x 303), mouths facing +x into the screen/encoder column of
  the case, pin 1 at the top (smallest y):
  - J5 (JST SH 5P, SM05B-SRSS-TB, C136657) at y 60.8, beside Delete: the encoder, unchanged pinout 1 COL14, 2 ENC_A,
    3 GND, 4 ENC_B, 5 ENC_SW (through D114 into row 0, col 14; unused with the switchless encoder rev 5.0). 10 nF
    (C30, C31) on A and B. As before, J5 is the encoder board's J1 reversed; a straight cable swaps A and B, which
    only flips the direction in firmware.
  - J1 (JST SH 6P, SM06B-SRSS-TB, C160405) at y 92.6: to the hub board's J2 (or the old USB-C board): 1 VBUS,
    2 D−, 3 D+, 4 GND, 5-6 not connected.
  - J4 (13P GH1.25, JST SM13B-GHS-TB footprint; Lingqiang LQ-GH1.25-13PWT, C54618752) at (302.7, 112.0): the
    Waveshare 2.8" Capacitive Touch LCD, in its own pin order: 1 +3V3, 2 GND, 3 not connected (MISO, unused),
    4 LCD_MOSI, 5 LCD_SCK, 6 LCD_CS, 7 LCD_DC, 8 LCD_RST, 9 LCD_BL, 10 TP_SDA, 11 TP_SCL, 12 not connected (TP_INT),
    13 LCD_RST (TP_RST). Cable: GH1.25 13P double-ended, same direction (pin 1 to pin 1); the cable in the box
    ends in jumper sockets. The module has its own level shifters and 4.7k I2C pull-ups.

## Pin map (RP2350B)

| GPIO | Net | | GPIO | Net |
|---|---|---|---|---|
| 0-3 | not connected | | 26 | LCD_SCK (SPI1 SCK) |
| 4-10 | COL0-COL6 | | 27 | LCD_MOSI (SPI1 TX) |
| 11-16 | ROW0-ROW5 | | 28 | LCD_CS (GPIO chip select) |
| 17-23 | COL7-COL13 | | 29, 31 | not connected (pads boxed in by the fan-out) |
| 24 | ENC_A | | 30 | LCD_DC |
| 25 | ENC_B | | 32 | LCD_RST (the LCD and the touch controller) |
| 40 | LED data (PIO, through U4) | | 42 | LCD_BL (backlight PWM) |
| 41 | LED_EN | | 43 | COL14 (encoder column) |
| | | | 46, 47 | TP_SDA, TP_SCL (I2C1) |

The rest (33-39, 44, 45) are free. The touch controller's interrupt isn't wired (the channel between the key rows
to J4 has room for no more lines, and GPIO33-39 are boxed in), so the firmware polls it over I2C. `tools/circuit.py` is the source (PINMAP). Scan the matrix with pull-ups (drive
rows low, read columns): the RP2350's erratum E9 makes its internal pull-downs unreliable.

## Power budget

Bus-powered through the hub. 77 LEDs at full white would draw about 2.7 A, far over USB's 500 mA, and the hub
shares the PC's port with the back ports. The firmware must cap the LEDs' total current (about 300 mA by default)
and turn LED_EN off in USB suspend.

## Layout notes

- Two layers. Matrix mostly horizontal on the front, vertical on the back. The MCU block (U1, flash, crystal,
  regulator, decoupling, buttons, U3/U4/Q1/Q2) sits under the spacebar between the stabiliser holes, with the
  Dachshund100's fan-out, power rings and decoupling copper reused as fixed copper.
- VBUS and USB D+/D− run from J1 at the right edge to the chip (about 120 mm), +3V3 to J4 likewise. D+/D− are
  ordinary 0.15 mm tracks, fine for 12 Mbit/s full speed.
- The connector pins escape on short straight back-side stubs (`tools/stubs.py`) so the router can reach them.
- Ground: a pour on both layers with one via per cut-off pour area (no via grid), plus short ground links where a
  pad sat in a cut-off island (the MCU's exposed pad, the crystal, a few caps, LED16, J5 pin 3). Near J5 the
  row 0 LED_5V rail narrows to 0.5 mm and steps up 1 mm for 3 mm to make room for J5's ground via.
- **Core regulator (rev 3.3).** L1, C9 (4.7 µF in), C10 (4.7 µF out), C27 and R11 sit where Raspberry Pi's RP2350
  minimal board has them, mirrored for the back side. VREG_LX runs between C9's and C10's pads straight to L1 pad 2,
  with no via; it used to go through two. C9 is 1.2 mm from the VREG_VIN pin (13 mm in rev 3.2), C10 2.2 mm from
  VREG_LX (6.6 mm). C9 and C10 use the reference board's pad spacing so the track fits. L1 is polarised: its dot is
  pad 1, the +1V1 end, marked on the silkscreen. The B.Cu pour is kept out from under L1 and the switching track
  (rule area VREG). The two capacitors' grounds go to VREG_PGND first, then down two vias.
- Netclasses: Default 0.15 mm track and clearance, Power (LED_5V, VBUS) 0.5 mm.

## How it was made

Generated with the Dachshund100's tools, in `tools/`, run in Docker (`kicad/kicad:10.0`; `kpy` runs python with
pcbnew): `layout.py` (keys, LEDs, outline) and `circuit.py` (parts and nets) → `gen_sch.py` (schematic, a label on
every pin) → netlist → `gen_pcb.py` (placement from the layout and `place_mcu.json`); `tools/build.sh` does these.
Then `export_geom.py`, `rails.py` (LED_5V rails), `plan.py` (net order) and `router.py` (0.1 mm grid Dijkstra on
both layers), and `post.sh` (snap, prune, apply, pour, stitch, refill, DRC, drop one-sided vias). Lessons:
route with `MAXRIP=0` and fix the last failures by re-routing a few neighbouring nets; never let the router rip or
re-route GND. Ground islands: `export_fill.py` + `gnd_islands.py` list them; `split_pre.py` marks the nets that
may move, and `NOPRETREE=1 RIPEX=1 MAXRIP=8 MARGS=40 router.py geom order out pre ex` routes a short GND link from
the island's pads, re-routing only those nets; `replace_nets.py` writes the result back. Saving the board rewrites
`Dachshund70-Wired.kicad_pro` from KiCad's template, so `git checkout` it afterwards (the scripts do).

## Open checks

- **Screen:** Waveshare 2.8" Capacitive Touch LCD (SKU 27579), bought separately, plus a GH1.25 13P double-ended
  cable. With the module in hand, confirm its connector's pin order against J4 and that the cable reaches J4.
  Rev 3.1's J4 routing was added to the rev 3.0 board (the J4 nets, COL13/COL14 by J4 and the 3V3 feed only).
- **1.1 V rail:** check its ripple at bring-up.
- **Placement at JLC:** L1's dot must land on the silkscreen dot (the end near U2's lower right corner, +1V1).
- The case: the board no longer reaches under the screen column, so the case's mainboard pockets and the
  connector cut-outs need re-checking against `Dachshund70-Wired-v11.step` (`SCHEDULED_TASKS.md`).
