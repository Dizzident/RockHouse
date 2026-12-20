# RockHouse pre-delivery audit

Run time 26.7 s. Lights: out/viewer/layout.json (305). Allowlist: rockhouse/audit_allow.yaml.

| check | errors | warnings | info | what it guards |
|---|---|---|---|---|
| a | 0 | 0 | 9 | Stone ribs poked through bathroom drywall and ceilings, and a partition ran through a rib. Interior solids must not share space with stone where it shows. |
| b | 0 | 0 | 0 | Stair wells exposed the hollow between a ceiling and the floor above: you could see and walk between floors. Well sides must be lined, ceiling tops out of reach. |
| c | 0 | 0 | 0 | Ceiling lights were left floating in a stair well. Every light hangs from a ceiling, clear of walls, wells and head height in halls. |
| d | 0 | 0 | 0 | Tables floated mid-room and a shower glass crossed a window. Furniture stays in its room, off doors, stairs, stone and windows, backed to a wall unless it is meant to float. |
| e | 0 | 0 | 0 | Rooms were strung one after another. Every room opens off a hall, gallery, corridor or vestibule, or belongs to the room it opens from. |
| f | 0 | 0 | 0 | A stale ceiling blocked a spiral stair. Every tread needs a clear body column and headroom, and the stair must land on the floors it serves. A chase stood on the service stair's top landing: a straight stair keeps a clear landing its width by 860 mm past each end. |
| g | 0 | 0 | 0 | Coplanar faces of two parts flicker (z-fighting) in the game. |
| h | 0 | 0 | 0 | The entry's gallery windows ran up past the hall ceiling: glass disappeared into the ceiling. Openings and glass stay clear of ceilings, floors, partitions and stairs. |
| i | 0 | 0 | 1 | The heater is 100 t of stone through four floors: it may touch nothing it does not bear on, the bridge must never touch it, and the fire needs its clearances. |
| j | 0 | 0 | 41 | Services last 25-50 years in a 10,000-year house: never in the stone but through designed sleeves, never on bare stone, clear of the heater, reachable from inside, with headroom, working space and the site separations. |

## Infos (51)

### basement / -
- **j** S-B passes through drywall_shell (sleeved and fire-stopped)  `at [63.53, 49.82, -13.0, 63.67, 49.96, -2.0]`  `j:basement:-:S-B|drywall_shell@64,50`
- **j** W-B passes through drywall_shell (sleeved and fire-stopped)  `at [64.14, 49.83, -12.0, 64.26, 49.95, -2.0]`  `j:basement:-:W-B|drywall_shell@64,50`
- **j** E-B passes through drywall_shell (sleeved and fire-stopped)  `at [66.73, 49.82, -12.5, 66.87, 49.96, -2.0]`  `j:basement:-:E-B|drywall_shell@67,50`

### main / -
- **j** R-F passes through drywall_shell (sleeved and fire-stopped)  `at [111.81, 37.42, 0.0, 111.97, 37.58, 7.7]`  `j:main:-:R-F|drywall_shell@112,38`
- **j** R-C passes through drywall_shell (sleeved and fire-stopped)  `at [111.81, 27.42, 0.0, 111.97, 27.58, 7.7]`  `j:main:-:R-C|drywall_shell@112,28`
- **j** C-F passes through drywall_shell (sleeved and fire-stopped)  `at [111.81, 38.92, 0.0, 111.97, 39.08, 7.4]`  `j:main:-:C-F|drywall_shell@112,39`
- **j** C-C passes through drywall_shell (sleeved and fire-stopped)  `at [111.81, 29.42, 0.0, 111.97, 29.58, 7.4]`  `j:main:-:C-C|drywall_shell@112,30`

### main / Great hall
- **i** 33 heater parts checked; column to deck 1.05 ft at the deck  `at [56.0, 20.0, 0.0]`  `i:main:Great hall:summary@56,20`

### main / Kitchen
- **j** D-K passes through drywall_shell (sleeved and fire-stopped)  `at [111.79, 12.46, 10.26, 112.0, 13.54, 11.34]`  `j:main:Kitchen:D-K|drywall_shell@112,13`

