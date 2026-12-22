# calc-services: building services and masonry heater
Read-only review; nothing in the repo or out/ was changed. Scripts: c.py, d.py (this folder). "ILS" = infinite line source, the method mep.py uses.

## S1 UNSAFE, check 190, rockhouse/calcs/mep.py:189: bore interference skips every bore in the same column
- The filter `(xi, yj) != (xj, yj) or xi != xj` reduces to `xi != xj`.
- Fixed: interference 3.49 K (ours 2.78), length 2,470 m = 17 bores (ours 2,163 m of 2,250 m, 15 bores).
- The 8 kW hot water heat pump also draws on the loop and is not counted: 30.2 kWh/day x (1 - 1/2.8) = +0.81 kW average, +5.14 kW peak. With it: 2,778 m, 19 bores.
- Walk-in and wine heat rejected to the loop roughly offsets the average, not the peak.
- 10 years is not settled. At 30 years, 15 bores (their loads): fluid -3.1 C (finite line) to -4.1 C (ILS), limit -1.5 C.
- Fix: `(xi, yi) != (xj, yj)`; add hot water; design for 25+ years. README's 14 bores is stale (code: 15).
- Confidence: high on the bug.

## S2 UNSAFE, check 230: septic flow leaves out the galleries and bridge
- `HALL[2:]` drops 66 m2 of real floor. Total 1,325 m2: 2,000 + 1,500 + 73 x 50 = 7,150 L, + 3,000 L (6 bedrooms) = 10,150 L/day > 10,000 (ours 9,800).
- Partitions are also excluded and would add more. Excluding the finished basement looks right (unofficial copy of the code).
- Fix: count them, then cut floor area or plan for ministry approval.
- Confidence: medium-high; confirm the definition of finished area in the official code.

## S3 UNSAFE, check 187: winter humidification is missing
- README promises humidity held all year; set point 40% RH (thermal.rh_winter).
- At -30 C: dry air 0.298 x 0.45 (after the ERV) + 0.25 (leakage, 1.5 ACH50) = 0.38 kg/s; x 0.0062 = about 200 L/day = 5.8 kW. Occupants give back about 0.3 kW.
- Load about 67 kW against 62.7 kW. At 1.0 ACH50: 57.3 + 4.6 - 0.3 = about 61.5 kW, a bare pass.
- No house humidifier in the plant list.
- Fix: add the load; relax winter RH, make 1.0 ACH50 mandatory, or go up a module size.
- Confidence: high.

## S4 UNSAFE, check 235: whole-house battery leaves out loads its own essentials list includes
- Well 2.2 + booster 1.1 + septic unit 6.0 = 9.3 kWh/day. (462.4 + 9.3) x 3 = 1,415 > 1,397 kWh.
- Also missing: wine cooling (about 6 kWh/day, my estimate) and humidification (about +34 kWh/day evaporative through the heat pump, +130 if steam).
- At a -10 C mean it lasts roughly 4 days at end of life.
- Fix: add the loads, add modules.
- Confidence: high, unless the 30 kWh/day base load was meant to include them.

## S5 UNSAFE (missing check), rockhouse/calcs/heater.py: the raked flue shell in the rec room has no thrust-line check
- 171 kN of stack plus the upper shell stands 5 ft off the lower shaft's axis. Lean moment 1,099.6 kN ft (confirmed).
- Linear programme, gravity only, yoke as a single prop at z 55-57: half-width needed 1.75-1.95 ft without friction, 1.61-1.77 ft with friction 0.6. The shell has 1.5 ft.
- It works only if the two yoke beams clamp it as a couple: about 130 kN on the north beam and 80 kN on the south. The yoke check uses 79 kN in all. 130 + 40 (earthquake) = 170 kN gives about 1.37 MPa > 1.2.
- Check 171 also treats the stack as centred.
- Fix: carry the stack's weight on the yoke.
- Confidence: medium-high.

