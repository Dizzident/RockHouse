# RockHouse pre-delivery audit

Run time 7.7 s. Lights: predicted from blender/build_scene.py lighting() (286). Allowlist: rockhouse/audit_allow.yaml.

| check | errors | warnings | info | what it guards |
|---|---|---|---|---|
| a | 36 | 12 | 41 | Stone ribs poked through bathroom drywall and ceilings, and a partition ran through a rib. Interior solids must not share space with stone where it shows. |
| b | 2 | 1 | 0 | Stair wells exposed the hollow between a ceiling and the floor above: you could see and walk between floors. Well sides must be lined, ceiling tops out of reach. |
| c | 4 | 4 | 0 | Ceiling lights were left floating in a stair well. Every light hangs from a ceiling, clear of walls, wells and head height in halls. |
| d | 15 | 0 | 0 | Tables floated mid-room and a shower glass crossed a window. Furniture stays in its room, off doors, stairs, stone and windows, backed to a wall unless it is meant to float. |
| e | 3 | 7 | 0 | Rooms were strung one after another. Every room opens off a hall, gallery, corridor or vestibule, or belongs to the room it opens from. |
| f | 0 | 1 | 0 | A stale ceiling blocked a spiral stair. Every tread needs a clear body column and headroom, and the stair must land on the floors it serves. |
| g | 7 | 2 | 0 | Coplanar faces of two parts flicker (z-fighting) in the game. |

## Errors (67)

### basement / Mechanical / unfinished
- **e** reached only through Unfinished basement (xdoor D14), Pantry (stair Service stair): open it off a hall, corridor, gallery or vestibule  `at [76.0, 0.0, -14.0, 112.0, 50.0, -2.0]`  `e:basement:Mechanical / unfinished:enfilade@94,25`
- **g** service_stair_structure and service_stair_treads share a x=+111.30 face (+x) over 2.35 sq ft in 21 place(s); seen here  `at [111.3, 45.6, -13.56, 111.3, 46.56, -13.36]`  `g:basement:Mechanical / unfinished:service_stair_structure|service_stair_treads|x111.3@111,46`
- **g** service_stair_structure and service_stair_treads share a x=+107.80 face (-x) over 2.35 sq ft in 21 place(s); seen here  `at [107.8, 45.6, -13.56, 107.8, 46.56, -13.36]`  `g:basement:Mechanical / unfinished:service_stair_structure|service_stair_treads|x107.8@108,46`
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
- **a** sandstone_ribs protrudes 0.76 ft into the room (0.78 cu ft); it cuts ceilings  `at [48.5, 48.54, 21.94, 49.5, 49.3, 24.0]`  `a:main:Entry:stone in room@49,49`
- **a** sandstone_ribs protrudes 0.76 ft into the room (0.78 cu ft); it cuts ceilings  `at [50.5, 48.54, 21.94, 51.5, 49.3, 24.0]`  `a:main:Entry:stone in room@51,49`
- **a** sandstone_ribs protrudes 0.76 ft into the room (0.78 cu ft); it cuts ceilings  `at [60.5, 48.54, 21.94, 61.5, 49.3, 24.0]`  `a:main:Entry:stone in room@61,49`
- **a** sandstone_ribs protrudes 0.76 ft into the room (0.78 cu ft); it cuts ceilings  `at [62.5, 48.54, 21.94, 63.5, 49.3, 24.0]`  `a:main:Entry:stone in room@63,49`

