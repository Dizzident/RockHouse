# RockHouse pre-delivery audit

Run time 7.8 s. Lights: predicted from blender/build_scene.py lighting() (286). Allowlist: rockhouse/audit_allow.yaml.

| check | errors | warnings | info | what it guards |
|---|---|---|---|---|
| a | 0 | 0 | 9 | Stone ribs poked through bathroom drywall and ceilings, and a partition ran through a rib. Interior solids must not share space with stone where it shows. |
| b | 2 | 1 | 0 | Stair wells exposed the hollow between a ceiling and the floor above: you could see and walk between floors. Well sides must be lined, ceiling tops out of reach. |
| c | 4 | 4 | 0 | Ceiling lights were left floating in a stair well. Every light hangs from a ceiling, clear of walls, wells and head height in halls. |
| d | 15 | 0 | 0 | Tables floated mid-room and a shower glass crossed a window. Furniture stays in its room, off doors, stairs, stone and windows, backed to a wall unless it is meant to float. |
| e | 1 | 4 | 0 | Rooms were strung one after another. Every room opens off a hall, gallery, corridor or vestibule, or belongs to the room it opens from. |
| f | 0 | 1 | 0 | A stale ceiling blocked a spiral stair. Every tread needs a clear body column and headroom, and the stair must land on the floors it serves. |
| g | 3 | 1 | 0 | Coplanar faces of two parts flicker (z-fighting) in the game. |
| h | 8 | 0 | 0 | The entry's gallery windows ran up past the hall ceiling: glass disappeared into the ceiling. Openings and glass stay clear of ceilings, floors, partitions and stairs. |

## Errors (33)

### basement / Mechanical / unfinished
- **e** reached only through Unfinished basement (xdoor D14), Pantry (stair Service stair): open it off a hall, corridor, gallery or vestibule  `at [76.0, 0.0, -14.0, 112.0, 50.0, -2.0]`  `e:basement:Mechanical / unfinished:enfilade@94,25`
- **g** floor_oak and thresholds share a z=-0.17 face (-z) over 19.22 sq ft in 4 place(s); seen here  `at [76.0, 3.0, -0.17, 76.72, 23.0, -0.17]`  `g:basement:Mechanical / unfinished:floor_oak|thresholds|z-0.17@76,13`

### basement / Storage
- **g** partitions_basement and steel_beams_basement share a y=+24.75 face (-y) over 6.00 sq ft in 1 place(s); seen here  `at [61.75, 24.75, -14.0, 62.25, 24.75, -2.0]`  `g:basement:Storage:partitions_basement|steel_beams_basement|y24.75@62,25`

### basement / Theater lobby
- **d** lobby bar floats 1.3 ft from the nearest wall: put its back to a wall  `at [40.0, 12.0, -14.0, 42.5, 24.0, -10.5]`  `d:basement:Theater lobby:lobby bar floating@41,18`

### basement / Unfinished basement
- **g** partitions_basement and steel_beams_basement share a y=+25.25 face (+y) over 6.00 sq ft in 1 place(s); seen here  `at [61.75, 25.25, -14.0, 62.25, 25.25, -2.0]`  `g:basement:Unfinished basement:partitions_basement|steel_beams_basement|y25.25@62,25`

### basement / Wine cellar
- **d** tasting table stands in the clear path of 0-av  `at [23.5, 27.5, -14.0, 29.0, 30.5, -10.5]`  `d:basement:Wine cellar:tasting table door 0-av@26,29`

### main / Cellar stair
- **b** Cellar stair: the well opens into the hollow between floors, 202 cu ft at z -1.90 to 0.00: line the well  `at [22.25, 33.25, -1.9, 36.0, 47.75, 0.0]`  `b:main:Cellar stair:cellar_stair well@29,40`

### main / Entry
- **h** window W61 (N wall, z 15.75 to 24.50): its head at z 24.50 is above the underside of ceilings at z 24.00: the glass runs into the ceiling (0.90 cu ft)  `at [39.51, 49.0, 24.0, 48.49, 50.0, 24.1]`  `h:main:Entry:W61 ceiling@44,50`
- **h** window W62 (N wall, z 15.75 to 24.50): its head at z 24.50 is above the underside of ceilings at z 24.00: the glass runs into the ceiling (0.90 cu ft)  `at [51.51, 49.0, 24.0, 60.49, 50.0, 24.1]`  `h:main:Entry:W62 ceiling@56,50`
- **h** window W63 (N wall, z 15.75 to 24.50): its head at z 24.50 is above the underside of ceilings at z 24.00: the glass runs into the ceiling (0.90 cu ft)  `at [63.51, 49.0, 24.0, 72.49, 50.0, 24.1]`  `h:main:Entry:W63 ceiling@68,50`

