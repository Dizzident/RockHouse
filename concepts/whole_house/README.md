# Whole-house stability study (2026-12-23)

All 9,195 load-bearing stones (10,053 t with skin, snow and floors as weight) as separate blocks that only touch: joints push and rub, nothing pulls.
**A design-stage study with assumed inputs, not an engineer's approval.** The four fixes that came of it: `fixes.md`; the second round, adopted 2026-12-24: `round2.md`.

| File | What it does |
|---|---|
| `geometry.py`, `dem.cu`, `sim.py` | the stones and their contact faces; the simulator (CUDA); house at rest, runs, textbook checks |
| `quake.py`, `run_quakes.sh` | 1. earthquakes |
| `missing.py` | 2. one stone vanishes |
| `imperfect.py` | 3. beds that are not flat |
| `whatif.py`, `whatif_report.py` | 4. 60 houses with everything uncertain varied at once |
| `run_rest.sh`, `run_last.sh` | the batches as run |

Textbook checks: sliding +4.4%, tipping +7.4%, sawn stack +6.0%, rocking time -1.3%, weight exact.

## Results
1x is the 1-in-2,475-year shaking; 2.1x is about 1 in 10,000 years (ESTIMATE).

1. **Earthquakes** (34 runs to 7x at friction 0.6, to 3.5x at 0.5): no collapse. At 1x nothing falls. At 2.1x nothing falls at friction 0.6; at 0.5 one stone, the 330 kg filler AF7bp beside the
   kitchen arch [75, 20.8, 13.2], falls in 2 of 3 records. It falls in all at 5x. At 7x two wall-head stones (ST18, ST54) also fall in one record.
2. **Missing stones** (145 cases, followed 3 s; the 32 still disturbed followed 8 s, with the same outcome): nothing else falls in 76; 1-5 stones in 38; 6 or more in 31. Damage never spreads to another rib or bay.
   - A rib is one chain. Without a stone at its collar the whole frame above comes down: up to 24 stones, 32 t. In the case looked at closely (RC1) the planks above drop 70 mm at most and stay up.
   - Any stone of the kitchen arch: the arch and its fill, 16 stones, 12 t. The wall above stays.
   - Lintel LR102: 13 stones, 6 t. Lintel LR96: 2 stones, 1.5 t.
3. **Imperfect beds** (0.8, 1.6, 3.2 mm wide band, 3 seeds, at rest): the house stands in all. It settles about 40, 60 and 95 mm at most (18 mm with perfect stones).
   Wall stones over the 10,000-year stress limit (20% of bending strength): about 380, 540 and 660 of 3,162 (76 with perfect stones). Up to 3 wall stones, 1 rib stone and a few 8 lb pier struts pass their full strength and would crack at once.
4. **What-if** (60 runs, 1-6x): no collapse; some stone fell in 24, at most 3 and nearly always AF7bp. Chance that one falls at least once in 10,000 years: 72 / 43 / 21% at friction 0.5 / 0.6 / 0.7.
   With no collapse in 60, the chance per run is below 5% (95% confidence). Shaking beyond 6x has about a 13% chance in 10,000 years and was only tried in the 7x runs.
   What matters: strength of shaking, friction, flatness of the beds and joint stiffness. Snow, wear, density and rock stiffness matter little.

Fixed for the most part the same day: `fixes.md`. The results below and above are for the house before that.

**Gap found: the sandstone lintels had no hand calculation.** With arching, LR96 / LR132 / LR102 carry 0.32 / 0.97 / 0.40 MPa (limit 1.2). The simulator, whose stones cannot bend, gives up to 3.5 MPa: below breaking (6), but three times the long-term limit. Unproven for 10,000 years.

## Limits
- Not modelled: chimney, masonry heater, skin stones (weight only), steel floor beams (one may block AF7bp). The floors brace nothing.
- Falling stones pass through everything: what 32 t does to the attic floor and those below is **not** answered.
- Stones are rigid and do not break or carry on cracked. Stress comes from the contact forces, which rigid stones overstate where beds are uneven.
- Joint stiffness, friction, bed error and all what-if spreads are ASSUMED; the earthquake records are synthetic.
- Not covered: construction stages, fire, slow ratcheting by heat and ice, basement water pressure.
- First runs had two simulator faults (forces applied at different points on two slid stones; fallen stones still counted as touching). The first faked collapses. Missing stones were rerun in full. The quakes were rerun after the first; after the second only three of the strongest, with the same stones falling. 52 of the 60 what-if runs also predate the second fix.
- **Speed (2026-12-24):** `dem.cu` works joint by joint instead of point by point and takes a 20% longer step: about three times as fast. `sim.vanish` takes out eight far-apart stones at once and repeats alone any that disturbs its neighbours. Same results as before in the missing-stone, earthquake, water and rest runs; in the most violent what-if runs, which stones fall shifts with any rounding change.