### main / Great hall
- **a** sandstone_ribs protrudes 0.76 ft into the room (0.78 cu ft); it cuts ceilings  `at [48.5, 0.7, 21.94, 49.5, 1.46, 24.0]`  `a:main:Great hall:stone in room@49,1`
- **a** sandstone_ribs protrudes 0.76 ft into the room (0.78 cu ft); it cuts ceilings  `at [50.5, 0.7, 21.94, 51.5, 1.46, 24.0]`  `a:main:Great hall:stone in room@51,1`
- **a** sandstone_ribs protrudes 0.76 ft into the room (0.78 cu ft); it cuts ceilings  `at [60.5, 0.7, 21.94, 61.5, 1.46, 24.0]`  `a:main:Great hall:stone in room@61,1`
- **a** sandstone_ribs protrudes 0.76 ft into the room (0.78 cu ft); it cuts ceilings  `at [62.5, 0.7, 21.94, 63.5, 1.46, 24.0]`  `a:main:Great hall:stone in room@63,1`
- **g** attic_stair_structure and attic_stair_treads share a x=+54.25 face (-x) over 2.35 sq ft in 21 place(s); seen here  `at [54.25, 28.0, 14.44, 54.25, 28.96, 14.64]`  `g:main:Great hall:attic_stair_structure|attic_stair_treads|x54.25@54,28`
- **g** attic_stair_structure and attic_stair_treads share a x=+57.75 face (+x) over 2.35 sq ft in 21 place(s); seen here  `at [57.75, 28.0, 14.44, 57.75, 28.96, 14.64]`  `g:main:Great hall:attic_stair_structure|attic_stair_treads|x57.75@58,28`

### main / Kitchen
- **d** base cabinet S sticks 1.9 sq ft out of its room  `at [93.0, 0.7, 0.0, 111.3, 2.7, 2.83]`  `d:main:Kitchen:base cabinet S@102,2`
- **d** granite counter S sticks 2.0 sq ft out of its room  `at [93.0, 0.7, 2.83, 111.3, 2.8, 3.0]`  `d:main:Kitchen:granite counter S@102,2`
- **e** reached only through Pantry (door 1-pan), Breakfast / family room (open), Dining (open): open it off a hall, corridor, gallery or vestibule  `at [94.0, 0.7, 0.0, 111.3, 25.0, 12.0]`  `e:main:Kitchen:enfilade@103,13`

### main / Laundry
- **d** washer dryer (top z 3.2) stands across window W19 (sill z 1.8)  `at [13.0, 46.8, 0.0, 18.8, 49.25, 3.2]`  `d:main:Laundry:washer dryer W19@16,48`
- **e** reached only through Mudroom (door 1-lau): open it off a hall, corridor, gallery or vestibule  `at [12.5, 35.5, 0.0, 24.0, 49.3, 12.0]`  `e:main:Laundry:enfilade@18,42`

### main / Library / office
- **d** library desk floats 5.3 ft from the nearest wall: put its back to a wall  `at [24.0, 9.0, 2.3, 30.0, 12.0, 2.5]`  `d:main:Library / office:library desk floating@27,10`

### main / Pantry
- **d** pantry shelving N (top z 8.0) stands across window W31 (sill z 3.5)  `at [104.2, 47.8, 0.0, 107.3, 49.3, 8.0]`  `d:main:Pantry:pantry shelving N W31@106,49`

### main / Powder
- **d** powder wc stands in the clear path of 1-pwd  `at [15.6, 32.85, 0.0, 18.0, 34.15, 1.4]`  `d:main:Powder:powder wc door 1-pwd@17,34`

### second / Bedroom 2
- **a** sandstone_ribs protrudes 1.54 ft into the room (3.08 cu ft); it cuts ceilings  `at [7.5, 47.76, 21.94, 8.5, 49.3, 26.0]`  `a:second:Bedroom 2:stone in room@8,49`
- **a** sandstone_ribs protrudes 1.54 ft into the room (3.08 cu ft); it cuts ceilings  `at [9.5, 47.76, 21.94, 10.5, 49.3, 26.0]`  `a:second:Bedroom 2:stone in room@10,49`
- **a** sandstone_ribs protrudes 1.54 ft into the room (3.08 cu ft); it cuts ceilings  `at [16.5, 47.76, 21.94, 17.5, 49.3, 26.0]`  `a:second:Bedroom 2:stone in room@17,49`

