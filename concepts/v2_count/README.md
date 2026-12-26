# v2's price, counted

Large parts of v2's price are flat allowances: so much a square foot for the rooms, a share of the stone work for scaffold and cranes, one sum for the grounds. Some things are not in it at all. Here all of these are counted item by item, at the finish v2 has now.
This is a study: it changes neither the house nor its price book. The main README names both prices.

**Counted, v2 comes to about C$48.9M instead of 52.6M** (range 22.0 to 84.2; today 23.4 to 91.2). Canadian dollars before sales tax, with the roof of 2026-12-25.

| Millions, middle estimate | Today | Counted | Today, with markups | Counted, with markups | Change |
|---|---|---|---|---|---|
| Rooms | 7.28 | 3.27 (1.85 to 4.69) | 10.41 | 4.67 | -5.74 |
| Never priced until now | 0 | 1.50 (0.85 to 2.15) | 0 | 2.15 | +2.15 |
| Scaffold and cranes | 2.10 | 1.19 (0.56 to 2.42) | 3.00 | 1.70 | -1.30 |
| Grounds | 0.63 | 1.42 (0.84 to 2.01) | 0.89 | 2.03 | +1.14 |

## Why the figures move
- **Rooms: less.** The flat rate was raised from a published price for whole houses, walls, windows and pipes included. v2 pays for those separately. The count comes to $169 a square foot of floor; v3, counted the same way, to $223 in a much smaller house.
- **Never priced: more.** The two spiral stairs are $0.88M before markups, more than half of it. The rest: 240 ft of glass guards, twelve oak doors in the stone walls, sprinklers, tests of the roof stones, the way out of the basement.
- **Scaffold and cranes: less.** The price for setting a stone already pays for a crane and its operator. Over about 19 months of setting that covers nearly all of what two cranes cost. What is left is scaffold, a telehandler and its driver, moves, shelters and centres.
- **Grounds: more.** The drawn drive is 880 m2 of granite setts ($0.43M before markups), with a stone apron round the house and 5,700 m2 of lawn.

## What would save money, and what you would notice
Middle estimate against the counted price, with markups. The lines overlap, so they do not add up.

| Change | Saves | What you would see or miss |
|---|---|---|
| a. v4's finish in attic and basement only | $0.9M | engineered oak, painted base, tiled showers in the attic, ordinary doors and lamps, a plainer theater, no built-in music |
| b. v4's finish in the whole house | $2.3M | the same everywhere, porcelain baths, shelves on brackets, no walk-in cooler or freezer; kitchen, stone walls and stone floors stay |
| c. Attic left as a shell for later | $1.4M | stairs, sprinklers and capped pipes are there; its bedrooms, baths, gym, studio, office and rec room are not |
| b and c together | $3.0M | |
| Plain spiral stairs | $0.9M | oak and brushed steel, not granite treads hung in curved glass |
| Battery for the essentials only | $0.9M | in a long power cut everything else runs only while the generator does |
| Basement rooms left as stores | $0.7M | no theater, bar, wine rooms or lounge until later |
| A plain masonry heater | $0.7M | no twisted column, sunken sofas or round stone room under it |
| Gravel drive, not setts | $0.7M | ruts, and raking after the snow plough |
| Windows from a maker's range | $0.4M | wider frames, not stainless; the hall's three stay |
| Meadow, not lawn; no garden walls or gate | $0.3M | native grass and flowers up to the apron |
| Thin stone floors on timber joists | $0.3M | tiles with joints in hall, entry and kitchen, not 3 in slabs |

About half a million of line b is the allowance for network, sound and cameras. Apart from the theater, the drawings show no sound or camera system.

## How sure this is
About a third of the counted dollars lean on a published price. The rest is estimated from its parts. These lines matter most and could be furthest off (before markups):
1. **The spiral stairs, $0.5M to 1.3M.** No maker has quoted the curved glass. At published prices it alone could cost $0.4M to 1.4M, not the $0.2M to 0.5M used here.
2. **Time on the site, $0.3M to 1.9M** for cranes, telehandler and scaffold. The hours for setting a stone are assumed. A trial wall would settle them.
3. **Granite setts, $0.25M to 0.6M.**
4. **The 3 in stone floor and the steel trays under it, $0.16M to 0.5M.** The trays are a note on a drawing; nobody has drawn or weighed them.
5. **Walls and ceilings, $0.4M to 0.7M.** They are painted drywall, as drawn. Lime plaster as in v3 would add $0.45M with markups.

- If the builder's general conditions already hold the telehandler, its driver, bins and cleaning, the count is about $0.6M too high (with markups).
- A third crew with its crane would shorten the work and save about $0.15M here.
- Lamps, network and sound, and taps and basins are still flat allowances in v2's price: $1.3M together, with markups.
- Pipes, wiring and tests are not part of this count. At published prices the same work would cost about $0.3M less (with markups).
- Not in any version's price: loose furniture, blinds, lightning protection, sales tax, a separate line for the builder's fee.

## Files
- `python concepts/v2_count/count.py [bill.json]` prints every line, the totals, the savings, the schedule and the checks in under a second. Default bill: `out/v2/bill.json`.
- `measure.py` takes areas from the built model into `areas.json`. They agree with the plan within about 2% for the inner walls; floors differ by up to 7%, because of the stair wells, the pit and the window landings.
- Prices found nowhere else, with their sources: `kit/costs_v2_count.yaml`.
