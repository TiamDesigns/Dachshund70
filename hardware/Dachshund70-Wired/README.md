# Dachshund70 wired mainboard

Rev 2.0 (2026-12-05). A wired-only mainboard next to the tri-mode one (`hardware/Dachshund70/`, unchanged): no
radio, no battery, an RP2350B, an SK6812MINI-E under every key and hot-swap sockets on every key. KiCad 10, 2 layers,
same outline as mainboard rev 1.4 (x 19 to 326, y 39 to 160.1, the MCU column on the right), every part on the back,
so it drops into the same plate, case and flex.

Status: schematic ERC 0; board DRC clean (0 violations, 0 unconnected, schematic parity clean; rev 1.5 checked with
kicad-cli 10.0 in Docker, zones refilled there; rev 2.0 too). 3D model: `hardware/step/Dachshund70-Wired-v09.step`. Order files: `python hardware/export_fab.py`
(`Dachshund70-Wired-rev2.0-v01-*`).
Not ordered, not tested. No firmware yet: the RP2350 port is in `SCHEDULED_TASKS.md`.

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
8-pin 1.25 mm wafer for the module's cable and the touch and front-light lines and their pull-ups (R12, R13) go.

## What's on it

- **RP2350B** (U1, QFN-80, 10 × 10 mm) with a W25Q64JVSSIQ flash (U2, 8 MB; rev 1.7, the W25Q128JVSIQ was out of stock at LCSC on 2026-12-04, same footprint and pinout), 12 MHz crystal (Y1, ABM8-272-T3,
  15 pF, 1k on XOUT), its own 1.1 V switching regulator (L1 3.3 µH, C9 4.7 µF in, C10 4.7 µF out, VREG_AVDD
  through R11 33 Ω with C27), 100 nF on the power pins, BOOT (SW1, QSPI_SS to GND through 1k) and RESET (SW2)
  buttons, and SWDIO/SWCLK test pads (TP5, TP6). The ROM has a UF2 bootloader (hold BOOT at reset), so flashing
  stays drag-and-drop.
- **79 keys**, with a 6.25u spacebar or a split one (rev 1.9: 2.25u at row 5 col 4, 1.75u at col 6 on the 6.25u
  switch's position, 2.25u at col 8; 2u stabilisers ST4 and ST5 under the two 2.25u keys, whose outer holes are the
  6.25u stabiliser's), Kailh-pattern hot-swap sockets (HanElectricity
  CPG151101S11-2, C49352235) on every key, a 1N4148W per key, COL2ROW.
- **79 SK6812MINI-E** reverse-mount LEDs (LED1-LED79), one under each key at the switch's LED window
  (key centre + 5.08 mm), through a 3.4 mm light cutout, each with a 100 nF cap. The chain is serpentine:
  LED1 is Delete, the top row runs right to left, the next left to right, and so on; LED77 is Right arrow.
  Rev 1.7 adds LED78 (under the left 2.25u key) and LED79 (under the right 2.25u key) into the bottom row's run, so the chain
  there goes LED71 (Alt), LED78, LED72 (Space), LED79, LED73 (Fn): LED78 is chain position 72, LED72 position 73,
  LED79 position 74, and LED73 to LED77 are positions 75 to 79.
- **LED power:** an AO3401A (Q1) switches VBUS to LED_5V, driven by a 2N7002 (Q2) from GPIO1 (LED_EN, 100k
  pull-down so the LEDs stay off through reset and USB suspend). R6/C19 slow its turn-on so the 79 LED caps and
  C18 (22 µF) don't pull VBUS down. A 74AHCT1G125 (U4) powered from LED_5V lifts the 3.3 V data to 5 V (33 Ω out).