### second / Bedroom 3
- **a** sandstone_ribs protrudes 1.54 ft into the room (3.08 cu ft); it cuts ceilings  `at [94.5, 47.76, 21.94, 95.5, 49.3, 26.0]`  `a:second:Bedroom 3:stone in room@95,49`
- **a** sandstone_ribs protrudes 1.54 ft into the room (3.08 cu ft); it cuts ceilings  `at [101.5, 47.76, 21.94, 102.5, 49.3, 26.0]`  `a:second:Bedroom 3:stone in room@102,49`
- **a** sandstone_ribs protrudes 1.54 ft into the room (3.08 cu ft); it cuts ceilings  `at [103.5, 47.76, 21.94, 104.5, 49.3, 26.0]`  `a:second:Bedroom 3:stone in room@104,49`

### second / Bedroom 4
- **a** sandstone_ribs protrudes 1.54 ft into the room (3.08 cu ft); it cuts ceilings  `at [94.5, 0.7, 21.94, 95.5, 2.24, 26.0]`  `a:second:Bedroom 4:stone in room@95,1`
- **a** sandstone_ribs protrudes 1.54 ft into the room (3.08 cu ft); it cuts ceilings  `at [101.5, 0.7, 21.94, 102.5, 2.24, 26.0]`  `a:second:Bedroom 4:stone in room@102,1`
- **a** sandstone_ribs protrudes 1.54 ft into the room (3.08 cu ft); it cuts ceilings  `at [103.5, 0.7, 21.94, 104.5, 2.24, 26.0]`  `a:second:Bedroom 4:stone in room@104,1`

### second / Ensuite
- **a** sandstone_ribs protrudes 0.80 ft into the room (2.46 cu ft); it cuts ceilings  `at [18.7, 0.7, 21.94, 19.5, 2.24, 26.0]`  `a:second:Ensuite:stone in room@19,1`
- **a** sandstone_ribs protrudes 1.54 ft into the room (3.08 cu ft); it cuts ceilings  `at [25.5, 0.7, 21.94, 26.5, 2.24, 26.0]`  `a:second:Ensuite:stone in room@26,1`
- **a** sandstone_ribs protrudes 1.54 ft into the room (3.08 cu ft); it cuts ceilings  `at [27.5, 0.7, 21.94, 28.5, 2.24, 26.0]`  `a:second:Ensuite:stone in room@28,1`
- **a** sandstone_ribs protrudes 0.80 ft into the room (2.46 cu ft); it cuts ceilings  `at [18.7, 47.76, 21.94, 19.5, 49.3, 26.0]`  `a:second:Ensuite:stone in room@19,49`
- **a** sandstone_ribs protrudes 1.54 ft into the room (3.08 cu ft); it cuts ceilings  `at [25.5, 47.76, 21.94, 26.5, 49.3, 26.0]`  `a:second:Ensuite:stone in room@26,49`
- **a** sandstone_ribs protrudes 1.54 ft into the room (3.08 cu ft); it cuts ceilings  `at [27.5, 47.76, 21.94, 28.5, 49.3, 26.0]`  `a:second:Ensuite:stone in room@28,49`
- **a** sandstone_ribs protrudes 1.54 ft into the room (3.08 cu ft); it cuts ceilings  `at [83.5, 47.76, 21.94, 84.5, 49.3, 26.0]`  `a:second:Ensuite:stone in room@84,49`
- **a** sandstone_ribs protrudes 1.54 ft into the room (3.08 cu ft); it cuts ceilings  `at [85.5, 47.76, 21.94, 86.5, 49.3, 26.0]`  `a:second:Ensuite:stone in room@86,49`
- **a** sandstone_ribs protrudes 0.80 ft into the room (2.46 cu ft); it cuts ceilings  `at [92.5, 47.76, 21.94, 93.3, 49.3, 26.0]`  `a:second:Ensuite:stone in room@93,49`
- **a** sandstone_ribs protrudes 1.54 ft into the room (3.08 cu ft); it cuts ceilings  `at [83.5, 0.7, 21.94, 84.5, 2.24, 26.0]`  `a:second:Ensuite:stone in room@84,1`
- **a** sandstone_ribs protrudes 1.54 ft into the room (3.08 cu ft); it cuts ceilings  `at [85.5, 0.7, 21.94, 86.5, 2.24, 26.0]`  `a:second:Ensuite:stone in room@86,1`
- **a** sandstone_ribs protrudes 0.80 ft into the room (2.46 cu ft); it cuts ceilings  `at [92.5, 0.7, 21.94, 93.3, 2.24, 26.0]`  `a:second:Ensuite:stone in room@93,1`
- **a** a face of partitions_second stands inside stone: the wall runs through the stone  `at [18.5, 0.7, 21.94, 18.7, 2.24, 26.0]`  `a:second:Ensuite:partitions_second@19,1`
- **a** a face of partitions_second stands inside stone: the wall runs through the stone  `at [18.5, 47.76, 21.94, 18.7, 49.3, 26.0]`  `a:second:Ensuite:partitions_second@19,49`
- **a** a face of partitions_second stands inside stone: the wall runs through the stone  `at [93.3, 0.7, 21.94, 93.5, 2.24, 26.0]`  `a:second:Ensuite:partitions_second@93,1`
- **a** a face of partitions_second stands inside stone: the wall runs through the stone  `at [93.3, 47.76, 21.94, 93.5, 49.3, 26.0]`  `a:second:Ensuite:partitions_second@93,49`
- **d** shower W1 (top z 20.8) stands across window W06 (sill z 17.5)  `at [18.8, 0.8, 14.0, 23.5, 5.3, 20.8]`  `d:second:Ensuite:shower W1 W06@21,3`
- **d** shower W2 (top z 20.8) stands across window W22 (sill z 17.5)  `at [18.8, 44.7, 14.0, 23.5, 49.2, 20.8]`  `d:second:Ensuite:shower W2 W22@21,47`
- **d** shower E2 (top z 20.8) stands across window W28 (sill z 17.5)  `at [88.5, 44.7, 14.0, 93.2, 49.2, 20.8]`  `d:second:Ensuite:shower E2 W28@91,47`
- **d** shower E1 (top z 20.8) stands across window W12 (sill z 17.5)  `at [88.5, 0.8, 14.0, 93.2, 5.3, 20.8]`  `d:second:Ensuite:shower E1 W12@91,3`

