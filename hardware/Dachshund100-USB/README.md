# Dachshund100 USB-C daughterboard

Rev 1.0 (2026-12-05). The Dachshund100's only USB port: a USB-C receptacle on an 18 × 19 mm board, joined to
the mainboard's J1 by an 8-pin JST-SH cable. KiCad 10, 2 layers, every part on the top.

Status: schematic ERC 0; board DRC: 0 unconnected, schematic parity clean. What DRC still lists is accepted:
the four M2 holes' courtyards overlap the receptacle's and the JST's (as on a UDB-C; the screw heads clear the
bodies), the receptacle's own silkscreen runs past the top edge (the fab clips it), and U1's ground pad has a
track rather than two thermal spokes. Not ordered, not tested.

## Circuit

- **J1** HRO TYPE-C-31-M-12 (C165948), USB 2.0.
- **R1, R2** 5.1k Rd on CC1 and CC2: the board is a sink, so any USB-C charger or port turns VBUS on. CC1 and
  CC2 also go down the cable, so the mainboard can read the port's current from the CC voltage.
- **F1** 2 A hold / 3.5 A trip PTC (Ruilon SMD1206P200TF, C20988), between the receptacle and everything else.
  2 A matches the cable: JST-SH carries 1 A per pin, and VBUS and GND get two pins each.
- **U1** USBLC6-2SC6 (C7519) ESD protection on D+ and D−, flow-through, its VBUS pin on the fused VBUS.
- **C1** 100 nF on VBUS.
- **J2** JST SM08B-SRSS-TB (C160407): 1-2 VBUS, 3 D−, 4 D+, 5 CC1, 6 CC2, 7-8 GND, the same order as the
  mainboard's J1. The cable is a pre-made JST-SH 8P lead with pin 1 to pin 1. Sellers may call that
  "reverse"; see Cables in `hardware/Dachshund70-Wired/README.md`.

LCSC stock on 2026-12-05: C165948 345,505; C20988 4,640; C7519 4,265; C160407 144,930.

## Mechanical

The receptacle and the four M2 holes (14 × 12.5 mm apart, 2 mm in from the sides and the top) are where they are
on a Unified Daughterboard (UDB-C), so a case cut for that board's port and screws fits this one. The board is
2.5 mm longer than a UDB-C (19 mm) to fit the 8-pin JST below the bottom holes; its mouth is 0.75 mm in from
the bottom edge. The receptacle's shell stands 0.7 mm past the top edge.

## Files

Generated: `tools/build.sh` (schematic from `tools/circuit.py`, ERC, unrouted board), then `tools/route.sh`
(the mainboard's grid router, with the hand-placed power copper in `tools/pre.json`, and the GND pours).
