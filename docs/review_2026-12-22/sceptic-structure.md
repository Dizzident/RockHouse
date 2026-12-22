# sceptic-structure: east-west (x) stability with all steel gone

Method: every stone solid built in memory from pieces.Shell (21,015 pieces), weights and centroids taken from the solids; rigid-block virtual work (upper bound: no crushing, load at the far edge of each contact). Scripts: probe.py, mech.py, ew.py, rem.py, ns.py, seat.py. Steps 1 and 2 were finished before I opened calc-arches. lam = static acceleration in g at which rocking starts.

## Verdict
There is a real deficiency. No stone load path stiffer than rocking blades exists east-west. Rocking starts at about 0.05 g at the ribs and about 0.09-0.10 g for the best connected system, below code 0.116-0.129 g and the 0.20 g placeholder. At Sa/1.5 (0.077-0.086 code, 0.133 placeholder) the ribs still fail.
Rocking is not collapse: by a displacement estimate the blocks overturn at roughly Sa(0.2) = 0.3-0.8 g. The exception is the roof struts if the cellular glass has perished.

## 1. Elements
| Element | lam start | overturns at Sa(0.2), ESTIMATE |
|---|---|---|
| Wing rib 18 / hall rib 50 with roof, hinge at the wall head (z 33.25) | 0.049 / 0.051 | 0.4 |
| Same, hinge at the springing (z 20; needs the springers to tilt inside the wall) | 0.029 / 0.030 | lower |
| Ribs, roof, gables and cross walls leaning together, hinge z 33.25 | 0.069 | as ribs |
| Gable, free from z 0, skin hung on it (without skin) | 0.026 (0.040) | 0.3 |
| Cross walls, free from z 0 | 0.036-0.038 | not run |
| 3 ft granite piers, own weight, from rock: S wing and N / S hall | 0.098 / 0.111 | 0.8 |
| 5 ft piers: corner / cross-line | 0.163 / 0.163-0.185 | not run |
| Main-floor sandstone jambs, 12 in wide, 8.75 ft high | 0.114 ideal, about 0.10 with crushing | 0.6 |
| Whole building swaying on the main floor, gables and cross walls leaning with it | 0.093 | - |
| Roof bars on their struts, 1.25 in / 27.3 in, glass gone | 0.046 | 0.11 |

Overturning basis: usable displacement 0.4 of the instability displacement, secant period, against a spectrum whose SHAPE I ASSUMED (Sa(1.0) = 0.35, Sa(2.0) = 0.17, Sa(5) = 0.045 of Sa(0.2)). Demand is then about 27-34 mm at code against 80-180 mm usable. No amplification up the building is included: divide by about 1.5 for ribs and roof. A site hazard curve and rocking time histories are needed.