### main / Pantry
- **j** R-F passes through drywall_shell (sleeved and fire-stopped)  `at [111.79, 37.42, 7.62, 111.89, 37.58, 7.78]`  `j:main:Pantry:R-F|drywall_shell@112,38`
- **j** R-C passes through drywall_shell (sleeved and fire-stopped)  `at [111.79, 27.42, 7.62, 111.89, 27.58, 7.78]`  `j:main:Pantry:R-C|drywall_shell@112,28`
- **j** C-F passes through drywall_shell (sleeved and fire-stopped)  `at [111.79, 38.92, 7.32, 111.89, 39.08, 7.48]`  `j:main:Pantry:C-F|drywall_shell@112,39`
- **j** C-C passes through drywall_shell (sleeved and fire-stopped)  `at [111.79, 29.42, 7.32, 111.89, 29.58, 7.48]`  `j:main:Pantry:C-C|drywall_shell@112,30`
- **j** chase CP: access panel in the pantry (the east drop: 4 in stack E, DOAS supply (10 in), radiant mains east, conduits to panel E)  `at [99.5, 42.4, 0.0, 101.1, 45.0, 12.0]`  `j:main:Pantry:chase CP access@100,44`

### main / Study / laundry
- **j** chase CW: access panel in the study / laundry (4 in stack W, DOAS supply riser (8 in) to the west attic, radiant supply/return to the second floor and attic, conduits)  `at [16.6, 44.3, 0.0, 18.2, 49.6, 12.0]`  `j:main:Study / laundry:chase CW access@17,47`

### second / Bedroom 2
- **j** chase CW2: access panel in the bedroom 2 (stack W, the DOAS riser and the radiant risers on up to the west attic)  `at [16.6, 44.3, 14.0, 18.2, 47.1, 26.0]`  `j:second:Bedroom 2:chase CW2 access@17,46`

### second / Bedroom 3
- **j** chase CE: access panel in the bedroom 3 (4 in stack E from the attic bath, DOAS and radiant risers to the east attic and the rec room)  `at [93.8, 44.3, 14.0, 95.4, 47.1, 26.0]`  `j:second:Bedroom 3:chase CE access@95,46`

### attic / -
- **j** no service rises above z 34.50 (eave 35.08): no roof penetration, the heater's stack is the only one  `at [0.0, 0.0, 34.5]`  `j:attic:-:roof@0,0`

### attic / Attic bath
- **a** 2 pieces of exposed stone in the room (by design: no flat ceiling)  `at [18.5, 28.5, 28.0, 26.75, 49.79, 59.5]`  `a:attic:Attic bath:exposed@23,39`
- **a** 2 pieces of exposed stone in the room (by design: no flat ceiling)  `at [85.25, 28.5, 28.0, 93.75, 49.79, 59.5]`  `a:attic:Attic bath:exposed@90,39`
- **j** V-AW passes through attic_shower_backing (sleeved and fire-stopped)  `at [21.92, 49.51, 28.0, 22.08, 49.67, 34.5]`  `j:attic:Attic bath:V-AW|attic_shower_backing@22,50`
- **j** V-AE passes through attic_shower_backing (sleeved and fire-stopped)  `at [88.82, 49.51, 28.0, 88.98, 49.67, 34.5]`  `j:attic:Attic bath:V-AE|attic_shower_backing@89,50`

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

### - / -
- **j** 13 sleeve stones; 37 crossings of frame lines by E-W runs in the floor zones (web openings; 9 of them drawn in the plant room and storage)  `at [0.0, 0.0]`  `j:-:-:summary@0,0`