- **3.3 V** from an ME6211C33 (U3, 500 mA) on VBUS.
- **Connectors**, all at the edge with their mouths out, in rev 1.4's places:
  - J1 (JST-SH 6P) to the hub board or the old USB-C board: 1 VBUS, 2 D−, 3 D+, 4 GND, 5-6 not connected.
    The old daughterboard (`hardware/Dachshund70-USB`) still fits for a Lite build; its slide switch does nothing.
  - J4 (Molex PicoBlade 53261-0871, 8P 1.25 mm right-angle, LCSC C293349) to the WeAct 2.13" e-paper module,
    in the module's own pin order: 1 EPD_BUSY, 2 EPD_RST, 3 EPD_DC, 4 EPD_CS, 5 EPD_SCK, 6 EPD_MOSI, 7 GND, 8 +3V3.
    Centre (323.2, 120.05), mouth +x at the board's right edge, pin 1 at the top (smallest y). The cable is a
    pre-made 8P 1.25 mm (Molex PicoBlade-compatible) lead with pin 1 to pin 1 ("same direction"); it runs from the
    module's wafer (on the module's back, above the board) round the board's right edge to J4. Check its direction
    against both housings before plugging in. SPI0: SCK GPIO38, MOSI (TX) GPIO39; CS GPIO36 is a plain GPIO
    (software chip select), since SPI0's hardware CSn pins sit on the wrong side of SCK for an uncrossed route.
  - J5 (JST-SH 5P) encoder, unchanged: 1 COL14, 2 ENC_A, 3 GND, 4 ENC_B, 5 ENC_SW (push switch at row 0, col 14
    through D114).

## Pin map (RP2350B)

| GPIO | Net | | GPIO | Net |
|---|---|---|---|---|
| 0 | LED data (PIO, through U4) | | 33 | EPD_BUSY |
| 1 | LED_EN | | 34 | EPD_RST |
| 2-3 | not connected | | 35 | EPD_DC |
| 4-14 | COL4-COL14 | | 36 | EPD_CS (GPIO chip select) |
| 15-20 | ROW0-ROW5 | | 37 | not connected |
| 21-24 | COL0-COL3 | | 38 | EPD_SCK (SPI0 SCK) |
| 25-26 | ENC_A, ENC_B | | 39 | EPD_MOSI (SPI0 TX) |
| 27-32 | not connected | | 40-47 | not connected (ADC pins free) |

The schematic is the reference: the left side of the chip carries the matrix (COL4-COL14, ROW0-ROW5) and the right
side the screen and touch, so neither crosses the other. Scan the matrix with pull-ups (drive rows low, read columns): the
RP2350's erratum E9 makes its internal pull-downs unreliable.

Rows and columns follow `boards/Dachshund70/README.md`'s matrix. Rev 1.9 takes both bottom rows: the 6.25u
spacebar at col 6, or a split with 2.25u at col 4, 1.75u at col 6 (same switch position as the 6.25u) and 2.25u at
col 8 (rev 1.0 to 1.6 had only the 6.25u, rev 1.7 only a 1.25u + 2.75u + 2.25u split). With hot-swap sockets this
is the only split that fits beside the 6.25u: each 2.25u key sits 2u from the centre, so its 2u stabiliser's outer
holes land on the 6.25u stabiliser's (0.04 mm apart) and no socket or switch hole overlaps another. The others
(1.25 + 2.75 + 2.25, 2 + 2.25 + 2, 1.75 + 2.75 + 1.75) put a socket or switch hole on top of one of the 6.25u's.

## Power budget

The board is bus-powered through the hub (or a plain USB-C board). 79 LEDs at full white would draw about 2.8 A,
far over USB's 500 mA (or 900 mA / 1.5 A on hosts that offer it), and on the hub the keyboard shares the PC's port
with the back ports. The firmware must cap the LEDs' total brightness, for example to about 300 mA at the default,
and turn LED_EN off in USB suspend. There's no battery, so the old battery-life limits no longer apply.

## Layout notes

- Two layers. The matrix runs mostly as horizontal tracks on the front and vertical ones on the back. The
  RP2350B's left (matrix) and right (screen) pins fan out in a staircase to staggered via columns. Its power pins
  join short rings inside the pad ring: +3V3 in three arcs tied together on the front under the chip, +1V1 in an
  arch over the exposed pad, and PGND straight into the exposed pad. The regulator's inductor and caps sit at the
  chip's bottom-right corner, next to VREG_LX/VREG_FB/VREG_AVDD, with their grounds on short links to vias.
- Decoupling (rev 1.5): the 100 nF caps sit 1.6 to 4.8 mm from the power pins they serve, in the few pockets the
  fan-out leaves free, each on a short track to the nearest +3V3 or +1V1 copper (ring, arch or via): C3 (pin 41, next
  to C11), C1 (pin 5), C5 (pin 76), C4 and C25 (pins 64 to 69, on the +3V3 run down to the regulator), C6 and C26
  (pins 59/60, on the VREG_AVDD feed), and C8 on +1V1 (pin 32, top edge). C7 stays at the regulator output next to
  L1/C10. C2, C12 and C24 found no room within 7 mm of the chip and sit on +3V3 near J4 (rev 2.0 moves C2 to (325.0,
  133.6), where R13 was). Rev 1.4 had all ten 3.3 V caps parked in that corner, 35 to 45 mm from the chip, which doesn't filter fast
  switching noise.
