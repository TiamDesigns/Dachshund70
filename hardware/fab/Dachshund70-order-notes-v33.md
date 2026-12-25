# Dachshund70 JLC cart, notes v33, 2026-12-24 (two kits, not ordered)

**DON'T ORDER YET (2026-12-25):** the cart still holds the v69 shells and knobs; case v71 replaces them (skip v70). The boards and the plate stay. The swap needs Tiam at the PC, after Tiam has looked at v71.

**v71 files, measured** (`hardware/case/3dp-quote-v71/`, commit 32c17d5, `claude/project-thread-gpncl2`; copies in project files `fab/wired-build-v13/shells-v71/` and in `build/jlc-v12` on the PC):
- Top shell 110.48 cm3, 24.71 mm tall, lies level (v69: 111.02). Bottom shell 178.40 cm3 (v69: 178.41). Knob mesh identical to v69's. Bottom shell and knob meshes identical to v70's. Each part is one closed piece.
- All 10 insert holes are 3.6 mm wide and 5.00 mm deep, at the drawings' positions, with walls and resin beyond as in v69. Drawings: 8 and 2 inserts.
- Expect about the same price as v69; not quoted yet. Upload `Top_Shell_v71.stl`, not the `_assembly_position` file.
- Beside the bosses at R1 to R3 the new gasket walls leave notches as narrow as 0.4 to 0.8 mm. They may partly fill with resin; they have no function.

**Nothing is ordered; Tiam places the orders.** Step by step instructions: the Claude Doc "Dachshund70 JLC ordering instructions".

To settle before paying:
- **JLC hasn't confirmed inserts in 9600 resin.** Its form accepts them; its engineers only look after the order is submitted.

Optional: measure the screen (mounting holes 60 x 41 mm apart, glass 73.06 x 50.54 mm). Waveshare's own 3D model of the ordered screen fits case v69 with at least 0.2 mm
around the glass (checked by the engineering report's thread).
Waveshare sells two versions and doesn't say which one the model shows. If the back is marked "V2" or "Rev1.1", the size could differ slightly, so measure that one.

Don't use older versions: mainboard rev 3.4 to 3.7, plate v13 or v14, or any case before v69. Hub rev 1.5 and the shells only fit each other, so order both or neither.

US$ as shown by JLC; C$ at 1.435. Files: project files `fab/final-boards-v02/` (commit bd364a7) and `hardware/case/3dp-quote-v69/` (commit bbcd338, `claude/project-thread-gpncl2`). The mainboard uses the rev 3.8 v01 files. The hub uses gerbers v01 with parts list and placement file v02.

| Item | Settings | US$ | C$ |
|---|---|---|---|
| Mainboard rev 3.8, 5 boards | 2-layer, green, 1.6 mm, leaded HASL | 21.90 | 31.43 |
| Mainboard assembly, 2 boards | Economic, bottom side, 20 part types, placement confirmation on (0.45) | 56.34 | 80.85 |
| Hub rev 1.5, 5 boards | 4-layer JLC04161H-7628, green, leaded HASL | 8.00 | 11.48 |
| Hub assembly, 2 boards | Economic, top side, 16 part types, placement confirmation on (0.45) | 40.10 | 57.54 |
| FR4 plate v15, 5 plates | white, black text, OSP, 306.78 x 130.7 mm | 23.30 | 33.44 |
| Encoder rev 5.5, 5 bare boards | leaded HASL | 2.20 | 3.16 |
| Bottom shell v69, 2 | 9600 resin, white, general sanding, inserts fitted by JLC | 32.90 | 47.21 |
| Top shell v69, 2 | same | 28.70 | 41.18 |
| Knobs v69, 2 | same, no inserts | 1.34 | 1.92 |
| **Goods** | | **214.78** | **308.21** |
| Coupon the cart applies by itself (4-layer PCB $5) | | -5.00 | -7.18 |
| Shipping to Canada, UPS Express Saver, 5.10 kg | | 72.53 | 104.08 |
| **Shipped, after coupon, before import tax** | | **282.31** | **405.11** |

## Lowest shipped price
Evidence pictures are in the project files, `fab/wired-build-v13/cart-evidence/`.

| Way to order | Before JLCONE's random discount | After it ($1 to $20 per order) |
|---|---|---|
| Cart as it is, $5 coupon | US$282.31, C$405 | not counted |
| One order, a $15 coupon | US$272.31, C$391 | C$362 to 389 |
| **Two orders: everything but the hub, then the hub** | US$254.39, C$365 | **C$308 to 362** |

Two orders: 214.78 goods - 15 (3D printing coupon) - 15 (assembly coupon) + 68.11 UPS + 1.50 Global Standard Direct Line for the hub
(0.29 kg). JLC allows one coupon per order, so the second order is what makes the second $15 usable. Both coupons read "orders over $1
excluding freight" and end 2027-01-19. The JLCONE discount is random, so C$350 is possible but not certain.

**Not confirmed:** checkout does not show coupons or the JLCONE discount before "Submit Order". The order goes to file review first and is
paid afterwards, so the coupons are picked at payment. If they don't appear there, don't pay.

### Shipping
- UPS Express Saver is the cheapest courier for the whole order (without the hub: UPS 68.11, DHL 77.52, FedEx 96.27). The cheaper direct line only takes parcels up to
  1.5 kg, US$99 and 55 x 40 cm. JLC's combined shipping isn't offered on this account.
- Direct line prices (the hub read 2026-12-24, the others with the v58 cart): hub 1.50, encoder 1.50, hub + encoder 10.16, bottom shells + knobs 17.10, plate 17.42, top shells + knobs 18.71.
  Splitting more than the hub off costs more than it saves, because UPS's price for the rest falls slowly (4.93 kg without the hub is 68.11,
  3.81 kg 57.07).
