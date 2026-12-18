# Kit research: fewer stone shapes, less machining per piece

2026-12-18. Baseline: the v2 bill (`out/v2/bill.json`, 12,966 pieces, 577 stone types). Prototype: `rockhouse/kitlab/`.

    uv run python -m rockhouse.kitlab            # catalogue, v2 against kit, cost lines, machining, quick checks (15 s)
    uv run python -m rockhouse.kitlab --check    # self-check, 44 checks, 21 s
    uv run python -m rockhouse.kitlab --rib      # rib study (28 s)

Numbers are labelled one of three ways.

- **(M) measured**: computed from solids or from the repo's own code. v2 figures come from the v2 bill, `rockhouse.stone.block`,
  `rockhouse.calcs.thrust` and `rockhouse.calcs.checks` in the v2 checkout; kit figures from `rockhouse/kitlab`.
- **(D) derived**: arithmetic on measured or sourced numbers, shown where it is used.
- **(A) assumed**: a planning value or a piece this study did not redesign. Named as such every time.

Feet and inches as in the model. CAD at the cost model's low / mid / high scenarios.

## 1. Summary

| | v2 | kit | |
|---|---|---|---|
| Stone shape types | 577 | 76 | (M) |
| Bar or slab profiles behind those types | not counted | 20 | (M) |
| CNC programs (a handed type counts twice) | 754 | 81 | (M) |
| Handed types | 177 | 5 | (M) |
| Types with four pieces or fewer | 326 | 4 | (M) |
| Stone pieces | 12,872 | 11,869 | (M) |
| Stone volume, ft3 | 117,060 | 126,143 (+7.8%) | (M) |
| Faces beyond six, all pieces | 157,889 | 79,925 (-49%) | (M) |
| Wall block: faces | 36 | 23 | (M) |
| Wall block: faces that need the tool positioned on the piece | 25 | 6 | (M) |
| Wall block: stone that through passes cannot remove | 2,655 in3 | 34 in3 | (M) |
| Wall block: machine minutes, low / mid / high | 130 / 278 / 512 | 80 / 176 / 337 | (D) |
| Pieces that fit 1.5 x 1.0 x 0.8 m | 79% | 95% (88% of volume) | (M) |
| Stone work, CAD million, prime stone | 14.1 / 33.8 / 56.4 | 11.6 / 25.2 / 41.3 | (M) cost model |
| Stone work, CAD million, reject blocks, planks prime | 12.0 / 29.7 / 49.5 | 9.2 / 20.5 / 33.5 | (M) cost model |
| House total, CAD million, prime stone | 28.2 / 67.9 / 120.3 | 24.9 / 55.5 / 96.3 | (M) cost model |

The saving in stone work is CAD 2.5 / 8.7 / 15.1 million (18% / 26% / 27%). It comes from two lines of the cost model:
features (5.2 / 12.5 / 19.8 down to 2.9 / 6.9 / 10.8) and programs and jigs (0.38 / 3.2 / 6.0 down to 0.04 / 0.34 / 0.65),
and from the temporary-works line that is a percentage of the rest (0.2 / 0.9 / 2.0).
Raw block, freight and sawing rise by CAD 0.4 / 0.8 / 1.4 million, because the kit holds 7.8% more stone.
v2 at reject-block prices is hypothetical: a third of its volume does not fit such a block. Most of the extra
stone is in parts v2 does not have or does not carry through: window heads, through-wall sills, piers bonded to the wall.

Recommendations in priority order (section 4 has the detail):

1. Saw the wall skin as a bar. The v2 profile stays; the two dovetail keys become one continuous hooked tail, a level land
   carries the block, and each end gets one saw kerf for a loose stone baffle in place of the half-lap, gutter and rib.
   The sandstone gets a continuous rebate in place of key pockets.
2. Put the shell on the 18 in by 21 in lattice with seven small dimension changes, and build every run from stock lengths.
   Without them 150 runs need a cut-to-fit piece (M).
3. Do the same for the roof: a roof bar on an 18 in plan course, planks as plain bars with one rebate. The roof baffle joint
   must pass a spray test first; until then keep the v2 side lap on the roof.
4. Build each rib as one ring of wedges at most 57 in deep on the v2 soffit. Stone-only safety factors stay at 2.01 to 2.41
   (v2: 2.02 to 2.47) with no extra stone, and every rib piece fits a reject block. Identical voussoirs are not worth it.
5. Build piers from plain blocks bonded to the wall, and give every opening a head (flat arch) and sill bars. This costs
   money (CAD 0.8 / 1.6 / 2.6 million) and is here because v2 has no head pieces, and its thrust path from wall to pier
   crosses the cavity and the hung skin.

What cannot be reduced without harm:

- **Roof planks cannot come from reject blocks.** They span 9 to 13 ft. They stay prime-block pieces: 562 pieces, 12% of the volume.
- **The rib stays at about 21 wedge shapes.** Level coursing cannot carry the thrust near the crown, stacked rings slide on each
  other, and identical voussoirs need 49% more rib stone to keep the margin.
- **The roof cannot use the wall block.** That needs a stepped roof with about 38% more roof granite (D).
- **Below about 60 shape types needs a change to the plan or the soffit**, not to the kit (section 5.1).

Four things in the kit are weaker than v2 or unproven, and are called out where they arise: the loose baffle (above all in
the roof perpend joint), 48 new baffled joints where skin panels end at piers, sills in 36 in pieces, and a verge 3 in shorter.

## 2. Baseline: where 577 types and the machining come from

All (M), from the v2 bill. "Fit" uses the bill's box dimensions against 59.06 x 39.37 x 31.50 in.