### - / site
- **j** septic tank to house: 8.1 m (over the 1.5 m required)  `at [0.0, 0.0]`  `j:-:site:sep septic tank|house@0,0`
- **j** septic tank to well: 53.4 m (over the 15 m required)  `at [0.0, 0.0]`  `j:-:site:sep septic tank|well@0,0`
- **j** septic tank to lot line: 57.9 m (over the 3 m required)  `at [0.0, 0.0]`  `j:-:site:sep septic tank|lot line@0,0`
- **j** dispersal bed to house: 15.8 m (over the 5 m required)  `at [0.0, 0.0]`  `j:-:site:sep dispersal bed|house@0,0`
- **j** dispersal bed to well: 70.1 m (over the 15 m required)  `at [0.0, 0.0]`  `j:-:site:sep dispersal bed|well@0,0`
- **j** dispersal bed to lot line: 29.6 m (over the 3 m required)  `at [0.0, 0.0]`  `j:-:site:sep dispersal bed|lot line@0,0`
- **j** well to house: 35.7 m (over the 3 m required)  `at [0.0, 0.0]`  `j:-:site:sep well|house@0,0`
- **j** well to lot line: 21.3 m (over the 3 m required)  `at [0.0, 0.0]`  `j:-:site:sep well|lot line@0,0`
- **j** propane tank to house: 11.1 m (over the 7.5 m required)  `at [0.0, 0.0]`  `j:-:site:sep propane tank|house@0,0`
- **j** propane tank to lot line: 40.2 m (over the 7.5 m required)  `at [0.0, 0.0]`  `j:-:site:sep propane tank|lot line@0,0`
- **j** propane tank to generator: 4.8 m (over the 3 m required)  `at [0.0, 0.0]`  `j:-:site:sep propane tank|generator@0,0`
- **j** generator to house: 4.7 m (over the 1.5 m required)  `at [0.0, 0.0]`  `j:-:site:sep generator|house@0,0`
- **j** battery enclosure to house: 10.5 m (over the 3 m required)  `at [0.0, 0.0]`  `j:-:site:sep battery enclosure|house@0,0`
- **j** battery enclosure to lot line: 42.7 m (over the 3 m required)  `at [0.0, 0.0]`  `j:-:site:sep battery enclosure|lot line@0,0`
- **j** battery enclosure to generator: 9.0 m (over the 3 m required)  `at [0.0, 0.0]`  `j:-:site:sep battery enclosure|generator@0,0`
- **j** battery enclosure to propane tank: 12.2 m (over the 3 m required)  `at [0.0, 0.0]`  `j:-:site:sep battery enclosure|propane tank@0,0`
- **j** bore field to well: 84.1 m (over the 15 m required)  `at [0.0, 0.0]`  `j:-:site:sep bore field|well@0,0`
- **j** bore field to house: 10.8 m (over the 3 m required)  `at [0.0, 0.0]`  `j:-:site:sep bore field|house@0,0`
- **j** bore field to dispersal bed: 33.2 m (over the 5 m required)  `at [0.0, 0.0]`  `j:-:site:sep bore field|dispersal bed@0,0`
- **j** bore field to septic tank: 34.4 m (over the 5 m required)  `at [0.0, 0.0]`  `j:-:site:sep bore field|septic tank@0,0`
- **j** bore field to lot line: 30.8 m (over the 3 m required)  `at [0.0, 0.0]`  `j:-:site:sep bore field|lot line@0,0`

