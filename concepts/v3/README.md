# v3 study: a house under a hill

**Goal** (owner, 2026-12-24): bring the house under C$10 million, "a usable space that's in line with a house of that expense", without giving up anything in the 10,000-year life. Nothing is off the table.

**Status:** turned down by the owner on 2026-12-24: v3 must stand free and look like a two-storey house (see `concepts/v3_house/`). Kept as a record. **Its price below is too low:** an independent review puts the C$9.995M at about C$11.25M (C$9.92M with the fit-out counted item by item). Not for construction: no engineer has checked it. Prices are planning ranges, not quotes.

## The house

Three stone vaults side by side on bare bedrock, under a planted hill. Each is 33 ft 8 in wide at the floor. The tall one in the middle is the great hall. The hill is the roof, the insulation and the weather skin, so the house needs neither v2's granite skin nor its gable roof, and there is no steel in it and no basement.

- **4,764 sq ft finished** on one level with a library loft: five bedrooms, five and a half baths, office, mudroom, laundry, pantry. A 142 sq ft plant room is extra.
- Great hall 33 ft 8 in x 26 ft 6 in under a 17 ft 5 in vault, with an arch of glass to the lake and a masonry heater whose fire is seen from both sides. Kitchen and dining 29 ft 10 in x 18 ft 2 in; main bedroom 29 ft 10 in x 15 ft 1 in.
- Every bedroom has a window to walk out of. Every room opens off a hall, as in v2.
- The vaults stay bare sandstone inside. Oak, wool, brushed silver metal; nothing gold.
- The hill is 184 ft from foot to foot and 22 ft 9 in high.

| Layer, from the top | Thickness | What it does |
|---|---|---|
| Meadow on stony soil | 12 in | keeps the drain from silting and the frost shallow |
| Clean rubble | 7 in | drains the rain off sideways |
| Granite flags, lapped like slates | 5 in | the roof |
| Puddled local clay | 3 in | closes the laps if the drain ever silts up |
| Expanded clay (fired, like brick) | 18 in at the crowns, more in the valleys | the insulation, light on the vaults |
| Lime, metakaolin and crushed brick render | 1 1/2 in | second line against water, and the air barrier |
| Quartz sandstone vault | 18 in | holds everything up, dry; lime only beds the stones |

The two ends are porches: separate granite rings, 7 in clear of the warm vaults, with a granite front wall on them and rough quarry blocks behind it that take the push of the hill. The glass stands in the 7 in joint, where the insulation is.

## What it costs

Priced with v2's own price book (`kit/costs.yaml`) and code, so the saving comes from the design. `kit/costs_v3.yaml` holds only what v2 never needed (light fill, flags, clay, rolling centres, a smaller plant).

| Middle estimate, C$ thousand | v2 | v3 |
|---|---|---|
| Granite and sandstone, cut and set, lime beds | 26,708 | 1,205 |
| Temporary works | 3,296 | 289 |
| Steel | 770 | 0 |
| Insulation, hill, floor base, basement floor | 1,153 | 571 |
| Excavation | 358 | 32 |
| Interior | 7,316 | 2,033 |
| Heating, cooling, water, septic, power | 4,170 | 1,422 |
| Windows, doors, walls in the arches | 946 | 646 |
| Site | 720 | 647 |
| Heater and chimney, bar, wine room, fence | 831 | 152 |
| General conditions, design, permits, contingency (43%) | 19,849 | 2,998 |
| **Total** | **66,117** | **9,995** |
| Finished floor, sq ft | 16,768 | 4,764 |
| Per sq ft | $3,943 | $2,098 |

- **Two measures.** The table uses v2's flat rate for the interior ($425 a sq ft in the middle), which includes framing, insulation and drywall that v3 does not have. Counted item by item from the plan (`fitout:` in `kit/costs_v3.yaml`), the interior is about $226 a sq ft and the house $8.6 million.
- Low to high: $4.7 to 16.6 million with the flat rate, $3.9 to 14.5 million counted.
- 930 priced stones of 16 shapes, against 24,732 of 247. 492 vault stones are one shape and its half.
- Land, tax and furniture are not in it, as in v2.

## Why it should last

What the numbers mean: 1x is Muskoka's code earthquake (1 in 2,475 years). 2.1x is about the 1 in 10,000 year one (an estimate), 3.15x half as much again. The simulator is v2's, stone by stone; the hill counts as weight and as moving mass, never as help, unless noted.

