# calc-water report

Nothing in the repo was changed. Study scripts were copied with their output redirected; reruns are `a.py`, `b.py`, `c.py` in this folder.

## W1. UNSAFE. Check 69, wall bar standing on its land, holds only when new
Where: `rockhouse/calcs/checks.py:362`, `rockhouse/stone.py` `wall_section`.
- Land 5.375 to 7.0 in. Centre of gravity new: 5.56 in. Worn 70 mm: 6.93. Worn 87 mm (design rate): 7.27. Worn 125 mm (check 104's sheltered upper rate): 8.03.
- It leaves the land at about 73 mm: about 8,400 years at 8.7 mm/ka, 5,900 at 12.5 mm/ka.
- After that each bar leans on its ties, about 0.1 kN a bar at 125 mm (estimate). Collapse unlikely, but "stands without pulling on the tails" fails; edge bearing and tie compression (3/8 in play) are unchecked.
- Fix: run check 69 worn; move the land inward or check the ties.
- Confidence: high on geometry, medium on consequence.

## W2. UNSAFE. Check 99, gust leakage, leaves out the sheet running down the roof
Where: `concepts/roof_water/splash.py` `joint`, `face=0`.
- Counts only rain falling straight into the slot, 2 L/h. The sheet is about 1,270 L/h per bar at the eave (100 mm/h).
- Rerun of `joint()`, n = 8000 drops, no drip-kerf credit, % of rain on the bar (64.2 L/h); limit 5%:

| Sheet entering slot | New, 350 Pa | New, 940 Pa | Gutter blocked, 350 Pa | Gutter blocked, 940 Pa |
|---|---|---|---|---|
| 0% (the check) | 0.59 | 0.66 | 2.66 | 2.97 |
| 5% | 4.78 | 6.2 | 40 | 48 |
| 15% | 11.6 | 16.7 | 111 | 136 |
| 30% | 20.1 | 31.6 | 213 | 267 |

- 5% is plausible: a 5 degree sideways drift over one course moves 2.4 in of a 36 in sheet into the slot.
- With the kerf credited the film result is about 0, but check 98's own note says 2 mm drips overshoot the gutter in gust eddies.
- Fix: add a sheet share to the check; spray-test it.
- Confidence: high on the omission, medium on the share.

## W3. UNSAFE as labelled. Checks 93 and 101, gust lift against upstand
Where: `rockhouse/calcs/checks.py:450`.
- Wrong path (93): capacity is the 192.9 mm bed upstand. The project's own search lets water in by the side lap at about 43 mm (`leak_field_A2.json`), against a demand of 142.7 mm. Reruns on today's geometry: chimney 42; gable 33 to 37; hall step 38 with vertical rain, 14.3 at 45 degrees, 12.5 at 60 degrees (about 125 to 140 Pa).
- 10,000 years: demand is 1.4 x the 50-year pressure. Gumbel, CoV of annual maximum speed 0.12 (ASSUMED), gives 1.9 x: 194 mm (1.77 x and 180 mm at CoV 0.10; 2.09 x and 213 mm at 0.15), against 192.9 roof and 177.8 wall, before pressure equalization is credited.
- Mechanism: a 3/8 in gap is not filled by water (widest bridged 6.8 mm). Above about 15 m/s of joint air (Kutateladze 3.2, roughly 800 Pa across the joint) wind drags a film up any upstand, so height stops being the limit.
- Fix: use the least path as capacity, state the equalization share, detail the hall step.
- Confidence: high on the path, medium on the rest.

## W4. WEAK. Check 117, relief lids, ratio 0.965
Where: `rockhouse/calcs/checks.py:493`.
- Arithmetic confirmed: 110 + 50 = 160 against 166 mm.
- Load on a lid: check 118 allows a 2 kN furniture leg, which adds 3.2 m to that lid's opening head. Even 10 kg adds 155 mm, past the floor's limit.
- Flow: the 50 mm allowance has no flow calculation. Radial loss in 4 in of gravel to nine shafts at 19 L/s: about 110 mm at k = 0.1 m/s, 1.1 m at k = 0.01 (silted). At 5 L/s: 29 and 286 mm.
- Fix: guard the lids with a fixed grating; add a flow check.
- Confidence: high on the load, medium on flow.

## W5. GAP. Drain capacity is never calculated
Where: `rockhouse/drawings/details.py:68`.
- Roof runoff about 23 L/s at 100 mm/h (about 850 m2), no gutters, an apron over the drain. A 0.6 x 0.6 m stone-filled trench (size ASSUMED; none is given) at 1% carries roughly 1 to 7 L/s. Likely a FAIL unless the apron sheds most of it.
- Fix: size the trench. An open 8 in bore at 1% carries about 35 L/s, 6 in about 16.
- Confidence: high that it is missing, medium on the result.

## W6. GAP. No hydrostatic check on the basement wall
- Water at grade, basement dry: 71 kN/m and 90 kNm/m. The wall's own weight (210 kN/m, 2 ft thick) resists 64 kNm/m as a free cantilever, so it fails above about 3.4 m of head unless the main floor props it. Roof load on the wall ignored.
- It passes only while the footing ports equalize levels, and those can silt like the drains. Port loss at 19 L/s, k = 0.1 m/s: about 0.6 m (rough).
- Rapid drawdown also unchecked: the lids act as check valves and hold water in.
- Confidence: high that it is missing, medium on the result.

## W7. WRONG. Report section 6
Where: `rockhouse/report.py:242`.
- Calls 87 mm "the upper rate". That is the design rate; upper is 250 mm. Joint geometry is never tested at the upper rate.
- 25 mm/ka is also a mean for temperate outcrops, not an upper bound.
- Confidence: high.

## W8. WRONG. Stale or undisclosed results
- `leak_stack_A2`, `leak_verge_A2`, `ice_field_A2` (0, 13.4 and 0 mm) predate today's joint. Reruns give 42, 33 and 48 to 72 mm: ice ponding without wind does not leak in this model.
- README limit 19 does not say that at the design rate, with joints wearing as fast as the face, the roof study reaches zero lift by year 5,000 (`age_field_A2_8.7_1.json`).
- Confidence: high.

## Confirmed
94, 102, 105, 117 (arithmetic), 118, 119; slide speed and landing (16.2 m/s, 5.9 m). Slope-reduced snow is below the 3.2 kPa used (NBC slope factor, clause from memory). The hall step is an eave offset in one roof plane, so it makes no drift step.

## Not reached
Wall perpends and baffles, wing-window perimeters, snow run-out after landing, snow load on the chimney, freezing in wall joints, check 136, an independent rebuild of 98 and 100. Empty 2,000 L cisterns would float (about 20 kN each); no anchorage check found.