## Allowed (36)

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
- **a** sandstone_ribs protrudes 1.46 ft into the room (1.45 cu ft) `a:main:Entry:stone in room@49,49`: owner: exposed sandstone in hall (2026-12-18)
- **a** sandstone_ribs protrudes 1.46 ft into the room (1.45 cu ft) `a:main:Entry:stone in room@51,49`: owner: exposed sandstone in hall (2026-12-18)
- **a** sandstone_ribs protrudes 0.98 ft into the room (1.11 cu ft) `a:main:Entry:stone in room@49,50`: owner: exposed sandstone in hall (2026-12-18)
- **a** sandstone_ribs protrudes 0.34 ft into the room (0.16 cu ft) `a:main:Entry:stone in room@49,50`: owner: exposed sandstone in hall (2026-12-18)
- **a** sandstone_ribs protrudes 0.98 ft into the room (1.11 cu ft) `a:main:Entry:stone in room@51,50`: owner: exposed sandstone in hall (2026-12-18)
- **a** sandstone_ribs protrudes 0.34 ft into the room (0.16 cu ft) `a:main:Entry:stone in room@51,50`: owner: exposed sandstone in hall (2026-12-18)
- **a** sandstone_ribs protrudes 1.46 ft into the room (1.45 cu ft) `a:main:Entry:stone in room@61,49`: owner: exposed sandstone in hall (2026-12-18)
- **a** sandstone_ribs protrudes 1.46 ft into the room (1.45 cu ft) `a:main:Entry:stone in room@63,49`: owner: exposed sandstone in hall (2026-12-18)
- **a** sandstone_ribs protrudes 0.98 ft into the room (1.11 cu ft) `a:main:Entry:stone in room@61,50`: owner: exposed sandstone in hall (2026-12-18)
- **a** sandstone_ribs protrudes 0.34 ft into the room (0.16 cu ft) `a:main:Entry:stone in room@61,50`: owner: exposed sandstone in hall (2026-12-18)
- **a** sandstone_ribs protrudes 0.98 ft into the room (1.11 cu ft) `a:main:Entry:stone in room@63,50`: owner: exposed sandstone in hall (2026-12-18)
- **a** sandstone_ribs protrudes 0.34 ft into the room (0.16 cu ft) `a:main:Entry:stone in room@63,50`: owner: exposed sandstone in hall (2026-12-18)
- **e** reached only through Breakfast / family room (open), Dining (open), Pantry (door 1-pan): open it off a hall, corridor, gallery or vestibule `e:main:Kitchen:enfilade@103,13`: owner: one open living area, no doors between (2026-12-18). Kitchen, dining and breakfast-family are one open zone off the hall
- **e** also opens straight into Kitchen (open): rooms of different use in a row `e:main:Dining:pass-through Kitchen@85,13`: owner: one open living area, no doors between (2026-12-18)
- **e** also opens straight into Breakfast / family room (open): rooms of different use in a row `e:main:Dining:pass-through Breakfast / family room@85,13`: owner: one open living area, no doors between (2026-12-18)
- **e** also opens straight into Dining (open): rooms of different use in a row `e:main:Breakfast / family room:pass-through Dining@88,37`: owner: one open living area, no doors between (2026-12-18)
- **e** also opens straight into Kitchen (open): rooms of different use in a row `e:main:Breakfast / family room:pass-through Kitchen@88,37`: owner: one open living area, no doors between (2026-12-18)
- **e** also opens straight into Study / laundry (door 1-lau): rooms of different use in a row `e:main:Mudroom:pass-through Study / laundry@6,38`: owner chose the mudroom-to-laundry route (2026-12-18)
- **e** also opens straight into Mudroom (door 1-lau): rooms of different use in a row `e:main:Study / laundry:pass-through Mudroom@24,40`: owner chose the mudroom-to-laundry route (2026-12-18), kept when the laundry and music room became the study / laundry (2026-12-20); the study also opens off the corridor (1-std)
- **e** also opens straight into Wine cellar (door 0-th): rooms of different use in a row `e:basement:Movie theater:pass-through Wine cellar@18,12`: Owner asked for the basement route to pass through a large wine fridge into the theater
- **e** also opens straight into Bar (open): rooms of different use in a row `e:basement:Wine room:pass-through Bar@40,22`: owner 2026-12-20: the spirals land in the middle of a wine room and a bar, one open basement floor with the theater lobby
- **e** also opens straight into Wine room (open): rooms of different use in a row `e:basement:Bar:pass-through Wine room@56,40`: owner 2026-12-20: the spirals land in the middle of a wine room and a bar, one open basement floor with the theater lobby
- **e** also opens straight into Mechanical / unfinished (xdoor D14): rooms of different use in a row `e:basement:Bar:pass-through Mechanical / unfinished@56,40`: owner 2026-12-20: the plant room door opens off the bar's clear path along the east cross wall, as it opened off the lower hall
- **e** reached only through Bar (xdoor D14): open it off a hall, corridor, gallery or vestibule `e:basement:Mechanical / unfinished:enfilade@94,25`: owner 2026-12-20: the plant room is reached from the open basement (the bar's clear path along the east cross wall); the bar replaced the lower hall