### second / Primary bedroom
- **a** sandstone_ribs protrudes 1.54 ft into the room (3.08 cu ft); it cuts ceilings  `at [7.5, 0.7, 21.94, 8.5, 2.24, 26.0]`  `a:second:Primary bedroom:stone in room@8,1`
- **a** sandstone_ribs protrudes 1.54 ft into the room (3.08 cu ft); it cuts ceilings  `at [9.5, 0.7, 21.94, 10.5, 2.24, 26.0]`  `a:second:Primary bedroom:stone in room@10,1`
- **a** sandstone_ribs protrudes 1.54 ft into the room (3.08 cu ft); it cuts ceilings  `at [16.5, 0.7, 21.94, 17.5, 2.24, 26.0]`  `a:second:Primary bedroom:stone in room@17,1`

### attic / Attic bath
- **d** attic vanity stands in the clear path of 3-bath  `at [20.0, 28.5, 28.0, 24.5, 30.6, 30.8]`  `d:attic:Attic bath:attic vanity door 3-bath@22,30`
- **d** attic vanity E stands in the clear path of 3-bathE  `at [87.0, 28.5, 28.0, 91.5, 30.6, 30.8]`  `d:attic:Attic bath:attic vanity E door 3-bathE@89,30`

### attic / Office
- **d** office desk stands in the clear path of 3-off  `at [77.2, 28.6, 30.3, 83.2, 31.5, 30.5]`  `d:attic:Office:office desk door 3-off@80,30`

