# calc-cost: cost, quantities and consistency

No UNSAFE finding: nothing here flips a structural check. The bill matches the model. The cost total is less certain than it looks, and the README quotes three different totals. Nothing in the repo was changed.

## A. Cost and quantities

### C1. WRONG (high confidence): sliver faces are priced as positioned cuts
`rockhouse/bill.py:71` (`cuts`), `rockhouse/cost.py:64`
- `cuts()` counts every mesh facet. Roof bar RF has 55 facets but only 32 distinct planes over 2 in2; some charged facets are 0.02 to 2 in2.
- The new drip and wash kerfs (commit 249a466) took RF from 24 to 42 positioned faces. 18 x $95 mid = about $1,700 a bar, on 1,782 bars = about $3.0M direct.
- Counting distinct planes over 2 in2: 46,850 positioned faces, not 104,876.
- Totals become $23.9M / $53.4M / $92.2M, against $27.0M / $62.0M / $107.7M.
- Fix: count one cut per plane (or per kerf) and drop slivers.

### C2. WRONG (high): three totals in the README

| Source | Low | Mid | High |
|---|---|---|---|
| Cost section, line 200 | $25.1M | $56.7M | $98.1M |
| Earthquake table, line 214 | $27M | $63M | - |
| Services, line 155 | - | about $62.2M | - |
| Code today | $27.0M | $62.0M | $107.7M |

- The bill at commit d7864d8 reproduces line 200 exactly (25.11 / 56.66 / 98.09). The later water-detail commit added $5.3M mid with `costs.yaml` unchanged. The README does not say so. C1 inflates that rise.

### C3. GAP (high that they are absent; amounts are my estimates)
Neither priced nor listed as excluded:
- HST at 13%: about $8M on the mid total. Contractor's profit, escalation and winter work are not named either.
- Two spiral stairs (144 granite fins, about 360 ft of glass helix, newels, rods): $0.35-0.8M direct.
- Floor guards: the model has 279 ft, 39 ft is priced; the other 240 ft at $500-1,100 = $0.12-0.26M direct.
- Basement floor stone, 12 in thick: about 5,300 ft3 (150 m3) at the file's own $1,500-4,000/m3 = $0.23-0.60M direct, unless the finish allowance is meant to cover it.
- Drain outlets, relief shafts and lids, areaway excavation and its guard: no line, not estimated.
- Without HST, the estimated items come to about $1.9M mid with markups (x 1.43).

### C4. WRONG, small (high): `bill.py`, `rest()`
- Wall glass leaves out both gable triangles: 949 ft3 = 27 m3 x $1,150 = about $31k mid.
- The dig stops at -16 ft, but strip footings go to -18 ft (about 2,280 ft2 x 2 ft = 4,560 ft3). Pier footings outside the dig (1,552 ft2 x 2.25 ft = 3,490 ft3) are also missed. Together about 8,000 ft3 of rock on 89,200 (9%).

### C5. WEAK (medium): v2 against v1
- v2 is cheaper per finished ft2: $3,695 against $6,433 mid (-43%).
- The two bills differ in scope and in how faces are counted. With v1's scope and face rule, all prime stone and all duplex steel, v2 is $4,243 (-34%). The conclusion holds; the margin is overstated.
- Area is net room area, the same basis in both; it includes the stair wells.

### C6. WEAK (medium): reject yield
- Cutting only one stone type from each 1.5 x 1.0 x 0.8 m block gives 48% for granite and 39% for sandstone. The low case assumes 45% and 50%, the high case 30% and 35%. The sandstone low case is optimistic; mixing types in a block would help.
- About 4,400 such blocks are needed. The cost effect is small.

### C7. WEAK: earthquake premiums (README 214-223)
- I found no calculation in the repo for the 10-30% premiums, the 0.183 g for 9 ft piers, or the $0.7M / $1.7M. My rough mid figure for deeper piers and longer eaves is $1.1-1.3M, so theirs is plausible.

### Confirmed
- A fresh in-memory bill gives 20,891 stones, 203 types and 552.7 ft3 of steel, as in `out/v2/bill.json`. The non-piece quantities also match, except roof trims: 33 in the bill, 31 now. This re-ran the project's own generator; it is not an independent rebuild.
- By my own arithmetic: steel 51.9 t duplex and 70.2 t galvanized; reject share 63.0% by volume; main excavation box 89,237 ft3 of rock; markups 1.28 / 1.43 / 1.59.
- "Raw stone is only about a tenth of the direct cost" (README 206) is really 7-9%.

## B. Stale or contradictory numbers

### README

