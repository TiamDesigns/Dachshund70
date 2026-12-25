# Case v72 (rev4-v29): review

Numbers, cuts and program output behind `../dfx-report/Dachshund70-Case-rev4-v29-report-v21.pdf`. Model: `../Dachshund70-Case-rev4-v29-3dp.sc`. Print files: `../3dp-quote-v72/`. All results are calculated; nothing has been printed.

**Verdict: passes, with the limits below.** The outside, knob, plate v15, boards, screws, feet and inserts did not change.

| Item | v71 | v72 |
|---|---|---|
| Room of the knob pin, up and down | 0.16 mm | 0.05 mm |
| Way round the pin with plastic within 0.1 mm | 58 % | 85 % |
| Gaskets facing the right way in the assembly | 6 of 12 | 12 of 12 |
| Encoder cable in the drawing | through the mainboard | 1.6 mm clear or more |
| Unwanted clashes (399 solids, 1,352 of 1,406 close pairs tested, 54 open shapes not testable) | not run on the whole file | 0 |
| Side play before the screws are in | 0.49 mm | 0.48 mm |

## Known limits

- JLC's print tolerance of about 0.2 mm is larger than the room of the pin. A post 0.2 mm too tall presses the pin into the top shell (about 40 N, 8 MPa, estimated); 0.2 mm too short leaves about 0.25 mm of room.
- With the top shell 0.3 % small the cradle touches it (0.08 mm3 overlap).
- Three smooth dips about 0.6 mm deep beside the back screw posts stay; filling them made sharp corners.
- Foam dropped straight down catches under the back gasket seats; back edge first is clear.
- Not repeated on v72: SolidCraft's stricter body check, the zebra check, the cost and use review, the overall strength of the bottom shell and the 4,000-kit keycap simulation.
- Not checked: wear, drops, or any printed part.

`build-scripts/` holds the scripts for the two shell changes, the assembly, the pin and the clash check, for reference. They need helper files that are not in the repo.