- Exposed pad (rev 1.5): six vias in the pad (rev 1.4 had one), plus three ground vias beside the chip that tie the
  pad's back-layer island straight to the front pour, so the chip's return current and the regulator's PGND no
  longer share a single via. Rev 1.6: the seven vias under the pad are tented and plugged on the front (far) side
  (KiCad via properties), so solder can't run through them; JLC's default "Tented" via covering does this.
- BOOT (rev 1.6): R4 (1k) sits next to the flash and its QSPI_SS pull-up R10 (314.2, 105.6), so the flash
  chip-select is 14 mm with 3 vias (rev 1.5: 66 mm, 9 vias, a long stub past the crystal). Only the 1k-isolated
  BOOT_SW net runs to SW1, along the column's right edge and at least 2.9 mm from the crystal and its tracks.
- The six screen lines (rev 2.0) leave the chip's right side (pins 42-48) in a staircase on the back to six vias,
  run down the column on the front in 0.4 mm lanes (x 319.9 to 321.9), and drop to J4 through vias at x 322.35 beside
  its pads, nested so no two cross. The crystal is turned so XIN and
  XOUT are short, with a ground guard under it between them.
- Ground: a pour on both layers, with one via per cut-off pour area (no via grid), placed by `tools/stitch.py`,
  plus short ground links where a pad sat in a cut-off island. Ground pads too boxed in for two thermal spokes join
  the pour solid (rule in `Dachshund70-Wired.kicad_dru`).
- Netclasses: Default 0.15 mm track and clearance (inside JLCPCB's 2-layer limits), Power (LED_5V, VBUS) 0.5 mm.
- Crowded reference texts (the column's passives, the stabilisers) are hidden; the fab layer keeps them.

## How it was made

The schematic was built with the KiCad MCP (Konnect): parts placed and checked through it, with the repetitive key,
LED and label grids written by script. Freerouting couldn't run on this PC, so the board was routed by a small grid
router in `tools/` (multi-source Dijkstra on a 0.1 mm grid, both layers, rip-up and reroute, then dead-end pruning).
For revs 1.1 and 1.2 only the MCU column was re-placed and re-routed (above the USB connector, plus J4's corner);
the keys, LEDs and the rest of the lower column kept rev 1.0's routing. `tools/rebuild_column.sh` re-does that from the schematic: placement in `tools/sync.py`
and `tools/col.json`, fixed fan-outs, power rings, the screen bus and ground links in `tools/prefan.py`, rev 1.0's routing cut out of
the column (`tools/cut.py`), routing plan `tools/plan_column.json` (the net order `tools/orders.py` found that
routes everything), then pour, one ground via per cut-off island (`tools/stitch.py`) and removal of one-sided vias.
It needs rev 1.0's board geometry as `geom_old.json` and the scratch folder in `S`.

## Open checks

- **Screen:** WeAct Studio 2.13" e-paper module (panel YRD0213BBS800F41, SSD1680-class, 250 × 122, picture
  23.70 × 48.55 mm, PCB 72 × 30 mm, holes 66.4 × 24.4). Buy the module and an 8P 1.25 mm cable separately;
  `hardware/Dachshund70-EPD/` (the old adapter) is no longer needed. Its 8-pin wafer isn't in WeAct's STEP, so its
  opening direction is unchecked: confirm the cable reaches J4 once the module is in hand.
- **L1:** rev 1.7 fits a cjiang FTC201610S3R3MBCA (LCSC C5832345: 3.3 µH, 2.0 × 1.6 mm, Isat 2.3 A, 140 mΩ) on the
  Murata DFE201610P land pattern. Raspberry Pi's reference part, the Abracon AOTA-B201610S3R3-101-T, was out of stock
  at LCSC on 2026-12-04 (19 weeks from the factory). Raspberry Pi only characterised the regulator with the Abracon
  part, so check the 1.1 V rail's ripple at bring-up, and switch back if the Abracon reappears.

- USB D+/D− are routed as ordinary 0.15 mm tracks, not an impedance-controlled pair. Fine for 12 Mbit/s full speed
  over a few centimetres.
- 3D models and the case: the hub board and the screen board change the case (`SCHEDULED_TASKS.md`).
