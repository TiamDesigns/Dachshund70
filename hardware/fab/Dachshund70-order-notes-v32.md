# Dachshund70 JLC cart, notes v32, 2026-12-23 (prices from 22:30 local) (two kits, not ordered)

**DON'T ORDER THIS CART.** Three things in it are out of date:
- **Mainboard rev 3.6:** some vias cut into solder pads. Rev 3.8 replaces it (rev 3.7 still had one, skip it): new gerbers, same parts list and placement values.
- **Shells and knobs v67** (commit 8fd21ef): case v69 replaces them.
- **Plate v13:** plate v15 replaces it (v14 was rejected).

Hub rev 1.5 and encoder rev 5.5 stay. Hub rev 1.5 and the shells only fit each other, so order both or neither.
Order only after the final design check has passed and Tiam has approved the final case.

US$ as shown by JLC; C$ at 1.435. The mainboard uses the rev 3.6 v01 files. The hub uses gerbers v01 with parts list and placement file v02.

| Item | Settings | US$ | C$ |
|---|---|---|---|
| Mainboard rev 3.6, 5 boards | 2-layer, green, 1.6 mm, leaded HASL | 21.90 | 31.43 |
| Mainboard assembly, 2 boards | Economic, bottom side, 20 part types, placement confirmation on (0.45) | 56.35 | 80.86 |
| Hub rev 1.5, 5 boards | 4-layer JLC04161H-7628, green, leaded HASL | 8.00 | 11.48 |
| Hub assembly, 2 boards | Economic, top side, 16 part types | 39.67 | 56.93 |
| FR4 plate v13, 5 plates | white, black text, OSP | 23.80 | 34.15 |
| Encoder rev 5.5, 5 bare boards | leaded HASL | 2.20 | 3.16 |
| Bottom shell v67, 2 | 9600 resin, white, general sanding, inserts fitted by JLC | 32.50 | 46.64 |
| Top shell v67, 2 | same | 28.44 | 40.81 |
| Knobs v67, 2 | same, no inserts | 1.34 | 1.92 |
| **Goods** | | **214.20** | **307.38** |
| Coupon applied in the cart (4-layer PCB $5) | | -5.00 | -7.18 |
| **Goods after coupon** | | **209.20** | **300.20** |
| Shipping to Canada, UPS Express Saver, 5.11 kg | DHL 138.98, FedEx 107.67 | 72.53 | 104.08 |
| **Shipped, after coupon, before import tax** | | **281.73** | **404.28** |
| Shipped, without the coupon | | 286.73 | 411.46 |

## Lowest shipped price with the current cart
Evidence pictures are in the project files, `fab/wired-build-v13/cart-evidence/`.

| Way to order | Before JLCONE's random discount | After it ($1 to $20 per order) |
|---|---|---|
| Cart as it is, $5 coupon | US$281.73, C$404 | not counted |
| One order, a $15 coupon | US$271.73, C$390 | C$361 to 388 |
| **Two orders: everything but the hub, then the hub** | US$253.81, C$364 | **C$307 to 361** |

Two orders: 214.20 goods - 15 (3D printing coupon) - 15 (assembly coupon) + 68.11 UPS + 1.50 Global Standard Direct Line for the hub
(0.29 kg). JLC allows one coupon per order, so the second order is what makes the second $15 usable. Both coupons read "orders over $1
excluding freight" and end 2027-01-19. The JLCONE discount is random, so C$350 is possible but not certain.

**Not confirmed:** checkout does not show coupons or the JLCONE discount before "Submit Order". The order goes to file review first and is
paid afterwards, so the coupons are picked at payment. If they don't appear there, don't pay.

### Shipping
- UPS Express Saver is the cheapest courier for the whole order (DHL 138.98, FedEx 107.67). The cheaper direct line only takes parcels up to
  1.5 kg, US$99 and 55 x 40 cm. JLC's combined shipping isn't offered on this account.
- Direct line prices: hub 1.50, encoder 1.50, hub + encoder 10.16, bottom shells + knobs 17.10, plate 17.42, top shells + knobs 18.71.
  Splitting more than the hub off costs more than it saves, because UPS's price for the rest falls slowly (4.94 kg without the hub is 68.11,
  3.81 kg 57.07).
