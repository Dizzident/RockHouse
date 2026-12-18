# RockHouse pre-delivery audit

Run time 11.7 s. Lights: out/viewer/layout.json (288). Allowlist: rockhouse/audit_allow.yaml.

| check | errors | warnings | info | what it guards |
|---|---|---|---|---|
| a | 32 | 0 | 9 | Stone ribs poked through bathroom drywall and ceilings, and a partition ran through a rib. Interior solids must not share space with stone where it shows. |
| b | 0 | 0 | 0 | Stair wells exposed the hollow between a ceiling and the floor above: you could see and walk between floors. Well sides must be lined, ceiling tops out of reach. |
| c | 40 | 0 | 0 | Ceiling lights were left floating in a stair well. Every light hangs from a ceiling, clear of walls, wells and head height in halls. |
| d | 15 | 0 | 0 | Tables floated mid-room and a shower glass crossed a window. Furniture stays in its room, off doors, stairs, stone and windows, backed to a wall unless it is meant to float. |
| e | 2 | 6 | 0 | Rooms were strung one after another. Every room opens off a hall, gallery, corridor or vestibule, or belongs to the room it opens from. |
| f | 0 | 0 | 0 | A stale ceiling blocked a spiral stair. Every tread needs a clear body column and headroom, and the stair must land on the floors it serves. |
| g | 1 | 1 | 0 | Coplanar faces of two parts flicker (z-fighting) in the game. |

## Errors (90)

### basement / AV / storage
- **c** light floats: nothing within 0.35 ft above its mount at z -2.00  `at [5.65, 29.26, -2.15]`  `c:basement:AV / storage:light floating@6,29`
- **c** light floats: nothing within 0.35 ft above its mount at z -2.00  `at [5.65, 37.27, -2.15]`  `c:basement:AV / storage:light floating@6,37`
- **c** light floats: nothing within 0.35 ft above its mount at z -2.00  `at [5.65, 45.29, -2.15]`  `c:basement:AV / storage:light floating@6,45`
- **c** light floats: nothing within 0.35 ft above its mount at z -2.00  `at [15.55, 29.26, -2.15]`  `c:basement:AV / storage:light floating@16,29`
- **c** light floats: nothing within 0.35 ft above its mount at z -2.00  `at [15.55, 37.27, -2.15]`  `c:basement:AV / storage:light floating@16,37`
- **c** light floats: nothing within 0.35 ft above its mount at z -2.00  `at [15.55, 45.29, -2.15]`  `c:basement:AV / storage:light floating@16,45`