### attic / Rec room
- **b** Attic stair: the well opens into the hollow between floors, 462 cu ft at z 24.10 to 27.83: line the well  `at [51.25, 25.0, 24.1, 60.75, 49.16, 27.83]`  `b:attic:Rec room:attic_stair well@56,37`
- **c** light fixture inside stone  `at [51.67, 4.75, 38.2]`  `c:attic:Rec room:light in solid@52,5`
- **c** light fixture inside stone  `at [51.67, 45.25, 38.2]`  `c:attic:Rec room:light in solid@52,45`
- **c** light fixture inside stone  `at [60.33, 4.75, 38.2]`  `c:attic:Rec room:light in solid@60,5`
- **c** light fixture inside stone  `at [60.33, 45.25, 38.2]`  `c:attic:Rec room:light in solid@60,45`

## Warnings (27)

### basement / AV / storage
- **c** 6 bare area light(s) with nothing above them (no fixture is drawn; give the room a ceiling or hang them from the joists)  `at [5.65, 29.26, -2.02, 15.55, 45.29, -2.02]`  `c:basement:AV / storage:bare lights@11,37`

### basement / Mechanical / unfinished
- **c** 24 bare area light(s) with nothing above them (no fixture is drawn; give the room a ceiling or hang them from the joists)  `at [80.5, 4.17, -2.02, 107.5, 45.83, -2.02]`  `c:basement:Mechanical / unfinished:bare lights@94,25`

### basement / Movie theater
- **e** also opens straight into Wine cellar (door 0-th): rooms of different use in a row  `at [0.7, 0.7, -14.0, 35.3, 24.75, -2.0]`  `e:basement:Movie theater:pass-through@18,13`

### basement / Storage
- **c** 6 bare area light(s) with nothing above them (no fixture is drawn; give the room a ceiling or hang them from the joists)  `at [60.69, 4.12, -2.02, 69.56, 20.62, -2.02]`  `c:basement:Storage:bare lights@65,12`
- **g** floor_flags and thresholds share a z=-0.17 face (-z) over 25.26 sq ft in 18 place(s); seen here  `at [73.28, 3.0, -0.17, 74.0, 23.0, -0.17]`  `g:basement:Storage:floor_flags|thresholds|z-0.17@74,13`

### basement / Unfinished basement
- **c** 6 bare area light(s) with nothing above them (no fixture is drawn; give the room a ceiling or hang them from the joists)  `at [60.69, 29.38, -2.02, 69.56, 45.88, -2.02]`  `c:basement:Unfinished basement:bare lights@65,38`
- **e** also opens straight into Mechanical / unfinished (xdoor D14): rooms of different use in a row  `at [56.25, 25.25, -14.0, 74.0, 50.0, -2.0]`  `e:basement:Unfinished basement:pass-through@65,38`

### basement / Wine cellar
- **e** also opens straight into Movie theater (door 0-th), AV / storage (door 0-av), Cellar stair (stair Cellar stair): rooms of different use in a row  `at [21.0, 25.25, -14.0, 35.3, 49.3, -2.0]`  `e:basement:Wine cellar:pass-through@28,37`

### main / Breakfast / family room
- **e** also opens straight into Kitchen (open), Dining (open): rooms of different use in a row  `at [76.7, 25.0, 0.0, 102.5, 49.3, 12.0]`  `e:main:Breakfast / family room:pass-through@90,37`

### main / Cellar stair
- **e** also opens straight into Wine cellar (stair Cellar stair): rooms of different use in a row  `at [24.5, 30.75, 0.0, 35.3, 49.3, 12.0]`  `e:main:Cellar stair:pass-through@30,40`
- **f** Cellar stair: no floor straight ahead of the last tread on the walking line; you step sideways off it  `at [28.57, 37.87, 0.0]`  `f:main:Cellar stair:cellar_stair ahead main@29,38`

### main / Dining
- **e** also opens straight into Kitchen (open), Breakfast / family room (open): rooms of different use in a row  `at [76.7, 0.7, 0.0, 94.0, 25.0, 12.0]`  `e:main:Dining:pass-through@85,13`

### main / Entry
- **b** Attic stair: the top of ceilings at z 24.10 lies open beside the tread at z 22.27 behind its rail (in the open well hollow)  `at [52.25, 26.0, 24.0, 59.75, 48.16, 24.1]`  `b:main:Entry:attic_stair walkable ceilings@56,37`

