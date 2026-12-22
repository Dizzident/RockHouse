# All-stone roof: attempt to refute it

**Adopt with conditions.** I could not knock it down under dead load, snow or wind. The earthquake case passes only if friction, packing and one pier are right.
No engineer has checked this. Strengths, friction and fire properties are ASSUMED. Nothing in the repo was changed.

Methods (mine): walls = every real stone as a rigid block with friction (450 blocks a wall). Ribs = the repo's thrust line, with solid 36 in ribs, x1.5 above the wall head, and a friction limit I added at every bed. Planks = exact section with grooves cut out. The wall model lets joints open as they slide, so its capacities can be too high.

## 1. Deck as a plate: PARTLY
**Demand on the deck, kN a rib, 0.123 g with the roof x1.5**
| | Friction 0.6 | Friction 0.5 | rods report 0.6 / 0.5 |
|---|---|---|---|
| Wing | 10 | 80-90 | 41 / 62 |
| Hall | 0-10 | 80-90 | 76 / 117 |

Same size at 0.5. With no hand-over, ribs start at 0.120-0.134 g at friction 0.6 but only 0.073-0.078 at 0.5. **Friction decides the result.**

- **Load path:** the tongue groove is level, so tongues stop only up-and-down slip. North-south load crosses a rib line by seat friction: about 305 kN spare against 117 (hall), about 200 against 124 (wing), at friction 0.5. The hand-over works, but not because of the tongues.
- **Bending of the plate:** 46 kN pull at mid hall, about 3.4 courses of seat friction. Agrees with the rods report.
- **Slack:** 1/8 in clear each side of a tongue lets a rib lean about 32 mm at its middle before the tongue bears. The code shake moves it only 23 mm. Loose tongues do nothing at code level. 1/8 in slip in each edge joint moves mid hall about 1 in.
- **Grooves, hall plank, dead + snow, limit 1.20 MPa:**

| Key position | MPa |
|---|---|
| No groove, mid-span | 1.05 |
| One-sixth of span | 0.92-1.02 |
| Quarter | 1.24-1.38 |
| Third | 1.47-1.63 |
| Mid-span | **1.66-1.83** |

  A third key a joint in the hall therefore has no safe place at mid-span. Wing planks pass anywhere (0.83 at most).
- **End grooves:** 0.23 MPa at 10 kN. No problem.
- **Ridge, stack opening, hall roof step, eave break:** by hand only. The opening sits where the plate shear is near zero; the ridge pull must drop a course or two below it, about 5% less depth. The step lies outside the 25 ft of slope that does the work. The 47 eave keys must stay.
- **Fix:** tapered tongues and keys driven tight or packed with lime. Put extra hall keys beside the one-sixth ones, not at mid-span. Hidden.

## 2. Walls in-plane: PARTLY
Capacity divided by demand (1.0 = just stands). Roof strip on the wall and hand-over included.
| Wall, push | Friction 0.6 | Friction 0.5 |
|---|---|---|
| **CE, south, alone** | 1.10 | **0.82** |
| CE, south, granite pier taking 200 kN | 1.36 | 1.14 |
| same, stone edges crushed (85% of each bed) | 1.28 | 1.04 |
| CE, north | 1.70 | 1.46 |
| CW, south / north | 1.62 / 1.94 | 1.39 / 1.53 |
| Gable E, worse way | 2.01 | 1.61 |
| Gable W, worse way | 1.91 | 1.62 |

- Your 0.76-0.88 is right in size. **The part that fails is different:** the 3 ft SOUTH abutment is pushed over to the south with the wall above it.
- The south pier behind it can take about 500 kN before tipping, so 200 is available, if the level struts at z 14 to 24.5 ft are tight. No new stone.
- CW: the 12 in end stone at the north wall head (z 33.25) hangs half off its bed. It needs the north wall's stones to hold it: bond it or make it longer.
- **Fix:** pack the level pier struts at CE; count the pier. Hidden.

## 3. Gravity on day one, no steel: HOLDS, with one weak point
Safety factor (friction 0.6 / 0.5):
| Case | Wing | Hall |
|---|---|---|
| Dead | 2.16 / 2.05 | 2.13 / 2.13 |
| 1.25D + 1.5S on one side | 2.09 / 1.95 | 2.07 / 2.04 |
| One plank course off | 2.07 / 1.87 | 2.14 / 1.92 |
| One bay off, both slopes | 2.04 / 1.80 | 2.09 / 1.87 |
| One bay off, one slope | 1.78 / 1.36 | 1.76 / 1.36 |
| **Both bays off, one slope** | 1.30 / **falls** | 1.18 / **falls** |