| kind | types | handed | pieces | ft3 | faces per piece | faces beyond six | fit |
|---|---|---|---|---|---|---|---|
| granite_wall | 117 | 70 | 2,274 | 9,107 | 31.5 | 57,890 | 100% |
| granite_roof | 19 | 8 | 1,908 | 21,134 | 34.6 | 54,490 | 6% |
| granite_pier | 77 | 0 | 1,636 | 19,569 | 6.0 | 172 | 100% |
| granite_eave, ridge, verge | 22 | 0 | 223 | 2,165 | 8 to 17 | 1,511 | 7%, 2%, 100% |
| granite_sill | 3 | 0 | 49 | 530 | 7.9 | 95 | 0% |
| sandstone_wall | 248 | 75 | 5,138 | 37,923 | 10.0 | 20,603 | 100% |
| sandstone_plank | 47 | 23 | 680 | 13,470 | 36.9 | 20,984 | 27% |
| sandstone_rib | 31 | 1 | 480 | 6,477 | 10.5 | 2,144 | 43% |
| footing | 13 | 0 | 484 | 6,685 | 6.0 | 0 | 100% |
| all stone | 577 | 177 | 12,872 | 117,060 | | 157,889 | 79% |

Three causes account for nearly all of it.

1. **Runs that are not whole blocks.** 326 of the 577 types have four pieces or fewer and 83 are singletons: pieces cut to
   close a run at a pier, a jamb, a rake or a corner.
2. **Handed blocks.** The half-lap makes the block different from its mirror image, and `Pieces.faces()` lays the north and
   west elevations with the opposite hand to the south and east. 177 types are handed.
3. **Features that stop inside the piece.** The standard wall block has 36 faces. Eight are full-length profile faces and
   three are end cuts. The other 25 belong to two dovetail keys and two side laps with a gutter and a rib, and the tool has
   to be positioned on each block to cut them.

The v2 wall block taken apart, measured with `kitlab.machining.classify` on `rockhouse.stone.block` (M); minutes are (D):

| v2 wall block | faces | positioned faces | stone no through pass removes, in3 | minutes low / mid / high |
|---|---|---|---|---|
| profile only | 12 | 1 | 42 | 63 / 139 / 269 |
| profile and keys | 22 | 11 | 761 | 86 / 186 / 351 |
| profile and side laps | 26 | 15 | 1,696 | 101 / 218 / 409 |
| full block | 36 | 25 | 2,655 | 130 / 278 / 512 |

The side laps cost more than the keys. The roof block shows the same pattern: 232, 279, 389 and 450 minutes at mid.

## 3. The proposal

**One rule: every profile is a bar.** A bar is sawn to its section by full-length passes and then cross-cut to length. The
only work done on a single piece is one inclined saw kerf in each end. A bar is the same from both ends, so it has no hand
and its length is its only variable.

Sections are in (n, s): n is depth from the weather face, s is up the wall or up the slope. Inches. Code: `kitlab/profiles.py`.

**Wall bar, granite** (13 profile faces, 269.8 in2, 17.5 x 29.5 in overall).
Kept from v2: 12 in thickness, 21 in course, the 8.25 in lip, the 7 in upstand behind it, the 3/8 in open joint and the 10 degree wash.
New:

- A level **land** 2.25 in wide behind the wash. Each bar stands on the bar below and its centre of gravity (n = 6.83 in) is
  over the land (6.0 to 8.25 in). In v2 every block hangs on two keys.
- A continuous **tail**, 5.5 in long and 4 in thick, with a 2 in lug rising 1.5 in. It lies in the sandstone bed joint and
  the lug sits behind a downstand of the sandstone course above. It ties the skin back at every course and carries no weight.
- One **kerf** in each end, 0.4 in wide and 1.5 in deep, running from the soffit of the lip up into the upstand. A loose granite strip
  about 28 in long sits in the two facing kerfs and closes the perpend joint. Its foot stands on the wash of the course below,
  in front of the land, so what it catches drains outward.

**Sandstone wall bar** (10 faces): 24 x 21 in with a rebate and groove along its lower front edge. The rebate opens downward,
so it cannot hold water. It leaves 18.6 in of the 24 in bed. Below rock level and in the cross walls the bar is a plain cuboid.

**Roof bar, granite** (14 profile faces, 553.2 in2, 25.5 x 56.9 in overall): the v2 roof section (18 in thick, 13.75 in lip,
10 in upstand, beds falling outward 10 degrees) on a 27.66 in course. That is 18 in on plan and 21 in of rise, so one roof
course is one wall course and a gable rake steps one half block per course. The keys become a tail in the plank bed joint.

**Plank, sandstone** (10 faces plus two sawn seats): a parallelogram bar 14 in thick, 15 in over the hall, with the same
rebate along its lower bed. No pockets.

**Lattice.** Blocks 36 in, half blocks 18 in, course 21 in, as approved. The granite skin uses 36 and 18 in only (M).
Sandstone uses 36, 18 and a 24 in closer; cross walls also need a 30 in closer because some door jambs sit off the half-block
lattice (M: without it 42 perpends stack). The changes to the v2 dimensions that the lattice needs are in recommendation 2.

## 4. Ranked recommendations

Cost lines are from `rockhouse.cost.price` on sub-bills of the v2 bill and the kit bill (M); a positive saving is cheaper.

### 4.1 Wall skin as a sawn bar

| | v2 | kit | |
|---|---|---|---|
| Granite wall types (bars only) | 117, 70 handed | 6, one handed (the gable rake stone) | (M) |
| Sandstone wall types | 248, 75 handed | 13, one handed | (M) |
| Wall block faces: profile / end / positioned | 8 / 3 / 25 | 13 / 4 / 6 | (M) |
| Stone no through pass removes | 2,655 in3 | 34 in3 | (M) |
| Machine minutes per wall block | 130 / 278 / 512 | 80 / 176 / 337 | (D) |
| Sandstone block behind it: faces, positioned faces | 14, 8 | 10, 0 | (M) |
| Faces beyond six, granite wall skin | 57,890 | 24,291 | (M) |
| Stone work, granite wall skin, CAD million | 3.77 / 9.35 / 15.49 | 1.91 / 4.31 / 7.03 | (M) |
| Stone work, sandstone walls, CAD million | 2.44 / 6.32 / 10.81 | 1.83 / 3.84 / 6.31 | (M) |

Saving CAD 2.5 / 7.5 / 13.0 million on the walls. About 0.24 / 2.1 / 3.9 of that is the programs line and belongs as much to
recommendation 2. The kit skin has fewer bars than v2 has blocks (1,441 against 2,274) because piers replace the skin
behind them and sills and heads are separate pieces.

