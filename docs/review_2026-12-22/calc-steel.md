# calc-steel report: 56 [Steel] and 12 [Code] checks

## UNSAFE

**S1. Spiral crown ring has no check, and its spokes yield under dead weight alone** (rockhouse/scene.py:229-231)
- Fins 143 kN, glass helix 34 kN. The rods take 137 kN of that, 34.4 kN per spoke.
- Moment per spoke 34.4 x 1.31 m = 45 kNm. A 52 x 76 mm spoke resists 30.5 kNm even in 2205 (0.9 x 75e3 mm3 x 450).
- Factored with 1.9 kPa live: 83 kNm, ratio 2.7.
- 8 of the 13 rods are cut at a step-off, so the fins below hang from floor fins that are only "pinned for lateral restraint". A fin as a cantilever reaches 13.9 MPa at its root under self-weight; MOR is 10.3.
- Fix: deep tapered spokes (at least 130 mm at this width); floor fins seated vertically on the curbs. Confidence: high.

**S2. Hall column C1, check 9** (rockhouse/calcs/checks.py:242)
- KL is taken as 14 ft, but the hall has no second-floor beam: the column runs about 27 ft from the main floor to T1.
- Weak-axis Cr 748 kN against at least 1,510 kN above the main floor: ratio 2.0.
- "Chase gives further restraint" is not built: 47 mm clear each side.
- Even at 14 ft, the EN 1993-1-4 welded stainless curve (from memory) gives 1,654 kN against 1,789: 1.08. Wing column: 0.93.
- Fix: shimmed lateral guide at mid-height, plus a larger section. Confidence: high.

**S3. T1 vibration, checks 17 and 18** (checks.py:257, 269)
- Beam self-weight (2.18 kN/m) left out; span is 51.8 ft between column faces, not 51.
- 3.74 Hz, 3.70 coped, against the 4 Hz limit (reported 4.12 and 4.07).
- Uses the check's own 3.5 kPa dead. params dead.attic is 1.2, which gives 5.7 Hz; the column check uses 1.2, so the two disagree.
- Fix: settle the real dead load, or add about 17% to I. Confidence: high.

**S4. Upstairs egress, no check** (clauses read in the 2024 OBC on ontario.ca)
- 9.8.4.7(2): a spiral may be the only means of egress for at most 3 persons. The spirals alone serve four bedrooms and the attic.
- 9.9.9.1: the attic is two storeys above the exit. Its casement sills are about 10.3 m above grade (limit 7) and 1.33 m above the floor (limit 1).
- 9.8.3.3: a flight may rise 3.7 m at most; each storey rises 4.27 m with no landing.
- 9.8.4.7(1): handrails on both sides, the outer at least 1,070 mm high. The model has one, at 865-965 mm.
- README limit 13 covers only the basement.
- Fix: a conventional stair or an approved alternative solution. Confidence: high on the text; the building official decides.

**S5. Bedroom egress sills, checks 137, 139, 141, 143, 145, 147**
- Sill 1,326 mm above the floor in all six bedrooms; 9.9.10.1(2) allows 1,000. The checks test only area.
- Fix: make the low light the opening one. Confidence: high.

**S6. Window landing header seat, check 53** (checks.py:322)
- Girder and edge-member self-weight and the guards are left out: 35.1 kN, not 30.8 (limit 36).
- No prying counted. At an ASSUMED 75 mm eccentricity and 150 mm lever, tension is 17.6 kN of 24: 0.98 + 0.73 = 1.71, linear interaction.
- Fix: four anchors, or bearing in a pocket. Confidence: medium.

## WRONG

**S7. Rafters, checks 1, 3, 6, 8** (checks.py:228-238)
- The tie is modelled at 35.25 ft. It meets the hall rafter 3 ft inside the column line, not at its foot.
- With self-weight, hall M is 1,845 kNm, not 1,411; tie force 719 kN, not 620 (0.74).
- With in-plane buckling, hall R2 is about 0.98 (S16 form with the 0.85 factor, from memory), not 0.808. Without that factor: 1.11. Wing: 0.89.
- Fix: a heavier R2. Confidence: high on geometry.

**S8. Base plate, checks 5 and 10** (checks.py:245)
- A 450 mm plate does not fit a 305 mm chase. About 280 x 600 mm gives 10.6 MPa against 17.5: still passes. Confidence: high.

## GAP

**S9. South bridge girder at the oculus, checks 42-44**
- The girder is cut and its moment must pass through the ring curb. Check 22 covers only the ring's own floor load.
- About 54 ft2 of heater landing (41 kN factored) is missing. As a straight girder: 308 kNm (0.33), about 4.7 Hz.
- The landing hangs off one side. In my frame model, without a moment-tied deck, the ring reaches 1.27 and live deflection 164 mm.
- Fix: moment-connected joists to the north girder. Confidence: medium.

**S10. Floor lateral path**
- Every beam end is 1 in clear of stone; no diaphragm, drag or bracing check. About 430 kN a floor at 0.2 g has no stated path. P-delta depends on it.

**S11. Never checked**
- Joists and trays, guard glass and shoes, all bolts, pins and welds, column eccentricity, well-curb trimmers (named on S-104, not modelled). L1 is not modelled either.

**S12. Fire**
- Unprotected floor steel is left to the engineer. Add molten zinc on duplex at the joints.

## Confirmed
- Recomputed: 11-16, 24-29; 54 by hand. 42 is right for the north girder (290 against 278).
- Low ratios, inputs read only: 2, 7, 30-41, 45-51, 55, 56.
- Curbs 20-23: formula read, not rederived. Check 19 not rederived.
- Glass-area checks (138-148, even): not recomputed. Check 4 at 14 ft: S16 value reproduced. Check 52: 29.4 kN with the omitted loads, before prying.
- Uplift: the 31.6 kPa roof dead load rules it out. Cs = 1 covers unbalanced snow in magnitude; frame sway not analysed.

## Not reached
Stress in the galvanized-to-duplex joints; lateral-torsional buckling during erection; drift at the chimney.

## Sources
- https://www.ontario.ca/document/2024-building-code-compendium/part-9-housing-and-small-buildings
- https://documents.ottawa.ca/sites/default/files/egress_windows_advsory_en.pdf
- https://www.centrewellington.ca/media/aaul33g2/stair-changes-notice-dec-14-2022.pdf

Scripts: a.py to d.py in this folder.
