# All-stone roof plus replaceable stainless rods

> Status: ADOPTED 2026-12-22 with tongues, keys, side-joint strips and 17 1/2 in hall planks. Current numbers: README, *All-stone roof*, and `concepts/allstone/results.json`. The text below is the study as written.

**Verdict.** Rods can be made to work north-south, but they are not the best answer. Stone tongues in the plank ends, so the deck shares load along the house, pass the same force check with no steel in the roof. The one place steel is worth having is ties from the floors to the gables, while the floors last.

Demand used: 0.123 g undivided, forces above the wall head x 1.5 (0.185 g). No ductility credit. North-south and the wall sway are rigid-block models with friction. The roof lean and the gable strip are hinge mechanisms, which are upper bounds. Strengths and friction are ASSUMED. No engineer has checked this. Nothing in the repo was changed.

## 1. The rods
| Position tried, N-S | Result |
|---|---|
| Upright rods in the granite piers | nothing gained, at any size up to 800 kN |
| Level ties rib to rib at z 28 or 34 ft | stop at 0.111-0.122; still fail |
| Rod in each wall jamb, up to the top of RS18 | works at friction 0.6 |
| same, friction 0.5 | works only if the ring beds also have stone keys (they slip: 0.10 whatever the rod) |

| Position tried, E-W | Result |
|---|---|
| Rods along ridge or wall head | no use: all ribs lean the same way together |
| Jamb rods against the roof leaning at the wall head | no use at z 33 (they stop there); about 1,300 kN each at z 28, with keys half effective |
| Two or three rods up each gable | works: 90 kN per metre over the middle 11 ft |

**Least set**
| | Number | Bar | Force each | Length |
|---|---|---|---|---|
| Wing jambs | 12 | 36 mm | 250-300 kN | 15.3 m |
| Hall jambs | 4 | 56 mm | 550 kN | 15.3 m |
| Gables | 6 | 25 mm | 105 kN | 22 m |

- **3.7 t** with plates and couplers, against 52 t for the frame. Result about 0.124-0.132.
- One hall case fails if the pier planks hand their push only to RK20. It passes if the deck passes it on higher up.
- Plus stone keys in 15 beds of each half rib, about 230; each carries up to about 40 kN beyond friction.
- Plates: 200 mm square (wing), 250 mm (hall): 9 and 12 MPa on the stone, limit 17.5.
- **Catch:** a loose rod must stretch 17-23 mm to reach full force, so the rib has to rock first. A strict force check wants them stretched beforehand. At full force the stone still stands under dead load.

## 2. Replacing them
- Bore 2.5 times the bar or more (100, 140, 75 mm), rod at y = -14 in, clear of the beam pockets. Even a rod wholly turned to rust at 6 times its volume does not fill the bore.
- **No rock anchor.** The rod ends on a plate under the lowest jamb stone, reached from a niche in the basement. The weight on the jamb holds it. The bore drains there.
- Top plate: on the ledge of RS18 behind RS19, under a roof plank. **To renew a jamb rod you lift roof bars, glass and a keyed plank, and draw it up in 1.5 m coupled lengths.** A few days' crane work a rod (judgement).
- Gable rods come out at the rake the same way.
- With all rods gone the stone is as in the earlier study. The bores take under 2% of the bed.

## 3. Building them
- 688 stones bored, 377 m of bore. Each course is threaded over a pipe used as a gauge, then the pipe is drawn.
- Rods go in after the springers and before the planks above RS18. They cannot go in last.
- They do not brace the ring: they stop below it. The frame and side bracing stay.

## 4. Rocking: stone alone, no rods, no floors
16 synthetic records matched to the site spectrum, passed through a stiff 0.2 s building (peak 0.123 g), then x 1.5. Largest movement in mm:

