# Case v69 (rev4-v26): final review

Numbers, pictures and program output behind `../dfx-report/Dachshund70-Case-rev4-v26-report-v18.pdf` (19 pages, plain language). Model: `../Dachshund70-Case-rev4-v26-3dp.sc`. Print files, insert drawings and build pictures: `../3dp-quote-v69/`. All results are calculated; nothing has been printed.

**Verdict: passes, with the limits below.** Only the top shell differs from v68. The bottom shell and knob have the same shape under a new name. No board, plate, screw, foot or insert moved.

## Changed in v69

| Change | v68 | v69 |
|---|---|---|
| Lip in front of the screen glass | 0.65 mm (JLC minimum 0.8) | 1.7 mm |
| Inside corners beside the two left corner screws | sharp | R1.5 |
| Steps of 0.01 mm or less in the top shell | 20 | 1, of 0.0003 mm |

## Metrics

`metrics.json` has the same figures for programs.

| Item | Result |
|---|---|
| Volume, top / bottom / knob | 111.02 / 178.41 / 8.53 cm3 |
| Faces, top / bottom / knob | 887 / 1,476 / 141, each one closed solid, valid in FreeCAD |
| Cuts through the parts | 1,434; areas add up to the volumes within 1%; 0 loose bits, 0 pinholes |
| Thinnest wall, top | 0.85 mm (roof over the knob pin) |
| Thinnest wall, bottom | 0.81 to 0.9 mm (hub back wall), 0.85 mm (under hub inserts); 0.35 mm only inside the engraved port icon |
| Outside edges of the bottom shell that are G2 | 3,936 mm |
| Outside edges that are only G1 | top shell: R2 along the top edge and R1 at the foot of the slope |
| Trapped resin, joint side down, top / bottom | 0 / 1.8 cm3 (bottom on its long edge: 0) |
| Front height with feet / back height | 19.0 / 27.8 mm |
| Shell overlap at 0.997 to 1.003 scale and 0.35 mm shift | 0 mm3 |
| Free play, side / front to back | 0.49 / 0.40 mm |
| Insert holes | 10, 3.6 mm wide, 5.0 mm deep |
| Gaskets | 12, at least 36 mm2 of support, 0.25 mm squeeze |

## Strength

Compared with 55 MPa, JLC's published tensile strength for 9600 resin (81 MPa in bending; stiffness 3,200 MPa, the value used in the runs): https://jlc3dp.com/help/article/photosensitive-9600-resin. Report v17 compared with 50 MPa from a similar resin; no verdict changed. The 48 and 54 MPa cases stay limits because they leave little or no margin.

| Load | Movement | Peak stress | Verdict |
|---|---|---|---|
| Bottom shell rim, 200 N | 1.68 mm | 17.7 MPa | pass |
| Floor, 50 N | 2.28 mm | 21.0 MPa | pass |
| Twisting the open bottom shell, 60 N | 13.8 mm | 48.4 MPa | limit: only while open |
| Bar between key rows, 30 N | 1.79 mm | 27.4 MPa | pass |
| Front bar, 30 N | 0.96 mm | 14.2 MPa | pass |
| Strip left of the screen, 30 N | 2.5 mm | 40.6 MPa | limit: rests on the glass after 0.39 mm (about 5 N) |
| Bar between screen and knob, 30 N | 1.37 mm | 60.5 MPa | limit: rests on the glass after 0.39 mm (about 8.5 N) |
| Screw boss, 250 N pull | 0.03 mm | 19.4 MPa | pass |
| Gasket ledge over the USB board, 20 N / 60 N | 0.7 / 2.1 mm | 18 / 54 MPa | pass / limit |

## Known limits

- The two G1 edges could not be rebuilt as G2 in SolidCraft or FreeCAD. The difference is smaller than one print layer.
- SolidCraft's stricter check flags two edges of the bottom shell as needing repair. FreeCAD finds the file valid, the mesh is closed and the cuts show nothing wrong.
- The screen must go in before the mainboard, and the case must close with its back edges 3 to 13 mm apart.
- The sweep program marks 23 "cracks" and 29 "thin" spots in the two shells, and many on the knob's grooves. Each is a cut that grazes a slope, boss, tongue, groove or the port icon.
- Heat: JLC lists 9600 as softening under load from 53 to 59 °C and not suited to sunlight or high temperatures. Keep it out of hot cars and direct sun.
- Not checked: loose wires, drops, or any printed part.
- Before ordering: measure the screen (holes 60 x 41 mm, glass 73.06 x 50.54 mm) and have JLC confirm the ten inserts.

## Files

- `pictures/`: cuts in three directions, 12 zebra pictures and one sheet of them.
- `check-output/`: raw output. `way` and `drv` = parts and screwdriver going in; `scale`, `play`, `fitC` = fit; `thin`, `thinb` = walls of top and bottom; `sweep` = the cuts; `g2F` = continuity; `prnt` = printing positions; `fe_*` = strength; `fcf` = FreeCAD validity.