The repo's own criteria, applied to the bar (M, `profiles.wall_checks`): upstand 177.8 mm against a gust head of 142.7 mm;
stone in front of the baffle 132.7 mm, more than the v2 side-joint cover (130.2 mm), the design erosion (87 mm) and the
upper erosion on a wall (125 mm); land bearing 1.7 MPa under 21 courses (D).

Risks.

- **The baffle is a loose part.** v2's lap is cut in the block and cannot go missing. An open joint with a baffle is the
  standard open-drained joint of precast cladding [1][2], and its commonest fault in service is the baffle [3]. A stone strip
  does not decay, but one left out during setting is not seen afterwards. This needs a spray test on a mock-up and a check at setting.
- The kerf leaves a 1 in cheek at the head of the upstand. Raking the kerf less fixes it.
- The tail crosses the cavity at every course. Its top is a tray that drains forward through the bed joint and the perpends.
  Water leaves the cavity at every course, not only at its foot, but that relies on 3/8 in gaps staying open. Give the
  tray a few degrees of fall; the number of passes does not change.
- Tolerance: the lug and groove have 3/8 in clearance all round. EN 771-6 category D2 is 2 mm [4]; sawn bars meet it.
- If the spray test fails the baffle, keep a half-lap but make it with saw cuts only (lap and one kerf as the gutter, no
  milled rib): about 7 positioned faces instead of 15 (A). The bar then has two different ends, and one hand still serves all elevations.

### 4.2 Put the shell on the lattice; stock lengths only

| Change to v2 | Why |
|---|---|
| `roof.plank_z0` 35 ft 6 in to 35 ft 7 in | The roof line then crosses the outer sandstone face at 399 in, 19 courses, so every gable rake stone is the same |
| Cross-line piers 54 in to 60 in wide | The skin panel beside them becomes a whole 72 or 108 in; 54 in leaves 3 in slivers |
| Roof course 30 in to 27.66 in (18 in on plan) | One roof course per wall course; 25 whole courses from the wing eave at -12.5 ft to the ridge |
| Hall south eave 19 ft to 18 ft 6 in | Four whole 18 in courses below the wing eave |
| Verge 24 in to 21 in beyond the gable face | Roof 1,458 in long: 40 bars and one half bar in every course, the half at alternate ends |
| Hall roof 417..927 in to 411..933 in | 14.5 blocks, on the same lattice as the main roof |
| Cross-wall door centres to the 6 in module, heads at 105 in; library door 48 to 42 in | One-piece lintels of two lengths; runs fill from stock |

Result (M, `kitlab/fill.py`): 949 wall runs and 640 pier runs filled; none unfillable; no perpend within 9 in of one in the
course below. With the v2 dimensions unchanged the same filler leaves 150 runs unfillable. The v2 changes of this week are
included: wing eaves at -12.5 ft, end piers 4.5 ft wide, 10 and 13 ft bays.

| | v2 | kit | |
|---|---|---|---|
| Types with four pieces or fewer | 326 | 4 | (M) |
| Programs and jigs, CAD million | 0.38 / 3.20 / 6.03 | 0.04 / 0.34 / 0.65 | (M) |

Risks: the verge is 3 in shorter than v2. It still has 11 in left after the upper-bound erosion of 250 mm (D). If 24 in or
more is wanted, 30 in gives 41 blocks and 39 in gives 41.5. The other changes are inside the wall or under the roof.

### 4.3 Roof bar and planks

| | v2 | kit | |
|---|---|---|---|
| Roof granite field types | 19, 8 handed | 2 | (M) |
| Roof block faces: profile / end / positioned | 8 / 3 / 25 | 14 / 4 / 6 | (M) |
| Stone no through pass removes | 5,937 in3 | 50 in3 | (M) |
| Machine minutes per roof block | 206 / 450 / 847 | 123 / 275 / 536 | (D) |
| Roof block fits the envelope | no (61.8 in long) | yes, 2.3 in to spare | (M) |
| Roof granite per ft2 of roof | 1.58 ft3 | 1.66 ft3 (+5.5%) | (M) |
| Plank types | 47, 23 handed | 6 | (M) |
| Plank faces | 36.9 average | 14 | (M) |
| Stone work, roof field, CAD million | 4.39 / 9.99 / 16.32 | 3.62 / 7.98 / 13.01 | (M) |
| Stone work, planks, CAD million | 0.94 / 2.35 / 3.95 | 0.70 / 1.50 / 2.45 | (M) |

Saving CAD 1.0 / 2.9 / 4.8 million. The roof bar keeps the v2 upstand (192.9 mm measured vertically against 142.7 mm) and
puts 272 mm of stone in front of the baffle against an upper erosion of 250 mm (M, `profiles.roof_checks`).

Risks.

- **The roof baffle is weaker than the v2 lapped gutter until tested.** On a roof the perpend joint runs down the slope and
  carries a stream, about 5 mL/s under 150 mm/h on the longest slope (D). In v2 the gutter is cut in solid stone behind a 1 in rib.
  A loose strip in two kerfs has clearance at both edges and no upstand. **Do not adopt the roof baffle without a spray test.**
  If v2's lap is kept on the roof, the tail alone saves about 10% of the machine time instead of 39% (D).
- **Hall planks must be 15 in.** `checks.py` computes plank bending on the plain 14 in section: 1.09 MPa against a limit of
  1.2 MPa over the 13 ft hall bays, a ratio of 0.91. Neither the v2 key pockets nor the kit rebate is in that check. At a v2
  key pocket the section modulus on the tension side is 0.861 of the plain section (M), so the ratio is 1.06. With the kit
  rebate it is 0.910 of plain (M): ratio 1.00 at 14 in and 0.87 at 15 in. Wing planks: 0.55.
- **Planks need level seats.** tan 49.4 degrees is 1.17 and stone on stone holds about 0.6 [5], so a plank on a sloping rib
  top has no positive path for its down-slope load. The kit seats each plank end in a sawn level notch on a stepped support
  top (two per plank, four faces, counted but not modelled as solids).
- **The end-bay plank runs on to the verge in one piece** (162 in). A separate verge plank with the joint over the gable
  would bear on 24 in and overhang 18 in: 1.4 against overturning with the granite on it (D). The v2 arrangement puts the joint
  at the inside face of the gable instead, which leaves the first-bay plank with no bearing.
