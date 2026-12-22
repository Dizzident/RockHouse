# coverage: untested stone findings, and the checks nobody reached
Read only; nothing in the repo changed. Scripts a.py to i.py here. "Visible" = would be noticed in the finished house.

## A. calc-stone findings
| ID | Verdict | My number | Reason | Cheapest fix | Visible |
|---|---|---|---|---|---|
| S1 roof struts, north-south | HOLDS | Strut solid 1.25 x 27.27 in: tips at 0.046 g | Every bar moves with its neighbours; the strut head turns free in a 1.625 in slot. Wind matters too, see below | Lean the struts in opposed pairs, both directions | No |
| S3 hall planks on steel | PARTLY | 1.25 MPa on 12.57 ft, limit 1.20 | Real, but only while the steel stands, and only for the planks still on the rafter (first 4 or so at each end). The limit is for 10,000 years with full snow always on; short-term margin on the 6.0 MPa strength is 4.8. Not unsafe | Tested strength of 6.3 MPa or more | No |
| S4 rafter sag | HOLDS, but the ribs can take it | 49 mm wing, 50 mm hall, against a 10 mm gap | See below | Accept it; load both slopes evenly | No |
| S5 plinth over the cut | HOLDS, a real conflict | Plinth y -2.54 to -3.5 ft; footings laid from -2.5; cut at -4.0 (view 6) or -5.0 (rock()) | Footing toe at -4.0 needs the rock the plinth stands on | Cut the footing toe back and saw the rock at about -2.5 | No |
| S6 skin bar bearing | HOLDS against its own limit; not dangerous | Centre of weight 5.49 in from the solid, land from 5.375. West gable strips: 84 to 134 kN/m, so 14 to 22.6 MPa on 2 x 0.117 in; limit 13.1 | Windows push load onto the strips between them. It is 1/6 of the crushing strength (131) | Start the land further forward, clear of the baffle kerf | No |
| S8 9 ft sandstone lintels | PARTLY | 60 degree triangle: 1.04 (clear span), 1.27 (bearing 4 in in), 1.39 MPa (centres). 45 degree triangle: 0.71, 0.86, 0.94. Limit 1.20 | Fails only with the steep triangle and the long span. The 10.5 ft heads have only 3.5 ft of wall above, so less load | Tested strength of 7 MPa; add the check | No |
| S9 rock ledge | PARTLY | Factor 0.62 at 60 degrees, 0.40 without the rib's thrust (which helps) | Right if such a joint exists. A 60 degree plane from the toe of the cut surfaces at y -9.8, just past the wing load line (-8.9); at 63 degrees it misses | Map the joints before digging; take a doubtful pier down to basement level | No |

**S1, new: wind.** Without the glass, the struts tip at 0.56 kPa of horizontal push per m2 of slope. If the granite takes the whole 1/50 wind (the project's 1.17 kPa on the roof's height), it gets 0.44 kPa, or 0.62 factored against 0.50: ratio 1.24. The open cavity may cut this a lot; nobody has worked it out. Sound glass braces the struts.