### main / Mudroom
- **e** also opens straight into Laundry (door 1-lau): rooms of different use in a row  `at [0.7, 30.75, 0.0, 12.0, 49.3, 12.0]`  `e:main:Mudroom:pass-through@6,40`

### second / Gallery east
- **g** bannister_balusters and bannister_posts share a y=+11.43 face (+y) over 0.35 sq ft in 2 place(s); seen here  `at [67.27, 11.43, 14.25, 67.33, 11.43, 17.4]`  `g:second:Gallery east:bannister_balusters|bannister_posts|y11.43@67,11`

### attic / Corridor
- **a** stone passes through partitions_attic: case or notch the wall round it  `at [18.5, 21.5, 52.02, 19.5, 22.0, 58.0]`  `a:attic:Corridor:partitions_attic@19,22`
- **a** stone passes through partitions_attic: case or notch the wall round it  `at [25.5, 21.5, 52.02, 26.5, 22.0, 58.0]`  `a:attic:Corridor:partitions_attic@26,22`
- **a** stone passes through partitions_attic: case or notch the wall round it  `at [27.5, 21.5, 52.02, 28.5, 22.0, 58.0]`  `a:attic:Corridor:partitions_attic@28,22`
- **a** stone passes through partitions_attic: case or notch the wall round it  `at [18.5, 28.0, 52.02, 19.5, 28.5, 58.0]`  `a:attic:Corridor:partitions_attic@19,28`
- **a** stone passes through partitions_attic: case or notch the wall round it  `at [25.5, 28.0, 52.02, 26.5, 28.5, 58.0]`  `a:attic:Corridor:partitions_attic@26,28`
- **a** stone passes through partitions_attic: case or notch the wall round it  `at [27.5, 28.0, 52.02, 28.5, 28.5, 58.0]`  `a:attic:Corridor:partitions_attic@28,28`
- **a** stone passes through partitions_attic: case or notch the wall round it  `at [83.5, 21.5, 52.02, 84.5, 22.0, 58.0]`  `a:attic:Corridor:partitions_attic@84,22`
- **a** stone passes through partitions_attic: case or notch the wall round it  `at [85.5, 21.5, 52.02, 86.5, 22.0, 58.0]`  `a:attic:Corridor:partitions_attic@86,22`
- **a** stone passes through partitions_attic: case or notch the wall round it  `at [92.5, 21.5, 52.02, 93.5, 22.0, 58.0]`  `a:attic:Corridor:partitions_attic@93,22`
- **a** stone passes through partitions_attic: case or notch the wall round it  `at [83.5, 28.0, 52.02, 84.5, 28.5, 58.0]`  `a:attic:Corridor:partitions_attic@84,28`
- **a** stone passes through partitions_attic: case or notch the wall round it  `at [85.5, 28.0, 52.02, 86.5, 28.5, 58.0]`  `a:attic:Corridor:partitions_attic@86,28`
- **a** stone passes through partitions_attic: case or notch the wall round it  `at [92.5, 28.0, 52.02, 93.5, 28.5, 58.0]`  `a:attic:Corridor:partitions_attic@93,28`

## Infos (41)

### attic / Attic bath
- **a** 2 pieces of exposed stone in the room (by design: no flat ceiling)  `at [18.5, 28.5, 28.0, 26.5, 49.3, 59.5]`  `a:attic:Attic bath:exposed@22,39`
- **a** 2 pieces of exposed stone in the room (by design: no flat ceiling)  `at [85.5, 28.5, 28.0, 93.5, 49.3, 59.5]`  `a:attic:Attic bath:exposed@90,39`
- **a** floor_flags meets the exposed stone it passes round (by design)  `at [18.5, 46.96, 27.83, 19.5, 50.0, 28.0]`  `a:attic:Attic bath:floor_flags@19,48`
- **a** floor_flags meets the exposed stone it passes round (by design)  `at [25.5, 46.96, 27.83, 26.5, 50.0, 28.0]`  `a:attic:Attic bath:floor_flags@26,48`
- **a** floor_flags meets the exposed stone it passes round (by design)  `at [85.5, 46.96, 27.83, 86.5, 50.0, 28.0]`  `a:attic:Attic bath:floor_flags@86,48`
- **a** floor_flags meets the exposed stone it passes round (by design)  `at [92.5, 46.96, 27.83, 93.5, 50.0, 28.0]`  `a:attic:Attic bath:floor_flags@93,48`

