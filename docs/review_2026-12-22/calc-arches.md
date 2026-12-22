# calc-arches: stone without steel, and earthquakes

Method: independent rigid-block LP with Coulomb friction at every joint (mu 0.6) and my own load take-off. It shares the repo's joint
geometry, strut positions and caps, and its rule that the interlocked deck carries the pier planks' sideways pull.
Capacities are ground acceleration in g; demand is Sa/1.5 = 0.133 g. Scripts: a.py to d.py in this folder. Repo not changed.

## A1. UNSAFE (missing check, fails): east-west with no steel
Hand static estimates; confidence high in the mechanism, medium in the numbers.
- Rib leaves (12 in wide) tilting about the springing, planks lifting on their seats: 0.030 g.
  Wing frame: (1499 kN x 1 ft + 459 x 0.5) / (1499 x 32.3 ft + 459 x 20.1).
- Wing piers with roof load: 0.07-0.08 g. Hall south piers with roof load: 0.076-0.092 g.
- Gable sandstone leaf, mid-strip: 2 / 67.75 ft = 0.030 g. Cross walls, 2 ft thick and taller: about 0.02-0.03 g.
- Roof bars cannot be assumed to act as a diaphragm: struts 1.25 in square, 27.3 in tall, tip at 0.046 g once the glass is gone.
- #88 does not cover this: it treats piers as blocks between openings, but they stand in front of the wall; and it averages all piers.
  Hall south pier alone: 0.9 x 3/22 = 0.123 g, not 0.305.
- README "Gables and cross walls help" is unsupported: east-west they need bracing themselves.
- Fix: add an E-W stone load path, then check it.

## A2. UNSAFE: #72 gable in wind (checks.py:379-385)
- Uses one solid wall 3.5 ft thick and counts the glass zone as granite; thrust.py treats the skin as a separate leaf on its own plinth.
- Sandstone alone: 209.8 kN/m x 0.305 m = 63.9, /1.5 = 42.6 kNm/m against 111.9. Ratio about 2.6, not 0.805.
- Roof weight on top (roughly +28 kNm/m) helps but does not rescue it.
- Fix: check the leaf; if the sideways arch is used instead, check the corner returns for about 69 kN/m of thrust. Confidence high (strip).

## A3. WRONG, UNSAFE at upper erosion: #91, #92 push only south (checks.py:435,442; thrust.py ah*sg)
The hall's north pier is 7.5 ft, not 15 ft. Repo code with ah negative, then my LP:
- Hooked: reported 0.1734; pushed north 0.1436 (ratio 0.93); mine 0.1438.
- No hooks: reported 0.1699; pushed north 0.140 (ratio 0.95); mine 0.1408.
- 250 mm eroded (not run in the repo): 0.1277, fails; mine 0.1324, fails.
The hall governs, not the wing; README Sa 0.22 g becomes 0.21. Wind from the south: factor 1.79 against 2.00, acceptable.
Fix: run both signs. Confidence very high.

## A4. WRONG: README, 9 ft piers give 0.183 g
Reproduces only without sliding. With mu 0.6: wing 0.160; hall with 9 ft north piers 0.157-0.159, not 0.173 (Sa 0.24, not 0.26-0.27). Confidence high.

## A5. WEAK: friction never checked under earthquake
Standing at 0.133 g needs mu 0.52 (wing), 0.54 (hall). At mu 0.5: 0.119 and 0.103, fails. At 0.4 (0.6/1.5, used elsewhere): about 0.03.
Fix: put friction in the LP; test sawn beds.

## A6. WEAK: uniform static push
Inertia scaled with height, same total force: 0.116 (wing), 0.111 (hall), below 0.133. In its favour, large blocks usually survive brief
exceedance by rocking. RdRo 1.5 matches unreinforced masonry (clause from memory). Do not state 0.22 or 0.21 g as what the stone "holds"
before a rocking analysis.

## A7. GAP: sideways pull of the pier planks (thrust.py:165)
Assigned to the deck with no check of that transfer. If each pier step carried its own planks' pull: 0.066 g.

## A8. WRONG: #86 N-S wall shear
Area ignores openings and counts skin and glass. Sandstone net of main-floor openings 30.6 m2: 16520/30.6 = 0.54 MPa against 0.5 (1.08).
At Sa/1.5 it passes (0.36). The 0.5 MPa limit has no source and implies cohesion that dry joints lack.

## A9. WRONG: #73 peak compression (checks.py:389)
Hard-coded 12 ft bay; the model has 13 ft. 6.39 MPa, not 6.03 (ratio 0.91). Passes.

## A10. GAP: transfer from steel to stone
Found no calculation behind "about 10 mm", nor for uneven or sudden loss of steel.

## Confirmed
- #89: 0.1522 against 0.1512. #90: 0.1484 against 0.1477.
- #74, #75: least friction needed 0.36-0.37, under 0.4. Pier beds are skipped there, but a line within 0.37 exists for them too.
- Sandstone leaf run down to the basement footing: 0.151, barely changed.
- #85: arithmetic only.

## Not done
- #63-67, #71, #76-84, #87, #131-134, vertical shaking.
- SB-1 values 0.116 and 0.129 g not confirmed (one search did not return them). "About twice code at 1 in 10,000 years" is plausible from memory only.