**S4, new: the load pattern the README calls "never checked".**
- A plank cannot give the rib more than its own weight. So 9 of 17 planks a slope land, about y 6 to 19 ft, 53% of the plank-borne load. (sceptic-general's "9 to 15 ft" with 55% is too narrow.)
- Safety factor with that load, self-weight: wing 2.04, hall 1.93 (2.04 and 2.00 spread evenly). With snow on one side: 1.96 and 1.83. After 87 mm of wear: 2.07 and 1.99. **It passes about as well as the full load.**
- One slope loaded and the other bare: no line of thrust, the rib fails. At 30% on the lighter side the factor is 1.35 wing, 1.22 hall; at 70%, 1.85 and 1.72. Build both slopes together. This assumes stiff ribs.

## B. Errors in the checks nobody reached, worst first
1. **#152 heater surface: passes only for one firing a day (WRONG, marginal).** The heater's own notes say two a day in the coldest weeks. Heat left from earlier firings raises the hot band to 64 C (one a day) and **83 C (two, 12 h apart) against the 80 C limit**. The 80 C is itself ASSUMED; I could not confirm a published value. Fix: state the limit, or space or shrink the second firing. Confidence high on the arithmetic.
2. **#236 essentials battery: fails on its own ventilation figure (WRONG).** The list gives the fans 0.35 kW; the same file computes 0.58 kW at the design flow. Then 169 kWh against 154, ratio 1.10. Fix: 2 more modules, or say the fans run slow.
3. **#208, #216, #211 attic rooms.** Right for the 12.9 kW leakage used. With sceptic-general's 42 kW shared the same way: attic bedrooms 1.35, linen closet 1.15, mudroom 1.01, pantry 0.98. Fix the air barrier first; no fan-coil is planned there.
4. **#76 wing pier bearing: stale footing (WRONG, still passes).** The force is taken at the pier's foot, not 2.25 ft lower: 931 kPa, not 771. The outer footing block starts 6 in beyond the pier's nose and touches nothing, so with dry joints the same thrust line gives 1,140 against 1,000. Another allowed thrust line gives about 530, so it stands. Fix: shift the footing joints so a block straddles the nose. Buried.
5. **#74, #75 rib sliding: true for one line only (WEAK).** 0.363 is on the least-thrust line. On the line that gives the published safety factor it is 0.46, over the 0.4 limit. With friction held to 0.4 the safety factor falls from about 2.0 to 1.24 to 1.34; with 0.6 it does not change.
6. **#63, #64, #67 flat arches: old geometry (WRONG, result unchanged).** They model one arch through granite and sandstone. The head is now 12 in of granite carrying only the skin. Real thrust is 34 kN, not 107 (9 ft), and 12, not 37 (6 ft). Ratios: #64 0.67 (0.68), #67 0.77 (0.81). #65 and #66 are therefore overstated.
7. **#167 (WEAK):** 2.30 MPa passes against a third of the strength; the project's long-term rule gives 2.0, which it fails. #168, with arching, is the real check: the arch pushes about 25 kN on corners that hold about 90. Passes.
8. **#224 tests nothing:** the flow is set equal to the demand. It also leaves out 66 m2 of galleries, about 10 L/s.
9. **#234 freezer:** right at 0.93, but the 40 W door heater and lights are left out; about 0.99 with them (lights are my estimate).

**Friction 0.6 (31 degrees): fair average, not a safe low value.**
- Published basic angles: sandstone 26-35 dry, 25-33 wet; granite 31-35 dry, 29-33 wet; polished granite 29, sandstone 34; sawn granite 42 in one study; dry-joint masonry modelled at 0.75. From search summaries; the papers were not opened.
- So 0.47 to 0.70, with wet stone near 0.55. The 1.5 factor covers this in the static checks.
- Earthquake has no such factor. At 0.5 I get 0.134 g (wing) and 0.138 south / 0.129 north (hall); at 0.4 about 0.04 g. calc-arches got 0.119 and 0.103 at 0.5; not reconciled. Both say it needs more than 0.5.
- Fix: test sawn beds, wet and dry.

## Confirmed
- **Recomputed:** #61 (1.56 in), #62 (0.31), #70 (0.43; 0.69 on bearing centres), #136 (1.41 ft; at 8 m/s the glass is wet to 4.6 ft), #152 for one isolated firing, #167, #175, #179 and #180 by my own thrust-line program (3.55 and 2.26 against 3.5 and 2.23), #184, #206, #208/#216, #219, #222, #223, #227, #228, #232, #233.
- **#89 and #91** repeated with sliding added at 0.6: 0.152 and 0.172 g.
- **#232** still passes with well, booster, septic and wine loads added (29.9 of 30.4 kW), not with a humidifier.
- **Formula checked, inputs taken as given:** #77-83, #168-170, #176-178.

## Not reviewed
- #191-205, #207, #209-215, #217, #218, #220, #221: not recomputed one by one; same formulas as the five sampled.
- The project's solar gains, drain tables and walk-in inputs are ASSUMED and I did not test them.
- Wind on an open-jointed roof, rib flexibility in S4, and heater stack lean on the hearth pier (#175 assumes no tilt).

## Sources (search summaries)
- https://repositorium.sdum.uminho.pt/bitstream/1822/3059/1/2004_Lourenco_Ramos.pdf
- https://www.ukm.my/jsm/english_journals/vol40num5_2011/vol40num5_2011pg419-423.html
- https://koreascience.or.kr/article/JAKO201610953523953.pdf
- https://link.springer.com/article/10.1007/s10064-022-02687-y