| Line | Says | Now |
|---|---|---|
| 9, 203, 314 | 200 types | 203 |
| 15 | 40 sheets | PDF has 41 pages |
| 17 | 173 checks | 236 |
| 29 | 16,586 sq ft finished | 16,768 |
| 29 | basement 2,476, main 5,107, second 3,898 (attic 5,105 is right) | 2,502, 5,122, 4,039 |
| 29 | 2,737 sq ft unfinished | 2,617 |
| 41 | bedroom 421, ensuite 226, closet 99 sq ft | 442, 234, 82 |
| 61 | soapstone column 15.3 t | 16.0 t |
| 106 | column and flue rock at 0.68 g | 0.703 g |
| 107 | yoke 0.61 MPa | 0.636 MPa |
| 108 | round wall bears 198 kPa | 217 kPa |
| 108 | arch factor 2.4 half unloaded | 2.23 |
| 109 | ring beam 0.97 MPa "between piers" | 0.30 MPa over each arch; the piers are gone |
| 131 | 60.6 kW design heat load | 61.5 kW |
| 131 | 58.4 kW in the envelope calc | 59.3 kW (line 254 says about 59) |
| 131 | 56.4 kW at 1.0 ACH50 | 57.3 kW |
| 132 | 3.2 kW latent | 3.3 kW |
| 133 | 14 bores | 15 |
| 135-136 | fan-coils also in the laundry and bedroom 4 | neither; hall, kitchen, theater, lobby, plus the plant room unit heater |
| 137 | 347 L/s in summer | 348 |
| 141 | CEC load 198 A | 193 A |
| 142 | battery 2,026 kWh, 126 modules | 2,042 kWh, 127 modules |
| 147 | essentials battery $0.12-0.33M, scaled from 161 kWh | $0.11-0.28M at 225 kWh |
| 155 | mid about $62.2M | $62.0M |
| 196 | 29% split faces | 25% (also 25% at commit d7864d8) |
| 200 | $25.1M / $56.7M / $98.1M | $27.0M / $62.0M / $107.7M |
| 203 | 20,871 stones | 20,891 |
| 214 | $63M mid | $62.0M |
| 230 | wing rib 0.152 g | 0.151 g (line 223 says 0.151) |
| 231 | 0.149 g with every hook lost | 0.148 g |
| 233 | rib safety factors 1.75-2.02 without earthquake | 1.87-2.07 in the report's table |
| 313 | 21,218 pieces in build mode | 20,995 in `out/pieces/pieces.json`; the bill gives 21,015 with steel |

Lines 114 (heater), 153 (services) and 200-201 (quarry-waste saving) give cost changes as of their dates. I did not re-derive them, except line 200's totals.

### Drawings PDF
- The cover says 20,891 stones of 198 types; ST-106 says 203 types.
- One schedule says 20,874 stones "in all"; that leaves out the 17 heater stack stones.
- Floor areas on the cover match the model.

### Calculation report PDF
- Section 8 says the heater has "nine piers". It is now a round wall and one hearth pier.
- The thrust table uses 9 and 12 ft bays; the model has 10 and 13. The report says so and puts the effect under 0.01. I did not check that.
- Checks 93 and 101 pass against a 143 mm gust head. The README (178-179) says the whole roof joint leaks at 48 mm in the field, 33 at the gables, 12.5 at the hall step. The report should say so beside check 93.
- Its check count (236), areas, stone counts and types match the code.

## C. README claims with no check behind them (main gap list)

None of these is among the 236 checks. "Study only" means there is a script in `concepts/`.

| # | Claim | README line | Status |
|---|---|---|---|
| 1 | Spiral stairs: fins hung from rods, crown ring, newel | 33, 246 | nothing found; README asks for an engineer |
| 2 | Glass guards and their fixings | 33, 36, 89 | their weight is used as a load; the guards are not checked |
| 3 | Areaway walls as retaining walls, and the areaway drain | 185, 245 | nothing found |
| 4 | Two gravity drains: capacity, fall, silting | 184, 240, 271 | nothing found |
| 5 | Stone alone holds to Sa(0.2) 0.22 g; 1-in-10,000-year demand 0.23-0.26 g | 212, 216, 260 | rib check in g exists; no hazard calculation found |
| 6 | Regional earthquake multiples and cost premiums | 218-221 | marked UNCONFIRMED / JUDGMENT |
| 7 | 9 ft wing piers reach 0.183 g; $0.7M / $1.7M | 223 | no calculation found |
| 8 | "Gables and cross walls help" in an earthquake with no steel | 232 | not calculated; gable in wind is checked (72) |
| 9 | Planks settle about 10 mm onto the ribs if the steel is lost | 177 | no check of the drop or its impact |
| 10 | Snow slide about 5 ft deep, up to 20 ft out | 269 | study only |
| 11 | Hall eave planks need 6.9 MPa rupture strength | 270 | study only |
| 12 | Whole roof joint leaks at 48 / 33 / 12.5 mm; no margin at 10,000 years | 179, 186, 265 | study only |
| 13 | Fire exit from attic and basement | 244-247 | left to the designer; only bedroom windows are checked |
| 14 | Life of the stainless roof frame and galvanized floors | 198-199, 237 | no corrosion or life estimate found |
| 15 | Reject stone is as strong as prime stone once sounded | 192-195, 207 | assumed; README says no threshold was found |
| 16 | Fully composite rib would reach about 0.19 g | 232 | not among the checks |
| 17 | Loose ridge strips bear about 19 kPa on the glass | 275 | not among the checks |

The search was by keyword through `rockhouse/calcs`, the check list and, for some items, `docs` and `concepts`. "Nothing found" is not proof that no note exists elsewhere.

## Not reached
- Stone volumes rebuilt independently from wall areas.
- Market checks of the unit rates, nearly all marked ASSUMED in `kit/costs.yaml`.
- README figures for landscape, Unreal and texture detail, and heater dimensions and clearances beyond those listed.
- Every dimension on the drawings.

Scripts: `a.py`, `b.py`, `c.py`, `d.py`, `fresh.py` in this folder.
