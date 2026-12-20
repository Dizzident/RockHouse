# Walkway concept: an H gallery with the spirals in the north corners

This is a concept study only; nothing here changes `rockhouse/`, `blender/build_scene.py` or `unreal/`. The owner asked:

> If we make the walkway into an H and then move the stairs more towards the front of the house, does that improve the space usage in
> the basement? ie more open space without obstructions? Ideally they walk in and the stairs are off to the side and the fire place is
> front and center is what they see, with the walkway overhead.

**Short answer:**
* The entry view improves a lot. From the door the fire is front and centre, with no stairs in frame.
* The basement does not gain floor area: the two stairs take the same footprint wherever they stand. What changes is that the clear
  floor becomes one room instead of being split by two stairs in the middle.
* The move as drawn (8.8 ft north, right into the corners) does not work at the top. The top flight runs into the roof ribs.
* It also blocks two doors and cuts through the main service trunks under the hall.

## Options (same six cameras each)
| | |
|---|---|
| **A** | Today, unchanged. |
| **B** | **H walkway with corner stairs; the north windows kept.** <ul><li>The spirals move 8.8 ft north to (44.6, 43.4) and (67.4, 43.4). The well rim keeps today's 1.24 ft clearance from the cross wall and from the north wall.</li><li>The gallery legs run on north to the stairs as 6 ft legs, in the same oak, fascia and silver-steel glass guards.</li><li>The wells are moved at the basement ceiling, the main floor, the second floor and the 24 ft ceiling. The old wells are filled with matching flags, oak and ceiling.</li><li>In the basement the bar turns onto the east wall, and the wine walls move to the north and west walls. This makes one lounge in the north half.</li></ul> |
| **C** | As B, but W71, W73, W61 and W63 are filled with coursed ashlar to match the wall. D01 and W62 stay. |
| **D** | As B, but the eight heater piers become one round sandstone wall (r 8.35 to 10.35 ft) with two arched openings. This makes a round tasting room around the hearth pier, which is wrapped in a 10.8 ft round table with 9 stools. Only the basement views differ from B. |

## Numbers (`plan.py`, `out/walkway_concepts/checks.json`)
**What each number means:**
* **Open basement:** the clear floor in the north half of the middle bay, x 38–74 and y 25.25–49.8, which is 884 sq ft. Fixed pieces count against it: the stairs (to the glass), the bar and back bar, the wine walls, and the piers or the round wall. Loose furniture does not. "Usable" leaves out slivers under 2 ft wide.
* **Stairs in the entry view:** the share of the frame width the two stairs fill from the door, eye at 5.5 ft.
* **Door to fire:** what lies within 1 ft of the line from the door to the firebox.

| | A Today | B corner stairs | C as B, windows filled | D as B, round room |
|---|---|---|---|---|
| Open basement (north half) | 641 sq ft (622 usable) | 640 (605 usable) | 640 (605 usable) | 586 (552 usable), plus a 194 sq ft round room |
| Largest clear rectangle | 12.6 x 13.5 ft = 170 sq ft, between the stairs | **27.0 x 8.6 ft = 232 sq ft**, wall to bar | 232 sq ft | 12.6 x 17.5 ft = 220 sq ft, north of the round room |
| Stairs in the entry view (18 mm / 11 mm lens) | 44% / 57% | **0% / 19%** | 0% / 19% | 0% / 19% |
| Door to fire | clear, framed between the two stairs | clear, no stairs in frame | clear | clear |
| Stairs stand in front of | nothing (both stand in the open hall) | **W71 and W73 (main floor), W61 and W63 (second floor)**, with the glass about 1.5 ft inside the reveal | nothing (those four are now stone) | W71, W73, W61, W63 |
| Basement step-on, room ahead | 11.0 ft | **1.55 ft, facing the north wall** | 1.55 ft | 1.55 ft |
| Attic step-off, landing depth | 5.65 ft | **2.9 ft, into the NW/NE corner** | 2.9 ft | 2.9 ft |
| Top flight under the roof ribs | 20 ft clear | **fails** (see below) | fails | fails |
| Doors | fine | **D16 and D14 blocked** (1.6 and 1.7 ft from the stair glass) | same | same |
| Leg girder past the bridge | 1.0 ft | **9.9 ft cantilever** | 9.9 ft | 9.9 ft |
| Mean brightness: entry / bridge view | 117 / 126 | 146 / 98 | 146 / 100 | 146 / 98 |