### basement / Mechanical / unfinished
- **c** light floats: nothing within 0.35 ft above its mount at z -2.00  `at [80.5, 4.17, -2.15]`  `c:basement:Mechanical / unfinished:light floating@80,4`
- **c** light floats: nothing within 0.35 ft above its mount at z -2.00  `at [80.5, 12.5, -2.15]`  `c:basement:Mechanical / unfinished:light floating@80,12`
- **c** light floats: nothing within 0.35 ft above its mount at z -2.00  `at [80.5, 20.83, -2.15]`  `c:basement:Mechanical / unfinished:light floating@80,21`
- **c** light floats: nothing within 0.35 ft above its mount at z -2.00  `at [80.5, 29.17, -2.15]`  `c:basement:Mechanical / unfinished:light floating@80,29`
- **c** light floats: nothing within 0.35 ft above its mount at z -2.00  `at [80.5, 37.5, -2.15]`  `c:basement:Mechanical / unfinished:light floating@80,38`
- **c** light floats: nothing within 0.35 ft above its mount at z -2.00  `at [80.5, 45.83, -2.15]`  `c:basement:Mechanical / unfinished:light floating@80,46`
- **c** light floats: nothing within 0.35 ft above its mount at z -2.00  `at [89.5, 4.17, -2.15]`  `c:basement:Mechanical / unfinished:light floating@90,4`
- **c** light floats: nothing within 0.35 ft above its mount at z -2.00  `at [89.5, 12.5, -2.15]`  `c:basement:Mechanical / unfinished:light floating@90,12`
- **c** light floats: nothing within 0.35 ft above its mount at z -2.00  `at [89.5, 20.83, -2.15]`  `c:basement:Mechanical / unfinished:light floating@90,21`
- **c** light floats: nothing within 0.35 ft above its mount at z -2.00  `at [89.5, 29.17, -2.15]`  `c:basement:Mechanical / unfinished:light floating@90,29`
- **c** light floats: nothing within 0.35 ft above its mount at z -2.00  `at [89.5, 37.5, -2.15]`  `c:basement:Mechanical / unfinished:light floating@90,38`
- **c** light floats: nothing within 0.35 ft above its mount at z -2.00  `at [89.5, 45.83, -2.15]`  `c:basement:Mechanical / unfinished:light floating@90,46`
- **c** light floats: nothing within 0.35 ft above its mount at z -2.00  `at [98.5, 4.17, -2.15]`  `c:basement:Mechanical / unfinished:light floating@98,4`
- **c** light floats: nothing within 0.35 ft above its mount at z -2.00  `at [98.5, 12.5, -2.15]`  `c:basement:Mechanical / unfinished:light floating@98,12`
- **c** light floats: nothing within 0.35 ft above its mount at z -2.00  `at [98.5, 20.83, -2.15]`  `c:basement:Mechanical / unfinished:light floating@98,21`
- **c** light floats: nothing within 0.35 ft above its mount at z -2.00  `at [98.5, 29.17, -2.15]`  `c:basement:Mechanical / unfinished:light floating@98,29`
- **c** light floats: nothing within 0.35 ft above its mount at z -2.00  `at [98.5, 37.5, -2.15]`  `c:basement:Mechanical / unfinished:light floating@98,38`
- **c** light floats: nothing within 0.35 ft above its mount at z -2.00  `at [98.5, 45.83, -2.15]`  `c:basement:Mechanical / unfinished:light floating@98,46`
- **c** light floats: nothing within 0.35 ft above its mount at z -2.00  `at [107.5, 4.17, -2.15]`  `c:basement:Mechanical / unfinished:light floating@108,4`
- **c** light floats: nothing within 0.35 ft above its mount at z -2.00  `at [107.5, 12.5, -2.15]`  `c:basement:Mechanical / unfinished:light floating@108,12`
- **c** light floats: nothing within 0.35 ft above its mount at z -2.00  `at [107.5, 20.83, -2.15]`  `c:basement:Mechanical / unfinished:light floating@108,21`
- **c** light floats: nothing within 0.35 ft above its mount at z -2.00  `at [106.3, 29.17, -2.15]`  `c:basement:Mechanical / unfinished:light floating@106,29`
- **c** light floats: nothing within 0.35 ft above its mount at z -2.00  `at [106.3, 37.5, -2.15]`  `c:basement:Mechanical / unfinished:light floating@106,38`
- **c** light floats: nothing within 0.35 ft above its mount at z -2.00  `at [106.3, 45.83, -2.15]`  `c:basement:Mechanical / unfinished:light floating@106,46`
- **g** floor_oak and thresholds share a z=-0.17 face (-z) over 19.37 sq ft in 5 place(s); seen here  `at [76.0, 3.0, -0.17, 76.72, 23.0, -0.17]`  `g:basement:Mechanical / unfinished:floor_oak|thresholds|z-0.17@76,13`

### basement / Storage
- **c** light floats: nothing within 0.35 ft above its mount at z -2.00  `at [60.69, 4.13, -2.15]`  `c:basement:Storage:light floating@61,4`
- **c** light floats: nothing within 0.35 ft above its mount at z -2.00  `at [60.69, 12.37, -2.15]`  `c:basement:Storage:light floating@61,12`
- **c** light floats: nothing within 0.35 ft above its mount at z -2.00  `at [60.69, 20.62, -2.15]`  `c:basement:Storage:light floating@61,21`
- **c** light floats: nothing within 0.35 ft above its mount at z -2.00  `at [69.56, 4.13, -2.15]`  `c:basement:Storage:light floating@70,4`
- **c** light floats: nothing within 0.35 ft above its mount at z -2.00  `at [69.56, 12.37, -2.15]`  `c:basement:Storage:light floating@70,12`
- **c** light floats: nothing within 0.35 ft above its mount at z -2.00  `at [69.56, 20.62, -2.15]`  `c:basement:Storage:light floating@70,21`

