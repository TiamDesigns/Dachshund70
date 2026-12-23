# Dachshund70 JLC cart, notes v27, 2026-12-23 (prices from 18:34 local) (two kits, not ordered)

**DON'T ORDER THIS CART.** The shells and knobs in it are v65 (commit 3850bf0), and v65 has a reported fault: the knob's pin can't get into the top
shell. The fault is being checked, and a v66 will probably replace v65. Hub rev 1.5 and plate v13 stay in the cart. Order only after Tiam has
approved the final case.

v65 replaces v64: the two left corner screw holes moved outward in both shells, for a thicker wall beside their inserts.
Prices and weights are the same as with v64. Hub rev 1.5 and the shells only fit each other, so order both or neither.

US$ as shown by JLC; C$ at 1.435. The mainboard cart item is named rev3.4-v01: its gerbers and parts list are identical to v02, and the v02
placement file is what was uploaded. The hub uses gerbers v01 with parts list and placement file v02.

| Item | Settings | US$ | C$ |
|---|---|---|---|
| Mainboard rev 3.4, 5 boards | 2-layer, green, 1.6 mm, leaded HASL | 21.90 | 31.43 |
| Mainboard assembly, 2 boards | Economic, bottom side, 20 part types, placement confirmation on | 56.34 | 80.85 |
| Hub rev 1.5, 5 boards | 4-layer JLC04161H-7628, green, leaded HASL | 8.00 | 11.48 |
| Hub assembly, 2 boards | Economic, top side, 16 part types | 39.67 | 56.93 |
| FR4 plate v13, 5 plates | white, black text, OSP | 23.80 | 34.15 |
| Encoder rev 5.5, 5 bare boards | leaded HASL | 2.20 | 3.16 |
| Bottom shell v65, 2 | 9600 resin, white, general sanding, inserts fitted by JLC | 31.54 | 45.26 |
| Top shell v65, 2 | same | 28.56 | 40.98 |
| Knobs v65, 2 | same, no inserts | 1.28 | 1.84 |
| **Goods** | | **213.29** | **306.07** |
| Coupon applied in the cart (4-layer PCB $5) | | -5.00 | -7.18 |
| **Goods after coupon** | | **208.29** | **298.90** |
| Shipping to Canada, UPS Express Saver, 4.96 kg | DHL 77.52, FedEx 96.27 | 68.11 | 97.74 |
| **Shipped, after coupon, before import tax** | | **276.40** | **396.63** |
| Shipped, without the coupon | | 281.40 | 403.81 |

## Lowest shipped price with the current cart
Evidence pictures are in the project files, `fab/wired-build-v13/cart-evidence/`.

| Way to order | Before JLCONE's random discount | After it ($1 to $20 per order) |
|---|---|---|
| Cart as it is, $5 coupon | US$276.40, C$397 | not counted |
| One order, a $15 coupon | US$266.40, C$382 | C$354 to 381 |
| **Two orders: everything but the hub, then the hub** | US$252.90, C$363 | **C$306 to 360** |

Two orders: 213.29 goods - 15 (3D printing coupon) - 15 (assembly coupon) + 68.11 UPS + 1.50 Global Standard Direct Line for the hub
(0.29 kg). JLC allows one coupon per order, so the second order is what makes the second $15 usable. Both coupons read "orders over $1
excluding freight" and end 2027-01-19. The JLCONE discount is random, so C$350 is likely but not certain.

**Not confirmed:** checkout does not show coupons or the JLCONE discount before "Submit Order". The order goes to file review first and is
paid afterwards, so the coupons are picked at payment. If they don't appear there, don't pay.

### Shipping
- UPS Express Saver is the cheapest courier for the whole order (DHL 77.52, FedEx 96.27). The cheaper direct line only takes parcels up to
  1.5 kg, US$99 and 55 x 40 cm. JLC's combined shipping isn't offered on this account.
- Direct line prices: hub 1.50, encoder 1.50, hub + encoder 10.16, bottom shells + knobs 17.10, plate 17.42, top shells + knobs 18.71.
  Splitting more than the hub off costs more than it saves, because UPS's price for the rest falls slowly (4.78 kg without the hub is still 68.11,
  3.81 kg 57.07).