- Planks of 12 ft and more (262 pieces, 3.7 to 4.1 m) are longer than a usual quarry block of about 3 m [6]. v2 has the same need over the hall.
- The roof carries 5.5% more granite per area and the rebated planks are 11% lighter in the wings and 4% in the hall:
  roof dead load changes by -1% and +2% (D). The rib study used the v2 loads.

### 4.4 Rib: one ring of wedges on the v2 soffit

All (M), `kitlab/rib.py`, which runs the repo's own `thrust.Arch` with the rib cuts replaced by the ring's joints. It
reproduces `thrust.run` on v2 to three decimals. Cases: self-weight, full snow, snow one side, 1/50 wind x 1.4,
self-weight eroded 250 mm, then seismic 0.15 g.

| | wing rib | hall rib | least, non-seismic | rib stone inside the room, per leaf |
|---|---|---|---|---|
| v2 diaphragm, vertical cuts | 2.47 2.40 2.35 2.13 2.35, seismic 0.00 | 2.12 2.08 2.04 2.43 2.02, seismic 1.79 | 2.02 | 382 ft2 |
| **Kit: one ring on the v2 soffit, 57 in deep or to the planks** | 2.41 2.37 2.33 2.12 2.32, seismic 1.01 | 2.13 2.09 2.04 2.40 2.01, seismic 1.71 | 2.01 | 362 ft2: ring 326, crown courses 36 |
| Identical voussoirs, R 70 ft, springing 18 ft | 2.41 2.38 2.32 2.21 2.36, seismic 1.09 | 2.09 2.09 2.01 2.26 2.02, seismic 1.38 | 2.01 | 570 ft2 (+49%) |
| Identical voussoirs, R 70 ft, springing 20 ft as v2 | 2.29 2.26 2.24 2.08 2.22, seismic 1.07 | 2.05 2.02 1.98 2.27 1.93, seismic 1.40 | 1.93 | 470 ft2 (+23%) |

The repo's test asks for more than 1.7 in the non-seismic cases.

- v2 cuts each rib leaf into 30 pieces, square to the curve and through the full depth of 3 to 15 ft. They are up to 12 ft
  long and 57% of them do not fit a reject block.
- The kit keeps the soffit and cuts one ring of 21 wedges per side, each 26 in along the soffit and at most 57 in deep, from a
  13 in slab. All fit the envelope with 1.2 to 12.2 in to spare. Above the ring at the crown sit five level courses that
  only weigh on it. Thrust crosses the ring joints at a shear to normal ratio of 0.24 at worst; friction allows about 0.6 [5].
- Rib types 31 to 24, pieces 480 to 864, stone 6,477 to 7,450 ft3 in the catalogue. The six lowest wedges are counted in
  full although about 1,000 ft3 of them stands in the wall, so the volume is overstated. Stone work rises by
  CAD 0.06 / 0.07 / 0.11 million: more pieces to set.
- **Identical voussoirs are possible only on a circular arc.** The v2 soffit is a parabola that follows the thrust. An arc of
  70 ft radius keeps the margin only with its springing lowered to 18 ft and a spandrel above it: 49% more rib stone and a
  soffit up to 5.3 ft lower. Its spandrel needs 15 pieces per side mitred to the ring, each different, so the type count falls
  only from 24 to about 19. Not recommended.
- Of 352 rings scanned, a straight strut reaches 1.23 at best, and a ring 48 in deep with the v2 springing 1.89.
- Level coursing through the rib fails near the crown: the thrust there is close to level and crosses a level bed far
  outside the friction cone. Two stacked rings are unsafe: ring sliding makes such estimates "highly non-conservative" [7].

Risks, all for the structural engineer.

- The six lowest wedges on each side reach up to 4.5 ft behind the inside face of the wall. In the building they are
  level-bedded springers bonded into the wall and pier, with the soffit cut on their inner end (a tas-de-charge). They are
  not designed here and are labelled assumed in the catalogue. The zone from 20 to 31.6 ft needs horizontal cuts in the thrust model.
- The safety factor depends on where the cuts are, so the kit and v2 figures are close, not identical in meaning. The wing
  seismic figure rising from 0.00 to 1.01 comes from the direction of the cuts and should not be read as an improvement.
- In v2 the rib meets the wall at a vertical joint. The thrust crosses it with 393 kN normal to the joint and 1,026 kN along
  it on the wing rib, 491 and 1,239 kN on the hall rib (M): a ratio of 2.5 to 2.6, four times what friction holds.
  `thrust.py` does not check sliding. The rib needs a seat there in either design.

### 4.5 Piers in plain blocks bonded to the wall; heads and sills for every opening

| | v2 | kit | |
|---|---|---|---|
| Pier types | 77 | 15: six plain sizes, and nine variants of them with a baffle kerf | (M), kerfs (A) |
| Pier pieces, ft3 | 1,636, 19,569 | 1,940, 23,966 | (M) |
| Stone work, piers, CAD million | 1.61 / 3.61 / 6.09 | 2.03 / 4.30 / 7.15 | (M) |
| Head pieces | none | 273 in three types, 2,552 ft3 | (A) |
| Sills | 49 slabs up to 6 ft, none fit the envelope | 111 bars 36 in long, 2,234 ft3 | (A) |
| Stone work, openings, CAD million | 0.06 / 0.14 / 0.23 | 0.48 / 1.06 / 1.75 | (M) on (A) pieces |

This costs CAD 0.8 / 1.6 / 2.6 million. It is in the list because it closes two gaps, not because it saves.

- **Piers.** In v2 the piers stand outside the skin. The rib thrust then has to cross the cavity and a skin that hangs on keys
  to reach the pier, while `thrust.py` treats wall, skin and pier as one solid section. I did not find the bearing detail in
  the model. The kit carries the pier through the skin zone to the sandstone face in plain blocks 36, 24 or 18 in wide, 36, 24
  or 18 in long and 21 in high. The end pier then forms the corner, so there are no corner stones.
- **Heads.** v2 cuts the openings out of the walls and has no lintel or arch over them. The kit puts a flat arch of five
  pieces (seven over the 9 ft openings) through the wall, one course deep. The springers lie inside the buttress piers,
  because every window fills the panel between two piers.
- **Sills.** One-piece v2 sills are 6 and 9 ft long. Bars 36 in long fit the envelope.

