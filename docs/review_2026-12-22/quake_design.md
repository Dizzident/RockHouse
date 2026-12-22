# Stone-only earthquake package: design study (nothing built into the model)

Method: solids from pieces.Shell; web and jamb volumes tested against the real steel solids; rigid-block mechanisms with weights from the solids (ew2.py, upper bounds, 1.2 in taken off each foot for crushing); 3-D friction LP for one roof bar on its struts (strut.py, final.py, wind.py); calc-arches' friction LP for north-south (ns2.py). lam = acceleration in g at which rocking starts. Seismic stone tension limit ASSUMED at 0.4 x MOR (sandstone 2.4 MPa); the 10,000-year limit stays 0.2 x MOR.

## Answer
The package brings the start of rocking from about 0.04 g to about code level, 0.12-0.16 g against Sa(0.2) = 0.129 g. **It reaches code level with no margin, and not on every estimate.** It passes Sa/1.5 = 0.086 g clearly. It does not reach the 0.20 g placeholder. No amplification up the building is counted; at 1.5 times, the roof falls short.

| Start of rocking, g | Now | With package |
|---|---|---|
| E-W, one wing / hall rib with its roof, hinge at z 33 | 0.044 / 0.046 | 0.137 / 0.143 (bonding alone) |
| E-W, roof, ribs, gables and cross walls together, hinge z 33 / z 28 | 0.064 / 0.051 | bonded 0.121 / 0.095; keyed as well 0.18-0.24 / 0.14-0.19 |
| E-W, whole house swaying on the main floor | 0.084 | **0.125-0.161** |
| E-W, hall south jambs, 21 ft high, by themselves | 0.043 | 0.090-0.133; the other jambs must brace them |
| E-W, 3 ft piers alone | 0.10-0.11 | same; the bonded jambs hold them through the PZ struts |
| N-S, wing, friction 0.6 / 0.5 | 0.066 / 0.066 | 0.152 / 0.119-0.133 |
| N-S, hall pushed south, 0.6 / 0.5 | 0.064 / 0.064 | 0.158 / 0.103-0.127 |
| N-S, hall pushed north, 0.6 / 0.5 | 0.064 / 0.064 | **0.144 / 0.120-0.132** |
| Roof bars, glass gone, E-W, 0.6 / 0.5 | 0.035 | 0.254 / 0.244 |
| Roof bars, glass gone, N-S, 0.6 / 0.5 | 0.035 | 0.195 / 0.188 |
| Gable, held by the planks: centre strip / 45 ft strip | 0.104 / 0.189 | same |

- "Now" N-S assumes no deck path for the pier planks (A7). With the assumed path the old figures are 0.152 and 0.144.
- Ranges, sway: each leaf's load stays on its own leaf (low) or moves to the far corner (high). Keyed: keys half or fully effective. Friction 0.5: the stone at which the deck hands over its pull.
- Plumb struts are 0.046 g edge to edge; the LP gives 0.035 with the load kept 0.15 in off the edges.

## 1. One-piece bonded stones, not loose through-stones
A loose through-stone needs pockets in both leaves. One stone 36 in wide with a 12 in slot for the steel does the same with fewer pieces.
- **Rib:** 18 of the 23 stones of each half rib become one stone for both leaves: RS11-13, RS16-19, RK20, RW22-25, RW29-31, RC1-3. The slot stays open at the top for the rafter (2 in clear) and at the back for the column. A 2 in shadow recess is kept at the soffit. Tie rods pass in a groove in the bed.
- **Left as pairs:** RS14 and RS15 (the B1 and T1 floor beams pass there); RW26-28 (only 80-210 in2 of stone would fit under the rafter).
- **Jamb:** one block SBU, 36 x 24 x 21 in, slot 12 x 15.2 in from the back, front web 7.8 in thick, 1 in recess. 150 blocks: courses 0-5 and 8-10 in the wings, 0-5 and 7-10 in the hall, and course 6 at the hall's south side. Floor beams keep courses -2, -1, 6, 7, 14 and 15 open in the wings and -2, -1, 14 and 15 in the hall. The basement chases are left as they are.
- **Clash with steel:** none in the final shapes. Column shims fit behind the web, but must be set as the courses rise: they cannot be reached or checked afterwards.
- **Stress:** jamb web about 100-110 kN, 1.65 MPa of 2.4, but over the long-term 1.2; earthquake only. Rib webs: about 590 kN to pass per half rib, against over 3,000 kN of capacity.
- **Building order changes:** the ribs go up on centring first, then the rafter is lowered into the open slot. Today's order sets the rafter first, and a bonded stone cannot pass it. This is the main construction risk.
- Largest stone 2.05 t, 36 in wide: a reject-block size. The 18 shapes replace 20.

