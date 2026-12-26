# Moving the house to the site

Brought up to date 2026-12-25 for the roof of bay-long bars (19,352 stones, 134,782 ft3). All money is Canadian dollars. Distances are one way, by road. The empty trip home is always paid for.
Most prices are ASSUMED or come from a provincial rate schedule. None is a quote.

## The answer

- **About 13,400 tonnes have to come in, in about 444 truckloads.** The shell's stone is 9,661 t of that, in 293 loads.
- **Each km of distance adds about $2,700 for everything** ($2,000 to $3,700), or $1,790 for the shell's stone alone ($1,310 to $2,460).
- **Rule for the total:** $399,000 + $2,710 x km. For the shell's stone alone: $287,000 + $1,790 x km. It holds from about 45 km. Nearer than that, the trucker's minimum charge takes over.
- **Distance matters less than you would think.** Loading, chaining and unloading cost as much as about 150 km of road.
- **Deliveries can stay just ahead of the masons.** Two crews set about 24 t a working day. That needs about 7 truckloads every 10 working days. Outside spring, the site holds about 100 t, or 5 working days of stone.
- **Spring is the exception.** Local roads drop to about half loads from March to late May. The plan brings in about 1,560 t by the end of February to work through it, most of it roof and the last planks.
- **248 roof stones are too heavy for the telehandler** (4.9 and 5.4 t). The site crane takes them off the truck.

| One-way km | Everything, low | **Everything, mid** | Everything, high | Shell stone only, mid | Shell stone, $ a tonne, mid (low to high) |
|---|---|---|---|---|---|
| 25 | $320,000 | **$509,000** | $773,000 | $361,000 | $37 (24 to 57) |
| 50 | $344,000 | **$530,000** | $849,000 | $373,000 | $39 (25 to 62) |
| 100 | $446,000 | **$669,000** | $1,041,000 | $466,000 | $48 (32 to 75) |
| 200 | $636,000 | **$927,000** | $1,394,000 | $631,000 | $65 (45 to 99) |

The table puts every supplier at the same distance. If the quarry and the other suppliers differ, use the shell-stone rule for the quarry, and $112,000 + $920 x km for the rest.

These are haulage and lifting on and off the truck. They leave out the money tied up in stone on site, the rock hauled away, permits, tax and the builder's markups.

## What the new roof changes

The roof of 36 in bars is now 441 bars up to 10 ft long, four plates under most of them. Same program, same inputs, old bill against new:

| | 36 in bars | Bay-long bars |
|---|---|---|
| Pieces to set | 24,814 | 19,434 |
| Crew hours, with the steel and the frame moves | 6,056 | 5,522 |
| Working days, two crews | 446 | 406 |
| Last stone set | 2029-06-28 | 2029-05-02 |
| Truckloads of stone, steel and glass | 327 | 319 |
| Trucks and lifting, 100 km | $517,000 | $505,000 |
| The same with the money tied up | $601,000 | $577,000 |
| Roof stage, loads a week | 5 | 9 |
| Busiest week, loads | 13 | 17 |
| Most stock on site | 912 t | 1,561 t |
| Yard at its fullest (limit 2,500 m2) | 2,081 m2 | 2,402 m2 |

**It still fits:** the same two crews, two quad flatbeds, one tridem and a van. The roof goes on in half the weeks, so its stone arrives twice as fast, and the yard comes within 100 m2 of full just after February.

## Worst things to ship, and what to do

At 100 km, mid prices, each shipped only with its own kind.

