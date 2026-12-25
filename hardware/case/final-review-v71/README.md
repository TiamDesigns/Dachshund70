# Case v71 (rev4-v28): review

Numbers, cuts and program output behind `../dfx-report/Dachshund70-Case-rev4-v28-report-v20.pdf`. Model: `../Dachshund70-Case-rev4-v28-3dp.sc`. Print files: `../3dp-quote-v71/`. All results are calculated; nothing has been printed.

**Verdict: passes, with the limits below.** The outside, bottom shell, knob, plate v15, boards, screws, feet and inserts have the same shape as in v70.

| Item | v70 | v71 |
|---|---|---|
| Keycap to bezel | 0.55 to 0.94 mm | 0.92 to 0.94 mm |
| Kits where a keycap touches (4,000 random kits, 0.3 mm keycap wobble) | 3.5 % | 0.03 % |
| Same, every shell 0.3 % small | 27 % | 0.7 % |
| Inside radius of the gasket walls | about 0.5 mm | 2.3 mm (sock end 2.5 mm) |
| Wall behind the gaskets | 1.6 mm, 1.3 mm at the socks, with steps | 1.3 mm, flat |
| Support under each sock | 34.6 mm2 | 33.2 to 36.2 mm2 |
| Top shell volume / faces | 111.74 cm3 / 1,343 | 110.48 cm3 / 1,241 |
| Strength, top shell | up to 61 MPa beside the screen, glass ignored | within 1.5 MPa of v70 |

## Known limits

- Sock hardness (50 Shore A) and keycap wobble (0.3 mm) are assumed. Socks must be pushed fully onto the arms.
- Foam dropped straight down catches about 1 mm under the back sock seats; back edge first is clear.
- Sharp on purpose: screen glass seat, tongue and groove, engraved icon.
- Not repeated: SolidCraft's stricter body check, the zebra check, the cost and use review, bottom shell strength (`fevs.txt` and `thinb.txt` are the v70 results for the same shape).
- Not checked: loose wires, drops, or any printed part.

`build-scripts/` holds the scripts that made the top shell and its main checks, for reference. They need helper files that are not in the repo. Order: `open71`, `stop71`, `fin71 v`, `fin71 c`, `all71`, `ex71`.