### main / Great hall
- **h** window bay W51 (S wall, z 0.00 to 22.75): floor_oak, gallery_deck_under, gallery_fascia cross it at z 11.90 to 14.02: a floor edge shows in the opening (10.29 cu ft)  `at [39.51, 0.0, 11.9, 44.9, 1.0, 14.02]`  `h:main:Great hall:W51 floor slab@42,0`
- **h** window bay W53 (S wall, z 0.00 to 22.75): floor_oak, gallery_deck_under, gallery_fascia cross it at z 11.90 to 14.02: a floor edge shows in the opening (10.29 cu ft)  `at [67.1, 0.0, 11.9, 72.49, 1.0, 14.02]`  `h:main:Great hall:W53 floor slab@70,0`

### main / Kitchen
- **d** base cabinet S sticks 1.9 sq ft out of its room  `at [93.0, 0.7, 0.0, 111.3, 2.7, 2.83]`  `d:main:Kitchen:base cabinet S@102,2`
- **d** granite counter S sticks 2.0 sq ft out of its room  `at [93.0, 0.7, 2.83, 111.3, 2.8, 3.0]`  `d:main:Kitchen:granite counter S@102,2`

### main / Laundry
- **d** washer dryer (top z 3.2) stands across window W19 (sill z 1.8)  `at [13.0, 46.8, 0.0, 18.8, 49.25, 3.2]`  `d:main:Laundry:washer dryer W19@16,48`
- **h** window W19 (N wall, z 1.75 to 10.50): partitions_main (partition) stands in it at x 12.00 to 12.50, y 49.00 to 49.30 (1.31 cu ft)  `at [12.0, 49.0, 1.77, 12.5, 49.3, 10.5]`  `h:main:Laundry:W19 partition@12,49`
- **h** window W21 (N wall, z 1.75 to 10.50): partitions_main (partition) stands in it at x 24.00 to 24.50, y 49.00 to 49.30 (1.31 cu ft)  `at [24.0, 49.0, 1.77, 24.5, 49.3, 10.5]`  `h:main:Laundry:W21 partition@24,49`

### main / Library / office
- **d** library desk floats 5.3 ft from the nearest wall: put its back to a wall  `at [24.0, 9.0, 2.3, 30.0, 12.0, 2.5]`  `d:main:Library / office:library desk floating@27,10`

### main / Pantry
- **d** pantry shelving N (top z 8.0) stands across window W31 (sill z 3.5)  `at [104.2, 47.8, 0.0, 107.3, 49.3, 8.0]`  `d:main:Pantry:pantry shelving N W31@106,49`
- **h** window W31 (N wall, z 3.50 to 10.50): partitions_main (partition) stands in it at x 107.30 to 107.80, y 49.00 to 49.30 (1.05 cu ft)  `at [107.3, 49.0, 3.52, 107.8, 49.3, 10.5]`  `h:main:Pantry:W31 partition@108,49`

### main / Powder
- **d** powder wc stands in the clear path of 1-pwd  `at [15.6, 32.85, 0.0, 18.0, 34.15, 1.4]`  `d:main:Powder:powder wc door 1-pwd@17,34`

### second / Ensuite
- **d** shower W1 (top z 20.8) stands across window W06 (sill z 17.5)  `at [18.8, 0.8, 14.0, 23.5, 5.3, 20.8]`  `d:second:Ensuite:shower W1 W06@21,3`
- **d** shower W2 (top z 20.8) stands across window W22 (sill z 17.5)  `at [18.8, 44.7, 14.0, 23.5, 49.2, 20.8]`  `d:second:Ensuite:shower W2 W22@21,47`
- **d** shower E2 (top z 20.8) stands across window W28 (sill z 17.5)  `at [88.5, 44.7, 14.0, 93.2, 49.2, 20.8]`  `d:second:Ensuite:shower E2 W28@91,47`
- **d** shower E1 (top z 20.8) stands across window W12 (sill z 17.5)  `at [88.5, 0.8, 14.0, 93.2, 5.3, 20.8]`  `d:second:Ensuite:shower E1 W12@91,3`

### attic / Attic bath
- **d** attic vanity stands in the clear path of 3-bath  `at [20.0, 28.5, 28.0, 24.5, 30.6, 30.8]`  `d:attic:Attic bath:attic vanity door 3-bath@22,30`
- **d** attic vanity E stands in the clear path of 3-bathE  `at [87.0, 28.5, 28.0, 91.5, 30.6, 30.8]`  `d:attic:Attic bath:attic vanity E door 3-bathE@89,30`