Risks.

- **Each pier adds two full-height joints** where a skin panel ends against it: 48 joints, closed by the same baffle in a
  kerf cut in the pier block (960 kerfs, counted). v2 has none, because its skin runs behind the pier. The alternative is
  to keep the skin continuous as in v2 and pack the cavity solid at pier lines: pier types fall from 15 to 6, about 600 more
  wall bars are needed and the piers lose about 3,200 ft3 (D).
- The joint between the sandstone wythe and the pier is straight. The thrust model assumes it acts as one section.
- **Sills in pieces put joints under every window**, which v2 does not have. They need raised (saddle) joints. If one-piece
  sills are worth 49 prime-block pieces, keep them: that also saves about 1,700 ft3 of granite.
- A flat arch thrusts harder than any other arch [8]. Thrusts balance at intermediate piers; the end bays need a check.
- Heads and sills are nominal sections. Their sizes and faces are assumed.

### 4.6 Two changes worth making even if nothing else is adopted

- **One hand of block.** A block turned half a turn about a vertical axis is the same block facing the other way. If the
  north and west elevations lay their laps in the opposite direction along the wall, the mirror hand is not needed. The cost
  model charges a second program for each of 177 handed types: up to CAD 0.09 to 1.4 million (D), less whatever handed
  closers remain.
- **Split the features line of the cost model.** It charges CAD 40 to 150 for every granite face beyond six, whether the face
  is a full-length saw pass or a milled key. For the kit wall bar it charges 17 faces, 13 of which are through passes. A rate
  per positioned face, with through passes left in the sawing line, would rank designs correctly (section 5.2).

## 5. The four questions

### 5.1 How far can the type count go, and what does each reduction cost

| Lever | Types | Cost in stone, structure or appearance |
|---|---|---|
| Shared blanks | 76 types from 20 profiles | None. Six wall types are one bar; fifteen pier types are six cuboids |
| Symmetric joints | Handed types 177 to 5 | The side lap becomes a loose baffle (4.1). Remaining hands: rake stone, flat-arch springer and voussoir, verge strip, kitchen arch springer |
| Stock pieces for closers | Small types 326 to 4 | The seven dimension changes of 4.2. Closers are stock lengths: 583 sandstone pieces of 24 or 30 in, no granite closers. No piece is cut on site |
| Rib from identical voussoirs | 24 to about 19 | +49% rib stone (about 3,300 ft3) and a soffit up to 5.3 ft lower, or the margin down from 2.02 to 1.93. Not recommended |
| Pier courses from the wall block | 77 to 6 sizes | Yes, as the plain 21 in bar: 36 x 24 x 21 is the plain sandstone bar cut in granite. No, as the profiled skin bar: it stands on a 2.25 in land |
| Roof granite from the wall block | saves one profile | A stepped roof. Keeping 18 in of stone at the inner corner of each step needs a mean thickness of 24.8 in: +38% roof granite, about 8,400 ft3 and CAD 0.7 / 1.3 / 2.1 million (D). Level treads are the severe exposure zone for frost [9]. Not recommended |
| Corners from standard pieces | no corner types | Sandstone corners lap on alternate courses with stock bars. The granite corner is the end pier. One baffled joint per corner |

By shape count the kit stands at 76. Three steps reach about 60, each with a price:

- Keep the skin continuous behind the piers: 15 pier types to 6. Needs the thrust path through the skin detailed.
- Pier depth and width on the 18 in lattice, which drops the 24 in sizes: 6 to 3. Costs about 14% more pier granite (D), or a thrust re-check at a shallower depth.
- Move the remaining off-lattice doors: drops the 30 in closer.

Below that the count is set by the plan. Six plank types come from five bay widths. About 21 rib wedges come from a
parabolic soffit clipped by the roof. The rest are trims at the eave, ridge, verge, rake, wall head and openings.

### 5.2 Machining per piece

Measured classification of every planar face (`kitlab/machining.py`): **rip** faces run the length of the piece and are cut by
a through pass; **cross** faces are end cuts; **local** faces stop inside the piece, so the tool is positioned on that piece.

| piece | faces | rip faces / in2 | cross | local faces / in2 | not removable by passes, in3 | minutes low / mid / high |
|---|---|---|---|---|---|---|
| v2 wall block | 36 | 8 / 2,661 | 3 | 25 / 1,161 | 2,655 | 130 / 278 / 512 |
| kit wall bar | 23 | 13 / 3,347 | 4 | 6 / 194 | 34 | 80 / 176 / 337 |
| v2 roof block | 36 | 8 / 4,711 | 3 | 25 / 1,772 | 5,937 | 206 / 450 / 847 |
| kit roof bar | 24 | 14 / 5,540 | 4 | 6 / 282 | 50 | 123 / 275 / 536 |
| v2 sandstone block with pockets | 14 | 4 / 2,237 | 2 | 8 / 436 | 722 | 32 / 83 / 218 |
| kit sandstone bar | 10 | 8 / 3,348 | 2 | 0 | 0 | 21 / 67 / 209 |
| kit plank, 120 in | 10 | 8 / 12,546 | 2 | 0 | 0 | 59 / 208 / 677 |

In saw passes, the kit wall bar is 13 through passes, 2 cross cuts and 2 kerf plunges. The v2 block is 8 through passes,
3 end cuts and 25 positioned faces. Total sawn area per wall block is unchanged (4,057 against 4,088 in2).

Minutes are (D): wall-clock factor x area / sawing rate, plus time per positioned face, per set-up, and for milling the share
of the pocket volume that cannot be sawn off. The planning values are (A) inside sourced ranges:

| | low | mid | high | source of the range |
|---|---|---|---|---|
| Granite sawing, m2/h | 3.0 | 1.5 | 1.0 | 1 m2/h typical single blade, 0.9 to 1.5 single wire [10]; 4.9 to 11.1 on a multi-disc block cutter [11]; about 1.1 shop average [12] |
| Sandstone against granite | 4x | 2.5x | 1.5x | 2,000 to 3,000 against 500 to 800 mm/min at 2 cm, marble as proxy [13] |
| Milling granite, cm3/min | 370 | 300 | 230 | 20 mm finger bit at 15 to 24 in/min, derived [14] |
| Share of pocket volume milled | 20% | 35% | 50% | (A) |
| Wall-clock factor; minutes per positioned face; per set-up | 1.3; 1; 5 | 1.5; 2; 8 | 2.0; 3; 12 | (A) |
| Shop rate, CAD/h | 120 | 170 | 250 | (A); CNC work centre USD 60 to 90 per machine-hour in 2005 [15] |

