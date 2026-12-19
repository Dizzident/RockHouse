# RockHouse

A granite, sandstone and stainless steel house for bedrock in Muskoka, Ontario. The stone shell is designed for 10,000 years without maintenance and uses no sealant.

![South side](out/stills/exterior_south.png)

> **Not for construction.** These are unsealed design documents. An Ontario professional engineer must check, correct and seal the structure, and an architect or qualified designer must confirm code compliance, before a permit application or any building work.

This is **v2** (revision C). v1, a 36 ft deep house with two floors, is kept at the git tag `v1`. v2 aims for the most finished floor per dollar. It is 50 ft deep, has a finished attic, and is built from a kit of 155 sawn stone shapes, down from 577 shapes in v2 rev B and 613 in v1.

## What is here

| File | Contents |
|---|---|
| `out/RockHouse_drawings.pdf` | 32 sheets, 24 x 36 in: four floor plans, roof plan, elevations, sections, kitchen, stairs, windows, schedules, foundation, framing, steel, the stone kit (ST-101 to ST-106) and a services concept |
| `out/dxf/` | The same sheets for CAD |
| `out/RockHouse_calculations.pdf` | Loads and 71 checks. Also stone stability without steel, the sawn joints, rain, a v1 / v2 comparison, assumptions and sources |
| `docs/kit_research.md` | How the stone kit was reduced and what it costs, with what is measured and what is assumed |
| `out/v1/bill.json`, `out/v2/bill.json` | Every stone type and steel member, with counts, volumes and faces. Price them with `python -m rockhouse.cost out/v2/bill.json` |
| `out/stills/` | Rendered views |
| `out/rockhouse.blend`, `out/rockhouse.glb` | 3D model, 1:1 scale |
| `out/stl/` | The main stone types. Print a few at reduced scale and test the joints by hand |
| Releases | Walkthrough video, 1080p |
| `unreal/` | Playable walk-through for Unreal Engine 5.9, with seasons, weather and a build mode. VR is written but not yet tried in a headset |
| `landscape/` | Generator for the forest, driveway, gardens and lake |

## The house

16,540 sq ft finished: basement 2,476, main floor 5,107, second floor 3,852, attic 5,105. The basement also has 2,737 sq ft unfinished.
The insulation moved out of the rooms into the walls (2026-12-18), which gave back 512 sq ft.

