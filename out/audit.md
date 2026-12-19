# RockHouse pre-delivery audit

Run time 14.9 s. Lights: out/viewer/layout.json (299). Allowlist: rockhouse/audit_allow.yaml.

| check | errors | warnings | info | what it guards |
|---|---|---|---|---|
| a | 0 | 0 | 9 | Stone ribs poked through bathroom drywall and ceilings, and a partition ran through a rib. Interior solids must not share space with stone where it shows. |
| b | 0 | 0 | 0 | Stair wells exposed the hollow between a ceiling and the floor above: you could see and walk between floors. Well sides must be lined, ceiling tops out of reach. |
| c | 0 | 0 | 0 | Ceiling lights were left floating in a stair well. Every light hangs from a ceiling, clear of walls, wells and head height in halls. |
| d | 0 | 0 | 0 | Tables floated mid-room and a shower glass crossed a window. Furniture stays in its room, off doors, stairs, stone and windows, backed to a wall unless it is meant to float. |
| e | 0 | 2 | 0 | Rooms were strung one after another. Every room opens off a hall, gallery, corridor or vestibule, or belongs to the room it opens from. |
| f | 0 | 0 | 0 | A stale ceiling blocked a spiral stair. Every tread needs a clear body column and headroom, and the stair must land on the floors it serves. |
| g | 0 | 0 | 0 | Coplanar faces of two parts flicker (z-fighting) in the game. |
| h | 0 | 0 | 0 | The entry's gallery windows ran up past the hall ceiling: glass disappeared into the ceiling. Openings and glass stay clear of ceilings, floors, partitions and stairs. |
| i | 0 | 0 | 1 | The heater is 100 t of stone through four floors: it may touch nothing it does not bear on, the bridge must never touch it, and the fire needs its clearances. |

## Warnings (2)

### basement / Mechanical / unfinished
- **e** also opens straight into Pantry (stair Service stair): rooms of different use in a row  `at [76.0, 0.0, -14.0, 112.0, 50.0, -2.0]`  `e:basement:Mechanical / unfinished:pass-through Pantry@94,25`

### basement / Wine cellar
- **e** also opens straight into AV / storage (door 0-av): rooms of different use in a row  `at [21.0, 25.25, -14.0, 35.3, 49.79, -2.0]`  `e:basement:Wine cellar:pass-through AV / storage@28,38`

## Infos (10)

### main / Great hall
- **i** 26 heater parts checked; column to deck 1.05 ft at the deck  `at [56.0, 20.0, 0.0]`  `i:main:Great hall:summary@56,20`

### attic / Attic bath
- **a** 2 pieces of exposed stone in the room (by design: no flat ceiling)  `at [18.5, 28.5, 28.0, 26.75, 49.79, 59.5]`  `a:attic:Attic bath:exposed@23,39`
- **a** 2 pieces of exposed stone in the room (by design: no flat ceiling)  `at [85.25, 28.5, 28.0, 93.75, 49.79, 59.5]`  `a:attic:Attic bath:exposed@90,39`

### attic / Attic bedroom east
- **a** 2 pieces of exposed stone in the room (by design: no flat ceiling)  `at [94.25, 0.21, 28.0, 111.79, 49.79, 64.25]`  `a:attic:Attic bedroom east:exposed@103,25`

### attic / Attic bedroom west
- **a** 2 pieces of exposed stone in the room (by design: no flat ceiling)  `at [0.21, 0.21, 28.0, 17.75, 49.79, 64.25]`  `a:attic:Attic bedroom west:exposed@9,25`

### attic / Gym
- **a** 3 pieces of exposed stone in the room (by design: no flat ceiling)  `at [18.5, 0.21, 28.0, 28.5, 21.5, 59.5]`  `a:attic:Gym:exposed@24,11`

### attic / Linen closet
- **a** 1 pieces of exposed stone in the room (by design: no flat ceiling)  `at [27.25, 28.5, 28.0, 35.3, 49.79, 59.5]`  `a:attic:Linen closet:exposed@31,39`

