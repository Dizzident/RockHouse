# sceptic-general: test of the serious findings
Read only; nothing in the repo changed. Scripts a.py, b2.py, c.py, d.py here. Clause text read in the saved ontario.ca Part 9 page (2024 code) unless marked. "Visible" = would be noticed in the house.

## 1. Steel
| ID | Verdict | My number | Why | Cheapest fix |
|---|---|---|---|---|
| S1 stair crown | HOLDS | Spoke 1.6 to 2.7 factored (0.9 to 1.5 dead load alone); capacity 30.5 kNm in 2205 | 137 kN dead hangs on rods, but only 80 kN of it is on rods that reach the crown; 57 kN hangs from the floor fins, which are drawn as pinned for lateral restraint only. The 80 kN sits on 6 rods on one side, so a spoke there gets nearly the all-hung load | Spokes 140 mm deep at the newel (now 76), tapered; hidden vertical seats on the curbs for the floor and approach fins. Slightly visible, small cost |
| S2 hall column | HOLDS on strength, not on collapse | 2.1 (1,560 kN on 756 kN); with a mid-height guide 0.70 (S16 form), 0.91 (EN curve, from memory) | Nothing braces C1 between z -1 and 26: hall frames have no second-floor beam (S-103 note 6). Dead load alone (1,047 kN) is above the elastic buckling load (905 kN). It would bow 47 mm, touch the chase and stop; the stone ribs then catch the roof | Duplex shim packs in the chase at mid-height. Same section. Invisible, trivial cost |
| S7 rafter and tie | HOLDS, does not flip | Hall 0.97 (ours 0.81), tie 0.74 (0.64), wing 0.88 (0.74) | Tie meets the hall rafter at y 1.7 ft, 3 ft inside the column | Correct the check; one plate size up is prudent. Invisible |
| S3 T1 vibration | PARTLY | 3.7 Hz with the check's 3.5 kPa; 4.4 to 5.7 Hz with the attic dead load in params (1.2 kPa, with or without partitions) | Self-weight is missing, but the dead load is overstated by more | Use one attic dead load everywhere. No steel |
| S6 header seat | PARTLY | Shear 35.1 of 36 kN = 0.98 | Missing loads confirmed. The 1.71 rests on an assumed eccentricity for a seat not yet designed | Four anchors. Invisible |
| S9 oculus girder | HOLDS (medium) | Flange force about 650 kN turns 42 degrees at the ring; sideways moment about 79 kNm a flange against 78 even with fixed ends | Check 22 covers the ring's own floor load only | Stiff moment-connected joists to the north girder, in the floor depth. Invisible |

## 2. Code
**S4 HOLDS in substance.**
- 9.9.9.1: the attic is two storeys above an exit door. The only relief for a dwelling is a window with its sill at most 1 m above the floor and 7 m above ground, or a balcony. Ours: 1.33 m and about 10.3 m. Clear fail.
- 9.8.4.7(2): a spiral may be the only means of egress for at most 3 persons. No dwelling exception. Two spirals can be argued as "not the only one"; the wording does not settle it. The official decides.
- 9.8.4.7(1): handrails both sides, outer one 1,070 mm. We have one at 865 to 965. 9.8.3.3: flight at most 3.7 m, ours 4.27, no exception for spirals.
- Fix: a conventional stair, main floor to attic (visible, notable cost), or an alternative solution, probably with sprinklers (cost, small heads). Second handrail and landing are visible.

**S5 HOLDS, narrower than claimed.** 9.9.10.1 asks for one window per floor level with bedrooms, not one per bedroom. All six sills are 1,326 mm (limit 1,000), so both floors fail. Swapping the opening to the low light gives about 0.34 m2 in a 5 ft window, just under 0.35. Lower the transom about 13 in instead. Slightly visible, no real cost.

**New: Part 9 does not apply as drawn.** Building area is 119 x 57 ft = 630 m2, over the 600 m2 limit (limit from search results, not the code page). Part 3 then governs. The drawings print the area without saying this. Settle it with the building official first.

