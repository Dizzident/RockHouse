# Masonry heater concepts, round 3 (the hearth loft in a sunken ring)

This is a concept study only; nothing here is integrated into `rockhouse/`. Round 2 offered four separate ideas. This round develops one
idea in four variants:
* a larger sunken pit at the hall centre;
* a ring of four curved quadrant sofas around it, like the buttons of a Simon game, with narrow gaps that double as the steps down;
* a rectangular firebox base that lofts smoothly into a rounded-square column;
* the column rising through a round landing on the bridge to the 24 ft ceiling.

```
blender -b out/rockhouse.blend --python-exit-code 1 -P concepts/heater3/build.py -- --variant 1..4 [--quick] [--view entry|seated|upstairs|ceiling] [--spp 64]
uv run python -m concepts.heater3.calc       # sizing, quantities, column / rec-room / collar / stack checks -> calc.json
uv run python -m concepts.heater3.drawings   # plans with 4 ft routes checked, sections, contact sheets -> *_plan.png, *_section.png, sheet_<n>.png, routes.json
```

* `form.py` (pure Python) holds every dimension and the loft itself, so the renders, the plan, the section and the quantities all draw
  the same surface.
  * A section at any height is a superellipse |x/a|^n + |y/b|^n = 1, turned by phi.
  * The base is a 5.0 x 3.4 ft rounded rectangle (n 7).
  * The flare is a cubic Bezier in (radius, height) with vertical tangents at both ends, so it leaves the base and enters the column
    with no kink. Over the same span the exponent eases from 7 to 3 (rounded square), and the twist eases by smoothstep.
  * The column tapers 3 % to the ceiling.
  * The Blender mesh has 75 to 103 thousand faces: 320 around, rows every 0.25 ft on the base and 140 in the flare. It is smooth shaded.
    Bed joints are hairline rows, so the stone reads as one sculpted piece, coursed but with no visible steps.