- The whole cart is 5.10 kg by JLC's estimate, past a price step: UPS is 68.11 at 4.96 kg and 72.53 now. Taking the hub off brings the rest
  back to 4.93 kg and 68.11.
- JLC charges the larger of real and volume weight, as an estimate, and may adjust the shipping cost if the real weight differs. It doesn't publish the divisor.

### Import tax (paid to the carrier, not in the prices above)
JLC's checkout says duty, tax and the carrier's clearance fee are collected at or before delivery. Figured at 12% sales tax.
| | Tax | Carrier fee | Total |
|---|---|---|---|
| One order | C$34 | UPS C$12 minimum + GST | about C$47 |
| Two orders | C$31 | the same + Canada Post C$9.95 | about C$54 |

Printed circuits enter Canada duty-free (tariff 8534.00). Assumed, not confirmed: no duty on the printed shells either, and Canada Post delivering the direct line parcel. Fees: UPS 2026 guide as
quoted by hscode.ca. Provincial tax at the border: CBSA memorandum D2-3-6. The two-order way stays ahead by about C$19 plus the second discount.

### Settings tried that don't help
Cardboard packaging costs $3.64 more (the mainboard uses the free antistatic bubble film); sanding is free already; no cheaper flash, regulator or ESD part fits without losing something; a hub
on break-off tabs goes past JLC's 250 x 250 mm assembly limit; the free-parts and December coupons don't fit this order.

The shells include 20 M3*4*3 inserts (10 per keyboard), about US$10.52.

## Shells v69 as JLC reads them
| Part | Volume in the design | Volume in JLC | Inserts per part |
|---|---|---|---|
| Top shell (`Top_Shell_v69.stl`) | 111.02 cm3 | 111.02 cm3 | 8, with drawing |
| Bottom shell (STEP) | 178.41 cm3 | 178.39 cm3 | 2, with drawing |
| Knob (STEP) | 8.53 cm3 | 8.54 cm3 | none |

`Top_Shell_v69.stl` already lies level (24.71 mm tall). Don't upload `Top_Shell_v69_assembly_position.stl`: it is tilted, and JLC charges for the extra height.
All three have the customs description "Plastic Keyboard Enclosure". Changing the insert size in the form removes an uploaded drawing: choose the size first.