### attic / Office
- **d** office desk stands in the clear path of 3-off  `at [77.2, 28.6, 30.3, 83.2, 31.5, 30.5]`  `d:attic:Office:office desk door 3-off@80,30`

### attic / Rec room
- **b** Attic stair: the well opens into the hollow between floors, 458 cu ft at z 24.10 to 27.83: line the well  `at [51.4, 25.0, 24.1, 60.6, 49.16, 27.83]`  `b:attic:Rec room:attic_stair well@56,37`
- **c** light fixture inside stone  `at [51.67, 4.75, 38.2]`  `c:attic:Rec room:light in solid@52,5`
- **c** light fixture inside stone  `at [51.67, 45.25, 38.2]`  `c:attic:Rec room:light in solid@52,45`
- **c** light fixture inside stone  `at [60.33, 4.75, 38.2]`  `c:attic:Rec room:light in solid@60,5`
- **c** light fixture inside stone  `at [60.33, 45.25, 38.2]`  `c:attic:Rec room:light in solid@60,45`

## Warnings (11)

### basement / AV / storage
- **c** 6 bare area light(s) with nothing above them (no fixture is drawn; give the room a ceiling or hang them from the joists)  `at [5.65, 29.26, -2.02, 15.55, 45.29, -2.02]`  `c:basement:AV / storage:bare lights@11,37`

### basement / Mechanical / unfinished
- **c** 24 bare area light(s) with nothing above them (no fixture is drawn; give the room a ceiling or hang them from the joists)  `at [80.5, 4.17, -2.02, 107.5, 45.83, -2.02]`  `c:basement:Mechanical / unfinished:bare lights@94,25`

### basement / Storage
- **c** 6 bare area light(s) with nothing above them (no fixture is drawn; give the room a ceiling or hang them from the joists)  `at [60.69, 4.12, -2.02, 69.56, 20.62, -2.02]`  `c:basement:Storage:bare lights@65,12`
- **g** floor_flags and thresholds share a z=-0.17 face (-z) over 25.26 sq ft in 18 place(s); seen here  `at [73.28, 3.0, -0.17, 74.0, 23.0, -0.17]`  `g:basement:Storage:floor_flags|thresholds|z-0.17@74,13`

### basement / Unfinished basement
- **c** 6 bare area light(s) with nothing above them (no fixture is drawn; give the room a ceiling or hang them from the joists)  `at [60.69, 29.38, -2.02, 69.56, 45.88, -2.02]`  `c:basement:Unfinished basement:bare lights@65,38`
- **e** also opens straight into Mechanical / unfinished (xdoor D14): rooms of different use in a row  `at [56.25, 25.25, -14.0, 74.0, 50.0, -2.0]`  `e:basement:Unfinished basement:pass-through Mechanical / unfinished@65,38`

### basement / Wine cellar
- **e** also opens straight into AV / storage (door 0-av): rooms of different use in a row  `at [21.0, 25.25, -14.0, 35.3, 49.3, -2.0]`  `e:basement:Wine cellar:pass-through AV / storage@28,37`
- **e** also opens straight into Cellar stair (stair Cellar stair): rooms of different use in a row  `at [21.0, 25.25, -14.0, 35.3, 49.3, -2.0]`  `e:basement:Wine cellar:pass-through Cellar stair@28,37`

### main / Cellar stair
- **e** also opens straight into Wine cellar (stair Cellar stair): rooms of different use in a row  `at [24.5, 30.75, 0.0, 35.3, 49.3, 12.0]`  `e:main:Cellar stair:pass-through Wine cellar@30,40`
- **f** Cellar stair: no floor straight ahead of the last tread on the walking line; you step sideways off it  `at [28.57, 37.87, 0.0]`  `f:main:Cellar stair:cellar_stair ahead main@29,38`

### main / Entry
- **b** Attic stair: the top of ceilings at z 24.10 lies open beside the tread at z 22.27 behind its rail (in the open well hollow)  `at [52.4, 26.0, 24.0, 59.6, 48.16, 24.1]`  `b:main:Entry:attic_stair walkable ceilings@56,37`

## Infos (9)

### attic / Attic bath
- **a** 2 pieces of exposed stone in the room (by design: no flat ceiling)  `at [18.5, 28.5, 28.0, 26.5, 49.3, 59.5]`  `a:attic:Attic bath:exposed@22,39`
- **a** 2 pieces of exposed stone in the room (by design: no flat ceiling)  `at [85.5, 28.5, 28.0, 93.5, 49.3, 59.5]`  `a:attic:Attic bath:exposed@90,39`