| Rank | What | $ a tonne | $ a m3 | Share of its price | Why | Remedy |
|---|---|---|---|---|---|---|
| 1 | Small odd lots: firebrick and doors for the heater, guards, lime, oak doors | 570 to 1,290 | - | - | One truck for 1 to 3 t | Never send a truck for these. Put them on a stone truck or a van that is coming anyway |
| 2 | Cellular glass, 113 t | 193 | 25 | 2% | A van is full at about 8 t. It could carry 26 | Use tall vans. Order whole vans. Its maker may be far away: get that freight quoted |
| 3 | Battery, fit-out, windows | 135 to 170 | 19 to 78 | small | Bulky or fragile | Share vans |
| 4 | Floor steel, 70 t | 89 | 697 | 1% | Beams 15.7 m long, and wide rings | Bolt the rings (below). Fill gaps with small steel |
| 5 | Verge bars, 54 stones | 58 | 156 | 0.8% | L shape, one layer deep | Nest them in pairs, or carry them on top of block loads |
| 6 | Thin plates, baffles, ties | 43 to 54 | 123 to 160 | under 1% | They break; they are easy to lose | Crates of up to 1 t, in setting order, with spares. Cheap to ship once crated |
| 7 | Ordinary blocks, ribs, planks, roof bars | 43 to 53 | 101 to 124 | 2 to 6% | They fill the truck by weight | Nothing to fix |
| - | Footings | 43 | 116 | 4% | The stone is cheap, so the truck is a bigger share | Take footings from the nearest quarry |

- **The long roof bars ride two high**, each on two bearers (ASSUMED, `long_bar` in `inputs.yaml`). Weight sets the load, not height: seven of the 4.9 and 5.4 t stones on a quad (35.9 t), six on a tridem (30.5 t), three in spring. In one layer a quad's deck holds only four, about 21 t. Two high stand 1.15 m of the 2.65 m allowed.
- **Heavy stones at the site:** the 248 stones of 4.9 and 5.4 t (1,286 t) are over the telehandler's ASSUMED 4.5 t. The site crane lifts them off the truck, into a yard within its reach. `plan.py` counts 10 minutes of crew time each for it, 42 hours in all. The heaviest, 5.44 t, is 5.98 t with slings against the 6 t a 60 t crane lifts at 19 m: **20 kg to spare**, too little. **Hire an 80 US ton crane.** By its published chart a [Grove RT880E](https://www.maximcrane.com/wp-content/uploads/2023/06/RT880-Product-Guide.pdf) with 110 ft of boom lifts 7.1 t at 19 m, 6.6 t below its hook block: 0.6 t to spare. A 65 US ton one ([Link-Belt RTC-8065 II](https://www.linkbelt.com/wp-content/uploads/2024/01/rt8065iit.pdf)) lifts 5.5 t there, less than the bar with its slings. The 19 m reach is ASSUMED; the chart of the crane that is really hired must confirm it.
- **Oversize:** no stone is too long, wide or high for a truck: the longest roof bar is 3.25 m long and 2.16 m wide as it lies. Four welded steel floor rings are 3.46 m wide; a truck may be 2.6 m. The plan ships them as **bolted halves, which is a change to the design**. Otherwise each needs a permit.
- **The longest beams (15.7 m)** just fit a 53 ft trailer (16.2 m is the limit).

### Where the stone is cut matters more than the distance

About 2.40 t of raw block goes into 1 t of finished stone, at the yields in `kit/stones.yaml`.

| Cut where | Tonnes hauled | Haulage at 100 km | $ a finished tonne |
|---|---|---|---|
| **At the quarry** | 9,700 | **$433,000** | **$45** |
| On site, waste tipped 15 km away | 36,600 | $1,228,000 | $127 |
| In a town shop 60 km from the quarry | 32,800 | $1,300,000 | $135 |

**Cut at the quarry.** It saves about $790,000 or more in trucking, and the waste stays where it can be crushed and sold.

### The rock you dig out

- Digging the basement makes about 7,400 t of rock and soil. That is about 198 loads out and $112,000 at 15 km. It is nearly as heavy as the stone coming in. `kit/costs.yaml` already has haul in its excavation price, so it is not in my totals.
- The site needs about 1,430 t of clear stone and road base. **Crush the blasted rock on site for it.** At 100 km that saves about 39 loads in ($39,000) and 38 out ($22,000), less the crusher. The engineer must accept the rock.

