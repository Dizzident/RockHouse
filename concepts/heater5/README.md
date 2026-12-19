# Masonry heater concepts, round 5 (one soapstone column, three easy textures)

This is a concept study only; nothing here is integrated into `rockhouse/`. The owner liked round 4's carving but found it too complex to
make. This round uses a single material, blue-grey-green oiled soapstone, in coursed blocks with visible fine joints. Each variant has a
carved texture that a stone shop can produce from a few block shapes.

Everything else is round 3's:
* the sunken ring of quadrant sofas;
* the bridge landing and oculus;
* the rectangle-to-square loft through the 24 ft ceiling;
* the heater core, the chimney route and the lighting;
* the same six camera views.

```
blender -b out/rockhouse.blend --python-exit-code 1 -P concepts/heater5/build.py -- --variant S1|S2|S3 [--quick] [--view entry|...] [--spp 64]
uv run python -m concepts.heater5.forms5 [S1 S2 S3]   # quantities, weights, the 3-axis tool-angle check, S2's block layout
uv run python -m concepts.heater5.sheet               # contact sheets sheet_<id>.png
```

Output is in `/games/Projects/RockHouse/out/heater_concepts5/`. Each variant has:
* six 1600x900 renders at 64 samples: `_entry`, `_seated`, `_upstairs`, `_ceiling`, `_detail`, `_night`;
* `sheet_<id>.png`, all six on one page;
* `<name>.json`, its quantities.

## Shared basis (all three)
* **One material.** Heater-grade soapstone (talc-magnesite) from the pit floor to the ceiling. That covers the firebox surround, the
  flare, the shaft and the ceiling collar. There is no second stone, no metal and nothing free-standing.
* **The form.**
  * Round 3's loft without the taper: a 5.0 x 3.4 ft soft rectangle round the firebox, flaring into a 3.0 ft rounded square.
  * Because the shaft has no taper, every shaft course is the same block.
  * The shaft ends at z 22.25 in a collar: a trumpet cove that rounds the square into a circle, a flat soffit out to r 2.65 ft, and a
    small nose up to the ceiling.
* **Coursing.**
  * 24 courses, each 1 ft high, with four blocks per course.
  * The head joints alternate course by course between the face centres and the corners, so no vertical joint runs through two courses.
  * The collar is eight identical segments of about 113 kg each. They corbel off the top course and bear on the round-3 steel frame of
    the ceiling opening for lateral load only.
  * Bed joints are hairline. A fine V shows each course.
* **Fire doors.**
  * Smooth surround with a soft raised frame round each glass door.
  * Smooth everywhere below 4.25 ft (the hand zone), except S2's four end-face roots, which are rounded and low.
* **No undercuts.** `forms5.py` measures the largest angle between the finished surface and each block's machining axis. Under 90° means
  one 3-axis ball-nose setup per block.
* **Lighting.** Eight uplights in the landing's stone collar graze the shaft and wash the collar soffit. Round 3's downlights light the
  hearth and the ring.

| | S1 twisting flutes | S2 root relief | S3 tooled field |
|---|---|---|---|
| Shaft block shapes (12 courses, 48 blocks) | 2 | 6 | 2 sawn, tooled by hand |
| Total unique shapes (96 blocks + 8 collar segments) | about 24 | about 30 | about 24 sawn |
| Worst tool angle: base and flare / shaft / collar | 78 / 74 / 63° | 88 / 84 / 77° | 78 / 56 / 48° (sawing) |
| Machining | 3-axis CNC | 3-axis CNC + two-tone finish | 3-axis or saw, then hand claw tooling |
| Relative cost (A1 = 1.0) | about 0.45 | about 0.6 | about 0.5 |
| Hearth + column | 14.6 t | 15.5 t | 14.9 t |
| Change vs round 3 (11.8 t sandstone) | +2.8 t | +3.7 t | +3.1 t |
| Column rocking FS (round 3: 6.7) | about 5.7 | about 5.6 | about 5.7 |

The unique shapes in each variant come from four places:
* **Base:** about 5 shapes, namely two plain blocks (the door faces and the end faces) and three door blocks.
* **Flare:** 8 courses, each lofted and so each different. 180-degree symmetry makes two shapes per course, 16 in all.
* **Shaft:** as in the table.
* **Collar:** one shape, used eight times.

