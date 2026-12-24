# Case v70 (rev4-v27): review

Numbers, cuts and program output behind `../dfx-report/Dachshund70-Case-rev4-v27-report-v19.pdf` (20 pages, plain language). Model: `../Dachshund70-Case-rev4-v27-3dp.sc`. Print files, drawings and pictures: `../3dp-quote-v70/`. All results are calculated; nothing has been printed.

**Verdict: passes, with the limits below.** The outside, plate v15, boards, screws, feet and inserts are the same as in v69.

## Changed in v70

| Change | v69 | v70 |
|---|---|---|
| End wall at each of the 12 gasket arms (top shell) | none | presses the sock 0.10 mm (four outer arms) or 0.20 mm |
| Side rib at each sock | 0.35 to 0.4 mm of play | presses 0.20 mm |
| Sharp inside corners | knob bay, side pockets, screw posts, wall roots, sock seats, hub ribs | rounded, 0.5 mm or more |
| Foam | model outline only | cutting guide for a 122 x 425 mm sheet |

## Figures

| Item | Result |
|---|---|
| Plate away from its place, 120 random kits (0.3% scale, 0.15 mm per wall) | 0.08 mm sideways, 0.07 mm front to back |
| Hardest press, sock end / side | 0.69 / 0.54 mm |
| Keycap to bezel | 0.55 mm right of five keys beside the screen, 0.92 to 0.94 mm elsewhere |
| Volume, top / bottom / knob | 111.74 / 178.40 / 8.53 cm3 |
| Faces, top / bottom / knob | 1,343 / 1,551 / 141, each one closed solid, valid in FreeCAD |
| Thinnest wall, top / bottom | 0.85 / 0.80 mm (0.35 mm in the engraved icon) |
| Gasket support | at least 34.6 mm2 each |
| Front / back height | 19.0 / 27.8 mm |
| Strength | same as v69 within 1 MPa |

The v69 README lists 2.1 mm of movement for 60 N on the gasket above the USB board. That was a copying mistake: the calculation gave 2.8 mm for v69 and v70.

## Known limits

- Sock hardness is assumed (50 Shore A). Socks must be pushed fully onto the arms.
- SolidCraft's stricter check flags one tiny face in the top shell STEP and two edges in the bottom one. FreeCAD finds both valid and the print meshes are closed.
- Sharp on purpose: screen glass seat, tongue and groove, engraved icon, 0.3 mm deep steps beside the socks.
- Not repeated: the zebra check and the cost and use review. See `../final-review-v69/`.
- Not checked: loose wires, drops, or any printed part.
