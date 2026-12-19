# Masonry heater concepts (great hall, west cross wall)

This is a concept study only. Each script opens `out/rockhouse.blend`, builds one heater on the bare sandstone west cross wall
(hall face x = 38), changes only what that option requires (gallery trim, door move, seating), and renders two views. It never
saves over the house model. Nothing here is integrated into `rockhouse/` yet; that waits for the owner's choice.

```
blender -b out/rockhouse.blend --python-exit-code 1 -P concepts/heater/a_chimney_mass.py     # also b_inglenook, c_monolith, d_corbelled_hood
        -- [--quick] [--view hall|detail] [--spp 64] [--eye x,y,z --target x,y,z --lens mm --shift s --exp e]
uv run python -m concepts.heater.sizing                                                    # firebox, gas path, output, chimney stack check
```

Output goes to `/games/Projects/RockHouse/out/heater_concepts/`:
* `<X>_<name>_hall.png`: eye height 5.5 ft, 24-27 ft from the heater.
* `<X>_<name>_detail.png`: the fire and the stone, from 8-10 ft away.
* `<X>_<name>.json`: quantities, sizing and checks.

Renders are 1600x900 at 64 samples (OptiX, denoised).

`common.py` holds the shared parts:
* Photo-textured materials: the house's `ashlar`, plus black diabase (polished, honed, flamed), soapstone and firebrick.
* Coursed masses with quoins and real joints.
* Voussoir arches, spandrels and flat arches.
* The firebox, with lining, glass door, logs and flame.
* The chimney through the rec room to the stack.
* The gallery trim, the basement pier and the seating.

## Shared basis (all four)

* **Heater**: a Finnish contraflow (ASTM E1602 / EN 15544 rules, assumed; the E1602 text itself was not available):
  * Firebrick firebox of 24 x 22 x 39-42 in, with a glass door of 18 x 20 in.
  * Gas path of at least 1.3 * sqrt(fuel kg) m, through smoke channels lined in firebrick and walled in at least 5 in of stone.
  * Outer heater walls at least 8 in thick, so combustibles can be 4 in away.
  * 20 in hearth; 48 in kept clear in front of the door; 8 in or more below the gallery deck where a heater sits under it.
  * Combustion air from outdoors by a duct under the hearth.
  * Soapstone only where it is seen and touched (bench seats).
* **Chimney**: the flue rises in the breast through the hall ceiling and up the rec-room wall. In the rec room the breast
  carries a flue-warmed stone bench, which is the stone feature there. The flue then rakes at 30 degrees inside the 2 ft
  cross wall to the ridge line, where it becomes a 4 x 4 ft granite stack astride the ridge (x 35-39, y 23-27):
  * The stack sits on the ridge, so it has no uphill side: no cricket, no dam, no sealant.
  * It has a drip course and a lapped stone collar on the granite roof, and a stone cap on four posts with side outlets.
  * It keeps a 2 in air space at the floors.
  * The flue is 12 x 16 in stone, with a replaceable 8 in 904L/316Ti stainless liner as the wear part.
* **Stack checks** (stone only, no steel). Top z 74.4 ft, 8.3 ft free, 85 kN. All pass:

  | Check | Demand | Capacity | Factor of safety |
  |---|---|---|---|
  | Seismic rocking | 0.24 g | 0.48 g | 2.0 |
  | Sliding | | | 2.5 |
  | Wind | 5.9 kNm | 51.6 kNm | 8.8 |

  It ends 3 ft above the ridge saddle.
* **Load path**: each heater stands on a sandstone pier in the basement theater lobby, from the rock bench beside the
  cross-wall footing. A heater is 45-76 t. The pier displaces the lobby bar, or door D12, as listed per option.
* **Seating**: the hall's sofa group is replaced by a sofa, two lounge chairs and a black granite table, all facing the
  fire, against no route.
* **Heat**: one firing of about 30 kg of dry wood lasts about 2 h. It stores 94-104 kWh and gives an average of 8-9 kW
  over 12 h, or 4 kW over 24 h. Surfaces run at about 140-180 F. In deep cold, fire it twice a day.

## A. Full-height chimney mass (`a_chimney_mass.py`)

**Design**: a monumental sandstone breast in the south bay of the wall (y 3.0-10.25), rising the full 24 ft to the ceiling:
* At the base, a black honed diabase band holding the fire door, with a polished black tympanum.
* Over the door, a semicircular voussoir arch (4.2 ft span, 15 in ring) with a keystone.
* At 10.5 ft, a black weathering stone steps the base mass back to the breast.
* A black string course at the gallery's old floor line, and a black cornice under the ceiling.

