# Roof of bay-long bars

**Adopted on 2026-12-25: this is v2's roof now** (`roof.bars: bay` in params.yaml, the default). Later the same day the owner chose one colour for all stone that shows, so the bars are first-choice granite, the same as the walls, not refused granite sorted by tone. The old 36 in bars stay behind the switch only (`roof.bars: short`, or `RH_ROOF_BARS=short`). Below, "before" and "today's" mean that old roof.

## Why
The roof of 36 in bars is about 8,100 stones: each bar with two plates and two strips. Most bars here run from rib to rib, two courses high, so there are about 2,800.
Fewer pieces to saw, check, carry and set, and fewer joints for the weather.

## What changes, what stays
Same granite section, lap, gutter, joints, gaps, eaves, ridge, gables and chimney. The bars break joint beside the ribs.
Seen from outside: a two-course bar has one lap step where today's roof has two, so the slope shows about half as many shadow lines, and far fewer upright joints.
No roof stone is longer than 10 ft: a longer run between two joints is cut into a 36 in stone at the rib and the rest.
A two-course bar stands on two plates at each end, both over the rib, one behind the other up the slope: one leans up, one down, each head in its own level seat. The plates are 30 mm slab stock, 7.5 in (190 mm) along the bar. A ridge stone stands on one plate at each end.
The 7.5 in matter: along the roof a plate is as steady as its width over its height, and with narrower ones the design earthquake slid stones (up to 22 mm at 6.5 in).
One wall of every slot is plumb, so that a bar comes straight down from the crane past its plates (4.8 mm to spare), with nobody's hands under it.
Every plate's foot is set in a fresh 4 mm bed of the house's lime mix and the bar is lowered while it is soft, so that all the plates carry; the head stays dry.
Beside the hall's low roof the one-course bars' plates stand 9 in further in.
Every bar under the ridge row has a weep 18 in from both ends, so a length has one code. The planks' heel rebate is 1/2 in wider (to 8 3/4 in) and the deck tongue sits as much higher.

## Numbers
| | before | now |
|---|---|---|
| roof bars | 1,991 | 441 |
| plates and ridge strips | 4,166 | 1,860 (1,824 plates) |
| side-joint strips | 1,934 | 410 |
| all stones of the house | 24,732 | 19,352 |
| stone types | 247 | 260 |
| weight of the granite roof, t | 1,723 | 1,758 |
| heaviest stone, t | 3.7 (a lintel) | 5.4 |
| stones over 4.5 t / over 5 t | 0 / 0 | 248 / 132 |
| setting the roof, crew hours (low to high) | 645 to 1,453 | 300 to 647 |
| roof, C$M low / mid / high | 7.66 / 19.77 / 35.86 | 3.47 / 8.73 / 16.05 |
| house, C$M | 28.68 / 66.12 / 115.16 | 24.46 / 55.00 / 95.20 |
| roof bars of refused granite sorted by tone: roof | 6.84 / 17.89 / 32.32 | 2.60 / 6.72 / 12.27 |
| the same: house | 27.86 / 64.23 / 111.62 | 23.59 / 52.99 / 91.42 |

**The final prices**, with the price book as it now is, low / mid / high, C$M: the house 23.31 / 52.32 / 90.49, of which the roof 2.86 / 7.66 / 14.30. (Since then the footings are priced as granite, which they are, and not as sandstone: the house 23.39 / 52.64 / 91.21. Those prices are with refused granite; in first-choice granite of one colour the house is 24.11 / 54.06 / 93.62, the roof about 1.3 more in the middle by the count in `concepts/v2_count`.) The price rows above and below this line were made with the price book as it was before two corrections (the tapered sides of the keys count as passes of the saw; a pass is priced by the length of its run).

With stones up to 13 ft the roof would cost 3.18 / 7.97 / 14.68 and the house 24.17 / 54.25 / 93.85: that is what the shorter stones cost.
All prices are estimates from kit/costs.yaml. Long prime bars are priced per m3 like short ones, which a quarry has not confirmed.

**The saving holds with a cut priced by its length** (now in cost.py). With every stone of both houses priced by the run each pass is made along, the old house came to 28.19 / 64.67 / 112.49 and this one to 24.02 / 53.75 / 92.91, both with prime roof bars: the middle saving went from C$11.1M to 10.9M only.