### basement / Theater lobby
- **d** lobby bar floats 1.3 ft from the nearest wall: put its back to a wall  `at [40.0, 12.0, -14.0, 42.5, 24.0, -10.5]`  `d:basement:Theater lobby:lobby bar floating@41,18`

### basement / Wine cellar
- **d** tasting table stands in the clear path of 0-av  `at [23.5, 27.5, -14.0, 29.0, 30.5, -10.5]`  `d:basement:Wine cellar:tasting table door 0-av@26,29`

### main / Entry
- **a** sandstone_ribs protrudes 0.76 ft into the room (0.78 cu ft)  `at [48.5, 48.54, 21.94, 49.5, 49.3, 24.0]`  `a:main:Entry:stone in room@49,49`
- **a** sandstone_ribs protrudes 0.76 ft into the room (0.78 cu ft)  `at [50.5, 48.54, 21.94, 51.5, 49.3, 24.0]`  `a:main:Entry:stone in room@51,49`
- **a** sandstone_ribs protrudes 0.76 ft into the room (0.78 cu ft)  `at [60.5, 48.54, 21.94, 61.5, 49.3, 24.0]`  `a:main:Entry:stone in room@61,49`
- **a** sandstone_ribs protrudes 0.76 ft into the room (0.78 cu ft)  `at [62.5, 48.54, 21.94, 63.5, 49.3, 24.0]`  `a:main:Entry:stone in room@63,49`

### main / Great hall
- **a** sandstone_ribs protrudes 0.76 ft into the room (0.78 cu ft)  `at [48.5, 0.7, 21.94, 49.5, 1.46, 24.0]`  `a:main:Great hall:stone in room@49,1`
- **a** sandstone_ribs protrudes 0.76 ft into the room (0.78 cu ft)  `at [50.5, 0.7, 21.94, 51.5, 1.46, 24.0]`  `a:main:Great hall:stone in room@51,1`
- **a** sandstone_ribs protrudes 0.76 ft into the room (0.78 cu ft)  `at [60.5, 0.7, 21.94, 61.5, 1.46, 24.0]`  `a:main:Great hall:stone in room@61,1`
- **a** sandstone_ribs protrudes 0.76 ft into the room (0.78 cu ft)  `at [62.5, 0.7, 21.94, 63.5, 1.46, 24.0]`  `a:main:Great hall:stone in room@63,1`

### main / Kitchen
- **d** base cabinet S sticks 1.9 sq ft out of its room  `at [93.0, 0.7, 0.0, 111.3, 2.7, 2.83]`  `d:main:Kitchen:base cabinet S@102,2`
- **d** granite counter S sticks 2.0 sq ft out of its room  `at [93.0, 0.7, 2.83, 111.3, 2.8, 3.0]`  `d:main:Kitchen:granite counter S@102,2`
- **e** reached only through Pantry (door 1-pan), Dining (open), Breakfast / family room (open): open it off a hall, corridor, gallery or vestibule  `at [94.0, 0.7, 0.0, 111.3, 25.0, 12.0]`  `e:main:Kitchen:enfilade@103,13`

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
- **a** sandstone_ribs protrudes 1.54 ft into the room (3.08 cu ft)  `at [7.5, 47.76, 21.94, 8.5, 49.3, 26.0]`  `a:second:Bedroom 2:stone in room@8,49`
- **a** sandstone_ribs protrudes 1.54 ft into the room (3.08 cu ft)  `at [9.5, 47.76, 21.94, 10.5, 49.3, 26.0]`  `a:second:Bedroom 2:stone in room@10,49`
- **a** sandstone_ribs protrudes 1.54 ft into the room (3.08 cu ft)  `at [16.5, 47.76, 21.94, 17.5, 49.3, 26.0]`  `a:second:Bedroom 2:stone in room@17,49`

### second / Bedroom 3
- **a** sandstone_ribs protrudes 1.54 ft into the room (3.08 cu ft)  `at [94.5, 47.76, 21.94, 95.5, 49.3, 26.0]`  `a:second:Bedroom 3:stone in room@95,49`
- **a** sandstone_ribs protrudes 1.54 ft into the room (3.08 cu ft)  `at [101.5, 47.76, 21.94, 102.5, 49.3, 26.0]`  `a:second:Bedroom 3:stone in room@102,49`
- **a** sandstone_ribs protrudes 1.54 ft into the room (3.08 cu ft)  `at [103.5, 47.76, 21.94, 104.5, 49.3, 26.0]`  `a:second:Bedroom 3:stone in room@104,49`