**Size and weight**:
* Size: 7.25 ft wide x 5.25 ft deep at the base (3.5 ft above 10.5 ft) x 24 ft.
* Sandstone 624 ft3 (41.6 t), black diabase 82 ft3 (6.8 t), firebrick 18 ft3, soapstone 4 ft3, plus the shared granite stack (19 t).
* About 69 t in all.

**Heat**: firebox 24 x 22 x 42 in, 32 kg a firing, 104 kWh, 8.7 kW over 12 h, 4.3 kW over 24 h. The gas path is 7.7 m.
With 31 t of active mass it is the slowest, most even heater of the four.

**How the stone carries it**: everything is stacked masonry; the arch carries the breast over the door. Standing free, the
breast resists rocking up to 0.28 g, against about 0.20 g demand. Even so, it should be bonded to the cross wall with
through-headers every few courses, so that wall and breast act as one.

**Routes and furniture**:
* The gallery's dead-end south leg (y 0.7-11.5, no door off it) is removed, so the breast rises clear and the west bay of
  the big window becomes two storeys of glass. The new gallery end gets an oak fascia and a glass guard.
* In the basement, door D12 moves north to y 12 and the lobby bar to y 14.5-24.
* The spiral stair, the bridge and all doors are untouched.
* Seating is in the south third of the hall.

**Relative cost**: about 1.4.

**Weak points**:
* It is tall and slender, and needs the bond into the cross wall.
* Above about 14 ft the breast is a stone shell round the flue: it looks massive but stores little heat.
* It loses the south gallery leg.
* The fire door is small against a 24 ft mass.
* The seating sits by the south glass, which brings glare on bright days.

## B. Inglenook (`b_inglenook.py`)

**Design**: a room within the hall, in the middle bay (y 14.25-25.25) under the gallery. Nothing is cut.
* Two 1.75 ft sandstone cheeks project 8 ft from the cross wall.
* A semicircular barrel vault over a 7.5 ft nook. On the hall face its arch is ablaq: black diabase and sandstone voussoirs
  alternate, with a sandstone keystone, and the arch is set 2 in proud.
* At the back, the heater's black honed face holds the fire door.
* Along each cheek runs a heated bench (the Finnish warm bench): sandstone with a soapstone seat. The flue gases loop
  through the benches before the chimney.
* A black coping sits 8 in under the gallery deck.
* A 3 x 1.5 ft breast carries the flue up behind the gallery.

**Size and weight**:
* Size: 11 ft wide x 8 ft deep x 11.4 ft; the nook is 7.5 ft wide and 4.5 ft deep; the benches are 4 ft x 1.5 ft at 18 in.
* Sandstone 679 ft3 (45 t), diabase 62 ft3 (5.2 t), firebrick 20 ft3, soapstone 6 ft3, plus the stack.
* About 71 t.

**Heat**: same firebox as A, 32 kg, 104 kWh, 8.7 kW over 12 h. It has the longest gas path (9.3 m, with the bench loops),
so the most heat goes into the stone; 18.5 t of active mass. The benches stay warm for most of a day.

**How the stone carries it**:
* The vault is a true voussoir barrel. Its thrust goes into the 1.75 ft cheeks, which are bonded to the cross wall and
  buttressed by the benches.
* The benches are solid masonry on the floor.
* It is the most "Roman" structure of the four, with no cantilevers at all.

**Routes and furniture**:
* It sits between the library door D15 and the corridor door D10. Its north cheek face is 3 in from the D10 opening, so
  D10 is reached from the hall side, past the cheek's end.
* The spiral is 4 ft clear of the nook's NE corner.
* The gallery is untouched.
* In the basement, the lobby bar moves to y 5.75-13.75.

**Relative cost**: about 1.5, for the vault centering and the bench channels.

**Weak points**:
* The gallery caps the height at 11.4 ft, so the grandeur comes from depth and enclosure, not height.
* The nook's inner faces are in shade.
* The tight corner at D10.
* The bench channels need cleanouts.

## C. Black granite monolith (`c_monolith.py`)

**Design**: one dark block in the middle bay, under the gallery, 6 ft wide x 4 ft deep x 11.4 ft:
* A full-width polished slab round the fire door (brushed-steel frame).
* Above it, a book-matched pair of polished slabs.
* Honed sides and a thin black cap.

Through its base runs one stone, a 10.5 ft x 27 in x 12 in black diabase beam with a flamed finish: the hearth bench. It
passes under the heater mass, which clamps its middle 6 ft, and cantilevers 2.25 ft out of each side on a 6 in shadow gap,
so it seems to float. Behind the face is a sandstone and firebrick contraflow core, with a final riser at the back into a
sandstone breast behind the gallery.