| What may happen | What was checked | Result |
|---|---|---|
| Standing | at rest, new; and with the porches worn back 250 mm | moves 3.0 mm; 4.4 mm |
| Earthquake, new | 2.1x, seven records | 20 to 34 mm, nothing falls |
| | 4.2x, seven records | up to about 125 mm, nothing falls |
| | 5.25x | up to 182 mm, nothing falls |
| | 6.3x | one record of seven brings down the east vault |
| | 7x, stones alone / with the fill's own weight pushing back | two of three records bring down a vault / all stand |
| Earthquake, worn 250 mm (the upper estimate for exposed granite in 10,000 years) | 2.1x and 3.15x, seven records | up to about 55 mm; up to 80 mm, nothing falls |
| Slippery joints | friction 0.5 instead of 0.6, at 3.15x | up to 70 mm |
| Snow | 5.5 kPa everywhere, on one half; 11 kPa drift in the middle | under 5 mm |
| Hill gone, dug out on one side, trenched, soaked | at rest; no hill and flanks gone also at 2.1x | under 8 mm; under 25 mm |
| Badly cut stones, 1/8 in out | at rest, with lime; without | bending 0.20 and 0.48 of strength (0.2 is the limit for 10,000 years) |
| One stone lost | every stone taken out in turn | at most 28 others come down, by the kitchen doors |
| Weathering | the vaults are warm, dry and never freeze; only granite is outside | 87 mm mean, 250 mm upper estimate on the fronts |
| Water dissolving the vaults | quartz sandstone instead of the pale dolostone first tried | 14 mm at worst (dolostone 491 mm) |
| Rain | 1 in 10,000 year hour; a 200 mm/h cloudburst | 8 mm and 15 mm deep over the flags, whose laps stand 25 mm |
| Drain blocked for good | clay and flags alone | 4 mm a year gets through, up to 200 mm a year if the clay behaves as badly as some landfill covers; it leaves by the valley drains |
| Frost | -35 C outside for good | vault backs stay above 17 C |

**What it needs from people.** The stones need nobody: they stand with no hill at all. The meadow does. Old farm-free slopes in the US Midwest lost a median 0.04 mm a year, 400 mm in 10,000 years, which is more than the 12 in of soil. Left alone, the hill ends as a stone mound whose rubble shows; topping up the soil every few centuries keeps the meadow.

**What v3 gives up against v2:** size (no theater, wine cellar, gym or attic), windows on the long sides (daylight comes from the two ends), and margin beyond any likely earthquake (v2 stood at 7x with two stones down; v3 stands to about 5x by its stones alone).

## Living in it

- **Heat:** 24 kW at -28 C, one 26 kW heat pump, four bores. The hill loses 153 W/K. Coldest inside surface 15.7 C at -35 C, well over the dew point.
- **Daylight** (mean daylight factor): great hall 3.8%, kitchen 3.7%, main bedroom 4.3%, other bedrooms about 2%, office 2.2%. Over 2% a room feels daylit.
- **Echo:** 1.7 s in the furnished great hall, 1.0 s with 50 m2 of wool felt or acoustic plaster, which the counted price includes.
- **Loft stair:** a spiral to Ontario's rules (9.8.4.5A): 676 mm clear between two handrails, treads 198 mm deep where it counts. As the loft's only way out it limits the loft to three people.

## Building it

1. Clean the rock, cut the notches for the foot stones, set the two inner walls and the feet.
2. Raise both wings together on two rolling centres, with struts across the hall.
3. Close the hall's vault on the same centres. All three now stand without the hill.
4. Porch rings, front walls, rough blocks; render; valleys, fill, clay, flags, rubble, soil. The hill may go on in any order, and a 20 t excavator may drive over the crowns.

One wing or the hall alone without struts falls (checked), so the struts are the one thing that must not be forgotten.

## Not settled

- No engineer has seen it. The vaults need one under any reading of the code.
- Every price marked ASSUMED in the two price books. Light fill, flags, the panel walls and the heater matter most for v3.
- How well a buried vault keeps its air barrier, and how the oak and glass ends meet the stone, are sketched, not detailed.
- The stone strengths, friction and long-term limit are v2's assumptions.
- Radon: a membrane under the floor and a fan are priced; the vaults rely on the render.

## Run it

From the repository root, with v2's Python environment (see the main README) and `WH_OUT=$PWD/out/v3`:

| Command | What it does |
|---|---|
| `python concepts/v3/plan.py` | rooms and rule checks |
| `python concepts/v3/quant.py` | quantities, price, low to high, other lengths |
| `python concepts/v3/blocks.py` | builds the stones and rests them (needs an NVIDIA card) |
| `PY=python sh concepts/v3/battery.sh` | every structural test, about 40 minutes |
| `python concepts/v3/hill.py heat`, `edge`, `water` | heat, frost and rain in the hill |
| `python concepts/v3/comfort.py` | daylight and echo |
| `python concepts/v3/draw.py` | plan, sections, elevations, cut from the same solids |
| `python concepts/v3/export.py`, then `blender -b -P concepts/v3/scene.py -- build summer` | the pictures' scene |
