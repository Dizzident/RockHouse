# RockHouse

A granite, sandstone and stainless steel house for bedrock in Muskoka, Ontario. The stone shell is designed for 10,000 years without maintenance and uses no sealant.

![South side](out/stills/exterior_south.png)

> **Not for construction.** These are unsealed design documents. An Ontario professional engineer must check, correct and seal the structure, and an architect or qualified designer must confirm code compliance, before a permit application or any building work.

## What is here

| File | Contents |
|---|---|
| `out/RockHouse_drawings.pdf` | 26 sheets, 24 x 36 in: plans, elevations, sections, kitchen, stair, windows, schedules, foundation, framing, steel, stone blocks, services concept |
| `out/dxf/` | The same sheets for CAD |
| `out/RockHouse_calculations.pdf` | Loads, 52 checks, stone stability without steel, joints, rain, assumptions and sources |
| `out/stills/` | Rendered views |
| `out/rockhouse.blend`, `out/rockhouse.glb` | 3D model, 1:1 scale |
| `out/stl/` | Granite blocks. Print a few at reduced scale and test the interlock by hand |
| Releases | Walkthrough video, 1080p |
| `unreal/` | Playable walk-through for Unreal Engine 5.9, with seasons, weather and a build mode. VR is written but not yet tried in a headset |
| `landscape/` | Generator for the forest, driveway, gardens and lake |

## The house

- One 50 degree gable with a single straight ridge. No valleys, dormers, chimneys or roof penetrations.
- Great hall with a 24 ft ceiling and a two-storey window behind a 14 ft deep stone porch: three panels, 9 x 22 ft, each set between stone piers.
- Coming in from the north, the kitchen is open to the left: island with sink, 5 ft gas range, large refrigerator, granite sinks cut into the counters, walk-in pantry.
- Four bedrooms upstairs, 407 sq ft each, 12 ft ceilings, joined by a balcony hallway that overlooks the hall.
- Basement with a 15-seat theater; the rest is unfinished.

## How the shell works

- **Walls:** 12 in of smooth granite keyed into 30 in of sandstone. Windows sit at the inner sandstone face.
- **Roof:** 18 in of lapped granite, a 1 in drained cavity, then 14 in sandstone planks on ribs.
- **Structure:** duplex stainless frames carry the house in service. If the steel is ever lost, the planks settle about 10 mm onto pointed sandstone ribs, which stand as arches braced by the granite piers.
- **Water:** every joint falls outward 10 degrees and has an upstand taller than a design gust can push water. Anything that gets past drains down the cavity.
- **Wear:** granite outcrops lose about 87 mm in 10,000 years on average. The roof blocks still lap with 250 mm gone.

## Known limits

1. **Snow, wind and earthquake values are placeholders.** Replace them in `params.yaml` with the official values for the site.
2. Sandstone strength, rock bearing, friction and joint pressure equalization are assumed. They need tests.
3. **With no steel, a wing rib standing alone fails at 0.15 g.** It holds up to 0.145 g against a demand of 0.133 g. Gables and cross walls help but are not counted.
4. The stone arches reach a geometric safety factor of about 1.8 to 2.0. The usual target is 2.
5. The floors depend on the steel. Nobody has evidence for stainless steel beyond about a century.
6. Glass, framing, drywall, wiring and appliances have ordinary lives. They are replaceable from inside.
7. The big window stays dry in ordinary rain. Above about 8 m/s of wind its bottom gets wet. Main-floor wing windows get wet in most wind.
8. Water tightness is checked by geometry and calculation only. Build and spray-test a full-size panel first.
9. The basement drains by gravity, so the lot needs a point lower than about 16.5 ft below the main floor.
10. The ridge is about 64 ft above grade. A zoning variance is likely.

## Rebuild

Needs [uv](https://docs.astral.sh/uv/), Blender 5.x and ffmpeg. Every dimension comes from `params.yaml` and `rockhouse/model.py`.

```bash
./build.sh          # drawings, calculations, 3D files, tests
./build.sh render   # also stills and video; needs a GPU and takes hours
```

## Walk through it (Unreal Engine 5.9, Linux)

```bash
unreal/RockHouse/setup.sh /path/to/UE_5.9   # once: makes the landscape, lighting and level. No window opens
unreal/RockHouse/play.sh                    # ray tracing and HDR on the monitor; add -nohdr to turn HDR off
unreal/RockHouse/play.sh fast               # lighter rendering
unreal/RockHouse/play.sh vr                 # headset; not tested yet
```

Needs a card with hardware ray tracing. The lighting bake takes most of an hour on an RTX 4080 SUPER; `QUALITY=draft` takes about five minutes.

| Key | Gamepad | |
|---|---|---|
| WASD, mouse, Shift | Sticks, left shoulder | Walk, look, hurry |
| B | Right face button | Take the house apart into piles of stone and steel, or build it again |
| Tab | Menu | Season, weather, time of day, places, build speed, HDR peak |
| L | Left face button | Lightning |
| F | Top face button | Torch |
| 1 to 8 | | Jump to a place |

**Build mode** moves 7,171 separate pieces: every footing, steel member, sandstone block and granite block, in the order they would be set.
The granite follows the block types on sheets ST-101 to ST-103. The sandstone layout and the corner and sill notches were worked out for this model and are not on the drawings. The steel has no bolts or plates.

Photo textures are CC0 scans from Poly Haven and ambientCG, listed in `landscape/SOURCES.md` and `rockhouse/photo_textures.py`. The weather sounds are synthesised.

## Source

Erosion rates: Portenga and Bierman 2011, "Understanding Earth's eroding surface with 10Be", *GSA Today* 21(8).