## Saw and crane
No roof stone is longer than 10 ft or heavier than 5.5 t. Ordinary quarry blocks (up to about 3.3 m, assumed) and bridge saws (about 3.5 x 2 m, assumed) will do.
The transport plan has a crane on each long side, about 9 m off the wall, lifting 6 t at 19 m (a 60 t mobile crane; Liebherr LTM 1060-3.1 chart, full counterweight, 85% of tipping: 6.5 t at 18 m, 5.1 at 21).
The furthest roof stones, at the ridge, are about 17.7 m from it in plan and about 20 m up, so it reaches them with the heaviest stone. The plan fixes no exact crane positions.

## Tests
- Switch off, before the default changed: the pieces, the bill, the 316 checks, and the report's and drawings' text were as before.
- Switch on: no stone overlaps another, joints keep the old gaps. All 338 checks pass.
- U value of the roof: 0.176 against 0.199. **It rests on a changed allowance for air gaps in the glass**: ISO 6946 Annex F level 1 (0.01) for this roof, where today's is checked at level 2 (0.04). Level 2 is for air that can get round from the warm side to the cold; here two layers of boards, joints staggered, lie on the planks (BRE BR 443, 4.8.1). At level 2 this roof would read 0.203, over the limit.
- With the same allowance on both, the new roof's plates lose 3.7 W/K more heat than today's, about 430 kWh a year (of a house at 975 W/K).
- The bar as a beam (120 in, the row above on it, 1-in-10,000-year snow and hail): 0.88 of 5.15 MPa; 2.28 after 10,000 years of the upper weathering rate. Lifted by its ends: 1.26 of 5.15.
- Plates: the most loaded 21 kN, buckling limit 70 kN, bearing 3.6 of 14 MPa. The lean asks for friction .26 where .40 is allowed.
- A plate's bed lost or badly set (one plate at 4 times the mean, with snow): buckling 66 of 105 kN, bearing 12 of 21 MPa, the plank under it 2.3 of 3.0 MPa at worst.
- Planks, closest result: at the key grooves of the hall planks, 1.12 of 1.20 MPa (wings 1.06). A typical plank bends less at mid-span than today (wings 0.44, hall 0.66 of it).
- Loads: each bar is taken to carry its own share, one plate at 1.24 times the mean. In the model at rest the long stones over the hall lean on the short ones; with its own loads on every plate the hall's planks read 0.96 at most, so the assumption is on the safe side.
- One slope from eave to ridge shaken in all three directions at once (`slope.py`, `shake_all.py`; results in concepts/allstone/results.json, `shake_bay`), 90 runs: no stone and no plate fell in any of them. Largest movement of any stone:

| strength | plain slope | over the hall | today's roof |
|---|---|---|---|
| design earthquake | 0.7 mm (16 records) | 9.6 mm (5) | 28.8 mm (5) |
| 2.1 times, about 1 in 10,000 years | 48 mm (16) | 44 mm (5) | 74 mm (5) |
| 3.15 times | 77 mm (5) | 72 mm (5) | not run |

- The same at 2.1 times with faults, 5 records each: a plate missing under every stone 78 mm; every long stone cracked through at mid-length and a plate missing as well 159 mm; friction 0.4 over the hall 67 mm; every plate cut up to 2 mm short 40 mm (3 records). Nothing fell.
- Leaned slowly, a stone has moved 5 mm at 0.28 g (up the slope), 0.30 (down and along); today's roof at 0.12, 0.17 and 0.16. Stones come off at 0.32 and 0.34 g, along the house not within the test; today's at 0.19, 0.20 and 0.22.
- The whole house shaken, stone by stone (10 ft stones; records 0, 1, 2 at friction 0.6 and 0.5), largest movement of any stone, today's roof / new: design earthquake 17-22 / 16-23 mm; 2.1 times 39-60 / 39-62; 3.5 times 69-117 / 65-104. No stone fell in any run of either.

## Open
- A price from one shop for one RD120.
- A real joint of this length, built and spray-tested.
- Blocks of about 10.7 ft of one even granite confirmed by a quarry.
