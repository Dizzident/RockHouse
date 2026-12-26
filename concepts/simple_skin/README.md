# A simpler roof skin for v2 (study, 2026-12-25; a proposal, nothing adopted)

**Since this study, v2 took the roof of `concepts/v2_roof` on 2026-12-25 (the house is 23.31 / 52.32 / 90.49 million now); the figures below are from before.**

**v2's granite roof skin is 30% of the price of the house: $19.8M of $66.1M (middle, markups in).** It is 1,991 bars of 0.65 m2 with about 40 sawn faces each that stop inside the stone, on 4,166 small plates. v3's roof, plain lapped slabs, does the same job with six faces and a few straight saw cuts. This study puts v3's roof on v2.

## How
- **Slabs** 12 in thick, 5 ft 4 in wide, lapped 9 in, as long as from one rib to the next (9 to 14 ft). They show 4 ft 7 in, two of v2's courses, so the planks below stay as they are. Heaviest 5.7 t.
- **Rafter stones** over every rib, stepped, so that each slab lies flat on its own seat. A gutter 2 x 5/8 in runs down the middle of the seats, under the joint between two slabs, from ridge to eave: all granite.
- **Stubs**, four under each rafter stone, carry it through the insulation. The load goes straight into the ribs and no longer onto the middle of the planks.
- **Loose strips** in the slab joints, half keys that stop sliding, and strips that close the gap behind each slab's head (by the gables also up the slope), so that wind cannot blow through the laps.
- The ribs, planks, keys, insulation with its lapped and grooved boards, walls and piers stay.

## Price (`price.py`, v2's own price book)
| | roof skin | house |
|---|---|---|
| v2 now | $19.8M (7.7 to 35.9) | $66.1M (28.7 to 115.2) |
| slabs 12 in thick | $5.1M (2.2 to 9.4) | **$51.4M** (23.2 to 88.7) |
| slabs 9 in thick, as v3 | $4.4M (1.9 to 8.0) | $50.7M (22.9 to 87.3) |

**Saves about $14M**, after some $0.5M that we would keep for the hall's deeper eave, the chimney and the gables, which are not drawn yet. 8,132 roof stones become 3,862, 33 shapes become 13.

## Does it hold?
- **Rain:** the slabs lie at 37 degrees, so a lap holds back 137 mm of standing water. In v3's lap model (`concepts/v3_house/rain.py`) water is not blown over a 9 in lap until about 200 Pa stand across it; with the gap closed behind each head that takes more than the 1-in-50-year gust. v2's bars leak from 120 Pa at the hall step, 320 at the gables and 760 in the field, so the two are alike at their weak places and v2's bars are better in the field. Below both lies the same second line, v2's lapped and grooved glass boards.
- **Bending** (`concepts/v3_house/rules.py`, 13 ft clear): 10% of the strength for ever, 13% when 87 mm have weathered off, 23% then under 10,000-year snow (v2's rule: 20% for ever).
- **Weather:** 12 in keep 218 mm after 10,000 years at the average rate of bare granite outcrops, 87 mm. At the upper rate, 250 mm, they would be too thin after about 8,000 years; v2's 18 in bars would last. Rates measured on glacier-polished granite are 2 to 10 mm.
- **Weight:** 12 in slabs weigh a tenth less than the bars, so the thrust, earthquake and snow results should stay close. v2's block simulator counts the skin only as weight, and weight mattered little in its 60 what-if houses (`concepts/whole_house/README.md`). 9 in slabs weigh 30% less, and every one of them would have to be run again.

## Before anyone adopts it
1. The owner sees how it looks: broad steps of 4 ft 7 in instead of 2 ft 4 in (`picture.py`: `out/simple_skin/aerial.png`, `exterior_south.png`, `exterior_north.png`, each with v2 as it is now on the left).
2. v2's block simulator with the new roof: at rest, snow on one side, the seven earthquakes, a cracked slab.
3. The hall's deeper eave, the chimney and the gables drawn in stone.
4. A slab lap under a fan and a hose. The same test proves v3's roof.

## What drawing it showed (2026-12-25)
- **Gables:** the barge stones have to cover the ends of the sandstone planks, so they are 2 to 3 ft deep, not the 1.5 ft priced.
- **Hall eave:** its 7.5 ft does not divide into rows of 4 ft 7 in; three rows of 3 ft 10 in fit.
- **Chimney:** the new ridge sits about 1 ft lower, so the saddle stones round the chimney change.
- **Eaves:** strips that close the slot under the lowest slabs are drawn, not priced (in v3 they are about $12k before markups).
- **Tone:** a slab is ten times as big as a bar, so differences between stones show as patches. Sorting them by tone would calm it, as in v4's roof pictures.

These are meant to fit in the $0.5M kept for the undrawn parts; that has not been counted.

Not looked at: v2's wall skin ($5.1M).