The flare shapes are the same in all three variants, apart from the texture.

### Weight and stability
* The weight change is mostly density. Soapstone is about 2,950 kg/m³ against sandstone's 2,350, which is +25 %.
* The collar adds about 0.9 t.
* Ending the shaft at 22.25 ft takes back a little.
* Relief changes the volume very little:
  * S1's flutes remove 5.0 ft³;
  * S2's roots add 5.5 ft³;
  * S3's tooling removes 2.2 ft³.
* **Rocking:** the column's own weight rises from about 73 to about 91 kN, while the 270 kN it carries is unchanged. The rocking capacity
  (1 + 2S/W)·b/h therefore falls from 1.33 g to about 1.15 g. Against the 0.20 g demand that is an FS of about 5.7, down from 6.7: still
  ample.
* **Foundation:** the hearth pier to rock takes about 3 to 4 t more.

### Soapstone and heat (all three)
* **Conductivity:** about 3 to 6 W/m·K, roughly twice sandstone's.
  * Heat spreads sideways through the stone, so the face over the firebox has no hot spot and the whole surface warms evenly.
  * The surface also warms a little sooner after lighting.
* **Heat capacity:** the active mass in the same volume is about 10 t instead of 8 t, at about 0.98 kJ/kg·K.
  * The same 24 kg firing (78 kWh) raises the mass by about 29 K on average instead of 38 K.
  * So the surface runs cooler and releases its heat longer and more evenly.
  * Output per firing is unchanged.
* **Thermal cycling:** this is the traditional heater stone. Its talc makes it tolerant of daily heating and cooling, and it does not
  spall or craze the way many granites and sandstones can.
  * Specify heater grade.
  * Lay it dry or in soapstone or fireclay mortar.
  * Leave the usual movement gap between the firebrick firebox and the soapstone shell.
* **Softness:** Mohs 1 to 2.5. It carves and machines like a hard wood, which is why these textures are cheap.
  * It also dents and scratches: shoes and toys at the base, and rings on hands at the landing.
  * Scratches buff out with an abrasive pad and a re-oil.
  * Arrises round off softly over the years, and that is part of its character.
* **Patina:**
  * Mineral oil darkens it to the deep blue-green in the renders. Oil it monthly in the first year, then yearly. Unoiled, it is a pale
    grey-green.
  * The hand zones darken and gloss with use.
  * Food-safe mineral oil only, no sealers.

## S1: Twisting flutes
24 flutes, 0.6 in deep. Each is a circular segment meeting a flat fillet at a crisp arris, which is what makes them read. The whole section
turns 7° a foot from the flare up, about 110° in all, so the flutes and the corners of the rounded square spiral gently up the column like a
twisting trunk. The flutes stop in rounded ends at 4.25 ft and open out across the cove into the collar.
* **Block types:**
  * The twist rate is constant and the shaft does not taper, so each shaft block is the same twisted block, its top turned 7° on its
    base. There are just two shapes for the 48 shaft blocks, one for each joint stagger.
  * The inner bore is round, so the inside faces do not change with the twist.
  * About 24 unique shapes in all.
  * The collar segments carry exactly three flutes each.
* **Machining:** 3-axis CNC with a ball nose, one setup per block. The worst tool angle is 78°, on the flare. A single parametric program
  cuts the whole shaft.
* **Relative cost:** about 0.45. The fewest shapes, the shortest machine time, and no handwork beyond oiling.
* **Weight:** 14.6 t, +2.8 t.
* **Heat:** the flutes take off 0.6 in and add about 4 % of surface, so convection rises slightly. Nothing measurable otherwise.
* **Cleaning:** the easiest. Vertical flutes shed dust, so a soft brush or a dry cloth will do. The oil darkens the flute bottoms a little
  (shown), which helps them read.
* **Weak points:**
  * The flutes must line up across every bed joint to about 1 mm. A misfit shows as a step in the flute, so the CNC has to work to a
    3D model and the blocks must be dry-fitted in the shop.
  * The fillets within reach at the landing will soften with handling.
  * The twist is quiet. From the door the column reads as fluted more than twisted; from upstairs the spiral is clear.

