# v3: a freestanding stone house under C$10M (study, 2026-12-24)

A two-storey house with a 45 degree gable roof that looks like a house, in v2's stones, for v2's 10,000 years. The study in a hill (`concepts/v3/`) was turned down by the owner: v3 stands free.

**Six stone walls stand across the house, one module (360 mm) thick. Plain granite slabs lie from wall to wall, lapped like clapboards, and are the roof.** They only press down, so there is no arch or buttress for the roof and no steel in walls or roof. One leaf of granite closes the long sides. Floors are oak and timber on stone brackets, the insulation is a lining inside a drained gap: both can be renewed without touching a stone. No basement; the walls stand on cleaned rock.

| | v2 | v3 |
|---|---|---|
| finished floor | 16,768 sq ft | 4,324 sq ft (1,679 / 1,388 / 1,256) |
| outside | | 70 ft 10 in x 33 ft 1 in, ridge 39 ft 1 in over the main floor |
| pieces, shapes | 24,732, 247 | 1,166, 23 (897 blocks, 892 t) |
| middle estimate, markups in | $66.1M ($3,943 a sq ft) | **$9.98M** ($2,309 a sq ft); low 4.73, high 16.68 |

The price is v2's price book (`kit/costs.yaml`), so the saving is the design's. With the fit-out counted room by room in place of v2's flat rate it is $9.06M. In it: ground-source heat, the twisting-flute heater, sprinklers, a battery for three days of the essentials, the tests an exemption needs. The whole-house battery of v2 adds $0.28M ($10.26M). Not in it, as in v2: land, HST, loose furniture. There is no slack under $10M: finishing the 836 sq ft loft later would save about $0.44M.

An independent review of the price (2026-12-24) found it too low; all it found is in: battery, terrace doors, bores, trenches, septic bed, the full drain loop, sills, alarms. All 783 stones at the reject price fit v2's reject block (1.5 x 1.0 x 0.8 m).

## Checks (v2's block simulator; nothing fell in any run)
- At rest 4.5 mm, joints to 1.7 MPa, the worst wall stone at 0.14 of its strength; 0.17 under 10,000-year snow (5.5 kPa), 0.16 with 2.5 kPa on the floors.
- Seven made-up earthquakes: at 3.15 times the design level (1.5 times our estimate of the 1-in-10,000-year one) 24 to 32 mm; at 7 times 89 to 118 mm. Friction 0.4 at 3.15: 32 mm; 0.5 at 5.25: 58 mm. Floors loaded, 5.25: 55 mm.
- Beds 3.2 mm out and all lime gone: 20 mm, 0.37, then shaken at 2.1: 35 mm. Walls and slabs worn 87 mm, 3.15: 29 mm; worn 150 mm, 2.1: 16 mm.
- One, one and three roof slabs cracked through: 11, 14 and 42 mm, they stay up. Without its roof, while building: 12 mm at the full design earthquake.
- Any one stone taken out: of the roof, at most two slabs come down (6.9 t); of the walls, at most one stone; **of an arch, its legs or lintels (111 stones), up to 14 stones (3.4 t), the wall above holds.** The roof and wall figures were run before the last change to the bond round the arches.
- By hand (`rules.py`): the hall's slabs carry 21% of their bending strength for ever, 24% when 30 mm has weathered off and 33% at 87 mm (v2's rule: 20%); the other bays 11%. At most 484 kPa on the rock with 10,000-year snow and full floors. A slab would lift by itself at about 270 km/h of wind. The lap holds back 119 mm of water, about 157 km/h of wind.

## Rules relaxed or broken (`rules.py`: price if that one were kept; they do not add up)
| rule | whose | v3 | kept |
|---|---|---|---|
| joints cut so finely that they keep rain out alone | ours | laps, a drained gap, a lining that can be renewed | +$5.1M |
| stone arches and piers carry the roof | ours | slabs on cross walls | +$2.9M |
| 250 mm of stone to lose to the weather | ours | 30 mm; measured rates give 2 to 10 mm | +$0.8M |
| no stone over 20% of its bending strength for ever | ours | 21 to 24% in the hall | +$0.1M |
| 35 ft to the top of the roof (Muskoka Lakes by-law 2014-14, 11.70) | township | about 40 ft (v2: 71) | the attic rooms |
| masonry laid in cement mortar, tied and engineered to the masonry standard | building code | stones in lime, held by weight | not possible for 10,000 years |

## Not shown yet
Rain and ice in the laps (by hand only); the chimney, porch and stone stairs in an earthquake; a burn-out fire (it could crack roof slabs: hence sprinklers, stone wool and spare slabs); an engineer's review. The floors, lining, windows and plant are renewed, as in any house: only the stone is meant for 10,000 years.

## Run
`blocks.py` (the stones), `plan.py` (rooms, house rules, `out/v3_house/plan.png`), `quant.py "dict()" full counted` (price), `rules.py`, `checks.py "dict()" snow worn crack ...`, `shake.py "{}" 0,1 3.15,7`, `lose.py "dict()" 0 1 arch,cut,lintel`, `heat.py`; pictures: `export.py`, then `blender -b -P scene.py -- build summer`, then `blender -b out/v3_house/v3_summer.blend -P scene.py -- 100 128 lake great`.
