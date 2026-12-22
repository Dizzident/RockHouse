# All-stone roof study (no rafters, ties or C1 wall columns)

> Status: ADOPTED 2026-12-22 with tongues, keys, side-joint strips and 17 1/2 in hall planks. Current numbers: README, *All-stone roof*, and `concepts/allstone/results.json`. The text below is the study as written.

**Verdict.** Gravity, snow and wind pass in stone alone. The CODE earthquake does not, if the roof is amplified 1.5. Taking the steel out takes away the only thing that covers that case on day one. Nothing in the repo was changed.

Method: rigid blocks with friction (linear program) north-south; hinge mechanisms (upper bounds) east-west. No engineer has checked it. fc 70 MPa, tension strengths and friction are ASSUMED.

## 1. Rib and jamb: solid, 36 in wide
| Check | Wing | Hall | Result |
|---|---|---|---|
| Thrust line, dead load (safety factor) | 2.17 | 2.13 | pass |
| 1.25D+1.5S both sides / worst one side | 2.15 / 2.15 | 2.12 / 2.08 | pass |
| 1.25D+1.5S one side + 0.4W | 2.17 | 2.03 | pass |
| 0.9D+1.4W | 2.08 | 1.95 | pass |
| Peak stress, factored (limit 0.25 fc = 17.5 MPa) | 3.6 | 7.2 | pass |
| N-S rocking start, uniform, friction 0.6 | 0.154 | 0.146 | pass against 0.129 g |
| same, friction 0.5, best deck path / deck to RK20 only | 0.145 / 0.122 | 0.135 / 0.106 | marginal; FAILS on the poor path |
| **N-S, roof x 1.5, friction 0.6 / 0.5** | **0.110 / 0.098** | **0.103 / 0.091** | **FAILS** |

| E-W, whole house | 36 in rib | Need | Result |
|---|---|---|---|
| Sway, uniform (jamb contact 2/3 / full) | 0.128 / 0.166 | 0.129 | at the limit / pass |
| Sway, roof x 1.5 | 0.101 / 0.131 | 0.129 | **FAILS** / at the limit |
| Roof leaning on the wall head (z 33): no keys | 0.120 | 0.194 (0.129 x 1.5) | **FAILS** |
| same, keys half / fully effective | 0.179 / 0.238 | 0.194 | **FAILS** / pass |
| same, hinge at z 28, keys half / full | 0.139 / 0.183 | 0.194 | **FAILS** |
| Gable centre strip (from the earlier study) | 0.104 | 0.129 | **FAILS** |

- Both snow values are the project's 3.2 kPa, with no slope reduction.
- The rocking start is not collapse, but a code check by forces has no credit for that. These walls are unreinforced: from memory, the code gives them no ductility reduction and allows them only at low hazard (clause from memory). A designer must confirm the 1.5 and any displacement-based route.
- What helps N-S: 9 ft piers with keyed springer beds, 0.125 wing and 0.117 hall at 1.5. Still short. Keying all beds, or a 60 in pier, gains almost nothing.
- **Width:** N-S and thrust results are the same from 24 to 40 in. East-west sets the width: rib and roof alone start at 0.088 (24 in), 0.111 (30), 0.134 (36). 40 in is the most that 2.7 t allows (RS18 2.67 t). Take 36.
- **Shapes:** 24 rib shapes (27 now): the b hands of RS11, 12 and 15 go. RS13 and RS14 stay short, because the lintel ends lie there. Heaviest stone 2.40 t.

## 2. Floor beam seats: 44 ends
| Beam | Ends | Seat | Factored end load | Bearing |
|---|---|---|---|---|
| B1 second and attic, wings | 24 | pocket in the jamb / in RS14-RS15 | 85 / 93 kN | 2.2 MPa |
| B2 main floor, wings and hall | 16 | pocket | 108 / 71 kN | 2.3 MPa |
| T1 hall attic | 4 | pocket in RS14-RS16 | 250 kN | 5.0 MPa |