### attic / Attic bedroom east
- **a** 2 pieces of exposed stone in the room (by design: no flat ceiling)  `at [94.25, 0.7, 28.0, 111.3, 49.3, 64.25]`  `a:attic:Attic bedroom east:exposed@103,25`
- **a** floor_oak meets the exposed stone it passes round (by design)  `at [94.5, 0.0, 27.83, 95.5, 3.04, 28.0]`  `a:attic:Attic bedroom east:floor_oak@95,2`
- **a** floor_oak meets the exposed stone it passes round (by design)  `at [101.5, 0.0, 27.83, 102.5, 3.04, 28.0]`  `a:attic:Attic bedroom east:floor_oak@102,2`
- **a** floor_oak meets the exposed stone it passes round (by design)  `at [103.5, 0.0, 27.83, 104.5, 3.04, 28.0]`  `a:attic:Attic bedroom east:floor_oak@104,2`
- **a** floor_oak meets the exposed stone it passes round (by design)  `at [94.5, 46.96, 27.83, 95.5, 50.0, 28.0]`  `a:attic:Attic bedroom east:floor_oak@95,48`
- **a** floor_oak meets the exposed stone it passes round (by design)  `at [101.5, 46.96, 27.83, 102.5, 50.0, 28.0]`  `a:attic:Attic bedroom east:floor_oak@102,48`
- **a** floor_oak meets the exposed stone it passes round (by design)  `at [103.5, 46.96, 27.83, 104.5, 50.0, 28.0]`  `a:attic:Attic bedroom east:floor_oak@104,48`

### attic / Attic bedroom west
- **a** 2 pieces of exposed stone in the room (by design: no flat ceiling)  `at [0.7, 0.7, 28.0, 17.75, 49.3, 64.25]`  `a:attic:Attic bedroom west:exposed@9,25`
- **a** floor_oak meets the exposed stone it passes round (by design)  `at [7.5, 0.0, 27.83, 8.5, 3.04, 28.0]`  `a:attic:Attic bedroom west:floor_oak@8,2`
- **a** floor_oak meets the exposed stone it passes round (by design)  `at [9.5, 0.0, 27.83, 10.5, 3.04, 28.0]`  `a:attic:Attic bedroom west:floor_oak@10,2`
- **a** floor_oak meets the exposed stone it passes round (by design)  `at [16.5, 0.0, 27.83, 17.5, 3.04, 28.0]`  `a:attic:Attic bedroom west:floor_oak@17,2`
- **a** floor_oak meets the exposed stone it passes round (by design)  `at [7.5, 46.96, 27.83, 8.5, 50.0, 28.0]`  `a:attic:Attic bedroom west:floor_oak@8,48`
- **a** floor_oak meets the exposed stone it passes round (by design)  `at [9.5, 46.96, 27.83, 10.5, 50.0, 28.0]`  `a:attic:Attic bedroom west:floor_oak@10,48`
- **a** floor_oak meets the exposed stone it passes round (by design)  `at [16.5, 46.96, 27.83, 17.5, 50.0, 28.0]`  `a:attic:Attic bedroom west:floor_oak@17,48`

### attic / Gym
- **a** 3 pieces of exposed stone in the room (by design: no flat ceiling)  `at [18.5, 0.7, 28.0, 28.5, 21.5, 59.5]`  `a:attic:Gym:exposed@24,11`
- **a** floor_oak meets the exposed stone it passes round (by design)  `at [18.5, 0.0, 27.83, 19.5, 3.04, 28.0]`  `a:attic:Gym:floor_oak@19,2`
- **a** floor_oak meets the exposed stone it passes round (by design)  `at [25.5, 0.0, 27.83, 26.5, 3.04, 28.0]`  `a:attic:Gym:floor_oak@26,2`
- **a** floor_oak meets the exposed stone it passes round (by design)  `at [27.5, 0.0, 27.83, 28.5, 3.04, 28.0]`  `a:attic:Gym:floor_oak@28,2`