**Size and weight**:
* Sandstone 273 ft3 (18 t), diabase 83 ft3 (6.9 t; the bench alone is about 2 t), firebrick 18 ft3, plus the stack.
* About 45 t: the lightest option.

**Heat**: firebox 24 x 22 x 39 in, 29 kg, 94 kWh, 7.8 kW over 12 h, 3.9 kW over 24 h. The gas path is 7.0 m, right at the
minimum. With 16 t of active mass it warms up fastest and cools fastest.

**How the stone carries it**: the bench is keyed into the mass. The heater's own weight above the middle 6 ft is the
counterweight, so no corbel and no steel are needed. With self-weight plus two people (3 kN) at the tip, bending is
0.33 MPa, against an allowable 2.06 MPa (20 % of the diabase's modulus of rupture).

**Routes and furniture**: the bench ends 6 in short of D10. Nothing else moves. In the basement, the lobby bar moves to
y 5.75-13.75.

**Relative cost**: 1.0 (the baseline). The cost lies in the big polished slabs and in quarrying and handling one 2 t beam.

**Weak points**:
* The polished facing is 4 in slabs over the core. To stay metal-free, the slabs must be held by joggles and keyed returns
  into the core courses, with room for the face to expand more than the core.
* Polished black shows soot and fingerprints, and mirrors the room.
* The bench sits under the firebox floor, so its middle runs warmer than its ends. The firebox floor needs insulation over
  it to keep the gradient, and the thermal stress, low.
* It has the smallest heat store and the least height of the four.

## D. Corbelled hood (`d_corbelled_hood.py`)

**Design**: a medieval great-hall hood, in stone only:
* Two sandstone cheeks stand 5 ft out from the wall.
* On each, three carved ovolo corbel courses step out a foot apiece, to 8 ft.
* Across them, a joggled flat arch of black diabase wedges forms the lintel (10-11.75 ft).
* Above it, the hood leans back and narrows in coursed sandstone, from 10.75 ft wide to 6 ft at 19 ft, then rises as a
  breast to the ceiling under a black cornice.
* Under the hood: the heater's black face and door, a heated soapstone-topped bench along each cheek, and a flamed black hearth.

**Size and weight**:
* Size: 10.75 ft wide x 8 ft deep (5 ft at the cheeks) x 24 ft.
* Sandstone 754 ft3 (50 t), diabase 68 ft3 (5.7 t), firebrick 18 ft3, soapstone 6 ft3, plus the stack.
* About 76 t: the heaviest option.

**Heat**: 30 kg, 97 kWh, 8.1 kW over 12 h, 4.1 kW over 24 h. The gas path is 7.2 m; 17 t of active mass. The hood itself
is an enclosure round the flue: it warms, but stores little.

**How the stone carries it**:
* The hood weighs about 88 kN.
* It leans back as it rises, so its centre of mass stands about 1.3 ft inside the corbel faces, over corbel tails bonded
  2 ft into the cheeks.
* The flat arch's thrust is held by the cheeks and by the hood's weight on them.
* There is no steel lintel.

**Routes and furniture** (the most disruptive option):
* The hood is wider than the south bay, so the library door D15 moves 3.75 ft north, to y 14.25-17.75. The old opening is
  walled up in ashlar, dressed on both faces. The library's north shelves shorten to y 18.25-23. The picture on that wall
  comes down.
* The gallery's dead-end south leg is removed back to y 14.5. Door D11 at y 15-18 keeps its landing.
* The west window bay becomes full-height glass.
* In the basement, D12 moves north of the pier (to about y 15.5) and the lobby bar to y 18.25-24.

**Relative cost**: about 1.8, for the carving, the hood courses, the door move and the gallery work.

**Weak points**:
* The cost.
* It has the most changes to the existing plan.
* The hood's sloping top faces collect dust.
* The cheeks end 6 in from the moved D15.
* The lean-back hood needs careful centering while it is built.

## Open items (for whichever option is chosen)

* The ASTM E1602 text was not available. Sizing follows EN 15544-style rules and IRC R1002/R1003, labelled as assumptions
  in `sizing.py`. Check it against E1602 and the heater mason's software before construction.
* Draft is about 93 Pa through the roughly 70 ft flue, which is strong. The design needs a flue damper and draft regulation
  (overdraft is the stack's weak point).
* The seismic values are provisional (the house's Sa(0.2) = 0.20).
* A's breast must be bonded to the cross wall.
* C's facing needs mechanical keying, with no anchors.
* The basement pier, the D12 and bar moves, and the rec-room bench are noted but not modelled in detail.
