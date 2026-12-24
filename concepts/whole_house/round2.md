# Round 2 (on trial, not adopted): stone improvements and new checks, 2026-12-23

**A design-stage study with assumed inputs and an unproven simulator, not an engineer's approval.** Missing stones, earthquakes and what-if runs on this version are still running; their results go here when done.

## Uneven beds, stones sawn to 3.2 mm, lime beds true to 0.4 mm
| | Adopted design | Round 2 |
|---|---|---|
| Wall stones over the long-term limit | about 283 | about 93 |
| The same, beds true to 0.8 mm / binder gone | 480 / 640 | 216 / 405 |
| Wall stones past full strength, binder gone | up to 3 | 0 |
| Pier struts over the limit | about 38 | about 26; up to 2 still crack |

New worst stone: rib stone RS15 at the attic floor, 0.71-0.82 of its strength (0.96 with the binder gone). It tips onto the window beam beside it. Set it on a full wet bed.

## Building stages (`stages.py`), no props; winds of 0.75, and for the leaning cases 0.375 and 0.19 kPa
- **Stand:** basement walls; everything to the attic floor; rib feet to RS19; one closed rib; all eight ribs; one roof slope planked and the other bare.
- **Rib feet:** at RK20 three stones shift in north-south wind. From RW22 up they fall even in calm air: the support frame must be in before RW22.
- **Gables and cross walls to the peak, no roof:** stand in calm air and to 0.375 kPa (moving up to 90 mm); lean over at 0.75 kPa from east or west. Shore both, cross walls included, until the roof is on.
- **First roof planks (4 courses on one slope) and one wing planked with the rest bare:** also move at 0.75 kPa from east or west. Keep the shores until all planks are set. With every roof stone on: at most 17 mm.

## Water and ice outside the basement walls (`water.py`), inside dry, floors bracing nothing
- Water to the top of the wall (15.8 ft): 7 mm, no stone over the long-term limit.
- Ice over the top 6 ft (ASSUMED depth): holds at 25 kPa (9 mm); 80 mm at 50 kPa; **collapse at 100 kPa.** At 10 kPa one loose stone under the west door slid 188 mm. Freezing water that is shut in can push far harder than 100 kPa, so the gap must stay drained and open at the top.
- **Not confirmed by hand.** A one-metre strip alone would tip (about 181 kNm/m; it would need some 590 kN/m of load to stay up). The wall holds by spanning sideways to corners and cross walls, which only the simulator shows.

## Slow movement with the seasons (`creep.py`), friction 0.6
Yearly swing in stone temperature; upright joints open and close, level joints stay shut (ASSUMED). Control with no swing: 0.1 mm.
| Swing | Years | Largest movement | Still moving over 0.05 mm a year at the end | Fastest |
|---|---|---|---|---|
| 10 C, lived in | 12 | 7.4 mm, nearly all in year 1 | not counted; largest changes 0.02 mm a year | - |
| 30 C, empty | 40 | 26 mm | 212 stones (261 in the ten years before) | 0.4 mm a year |
| 45 C, empty | 32 | 34 mm; ribs 7.8 and rising 0.27 a year | 1,240 (1,311 before) | 1.1 mm a year |

**Open weakness:** left unheated, the house does not come to rest in the time followed. At 45 C the movement hardly slows, and 32 years say nothing safe about 10,000. An earlier version of the run that also opened level joints moved more (71 mm in 8 years); that is judged an artefact of the method, not proven to be one.