### attic / Linen closet
- **a** 1 pieces of exposed stone in the room (by design: no flat ceiling)  `at [27.25, 28.5, 28.0, 35.3, 49.3, 59.5]`  `a:attic:Linen closet:exposed@31,39`
- **a** floor_oak meets the exposed stone it passes round (by design)  `at [27.5, 46.96, 27.83, 28.5, 50.0, 28.0]`  `a:attic:Linen closet:floor_oak@28,48`

### attic / Office
- **a** 1 pieces of exposed stone in the room (by design: no flat ceiling)  `at [83.5, 28.5, 28.0, 84.5, 49.3, 59.5]`  `a:attic:Office:exposed@84,39`
- **a** floor_oak meets the exposed stone it passes round (by design)  `at [83.5, 46.96, 27.83, 84.5, 50.0, 28.0]`  `a:attic:Office:floor_oak@84,48`

### attic / Rec room
- **a** 3 pieces of exposed stone in the room (by design: no flat ceiling)  `at [38.7, 0.7, 28.0, 73.3, 49.3, 64.25]`  `a:attic:Rec room:exposed@56,25`
- **a** floor_oak meets the exposed stone it passes round (by design)  `at [48.5, 0.0, 27.83, 49.5, 3.04, 28.0]`  `a:attic:Rec room:floor_oak@49,2`
- **a** floor_oak meets the exposed stone it passes round (by design)  `at [50.5, 0.0, 27.83, 51.5, 3.04, 28.0]`  `a:attic:Rec room:floor_oak@51,2`
- **a** floor_oak meets the exposed stone it passes round (by design)  `at [48.5, 46.96, 27.83, 49.5, 50.0, 28.0]`  `a:attic:Rec room:floor_oak@49,48`
- **a** floor_oak meets the exposed stone it passes round (by design)  `at [50.5, 46.96, 27.83, 51.5, 50.0, 28.0]`  `a:attic:Rec room:floor_oak@51,48`
- **a** floor_oak meets the exposed stone it passes round (by design)  `at [60.5, 0.0, 27.83, 61.5, 3.04, 28.0]`  `a:attic:Rec room:floor_oak@61,2`
- **a** floor_oak meets the exposed stone it passes round (by design)  `at [62.5, 0.0, 27.83, 63.5, 3.04, 28.0]`  `a:attic:Rec room:floor_oak@63,2`
- **a** floor_oak meets the exposed stone it passes round (by design)  `at [60.5, 46.96, 27.83, 61.5, 50.0, 28.0]`  `a:attic:Rec room:floor_oak@61,48`
- **a** floor_oak meets the exposed stone it passes round (by design)  `at [62.5, 46.96, 27.83, 63.5, 50.0, 28.0]`  `a:attic:Rec room:floor_oak@63,48`

### attic / Studio
- **a** 3 pieces of exposed stone in the room (by design: no flat ceiling)  `at [83.5, 0.7, 28.0, 93.5, 21.5, 59.5]`  `a:attic:Studio:exposed@88,11`
- **a** floor_oak meets the exposed stone it passes round (by design)  `at [83.5, 0.0, 27.83, 84.5, 3.04, 28.0]`  `a:attic:Studio:floor_oak@84,2`
- **a** floor_oak meets the exposed stone it passes round (by design)  `at [85.5, 0.0, 27.83, 86.5, 3.04, 28.0]`  `a:attic:Studio:floor_oak@86,2`
- **a** floor_oak meets the exposed stone it passes round (by design)  `at [92.5, 0.0, 27.83, 93.5, 3.04, 28.0]`  `a:attic:Studio:floor_oak@93,2`
