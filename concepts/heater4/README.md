# Masonry heater concepts, round 4 (root carving and an accent stone)

This is a concept study only; nothing here is integrated into `rockhouse/`. Round 3's layout stays the same: the sunken ring of four quadrant
sofas, the round landing and oculus on the bridge, the column through the 24 ft ceiling, the rec-room shell and the stack. The heater
works as before (see `concepts/heater3/README.md`). This round dresses the column as a tree, in two concepts with two carving styles each.

The owner's brief:
* an accent colour that complements the honey sandstone, which means blue to blue-green;
* carving that reads as roots growing up to the ceiling;
* enough draw that people want to go upstairs and look.

```
blender -b out/rockhouse.blend --python-exit-code 1 -P concepts/heater4/build.py -- --variant A1|A2|B1|B2 [--quick] [--view entry|...] [--spp 64]
uv run python -m concepts.heater4.sheet     # contact sheets sheet_<id>.png
```

* `forms.py` (pure numpy) builds every root, strand and branch procedurally from a seed.
  * **A:** one (theta, height) grid skin, covering the floor ring, the boulder, the trunk, the flared capital and the ceiling disc. The
    roots and branches are curves splatted onto it as height fields and displaced along the normal. Per-vertex weights pick the
    material: the accent shows in the low ground between the roots, and the carving shows against a blue "sky" on the ceiling.
  * **B:** swept superellipse tubes round a plain core, plus small lights between the roots and the core.
* `build.py` reuses round 3's pit, landing and lighting and adds procedural sandstone, soapstone, larvikite and bronze. It writes each
  variant's stone volumes to `<name>.json`.

Output is in `/games/Projects/RockHouse/out/heater_concepts4/`. Each variant has six 1600x900 renders at 64 samples:
* `_entry`: from the front door;
* `_seated`: from a sofa;
* `_upstairs`: the hero shot, at eye height on the landing, with the near-touch over the guard rail;
* `_ceiling`: looking up at the canopy;
* `_detail`: a close-up of the carving and the accent;
* `_night`: room lights at 3 %, fire lit, concealed lights on.

`sheet_<id>.png` puts all six on one page.

## Shared rules (all four)
* **Intricacy grows with height.** Below about 4 ft (the fire doors, the seat backs, the hand zone) the surface is smooth, broad roots
  only. Fine rootlets, bark and branch work start above head height and are densest at the landing and the ceiling.