- **Pocket:** 12 in wide (1 in or more clear each side), 10 in deep, open to the room: 8 in bearing and 1 in or more behind. The shim stops 1 in short of the edge. Limit 17.5 MPa.
- **Seat stone:** the second-floor beam lands in the lintel course. A 12 x 24 x 15.6 in pad fills the gap between the two lintel ends and carries the beam. The course above is a 36 in block with a notch. The same pad serves the main floor with a thicker shim. In the rib, RS14 to RS16 are notched from the soffit.
- **Off-centre:** yes. Jamb seats load the wall 7 in inside its middle. The rib seats push inward, against the thrust. With all floor loads the safety factor stays 2.17 / 2.04 or more.
- **Floors gone:** the pocket takes 14% of that bed. The 12 in webs each side keep the edge, so rocking and thrust stay as in section 1; stress on the webs alone is up to 10.8 MPa.
- **Condition:** if those webs spalled and the full 10 in were lost at 36 in width, the hall falls to 1.77 dead, 1.59 with snow, and 0.109 N-S (0.075 at friction 0.5). The T1 pocket is the critical one, not the main floor. Keep the webs whole.
- G1 bridge girders already sit in cross-wall pockets. The window-landing headers sit on anchored angles on the jambs, not on columns: unchanged.

## 3. Roof keys
- **A straight strip across the joint carries only shear.** Nothing stops the planks pulling apart along it.
- **A strip along the joint carries no shear along it.** A stone staple in two long grooves would carry the pull only.
- **Grooves right across a plank are out:** 4 in deep, they raise bending stress about 1.7 times at mid-span.
- **Cheapest answer, one key for both:** a dovetail groove sawn straight through the plumb EDGE of each plank, full height, 3 in deep. A loose granite bar (6.4 in, waist 4, ends 5.5, about 18 in high, taper 1 in 20, about 24 kg) drops in from above and wedges.
- Stress is about half that of the 9 in key: under 1 MPa pull, 1 to 2 MPa shear side. The wedge is what stops it falling through, so the taper needs a trial.
- **Place:** one-sixth of the span from each end, not the present lines at one-third. There the groove costs about 1.5 times stress where bending is half: no worse than mid-span now. Clear windows between strut feet are x = 15 and x = 27-39 (mod 36); the first has only about 1/4 in of play. This is arithmetic, not a clash check.
- Count as before: about 1,060 keys, 2,120 grooves, but no blind pockets. The 47 eave-break keys (K2) stay.

## 4. Verge bars, half bars, top course
- An 18 in half bar has no room for two leaning struts; it does not hold (the model finds no balance in some directions).
- **Fix:** join it to its neighbour as one 54 in verge bar, 1.53 t left and 1.28 t right. 46 half bars go. Two struts lean toward each other in E-W courses; one up and one down in N-S courses.
- Top course: the same leaning pair, 28.6 in high.
- Rocking start, patch of 6 courses with both verges, no glass: E-W 0.256 / 0.218, N-S 0.204 / 0.199 (friction 0.6 / 0.5), with the ridge; 0.196 / 0.192 N-S without it. Need 0.194: passes, just short at friction 0.5 without the ridge.
- Not solved: 3 odd half bars at the step of the hall roof.

## 5. Erection (sent earlier)
- Level beds up to RK20; frame from RW22. Ring 403 kN a rib, 506 with crown courses. Close the ring, let the frame down, then lay the crown courses, planks, bars. Largest lead: 4 courses (calculated 9 planks, 14 bars at a factor of 1.5).
- **Sideways bracing, estimate:** a bare rib weighs about 755 kN. 5% of that plus wind on its side is about 90 kN a rib, either way. Hold until planks AND keys are in on both sides.

## Before and after
| | Now | All-stone |
|---|---|---|
| Rib and jamb stones | 1,248 pieces, 217 m3, 2,670 m2 sawn, 31 types | 704 pieces, 313 m3, 2,590 m2, about 27 types |
| Chase filling | none | about 130 blocks and pads, 35 m3 (estimate) |
| Steel | 51.9 t duplex, 48 members and ties | 0 |
| Joint keys | none | about 1,060; about 345 m2 of groove (estimate; earlier pockets about 180 m2) |
| Verge bars | 49 half bars | 3 half bars |
| Added stone | | about 130 m3, 300 t |

## Tried and weak points
- The 1.5 roof factor breaks it both ways. So does friction 0.5 with a poor deck path.
- East-west figures are upper bounds: the real start can only be lower.
- Footing pressure from the extra 300 t was not checked.
- Wiring and keypads in the chases lose their place.

Scripts: q2.py, cases2.py, ns.py, ew3.py, seats.py, pock2.py, wid.py, verge.py, v2.py, strips.py, order.py, ordw.py, count.py.