The same sawing rate is used for both designs. That is conservative for the kit. A bar can be ripped several at a time on a
multi-disc cutter or a multi-wire saw, and a contour wire saw cuts the whole profile in one path [16]; a v2 block cannot.

Effect on the cost model, per wall block (M): sawing CAD 237 / 369 / 580 to 236 / 367 / 576, unchanged; features
1,200 / 2,400 / 4,500 to 680 / 1,360 / 2,550. For the house: features 5.22 / 12.48 / 19.75 to 2.87 / 6.85 / 10.82;
sawing 2.37 / 4.21 / 6.06 to 2.47 / 4.39 / 6.31.

**The size of the saving depends on which estimate is believed.** For the two granite skins the pass model gives
CAD 1.18 / 3.61 / 9.91 million for v2 and 0.68 / 2.15 / 6.11 for the kit, a saving of 0.50 / 1.47 / 3.81 (42% / 41% / 38%).
The cost model's sawing and features lines for the same pieces give 5.67 / 12.69 / 19.69 and 3.45 / 7.50 / 11.54, a saving of
2.2 / 5.2 / 8.2. Both say about 40%. The cost model prices the work two to five times higher than the pass model, so the
dollar saving in section 1 could be overstated by that factor on the features line. The programs line is not affected.

The four routes the brief named:

- **Fewer faces and features.** Done: 25 positioned faces to 6 on both skins, 8 to 0 on the sandstone, 37 faces to 14 on the planks.
- **Moving the key, lap and gutter into the sandstone or into straight cuts.** The key becomes a profile feature (the tail)
  and its mate a profile feature of the sandstone (the rebate), which is the softer stone. The lap, gutter and rib become one kerf.
- **Profiled wheel or wire saw.** Every kit profile is a single wire path. Makers quote contour wire saws at up to 2.0 m2/h
  in granite and 1 mm accuracy [16]. The smallest inside radius is not published; the wire is 7.6 to 11.5 mm, so inside
  corners need a 6 mm radius (D). The profiles tolerate that at every corner but the kerfs, which are blade cuts.
- **Extrude a bar, then cross-cut.** This is the kit.

### 5.3 The 1.5 x 1.0 x 0.8 m envelope and raw-block yield

Fit is tested properly, with the bar's length along one edge of the envelope and its profile turned in the other two
(`kitlab/envelope.py`), with 0.8 in for saw cuts. All (M) except where a type is (A).

- Every kit type fits except five plank lengths (562 pieces, 15,197 ft3, 12% of the volume). 95% of pieces and 88% of volume
  can come from reject blocks. In v2: 79% of pieces and 66% of volume.
- Some pieces need nearly the whole envelope sound:

| type | sound prism needed, in | spare in the envelope | pieces per block | yield |
|---|---|---|---|---|
| Eave block (A) | 18 x 58.2 x 35.6 | 0.9 in | 1 | 0.22 |
| Rib wedges, the deepest | 13 x 57 x 26 to 37 | 1.2 in | 2 | 0.51 to 0.62 |
| Roof bar 36 in | 36 x 25.5 x 56.9 | 2.3 in | 1 | 0.27 |
| Pier block 36 x 36; sill bar (A) | 36 x 36 x 21; 36 x 46 x 21 | 3.4 in | 1 | 0.37; 0.47 |
| Ridge saddle (A) | 18 x 35.2 x 34.7 | 4.7 in | 1 | 0.15 |
| Wall bar 36 in | 36 x 17.5 x 29.5 | 15.3 in | 4, nested head to tail | 0.53 |
| Sandstone wall bars | 36 x 24 x 21 | 9.7 to 10.5 in | 2 | 0.47 to 0.50 |

- If every piece came from a sound block of full envelope size, the granite would need 4,096 blocks at a yield of 0.35 and
  the sandstone 2,462 blocks at 0.49 (M, geometric). That is about 4,900 m3 of granite blocks and 3,000 m3 of sandstone.
- The reclaimed granite in `kit/stones.yaml` assumes a yield of 0.45 to 0.30. The geometric figure is 0.35 before any loss to
  flaws, and reject blocks are rejected for flaws and shape [17]. **The roof bar at 0.27 is below the model's low bound.**
  Offcuts of a roof-bar block could give half bars and verge strips; that co-cutting is not modelled.
- Reported yields for comparison: about 30% of a block is lost in processing [18], 37% by volume for 20 mm slabs [19], and
  20 to 25% of extracted blocks are accepted at the quarry [20].
- With reject blocks for everything but the planks, stone work is CAD 9.2 / 20.5 / 33.5 million against 12.0 / 29.7 / 49.5 for v2
  on the same stone (M, v2 cost model). The planks stay prime: CAD 0.23 / 0.47 / 0.78 million of raw block.

### 5.4 Water-tightness and 10,000-year durability

| Proposal | Verdict | Why |
|---|---|---|
| Land under the wall bar | Better | The skin stands on stone. In v2 it hangs on keys in pockets |
| Tail and sandstone rebate for keys and pockets | Better | No pocket in the sandstone. The rebate opens downward. No stone-to-stone bridge across the cavity: 3/8 in clearance, above the 6 mm capillary break [21] |
| Tail as a tray at every course | Equal, with a condition | Cavity water leaves at every course, but only through 3/8 in gaps that must stay open |
| Baffle in the wall perpend | Equal by the repo's criteria, **not proven** | Same cover as v2 and drains to the wash, but it is a loose part [3]. Spray test |
| Baffle in the roof perpend | **Weaker until proven** | The joint carries a stream; v2 has a gutter in solid stone behind a rib. Keep the v2 lap until tested |
| Roof course 27.66 in for 30 in | Equal | Same lap and upstand on a shorter course: 5.5% more granite per area |
| Plank rebate | Better than pockets | Continuous, open to the cavity and to the bed below, so it drains; the lug groove opens downward. Pockets are cut into the top of the plank. Hall planks must be 15 in |
| Level plank seats | Better | A positive path for the down-slope load |
| Verge 21 in for 24 in | **Slightly weaker** | 3 in less cover to the gable head; 11 in left after upper-bound erosion |
| Pier through the skin | **Adds 48 baffled joints** | v2's skin is continuous behind the pier. The joint is sheltered by the pier |
| Sills in 36 in bars | **Weaker unless the joints are raised** | v2 sills are one piece |
| Flat-arch heads through the wall | Needed; detail open | v2 has nothing over the openings. Granite through the wall bridges the cavity and needs a drip and an upstand |
| Rib as a ring | Equal | Indoors. Joints square to the thrust |
| Stock lengths, no cut pieces | Better | No slivers: the smallest piece is 18 in |

