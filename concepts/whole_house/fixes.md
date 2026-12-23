# Four stone fixes (adopted by the owner, 2026-12-23)

Switched by `stone_fixes` in `params.yaml` (`RH_FIX=none` gives the house before them back). Assumed inputs and an unproven simulator, as in `README.md`: **not an engineer's approval.**

| Fix | What changed |
|---|---|
| Arch | The filler stones by the girder pocket are one stone with a half-depth pocket. Long fillers are split. Every arch stone, and the seat at each end of the arch, is two pieces (16 and 8 in) with staggered splits |
| Lintels | Two courses deep. The 11 ft ones over the hall windows are an outer and an inner half |
| Ribs | From course 16 up every ring stone and crown block is two pieces (24 and 12 in), splits staggered |
| Beds | About 4 mm of hot-mixed quicklime, metakaolin and crushed sandstone under wall and rib stones; about 75 mm of the same with crushed granite on the rock under the footings (`bedding` in `params.yaml`) |

## Results, same tests
| | Before | With the fixes |
|---|---|---|
| Earthquakes, 34 runs, to 7x | no collapse; a filler falls in 2 of 3 runs at 2.1x with friction 0.5, in all at 5x | nothing falls |
| Lose a rib stone | up to 24 stones, 32.4 t | up to 9 stones, 1.6 t |
| Lose a kitchen arch stone | 16 stones, 12 t | up to 2 stones, 0.6 t |
| Lose LR102 / LR96 lintel | 13 stones, 6.1 t / 2, 1.5 t | 11, 4.4 t / 5, 2.0 t |
| All missing-stone cases (more cases now: more kinds of stone) | 145: none 76, 1-5 38, 6 or more 31 | 195: none 126, 1-5 65, 6 or more 4 |
| 60 what-if runs, 1-6x | no collapse; a stone fell in 24 | no collapse; a stone fell in 4, all past 3.5x |
| Chance a stone falls in 10,000 years, friction 0.5 / 0.6 / 0.7 | 72 / 43 / 21% | 21 / 13 / 8% |
| Wall stones over the long-term limit, stones sawn to 3.2 mm | about 660 | about 280 (beds true to 0.4 mm), 480 (0.8 mm), 640 (binder gone) |
| The same, perfect stones | 76 | 40 |
| Stones past full strength, 3.2 mm, binder gone | up to 3 wall, 1 rib, a few struts | up to 3 wall, a few struts |

The 16 cases still shifted by more than 30 mm at 3 s were followed for 8 s: the same stones fell and nothing moved on.
Cracked house: the 1,674 stones over the long-term limit in any of the 16 resting runs, all split at mid-length, then shaken at 2.1x and 5x (friction 0.6), 2.1x and 3.5x (0.5): nothing falls.
Rock under the footings trimmed to 10 mm with no levelling layer: about 345 wall stones over the limit against 280. Run on the design before the arch was split.
Half a rib stone gone (6 cases, before the arch was split): the worst rib stone left carries 2.4 MPa, 40% of its strength and twice the long-term limit. It holds, but the stone must be replaced.

First try at the arch fix was worse than v2: without the stone under the arch's foot (AF4a) 52 stones, 42 t, came down. The missing-stone test found it; the staggered halves cured it, and everything was rerun.

## If a stone does fall (`impact.py`)
The timber attic floor stops none of them: three joists take about 1 kJ, a falling rib stone brings about 35 (up to 117). A steel floor beam could stop any single rib stone, a hall beam any roof plank. So protection is in stones not falling.

## The binder
The Roman recipe with factory-made ingredients. Metakaolin replaces volcanic ash: consistent, and free of the salts some ashes carry. Lime lumps are left in, sieved to 2 mm to fit the bed.
- **Self-healing is not proven for this mix.** The 2023 test that sealed 0.5 mm cracks in 30 days (Seymour et al., doi 10.1126/sciadv.add1602) used Portland cement, fly ash and quicklime. Counted as a bonus only.
- Fallback: bagged natural hydraulic lime NHL 3.5. Not Portland cement: harder than the sandstone.
- It must stay weaker than the stone, and the house must stand without it. It does, in the simulator.
- Strengths, bed accuracy, friction (0.6, as dry) and prices are ASSUMED. Needs trial mixes, small walls, and frost, salt and healing tests.

## Cost
Added, low / middle / high: **$0.33M / $0.91M / $1.68M** on $27.5M / $63.4M / $110.5M. 286 more pieces; stone types from 210 to 236 in the bill, 201 to 227 in the kit test, whose limit was raised to fit.

## Not cured
- An outer lintel lost whole still brings down up to 4.4 t. LR96 is slightly worse than in v2.
- Some wall stones (mostly SC54, SR54) and pier struts stay over the long-term limit, and a few crack, where beds are uneven. The struts stand dry.
- Limits of the simulator: see `README.md`.