## The freight price already in the cost file

`kit/costs.yaml` has $40 to $150 a tonne, "quarry to plant to site", or about $918,000 at mid.

- **It is too high if the stone is cut at the quarry.** At 100 km I get $32 to $75, mid $48. Its $95 mid matches a quarry about 350 km away.
- **It is about right if the stone is cut in a town shop:** $135 at mid. But it is multiplied by finished tonnes only, so it hides why.
- **My suggestion:** use $30 + $0.18 x km a finished tonne at mid, for stone cut at the quarry. At 100 km that takes about $450,000 off the mid price before markups. I have not changed the file.

## What the planning program does

`plan.py` packs all 19,434 real pieces (19,352 stones and 82 steel members) into loads and dates each load. It takes about 20 seconds.

| Way of doing it, 100 km (stone, steel, cellular glass) | Loads | Trucks | Money tied up and second moves | Total | Yard at its fullest |
|---|---|---|---|---|---|
| **This plan** | 319 | $505,000 | $72,000 | **$577,000** | 2,402 m2 |
| Full trucks in build order, at the last moment, half loads in spring | 393 | $624,000 | $36,000 | $660,000 | 368 m2 |
| Full trucks one family at a time, before each is needed | 310 | $492,000 | $625,000 | $1,117,000 | 5,565 m2 |
| A truck a day from each source with only that day's stone | 880 | $1,379,000 | $18,000 | $1,397,000 | 302 m2 |

- **Against the best simple way it saves $83,000 (13%).** The simple ways also break the four-loads-a-day limit.
- Family by family needs 75 trucks in one day, so nobody could do it.
- **It is a good answer, not a proven best one.** No plan can cost less than $511,000; this one is 13% above that.
- In normal weeks the load order follows the setting order. In a stack, the piece needed first is on top.

![Stock on site against setting](results/stock.png)

### Trucks to keep pace, by stage

Two crews, 100 km. `results/rates.csv` has it by stage and truck.

| Stage | Tonnes a week | Truckloads a week, about |
|---|---|---|
| Footings | 234 | 7 |
| Basement walls and floors | 100 | 3 to 4 |
| Main floor | 80 | 2 to 3 |
| Second floor, springers | 80 | 3 |
| Ribs, planks, gables | 120 | 4 |
| Roof bars | 226 | 9 |

**Three trucks are enough: two quad flatbeds and one tridem, plus a van now and then.** The busiest week, the one of 2029-02-12, has 17 loads. With one quad the plan cannot keep pace.

### What changes the plan

| Change | Loads | Trucks + money tied up | Last stone set | Most stock |
|---|---|---|---|---|
| As planned | 319 | $577,000 | 2029-05-02 | 1,561 t |
| 1 crew | 308 | $555,000 | 2031-04-10 | 584 t |
| 3 crews | 307 | $532,000 | 2028-08-18 | 1,549 t |
| No winter stop | 305 | $532,000 | 2029-01-05 | 1,076 t |
| **A road with no spring limit** | 303 | $508,000 | 2029-05-02 | 200 t |
| Yard of 1,000 m2, not 2,500 (three quads) | 352 | $606,000 | 2029-05-02 | 906 t |
| Stone lands 10 days ahead, not 3 | 332 | $630,000 | 2029-05-02 | 1,487 t |
| No charge for money tied up | 310 | $498,000 | 2029-05-02 | 1,608 t |

**Ask first whether the lot's road has the spring limit.** If not, the February stockpile is not needed. Failing that, start just after the limit lifts.

## How long the stone takes

