# Dachshund70 USB hub board

Rev 1.5 (2026-12-23). Spreads the back ports out so full-size plugs fit side by side. In rev 1.4 the right USB-A and
the USB-C beside it were 14.0 mm apart, but a full-size USB-A plug (up to 16 mm wide) next to a USB-C plug (up to
12.35 mm wide) needs 14.2 mm. All four ports are now **20.5 mm apart**: J3, J4 (USB-A), J5 and J1 (USB-C) at x 9.5, 30.0,
50.5 and 71.0. That leaves 4.5 mm between two full-size USB-A plugs, 6.3 mm between USB-A and USB-C and 8.1 mm between two
USB-C plugs, and two sticks 20 mm wide still fit side by side.
- The ports also sit further back (1.9 mm for USB-A, 1.1 mm for USB-C), so a plug goes fully in with the case fitted. The
  back edge moved to y -1.1: the board is now **80 x 23.1 mm** (same JLC price band). The front edge and both screw holes
  did not move.
- Moved with their ports: U1 with its crystal and capacitors, U2, U5, U6, U3 and its parts, F1, FB1, the CC resistors, and
  J2 (1.6 mm to the right). U4, H1 and H2 did not move. The schematic, parts and part directions are unchanged.
- The In2 plane split moved to x 54.6 / 55.2.
- Checks: DRC 0 errors, 0 unconnected, schematic parity clean, 4 silkscreen-at-edge warnings (as before); ERC 0.
  Pair lengths, D+ / D-: upstream 21.07 / 21.27 mm, port 4 17.8 / 17.6 mm.