## 3. Water
| ID | Verdict | My number | Why | Fix |
|---|---|---|---|---|
| W1 wall bar | HOLDS, minor | Leaves its land at 76.8 mm of wear, about 8,800 years at the design rate (corrected; see section 6) | Then leans inward with about 0.02 kN at 87 mm, 0.09 at 125 mm. No collapse | Run check 69 worn; add the tie compression check. No change |
| W5 drain | HOLDS as a gap | Roof 877 m2: 24 L/s at 100 mm/h. A 0.6 m stone-filled trench at 1%: roughly 5 to 11 | Passes only if the apron sheds over half | 8 in open bore (35 L/s) or a larger trench. Buried, small cost |
| W6 basement wall | PARTLY | Water at grade, basement dry: safety factor 1.3 to 1.5 at the floor, about 1.0 at the footing | The wall is not a free cantilever: the ribs hold its head, so it spans upright. The main floor does not prop it (1 in gaps). The wall under the big window has no weight above and must span sideways between ribs (1.2 MPa of 7) | Add the check; keep the ports open. No change |
| W2 roof gust leakage | PARTLY | At 5% of the sheet: 4.8% at 350 Pa (their 6.2% at 940) | The team's own sensitivity run has the 5% case (3.07 L/h). With the kerf credited, about 0. Leakage goes to the drained cavity, in a 3 s gust | State it in the check; spray test |
| W3 upstand | PARTLY | Steady wind: 1 to 10 mm against 12.5 to 43. Worst gust joint: 96 mm against 43 | Wrong capacity in the checks, but the README already gives 48, 33 and 12.5 mm | Point checks 93 and 101 at the least path |
| W4 lids | PARTLY | 10 kg on a lid adds 155 mm | True for one lid; there are nine. Flow not calculated | Say "nothing on the lids"; flush grating if wanted |

## 4. Envelope and heating
- **E1 HOLDS.** Verge psi 0.76 (our own function) x 46.8 m = +1.8 kW. Leakage at -30 C: about 680 L/s (470 to 900), 42 kW against our 12.9. ACH50/20 is a seasonal average for a low house.
- **S3 HOLDS.** No humidifier load. 5.8 kW at our leakage; about 14 kW at the corrected leakage.
- **No double count.** E1 is sensible heat only, S3 moisture only. S3 used our low leakage, so the two compound.

**Peak load at -30 C as drawn (1.5 ACH50, 40% RH): 106 kW, range 89 to 124** (transmission 44, verge 2, ventilation 5, leakage 42, moisture 14; parts rounded).
The stone's time constant is weeks, so a plant sized on the three-day mean (-25 C) needs about 94 kW, less about 2.5 of gains.

| | Now | As drawn, corrected | Air barrier 0.6 ACH50, verge broken, 30% RH in cold snaps |
|---|---|---|---|
| Peak | 61.5 kW | 106 | 68 (60 on the three-day mean) |
| Heat pump | 2 x 33 | 3 x 40 | 2 x 40 (2 x 33 only on the mean) |
| Bores, 10 years (25 years, conservative) | 15 | 30 (40) | 19 (25) |
| Battery modules | 127 | 196 | 139 |
| Generator | 38 kW | 60 | 48 (needs 38.9) |

The right-hand column is the fix: name the air barrier and test it. It is invisible apart from choosing a lining or sealed joint behind the bare stone, and far cheaper than the plant.

## 5. Services and heater
| ID | Verdict | My number | Reason and fix |
|---|---|---|---|
| S1 bores | HOLDS | 17 bores with the bug fixed; 19 with hot water | The filter does skip the same column. Fix one character and add hot water |
| S2 septic | HOLDS | 1,325 m2, 10,150 L/day against 10,000 | Galleries and bridge are finished floor. Leave about 35 m2 unfinished, or get ministry approval. Definition: total finished area less finished basement (search result) |
| S4 battery | HOLDS | 472 kWh/day with well, booster, septic; 478 with wine cooling: 1.01 to 1.03 | Add 3 or 4 modules; overtaken by section 4 |
| S5 flue shell | HOLDS | Needs half-width 1.74 ft with one prop, 1.52 with the yoke or roof acting as a couple; it has 1.50. With friction 0.4 at the yoke: 1.17 to 1.53 | No reliable line of thrust in stone. The yoke itself passes: 1.14 MPa at 170 kN with the real 3 ft contact, not 1.37. Taking the 171 kN stack off the shell: 1.40, passes barely. Carry the stack on the yoke or ribs (then check the yoke in vertical bending, about 1.0 MPa before the sideways load) and thicken or straighten the rake: the second is visible |
| S7 combustion air | HOLDS | 9.22.1.4(0.1) to (0.4) read: outdoor intake, damper operable from the room | Extend the duct outdoors with a damper. Hidden, small cost |
| S10 gas line | HOLDS | Line at y 53.7, x 128 to 152, crosses the pad (x 129.5 to 139.5, y 48.5 to 55.2) | Reroute on the plan. Free |
| E2 wall U | HOLDS, trivial | 0.3251 against 0.3247 on a matched grid (ours 0.320) | Fails prescriptively by 0.1%; passes the trade-off. Claim the trade-off |
| E3 air barrier | PARTLY | Not modelled again | The report names an "inner plaster or parge air barrier", but the hall, entry and rec room are bare stone. No detail exists. Same fix as heating |
| E5 radon | PARTLY | 1.0 to 2.4 L/s of soil gas reaches 200 Bq/m3 at 50,000 Bq/m3 (their assumption) | Drawings do name a vented drain layer and a rough-in; no membrane or fan. Fit a fan on the drain layer and gasket the lids. Hidden, cheap |