**What the table says:**
* **Basement floor area does not improve.** Moving the stairs only moves their footprint. B's gain is in shape: a 27 ft wide clear run from the west wine wall to the bar replaces A's two 12 ft wide strips around two stairs.
* **The ~35 x 20 ft lounge in the brief does not fit.**
  * The pier ring reaches up to y 30.35.
  * The corner stairs come down to y 38.3.
  * So the fully clear part is 27 x 8.6 ft, plus a 12.6 x 9.5 ft bay between the stairs up to the north wine wall.
  * D's round wall takes 54 sq ft more out of the north half. In exchange it makes a separate 194 sq ft round room.

## Problems found (B, C and D alike unless noted)
1. **The top flight runs into the roof ribs.**
   * At y 43.4 the second-floor-to-attic flight sits under the twin rib leaves on frame lines x 50 and x 62 (leaves at x 48.5–49.5 and 62.5–63.5). Those leaves come down toward the attic floor as the roof slopes (`rib_intrados(y)` 34.6 ft at y 44, 25.4 ft at y 48).
   * Worst headroom over the treads is 5.5 ft at the outer edge of fin 62, against 6.5 ft wanted. The Blender ray check found the last ~5 treads on the rib side short.
   * The stair's crown ring (z 35.25–35.8) is 5.2 ft *above* the rib's underside, so it passes through the stone.
   * The attic floor well cuts 0.23 ft into the rib.
   * None of this shows in the renders, because every camera is below the 24 ft ceiling.
   * `plan.py` finds that the corner stairs clear the ribs only up to y ≈ 40.8, a 6.2 ft move instead of 8.8.
2. **The step-on and step-off point the wrong way.**
   * With 13 fins a turn, a pure translation keeps the main and second floor exits good, but two ends turn bad:
     * at the bottom you step on facing the north wall 1.55 ft away;
     * at the top you step off into the corner with a 2.9 ft landing.
   * The fix is to re-clock the stair, for example with 12 fins a turn or a reworked bottom flight. That changes the riser count or the exits at other floors, and I have not drawn it.
3. **Two doors are blocked.**
   * D16 (main floor, entry to breakfast, east cross wall, y 44–47) is 1.6 ft from the east stair glass.
   * D14 (basement, bar to plant room) is 1.7 ft away.
   * Both would have to move south. Each cross wall has room for that, but I have not checked what is behind them.
4. **The services trunks under the hall pass through both new wells.**
   * These run at z −1 to −2: D-S (16x7 duct), H-M, R-W, R-W1, S-W (4" drain), S-B, E-B, W-B and D-WC1, plus sleeves SL-10 and SL-11.
   * The attic ducts D-R and D-R2 (12x7) at z 26.6 also pass through.
   * The DOAS floor slots under W71 and W73 fall inside the wells.
   * All of these need rerouting south of the wells.
5. **The legs need a long cantilever or a post.** The leg girders now run about 10 ft past the bridge, against 1 ft today.
6. **The stairs stand in front of windows (B and D).**
   * From the bridge they stand in front of W61 and W63. From the main floor they stand in front of W71 and W73 (behind the entry camera).
   * The bridge view is noticeably darker: mean brightness 98 against 126 in A.
   * C trades those four windows for stone. Its renders look calm and work with the stairs, but the north end of the hall then gets daylight only from D01 and W62.
7. **The windows in the entry view are behind the camera.** From the door, the entry views show the stairs only at the edges (19% of the 11 mm frame). The windows behind the stairs show in the bridge view.

## Render check
I looked at every final render. I found no holes where the old wells were, no floating parts and no missing guards. The legs, end guards, fascias and soffit lights all read correctly, and the basement groups sit on the floor.
* **The basement_stairs camera:** today's east stair stands where that camera would naturally go. The camera is therefore at (62, 35), looking north-west at the west stair, the same for all four options.
* **C:** the ashlar fill matches the coursing, with no seams at the reveals.
* **D:** the round wall meets the ring beam's oak band cleanly. Its north arch sits behind the lounge sofa.

## Files
```
blender -b out/rockhouse.blend --python-exit-code 1 -P concepts/walkway/build.py -- --option A|B|C|D [--quick] [--view entry|...] [--spp 64] [--check]
uv run python -m concepts.walkway.plan     # plan_<opt>.png, plans.png, checks.json
uv run python -m concepts.walkway.sheet    # compare_<view>.png
```
* `walk.py`: the geometry, the camera list, and the stair and furniture positions per option. It is pure Python.
* `build.py`: the Blender scene edits and renders. It reuses `concepts/heater/common.py`.
* Output is in `/games/Projects/RockHouse/out/walkway_concepts/`:
  * `<opt>_<view>.png` at 1600x900 and 64 spp;
  * `compare_<view>.png` (A–D in a 2x2 grid);
  * `plans.png`.
