# Spiral stair concepts (entry hall, two stairs, basement to attic)

Concept study only: nothing here touches the house model. Each script builds one stair from the basement floor (-14 ft)
to the attic floor (+28 ft) in a plain copy of the entry hall: slabs with the round well, gallery tips, bridge, the 4 ft
hall-ceiling/attic-floor build-up, the sandstone cross wall, glazing, and an oculus over each stair. It mirrors the stair
to the east side, checks it, and renders two views.

```
blender -b --python-exit-code 1 -P concepts/stairs/a_stone_newel.py      # also b_open_eye_helix, c_glass_lantern, d_floating_fins
        -- [--quick] [--view hero|gallery] [--save]                     # --save also writes the .blend
uv run python concepts/stairs/plan.py                                    # plan of the hall with all four footprints
```

Output goes to `/games/Projects/RockHouse/out/stair_concepts/`: `<concept>_hero.png` (from the entry floor near the front
door, 5.5 ft eye height, looking up), `<concept>_gallery.png` (from the west gallery, 5.5 ft above it, looking north at the
step-off), `<concept>_audit.json`, and `stair_plan_footprints.png`. Each view renders in about 12 s at 1600x900 on the
RTX 4080 SUPER (OptiX; adaptive sampling up to 512 samples, then denoised).

`common.py` holds the shared parts: materials made from `out/textures_photo`, box-projected with a random offset per stone
so repeated pieces don't show the same pattern; mesh helpers; the hall context; and the audit.

## Audit (runs before every render)

* **Headroom**: measured by casting rays straight up from every tread, at four radii across the clear width. Height is
  taken from the pitch line (the line through the nosings, as OBC measures it), not from the tread top.
* **Run**: measured on the line 300 mm out from the narrow edge, and again at mid-width.
* **Clear width** and **riser height**.
* **Clashes**: checks every stair part against every other part and against the house, triangle by triangle. Only
  intended contacts are excluded, such as a tread cut into its drum or glass held in its clamp. All four concepts report
  zero clashes. While I was building them, this check caught real faults: bridge guards running through the well,
  glass cutting into the step-off treads, mullions buried in the floor, and stringer copings dipping under the glass shoe.

## Important finding: 2 turns per storey cannot meet headroom

With 14 ft storeys, 2 turns per storey gives 7 ft (2.134 m) per turn. OBC measures headroom from the pitch line, and the
worst point is at the back of each tread. That point clears only (risers per turn - 1) x rise - tread thickness, about
1.85 m, even with 21 x 8 in risers at 10.5 per turn. The assumed minimum is 1.98 m, so it fails. The only ways to make
every floor exit face the same way are 1 turn per storey (B, C) or 2 turns per storey, which fails. The workable options are:

* 1 turn per storey (B, C): the exit faces the same way on every floor. This needs a large diameter, or a large
  newel/eye, so the 300 mm line still has a 190 mm run.
* 1.5 turns per storey (A): the exit alternates by 180 deg. That suits this plan: you get on from the entry side (north) on
  the main floor and attic, and step off south onto the gallery tip.
* 13 treads per turn (D): the joints stack vertically, which the rods need. The exit rotates 249 deg per storey (main east,
  second SSW, attic NW).

All concepts use 22 risers per storey at 7.64 in (194 mm), like the existing curved stairs, instead of 21 at 8 in.

## Spec table (ASSUMED OBC 9.8.4.7: rise <= 240, run >= 190 at 300 mm from the narrow edge, width >= 860, headroom >= 1980 mm)

| | A Stone newel | B Open-eye helix | C Glass lantern | D Floating fins |
|---|---|---|---|---|
| Diameter | 10 ft (well 10.7 ft) | 12 ft (well 12.7 ft) | 11 ft stair, 11.9 ft lantern (well 12.3 ft) | 10 ft (well 10.7 ft) |
| Centre (west / east, ft) | (44.6, 34.6) / (67.4, 34.6) | (45.6, 33.7) / (66.4, 33.7) | (45.2, 34.6) / (66.8, 34.6) | (44.6, 34.6) / (67.4, 34.6) |
| Core | 18 in granite newel (drums) | 3 ft open eye | 31.5 in sandstone column | 7.5 in stainless tube |
| Treads per turn | 14.67 (1.5 turns/storey) | 21 + 40 deg landing (1 turn/storey) | 22 (1 turn/storey) | 13 (1.69 turns/storey) |
| Exit same direction every floor | no, alternates 180 deg | yes | yes (doorways stack vertically) | no, rotates 249 deg |
| Rise | 194 mm | 194 mm | 194 mm | 194 mm |
| Run at 300 mm line / mid-width | 226 / 373 mm | 268 / 336 mm | 200 / 294 mm | 194 / 378 mm |
| Clear width | 1.29 m | 1.11 m | 1.26 m | 1.36 m |
| Headroom (min, from pitch line) | 2.50 m | 2.31 m (attic ceiling; stair over stair about 4 m) | 2.69 m | 2.24 m |
| Treads | 90 mm flamed granite blade, haunched to 200 mm at the drum | 90 mm granite, haunched to 190 mm at the stringer | 90 mm granite, haunched to 190 mm, socketed into the column | 120 mm dark flamed granite fins, constant thickness |
| Anti-slip | 2 bronze inlays per nosing | 3 carborundum inlays | 2 bronze inlays | 35 mm stainless insert with a carborundum grit line |
| Guards | glass helix clamped to tread ends, bronze cap rail; glass well guards on floors | inner glass on the stringer and outer glass helix, both with bronze rails | the lantern itself; bronze handrail on brackets | frameless glass helix, stainless handrail on pins |
| Stands without steel | **yes**: one-piece tread+drum units stack in compression; the stone well rings hold it sideways | **no**: the helical stringer needs a steel box core or post-tensioning | **yes**: stone column and socketed treads; the lantern carries no load | **no**: the fins hang from rods |
| Kit (per stair, 66 risers) | 60 identical tread+drum units, 6 step-off units, newel post | 63 treads, 3 landings, 37 stringer voussoirs, steel helix | 57 treads, 9 step-off treads, 66 column drums, 186 glass panels, 22 mullions | 60 fins, 6 step-off fins, 23 rod runs, ring, newel |

Notes
* B's 2nd-floor landing fits the 6 ft gallery tip only if the centre sits at y 33.7. Its 12.7 ft well then cuts about
  0.6 ft into the north edge of the bridge.
* The east stair lands in the basement's unfinished half (x 56-74). The west stair lands in the theater lobby.
* Granite stress estimates (about 2-3.5 MPa at the haunch, roughly a 4x safety factor on flexural strength) are
  concept-level only. An engineer must check the stone-only claims for A and C, including the lateral restraint at each well.

## Recommendation

**A (stone newel)** as the base, possibly with C's lantern as an upgrade. A is the only concept that is a single repeated
stone kit piece and needs no steel. It reads as a sculpted object in the open hall. Its 1.5 turns per storey puts the
get-on point on the entry side and the step-off on the gallery tip, which is where the plan wants them. **C** is the
most striking showpiece, and it also stands in stone alone, but it is the largest (12.3 ft well). It also brings back
partly enclosed volumes, which the owner wants to avoid. **B** is the most sculptural, but it depends on steel. **D** is
the lightest and most modern, but it also depends on steel and would read as metal-and-glass rather than stone.