## 2. What might help, and what the joints really do
- **Long walls: not a 36 m wall.** A 12 in chase runs full height at every frame, courses -9 to 18 (pieces.py walls(), `ch`). The leaf is separate panels, 8 ft long in a 9 ft bay. A 6 ft main window leaves one 12 in x 24 in jamb each side, and the rib leaf stands on that jamb. This 1 ft storey is a weak link I found in no check.
- **Walls to ribs:** springers touch the wall ends from z 19.25 to 33.25, in compression only; the chase side is open.
- **Walls to piers:** PZ struts sit in pockets with about 1/8 in play, so they act as sideways dowels. That ties a 0.05-0.10 g blade to a 0.10 g blade. Corner and cross-line piers have no struts.
- **Cross walls:** butt-jointed to the long walls (leaf runs 0 to D), not bonded. No tie.
- **Gable corners:** bonded on alternate courses (SQ24), a real tie, but the return is about 1.5 ft to the first window.
- **Planks to ribs:** the level seat leaves a small end shoulder, about 15 in2, 0.44 in clear of the leaf's bay face. A plank therefore stops two leaves closing up; separation is resisted by friction only. So the ribs lean as a row of books with spacers.
- **Planks to gables:** shoulders both sides, 0.25 in clear: a true two-way key.
- **Planks to cross walls:** the notch is cut for a rib (18 in) but the wall face is 12 in from the line. The shoulders miss by about 18 in at the wing side and the hall side. Friction only.
- **Plank deck as diaphragm:** no. Neighbouring planks have a 3/8 in open plumb joint and no key.
- **Roof bars as diaphragm:** no. Friction on each land is about 0.6 x half a bar, while shear adds up over some 28 courses. Side laps have no hook. Verge legs do not hold the field bars.
- **Piers as blocks between openings (#88, 0.305 g):** wrong model. They stand in front of the wall as 35 ft blades and lean full height at about 0.10 g.
- **Ring wall, basement:** adds nothing above z 0. **Heater and stack:** slender, and laterally propped by the roof; it is a load on the roof, not a brace (judged, not calculated).
- **Arching between bays:** the open chases interrupt it.

## 3. Gables out of plane, no steel
- The sandstone leaf acts alone. Ties make the skin follow it, so the skin adds inertia (1,570 kN on 2,930 kN above z 0) and almost no restoring weight.
- **Top:** the end-bay planks hold it. Outward, about 38 planks x 0.6 x 21 kN = 480 kN of friction at the first rib, plus the two-way shoulders.
- **Wind, 1.0 kPa:** free-standing it fails (section 4, A2). Propped at the rake, mid-strip demand is 46 kNm/m against about 100, or 67 with factor 1.5. Top reaction about 120 kN against 480. PASS, provided the planks stay.
- **Earthquake:** propped, mid-strip rocking starts at about 0.10 g. But the prop is the roof, which itself starts leaning at 0.05-0.07 g. Top reaction at 0.129 g is about 290 kN, within plank friction.
- **Horizontal arching:** does not work as a main path. In wind it needs 69 kN/m of thrust, at 0.129 g about 175 kN/m. The corner pier could resist only about an eighth of the latter in overturning, and it is reached through glass.

## 4. calc-arches findings
- **A1: holds, numbers partly.** The mechanism is right. Its 0.030 g hinges at the springing, which I reproduce (0.029-0.030); the wall panels brace one leaf of each pair up to z 33, so 0.05 is fairer. Pier values 0.07-0.09 against my 0.10-0.11: load position. It missed the 1 ft jambs, the gable plank keys and the missed cross-wall notches. "Fails" means rocking starts, not collapse.
- **A2: holds.** I get 210 kN/m x 0.305 / 1.5 = 42.7 against 111.9 kNm/m, ratio 2.6. Check #72 is wrong. "Roof weight does not rescue it" is true for a free wall; the planks as a PROP do rescue it in wind.
- **A3: holds.** Repo code, hall pushed north: 0.143 against 0.173 south. Eroded case not rerun.
- **A6: holds as WEAK.** Height-scaled inertia gives 0.120 wing, 0.123 hall south, 0.111 hall north. A triangular profile is severe for so stiff a building, so this is a bound, not the answer.
- **A7: holds, and is more serious than GAP.** With the leeward pier carrying its own planks' pull I get 0.061 wing and 0.059 hall (theirs 0.066). The assumed deck path needs tension across open 3/8 in joints, which does not exist; friction on the pier steps is the natural path. The north-south figures 0.152 and 0.173 should not be quoted until this is settled.

## 5. Stone-only remedies, cheapest first (capacities are ESTIMATES)
1. **Bond the twin rib leaves and the jambs below into one 3 ft block.** Keyed through-stones across the 12 in slot, clear of the steel: about 26 a rib (18 m3) and every second course down the chases (22 m3). About 40 m3, no room changes. Ribs 0.049 to about 0.15; roof group 0.069 to 0.13 (0.10 if the hinge drops to z 28); jamb storey to about 0.3. Shear about 36 kN a stone in the rib and 100 kN in the jamb, where bending is about 1.0 of 1.2 MPa: tight. Fit round the rafter and column is not checked.
2. **Cut the cross-wall plank notch to the wall face, and key the planks to each other.** The notch costs no stone. Loose granite keys in matched pockets across the plumb joints, about 10 m3, make each slope a diaphragm delivering to the rib feet. This also gives the deck path that A7 lacks. Not sized; tolerance of the 3/8 in joint is the problem.
3. **Gables and cross walls that resist more:** thickening above the wall head to an effective 4 ft (piers or returns). With remedy 1 the group reaches about 0.17 (0.13 with the hinge at z 28). Volume not taken off; it is the dearest of the three and touches the attic rooms.
4. **Roof struts (needed in BOTH directions, see S1).** Lean them instead of standing them plumb, about 18 degrees: on odd courses each bar's two struts splay east and west, on even courses one leans up the slope and one down. Friction on the lands (up to about 0.3 g) lets neighbouring courses share. Estimated 0.15-0.18 g each way, against 0.046. Almost no extra stone; heat loss about as now. Needs new slots and rebates and a rain check of the slots. Splaying in x only would leave north-south at 0.046 g. Stocky plumb struts, 4 in square, give 0.146 g but about ten times the granite through the glass; the roof U check has only 12% to spare.

Remedies 1 and 2 together should put the start of rocking at or above the code value, not at 0.20 g.

## 6. calc-stone claims (script s159.py)
- **S1: HOLDS, north-south as well as east-west; one detail wrong.** The bar's land lies 10 degrees off level, not square to the slope, so bars rest on each other vertically and give no thrust down or up the slope. If the whole roof shifts, no bar slips on another: every strut just tips. All the weight reaches the struts, so 1.25 / 27.3 = 0.046 g. Heels: the rebate stops the foot sliding, not the strut tipping. Strut heads: the slot would only grip after about 0.25 rad, some 7 in of drift, far past the 1.25 in at which it falls. Ridge saddles: they sit on both slopes and ride along. Lip and upstand: join bar to bar only. The stack holds a few bars beside it. "0.03 g with play" needs the struts to be set about 0.4 in out of plumb; possible, not automatic. Wrong detail: the verge legs do NOT stop east-west movement. Each leg hangs outside the plank ends (0.19 in clear), so it stops only its own bar moving inward; the field bars push the far verge bar off freely. While the glass is sound it braces the struts: about 0.08 MPa at 0.129 g against a 0.6 MPa grade.
- **S2: HOLDS** for the free-standing leaf: 42.7 against 111.9 kNm/m. Propped by the end-bay planks it passes in wind (section 3).
- **S5: HOLDS; a real design conflict, not only a drawing slip.** Plinth y -2.54 to -3.5 ft, bottom z -3.5. The ring footing's toe reaches y -4.0 at z -15.75, so a plumb cut that lets it in must be at -4.0 or beyond, which removes the rock under the plinth. The view 6 cut is at -4.0 and rock() cuts to -5.0. params.yaml says a rock bench carries the plinth, with the glass thickened below it: that needs rock from about -2.5, and an undercut for the footing. The first pier-footing block (y -2.5 to -5.5) is half over the cut at -4.0, and its centre is outside the rock at -5.0. The pier's own thrust line is safe: moving its inner edge to -4.0 or -5.0 leaves 0.152 / 0.173 / 0.143 g unchanged. Fix, cheapest: cut the ring footing's toe back to about -2.5 and saw the rock plumb there (bearing about 420 kPa of 1,000), re-detailing the 13 in glass. Or carry the skin down to the ring footing, as the areaway already does: about 115 m3.
- **S9: PARTLY.** Arithmetic holds: V 2,259 kN, H 461 kN (snow both sides), 35 degree friction, 60 degree dip: factor 0.62; without the arch thrust 0.40. It applies only if such a joint exists, dips toward the basement, continues under the pier and comes out in the cut. From the toe of the cut, joints steeper than about 63 degrees pass inside the pier's load line. With thrust the factor falls below 1 at about 46 degrees, so the dangerous range is about 46-63 degrees (from 35 degrees with factor 1 and no thrust). Drawing note 6 already asks for mapping and for taking such piers down to basement level: the right remedy, but the calculation and the trigger angle are missing.

## Not done
Rocking time histories, vertical shaking, snow with earthquake, torsion, the heater stack as a load on the roof, crushing at hinges except the jamb.