### attic / Attic bedroom east
- **a** 2 pieces of exposed stone in the room (by design: no flat ceiling)  `at [94.25, 0.7, 28.0, 111.3, 49.3, 64.25]`  `a:attic:Attic bedroom east:exposed@103,25`

### attic / Attic bedroom west
- **a** 2 pieces of exposed stone in the room (by design: no flat ceiling)  `at [0.7, 0.7, 28.0, 17.75, 49.3, 64.25]`  `a:attic:Attic bedroom west:exposed@9,25`

### attic / Gym
- **a** 3 pieces of exposed stone in the room (by design: no flat ceiling)  `at [18.5, 0.7, 28.0, 28.5, 21.5, 59.5]`  `a:attic:Gym:exposed@24,11`

### attic / Linen closet
- **a** 1 pieces of exposed stone in the room (by design: no flat ceiling)  `at [27.25, 28.5, 28.0, 35.3, 49.3, 59.5]`  `a:attic:Linen closet:exposed@31,39`

### attic / Office
- **a** 1 pieces of exposed stone in the room (by design: no flat ceiling)  `at [83.5, 28.5, 28.0, 84.5, 49.3, 59.5]`  `a:attic:Office:exposed@84,39`

### attic / Rec room
- **a** 3 pieces of exposed stone in the room (by design: no flat ceiling)  `at [38.7, 0.7, 28.0, 73.3, 49.3, 64.25]`  `a:attic:Rec room:exposed@56,25`

### attic / Studio
- **a** 3 pieces of exposed stone in the room (by design: no flat ceiling)  `at [83.5, 0.7, 28.0, 93.5, 21.5, 59.5]`  `a:attic:Studio:exposed@88,11`

## Allowed (13)

- **a** sandstone_ribs protrudes 0.76 ft into the room (0.78 cu ft) `a:main:Great hall:stone in room@49,1`: Exposed by design: the rib springs from the bare stone pier between glass bays W51 and W52; ceiling and drywall cut clean round it
- **a** sandstone_ribs protrudes 0.76 ft into the room (0.78 cu ft) `a:main:Great hall:stone in room@51,1`: Exposed by design: the rib springs from the bare stone pier between glass bays W51 and W52; ceiling and drywall cut clean round it
- **a** sandstone_ribs protrudes 0.76 ft into the room (0.78 cu ft) `a:main:Great hall:stone in room@61,1`: Exposed by design: the rib springs from the bare stone pier between glass bays W52 and W53; ceiling and drywall cut clean round it
- **a** sandstone_ribs protrudes 0.76 ft into the room (0.78 cu ft) `a:main:Great hall:stone in room@63,1`: Exposed by design: the rib springs from the bare stone pier between glass bays W52 and W53; ceiling and drywall cut clean round it
- **e** reached only through Pantry (door 1-pan), Dining (open), Breakfast / family room (open): open it off a hall, corridor, gallery or vestibule `e:main:Kitchen:enfilade@103,13`: owner: one open living area, no doors between (2026-12-18). Kitchen, dining and breakfast-family are one open zone off the hall
- **e** also opens straight into Kitchen (open): rooms of different use in a row `e:main:Dining:pass-through Kitchen@85,13`: owner: one open living area, no doors between (2026-12-18)
- **e** also opens straight into Breakfast / family room (open): rooms of different use in a row `e:main:Dining:pass-through Breakfast / family room@85,13`: owner: one open living area, no doors between (2026-12-18)
- **e** also opens straight into Kitchen (open): rooms of different use in a row `e:main:Breakfast / family room:pass-through Kitchen@90,37`: owner: one open living area, no doors between (2026-12-18)
- **e** also opens straight into Dining (open): rooms of different use in a row `e:main:Breakfast / family room:pass-through Dining@90,37`: owner: one open living area, no doors between (2026-12-18)
- **e** also opens straight into Laundry (door 1-lau): rooms of different use in a row `e:main:Mudroom:pass-through Laundry@6,40`: owner chose the mudroom-to-laundry route (2026-12-18)
- **e** reached only through Mudroom (door 1-lau): open it off a hall, corridor, gallery or vestibule `e:main:Laundry:enfilade@18,42`: owner chose the mudroom-to-laundry route (2026-12-18)
- **e** also opens straight into Wine cellar (door 0-th): rooms of different use in a row `e:basement:Movie theater:pass-through Wine cellar@18,13`: Owner asked for the basement route to pass through a large wine fridge into the theater
- **e** also opens straight into Movie theater (door 0-th): rooms of different use in a row `e:basement:Wine cellar:pass-through Movie theater@28,37`: Owner asked for the basement route to pass through a large wine fridge into the theater