## S6 WRONG, check 188: "well above freezing" with one module lost is false
- UA 1,174 W/K to air, 112 W/K to ground. 31.35 + 6.5 kW holds about +2.6 C indoors at -30 C, before internal gains.
- 6.5 kW needs two firings a day; one (3.24 kW) gives 0 C. The check's 50% limit gives -3 C.
- Fix: base the limit on indoor temperature.
- Confidence: high.

## S7 GAP, check 165: combustion air comes from indoors
- The duct's grille is in the tasting room's table pedestal, no outdoor connection (rockhouse/heater.py:58, about 601-609). OBC 9.22.1.4 asks for an exterior intake and a damper (unofficial copy). The check tests only duct area.
- Fix: run the duct outdoors, with a damper.
- Confidence: high on the geometry, medium on the clause.

## S8 GAP: range hood, make-up air, carbon monoxide
- "Make-up air by the DOAS" does not work: a 130,000 BTU/h range needs about 613 L/s (1 cfm per 100 BTU/h, rule of thumb); the DOAS gives at most 348 L/s, balanced.
- Estimated depressurization 2.6 Pa at 1.5 ACH50, 4.8 Pa at 1.0; usual limit 5 Pa (from memory). A bare pass. Make-up air at -30 C is about 37 kW while the hood runs.
- The hood outlet (y 13, z 10.25) is directly above the fresh-air intake (y 13, top z 4).
- No CO alarms in the current documents.
- Fix: a dedicated tempered make-up unit interlocked with the hood; move the outlet; add CO alarms.

## S9 GAP, check 151: flue temperature is checked only where gas leaves the bell
- After about 20.6 m of flue: 28-73 C at the top (U 5 to 2 W/m2K, surroundings 20 C), against a water dew point near 41 C and the check's own 110 C. Condensation is likely.
- Draft itself looks ample (tens of Pa).
- Fix: check the top of the stack; insulated liner.
- Confidence: medium.

## S10 GAP: today's panel move, gas line under it
- The house propane line (y 53.7) passes under the new service cabinet's pad (x 129.5-139.5, y 48.5-55.2), 2 ft from its face (rockhouse/services.py SITE, SITE_LINES).
- Cabinet heating at -30 C is not addressed.
- Fix: reroute the line; add a heater. Confidence: high on the geometry.

## S11 GAP: propane vaporization in a cold snap
- The generator averages about 263,000 BTU/h (263 L/day). A 1,000 US gal tank is rated 551,000 at 0 F; about 140,000 at -15 F (multiplier from memory). Likely a fail when the tank is low.
- Fix: a vaporizer or a second tank. Confidence: medium.

## S12 WEAK
- 150: with bell h 13 instead of 15 W/m2K, efficiency is about 77%, under the 78% assumed.
- 181: always 1.000, because friction is a constraint in the solver; it tests nothing.
- Plant room: wine condenser heat (about 4 kW) is not in its cooling load; about 4.6 kW against a 5 kW unit. Whole-plant cooling still passes (about 40 of 62.7 kW).
- README stale: 60.6 kW, 14 bores, 126 modules / 2,026 kWh, 198 A, ring beam 0.97 MPa.

## Coverage
- Recomputed and confirmed: 149, 150, 166, 172 (as modelled), 173, 182, 183, 185, 225, 229, 231.
- Plausible by inspection: 174, 179, 189, 226.
- Not reached: 152, 153-164 (read only), 167-170, 175-178, 180, 184, 191-221, 222-224, 227-228, 232-234, 236; beam bearing on the ring beam's ledge.

## Sources
- https://obc-342.pages.dev/volume-1/division-b/part-9/b-9.22.1.4. (unofficial copy)
- https://www.buildingcode.online/1156.html (unofficial copy)
- https://www.regoproducts.com/content/dam/pes/field_topics/Field_Topic_2022-08_Determining_Propane_Vapor_Capacity.pdf