- `kit/costs.yaml` gives 0.20 to 0.45 crew hours a piece plus 0.10 to 0.20 a tonne. I used the middle.
- 5,276 hours of setting stone + 76 for the floor steel (ASSUMED) + 128 to move the rib frame eight times + 42 to unload the heavy bars = **5,522 crew hours**.
- 2 crews x 8 hours x 85% (weather, ASSUMED) = 13.6 crew hours a day. 5,522 / 13.6 = **406 working days**.
- With no setting in January and February (ASSUMED), that is June 2027 to May 2029. **This means two crews of four and two cranes.** The start date is only an example.
- **Is the rate fair?** It is about 11 full-size stones a crew each day. A maker of large precast wall blocks quotes [28 to 56 m2 of wall a day](https://www.redi-rock.com/knowledge-hub/faq-cost-construction-efficiency/), which is 52 to 104 of its blocks. One [five-person crew set 245 in about two long days](https://www.redi-rock.com/case-studies/fast-retaining-wall-installation/). Ours is 5 to 9 times slower. These are close-fitting dry joints, so slower is right, but the gap means the rate needs a trial wall.
- I found no published modern rate for setting cut stone by crane.

## What has to be moved

| Group | Tonnes | Loads | Where the number comes from |
|---|---|---|---|
| Shell stone: granite 5,393, sandstone 4,267 | 9,661 | 293 | Model, piece by piece. Matches the bill |
| Floor steel | 70 | 8 | Model |
| Cellular glass, 3% spare | 113 | 18 | Volume from the bill, density from the maker |
| **Stone the bill leaves out:** basement floor, flags, drain channels, treads | 586 | 18 | Areas from the model; some thicknesses ASSUMED |
| Heater, round room, bar and wine room | 220 | 10 | Bill volumes |
| Imported fill: septic bed, clear stone, road and crane base | 2,139 | 58 | Areas from the model; depths ASSUMED. The road base (900 t) is a guess |
| Floors, drywall, kitchen, furniture | 168 | 10 | Areas from the bill; weights ASSUMED |
| Windows and doors | 23 | 3 | Areas and counts from the bill; weights ASSUMED |
| Services: battery, pumps, bores, tanks | 176 | 9 | Sizes from the bill; weights ASSUMED |
| Support frame, scaffold, cranes and machines in and out | 410 | 16 | 8 t frame from `concepts/allstone`; the rest ASSUMED |
| Lime and mortar | 3 | 1 | ASSUMED: the house is laid dry |

**A gap in the bill:** the basement floor is drawn as 12 in of stone over the glass, about 420 t. The bill of stones does not have it, so the cost model does not price it.
The details are in `results/takeoff.csv`.

## Trucks and rules used

| Truck | Legal gross | Load it carries | In spring | Cost of a round trip, 100 km |
|---|---|---|---|---|
| Quad flatbed, 7 axles | 55.5 t | 37 t | 16.5 t | $1,593 |
| Tridem flatbed, 6 axles | 47.5 t | 30.5 t | 13 t | $1,565 |
| Four-axle truck with its own crane | 28.6 t | 13.6 t | 5 t | $1,762 |
| 53 ft van | 41.5 t | 26 t, usually full by volume | 9.7 t | $1,496 |
| Quad dump trailer | 55.5 t | 37.5 t | 17 t | $992 |

- **Axle and size limits:** [Ontario's guide to vehicle weights and dimensions, January 2024](https://cdn.ymaws.com/www.ctea.ca/resource/resmgr/docs/mto_spif/2024_ontario_vwd_public_guid.pdf). The gross weights are my sums of its axle limits. Empty weights are ASSUMED.
- **Spring limit:** 5 t an axle. [Township of Muskoka Lakes, March 1 to May 25 in 2026](https://www.muskokalakes.ca/our-community/roads-and-sidewalks/reduced-load-period/). [Gravenhurst](https://www.gravenhurst.ca/living-here/roads-and-sidewalks/reduced-load-period-and-permits/) has the same limit on its own roads and lists exempt ones.
- **Tying down:** chains must be rated for at least half the load ([National Safety Code Standard 10](https://cvse.ca/nacs/NSC_10_Cargo%20Securement.pdf)). A full stone load needs about seven.
- **Truck cost an hour:** [Ontario's equipment rental schedule, draft of July 2026](https://tcp.mto.gov.on.ca/sites/default/files/2026-05/OPSS.PROV%20127%20-%20Jul%202026-Clean.pdf), fuel included, plus an ASSUMED driver at $45 to $70 an hour.
- **Per tonne-km, shell stone at mid:** $0.19 for the road alone ($0.14 to $0.26), or $0.48 with loading spread over 100 km. By weight it is the same for granite and sandstone. At 100 km all in: cellular glass about $1.93, steel $0.89, fill $0.28.
- **Cross-check:** Nova Scotia's [2025 gravel rates](https://truckersassociationns.squarespace.com/s/Truck-Rates-2025.pdf) work out to $0.23 a tonne-km between 100 and 200 km. That is close to my high case, so **the per-km rate may be low**.
- **Carbon:** about 0.058 kg CO2e a tonne-km with the empty trip, or 56 t for the shell's stone at 100 km. From the UK government's 2026 factors for trucks over 33 t, with 20% added for heavier Ontario trucks (ASSUMED).

## What is uncertain

1. **No trucker has quoted.** Hours to load and unload matter most: they set about 60% of the stone's cost at 100 km. One quote from a flatbed firm would fix this.
2. **The quarry is not chosen.** The program lets granite and sandstone come from different places.
3. **The lot's road.** Can a 23 m truck get in and turn? If not, everything is moved again from a yard nearby. That is not priced.
4. **Setting rate and crews.** They change the dates a lot and the trucking little.
5. **Stacking and empty weights** are my assumptions. A lighter trailer carries more.
6. **Not modelled:** axle-by-axle balance, permits, truck breakdowns, broken stones, sales tax, returning pallets. The 125 loads of other goods follow a simple rule, not the optimizer.
7. **Money tied up** is charged at 6% a year on the cut stone's price (ASSUMED). With no such charge the total is $498,000.
8. **Ontario's own regulation page** was not read directly; I used the ministry's guide. Several web pages gave no usable flatbed price per km.

## Checks

`plan.py` stops if any of these fails. All pass.

- Every piece is delivered exactly once, at least 3 truck days before it is set.
- No load is over its weight, its deck or its height, spring limit included. Every load is laid out on its deck; nothing overlaps.
- Stock never goes below zero. The yard, the trucks of each kind and the four-loads-a-day limit hold.
- The 19,352 stones and their volume (134,782 ft3) match the bill.
- In 15,652 places where one stone sits flat on another, the lower one is set first.

`test_plan.py` checks the written files again, separately, and the list-of-pieces mode. All six tests pass.

## Use the program

```
P=.venv/bin/python
$P concepts/transport/plan.py                                   # this house, about 20 s, writes results/
$P concepts/transport/plan.py --finish 2028-10-31               # work back from a date: crews and trucks needed
$P concepts/transport/plan.py --trucks quad=1,van=1             # what gives if that is all there is
$P concepts/transport/plan.py --pieces my_pieces.csv --km 60    # another building; copy example_pieces.csv
$P concepts/transport/plan.py --help                            # every option
$P concepts/transport/report.py [--sensitivity]                 # distances and comparisons; one change at a time
$P -m pytest concepts/transport/test_plan.py
```

- **Pieces list:** one row a kind: code, count, weight, length, width, height, stage, build order, fragile, stackable, source. Kilograms and metres, or pounds, feet and inches, by the column name.
- **Trucks:** `inputs.yaml` holds each truck's legal weight, empty weight, deck, cost and how many there are. Distances, crews, dates, yard and prices are there too.
- **Results:** `rates.csv` (trucks a week by stage), `loads.csv`, `load_pieces.csv` (every piece and its place on the deck), `days.csv`, `summary.json`, `stock.png`.
