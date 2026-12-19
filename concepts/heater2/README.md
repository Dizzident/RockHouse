# Masonry heater concepts, round 2 (great hall: on the axis, at the centre, at the view)

This is a concept study only. Round 1 (`concepts/heater/`, four masses on the west cross wall) was turned down: too deep for the room,
and in the wrong place. This round puts a lighter piece where the hall's composition wants one:
* on the axis from the front door to the middle bay of the south glass;
* at the centre, under the bridge and the ridge;
* or at the view wall, kept low.

Each script opens `out/rockhouse.blend`, builds one option, changes only what that option needs, and renders three views. It never
saves over the house model. Nothing here is integrated into `rockhouse/`.

```
blender -b out/rockhouse.blend --python-exit-code 1 -P concepts/heater2/opt1_hearth_column.py   # also opt2_view_hearth, opt3_axis_island, opt4_sunken_hearth
        -- [--quick] [--view entry|far|detail] [--spp 64] [--eye x,y,z --target x,y,z --lens mm --shift s --exp e]
uv run python -m concepts.heater2.calc     # sizing, quantities, column, collar and stack checks -> calc.json
uv run python -m concepts.heater2.plan     # plan diagrams with the walking routes checked for 4 ft clear -> <n>_<name>_plan.png, routes.json
```

Output goes to `/games/Projects/RockHouse/out/heater_concepts2/`:
* `<n>_<name>_entry.png`: from the front door at eye height (5.5 ft).
* `<n>_<name>_far.png`: from the far side, looking back or toward the view.
* `<n>_<name>_detail.png`: the fire and the stone, close up.
* `<n>_<name>_plan.png`: the hall from above, showing the heater, seating, stairs, the gallery and bridge outline, and the routes
  from the front door to every exit, the stairs and the south glass.

Renders are 1600x900 at 64 samples, with the same materials and lighting as round 1.

* `layout.py` holds every dimension. The scripts, the plans and the sizing all read it, so all three show the same object.
* `common2.py` adds round masonry to round 1's kit (`concepts/heater/common.py`):
  * coursed drums of curved stones;
  * tapered columns;
  * a see-through firebox with glass north and south;
  * the bridge's round landing.

## Shared basis

* **Heater**: Finnish contraflow rules as in round 1 (EN 15544 / ASTM E1602, assumed):
  * firebox inner surface of at least 900 cm2 per kg of fuel;
  * gas path of at least 1.3 * sqrt(kg) m;
  * 78 % efficiency;
  * outer walls at least 8 in;
  * channels in firebrick inside at least 5 in of stone;
  * nothing combustible within 48 in of a door (the leather seat pads are placed to respect this);
  * outdoor combustion air under the hearth.
* **Stone only**: dry-jointed sandstone with lime mortar beds, and black diabase (a quartz-free black granite) round the fire.
  Soapstone is used where people sit. There is no sealant, and no steel holds stone.
  * A column stops a hollow, open shadow joint short of the bridge and the ceiling, so floor and stone move independently.
  * Lateral restraint comes from stone collars bearing on the floor structure.
* **Chimney**:
  * Options 1 and 3 rise plumb in a slender round stone column through the 24 ft void. Through the rec room the column becomes
    a 3.5 ft square hollow stone shell, braced at mid-height by a stone collar beam between the twin rib leaves (x 51.5-60.5).
    It ends in a granite stack astride the ridge.
  * Options 2 and 4 put nothing in the room. Their flue is hidden in the solid 2 ft west cross wall: vertical to z 10, raked 30
    degrees to the ridge line, then the round-1 4 x 4 ft stack (x 35-39, y 23-27). It clears the heads of D15, D11 and D19.
* **Seismic**: Sa(0.2) = 0.20 g for stone braced by the building, and 0.24 g for the stack above the roof (0.3 Sa Sp, Sp = 4).
  A column braced at two levels holds while a <= (1 + 2 S/W) b/h, and stone tension stays at or below 20 % of the modulus of
  rupture.
* **Footing**: every heater stands on a sandstone pier (or a ring wall) straight down to the basement floor on rock.