What long-lived dry stone work shows: joints that are open, sloped outward and lapped stay dry (open 13 mm joints, dry after
four years [22]); an upstand is overtopped at about 1 mm per 10 Pa, and an air leak behind it defeats any height [23]; little
water crosses a cavity when horizontal joints are under 5 mm [24], and 9.5% of spray enters a 5 mm joint against 40% at 10 mm
[25]. The kit keeps v2's 3/8 in joints and its upstands and adds no pocket that holds water.

## 6. What needs a structural re-check

1. **Rib.** Confirm the ring in the project's thrust model with the real wedge joints. Design the springer zone from 20 to
   31.6 ft with level beds and check it with horizontal cuts. Re-run with the kit's roof weights.
2. **Planks.** Hall planks 15 in with the rebate (0.87); the two sawn seats at each end; the 162 in end-bay plank with its
   overhang, where the rebate is on the tension side.
3. **Skin.** Bearing on the 2.25 in land (1.7 MPa); the centre of gravity is 0.6 to 0.8 in inside the land's edges and moves
   back as the face erodes; the lug and the sandstone downstand under wind suction and 0.15 g.
4. **Sandstone wythe.** It beds on 18.6 of its 24 in at every course above rock level.
5. **Piers.** The straight joint between wythe and pier; the stepped pier top that seats the planks.
6. **Flat-arch heads.** Thrust at the end bays; the 9 ft openings.
7. **Eave.** See section 7, item 5.

## 7. Gaps found in v2 while measuring it

These are not caused by the kit. The kit has to solve them, and four of them add stone or pieces to it.

1. **Plank bending ignores the key pockets.** 0.91 on the plain section, 1.06 at a pocket (M), over the limit `checks.py` applies.
2. **Planks sit on sloping tops** (ribs, cross walls, gables, pier tops). The slope is steeper than friction holds.
3. **The rib butts the wall at a vertical joint** with a shear to normal ratio of 2.5 to 2.6 (M).
4. **Thrust reaches the pier across the cavity and the hung skin**; the analysis assumes solid stone.
5. **The roof overhangs the pier face by 24 to 30 in.** In `pieces.py` the lowest plank courses there have nothing under
   them; the pier tops stop at the pier face. Two corbelled cap courses per pier in a 57 in block would carry them (not counted).
6. **No head pieces over any opening.**
7. **First-bay planks end at the inside face of the gable** (`Pieces.planks` breaks them at x = 0 and x = L): no bearing.
8. **Hall planks are 13 ft long**, beyond a usual block.

## 8. Measured and assumed

Measured: every v2 figure; the wall bar, roof bar, sandstone bar, plank and rib wedge solids (volume, area, planar faces, as
`rockhouse.bill.shape` counts them); every run and count in the walls, piers and roof; envelope fit and pieces per block; rib
safety factors; cost lines.

Assumed, and labelled so in the catalogue (27 types, 2,053 pieces): sill bars and flat-arch pieces (nominal cuboids, 12 faces);
eave, ridge and verge pieces (the v2 sections cut into 18 in units); kitchen arch pieces; footings (the v2 volume in stock
lengths); the six rib springers per side; the kerfs in pier blocks. The machining rates and shop rates are assumed inside
sourced ranges. The cost model's own rates are its assumptions.

Not modelled: the plank seats, co-cutting of offcuts, the eave support, chases for the steel, stairs and floors.

Not done: no spray test, no finite element or discrete element check, no quotation from a fabricator.

## 9. The prototype

| file | what it does |
|---|---|
| `plan.py` | Snapshot of the v2 shell in inches, the kit rules, and each dimension change marked NUDGE |
| `profiles.py` | The bar sections, their solids, and the water and bearing checks |
| `fill.py` | Fills every run of every wall, pier and roof course from stock lengths with a bond rule; reports any run it cannot fill |
| `envelope.py` | True fit test in the reject-block envelope; pieces per block, with nested Z sections |
| `rib.py` | The rib study on `rockhouse.calcs.thrust` |
| `machining.py` | Face classification, the pass model, the v2 block figures |
| `catalogue.py` | The 76 types with size, faces, count, fit, yield; the kit as a bill for `rockhouse.cost` |
| `check.py` | The self-check |
| `baseline_v2.json` | Copy of the v2 bill, used when `out/v2/bill.json` is not in the tree |

Nothing in `rockhouse/` imports kitlab and kitlab edits nothing. The self-check covers: both profiles against the repo's
water criteria; no unfillable run and no stacked perpend; inches laid equal inches of run in every wall; granite lengths 36
and 18 only; every type in the envelope except the declared planks; the roof on the half-block lattice; plank bending no
worse than v2's own figure; the v2 rib reproduced and the kit ring at 2.0 or more; and that the filler fails on the unchanged
v2 dimensions, so the check can fail.

## 10. Sources

Opened by the research agents during this study. Three machining papers were read only from archive copies after the
publishers' pages timed out (Brook 2002, Yilmaz and Goktan 2008, Yurdakul 2021); no number here rests on them.

