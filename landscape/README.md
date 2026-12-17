# Muskoka landscape

Regenerate everything in `out/landscape/`:

```
landscape/build.sh              # add --previews to re-render out/landscape/preview/ too
```

Needs `uv`, Blender 5.x on the PATH and a network connection the first time (CC0 scans, see `SOURCES.md`). Every random seed is fixed.

## Coordinates
- Design space: feet, x east, y north, z up, origin at the house's inner SW corner, main floor z = 0, grade z = -1.5, lake level z = -21.5.
- GLB files: metres, glTF +Y up, same origin (glTF x = x, y = z, z = -y, all times 0.3048). Scene meshes drop in at the origin beside `out/viewer/house.glb`.
- `placement.json`: feet, design space. Plant meshes have their origin at ground level and are real size, so `scale` is a plain multiplier. `yaw` is degrees counter-clockwise seen from above.

## Files in out/landscape/
| File | Content |
|---|---|
| `terrain_near.glb` | 9 tiles `terrain_near_<ij>`, about 1,000 ft of detail, slot `terrain`. Cut out under the house and apron |
| `terrain_far.glb` | coarse hills to about 1 mile, slot `terrain` |
| `lake.glb` | water surface, slot `water` |
| `driveway.glb` | sett drive, turnaround ring, mudroom spur (slot `setts`) and stone edging (slot `stone`) |
| `walls.glb` | nodes `gate_piers`, `forecourt_wall`, `garden_wall`, `steps_and_walls`, `bench`; slots `granite`, `stone` |
| `path.glb` | flagstones from the south porch to the lake lookout, slot `flagstone` |
| `<species>_<variant>_LOD<n>.glb` | trees: LOD0, 1, 2 and impostor LOD3. Saplings: LOD0 to 2. Shrubs, ferns, grasses, flowers: LOD0 and 1 |
| `boulder_A..H`, `log_A`, `stump_A` `_LOD0..2.glb` | photogrammetry rocks and dead wood, slot `rock` (log and stump: `bark`). E to H carry real moss |
| `placement.json` | `{"<mesh key>": [[x, y, z, yaw_deg, scale], ...]}`. Keys starting `far_` use the mesh without that prefix, LOD3 only |
| `materials.json` | for every mesh key: slot to textures, size, triangle counts. `ground`: tiling textures with real tile size. `scene_slots`: which ground set each scene slot uses |
| `seasons.json` | leaf colour per species and season, leaf drop |
| `textures/`, `preview/` | PNG textures (power of two, at most 2048) and renders |
| `_src/`, `_build/` | downloads and intermediates. Not needed at run time |

The GLBs carry named material slots and no embedded textures.

## Textures
- `T_<species>_leaf.png` or `_needle.png`: RGBA cut-out atlas, 2 x 2 twig cells, threshold about 0.4. Needs a two-sided foliage material.
- `*_normal.png`: OpenGL, +Y up. Flip green for Unreal.
- `*_rough.png`: greyscale. Albedo is sRGB, everything else linear.
- `T_<species>_bark.png`: u 0 to 0.75 is trunk bark (mirrored by the mesh), 0.78 to 1 is twig bark. It tiles only along v.
- Ground sets: `T_<name>_albedo/normal/rough.png`. On terrain multiply UV0 by `terrain_uv_scale`; on setts, walls and flagstones by `metre_uv_scale`. Rocks use their own UVs at 1:1.

## UV0
Terrain and lake: world metres / 4. Setts: metres, v along the drive. Walls and path: metres, box projected with a random offset per stone. Plants: atlas.

## Vertex colours
Linear data in `COLOR_0`. Do not let an importer convert them from sRGB.

| Mesh | R | G | B | A |
|---|---|---|---|---|
| terrain | exposed rock | forest floor | driveway and gravel shoulder | 1. Remainder 1-R-G-B is meadow |
| foliage | random per twig cluster | sway 0 to 1 | ambient occlusion | 1 |
| bark | 0 | sway | ambient occlusion | 1 |
| stones, walls | random per stone | 0 | ambient occlusion | 1 |
| rocks, log, stump | facing up (moss, snow) | 0 | ambient occlusion | 1 |
| impostor | 0.5 | sway | ambient occlusion | 1 |

Leaf normals are bent outward from the crown. On two-sided cards keep the authored normal on both faces; flipping it on back faces turns half the crown black.

## Seasons
One mesh serves all seasons.
- Tint: `atlas * tint` in linear space; values above 1 are intended. Cleaner result: `targets_linear * luminance(texel) / luminance(atlas_mean_linear)`.
- Autumn: pick a variant per instance by `share`, then blend its three stops by vertex colour R at 0, 0.5 and 1.
- Leaf drop: hide a cluster when R is below the fallen fraction. In winter all deciduous foliage is hidden except the `winter_keep` share (red oak). `same_as` points a sapling at its parent species.
- Snow: cover up-facing normals on ground, rock and bark. Needles take snow where AO is high.

## Impostor atlas
`T_<species>_impostor.png` and `_normal.png`. LOD3 is two crossed quads.
- Columns: variant A view 0, A view 90, B view 0, B view 90, and so on.
- Rows from the top: broadleaf summer, autumn, winter bare, snow (add 0.25 to v per row); evergreen summer, snow (add 0.5). The mesh UVs point at the summer row.
- Albedo already includes AO. Autumn rows have fixed colours: variant A, B, C take the first, second, third autumn variant in `seasons.json`.

## Scripts
`world.py` is the single definition of the site (height, shore, drive, path, canopy, cover); change the land there. `terrain.py`, `hardscape.py` and `placement.py` read it. `trees.py` and `plants.py` build vegetation from the twig cards made by `leafprep.py`, `cards.py` and `cardpost.py`. `bark.py`, `groundtex.py`, `rocks.py`, `impostors.py` and `imppost.py` make the rest, `seasons.py` the colours. `glb.py` and `bl.py` are helpers, `sheet.py` and `preview.py` render, and `verify.py` re-measures budgets, slots, clearances and ground contact from the delivered files.