| | 1 Hearth column | 2 View-wall hearth | 3 Axis island | 4 Sunken hearth |
|---|---|---|---|---|
| Where | hall centre (56, 25), under the bridge, on the axis | along the foot of the south glass, wall to wall | across the axis, south of the bridge (y 17.5-21) | under the ring light, in front of the glass (56, 12) |
| Size | drum 6 ft dia x 8 ft; column 2.6 to 2.1 ft | 35.3 ft x 2.75 ft x 18 in; fire block 9 ft x 33 in | 9.5 x 3.5 x 4.5 ft; column 2.3 to 2.0 ft | pit 11.5 ft dia, 21 in deep; drum 3.2 ft dia, 3 ft above the floor |
| Fire | see-through, N and S doors 18 x 21 in | ribbon of 54 x 11 in, facing the room | see-through, N and S doors 21 x 17 in | see-through, N and S doors 13 x 16 in |
| Fuel per firing | 25 kg | 24 kg | 22 kg | 17 kg |
| Heat per firing | 81 kWh (6.8 kW over 12 h) | 78 kWh (6.5 kW) | 71 kWh (5.9 kW) | 55 kWh (4.6 kW) |
| Gas path | 6.7 m (min 6.5) | 11.9 m (min 6.4) | 6.6 m (min 6.1) | 14.0 m (min 5.4) |
| Stone in the hall (below the roof) | 44.9 t | 11.2 t | 33.0 t | 14.6 t |
| Stack | 4 x 4 ft, 8.7 t | 4 x 4 ft, 8.7 t | 5 x 8.5 ft, 44 t | 4 x 4 ft, 8.7 t |
| Stack rocking FS | 2.0 | 2.0 | 1.4 | 2.0 |
| Narrowest route | 5.1 ft | 4.1 ft (to the bench end) | 4.4 ft | 5.5 ft |
| Relative cost (opt 2 = 1) | ~1.9 | 1.0 | ~1.5 | ~1.3 |

Relative cost is a judgement from tonnage, curved work and the structure each option touches. It is not a quote.

## 1. Central hearth column (`opt1_hearth_column.py`)

A freestanding stone drum stands at the centre of the hall, under the middle of the bridge, with the fire seen through glass from the
front door and from the view side. One slim column rises from it through the void.
* **Drum**: 6 ft across and 8 ft high, in six courses of eight curved sandstone stones. Two flat black diabase faces, north and
  south, carry the doors. The cap is black diabase, and a flush disc of flamed black stone (r 5 ft) is the hearth.
* **Column**: tapers from 2.6 to 2.1 ft, one round stone per 21 in course, with black collars at the bridge and the ceiling.
  It stands exactly under the ridge, so the flue rises plumb with no rake.
* **The bridge parts around it**: the straight bridge swells into a round landing 11 ft across. The column passes through a
  32 in well with a black stone collar, so from the gallery you look down the column to the fire.
  * The bridge's two steel girders (y 22.25 and 27.75) pass 2.75 ft either side of the column centre and stay as they are.
  * Only the deck between them is cut.
* **Seating**: a curved stone bench on the view side, r 6.5-8 ft, 140 degrees of arc, 18 in high with a black top. You sit
  facing the fire with the hall behind you, and turn round for the view. Leather pads sit on its two ends (4 ft or more from the
  door).
* **Gas path (about 22 ft)**:
  * up the throat into a chamber under the cap;
  * down two channels in the east and west halves of the drum;
  * across under the firebox floor;
  * up a riser into the column.
* **Mass and output**: 11.8 t of drum stores the heat, a 27 K mean rise per firing. In all 54 t, of which 45 t is below the roof.
  This includes the column, the rec-room shell, the collar and the bench.
* **How it stands**:
  * The drum rocks only beyond 0.75 g.
  * The hall column, braced at the drum and the attic floor and heavily loaded from above, holds to 1.2 g (FS 6).
  * The rec-room shell holds to 0.56 g (FS 2.8). The collar beam takes 22 kN at 0.26 MPa (limit 1.2).
  * The stack is the round-1 check (FS 2.0 rocking, 8.8 wind).
* **What moves**:
  * The great-hall sofa group, lamps, table and rug are replaced by the bench.
  * The middle of the bridge becomes the round landing.
  * The pool table in the rec room moves off the centre, and the room gains the shell and a stone beam overhead at about z 46.
  * The basement gets a pier at the crossing of the lobby, storage and lower-hall partitions (56, 25).
* **Weak points**:
  * It is the heaviest and costliest option.
  * It stands on the axis, so from the front door it hides the middle window. The view is seen either side of it.
  * The rec room loses its middle.
  * The fire faces only north and south.

## 2. Low view-wall hearth (`opt2_view_hearth.py`)

A long, low heated stone bench runs wall to wall along the foot of the south glass, 18 in high and 33 in deep. In the middle bay it
rises to a 9 ft fire block, 33 in high, that holds a ribbon of fire behind glass, 54 x 11 in. Sitting in the hall you see the fire
at the foot of the landscape, and above 3 ft the view stays open.
* **Stone**:
  * The bench is sandstone under soapstone seats.
  * The fire block is black diabase with sandstone ends, under one long polished black lintel-cap.
* **Gas path (39 ft)**:
  * east in an upper channel to x 67;
  * back west in a lower channel the full length of the hall;
  * up the hidden cross-wall flue.
  The whole bench is warm, and the soapstone is warmest near the fire.
* **Mass and output**:
  * 9.2 t active, a 33 K rise per firing.
  * 78 kWh per firing (6.5 kW over 12 h).
  * 11 t in the hall, plus the 8.7 t stack.