* `build.py` opens `out/rockhouse.blend` and makes these changes for the chosen variant. It never saves over the house model.
  * It cuts the pit and builds the ring and the sofas.
  * It cuts the bridge's round landing and oculus.
  * It removes the old ring chandelier and builds the ceiling junction (a coffer, or the capital's halo).
  * It lofts the hearth, then renders four views.

Output is in `/games/Projects/RockHouse/out/heater_concepts3/`. Each variant `<n>_<name>` has six images:
* `_entry`: from the front door at eye height;
* `_seated`: on a sofa in the pit;
* `_upstairs`: from the east gallery edge, looking at the landing, down into the ring and up the column;
* `_ceiling`: looking up at the junction;
* `_plan` and `_section`: the drawings.

`sheet_<n>.png` puts all six on one page. Renders are 1600x900 at 64 samples, in the same materials and light as rounds 1 and 2.

## Shared basis (all four variants)

### Pit and sofas
* The pit is centred on the hall's E-W axis (x 56) at y 20.0, or 19.4 in V4. That is 5 ft south of the old centre, so the rim clears
  both spiral wells by 4 ft.
* It is 18.2 ft across (19.2 ft in V4) and 21 in deep.
* The rim is a sandstone curb 12 in above the hall floor: a seat edge, a kick-stop, and the guard at the drop.
* The pit floor is sandstone flags. A black flamed granite hearth ring, 8 ft across, surrounds the base.
* Four quadrant sofas sit on black honed toe plinths. Each sofa is 3 ft deep, with its seat 17 in above the pit floor, which is 4 in
  below the hall floor. Cushions and backs are loose, and lift out for cleaning and for the cleanouts.
* Seated, your eye is at about hall-floor level plus 2 ft: low and enclosed, with the fire at eye height.
* The gaps are 3 ft aisles. In V1 to V3 they are on the axes (N, S, E, W); in V4 they are on the diagonals.
* Each aisle has one stone tread half way down (10.5 in risers).
* The N and S fire doors open onto aisles, so the 4 ft clear in front of the glass reaches to the sofa corners. It is borderline: 4.0 ft
  to the nearest sofa-front corner.

### The heater
A contraflow heater built in the lower loft.
* **Firebox:** 1.75 x 2.4 x 2.4 ft, firebrick-lined, see-through, with glass doors N and S (1.4 x 1.5 ft).
* **Fuel:** 24 kg a firing, against a 24.9 kg limit for this firebox with two doors.
* **Output:** about 78 kWh a firing, or 6.5 kW over 12 h. Plan one or two firings a day in deep winter.
* **Gas path:** about 11 m, against a 6.4 m minimum.
  1. From the firebox, through the throat, into a bell chamber in the flare (z 2.6 to 6.5).
  2. Down two channels at the E and W ends.
  3. Along a loop under the hearth ring. The 8 ft disc of stone under the black ring is warmed from below, and the sofa toes sit at
     its edge.
  4. Up a riser at the E end, into a 12 x 16 in flue that runs up the column's core.
* **Active mass:** about 8 to 9 t of sandstone in the lower loft, with a mean rise of 34 to 38 K a firing: warm to the hand, not hot.
* **Cleanouts:**
  * two lifting flags in the hearth ring over the E and W turns of the floor loop: stone plugs set dry, reached from the sofas' toe
    plinths;
  * a dry-set stone plug at the column base, on the flare;
  * a plug at the lower bend of the rec-room S-bend;
  * the stack top, from the roof.
* **Combustion air:** ducted in stone from the basement through the hearth pier into the ash pit, so the fire never draws on the hall.

### Foundations
The pit floor is a sandstone basin on a stone ring beam carried by eight 2 ft stone piers to the basement floor on rock. Under the hearth
is a solid stone pier, about 5 x 3.5 ft, to rock.
* The main-floor steel beams at x 50 and x 62 are cut at the pit and bear on the ring beam. That steel holds the floor, not stone.
* The basin projects into the theatre lobby (0H1) and storage (0H3) by about 2.6 ft below their ceilings. The piers land in both rooms:
  three in the lobby, four in storage, and one on the line between them.

### The bridge, the landing and the oculus
* The bridge widens into a round landing 11.5 ft across, centred on the column. It meets the bridge's south edge at x 56 ± 5.4.
* In the landing is a 5.5 ft oculus round the column. Its black honed collar ring is stepped back 1.3 ft from the stone, so you look
  over glass and straight down into the ring of sofas and the fire.
* Glass guards run on the outer arc and round the oculus.
* The bridge's south girder (y 22.25) is cut at the oculus and carried round it by a ring beam in the landing deck.
* The column passes the deck with an open gap all round: the bridge does not touch the heater, so the heater's movement never reaches
  the bridge.

### The ceiling and the rec room
* The column passes the ceiling and the attic floor in a steel-framed opening. A stone collar ring is set loose in that frame, which
  gives lateral bearing only.
* The rec room's pool table (52 to 60, 21.5 to 26) must move. The column comes up in the room at y 20.
* The flue rises in a 3.5 ft square hollow sandstone shell: plumb for 9 ft, then a 30-degree rake north (5 ft, or 5.6 ft in V4), then
  plumb again to the ridge.
* The rake's lean is held by a stone collar beam between the twin rib leaves at x 51.5 to 60.5, at z 46.
  * The lean's thrust plus seismic load is about 72 kN.
  * That is 0.58 to 0.62 MPa in horizontal bending, against a 1.2 MPa allowance (20 % of the sandstone's modulus of rupture).
* The stack is round 1's 4 x 4 ft granite stack astride the ridge at (56, 25), rocking FS 2.0.
* The alternative was a stack 5 ft off the ridge on the slope. It would need a cricket and gives a rocking FS of about 1.5, so it was
  not used.

### How it stands
* The hall column is braced at the top of the flare by its own base, and at the attic floor by the collar. It carries the rec-room
  shell and the stack: about 270 kN on top of its own 45 to 75 kN.
* That load is what makes a slender stone column stable against rocking. The capacity is (1 + 2S/W)·b/h ≈ 1.3 to 2.1 g, against a
  0.20 g demand: FS 6.7 to 10.5.
* The rec-room shell alone has a rocking FS of 2.75, and the stack 2.0.
* No sealant anywhere, and no steel holds stone. Joints are dry or lime-bedded; the flue liner and firebox are firebrick in fireclay.

### What moves
* The pit cuts the main floor in an 18 to 19 ft circle, with ring beam and piers in the basement.
* The two main-floor beams are cut onto the ring beam.
* The old ring chandelier comes down. V1 to V3 rehang a slim ring round the column at z 19, on three rods to the coffer; V4 replaces
  it with the halo slot.
* The bridge gets the landing, the oculus and the girder ring beam.
* The pool table moves, and the rec room gets the shell and the collar beam.
* The ridge gets the stack.
* Routes are unchanged. The plan check shows the 4 ft clear holds from the front door to D15, D10, D16, A01, both spirals, the south
  glass and the pit. The narrowest points (4.04 to 4.06 ft) are between the rim and the spiral wells.

## The variants

### V1 Quiet loft (`1_quiet_loft`)
Sandstone throughout. A gentle concave flare carries the rectangle into a 3.0 ft rounded-square column. Black granite frames the doors
(a flat 2.6 ft surround) and forms the hearth ring. A glowing 9 ft coffer with a concealed cove light takes the column into the ceiling,
and a slim ring light hangs at z 19.
* **Size:** base 5.0 x 3.4 ft; flare top 10 ft; column 3.0 ft tapering to 2.84 ft; pit 18.2 ft; boucle sofas.
* **Weight:** heater and column 11.8 t. With the pit, basin, ring beam, piers, rec-room shell and stack, about 102 t of stone in all.
* **Output:** 78 kWh a firing; 6.5 kW over 12 h.
* **How it stands:** column FS 6.7; collar 0.58 MPa (limit 1.2); stack FS 2.0.
* **Relative cost:** 1.0 (the baseline).
* **Weak points:**
  * The calmest of the four, and the least surprising.
  * From the front door the column above the landing is a plain shaft.
  * The coffer is drywall, not stone.

### V2 Contrast (`2_contrast`)
* The lower loft is polished black diabase. Its seam with the sandstone is not level: it rises in four tongues up the corners to about
  13 ft, so the black seems to pour up the flare and the sandstone column grows out of it.
* Cognac leather sofas.
* **Size:** base 5.2 x 3.5 ft, with a slightly fuller flare to 11 ft. The other dimensions are as V1.
* **Weight:** 12.4 t for the heater (about 8 t of it diabase); about 105 t in all.
* **Output:** as V1. The diabase's density and conductivity make it about 9 t active, with a slightly lower rise (34 K): its surfaces
  run a little warmer to the touch.
* **How it stands:** FS 7.4.
* **Relative cost:** about 1.4.
  * Polishing double-curved diabase is slow.
  * The seam stones, each with a doubly curved tongue edge, are the costliest pieces in the set.
* **Weak points:**
  * Polished black shows dust and fingerprints, and it reflects the room (the seated view is a mirror).
  * Diabase and sandstone expand differently, so the seam must be a true open joint with a lime pointing that can be renewed.
  * The strongest image from the entry. Perhaps too much like a bottle.

### V3 Twist (`3_twist`)
* The rectangle turns 45 degrees as it rises, so the rounded-square column stands on the diagonal. Each of the four corners leaves the
  base and spirals a quarter turn round the flare.
* Each corner arris is marked with a fine dark line, so the twist reads from the entry and from upstairs.
* Sage-green sofas.
* **Size:** as V1, with the flare to 11 ft and a slightly rounder column section.
* **Weight:** 11.8 t for the heater; about 102 t in all.
* **Output:** as V1.
* **How it stands:** FS 7.7.
* **Relative cost:** about 1.25.
  * Every course of the flare is a unique twisted ring; CNC from the form.py surface, with no hand-shaping.
  * The column above is a plain rotated section.
* **Weak points:**
  * The twist is subtle from the seated view: you see it best from the entry and upstairs.
  * On the diagonal, the column's corners face the landing's guards, so the oculus clearance is tightest at the corners: about 1.1 ft.

### V4 Capital (`4_capital`)
* The column flares back out into the ceiling like a trumpet: a mirrored loft from 2.8 ft at z 17 to a 7.2 ft lip tangent to the
  ceiling.
* A halo slot round the lip is the ceiling light.
* A larger ring of sofas (19.2 ft pit) has its entries on the diagonals, so each sofa faces the fire squarely.
* **Size:** base 5.0 x 3.4 ft; column 2.9 ft at z 10, 2.8 ft at the capital; capital 7.2 ft at the ceiling; pit 19.2 ft.
* **Weight:** 10.3 t for the heater (the capital is hollowed behind a 9 in shell); about 102 t in all.
* **Output:** as V1.
* **How it stands:** the best of the four, FS 10.5. The capital bears on the ceiling structure all round its lip (lateral only, and
  free to rise), so the column is braced at 24 ft as well as at the attic floor.
* **Relative cost:** about 1.3.
  * The capital is a few large, deeply carved, hollowed stones.
  * The larger pit means more floor to cut and a bigger ring beam.
* **Weak points:**
  * The capital and the flare echo each other, so the column reads as a sculpture of two trumpets, not a chimney. This is the most
    "designed" of the four.
  * The capital's top stones must be lifted in before the ceiling is closed.
  * The diagonal aisles put the steps down at 45 degrees to the hall axes, so the route into the pit from the front door turns once.

## Open issues
* **Pool table:** it must move out of the rec room centre in every variant.
* **Basement:** the pit's basin and piers enter the theatre lobby and storage. Check these against their layouts before integration.
* **Fire-door clearance:** the 4 ft clear in front of the fire doors to the sofa-front corners is borderline (4.0 ft). Narrowing the
  base by 2 in would give margin.
* **Ceiling materials:** the coffer (V1 to V3) is plaster in the drywall ceiling. A carved stone coffer is possible, but heavy for the
  attic floor.
* **Steel:** the chimney's collar frame in the attic floor and the landing's ring beam are steel. They carry the floor and the deck;
  stone only bears against them.
