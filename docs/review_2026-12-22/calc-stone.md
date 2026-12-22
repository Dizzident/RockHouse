# calc-stone: stone members and foundations
Read-only review; nothing in the repo changed. Scripts a.py to f.py are in this folder.

## Findings, worst first

**S1. UNSAFE (missing check): the granite roof has no sideways support in the N-S direction.**
- Every bar stands on plumb 1.25 in struts 27.3 in tall. The lands only join bar to bar; the verge legs stop E-W movement only.
- A strut rocks at t/h = 1.25/27.3 = 0.046 g, or about 0.03 g once about 0.4 in of slot and rebate play is used up.
- Demand: 0.133 g (the project's Sa/1.5); NBC part force 0.3 x 0.2 x 1.2 = 0.072 g (clause from memory).
- Only the cellular glass braces the struts, and the design gives it no credit.
- Fix: positive N-S keys from bar to plank, or stocky struts.
- Confidence: high on the numbers, medium-high that no other stop exists.

**S2. UNSAFE: #72, gable wall alone (checks.py, "gable wall free-standing").**
- Treated as solid, 3.5 ft thick, with 1.5 ft of granite. It is now two leaves with glass between.
- Sandstone leaf: 209.8 kN/m x 0.305 m / 1.5 = 42.6 kNm/m against 111.9 demand (code capacity 139). Overturns even unfactored (63.9).
- The planks may prop its top; not checked. Gable out-of-plane earthquake not checked.
- Fix: model the leaf with a designed top prop. Confidence: high.

**S3. UNSAFE: #58 and #59, hall planks while the steel is in place.**
- The 11.5 ft span is between rib leaves. On the rafter each plank end bears on half of a 260 mm flange: span 13 - 0.43 = 12.57 ft.
- M = 16.33 x 3.832^2 / 8 = 30.0 kNm: 1.25 MPa (#58). Cut-back plank: 1.32 MPa (#59). Limit 1.20.
- Fix: thicker planks, or MOR of at least 6.6 MPa dry. The README's 6.9 MPa covers this dry, not with the 20% soaking loss.
- Confidence: high near the eave (see S4).

**S4. WRONG: "planks rest on steel, 10 mm clear of the stone".**
- Rafter dead-load deflection, 5wL^4/384EI over the 12.2 m slope: 49 mm (wing) and 50 mm (hall). #2 and #7 check snow only (4.9 mm).
- Without camber the middle of the roof lands on the ribs during construction.
- Fix: specify camber, or accept and check load sharing. Confidence: high.

**S5. UNSAFE (geometry): the skin plinth has no rock under it.**
- Plinth y = -2.54 to -3.5 ft, bottom at -3.5 ft. Rock is cut back to y = -4.0 (drawings/details.py, view 6) or -5.0 (pieces.py, rock()).
- Load 69 kN/m on the long walls, up to 138 on the gables.
- Pier footings also start at -2.5, over the cut. The wing pier's effective bearing (about y = -5.7 to -12) is on rock.
- Fix: redraw the bench, or carry the plinth down to the footing.
- Confidence: high that the model conflicts, medium on intent.

**S6. UNSAFE against its own limit: #68, skin bearing.**
- It assumes 18 courses and even pressure. Centre of weight 5.50 in, land starts at 5.375: effective width 2 x 0.125 = 0.25 in, not 1.625.
- 18 courses: 69.0 kN/m / 6.35 mm = 10.9 MPa. Gables stack to about 36: about 21.7 MPa against 13.1. About 1/6 of f'c, so spalled edges, not collapse.
- With front-face wear the centre of weight passes the back of the land (7.0 in) at about 77 mm, before the 87 mm design loss. Bars then lean inward on their ties; unchecked.
- Fix: move or widen the land. Confidence: high.

**S7. GAP: no basement wall check for water or soil.**
- Water at grade (3.81 m), dry basement: base moment 9.81 x 3.81^3 / 6 = 90 kNm/m against 154 kN/m x 0.305 m = 47. Fails with the floors gone.
- Sliding 71 against 0.6 x 154 = 92 kN/m: factor 1.3. Propped by the main floor it looks adequate.
- Frost in silted backfill unresolved. Confidence: medium.

**S8. GAP: outer sandstone lintels (LR132, 9 ft openings) unchecked.**
- Weight plus the 60 degree triangle on the rebated section: 1.04-1.08 MPa on the clear span, 1.39-1.45 MPa between bearing centres. Limit 1.20.
- 6 ft openings pass: at most 0.55 MPa. Confidence: medium-high.

**S9. GAP: rock ledge.** A joint dipping 60 degrees under a wing pier gives a factor of about 0.6 (friction angle 35 degrees, no cohesion, V 2,260 kN, H 460 kN). The drawings ask for joint mapping; no calculation exists. Confidence: medium.

**S10. WEAK: 20% of MOR.**
- Time alone allows about 23% at crack-growth index n = 17 and 49% at n = 35. Values are from search summaries, papers not opened: granite 18-50 (https://academic.oup.com/gji/article/193/1/47/741902), Tennessee sandstone 17.
- Size effect, test bar to hall plank: about 0.5 at Weibull m = 10 (assumed). Together about 12% in the worst case.
- Fix: test full-depth, soaked beams.

**S11. WEAK: #104.** Demand is hard-coded 0.5 x 250 mm for "sheltered" faces. Gables have little shelter; unhalved it is 250 against 125.4. The 25 mm/ka rate is a mean, not an upper bound.

**S12. WRONG, result unchanged.**
- #73 uses a 12 ft bay; at 13 ft, 6.39 against 7.0 (rerun of the project's Arch).
- #71 counts a pier that no strut connects: capacity about 468, not 1,062 (demand 339).
- #65, #66 count 6 in of glass as pier: about 6% worse (estimate).
- loads() uses 14 in planks over the hall: about +0.9 kPa.
- Seismic weight omits floors and 25% snow: about +8% (estimate).

## Confirmed
- Roof dead load: 31.6 kPa on plan, 20.6 on the slope.
- quantities(): each group within about 4% of the modelled pieces.
- #57-60 (as spanned), #84, #103, #105, #130. Worst eave strut 5.6 MPa against 14.
- Ridge plank (no check exists): 0.94 MPa, or 1.13 on steel. Passes.
- Thermal: dry joints every 3-13 ft make building-length movement joints unnecessary.
- Rebates are on the compression side at mid-span. End notch 0.2-0.5 MPa nominal; no crack-tip analysis done.

## Not reached
#61-64, #67, #70, #74-83 (thrust-line outputs not re-derived), friction 0.6 (no evidence sought), corbels.