## 2. Planks
- **Cross-wall notch:** cut it 12 1/4 in from the plank end instead of 30 1/4. The shoulder then stands 1/4 in from the wall face, as at the gables. 192 planks; 6 more types, because the ends are now handed.
- **Key K1:** granite butterfly, 6.4 in across the joint, 5.5 in wide at the ends, 4 in at the neck, 9 in high, tapered 1 in 20. It drops from above into matched pockets 3 in into each plank and 10 1/2 in deep. The taper takes up about 1/8 in of joint error by dropping up to 1 1/4 in. One mason sets it (about 12 kg) after the upper plank, before the glass.
- **Key K2:** 10.4 in long, neck 3 x 6 in, for the eave-break row, where the joint is filled with glass.
- **Count:** 520 joints, 2 keys each, 3 at the hall's south piers: about 1,060, of which 47 K2. Position: one line every 36 in, clear of every strut foot (checked by arithmetic).
- **Stress:** E-W about 22-45 kN a key, 1-2 MPa in granite, 2.6 MPa bearing. Pier pull 18 kN (wing) and 29 kN (hall south) a key: granite 1.2-1.5 MPa, sandstone lip 0.8.
- **A7:** settled in statics. The keys are a real tension path from the pier planks to the rib, which the present 3/8 in open joints are not. Friction on the pier steps still loads the pier first, so the pier has to move about 1/16 in before the keys pick up.
- **Watch:** K2 crosses the eave break: about 13-15 W/K extra heat loss (estimate). Hall planks are already over their bending limit with the steel in place (calc-stone S3); pockets are on the compression face, but rerun it.

## 3. Roof struts
- **E-W courses:** two struts splayed 18 degrees, heads 9 in apart, feet 27 in apart.
- **N-S courses, alternating:** one strut leans 13 degrees up the slope (38.4 in long), one 12.5 degrees down (22.2 in). 18 degrees does not fit there: the head would land in the bar's thin upstand.
- **Cuts:** every plank gets two level rebates (about 2 in and 8 1/2 in up from its lower edge) in place of one; N-S bars get two slots in place of one. Same 1.25 in square strut, three lengths.
- **Wind, glass gone:** plumb struts fall at about 0.4 of the 1/50 gust x 1.4. **So today's roof fails in wind, not only in earthquake, once the glass perishes.** Leaning: 1.84 or better, passes.
- **Stress:** strut load up to 7.8 MPa keeps 0.14 g, 14 MPa keeps 0.19 g. Buckling of the long strut 14.6 kN allowed against about 9.4.
- **Clear of the gutters and kerfs:** the slots stay on the underside, 16-18 in in; the gutter floor is 12.9 in in. Smallest foot-to-joint clearance is 0.19 in: tight.
- **Not solved:** the bars at the verges and half bars (about 96) and the top course (158 struts) stay plumb here. They need their own detail.
- **Rerun before adoption:** strut drip path and splash on leaning struts; channels round the struts in the top boards; board laps; eave and ridge rows; ice; roof U; plank bending with two rebates.

## 4. Thickening
- Cross walls 3 ft thick up to z 33 would add about 87 m3, take a foot from the rooms and lift the sway only from 0.125 to 0.129. **Not worth it.**
- Gable centre strip (0.104 g, two-way action ignored): two 3 ft x 1 ft sandstone piers beside the middle windows, both gables, about 17 m3, would give about 0.15 (ESTIMATE). Do this only if a dynamic analysis asks for it.

## What a person would see
- **Outside:** nothing.
- **Great hall, entry, second floor:** the dark 12 in slot between the two stone legs at each frame closes. Each pair becomes one 3 ft sandstone pier with a 12 in wide, 1 in deep shadow panel. The slot stays open for a course or two at each floor and over the window heads.
- **Attic:** the ribs read as one 3 ft rib with a 2 in shadow groove. The slot stays open about 5 ft up each side in the middle of the curve, where the rafter shows, and by the floor.
- **Attic, at the cross walls:** the row of square holes in the ceiling beside the wall disappears.
- Keys and struts are hidden. Keypads and wiring planned in the frame chases need another place.

## Cost inputs
| Item | Pieces | Stone, m3 | Sawing and features |
|---|---|---|---|
| Bonded rib stones | 288 new, 576 out (-288) | +31 sandstone | sawn area about unchanged (95 m2 a half rib, 16 halves); one slot each |
| Jamb blocks SBU | 150 new, 300 out, +36 SR6 (-114) | +5 sandstone | 2.93 m2 each against 2.69 a pair; one slot, two PZ pockets |
| Cross-wall notch | 192 recut | 0 | same features |
| Keys K1, K2 | about +1,060 | +4.7 granite | about 180 m2; about 2,120 pockets in planks |
| Struts | about 3,700 changed, none added | +0.4 granite | +543 plank rebates, about +900 bar slots (through passes) |
| **Total** | **about +660** | **about +41** | |

New types: 18 rib shapes (20 go), SBU (+1; SB18 and SB18b go), 6 plank ends, 2 keys, 3 struts. Net about +8. Extra weight about 95 t. Pricing should also carry the change of rib and rafter order, and the centring.

## Not done
Rocking time histories (needed: they decide whether "no margin" matters), vertical shaking, torsion, rib stress with the new webs in the thrust model, the heater stack leaning on the roof, services rerouting. One script briefly wrote a scratch file, webs.json, to the repo root; it was moved here and the repo is as it was.
