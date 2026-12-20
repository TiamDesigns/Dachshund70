# Dachshund100 mainboard

Rev 1.0 (2026-12-05). A 100-key wired board in a Flow100-style layout: 75% alphas, a function row with navigation
on the right of it, and a compact numpad, gapless on a 19 × 6 grid. No knob, no screen, no hub: one USB-C
daughterboard (`hardware/Dachshund100-USB`). KiCad 10, **2 layers**, 363.95 × 116.3 mm, R5 corners, every part on the
back (only the switches go in from the top). MCU block from the Dachshund70 wired board (RP2350B).

Status: schematic ERC 0; board DRC: 0 unconnected, 0 clearance errors, schematic parity clean (kicad-cli 10.0).
What DRC still lists is silkscreen (references over pads, clipped by the fab), thermal-spoke warnings on a few
ground pads, and rail ends that stop short of a hole. Fab files: `python hardware/export_fab.py` (`Dachshund100-rev1.0-v01-*`). Not ordered, not tested; no
firmware yet (RP2350 port in `SCHEDULED_TASKS.md`).

Everything here is generated. Don't edit the `.kicad_sch` or `.kicad_pcb` by hand; change the scripts in `tools/`:

| File | What it holds |
| --- | --- |
| `layout.py` | the 100 keys (position, size, matrix row and column, LED number, stabilisers) |
| `circuit.py` | every part, its LCSC number and what each pin connects to; the GPIO map |
| `gen_sch.py` | draws the schematic from `circuit.py` (a label on every pin) |
| `gen_pcb.py`, `place_mcu.json` | places the parts: per-key parts from `layout.py`, the MCU block from the JSON |
| `rails.py` | the fixed LED_5V copper: a rail per row and a trunk down each end |
| `plan.py`, `router.py`, `post.sh` | routing order, the grid router, and putting its output on the board with the GND pours |
| `vdrop.py` | the LED_5V voltage drop on the routed copper |

`tools/build.sh` regenerates the schematic (ERC) and the unrouted board. Routing:
`python3 tools/rails.py geom.json pre.json`, `python3 tools/gnd_vias.py geom.json pre.json C1 C2 C11 C24 C25 C26
LED17 LED22 C146` (ground vias where tracks would otherwise wall a ground pad off), `python3 tools/plan.py
geom.json plan.json`, `python3 tools/router.py geom.json plan.json routes.json pre.json` (rerun the failed nets
on top of a run's output until none fail), then `tools/post.sh routes.json` and `tools/fixups.py`
(KiCad's Python through Docker, `kicad/kicad:10.0`; `geom.json` from `tools/export_geom.py`). `tools/pre.json`
is the fixed copper the current board was routed with.

## Layout and matrix

```
row 0  Esc F1-F12 PrtSc Del Home End PgUp PgDn                      (19 keys)
row 1  ` 1-0 - = Backspace(2u) | NumLock / * -                       (18)
row 2  Tab(1.5) Q-P [ ] \(1.5) | 7 8 9 +(2u tall)                    (18)
row 3  Caps(1.75) A-' Enter(2.25) | 4 5 6                            (16)
row 4  LShift(2.25) Z-/ RShift(1.75) Up | 1 2 3 Enter(2u tall)       (17)
row 5  Ctrl Win Alt (1.25) Space(6.25) Alt Fn Ctrl Left Down Right | 0 .   (12)
```

6 rows × 19 columns, COL2ROW (diode per key, 1N4148W), column = the 1u slot under the key's centre. Every key
has a Kailh-pattern hot-swap socket (HanElectricity CPG151101S11-2). Stabilisers (PCB-mount, screw-in): 2u on
Backspace, Enter, left Shift, and vertical on numpad + and numpad Enter; 6.25u on the spacebar. One bottom row
only (Tiam, 2026-12-05): the split-spacebar option is gone, which leaves the space under the spacebar for the MCU.

## What's on it

- **RP2350B** (U1) under the spacebar, with the wired board's support parts: W25Q64JVSSIQ 8 MB flash, 12 MHz
  crystal, its own 1.1 V switcher, decoupling at the pins, BOOT and RESET buttons, SWD pads (TP5, TP6).
- **GPIOs:** GPIO4-12 COL0-8, GPIO13-18 ROW0-5, GPIO19-28 COL9-18; GPIO40 LED data, GPIO41 LED_EN, GPIO42/43
  (ADC2/ADC3) the CC1/CC2 sense lines through 1k + 100 nF.
- **100 SK6812MINI-E** reverse-mount LEDs, one per key at key centre + 5.08 mm, each with 100 nF. Serpentine
  chain from the bottom-left: LED1 is LCtrl, the bottom row runs left to right, the next right to left, and so
  on; LED100 is Esc. Data from GPIO40 through a 74AHCT1G125 powered from LED_5V (5 V levels), 33 Ω out.
- **LED power:** an AO3401A (Q1) switches VBUS onto LED_5V (LED_EN, 100k pull-down: off through reset and
  suspend), 22 µF at the switch and at each end of the board.
- **J1**, JST-SH 8P to the daughterboard: 1-2 VBUS, 3 D−, 4 D+, 5 CC1, 6 CC2, 7-8 GND (pin n to pin n).

## LED power and brightness

100 LEDs at full white draw about 3.6 A, more than any USB port gives. The daughterboard has 5.1k Rd on CC1/CC2,
so the MCU can read what the port offers from the CC voltage: default USB (500 mA, about 390 mA left for the
LEDs), 1.5 A (about 1.35 A for the LEDs) or 3 A (about 1.9 A: the cable's two VBUS pins and the 2 A fuse set
the limit). The firmware is to scale each frame so the estimated total stays under that budget (as WLED does),
with gamma correction, so effects look right at any brightness rather than browning out.

On 2 layers the LED_5V copper is a 0.8 mm rail on the front between each pair of key rows, joined by a 1 mm
trunk down each end, and fed from Q1 under the spacebar; two short U-shaped detours take the bottom rail round
the left Shift's stabiliser holes so the left trunk is fed directly. `tools/vdrop.py` solves the routed copper as
a resistor network: at 1.9 A spread over all 100 LEDs, the worst LED (the number row's left end) sees **0.37 V**
less than Q1's drain, the median 0.27 V. The right trunk is fed the long way round, because the bottom rail stops
at the numpad Enter's switch holes. Add Q1 (about 0.1 V), the fuse and cable (about 0.2 V) and the ground return
through the pours: the far LEDs get about 4.1 V from a 5 V port at the full 1.9 A, inside the SK6812MINI-E's
3.7-5.5 V; at the 1.35 A and 390 mA budgets the drop shrinks in proportion. 2 oz copper would halve the
rail drop if that's wanted.

## Routing

Grid router (0.1 mm, both layers, rip-up), signals at 0.15 mm, LED_5V 0.6 mm stubs, VBUS 0.5 mm; GND poured on
both layers with one stitching via per cut-off pour area. JLC's standard 2-layer process (0.15 mm / 0.15 mm,
0.3 mm vias).