**Insert holes, measured in the files:** all 10 are 3.6 mm wide and 5.00 mm deep, as JLC's form asks for an M3*4*3 insert, with 2.98 to 3.23 mm of wall beside
them (JLC's example shows 3.0). At least 8.2 mm of resin lies beyond the top shell's holes, and 0.85 mm under H1 and H2 in the bottom shell. The form raised no flag.

## Stock
Every part on the mainboard and hub was in stock at JLC on 2026-12-24. The lowest are the 13-pin connector C54618752 (1,340, 2 needed), the USB-A
socket C2763019 (1,825, 4 needed). The crystal C20625731 has 3,999 and the RP2350B C42415655 has 4,455.

## Placement check in JLC's 3D preview
Each part type was viewed up close against its pads, holes and pin-1 mark.
- **Mainboard rev 3.8 (placement v01), right:** seen up close: U1, U2, U3, Y1, J1/J4/J5 (pin 1 at the printed mark), L1 (dot at the silkscreen dot), SW1/SW2,
  C16/C17/C23, C30/C31, D506 (band at the closed end of the printed box) and sockets SW213 and SW313 (clear of the centre hole); all 79 sockets were seen turned the
  same way in the full-board view. The placement file is byte-identical to rev 3.6's, where all 20 types were checked up close. Not every socket and diode was zoomed
  into. J4 (C54618752) must be picked by hand after a parts list upload. Pictures: `fab/wired-build-v13/jlc-preview-tiles/mainboard-rev3.8-*`.
- **Plate v15, right:** outline, six gasket arms and their slots are cut through on both sides and match the design. Pictures: `plate-v15-*` there.
- **Hub rev 1.5 (placement v02), all 27 parts of 16 types right:** C1 to C8, F1, FB1, J1 to J5, R1, R2, R4 to R6, U1 to U6 and Y1, each at its
  pads. U1 to U6, Y1 and J2 have pin 1 at the printed mark, and the USB connectors' mouths are at the board edge. The first placement file
  (v01) had no JLC corrections: U1 to U6 were turned 90 degrees, J1/J5 were 1.46 mm off and J3/J4 5.05 mm off. Don't upload it.
  J3/J4 (C2763019) must be picked by hand after a parts list upload. Pictures: `fab/wired-build-v13/jlc-preview-tiles/hub-rev1.5-*`.

## Hot-swap sockets
HanElectricity CPG151101S11-2 (C49352235), Kailh pattern: two posts of 2.90 mm, 6.35 x 2.54 mm apart, into the board's 3.05 mm holes.
US$0.0365 each at 100+, 161 with spares. It is the cheapest in stock: the only other one, CPG151101S11-16 (C41430893, purple, same
dimensions), is US$0.0367 at that quantity. Kailh's own are pre-order with no stock.

## Inserts in JLC's form
The form lists the inserts for "Nylon, Plastic, and Resin parts" and wants a 3.6 mm hole, 5.0 mm deep, for M3*4*3; its example shows a
3.0 mm wall. It raised no flag on wall thickness or flatness. JLC still reviews price and parts after ordering.

## Via holes
No via hole in mainboard rev 3.8 or in the hub comes within 0.05 mm of a solder pad, except the ones meant to be under U1's ground pad (measured in the board files).
The same measurement finds the faults in rev 3.6.

## Before paying
- Optional: measure the screen (top of this file).
- Approve JLC's placement checks for the mainboard and the hub within 72 hours, or it is approved automatically: sockets clear of the centre holes,
  D114 and D506 bands at the closed end of the printed box, L1's dot at the silkscreen dot, pin 1 of U1, U2, U3 and Y1.
- On the hub: pin 1 of U1 to U6, Y1 and J2 at the printed mark, USB ports at the board edge.
- The cart shows only the $5 coupon; pick the $15 ones at payment (see above).

## Cables (not in the cart, JLC has no matching ones)
3x JST SH 1.0 6-pin (one cut in half for the two encoder boards) and 2x GH1.25 13-pin, plugs on both ends, pin 1 to pin 1.