## 6. calc-stone claims (script e.py)
| ID | Verdict | My number | Reason and fix |
|---|---|---|---|
| S3 hall planks on steel | PARTLY | #58: 1.16 to 1.25 MPa with snow (span 12.15 ft at the flange tips, 12.57 at mid-flange); 1.06 to 1.13 dead load only. Limit 1.20 | The longer span is real for planks still on the rafter, and the check misses it. #59 (1.32) is wrong: the cut-back row seats at y -24 to -17.5 in, on the wall and rib stone, outside the rafter's end (-17.3 in), so its span stays 11.5. Fix: tested MOR of 6.3 MPa or more in dry stone; the README already asks 6.9 for the eave planks. Invisible |
| S4 rafter sag | HOLDS | 52 mm square to the slope, about 80 mm vertical, simply supported, against a 10 mm gap | The middle planks land on the ribs. With rigid ribs the rafter then keeps about 45% of the dead load and the ribs take 55%, all between about 9 and 15 ft in from the wall. The rib checks assume spread load, so that pattern needs a thrust-line run. Fix: camber the rafters, or accept sharing and check it. Invisible |
| S6 skin bar | HOLDS against its own limit; no danger | New: centre 5.49 in, 0.117 in behind the front of the land. Edge stress 11.6 MPa for 18 courses, 23 for 36 (triangular peak 31) against 13.1; crushing strength is 131 | Risk is chipped edges. Fix: start the land further forward (the baffle kerf is in the way, so check that) |
| S6 / W1 wear | SETTLED | 76.8 mm, about 8,800 years at 8.7 mm per 1,000 years | Real solid from wall_bar(), with the tie kerf and end kerfs, front face worn back. calc-water's 73 left out the tie kerf; calc-stone's 77 is right |
| S7 basement wall | PARTLY | As W6: safety factor 1.3 to 1.5 at the floor, about 1.0 at the footing | The ribs hold the wall head. The main floor does not prop it: 1 in gaps |
| S8 lintels over 9 ft | PARTLY | 1.04 on the clear span, 1.27 on a realistic bearing (4 in in), 1.39 between centres; 1.45 only if free to twist. Limit 1.20 | Full 60 degree triangle assumed; a 45 degree one gives 0.71 to 0.94. Affects heads with a full triangle above (the 22.75 ft ones). Fix: tested MOR of 7 MPa, or a deeper lintel behind the glass. Add the check |

**Do the ties hold the worn bar? Yes.** Past 77 mm the bar tips inward until the tie nose meets the kerf and the tail meets its rebate, up to about 3/8 in at each. It cannot build up course on course, because each bar's ties limit it separately. The push is about 0.02 kN at 87 mm and 0.09 kN at 125 mm; the ties are checked for about 0.5 kN each. The check is in tension; nobody has checked them in compression, but the stress is negligible.

**Effect on section 1.** If the ribs do take over half the roof's dead load, the hall column's load falls to very roughly half and S2 drops to about 1.0 to 1.2. This rests on rigid ribs. Cambering the rafters removes the relief, so camber and column shims go together.

## What matters on day one
1. S1 stair crown: people stand on it; it is overstressed in normal use.
2. S5 flue shell: about 32 tonnes of shell and stack over the rec room without a proven load path.
3. S7 combustion air with the range hood: smoke and carbon monoxide risk. Add CO alarms.
4. S4 and S5: escape from the attic and bedrooms; also blocks the permit.
5. S2 column and S9 girder: fix before steel is ordered; both hidden.
6. Heating: cold house and high humidity demand in the first cold snap.
7. E5 radon: slow, cheap to fix now.
W1 to W4, E2, S3 and the vibration check do not affect daily life.

## Not done
No finite-element model of S1 or S9. Leakage is from published stack formulas (constants from memory), not a test. Part 3 egress text and Part 8 table not read on ontario.ca.

Sources: https://www.ontario.ca/document/2024-building-code-compendium/part-9-housing-and-small-buildings (saved copy); https://www.ontario.ca/document/2024-building-code-compendium/part-8-sewage-systems ; https://www.ontario.ca/document/2024-building-code-compendium/part-3-fire-protection-occupant-safety-and-accessibility (both from search excerpts)