### second / Bedroom 4
- **a** sandstone_ribs protrudes 1.54 ft into the room (3.08 cu ft)  `at [94.5, 0.7, 21.94, 95.5, 2.24, 26.0]`  `a:second:Bedroom 4:stone in room@95,1`
- **a** sandstone_ribs protrudes 1.54 ft into the room (3.08 cu ft)  `at [101.5, 0.7, 21.94, 102.5, 2.24, 26.0]`  `a:second:Bedroom 4:stone in room@102,1`
- **a** sandstone_ribs protrudes 1.54 ft into the room (3.08 cu ft)  `at [103.5, 0.7, 21.94, 104.5, 2.24, 26.0]`  `a:second:Bedroom 4:stone in room@104,1`

### second / Ensuite
- **a** sandstone_ribs protrudes 0.80 ft into the room (2.46 cu ft)  `at [18.7, 0.7, 21.94, 19.5, 2.24, 26.0]`  `a:second:Ensuite:stone in room@19,1`
- **a** sandstone_ribs protrudes 1.54 ft into the room (3.08 cu ft)  `at [25.5, 0.7, 21.94, 26.5, 2.24, 26.0]`  `a:second:Ensuite:stone in room@26,1`
- **a** sandstone_ribs protrudes 1.54 ft into the room (3.08 cu ft)  `at [27.5, 0.7, 21.94, 28.5, 2.24, 26.0]`  `a:second:Ensuite:stone in room@28,1`
- **a** sandstone_ribs protrudes 0.80 ft into the room (2.46 cu ft)  `at [18.7, 47.76, 21.94, 19.5, 49.3, 26.0]`  `a:second:Ensuite:stone in room@19,49`
- **a** sandstone_ribs protrudes 1.54 ft into the room (3.08 cu ft)  `at [25.5, 47.76, 21.94, 26.5, 49.3, 26.0]`  `a:second:Ensuite:stone in room@26,49`
- **a** sandstone_ribs protrudes 1.54 ft into the room (3.08 cu ft)  `at [27.5, 47.76, 21.94, 28.5, 49.3, 26.0]`  `a:second:Ensuite:stone in room@28,49`
- **a** sandstone_ribs protrudes 1.54 ft into the room (3.08 cu ft)  `at [83.5, 47.76, 21.94, 84.5, 49.3, 26.0]`  `a:second:Ensuite:stone in room@84,49`
- **a** sandstone_ribs protrudes 1.54 ft into the room (3.08 cu ft)  `at [85.5, 47.76, 21.94, 86.5, 49.3, 26.0]`  `a:second:Ensuite:stone in room@86,49`
- **a** sandstone_ribs protrudes 0.80 ft into the room (2.46 cu ft)  `at [92.5, 47.76, 21.94, 93.3, 49.3, 26.0]`  `a:second:Ensuite:stone in room@93,49`
- **a** sandstone_ribs protrudes 1.54 ft into the room (3.08 cu ft)  `at [83.5, 0.7, 21.94, 84.5, 2.24, 26.0]`  `a:second:Ensuite:stone in room@84,1`
- **a** sandstone_ribs protrudes 1.54 ft into the room (3.08 cu ft)  `at [85.5, 0.7, 21.94, 86.5, 2.24, 26.0]`  `a:second:Ensuite:stone in room@86,1`
- **a** sandstone_ribs protrudes 0.80 ft into the room (2.46 cu ft)  `at [92.5, 0.7, 21.94, 93.3, 2.24, 26.0]`  `a:second:Ensuite:stone in room@93,1`
- **d** shower W1 (top z 20.8) stands across window W06 (sill z 17.5)  `at [18.8, 0.8, 14.0, 23.5, 5.3, 20.8]`  `d:second:Ensuite:shower W1 W06@21,3`
- **d** shower W2 (top z 20.8) stands across window W22 (sill z 17.5)  `at [18.8, 44.7, 14.0, 23.5, 49.2, 20.8]`  `d:second:Ensuite:shower W2 W22@21,47`
- **d** shower E2 (top z 20.8) stands across window W28 (sill z 17.5)  `at [88.5, 44.7, 14.0, 93.2, 49.2, 20.8]`  `d:second:Ensuite:shower E2 W28@91,47`
- **d** shower E1 (top z 20.8) stands across window W12 (sill z 17.5)  `at [88.5, 0.8, 14.0, 93.2, 5.3, 20.8]`  `d:second:Ensuite:shower E1 W12@91,3`