* **The door zone stays clean.** Within 40 degrees of each glass door the roots part round a smooth soapstone or larvikite surround.
* **The near-touch.** At the landing three roots leave the column and reach out over the oculus guard. Each stops 0.06 ft (about 3/4 in,
  a finger's width) above the guard's steel cap rail.
  * The gap is vertical, the tip hovering over the rail, so sway of the column or the bridge can't close it.
  * The bridge and the column still never touch.
* **Stone only.** No steel holds stone. Carving is bedded in lime and keyed mechanically: dovetailed channels, tenons and sockets.
* **Accent colour.**
  * **Soapstone** is blue-grey-green and oiled. It is a classic heater stone: dense, very conductive (about 3 W/m.K), and it doesn't
    mind heat cycling.
  * **Blue Pearl larvikite** is a charcoal stone with flashing blue feldspar. It is polished and stands heat well as a surround or
    facing, but it is not to be used as firebox lining.
  * Both read clearly from the door and from upstairs against the honey sandstone. The blue ceiling roundel (A) repeats the accent
    overhead.

### Heater physics, changes from round 3
* **Unchanged:** firebox, fuel load (24 kg), output (about 78 kWh, or 6.5 kW over 12 h), the 11 m gas path, cleanouts and combustion air.
* **A (boulder):** the boulder swells about 0.3 ft proud of round 3's surface round the firebox, adding about 17 ft³ of accent stone.
  * That adds about 1.3 to 1.4 t of active mass right where it is hottest.
  * The peak surface temperature there drops a few kelvin, and the heat lasts longer.
  * Roots bonded to the boulder run at its temperature at the root base. Their thin tips run cooler, like fins.
  * Nothing gets hotter than in round 3, and the smooth door surround keeps hands off the warmest stone.
* **B (stand-off roots):** the roots stand 1 to 3 in off the core and are tied in only at stone tenons.
  * The roots run much cooler than the core, near room temperature plus 10 to 20 K, so they double as a touch guard.
  * They shade about a quarter to a third of the column above 4 ft. The heat still leaves the core, partly as convection rising
    through the gaps (the "lantern" draught), so the total output is unchanged within a few percent.
  * Below 4 ft the core is clear, so the radiant warmth at the sofas is the same.
* **B (core):** B's core is slimmer than round 3's above the flare, 2.3 ft across instead of 3.0 ft, so the roots fit inside the oculus.
  * The 12 x 16 in flue still leaves about 5.5 in of sandstone wall.
  * Compression under the rec room and stack (about 320 kN) is about 1 MPa, which is trivial for sandstone.
* **Cellular glass:** the risk carried from round 3 is unchanged. The column's insulation detail is not touched here.

## A: Shield pine
The firebox is a dark boulder of accent stone.
* Carved sandstone roots grip it and pour over it onto the hearth ring and the pit floor.
* They twist together into a trunk.
* At the ceiling the trunk flares into a capital, and pine limbs spread across a 17 ft dusk-blue roundel with tufted needles.
* Uplights hidden in the landing collar wash the trunk and the canopy.
* From the landing you are at eye level with the point where the strands start to divide into limbs.

### A1, naturalistic (gnarled bark, oiled soapstone boulder)
* **Look:**
  * Nine gnarled, bark-carved strands with forked roots and 26 rootlets laid over them.
  * The grooves between them are darkened, as dust and shadow will darken them anyway.
  * The soapstone boulder is blue-grey with pale veins.
  * This is the most "real tree" of the four, and reads best from the door. See `sheet_A1.png`.
* **Weight:**
  * about 40 ft³ of sandstone relief, about 2.6 t;
  * about 17 ft³ of soapstone boulder swell, about 1.4 t;
  * so about +4 t, taking the heater from about 11.8 t to about 15.8 t.
* **Carving method and relative cost: 1.0 (the baseline).**
  * Five-axis CNC roughs the drums (one per 2 ft course), then the bark and the joins across the bed joints are finished by hand.
  * The soapstone boulder is CNC-cut in about 6 to 8 blocks with dovetailed channels. Separately carved sandstone root pieces are set
    into those channels in lime. The two stones' thermal expansion is close: soapstone about 8 to 10, sandstone about 10 to 12 µm/m.K.
  * The canopy is about 2.3 ft³ net of stone. It is carved in thin sandstone panels with a relief depth of 1 to 2 in, hung on stone
    corbels in the ceiling coffer. Cast stone is a cheaper fallback.
* **Stability:**
  * The extra mass is low and central, so the rocking capacity rises slightly. The column FS stays at about 6.7 or better.
  * The reach roots are carved from the capital drum. Each is a short cantilever (about 2 ft) tapering to a finger-thick tip.
* **Cleaning:**
  * Smooth below 4 ft: wipe it, and re-oil the soapstone yearly.
  * Above that, bark texture holds dust, so use a soft brush and a vacuum from the landing and from a ladder in the pit every season.
  * Expect the grooves to darken over the years. The dark tint in the renders already assumes it.
* **Weak points:**
  * The tips of the reach roots, which can be snapped by a hand on the rail. Carve the last 4 in from a hard quartzitic sandstone, or
    make them easy to replace in a socket.
  * The canopy panels are only as good as their corbels.
  * The busy bark may fight the plain ashlar walls for some tastes.

### A2, Art Nouveau (polished whiplash roots, Blue Pearl boulder, larvikite in the grooves)
* **Look:**
  * Fewer, smoother strands, swelling and pinching in whiplash curves and polished like driftwood.
  * Larvikite shows between the strands all the way up, so the whole trunk carries the blue. It is the strongest accent of the four
    from the door and from upstairs.
  * The canopy is the same pine in a smoother hand. See `sheet_A2.png`.
* **Weight:**
  * about 26 ft³ of sandstone, about 1.7 t;
  * about 17 ft³ of larvikite, about 1.3 t;
  * so about +3 t, to about 14.8 t.
* **Carving method and relative cost: about 1.3.**
  * The smooth forms are faster to CNC than bark, but polishing sandstone to a satin sheen is slow handwork.
  * The larvikite between the strands is a facing of thin curved pieces, waterjet-cut and set into rebates in lime. Larvikite is hard
    to work, and that facing is the main cost.
* **Stability:** as A1.
* **Cleaning:**
  * The easiest of the four. Polished curves shed dust and wipe clean.
  * The larvikite only needs a damp cloth.
* **Weak points:**
  * Many larvikite-to-sandstone joints, which will show if they are badly fitted.
  * Polished sandstone shows fingerprints and greasy marks at hand height. Seal it with a breathable stone soap, not a film.

## B: Banyan lantern
Slender roots braid round the column, standing off the core with open gaps.
* Small warm lights between the roots and the core make the roots glow in silhouette and throw root shadows across the ceiling.
* The roots are densest at the landing, where most of them join.
* They reach the ceiling and spread across it.
* Three aerial roots drop from the ceiling run to hover over the guard rail (the near-touch).

**How the lattice stands without steel:**
* Each root is cut in lengths of about 3 ft. Each length ends in a stone tenon socketed into the core, or into a stone collar course,
  every 3 ft, bedded in lime.
* A 2.5 to 3 in sandstone rod spanning 3 ft carries its own weight at about 0.3 MPa in bending, so the FS is about 15.
* A sideways hand load of 500 N at midspan gives 3 to 5 MPa, too close to the stone's rupture strength. So:
  * in the hand zones (the pit to 7 ft, and the landing at 12 to 19 ft), tie at 18 in, use roots 3 in or thicker, or both;
  * cut the lattice from a hard, fine sandstone or quartzite of matching colour.
* The prop roots at the foot splay onto the hearth ring and are bedded into it, which helps a little against rocking.

### B1, naturalistic banyan (braided aerial roots, soapstone core)
* **Look:**
  * Six braided cords of irregular, bark-textured roots, 30 strands in all, round a smooth oiled soapstone core.
  * They fork into a spreading root web on the ceiling.
  * It is the wildest of the four and the most "come upstairs": the braids are at their richest at the landing. See `sheet_B1.png`.
* **Weight:**
  * about 34 ft³ of sandstone roots, about 2.2 t;
  * but the slimmer core saves about 2 to 3 t of sandstone above the flare;
  * so roughly no net change, about 12 t.
* **Carving method and relative cost: about 1.4.**
  * There are 159 separate, irregular pieces, each CNC-roughed from its own toolpath and hand-finished.
  * Fitting and handling them is the cost. Thin free pieces break in transit, so allow about 10 % spares.
* **Stability:**
  * The slimmer core lowers b/h, so the column FS drops from 6.7 to about 5. That is still ample.
  * Per root, see "How the lattice stands" above.
* **Cleaning:**
  * The hardest of the four. Dust settles on the tops of the ties and in the gaps.
  * Use a long soft brush and a crevice vacuum every season.
  * The convection through the gaps will slowly ghost dust onto the ceiling over the roots. Plan a light ceiling clean every few years.
* **Weak points:**
  * Thin roots at hand height.
  * The near-touch aerial roots: long, slim and reachable from the landing. Make them replaceable.
  * The lantern lights need access, so mount them behind removable stone plugs in the core, on low-voltage LED with remote drivers,
    never where the core gets hot.
  * The cooler roots shade some of the column's radiant surface above 4 ft.

### B2, Nordic interlace (woven ribbon knotwork, Blue Pearl core, bronze accents)
* **Look:**
  * Flat, polished sandstone ribbons weave over and under in three tiers, getting finer with height: 4, then 6, then 8 pairs.
  * They are banded by three bronze rings with bronze bead ties.
  * At the top the weave turns onto the ceiling as a star of interlaced arcs.
  * The polished Blue Pearl core flashes through the openings.
  * It is the most ordered and architectural of the four. See `sheet_B2.png`.
* **Weight:**
  * about 12 ft³ of sandstone, about 0.8 t;
  * about 1.7 ft³ of bronze, about 0.4 t;
  * with the slimmer core, a net change of about -1 to -2 t.
* **Carving method and relative cost: about 1.2.**
  * The ribbons are parametric and repeat: each tier uses one or two piece shapes N times. One toolpath, repeated, cuts costs.
  * The bronze rings and beads are cast. They sleeve over stone collar courses and are decorative, not structural.
  * The polished larvikite core is the main material cost.
* **Stability:**
  * The column FS is about 5, as B1.
  * Each ribbon crossing is a carved halving joint, so every tier is a self-bracing basket. The stone collars under the bronze rings
    carry the tiers.
* **Cleaning:**
  * Moderate. The ribbons are smooth and broad, but there are many crossings.
  * Bronze can be waxed for the polished look or left to patina; either works.
* **Weak points:**
  * The knotwork is stylised, so it reads as craft more than as a living tree.
  * The bronze rings move differently from the stone with heat (bronze about 18 µm/m.K, stone about 10). Size their sleeves with a gap.
  * The larvikite core is a hard stone to shape into the round-square loft.

## Comparison
| | A1 | A2 | B1 | B2 |
|---|---|---|---|---|
| Accent visible from door / upstairs | good / good | best / best | fair / good | good / good |
| Mass change | +4 t | +3 t | about 0 | -1 to -2 t |
| Relative cost | 1.0 | 1.3 | 1.4 | 1.2 |
| Column FS | about 6.7 | about 6.7 | about 5 | about 5 |
| Cleaning | moderate | easiest | hardest | moderate |
| Night character | lit trunk and canopy | lit trunk and canopy | glowing root cage, ceiling shadows | glowing basket |