## S2: Repeating root relief
Rounded roots, 1.3 in proud with no undercuts, braid up the shaft and fork across the collar.
* **How the pattern repeats:**
  * Eight roots cross every bed joint at the same eight points (1/16 + k/8 of the way round), with vertical tangents.
  * So any block joins any other, and the roots read as continuous.
  * Each quarter block carries one of three patterns:
    * **P0:** a sway with a rootlet;
    * **P1:** a crossing;
    * **P2:** a fusing pair with a rootlet.
  * Each pattern is set upright or inverted.
  * `forms5.py` writes the layout course by course: `P2 P2 P2 P0i`, `P1i P2 P0 P1i`, and so on.
* **Below and above the shaft:**
  * The four roots on the end faces run down the flare to the pit floor and flare out there, away from the doors.
  * The four beside the doors taper out above the hand zone.
  * At the top each root climbs the cove and forks across the collar soffit.
* **Finish:** the field is oiled dark and the roots left honed (paler). The contrast comes from the finish alone, so the relief reads from
  the door, not only at night.
* **Block types:**
  * Shaft: 6 shapes (3 patterns × 2 outlines) for the 48 blocks.
  * In all about 30 unique shapes. The flare courses carry the descending roots; the collar's 8 segments are one shape.
* **Machining:** 3-axis CNC with a ball nose. The worst tool angle is 84° on the shaft and 88° on the flare. That is workable, but tilt
  the flare blocks about 10° in the fixture, or use a tapered ball mill, to keep a margin. The finish is then a mask and an oil.
* **Relative cost:** about 0.6. More machine time for the relief, six programs, and the two-tone finish.
* **Weight:** 15.5 t, +3.7 t.
* **Heat:** the roots act as very short fins, running a degree or two cooler at their crests. No change to output.
* **Cleaning:** moderate. The rounded relief has no undercuts, so it wipes and brushes, but dust settles on top of the crossings. Re-oiling
  must keep to the field, or the two tones will slowly merge; handling darkens the roots anyway.
* **Weak points:**
  * With three patterns, someone looking for the repeat will find it.
  * The flare's 88° leaves the least machining margin.
  * Of the three, this is the closest to round 4's trees and the most work to finish.

## S3: Tooled field and polished bands
Classic drafted-margin ashlar in soapstone. Each block has a 1 in smooth margin round its edges and a claw-tooled field, slightly recessed
and dished.
* **Bands:** polished smooth bands at three heights:
  * from the pit floor to 4.25 ft (the hand zone and the fire doors);
  * at the landing, 13.25 to 17.25 ft (hand height over the guard);
  * the whole collar.
* **Look:** the tooled field reads paler and matte; the bands read dark and glossy. The texture is a craft surface, not a motif.
* **Block types:** the blocks are sawn or 3-axis profiled to the same smooth shapes as S1 without flutes: 2 shapes for the shaft, about 24
  in all. The texture is all handwork.
  * The margins are drafted with a chisel or a router.
  * The field is dressed with a pneumatic claw chisel.
  * The bands are honed and polished.
  * Soapstone dresses quickly: allow about 2 to 3 ft² an hour for the claw work, or about 50 to 70 carver hours for the column.
* **Relative cost:** about 0.5. Cheap machining plus a week or two of a carver's time. It is also the easiest to price from a local
  shop, since this is traditional work.
* **Weight:** 14.9 t, +3.1 t.
* **Heat:** the tooled field has a few percent more surface and a matte finish, so it emits a little more. Practically unchanged.
* **Cleaning:** the claw grooves hold dust, so brush and vacuum the field once or twice a season. Leave the field unoiled or oil it rarely,
  because oil goes patchy on tooling. The bands, where hands go, wipe clean.
* **Weak points:**
  * The drafted margins make every joint prominent, so the column reads as built rather than carved.
  * It has no tree or root idea.
  * The quality depends on the carver's hand.

## Take
* **S1** is the one to pick if ease of making and calm are the priority. It needs the fewest shapes and the least cost. It reads as a
  fluted column turning gently to the ceiling, and it is best seen from the landing.
* **S2** keeps the round-4 idea, roots climbing to the ceiling, at about half its cost, and is still 3-axis work.
* **S3** is the most traditional and the most hand-made in feel, but the least connected to the tree.
