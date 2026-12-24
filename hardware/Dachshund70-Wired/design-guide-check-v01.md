# Design guide check, v01 (2026-12-24)

Mainboard rev 3.5 against Raspberry Pi's "Hardware design with RP2350" (RP-008280-DS-2), and hub rev 1.5 against WCH's
CH334 datasheet. Distances are from the board files: pad centre to pad centre in a straight line, or along the copper
where it says so.

**Not checked:** the RP2350 datasheet's section 6.3.8 (external components and PCB layout) could not be opened. The
regulator is judged only against the design guide, whose layout it copies. The two stored copies of the guide I could read
disagree on the value of its C10 (4.7 µF or 100 nF); rev 3.5 has both values on the 1.1 V rail.

## RP2350B on the mainboard

| Point | Result | Measured |
| --- | --- | --- |
| 100 nF at each 1.1 V (DVDD) pin | Met in rev 3.5 (not met in 3.4) | Pin 10: C20 1.6 mm (1.5 along copper, was 23). Pin 32: C19 2.3 (3.0, was 17). Pin 51: C18 1.1 (0.6 pad to pad, was 11) |
| Second 4.7 µF on 1.1 V, across the chip from the regulator | Met in rev 3.5 (not met in 3.4) | C8 is now 4.7 µF, 6.1 mm from pin 51 |
| 100 nF at each 3.3 V pin, close | Met; the guide gives no figure | Pin 5 3.6, 15 3.1, 24 2.5, 29 3.0, 41 3.5, 50 4.2, 59 3.7, 60 3.8, 76 2.5 mm. Pin 29 shares C5 with 24 |
| Pins 68 and 69 may share a capacitor | Partly met | They share C9 (4.7 µF, 1.9 and 2.2 mm); their nearest 100 nF is 5.0 mm away (C24) |
| Regulator input 4.7 µF at VREG_VIN (pin 64) | Met | C9 1.2 mm |
| Regulator output 4.7 µF at the coil | Met | C10 1.1 mm of copper from L1; feedback pin 65 is 2.1 mm from C10 |
| Coil: Abracon AOTA-B201610S3R3-101-T, dot the right way | Met on the board | Dot on the 1.1 V end, printed on the silkscreen. JLC can't promise reel direction: look at the dot on arrival |
| Switching track short, one layer | Met | Pin 63 to L1 on the back, no via |
| Regulator ground returns to VREG_PGND (pin 62) | Met | C9 and C10 grounds joined at pin 62, then two vias |
| VREG_AVDD filter 33 Ω + 4.7 µF | Met | C27 2.5 mm and R11 3.3 mm from pin 61 |
| 10 µF on the 3.3 V regulator's input and output | Met | C16 in, C23 and C17 out |
| Flash wired directly, short | Met | W25Q128JVS, 6 tracks on one layer, C15 at its supply pin |
| Chip-select pull-up | Not needed for this flash; fitted | R10 10 kΩ |
| BOOT button through 1 kΩ | Met | R4 |
| Crystal ABM8-272-T3, 2 × 15 pF, 1 kΩ in series | Met | C13 5.1 mm from XIN, R3 3.7 mm from XOUT, short back-side tracks |
| Crystal tested over temperature | Not done | Needs a finished board |
| USB 27 Ω resistors close to the chip | Partly met | R2 8.4 mm and R1 10.0 mm from pins 66 and 67. Harmless at 12 Mbit/s |
| USB pair at about 90 Ω over unbroken ground | Not met | Ordinary 0.15 mm tracks, about 200 mm, on 2 layers. The chip only does 12 Mbit/s, which tolerates it; test when the board arrives |
| RESET button and pull-up | Met | SW2, R5 10 kΩ |
| Debug port | Met | TP5 (SWDIO), TP6 (SWCLK), TP3 (GND) |
| Exposed pad to ground | Met; no rule in the guide | 5 vias in the pad |
| Analogue inputs | Not applicable | None used |
| Many grounds on I/O headers | Not applicable | No header; J1 and J5 have one ground pin each, J4 one |

## CH334F on the hub (rev 1.5)

| Point | Result | Measured |
| --- | --- | --- |
| V5 pin: at least 1 µF | Met | C4 1.6 mm, C3 2.9 mm |
| VDD33: 1 µF, or 0.1 µF + 10 µF | Met | 1 µF + 100 nF: C6 2.1 mm, C5 2.7 mm |
| 12 MHz crystal, load capacitors built in | Met | XI pin 4, XO pin 3 |
| PSELF low for bus power | Met | Pin 18 to ground |
| RESET# and OVCUR# may float (pull-ups inside) | Met | Both left open |
| USB pairs over solid ground, about 90 Ω | Met by design | All pairs on the top layer over the ground layer, on JLC04161H-7628 |
| Exposed pad to ground | Met | 4 vias in the pad |

The hub needs no change.
