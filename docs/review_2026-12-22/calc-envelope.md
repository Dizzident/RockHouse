# calc-envelope: heat, moisture and condensation

Own 2-D and axisymmetric solvers plus hand sums. Nothing here affects structural safety.

## E1. UNSAFE: check 187, heat pump (61.55 against 62.7 kW). Two loads are missing
- **Verge bridge.** Planks run out through the wall glass along 46.8 m of gable rake. README 17 mentions the bridge, but `tradeoff()` in rockhouse/calcs/envelope.py leaves it out while claiming "every bridge".
  - My section: psi 0.73 W/mK (soffit 14.5 C) x 46.8 m = 34 W/K. The repo's own `eave(brk=0)` gives 0.76.
  - UA 944 -> about 979 W/K; +34.5 x 51 K = +1.8 kW; +4 MWh a year. 61.55 + 1.76 = 63.3 kW > 62.7: fails.
- **Air leakage.** `ach50 / 20` is a seasonal average, not a -30 C value for a house 22 m above grade. At 1.5 ACH50, -30 C, no wind:

| Basis | L/s | kW |
|---|---|---|
| Repo | 210 | 12.9 |
| LBL 3-storey stack coefficient (from memory), ELA 3155 cm2 | 470 | 29 |
| My stack model, n 0.65, neutral plane 10.5 m, no floor resistance | 850 | 52 |

- Envelope load about 77-100 kW, not 59. Bores (0.961), battery (0.993) and generator (0.963) have no room for it.
- Fix: add the verge, use CSA F280 / AIM-2 design leakage, resize. An eave-type glass break at the gables cuts psi to about 0.06-0.28.
- Confidence: high on the verge, high on the direction of the leakage, medium on its size.

## E2. UNSAFE (marginal): check 106, wall U (0.320 against 0.3247) passes on grid error
- `point_chi` uses 2.5 mm cells; `rc < a` keeps 9 cells of a 9.3-cell tie radius and loses about 7% of the tie's area.
- Exact-radius solver: chi 0.0180 W/K, not 0.0168. U = 0.2197 + 0.0313 + 0.0740 = 0.325, ratio 1.001. The repo's function at 1.25 mm gives 0.0187.
- Roof has the same error, still passes: 0.176 against 0.199.
- Sandstone k untested: at 4 W/mK instead of 2.3, U0 alone adds about 0.006.
- Fix: cell edge at the tie radius, then a 1.5 in tie or rely on the trade-off. The basis cites zone 7A, params say zone 6; zone 6 with an HRV is RSI 2.97 (clause from memory), which would pass.
- Confidence: high.

## E3. GAP: no air barrier, so no basis for 1.5 ACH50 and no check of moisture carried by leaking air
- Planks and glass boards are dry-laid. Glaser (check 109) covers diffusion only.
- My stack model: about 28 Pa outward at the ridge at -30 C. At -5 C and 40% RH, up to about 29 t of vapour out over 150 days (upper bound; the LBL rate gives roughly half).
- If 20-50% froze under the granite: about 7-18 kg/m2 of roof. A full 1 in cavity holds about 23 kg/m2 of ice.
- The ridge strips now close the top of each slope: no eave-to-ridge drying path. arch.py:536 still says "keep the cavity vented". No drying calculation found.
- Looks like a fail unless an air barrier is named. Confidence: high on the gap, low on the amount.

## E4. GAP: window edges. Check 111 tests centre of glass only, yet says the glass governs every RH limit
- 21 C, 40% RH: dew point 6.9 C, so -35 C needs fRsi >= 0.75.
- Typical warm-edge triple about 0.70 (from memory): 4.2 C, 33% RH limit, wet edges below about -26 C.
- Likely fails at -35 C. Fix: specify fRsi >= 0.75, or lower the RH set point in cold snaps.
- U 0.8 is also assumed for the big window with steel mullions; no thermal break found in the specification.

## E5. GAP: radon. The only provision found is a drawing note to vent the drain layer
- Dry-laid floor with nine gasketed lids, no membrane, under about 26 Pa of winter suction (my model).
- At an assumed 50,000 Bq/m3 soil gas and 2,200 m3/h of fresh air, 2.4 L/s of soil gas reaches 200 Bq/m3.
- Likely fails without a membrane and active sub-floor suction.

## E6. WRONG: check 123, the reference house is too generous. The result still passes
- Bare floor (154 W/K) though this floor is radiant-heated; at about RSI 2.84 (from memory) it would be 81.
- Glazing capped at 40%; the 9.36.5 cap is 22% (clause from memory), the house has 23.1%: about 17 W/K.
- Corrected: about 979 against 1,115 W/K, ratio 0.88, not 0.78.

## E7. WRONG: stale or inconsistent values
- README 16 gives the heater piers as 10 W/K; the code gives 35.1. As one ring I get about 20: the code is conservative.
- Heater stack: 1.65 W/K in code, 2 and 2.8 in the README.
- README 60.6 kW and 14 bores; checks 61.55 kW and 15.
- Rock k 2.0 in `thermal`, 3.0 in `mep`. Using 3.0 adds about 5 W/K to the floor.

## E8. WEAK: check 135
The arithmetic is right (38.9 years), but the 50-year limit has no source.

## Confirmed by my own calculation
- 107 (0.176), 113 (psi 0.248, 17.2 C), 115 (psi 0.064, 18.6 C). By hand: 120, 124, 130, 135.
- Floor U with 8 in of glass 0.111 (code 0.112); the old 12 in gave 0.083, so today's change costs about 15 W/K.
- Annual envelope heating: 109 MWh from 944 W/K.

## Looks fine
- Corner with still air (repo solver at Rsi 0.25): 15.2 C, 69% RH limit.
- By estimate only: ridge glass continuous; summer vapour drive through board joints negligible; relief lids and insulated floor above a 12.9 C summer dew point; no frost at tie or strut seats.

## Not independently solved
- 110, 112, 114, 116 (for 116 only that the repo's result holds on a coarser grid); 121, 125-129, 131-134.
- 3-D corners, sills, the hall step, gable packing beyond a look at its geometry.

Scripts, same folder: a.py (U, corner, verge/eave, ISO 13370), b.py (leakage, moisture, window edge, reference house), c.py (tie and strut chi).