| Element | Starts | Overturns at | Code | 2.1 x code | 3.2 x | 4.2 x |
|---|---|---|---|---|---|---|
| Roof and ribs lean E-W, no keys | 0.094-0.120 g | 430 | 23 | 167 | 313 | 1 of 16 falls |
| Gable middle strip | 0.104 | 500 | 22 | 116 | 293 | 1 of 16 falls |
| Rib N-S, friction 0.5, poor path | 0.106 | about 500 (estimate) | 26 | 124 | 274 | 382 |
| Hall south jamb pair E-W | 0.090 | 580 | 29 | 151 | 277 | 378 |
| Wall sway E-W | 0.127 | 580 | 24 | 81 | 385 | 363 |
| Cross wall, 3 ft | 0.229 | 800 | 0 | 40 | 104 | 256 |
| Granite pier N-S | 0.20 | 2,000 | 0 | 77 | 104 | 229 |
| **Roof strut, plumb (present design)** | 0.046 | 58 | **4 of 16 fall** | **all fall** | all | all |
| **Roof strut, leaning** | 0.19 | 58 to 200 (not settled) | 0 | **6 of 16 fall at 58; 1 at 100; none at 150** | | |

- The secant method agrees in scale: 44-53 mm at code, 92-111 mm at 2.1 times, for the large elements.
- **Big stones rock and come back.** With no energy loss at impact the worst at 2.1 times is 362 mm of 580. With start and reach both cut 30%, 231 of 350.
- **The roof struts are the weak link, not the ribs.** Plumb struts should go whatever else is decided. Leaning struts need a stop so a bar cannot travel more than about 1 in: butt strips in the bar joints and a stone behind the heel. Not designed.
- Limits: synthetic records, one-way motion, no vertical shaking, simple one-block model. The extrapolated 2.1 is not a hazard value.

## 5. Better idea: tongues, not rods
**A loose 4 x 4 x 16 in granite bar in a groove sawn level across each plank END, half in each neighbour.** It slides in from the uphill side before the next course is laid. About 500 bars and 1,060 grooves, all through cuts. With the edge keys, each slope becomes one plate the length of the house.

| Check | Without | With tongues and keys |
|---|---|---|
| Roof lean, hinge z 33 | 0.080 | above 0.123; tongue load about 1 kN |
| same, hinge z 28 | 0.063 (keys half: 0.093) | above 0.123; about 10 kN a tongue |
| N-S wing, friction 0.6 / 0.5 | 0.110 / 0.098 | passes if each rib hands the deck 41 / 62 kN |
| N-S hall, friction 0.6 / 0.5 | 0.103 / 0.091 | passes if each rib hands the deck 76 / 117 kN |

- That hand-over is 2.4 kN a plank end, and about 3 courses of seat friction for the bending. The gables and cross walls take it end-on. I did not model them; I judged their spare strength ample.
- Three keys a joint, not two, in the lowest 8 courses: about 65-90 kN a joint there.
- **E-W sway needs no rods.** A model of every stone in the south and north walls gives 0.164-0.201 with tight upright joints, 0.127 with them all open.
- **Breaks if:** upright joints are open AND friction is 0.5 AND a quarter of the roof stands on the granite piers: 0.105. With tight joints: 0.133. So the upright joints near the jambs must be packed.
- **Gable strip:** 0.091 with the x 1.5. Tie the floors to the gables at three levels (about 72 ties, 0.6 t, renewable from the rooms): 0.34. When the floors are gone it rocks 22 mm at code and 116 at 2.1 times.

**The code's own shape of force.** Uniform 0.123 plus 1.5 on the roof may be harsher than the code method, which fixes the total and shares it by weight x height (clause from memory). On that shape the ribs start at 0.085-0.11, so this alone does not rescue them at 0.123. If the code's height formula for the period applies (about 0.43 s, clause from memory), the demand falls to about 0.091 g; they then pass at friction 0.6, and at 0.5 only with bed keys. Ask the engineer.

## Cost inputs (direct, before markups; repo rates, bore $150-400 per m ASSUMED)
| | Low | High |
|---|---|---|
| Rods, bores, plates, niches | $153k | $401k |
| Ring-bed keys (needed with rods) | $15k | $53k |
| Tongues and 200 extra keys | $59k | $239k |
| Gable floor ties | $12k | $29k |

## Recommendation
Drop the rods. If the all-stone roof goes ahead, take tongues, edge keys, leaning struts with stops, packed upright joints and gable floor ties. If the present frame stays instead, the roof struts still need changing.

Source for the height factor 1 + 2hx/hn (unofficial mirror): https://obc-342.pages.dev/volume-1/division-b/part-4/b-4.1.8.18. Used for background only.

Scripts: q3.py, ns.py, ns2.py, size.py, last.py, share.py, lean2.py, gab.py, ewlp.py, ewlp2.py, th.py, th2.py, th3.py, qty.py.