### attic / Office
- **a** 1 pieces of exposed stone in the room (by design: no flat ceiling)  `at [83.5, 28.5, 28.0, 84.5, 49.79, 59.5]`  `a:attic:Office:exposed@84,39`

### attic / Rec room
- **a** 293 pieces of exposed stone in the room (by design: no flat ceiling)  `at [38.7, 0.0, 28.01, 73.3, 50.0, 64.25]`  `a:attic:Rec room:exposed@56,25`

### attic / Studio
- **a** 3 pieces of exposed stone in the room (by design: no flat ceiling)  `at [83.5, 0.21, 28.0, 93.75, 21.5, 59.5]`  `a:attic:Studio:exposed@89,11`

## Allowed (33)

- **a** sandstone_ribs protrudes 0.34 ft into the room (0.16 cu ft) `a:main:Great hall:stone in room@49,0`: Exposed by design: the rib springs from the bare stone pier between glass bays W51 and W52; ceiling and drywall cut clean round it
- **a** sandstone_ribs protrudes 0.98 ft into the room (1.11 cu ft) `a:main:Great hall:stone in room@49,0`: Exposed by design: the rib springs from the bare stone pier between glass bays W51 and W52; ceiling and drywall cut clean round it
- **a** sandstone_ribs protrudes 0.34 ft into the room (0.16 cu ft) `a:main:Great hall:stone in room@51,0`: Exposed by design: the rib springs from the bare stone pier between glass bays W51 and W52; ceiling and drywall cut clean round it
- **a** sandstone_ribs protrudes 0.98 ft into the room (1.11 cu ft) `a:main:Great hall:stone in room@51,0`: Exposed by design: the rib springs from the bare stone pier between glass bays W51 and W52; ceiling and drywall cut clean round it
- **a** sandstone_ribs protrudes 1.46 ft into the room (1.45 cu ft) `a:main:Great hall:stone in room@49,1`: Exposed by design: the rib springs from the bare stone pier between glass bays W51 and W52; ceiling and drywall cut clean round it
- **a** sandstone_ribs protrudes 1.46 ft into the room (1.45 cu ft) `a:main:Great hall:stone in room@51,1`: Exposed by design: the rib springs from the bare stone pier between glass bays W51 and W52; ceiling and drywall cut clean round it
- **a** sandstone_ribs protrudes 0.34 ft into the room (0.16 cu ft) `a:main:Great hall:stone in room@61,0`: Exposed by design: the rib springs from the bare stone pier between glass bays W52 and W53; ceiling and drywall cut clean round it
- **a** sandstone_ribs protrudes 0.98 ft into the room (1.11 cu ft) `a:main:Great hall:stone in room@61,0`: Exposed by design: the rib springs from the bare stone pier between glass bays W52 and W53; ceiling and drywall cut clean round it
- **a** sandstone_ribs protrudes 0.34 ft into the room (0.16 cu ft) `a:main:Great hall:stone in room@63,0`: Exposed by design: the rib springs from the bare stone pier between glass bays W52 and W53; ceiling and drywall cut clean round it
- **a** sandstone_ribs protrudes 0.98 ft into the room (1.11 cu ft) `a:main:Great hall:stone in room@63,0`: Exposed by design: the rib springs from the bare stone pier between glass bays W52 and W53; ceiling and drywall cut clean round it
- **a** sandstone_ribs protrudes 1.46 ft into the room (1.45 cu ft) `a:main:Great hall:stone in room@61,1`: Exposed by design: the rib springs from the bare stone pier between glass bays W52 and W53; ceiling and drywall cut clean round it
- **a** sandstone_ribs protrudes 1.46 ft into the room (1.45 cu ft) `a:main:Great hall:stone in room@63,1`: Exposed by design: the rib springs from the bare stone pier between glass bays W52 and W53; ceiling and drywall cut clean round it
- **a** sandstone_ribs protrudes 0.98 ft into the room (1.11 cu ft) `a:main:Entry:stone in room@49,50`: owner: exposed sandstone in hall (2026-12-18)
- **a** sandstone_ribs protrudes 1.46 ft into the room (1.45 cu ft) `a:main:Entry:stone in room@49,49`: owner: exposed sandstone in hall (2026-12-18)
- **a** sandstone_ribs protrudes 0.98 ft into the room (1.11 cu ft) `a:main:Entry:stone in room@51,50`: owner: exposed sandstone in hall (2026-12-18)
- **a** sandstone_ribs protrudes 1.46 ft into the room (1.45 cu ft) `a:main:Entry:stone in room@51,49`: owner: exposed sandstone in hall (2026-12-18)
- **a** sandstone_ribs protrudes 0.34 ft into the room (0.16 cu ft) `a:main:Entry:stone in room@49,50`: owner: exposed sandstone in hall (2026-12-18)
- **a** sandstone_ribs protrudes 0.34 ft into the room (0.16 cu ft) `a:main:Entry:stone in room@51,50`: owner: exposed sandstone in hall (2026-12-18)
- **a** sandstone_ribs protrudes 0.98 ft into the room (1.11 cu ft) `a:main:Entry:stone in room@61,50`: owner: exposed sandstone in hall (2026-12-18)
- **a** sandstone_ribs protrudes 1.46 ft into the room (1.45 cu ft) `a:main:Entry:stone in room@61,49`: owner: exposed sandstone in hall (2026-12-18)
- **a** sandstone_ribs protrudes 0.98 ft into the room (1.11 cu ft) `a:main:Entry:stone in room@63,50`: owner: exposed sandstone in hall (2026-12-18)
- **a** sandstone_ribs protrudes 1.46 ft into the room (1.45 cu ft) `a:main:Entry:stone in room@63,49`: owner: exposed sandstone in hall (2026-12-18)
- **a** sandstone_ribs protrudes 0.34 ft into the room (0.16 cu ft) `a:main:Entry:stone in room@61,50`: owner: exposed sandstone in hall (2026-12-18)
- **a** sandstone_ribs protrudes 0.34 ft into the room (0.16 cu ft) `a:main:Entry:stone in room@63,50`: owner: exposed sandstone in hall (2026-12-18)
- **e** reached only through Breakfast / family room (open), Dining (open), Pantry (door 1-pan): open it off a hall, corridor, gallery or vestibule `e:main:Kitchen:enfilade@103,13`: owner: one open living area, no doors between (2026-12-18). Kitchen, dining and breakfast-family are one open zone off the hall
- **e** also opens straight into Breakfast / family room (open): rooms of different use in a row `e:main:Dining:pass-through Breakfast / family room@85,13`: owner: one open living area, no doors between (2026-12-18)
- **e** also opens straight into Kitchen (open): rooms of different use in a row `e:main:Dining:pass-through Kitchen@85,13`: owner: one open living area, no doors between (2026-12-18)
- **e** also opens straight into Dining (open): rooms of different use in a row `e:main:Breakfast / family room:pass-through Dining@90,37`: owner: one open living area, no doors between (2026-12-18)
- **e** also opens straight into Kitchen (open): rooms of different use in a row `e:main:Breakfast / family room:pass-through Kitchen@90,37`: owner: one open living area, no doors between (2026-12-18)
- **e** also opens straight into Laundry (door 1-lau): rooms of different use in a row `e:main:Mudroom:pass-through Laundry@6,40`: owner chose the mudroom-to-laundry route (2026-12-18)
- **e** reached only through Mudroom (door 1-lau): open it off a hall, corridor, gallery or vestibule `e:main:Laundry:enfilade@19,43`: owner chose the mudroom-to-laundry route (2026-12-18)
- **e** also opens straight into Wine cellar (door 0-th): rooms of different use in a row `e:basement:Movie theater:pass-through Wine cellar@18,12`: Owner asked for the basement route to pass through a large wine fridge into the theater
- **e** also opens straight into Movie theater (door 0-th): rooms of different use in a row `e:basement:Wine cellar:pass-through Movie theater@28,38`: Owner asked for the basement route to pass through a large wine fridge into the theater