- The whole cart is 4.96 kg by JLC's estimate. The next price step was not seen; it may start at 5 kg, so don't add anything without
  checking shipping again. The splits and the direct line prices other than the hub's were measured with the v58 cart.
- JLC charges the larger of real and volume weight, as an estimate, and may adjust the shipping cost if the real weight differs. It doesn't publish the divisor.

### Import tax (paid to the carrier, not in the prices above)
JLC's checkout says duty, tax and the carrier's clearance fee are collected at or before delivery. Figured at 12% sales tax.
| | Tax | Carrier fee | Total |
|---|---|---|---|
| One order | C$34 | UPS C$12 minimum + GST | about C$47 |
| Two orders | C$31 | the same + Canada Post C$9.95 | about C$54 |

Printed circuits enter Canada duty-free (tariff 8534.00). Assumed, not confirmed: no duty on the printed shells either, and Canada Post delivering the direct line parcel. Fees: UPS 2026 guide as
quoted by hscode.ca. Provincial tax at the border: CBSA memorandum D2-3-6. The two-order way stays ahead by about C$12 plus the second discount.

### Settings tried that don't help
Cardboard packaging costs $3.64 more; sanding is free already; no cheaper flash, regulator or ESD part fits without losing something; a hub
on break-off tabs goes past JLC's 250 x 250 mm assembly limit; the free-parts and December coupons don't fit this order.

The shells include 20 M3*4*3 inserts (10 per keyboard), about US$10.52.

## Shells v65 as JLC reads them
| Part | Volume in the design | Volume in JLC | Inserts per part |
|---|---|---|---|
| Top shell (STL) | 109.02 cm3 | 109.02 cm3 | 8, with drawing |
| Bottom shell (STEP) | 174.73 cm3 | 174.73 cm3 | 2, with drawing |
| Knob (STEP) | 8.26 cm3 | 8.25 cm3 | none |

Shells and knobs for two kits weigh 1.7 kg on the quote page, over the direct line's 1.5 kg. All three have the customs description "Plastic
Keyboard Enclosure, HS 847330". Changing the insert size in the form removes an uploaded drawing: choose the size first.

**Insert holes, measured in the files:** all 10 are 3.6 mm wide and 5.0 mm deep, as JLC's form asks for an M3*4*3 insert. JLC's example drawing has
3.0 mm of wall around the hole. Measured straight out from the hole over the insert's 3 mm length, F1 now has 3.00 mm (v64: 1.95), R1 3.23 mm
(v64: 2.24) and the rest 2.98 mm.

**Remaining thin spot:** past the insert, the empty end of the two corner holes comes close to the sloped outside. The shortest distance is 1.11 mm at R1
(back left; v64: 1.68) and 1.48 mm at F1. JLC's upload page asks for walls over 1.2 mm and no part thinner than 0.8 mm, so R1 is slightly
under the wall figure. Nothing presses on that spot, and the form raised no flag. Check it again on v66.

## Placement check in JLC's 3D preview
Each part type was viewed up close against its pads, holes and pin-1 mark.
- **Mainboard (placement v02), all 20 types right:** U1, U2, U3, Y1, L1, J1/J5, J4, SW1/SW2, hot-swap sockets, 1N4148W diodes, R1/R2,
  R3/R4, R5/R10, R11 and the six capacitor types. With v01 the 79 sockets and the diodes D114 and D506 were turned 180 degrees. Not every
  one of the 79 sockets was zoomed into; in the full-board view all face the same way and clear their centre holes.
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

## Before paying
- Approve JLC's placement check for the mainboard within 72 hours, or it is approved automatically: sockets clear of the centre holes,
  D114 and D506 bands at the closed end of the printed box, L1's dot at the silkscreen dot, pin 1 of U1, U2, U3 and Y1.
- The cart shows only the $5 coupon; pick the $15 ones at payment (see above).

## Cables (not in the cart, JLC has no matching ones)
3x JST SH 1.0 6-pin (one cut in half for the two encoder boards) and 2x GH1.25 13-pin, plugs on both ends, pin 1 to pin 1.