### second / Primary bedroom
- **a** sandstone_ribs protrudes 1.54 ft into the room (3.08 cu ft)  `at [7.5, 0.7, 21.94, 8.5, 2.24, 26.0]`  `a:second:Primary bedroom:stone in room@8,1`
- **a** sandstone_ribs protrudes 1.54 ft into the room (3.08 cu ft)  `at [9.5, 0.7, 21.94, 10.5, 2.24, 26.0]`  `a:second:Primary bedroom:stone in room@10,1`
- **a** sandstone_ribs protrudes 1.54 ft into the room (3.08 cu ft)  `at [16.5, 0.7, 21.94, 17.5, 2.24, 26.0]`  `a:second:Primary bedroom:stone in room@17,1`

### attic / Attic bath
- **d** attic vanity stands in the clear path of 3-bath  `at [20.0, 28.5, 28.0, 24.5, 30.6, 30.8]`  `d:attic:Attic bath:attic vanity door 3-bath@22,30`
- **d** attic vanity E stands in the clear path of 3-bathE  `at [87.0, 28.5, 28.0, 91.5, 30.6, 30.8]`  `d:attic:Attic bath:attic vanity E door 3-bathE@89,30`

### attic / Office
- **d** office desk stands in the clear path of 3-off  `at [77.2, 28.6, 30.3, 83.2, 31.5, 30.5]`  `d:attic:Office:office desk door 3-off@80,30`

### attic / Rec room
- **c** light fixture inside stone  `at [51.67, 4.75, 38.1]`  `c:attic:Rec room:light in solid@52,5`
- **c** light fixture inside stone  `at [51.67, 45.25, 38.1]`  `c:attic:Rec room:light in solid@52,45`
- **c** light fixture inside stone  `at [60.33, 4.75, 38.1]`  `c:attic:Rec room:light in solid@60,5`
- **c** light fixture inside stone  `at [60.33, 45.25, 38.1]`  `c:attic:Rec room:light in solid@60,45`

## Warnings (7)

### basement / Mechanical / unfinished
- **e** also opens straight into Pantry (stair Service stair): rooms of different use in a row  `at [76.0, 0.0, -14.0, 112.0, 50.0, -2.0]`  `e:basement:Mechanical / unfinished:pass-through@94,25`

### basement / Movie theater
- **e** also opens straight into Wine cellar (door 0-th): rooms of different use in a row  `at [0.7, 0.7, -14.0, 35.3, 24.75, -2.0]`  `e:basement:Movie theater:pass-through@18,13`

### basement / Storage
- **g** floor_flags and thresholds share a z=-0.17 face (-z) over 25.11 sq ft in 17 place(s); seen here  `at [73.28, 3.0, -0.17, 74.0, 23.0, -0.17]`  `g:basement:Storage:floor_flags|thresholds|z-0.17@74,13`

### basement / Wine cellar
- **e** also opens straight into Movie theater (door 0-th), AV / storage (door 0-av): rooms of different use in a row  `at [21.0, 25.25, -14.0, 35.3, 49.3, -2.0]`  `e:basement:Wine cellar:pass-through@28,37`

### main / Breakfast / family room
- **e** also opens straight into Dining (open), Kitchen (open): rooms of different use in a row  `at [76.7, 25.0, 0.0, 102.5, 49.3, 12.0]`  `e:main:Breakfast / family room:pass-through@90,37`

### main / Dining
- **e** also opens straight into Kitchen (open), Breakfast / family room (open): rooms of different use in a row  `at [76.7, 0.7, 0.0, 94.0, 25.0, 12.0]`  `e:main:Dining:pass-through@85,13`

### main / Mudroom
- **e** also opens straight into Laundry (door 1-lau): rooms of different use in a row  `at [0.7, 30.75, 0.0, 12.0, 49.3, 12.0]`  `e:main:Mudroom:pass-through@6,40`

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