- **Roof:** one 49.4 degree gable with a single straight ridge. No valleys, dormers, chimneys or roof penetrations.
- **Entry:** you come in from the north. Two spiral stairs stand free either side of the entry and run the full height, basement to attic: dark flamed-granite fins on a brushed-stainless newel, their tips hung from 13 stainless rods, inside a frameless glass helix. All their metal, and the hardware of every glass guard, is brushed stainless.
- **Gallery:** shaped like an H. A gallery runs along each side of the great hall, joined by a bridge across the middle. The spiral stairs step off onto the north tips of the H, cut round their wells.
- **Great hall:** 24 ft ceiling. The two-storey south window sits behind a 14 ft deep stone porch: three panels, 9 ft x 22 ft 9 in, each set between stone piers.
- **Kitchen:** on the left as you come in, open to the hall. It has an island with a sink, a 5 ft gas range, a large refrigerator, granite sinks cut into the counters, and a pantry with a service stair down to the basement.
- **Second floor:** a suite in each corner. Each has a 421 sq ft bedroom with a 12 ft ceiling, a 226 sq ft ensuite (three times v1's) and a 99 sq ft walk-in closet.
- **Attic:** a finished floor with a 1,730 sq ft rec room under the stone ribs, a gym, a bath, a studio, an office and storage.
- **Basement:**
  - The spiral stairs come down into the theater lobby (west) and the lower hall (east), which open into each other.
  - A 344 sq ft wine cellar with racks on three walls opens off the lobby and to a 15-seat theater.
  - There is a storage room, a mechanical room and unfinished space. The west wing's main floor has a music room where the cellar stair was.

## How the shell works

- **Walls:**
  - Smooth granite bars, 36 x 21 in, sawn to one profile.
  - Each bar stands on its own land on the bar below. Two loose granite ties, 1 5/8 in square, hook it to 24 in of sandstone.
  - Between the skin and the sandstone: a 3/8 in drained gap, then 6 1/2 in of cellular glass laid dry (an accepted risk, see Risks). The bar is 11 1/8 in thick, so its lip passes the upper weathering rate.
  - A loose granite strip in a saw slot closes every vertical joint.
  - Windows and outer doors sit in the plane of the cellular glass, with deep sandstone reveals inside, and every opening has a stone flat arch over it.
  - The sandstone is warm (19 C on its room face at -35 C outside) and bare in the hall, entry and rec room. Other rooms get a 2 1/2 in service layer and drywall.
- **Roof:**
  - 18 in of lapped granite bars, one course per 21 in of rise.
  - Under them is a 1 in drained cavity, 13 in of cellular glass (roof U 0.175, under the code's prescriptive 0.20), then 14 in sandstone planks (15 in over the hall).
  - At each long wall the warm plank row is cut back 4 in at the line of the wall glass and the joint filled with glass: the eave bridge is broken, stone only.
  - The roof bars stand on short granite struts through the glass, so the glass carries no load.
  - The planks sit on level seats cut in the ribs.
- **Structure:**
  - Duplex stainless frames carry the house in service.
  - If the steel is ever lost, the planks settle about 10 mm onto sandstone ribs. Each rib is one ring of wedges, standing as an arch braced by granite piers. The piers stand outside the cellular glass; the rib's thrust crosses the glass on granite struts at the frame piers.
- **Water:** every joint falls outward 10 degrees and has an upstand taller than a design gust can push water. Anything that gets past drains out through the cavity.
- **Wear:** granite outcrops lose about 87 mm in 10,000 years on average. The roof bars still keep their cover with 250 mm gone.

## Known limits

1. **Snow, wind and earthquake values are placeholders.** Replace them in `params.yaml` with the official values for the site.
2. Sandstone strength, rock bearing, friction and joint pressure equalization are assumed. They need tests.
3. **The loose strips in the wall joints and the roof's sawn side laps are not proven.** Build and spray-test a full-size panel before ordering stone, and check every strip as it is set. The fallback is in `docs/kit_research.md`, section 4.1.
4. **With no steel, a wing rib standing alone holds to 0.152 g** against a demand of 0.133 g (ratio 0.88). The pier and the sandstone are two leaves with the glass between;
   granite climbing struts on 14 courses (all but those under a lintel), hooked at both ends, bond them (about 13 kN of tension each, set by the foot; 0.149 g if every hook were lost). Fully
   composite they would reach about 0.19 g, which stone hooks cannot give. The wing piers stay at 7.5 ft: at 6.5 ft the rib holds only 0.125 g. Gables and cross walls help but are not counted.
5. Stone-only safety factors of the ribs are 1.75 to 2.02 without earthquake; the usual target is 2.
6. **Needs design by the engineer:**
   - the springers where the ribs meet the walls, which must take a sliding force of 0.9 times what friction holds
   - the straight joint between the piers and the sandstone
7. The floors depend on the steel. Nobody has evidence for stainless steel beyond about a century.
8. Glass, framing, drywall, wiring and appliances have ordinary lives. They are replaceable from inside.
9. The big window stays dry in rain at 45 degrees. Stronger wind can wet the bottom of the glass.
10. The basement drains by gravity, so the lot needs a point lower than about 16.5 ft below the main floor.
11. **The ridge is about 71 ft above grade.** A zoning variance is likely.
12. **Hall roof planks are 13 ft long,** more than a usual quarry block. They and the planks over 12 ft come from large prime blocks.
13. **Stair values to confirm** against the current Ontario Building Code text: the spiral stair limits (ASSUMED: rise <= 240 mm,
    run >= 190 mm at 300 mm from the narrow edge, width >= 860 mm, headroom >= 1980 mm). The spirals are not the only way out of the
    basement; the service stair is the second. The fins hang from steel (rods to a crown ring on the newel): an engineer must check it.
14. The attic has windows only in the gables. Fire exit from the attic needs the designer's review.
15. **The wall lip passes the upper weathering rate with almost nothing to spare** (125.4 mm of stone in front of the baffle against 125 mm, ratio 0.997).
    The bar was thickened to 11 1/8 in and the glass thinned to 6 1/2 in for it; the wall U is 0.320, just under the code's 0.325.
16. **Heat loss (package of 2026-12-19).** Roof glass 13 in (U 0.175), 12 in of glass under the basement floor on drained gravel, the basement wall's glass
    taken down to the footings and thickened to 13 in below -8 ft, the eave bridge broken. Every footing stays stone on rock (the glass's creep under load over
    10,000 years is unknown) and is counted as a bridge. Whole-house UA about 885 W/K against 1,187 before (25% less; the 30% aim is missed: walls, U 0.8
    windows and pier struts are untouched) and 1,207 W/K for a prescriptive reference house with a bare floor. Heating about 102 MWh a year through the
    envelope plus 34 for air; **design heat load about 58 kW at -30 C (ASSUMED)**, 13 of it air leakage at 1.5 ACH50. A **design-stage estimate, not a
    certified SB-12 energy model**: an energy advisor's model and a blower-door target are needed. 14 in of roof glass would let 45-degree rain past the hall
    eave onto the big window.
17. **The verges and the ridge** are still cold bridges: the planks run out under the granite at the gable heads. The eave break and the footings are 2-D results; the corners need a 3-D model.

## Risks

**Accepted risk: cellular glass insulation.** Cellular glass has been made since 1942: about an 84-year record, not 10,000 years. It can fail by frost on wet cut-cell faces, by slow alkaline dissolution of the glass if it stays wet, and by crushing and creep under load. If it fails the house gets colder; the structure is unaffected, because no load passes through the glass: the skin stands on its own land, and the ties, the pier struts and the roof struts are stone. Remedy: the skin comes down course by course and the boards are replaced. Fallback: pumice gravel or perlite fill behind a stone screen (concept B), or the interior lining. The owner accepted this risk on 2026-12-18.
The walls and roof calcs, the tie and strut checks and the risk are in the calculation report, section 8, and on sheet A-502. The research and the
other options are in `docs/research/insulated_interlock.md`.

## Rebuild

Needs [uv](https://docs.astral.sh/uv/), Blender 5.x and ffmpeg. Every dimension comes from `params.yaml` and `rockhouse/model.py`.

```bash
./build.sh          # drawings, calculations, 3D files, tests
./build.sh render   # also stills and video; needs a GPU and takes hours
uv run python -m rockhouse.cost out/v2/bill.json        # cost, low / mid / high
```

## Walk through it (Unreal Engine 5.9, Linux)

```bash
unreal/RockHouse/setup.sh /path/to/UE_5.9   # once: makes the landscape, lighting and level, for v2 and the original v1. No window opens
unreal/RockHouse/play.sh                    # ray tracing and HDR on the monitor; add -nohdr to turn HDR off
unreal/RockHouse/play.sh fast               # lighter rendering
unreal/RockHouse/play.sh vr                 # headset; not tested yet
```

Needs a card with hardware ray tracing. The lighting bake takes about half an hour on an RTX 4080 SUPER for each house; `QUALITY=draft` takes about five minutes.

Both houses stand on the site, south faces in line towards the lake: v2 at the original spot and the original v1 (git tag `v1`) 344 ft to the east, their stone yards touching.
`build_v1.sh` checks out the tag in `out/house_v1` and builds it; `RH_V1=0 unreal/RockHouse/setup.sh` leaves it out.
The menu's **House** row shows v2, v1 or both side by side. Places, number keys and build mode act on the house shown, or with both shown, the nearer one.

| Key | Gamepad | |
|---|---|---|
| WASD, mouse, Shift | Sticks, left shoulder | Walk, look, hurry |
| B | Right face button | Take the house apart into piles of stone and steel, or build it again |
| Tab | Menu | Season, weather, time of day, house (v2, v1, side by side), places, build speed, HDR peak |
| L | Left face button | Lightning |
| F | Top face button | Torch |
| 1 to 9, 0 | | Jump to a place in the house in use |

**Build mode** moves 21,218 separate pieces in the order they would be set: every footing, steel member, sandstone bar, rib wedge, granite bar, joint strip, wall tie and strut (v1: 7,171).
Every stone comes from the 185 types on sheet ST-106. The steel has no bolts or plates.

Photo textures are CC0 scans from Poly Haven and ambientCG, listed in `landscape/SOURCES.md` and `rockhouse/photo_textures.py`. The weather sounds are synthesised.

## Source

Erosion rates: Portenga and Bierman 2011, "Understanding Earth's eroding surface with 10Be", *GSA Today* 21(8).
