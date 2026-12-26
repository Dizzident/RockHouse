# v2's price, counted

Until 2026-12-25 large parts of v2's price were flat allowances: so much a square foot for the rooms, a share of the stone work for scaffold and cranes, one sum for the grounds. Some things were not in it at all. Here all of these are counted item by item.
This changes neither the house nor its price book. The main README's price is this one.

**Counted, v2 comes to about C$48.9M** (range 22.2 to 84.1). With the flat allowances the same house reads C$53.7M (24.0 to 93.0). Canadian dollars before land and sales tax.

| Millions, middle estimate | Flat | Counted | Flat, with markups | Counted, with markups | Change |
|---|---|---|---|---|---|
| Rooms, at the finish of before 2026-12-25 | 7.28 | 3.27 (1.85 to 4.69) | 10.41 | 4.67 | -5.74 |
| Plainer finish in attic and basement | | -0.60 (-0.23 to -0.98) | | -0.86 | -0.86 |
| Never priced until now | 0 | 1.50 (0.85 to 2.15) | 0 | 2.15 | +2.15 |
| Scaffold and cranes | 2.21 | 1.19 (0.56 to 2.42) | 3.15 | 1.70 | -1.45 |
| Grounds | 0.63 | 1.42 (0.84 to 2.01) | 0.89 | 2.03 | +1.14 |

## Why the figures move
- **Rooms: less.** The flat rate was raised from a published price for whole houses, walls, windows and pipes included. v2 pays for those separately. The count comes to $169 a square foot of floor before the plainer finish; v3, counted the same way, to $223 in a much smaller house.
- **Never priced: more.** The two spiral stairs are $0.88M before markups, more than half of it. The rest: 240 ft of glass guards, twelve oak doors in the stone walls, sprinklers, tests of the roof stones, the way out of the basement.
- **Scaffold and cranes: less.** The price for setting a stone already pays for a crane and its operator. Over about 19 months of setting that covers nearly all of what two cranes cost. What is left is scaffold, a telehandler and its driver, moves, shelters and centres.
- **Grounds: more.** The drawn drive is 880 m2 of granite setts ($0.43M before markups), with a stone apron round the house and 5,700 m2 of lawn.

## What the owner chose on 2026-12-25
Middle estimate, with markups.

| Choice | Price | What it is |
|---|---|---|
| Plainer finish in attic and basement | -$0.9M | engineered oak, painted base, tiled showers in the attic, ordinary doors and lamps, painted walls in the theater, no built-in music |
| Windows from a maker's range | -$0.4M | wider frames, not stainless; the hall's three tall ones stay |
| One colour for all stone that shows | +$1.3M | the roof in first-choice granite, the same as the walls, not in granite refused for its colour |
| Turned down | | a gravel drive; sandstone refused for its colour; outer faces left as sawn |

## What would still save money, and what you would notice
Against the counted price of the house as chosen.

| Change | Saves | What you would see or miss |
|---|---|---|
| The plainer finish on main and second floors too | $1.4M | the same there: porcelain baths, shelves on brackets, no walk-in cooler or freezer; kitchen, stone walls and stone floors stay |
| Attic left as a shell for later | $0.8M | stairs, sprinklers and capped pipes are there; its bedrooms, baths, gym, studio, office and rec room are not |
| Plain spiral stairs | $0.9M | oak and brushed steel, not granite treads hung in curved glass |
| Battery for the essentials only | $0.9M | in a long power cut everything else runs only while the generator does |
| A plain masonry heater | $0.7M | no twisted column, sunken sofas or round stone room under it |
| Basement rooms left as stores | $0.5M | no theater, bar, wine rooms or lounge until later |
| Meadow, not lawn; no garden walls or gate | $0.3M | native grass and flowers up to the apron |
| Thin stone floors on timber joists | $0.3M | tiles with joints in hall, entry and kitchen, not 3 in slabs |

About C$0.3M of the first line is the allowance for network, sound and cameras.

## How sure this is
About a third of the counted dollars lean on a published price. The rest is estimated from its parts. These lines matter most and could be furthest off (before markups):
1. **The spiral stairs, $0.5M to 1.3M.** No maker has quoted the curved glass. At published prices it alone could cost $0.4M to 1.4M, not the $0.2M to 0.5M used here.
2. **Time on the site, $0.3M to 1.9M** for cranes, telehandler and scaffold. The hours for setting a stone are assumed. A trial wall would settle them.
3. **Granite setts, $0.25M to 0.6M.**
4. **The 3 in stone floor and the steel trays under it, $0.16M to 0.5M.** The trays are a note on a drawing; nobody has drawn or weighed them.
5. **Walls and ceilings, $0.4M to 0.7M.** They are painted drywall, as drawn. Lime plaster as in v3 would add $0.45M with markups.

- **The granite's price moves the total more than any line here.** The middle takes C$1,350 a m3 for first-choice blocks. If a quarry has an even grey that sells slowly, at C$700, the one colour costs about $0.15M instead of $1.3M.
- **Freight** is right as it stands, $95 a tonne: even grey granite from southern Quebec, about 700 km away, and sandstone from 100 km come to the same total.
- If the builder's general conditions already hold the telehandler, its driver, bins and cleaning, the count is about $0.6M too high (with markups).
- A third crew with its crane would shorten the work and save about $0.15M here.
- Lamps, network and sound, and taps and basins are still flat allowances in v2's price: about $1M together, with markups.
- Pipes, wiring and tests are not part of this count. At published prices the same work would cost about $0.3M less (with markups).
- Not in any version's price: loose furniture, blinds, lightning protection, sales tax, a separate line for the builder's fee.

## Files
- `python concepts/v2_count/count.py [bill.json]` prints every line, the totals, the savings, the schedule and the checks in under a second. Default bill: `out/v2/bill.json`.
- `measure.py` takes areas from the built model into `areas.json`, on the model of before 2026-12-25: the rows count that finish, and the plainer one is then taken off. They agree with the plan within about 2% for the inner walls; floors differ by up to 7%, because of the stair wells, the pit and the window landings.
- Prices found nowhere else, with their sources: `kit/costs_v2_count.yaml`.