- **One plank lost:** local. A hall plank with its roof is 62 kN and goes through the attic floor.
- **Tongue or key lost:** nothing under gravity.
- **One ring stone lost:** that rib falls with two bays, 350 t (wing) or 455 t (hall), about 40 kPa on the attic floor before impact. The floor fails. The ribs each side still stand (resultant 4 to 5 in off centre, edge at 18). So not the whole roof, but fatal below. Knock-on damage from the debris hitting walls was not modelled.
- Today the rafters could catch some of this. The all-stone roof has no second path.
- **Fix:** proof-check every ring stone for seams (ultrasonic) before setting. Never strip a whole slope when re-roofing. Hidden.

## 4. Attic fire: the new design is no worse for planks, worse for having no back-up. PARTLY
Heating model, standard fire curve, dry stone:
| | 30 min | 60 min | 120 min |
|---|---|---|---|
| Stone hotter than 573 C (quartz cracks), mm a face | 12 | 24 | 44 |
| Tension inside a plank, MPa (breaks at about 6) | 11 | 13 | 13 |
| Bare duplex rafter | about 600 C at 15-26 min, 800 C at 28-40 min | | |

- **Planks may crack right through in 15 to 30 min** of full fire, in BOTH designs (elastic model, so pessimistic). If one slope of two bays drops, the rib is in the "falls" row above.
- A 36 in rib losing 2 in a face has 12% more stress and 11% less resistance to leaning sideways. It survives. Today's twin 12 in leaves lose three times the share.
- Today's bare rafters are no real back-up after about 20-30 min.
- **Fix, both designs:** sprinklers in the attic on the battery, and little to burn there. Heads visible.

## 5. Building order: PARTLY
- **Springers: BUILD.md's first claim is WRONG.** The stack RS11-RS19 has its centre of weight 12.4 in on the ROOM side of the wall face, 40 kNm toppling. Without pull from the climbing struts it falls from RS15 on (wing) or RS16 (hall).
- The later update (pier and struts level) holds: factor 1.5 to RK20. But then loose hooked struts are the only thing holding it.
- **Fix:** prop every stack from RS14 until its ring is closed.
- **Unfinished gable:** a dry 2 ft wall stands 15 to 22 ft free in a 1-in-50 wind (with and without the 1.4), 28 ft at best in a 1-in-10. It rises about 42 ft over the attic floor. It needs raking shores, both sides.
- **Do not brace the first rib to the gable**, as BUILD.md says. A bare rib needs about 90 kN sideways (agreed: it tips at 7.5% of its weight), and the gable cannot take that. Shore to the attic floor or the frame.
- Frame trusses: not re-run.

## 6. Footings: HOLDS
Dead + snow, rock limit 1,000 kPa (presumed):
| | Today | All-stone |
|---|---|---|
| Wing pier | 583 | 673 |
| Hall pier | 320 | 356 |
| Hall wall leaf | 677 | 466 (wider stone), about 660 on today's width |

Scaled to the repo's worst wing case (771): about 890. Earthquake pressure not checked. No fix, but the rock must be proved.

## 7. Strut stop: proposal, not tested
**A 5 in square granite stud, square to the slope, under one roof bar in four.**
- It stands in a 3 in deep socket in the plank, passes the 14 in of glass and cavity, and ends in a pocket in the bar's underside, 1/2 in clear all round and 1/2 in clear on top. It carries no weight.
- Stagger them so every bar laps or butts a bar with a stud. Travel: 1/2 in + 3/8 in lap play = 7/8 in. Put butt strips in the bar end joints (1/16 in play).
- Square to the slope it is 14 in long, against 27 in plumb, so it bends half as much: about 7 MPa if it must hold four bars at 2.1 times code, against 10.3 at breaking.
- Rain: no weather face is touched. Cut a drip groove round the stud in the cavity.
- About 530 studs. Heat loss about 2 to 3 kW on the coldest day. Roughly $75-200k direct (ESTIMATE).
- Sockets go at one-sixth of the plank span, clear of the edge keys. No clash check done.
- Hidden.

## Conditions
1. Measure friction on the real sawn stone, wet and dusty: 0.6 or more. Below that, pack and count everything here.
2. Tongues, keys and upright joints near the jambs driven tight or packed.
3. No third hall key near mid-span.
4. CE south pier struts packed and counted.
5. Leaning struts with stops.
6. Attic sprinklers.
7. Props under the springers, shores on the gables.
8. Every ring stone tested before setting.
9. Gable-to-floor ties.
10. An engineer accepts the 1.5 factor and a dry-stone structure at all.

## Not tested
East-west sway of the long walls, the rocking simulations, the gable strip, vertical shaking, bed keys, real stone tolerances.

Scripts: wall.py, wall2.py, wall3.py, wall4.py, mech.py, rib.py, rib2.py, groove.py, grav.py, misc.py, fire.py, spring.py.
