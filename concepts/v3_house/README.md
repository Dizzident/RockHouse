# v3: a freestanding stone house under C$10M (study, 2026-12-24)

A two-storey house with a 45 degree gable roof that looks like a house, in v2's stones, for v2's 10,000 years. The study in a hill (`concepts/v3/`) was turned down by the owner: v3 stands free.

**Six stone walls stand across the house, one module (360 mm) thick. Plain granite slabs lie from wall to wall, lapped like clapboards, and are the roof.** They only press down, so there is no arch or buttress for the roof and no steel in walls or roof. One leaf of granite closes the long sides. Floors are oak and timber on stone brackets, the insulation is a lining inside a drained gap: both can be renewed without touching a stone. No basement; the walls stand on cleaned rock.

**The entrance side is its own mirror image, stone by stone** (the owner's choice, 2026-12-25; `RH_FRONT=now`, `lined` or `open` gives the earlier sketches). The middle bay is open from wall to wall and set back 3 1/2 ft: oak, glass, oak door, glass, oak. On either side stand a strip of glass from the ground to the eaves and, in the outer bays, two windows one over the other. Only the chimney is off the middle: it stands over the fire.

**Glass that turns private at a switch** is in the three bathroom windows of that side and beside the front door: 131 sq ft, $26k of the price. It is frosted without current and clear with it, so it stays private in an outage. It is a laminated pane on the warm side, renewed without touching the window: the layer lasts some 10 to 20 years and hard frost or damp can spoil it ([Alberta Infrastructure](https://www.alberta.ca/system/files/tec-dtseries21pdlcglass.pdf), [AGNORA](https://agnora.com/how-long-does-switchable-glass-last-lifespan-performance-and-maintenance-explained/)). At night, with the lights on, someone close to the frosted glass may still show as a blurred shape (our judgement, no source). The plant room's window is always frosted. The library landing's glass too: +$17k; every pane of that side: +$41k.

| | v2 | v3 |
|---|---|---|
| finished floor | 16,768 sq ft | 4,272 sq ft (1,654 / 1,361 / 1,256) |
| outside | | 70 ft 10 in x 33 ft 1 in, ridge 39 ft 1 in over the main floor |
| pieces, shapes | 24,732, 247 | 1,157, 23 (863 blocks, 863 t) |
| middle estimate, markups in, fit-out counted room by room | | **$9.17M** ($2,148 a sq ft); low 4.23, high 15.50 |
| the same with v2's flat fit-out rate per square foot | $66.1M ($3,943 a sq ft) | $10.03M ($2,348 a sq ft); low 4.76, high 16.74 |

The price is v2's price book (`kit/costs.yaml`), so the saving is the design's. The count room by room is the better one, since the rooms are drawn; at v2's flat rate v3 is just over $10M. (Until 2026-12-25 this page gave $9.99M at the flat rate: the count had missed the two attic windows, and the strips under the eaves were too cheap.) In it: ground-source heat (five bores of 155 m; the drilling contractor must hold the ministry's approval for vertical closed loops, [O. Reg. 98/12](https://www.ontario.ca/laws/regulation/120098)), the twisting-flute heater, sprinklers, a battery for three days of the essentials, the tests an exemption needs. The whole-house battery of v2 adds $0.28M. Not in it, as in v2: land, HST (13%), loose furniture, and a general contractor's own fee where it goes beyond the 10 to 18% for general conditions. Finishing the 836 sq ft loft later would save about $0.44M.

An independent review of the price (2026-12-24) found it too low; all it found is in: battery, terrace doors, bores, trenches, septic bed, the full drain loop, sills, alarms. All 752 stones at the reject price fit v2's reject block (1.5 x 1.0 x 0.8 m).

## Checks (v2's block simulator; nothing fell in any run)
- At rest 4.5 mm, joints to 1.8 MPa, the worst wall stone at 0.15 of its strength; 0.20 under 10,000-year snow (5.5 kPa), 0.17 with 2.5 kPa on the floors.
- Seven made-up earthquakes: at 3.15 times the design level (1.5 times our estimate of the 1-in-10,000-year one) 29 to 35 mm; at 7 times 94 to 143 mm. Friction 0.4 at 3.15: 34 mm; 0.5 at 5.25: 67 mm. Floors loaded, 5.25: 65 mm.
- Beds 3.2 mm out and all lime gone: 21 mm, 0.35. Then shaken at 2.1, ten draws of the unevenness by two earthquakes: a loose stone, mostly one of two modules beside a window, walks up to 116 mm out of a wall 360 mm thick, in most runs 25 to 55 mm; none falls (`checks.py "dict()" walk`; the 35 mm given here before was one draw). The first front did the same (up to 110 mm). Longer stones there would add $25k. So: keep the joints filled.
- Walls and slabs worn 87 mm, 3.15: 31 mm; worn 150 mm, 2.1: 20 mm.
- One, one and three roof slabs cracked through: 11, 14 and 42 mm, they stay up. Without its roof, while building: 12 mm at the full design earthquake.
- Any one stone taken out: of the entrance wall and the cross walls behind it (214 stones), at most two come down (0.9 t); **of an arch, its legs or lintels (108 stones), up to 14 stones (3.3 t), the wall above holds.** Run on the first front and not again: of the roof, at most two slabs (6.9 t); of the other walls, at most one stone.
- By hand (`rules.py`): the hall's slabs carry 21% of their bending strength for ever, 24% when 30 mm has weathered off and 33% at 87 mm (v2's rule: 20%); the other bays 11%. At most 486 kPa on the rock with 10,000-year snow and full floors. A slab would lift by itself at about 270 km/h of wind. The lap holds back 119 mm of standing water.

## Rain, wind and ice in the laps (`rain.py`, 2026-12-25)
- **Wind.** A sheet of water (100 mm/h of rain on a whole slope) is not pushed over a lap until about 200 Pa stand across it for seconds on end. How much of the wind stands there depends on the drained gap behind: open from eave to eave it leaves up to 0.4 of the wind's pressure on the worst lap, and 15 l/h go past each metre beside a gable while the strongest gusts of a 1-in-50-year storm last, 42 l/h in a 1-in-10,000-year one. So the gap is closed over the ridge in every bay and, in the two bays by the gables, by battens behind every slab's head and every 2 1/2 ft up the slope. Then nothing passes in the first storm and at most 0.3 l/h a metre in the second, 3 l/h with 87 mm weathered off the lap. The battens are wood, renewed with the underlay, which catches the rest.
- **Splash** carried up by the air: 30 to 50 ml/h a metre, 200 if it is twice as much and finer than we assumed.
- **Joints between slabs**, over the inner walls: a loose granite strip in the slots of each joint, and under it a gutter 2 x 5/8 in sawn along the seat, between two halves of the key. It carries 5,800 l/h; 1,800 come if wind drags all the water 45 degrees sideways.
- **Eaves:** loose granite strips close the slot between the long walls and the lowest slabs against birds, snow and wind; two kerfs across the bed of each let water out. They reach in almost to the wall's inner face, 330 mm, and stay put by their weight up to about 290 km/h of wind, 250 when 87 mm has worn off (`parts.py eaves`). Strips 122 mm deep, as first drawn, would slide at 180 and, worn, tip off at 60.
- **Ice, the weak spot.** The bare inner walls carry heat to the roof: under 0.3 to 0.6 m of snow each melts 3 to 6 kg a day on every metre of its line, which freezes again on the cold overhang. A dam there must be 0.72 m thick before its pool reaches the first lap, but at 0.2 m it already stands over the joints between the lowest slabs. Those eight joints therefore get a bead of sealant, renewed from a ladder, and the owner should rake the snow off the eaves over the inner walls when it lies deep. If both are forgotten, the underlay leads the water out; a damp mark at the head of an inner wall is then possible.
- Rough: the drag of air on the film, the size of eddies and the splash are taken from tables or assumed; twice the drag brings the 200 Pa down to 150. The proof is a test: four slabs, a fan and a hose, as roof tiles are tested ([CEN/TR 15601](https://standards.iteh.ai/catalog/standards/cen/2c8947da-cd8a-46d8-9298-ccaac0a45aa5/cen-tr-15601-2012)).

## Chimney, stair treads and landings (`parts.py`, 2026-12-25)
- **Chimney.** The granite stack weighs 3.7 t and is 8.3 ft high, 4.7 ft of it over the ridge. On the bare 14 in wall alone a wind of 300 km/h would tip it, and it falls in all three made-up earthquakes at 7x. So the ridge stones and the top slabs are packed tight against it, stone wedges in lime. Then it moves at most 49 mm at 3.15x (about 1.5 times the 1-in-10,000-year shake) and 98 mm at 7x, and the wind asks 12 kN of a ridge stone whose own weight holds 16. The packing is taken as unyielding. On a seat as wide as itself the stack would stand without it.
- **Treads.** Each is held in the wall at one end only and tapers from 116 mm there to 73 mm at its open end. With one person (1.3 kN) on that end and a push on the handrail it is at 31% of its bending strength; our limit is a third. The first drawing had 67 mm all along and was at 79%. The handrail does not help: the stone is 13 times as stiff. The guard is one sheet of laminated glass a flight, along the open ends, held by a steel button in every tread. It must hang with some play, or the glass, far stiffer than either, would carry the treads; its fixings are not designed. Between two treads 127 mm stay open at that end; Ontario allows open risers inside one dwelling (9.8.4.9, [guide](https://www.trentlakes.ca/media/0lxer2vt/2024-ontario-building-code-part-9-code-change-guide-and-information-package.pdf)).
- **Landings.** 137 mm thick from wall to wall: 18% of its strength for ever, 28% with people on it. They lie 150 mm deep in each wall; the walls move apart by at most 2 mm at 3.15x and 15 mm at 7x.

## Rules relaxed or broken (`rules.py`: price if that one were kept; they do not add up)
| rule | whose | v3 | kept |
|---|---|---|---|
| joints cut so finely that they keep rain out alone | ours | laps, a drained gap, a lining that can be renewed | +$5.0M |
| stone arches and piers carry the roof | ours | slabs on cross walls | +$2.8M |
| 250 mm of stone to lose to the weather | ours | 30 mm; measured rates give 2 to 10 mm | +$0.8M |
| no stone over 20% of its bending strength for ever | ours | 21 to 24% in the hall | +$0.1M |
| 35 ft to the top of the roof (Muskoka Lakes by-law 2014-14, 11.70) | township | about 40 ft (v2: 71) | the attic rooms |
| masonry laid in cement mortar, tied and engineered to the masonry standard | building code | stones in lime, held by weight | not possible for 10,000 years |

## Not shown yet
A slab lap under a fan and a hose (calculated only); the flue's inside: a round soapstone column in the loft and a shallow box under the slope lead it from the heater to the chimney, but how the insulated pipe keeps its distance from the lining's wood, and how it enters the stack, are not designed; a burn-out fire (it could crack roof slabs: hence sprinklers, stone wool and spare slabs); an engineer's review. The floors, lining, windows, switchable glass and plant are renewed, as in any house: only the stone is meant for 10,000 years.

## Run
`blocks.py` (the stones), `plan.py` (rooms, house rules, `out/v3_house/plan.png`), `quant.py "dict()" full counted` (price), `rules.py`, `checks.py "dict()" snow worn crack ...`, `shake.py "{}" 0,1 3.15,7`, `lose.py "dict()" 0 1 arch,cut,lintel`, `heat.py`, `rain.py`, `parts.py`; pictures: `export.py`, then `blender -b -P scene.py -- build summer`, then `blender -b out/v3_house/v3_summer.blend -P scene.py -- 100 128 lake great street dusk dusk_private` (`_private`: the switchable glass frosted).