1. PCI Committee, Architectural Precast Concrete Joint Details, 1973. https://www.pci.org/PCI/Publications/PCI_Journal/Issues/1973/March-April/Architectural_Precast_Concrete_Joint_Details.aspx
2. Hong Kong Code of Practice for Precast Concrete Construction 2016, cl. 2.8.2.7 (75 mm minimum overlap). https://www.bd.gov.hk/doc/en/resources/codes-and-references/code-and-design-manuals/cppcc2016e.pdf
3. BRE IP 8/86, service record of open-drained joints. https://www.towerblocksuk.com/_files/ugd/ec46ab_d1bea5981156425ca9f1e50275bc50da.pdf
4. EN 771-6:2011, natural stone masonry units, tolerance categories. https://cdn.standards.iteh.ai/samples/31299/bb99158a6a894211a6c9f4da222e2f88/SIST-EN-771-6-2011.pdf
5. Ochsendorf, Collapse of Masonry Structures, PhD, Cambridge 2002 (friction 0.5 to 0.7). https://www.repository.cam.ac.uk/bitstream/1810/244820/1/Ochsendorf25710.pdf
6. Stone World, Quarrying methods: an international comparison, 2002 (block sizes). https://www.stoneworld.com/articles/83901-quarrying-methods-an-international-comparison ; Careddu and Marras 2015 (3 x 1.6 x 1.3 m), URL at 18
7. Gilbert, Limit analysis applied to masonry arch bridges, ARCH'07. https://arch-bridges.fzu.edu.cn/__local/D/AE/D0/97127D0648E738D36125DE0F237_AFE2D66A_98A32.pdf?e=.pdf
8. DeLaine, Structural experimentation: the lintel arch, World Archaeology 21(3), 1990. https://www.ancientportsantiques.com/wp-content/uploads/Documents/ETUDESarchivees/Ma%c3%a7onnerie/B%c3%a9tonRomain/LintelArch-DeLaine2010.pdf
9. Building Conservation Directory 2015, p. 154 (sky-facing surfaces). https://www.buildingconservation.com/books/bcd15/files/assets/basic-html/page-154.html
10. Konstanty, Sawing of stone with diamond tools, Int. J. Adv. Manuf. Technol., 2021. https://link.springer.com/article/10.1007/s00170-021-07577-3
11. Rajpurohit et al., Scientific Reports, 2024 (multi-disc block cutter, nine granites). https://www.nature.com/articles/s41598-024-54625-5
12. Stone World, Meeting the needs of a demanding market, 2005. https://www.stoneworld.com/articles/84018-meeting-the-needs-of-a-demanding-market
13. Diawe, How to use diamond saw blades correctly. https://www.diawe.com/how-to-use-diamond-saw-blades-correctly/
14. Eastern Marble, CNC finger bit 20 x 40 mm, maker's feeds. https://easternmarble.com/shop/stone-fabrication-supplies/finger-bits/cnc-oma-finger-bit-green-8-segment-20mm-x-40mm/
15. Stone World, Are you ready to move up to a CNC, 2005. https://www.stoneworld.com/articles/84024-are-you-ready-to-move-up-to-a-cnc
16. Dinosaw, CNC diamond wire profiling saw, maker's data. https://dinosawweb-evi.pages.dev/Products/cnc-diamond-wire-saw-cutting-machine-for-tombstones ; Pellegrini Robot Wire. https://teknikagroup.com/wp-content/uploads/2025/02/ROBOT-EVO.pdf
17. Tazzini et al., Sustainability 16:3056, 2024 (waste shares, reasons for rejection, Carrara prices). https://iris.unito.it/retrieve/handle/2318/1974175/1286333/sustainability-16-03056-v3%20(2).pdf
18. Careddu and Marras, 2015 (about 30% of a block lost in processing). https://iris.unica.it/retrieve/e2f56eda-a1f5-3eaf-e053-3a05fe0a5d97/56%20-%20Marble%20processing%20for%20future%20uses%20of%20CaCO3-microfine%20dust_%20a%20study%20on%20wearing%20out%20of%20tools%20and%20consumable%20materials%20in%20stoneworking%20factories%20%28POSTPRINT%20DOI%29.pdf
19. Litos, Granite block supply, 2010 (18.5 m2 of 20 mm slab per m3). https://litosonline.com/en/article/granite-block-supply-russia
20. EU FP7 XSTONE report (20 to 25% of blocks accepted at extraction). https://cordis.europa.eu/project/id/262618/reporting
21. Straube, BSD-013 Rain control in buildings (6 mm capillary break). https://www.buildingscience.com/documents/digests/bsd-013-rain-control-in-buildings
22. NRC Canadian Building Digest 97. https://web.mit.edu/parmstr/Public/NRCan/CanBldgDigests/cbd097_e.html
23. BRANZ SR313, 2015 (upstand heights against pressure). https://d39d3mj7qio96p.cloudfront.net/media/documents/SR313_Weathertightness_of_flashings_and_the_importance_of_upstand_heights.pdf
24. Herbert, BRE CP 89/74. https://www.aivc.org/sites/default/files/members_area/medias/pdf/Airbase/airbase_00379.pdf
25. Van Linden and Van Den Bossche, DBMC 2020. https://www.scipedia.com/wd/images/2/25/Draft_Content_254965011p673.pdf

Also used for background: Brandonisio et al. 2022 on the geometric safety factor of about 2
(https://www.mdpi.com/2075-5309/12/12/2059); Viollet-le-Duc, "Ogive", on one voussoir pattern per radius
(https://fr.wikisource.org/wiki/Dictionnaire_raisonn%C3%A9_de_l%E2%80%99architecture_fran%C3%A7aise_du_XIe_au_XVIe_si%C3%A8cle/Ogive);
A. Stevenson, Account of the Skerryvore Lighthouse, 1848, on joggles and weight (https://www.gutenberg.org/cache/epub/75213/pg75213.txt);
Historic Environment Scotland Short Guide 11 on washes and frost (https://app-hes-pubs-prod-neu-01.azurewebsites.net/api/file/c75d9549-5c17-4c98-97eb-a7ac00ae8d76);
USGS Minerals Yearbook 2017 on rough and irregular granite prices (https://d9-wret.s3.us-west-2.amazonaws.com/assets/palladium/production/atoms/files/myb1-2017-stond.pdf).

Not found: a published upstand-versus-exposure table (BS 6093 is paywalled), measured friction for sawn sandstone or granite
joints, a bridge-saw hourly rate, the smallest inside radius of a contour wire saw, and an accept or reject threshold for
ultrasonic grading of blocks.