- Files: `fab-rev1.5/` (gerbers, BOM, placement file `-v02-cpl.csv` with JLC's corrections, STEP), copied to `../fab/` and `../step/`.
  `tools/rev15_port_spacing.py` makes this board from the rev 1.4 file. Not ordered, not tested.

Rev 1.4 (2026-12-17). Swaps the two tall Type-A ports (`J3`, `J4`) from XKB `U231-091N-4BLRA00-S` (`C2880618`) to JLCPCB-stocked **sink-mount** USB 2.0 Type-A receptacles **Jing Extension `905-761A2022S10206` (`C2763019`, 1.10 mm sink depth)**. This drops the Type-A shell centerline from +3.43 mm above `F.Cu` down to **+1.75 mm** above `F.Cu`, vertically center-aligning all 4 rear ports (`J3`, `J4` USB-A and `J5`, `J1` USB-C `HRO TYPE-C-31-M-12` at +1.71 mm) within **0.04 mm** while keeping the 1.60 mm PCB clear underneath (+0.50 mm above `B.Cu`). `J3`/`J4` are placed at `(9.5, 2.5)` and `(27.0, 2.5)` with `13.50 × 10.60 mm` (R0.5 corner) `Edge.Cuts` sink notches, `90 Ω` differential pairs on `F.Cu` over solid `In1.Cu` GND, and `B.Cu` perimeter `SHIELD` tie. `kicad-cli` ERC 0 errors; DRC **0 errors**, **0 unconnected**, **0 schematic parity issues** (only the 4 pre-existing `J1`/`J5` silkscreen edge-clipping warnings). Exported fab package: `fab-rev1.4/` (`Dachshund70-Hub-rev1.4.step`, `-bom.csv`, `-cpl.csv` — double-check `C2763019` CPL 180° orientation in JLCPCB 3D viewer before ordering).

Rev 1.2 (2026-12-12). Goes on the back of the case in place of the USB-C daughterboard, for the wired mainboard
(`hardware/Dachshund70-Wired/`). KiCad 10, 4 layers, 80 × 22 mm with R5 corners (the mainboard's radius), every
part on top, every port's mouth on the back edge (y = 0). ERC 0; DRC 0 errors, 0 unconnected, schematic parity
clean (the only warnings are the ports' silkscreen crossing the back edge, which the fab clips, and U1's footprint
differing from the stock library copy). Not ordered, not tested. STEP: `hardware/step/Dachshund70-Hub-v02.step`.

Rev 1.0 (2026-11-24) was 2 layers with the USB lines as 0.15 mm tracks from the grid router. Rev 1.1 keeps the
schematic and re-does the USB routing as proper 90 Ω pairs (below).

Rev 1.2 only adds silkscreen names (KEYBOARD, PC, USB-C and the board's name); copper and parts are as rev 1.1.

## Ports

| Ref | Port | Hub port | |
|---|---|---|---|
| J1 | USB-C, to the PC | upstream | CC1/CC2 5.1k pull-downs, USBLC6 (U2), 1.1 A PTC (F1) |
| J2 | JST-SH 6P, to the keyboard (mainboard J1) | 1 | 1 VBUS, 2 D−, 3 D+, 4 GND, 5-6 not connected |
| J3 | USB-A | 2 | USBLC6 (U4) |
| J4 | USB-A | 3 | USBLC6 (U5) |
| J5 | USB-C | 4 | USBLC6 (U6); 56k Rp on CC1/CC2 (default USB power, 500 mA) |

## Hub

- **CH334F** (U1, QFN-24): USB 2.0, high-speed upstream and downstream, one transaction translator per port
  (MTT), so the keyboard's full-speed traffic doesn't hold up a high-speed mouse (an 8 kHz mouse runs at high
  speed and passes straight through). All three back ports and the keyboard share the one 480 Mbit/s link to the PC.
- Bus-powered: PSELF tied low. RESET#/CDP left open (internal pull-up, as the datasheet recommends).
  OVCUR#, PWREN# and the LED pins are not used.
- 12 MHz crystal (Y1) with no load capacitors: the CH334 has them built in (datasheet 1.1).
- V5 from VBUS (10 µF + 100 nF), VDD33 from its own LDO (1 µF + 100 nF).

## Stackup and USB routing

JLC's **JLC04161H-7628** 4-layer stackup, 1.6 mm (order it with impedance control):

| Layer | Use |
|---|---|
| F.Cu (1 oz) | parts, USB pairs, short signals |
| prepreg 7628, 0.2104 mm, εr 4.4 | |
| In1.Cu | solid GND: the return path under every USB pair |
| core 1.065 mm | |
| In2.Cu | power planes: VBUS_PORTS (x < 54.6) and VBUS (x > 55.2) |
| prepreg 7628, 0.2104 mm | |
| B.Cu (1 oz) | a few short links (CC lines, VBUS_RAW, the keyboard's D−), GND pour |

- Every high-speed pair (upstream, ports 2-4) is a 0.3 mm / 0.2 mm gap coupled pair on F.Cu over the In1 ground
  plane: about 90 Ω differential (2D field solve: 90.5 Ω with solder mask; check in JLC's impedance calculator
  when ordering). Netclass `USB`; the copper pours keep 0.3 mm away from the pairs (`.kicad_dru`).
- No pair changes layer or crosses a plane split. Each pair runs straight through its USBLC6 (pins 6→1 and 4→3
  under the package) and splits symmetrically around the centre pin, so the split adds no skew; the centre pin's
  via (GND or VBUS) sits inside the split.
- Length matching (D+ vs D−, pad to pad): upstream 16.70 / 16.90 mm, port 2 54.50 / 54.27, port 3 33.96 / 33.94,
  port 4 18.92 / 18.72. The corners' skew is taken out by small bumps on the shorter line.
- USB-C (upstream J1 and port 4 J5): the pair lands on B6 (D+) and A7 (D−); A6 joins B6 over the top of the pads,
  B7 joins A7 underneath. Stubs are under 1.5 mm.
- Port 1 (the keyboard, full speed only) is 0.2 mm tracks to J2; D− hops to B.Cu once to cross D+.
- Parts moved for the pairs: U2/U6 under their USB-C connectors, R1/R2/R5/R6 beside them, U4/U5 0.9 mm up,
  U3 with R4 and C8 to x 32, C1/C2/C7 into a row at y 18.4, C3/C4 next to U1's V5 pin, Y1 turned 180°.
- `tools/rev11_usb_reroute.py` is the script that made rev 1.1 from rev 1.0 (pcbnew Python, KiCad 10).

## Port power

The three back ports share an SY6280AAC current-limited switch (U3, always on, ISET 6.8k) with 3 × 22 µF on
its output; the keyboard port takes VBUS before the switch, so a short on a back port can't reset the keyboard.
Upstream VBUS has 10 µF at most on it (USB's inrush limit).

Everything is powered from the PC's one port: about 500 mA from a USB-A port on the PC, 1.5-3 A from a USB-C port
that offers it. The keyboard's RGB comes out of the same budget (see the mainboard README).

## Open checks

- **SY6280AAC:** the pin order in `Dachshund70-Hub.kicad_sym` (1 OUT, 2 GND, 3 ISET, 4 EN, 5 IN) and the current
  limit (6.8k, expected to give about 1 A) are from memory; check both against Silergy's datasheet before ordering.
- **USB-A footprint:** the XKB U231-091N-4BLRA00-S (C2880618) is a 9-pin (USB 3) receptacle; only pins 1-4 are
  used. Check its front edge against the drawing (placed so its mouth is flush with the board edge).
- The case needs a new back opening for 2 × USB-A, 2 × USB-C and the board's 80 mm width (case thread).