* **How it stands**: it is a low platform, so nothing rocks. It sits on a sleeper wall in the basement, under the line of the glass.
* **What moves**:
  * The seating turns to face the fire and the view: a sofa (51-61, 14-17), two chairs, a stone table and a rug.
  * The bottom 18 in of the three big windows sits behind the bench.
  * The west cross wall is built with flue blocks inside it, with a cleanout at the foot.
* **Weak points**:
  * The fire radiates part of its heat at cold glass.
  * The long path leaves the flue gases cool, which risks condensation and slow starts. It needs a start-up bypass damper.
  * The raked flue is harder to sweep.
  * The fire can be seen only from the room side.
  * At night the glass becomes a dark mirror behind the fire.
  * It reads as furniture rather than a centrepiece.

## 3. Island on the entry axis (`opt3_axis_island.py`)

A low see-through heater, 9.5 x 3.5 ft and 4.5 ft high, stands across the axis just south of the bridge. From the front door you see
the fire framed by the middle bay of the south glass. A slender round column rises from its west end, beside the bridge (it clears
the deck edge by 20 in).
* **Stone**:
  * The island is coursed sandstone on four faces, with a black diabase stele through each long face that frames the doors.
  * The top is a black polished slab that overhangs like a table.
* **Gas path (about 21.5 ft)**:
  * up from the firebox;
  * east over it;
  * down at the east end;
  * back west under it;
  * up into the column.
* **Mass and output**: 8.1 t active, a 34 K rise, 71 kWh per firing (5.9 kW over 12 h).
* **How it stands**:
  * The island rocks only beyond 0.78 g.
  * The column holds with FS 11, the rec-room shell with FS 13.
  * The stack must reach from the column (y 19.25) over the ridge, so it is 5 x 8.5 ft and 44 t, on the south slope astride the
    ridge. Its rocking FS is 1.42, the lowest of the four; its wind FS is 14. A raked flue in the rec room would allow a 4 x 4 stack.
* **What moves**:
  * The seating is on the view side: two sofas face each other across the axis, with the fire at one end of the gap and the
    landscape at the other.
  * The rec room gets a shell at (53.5, 19.25) and a collar beam.
  * The basement gets a pier on the lobby/storage partition.
* **Weak points**:
  * The column stands in front of the middle window as seen from the door.
  * The stack is the largest of the four.
  * It divides the hall into a north half and a south half.

## 4. Sunken hearth under the ring (`opt4_sunken_hearth.py`), the best idea

A round conversation pit, 11.5 ft across and 21 in deep, is sunk into the hall floor in front of the south glass, under the ring
chandelier. At its centre a small stone drum holds the fire behind glass, north and south.
* **Nothing rises into the room**: the stone is a ring you step down into, and the hall's 24 ft height stays empty above it.
* **The pit**:
  * A stone bench ring with soapstone seats (16 in seat, 16 in deep).
  * The pit wall behind it is the backrest, and a 12 in sandstone curb stands round the rim.
  * A flush square of flamed black stone frames it in the floor.
  * You step down from the north (toward the front door) by one tread.
* **Gas path (46 ft, ondol / kang fashion)**:
  * up in the drum;
  * down into channels under the pit floor;
  * round under the bench ring, which is the heat store you sit on;
  * west through a stone duct in the basement-lobby ceiling to the hidden cross-wall flue.
* **Mass and output**:
  * 8.7 t active, a 25 K rise.
  * 55 kWh per firing (4.6 kW over 12 h), the smallest, and best as a twice-a-day firing in deep winter.
  * 15 t in the hall, plus the 8.7 t stack.
* **How it stands**:
  * Everything is at or below the floor. The drum (3.2 ft wide, 4.75 ft from the pit floor) rocks only beyond 0.67 g.
  * The basin hangs 0.5-1.75 ft below the basement ceiling and stands on a ring wall to the basement floor. The ring wall
    straddles the lobby/storage partition at x 56.
  * The pit fits between the main-floor beams at x 50 and x 62.
* **What moves**:
  * The great-hall sofa group goes, because the pit is the seating (10-12 people).
  * The main floor gets a 12 ft round opening.
  * The theater lobby and storage below get the basin, its ring wall and the duct soffit.
* **Weak points**:
  * A step-down edge in the middle of the room: the curb helps, but it is not level access.
  * A downdraft heater is hard to start cold, so it needs a bypass to the flue.
  * The long path makes the flue gas cool (condensation risk); the exit temperature must be checked.
  * It has the smallest output.
  * It needs basement changes.
  * Cleanouts are needed under liftable pit-floor flags and in the basement duct.

## Open issues (all options)

* Fuel and path rules are EN 15544 practice, assumed in place of the E1602 text. A heater mason should size the final channels.
* The rec-room shell and collar (options 1 and 3), the basin and ring wall (option 4), and the cross-wall flue blocks (options 2
  and 4) all need to be modelled in `rockhouse/` and run through its checks if chosen.
* The hidden flues in the west cross wall pass close to the gallery girder pockets. Their exact positions need checking against
  the girder bearing stones.