- The whole cart is 5.11 kg by JLC's estimate, past a price step: UPS is 68.11 at 4.96 kg and 72.53 now. Taking the hub off brings the rest
  back to 4.94 kg and 68.11. The splits and the direct line prices other than the hub's were measured with the v58 cart.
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

## Shells v67 as JLC reads them
| Part | Volume in the design | Volume in JLC | Inserts per part |
|---|---|---|---|
| Top shell (`Top_Shell_v67_flat.stl`) | 109.30 cm3 | 109.30 cm3 | 8, with drawing |
| Bottom shell (STEP) | 175.73 cm3 | 175.71 cm3 | 2, with drawing |
| Knob (STEP) | 8.53 cm3 | 8.54 cm3 | none |

**Lay the top shell flat before uploading.** The design file is tilted 4 degrees. JLC read the tilted STL as 33.1 mm tall, which put the 3D parts at
2.11 kg and the top shells at US$29.42 for two with inserts. The same mesh turned level is 24.7 mm tall: 1.85 kg and US$28.44. The STEP is read
flat too, but with a wrong volume (111.07 cm3). `Top_Shell_v67_flat_insert_drawing.pdf` is the case drawing with only its file name and tilt note changed.

All three have the customs description "Plastic Keyboard Enclosure, HS 847330". Changing the insert size in the form removes an uploaded
drawing: choose the size first.

**Insert holes, measured in the files:** all 10 are 3.6 mm wide and 5.0 mm deep, as JLC's form asks for an M3*4*3 insert. The wall beside the insert
is 2.98 to 3.23 mm (JLC's example shows 3.0). The two left corner holes, F1 and R1, taper over their last 0.6 mm; their ends are 1.89 and 1.53 mm
from the sloped outside, and JLC asks for walls over 1.2 mm. The form raised no flag; JLC's own file review only happens after ordering.

## Stock
Every part on the mainboard and hub was in stock at JLC on 2026-12-23. The lowest are the 13-pin connector C54618752 (1,340, 2 needed), the USB-A
socket C2763019 (1,825, 4 needed). The crystal C20625731 has 3,999 and the RP2350B C42415655 has 4,455.

## Placement check in JLC's 3D preview
Each part type was viewed up close against its pads, holes and pin-1 mark.
- **Mainboard rev 3.6 (placement v01), all 20 types right:** U1, U2, U3, Y1 and J1/J4/J5 have pin 1 at the printed mark, L1's dot is at the
  silkscreen dot, and the sockets clear their centre holes in the full-board view. The bands of D114 and D506 are at the closed end of the printed box.
  C8, C18 and C20 are the 100 nF part (C1525) and C19 the 4.7 uF part (C23733), each on its pads. Not every one of the 79 sockets and 80 diodes
  was zoomed into; their positions and turns are the same as in the rev 3.4 v02 file, checked before. J4 (C54618752) must be picked by hand after
  a parts list upload. Pictures: `fab/wired-build-v13/jlc-preview-tiles/mainboard-rev3.6-*`.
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

## To do when mainboard rev 3.8, case v69 and plate v15 are final
- Board files: project files `fab/final-boards-v02/` (commit bd364a7). Mainboard rev 3.8's parts list and placement file are identical to rev 3.6's, and so
  are its outline, solder mask, paste and unplated holes; only copper, plated holes and back print differ. No via hole in rev 3.8 or in the hub comes
  within 0.05 mm of a solder pad, except the ones meant to be under U1's ground pad (measured in the board files; the same measurement finds the faults
  in rev 3.6). The hub and encoder files are the ones already in the cart.
- Swap all three in: check the mainboard's placement preview again, measure the holes, lay the top shell flat, then recheck prices, weight and shipping.
- "Confirm Parts Placement" is off for the hub. It costs US$0.45 on the mainboard, so probably the same there; turn it on with the swap if so.

## Before paying
- Approve JLC's placement check for the mainboard within 72 hours, or it is approved automatically: sockets clear of the centre holes,
  D114 and D506 bands at the closed end of the printed box, L1's dot at the silkscreen dot, pin 1 of U1, U2, U3 and Y1.
- The cart shows only the $5 coupon; pick the $15 ones at payment (see above).

## Cables (not in the cart, JLC has no matching ones)
3x JST SH 1.0 6-pin (one cut in half for the two encoder boards) and 2x GH1.25 13-pin, plugs on both ends, pin 1 to pin 1.
