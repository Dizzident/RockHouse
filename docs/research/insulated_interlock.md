# Keyed stone and a warm wall: insulating between the granite and the sandstone

Research note, 2026-12-18. Not for construction. Everything here needs checking by the engineer of record.

**Decision (owner, 2026-12-18): concept A, cellular glass, is built into the model.** Accepted risk: cellular glass insulation. Cellular glass has been made since 1942: about an 84-year record, not 10,000 years. It can fail by frost on wet cut-cell faces, by slow alkaline dissolution of the glass if it stays wet, and by crushing and creep under load. If it fails the house gets colder; the structure is unaffected, because no structural load passes through the glass (only the loose ridge strips stand on it, about 19 kPa): the skin stands on its own land, and the ties, the pier struts and the roof struts are stone. Remedy: the skin comes down course by course and the boards are replaced. Fallback: pumice gravel or perlite fill behind a stone screen (concept B), or the interior lining. The owner accepted this risk on 2026-12-18. What was built and the
calculations are in the calculation report (section 8), on sheet A-502 and in `rockhouse/calcs/envelope.py`. The figures below are
from the research; the built design differs a little. Revised 2026-12-19 (owner-approved fixes): bar 11 1/8 in, 3/8 in drained gap,
6 1/2 in glass, same 18 in overall: wall U 0.320 (limit 0.325) and the lip passes the upper weathering rate (125.4 mm against 125). The rib
and the pier are bonded by granite climbing struts on 14 courses, hooked at both ends (stone only, no steel): wing rib 0.152 g against
0.133 g, piers kept at 7.5 ft; the extra struts add about 15 W/K of bridging (38 W/K in all). Heat-loss package (2026-12-19): roof glass
13 in (U 0.175, prescriptive), 12 in under the basement floor, the basement wall's glass down to the footings and 13 in below -8 ft, the eave
bridge broken by cutting back the warm plank row; footings stay stone on rock. With the heater's piers and stack, whole-house UA about 899 W/K against 1,190 before and 1,207
for the prescriptive reference: a design-stage estimate, not a certified SB-12 model.

**The question.** Can the granite skin stay keyed to the sandstone wall, stone on stone with no sealant and standing with all steel
gone, while insulation between the two leaves keeps the whole 24 in sandstone wall warm and bare inside? The owner asked about a
vacuum gap and wanted ideas from outside the usual list.

**The short answer.** Yes, if the continuous granite tail is replaced by small, separate stone ties. The tail is a 4 in granite fin at
every course. Stretched across 5.5 in of cellular glass it gives a wall U of 1.16 W/m²K, four times what the insulation alone
would give. Two 1 5/8 in square granite ties per 36 in bar carry the design lateral load with a margin of more than 3. They
add only 0.06 to 0.07 W/m²K. With 7 in of cellular glass between the leaves the wall reaches **U 0.29 W/m²K**. That is as good as the
interior lining (0.28) and better than the code value (0.325). The wall keeps the same overall thickness, and the whole sandstone wythe
sits at 16 °C or warmer on the design day. A vacuum cannot work for 10,000 years without sealant. Stone leaks gas 10 to 16 orders of magnitude
faster than a vacuum could tolerate, and even a perfect vacuum between bare stone faces still passes 3.4 W/m²K by radiation.

The numbers come from `docs/research/insulated_interlock_calc.py`. It is self-contained and uses the v2 `thermal:` values and the kit
wall bar. The figures come from `insulated_interlock_figs.py`. Branch v2 holds the thermal parameters. The worktree this note was
written in is on `main`, so the values are copied into the script.

![Options](img/ii_options.png)

## Contents

1. [What "sufficient" means](#1-what-sufficient-means)
2. [Summary table](#2-summary-table)
3. [Ranked shortlist](#3-ranked-shortlist)
4. [Idea by idea](#4-idea-by-idea)
5. [What the shortlist changes elsewhere in the house](#5-what-the-shortlist-changes-elsewhere-in-the-house)
6. [Open questions for the engineer](#6-open-questions-for-the-engineer)
7. [Method and assumptions](#7-method-and-assumptions)

## 1. What "sufficient" means

Several tests, from the least demanding to the most. All are taken at the design low of -35 °C with the room at 21 °C, as in the repo.

![Sufficient](img/ii_sufficient.png)

| Test | Criterion | Largest wall U that passes | Bare wall (2.30) |
|---|---|---|---|
| No condensation, still air (corners, behind furniture) | surface above the 35% RH dew point, 4.9 °C, at Rsi 0.25 | 1.33 | fails: surface -4.2 °C |
| No mould growth, still air | surface RH below 80% (ISO 13788 [^iso13788]): surface ≥ 8.2 °C | 1.03 | fails |
| Temperature factor | f_Rsi ≥ 0.70 (DIN 4108-2 [^din4108]); the Passive House Institute asks 0.75 for cold climates [^phcomfort] | 1.40 / 1.14 | fails |
| **Comfort** | surface within about 4 K of the room (≥ 17 °C); the Passive House Institute uses 4.2 K [^phcomfort]. It keeps radiant asymmetry well inside the 10 K ASHRAE 55 limit for a cool wall [^ash55] | **0.55** (moving air) / 0.30 (still air) | 4.3 °C |
| **Energy, code** | NBC 9.36.2.6, effective RSI 3.08 for above-grade walls in zone 6 without an HRV, 2.97 with one [^nbc936]. Ontario SB-12 Zone 1, package A1: effective RSI 3.00 (Zone 2, at 5,000 HDD and over: 3.58) [^sb12] | **0.325** (0.333 SB-12 A1; 0.28 SB-12 Zone 2) | 7 times over |
| Energy, deep retrofit / Passivhaus-like | U 0.15 to 0.20 | 0.15 to 0.20 | |

Annual loss is U × 115 kWh/m²a at about 4,800 heating degree-days [^hdd]. The district is in NBC zone 6 and SB-12 Zone 1, but close to the 5,000 HDD boundary. Its January 1% design temperature is -28 to -29 °C [^hdd], so the repo's -35 °C is conservative.


| Wall | U | Surface at -35 °C (moving / still air) | kWh per m² a year | Per 100 m² of wall |
|---|---|---|---|---|
| Bare | 2.30 | 4.3 / -4.2 °C | 265 | 26,500 kWh |
| Comfort limit | 0.55 | 17.0 / 13.8 °C | 63 | 6,300 kWh |
| Code | 0.325 | 18.6 / 16.6 °C | 37 | 3,700 kWh |
| Lining (repo) | 0.277 | 19.0 / 17.3 °C | 32 | 3,200 kWh |
| Concept A, 7 in | 0.29 | 18.9 / 17.1 °C | 33 | 3,300 kWh |

**Working definition used below.** "Sufficient" is U ≤ 0.33 W/m²K with bridging counted, which meets the code. The floor is
U ≤ 0.55, below which the bare stone feels cold and still-air corners start to risk mould. Anything between 0.33 and 0.55 is
comfortable and dry but costs about 2,000 to 2,500 kWh a year more per 100 m² of wall than the code wall. A design that only
reaches U 0.55 would need an energy trade-off under NBC 9.36.5 / SB-12 performance compliance.

**The roof is the other half.** The rec room roof (bare 15 in planks, 1 in drained cavity, 18 in granite) is at U 1.59. The code
value for a cathedral roof in zone 6 is RSI 4.67, a U of 0.21 [^nbc936]. SB-12 A1 asks RSI 4.87 for a ceiling without an attic [^sb12]. It is already the surface that limits indoor
humidity (31% where air is still at -35 °C). Section 5.3 shows the same tie idea works there in compression.

## 2. Summary table

U includes bridging by ties, pillars or keys. Thickness is what goes between the granite and the sandstone. "Interlock" asks whether the
skin is still keyed stone on stone and still stands with all steel gone. Cost is relative to the interior lining in the repo
(render, 5.5 in cellular glass, collar, 1 7/8 in slips, duplex anchors and angles), per m² of wall, and is a judgement, not a quote.

| # | Idea | U (W/m²K) | Thickness | Interlock, stone-only | 10,000-year durability | Water, vapour | Build, cost vs lining | Verdict |
|---|---|---|---|---|---|---|---|---|
| 0 | Bare wall (now) | 2.30 | 0 | yes | proven: stone | drained cavity | — | fails comfort and condensation |
| 0a | Interior slip lining (now, repo) | **0.28** | 8 3/8 in inside | yes, the skin is untouched | cellular glass, 84 years of record [^cg]; slips on duplex anchors; replaceable from inside | vapour-tight board, Glaser clean to 53% RH | 1.0 | **works; the fallback.** The 24 in wythe stays cold |
| 1 | The kit's continuous tail stretched across the insulation | 1.16 | 5.5 in | yes | stone | tail is a tray across the cavity | ≈ 0.8 | **no**: the tail is 19% of the wall area in granite |
| 2 | True vacuum gap between the stones | ≥ 1.4 even at a perfect vacuum | 0.2–0.4 in | the atmosphere pushes the leaves together at 10.3 t/m² | **cannot be held**: stone leaks 10¹⁰–10¹⁶ times the budget | needs hermetic seals | not buildable | **no** |
| 3 | Vacuum insulation panels between the leaves | 0.28 at design, 0.60 once failed (1 in) | 1 in | ties must miss the panels | 30–50 years [^annex39]; 200–330 replacements | foil envelope; can't be punctured | 2–4, plus taking the skin down to replace | **no** |
| 4 | **A. Point stone ties + cellular glass boards** | **0.29** (7 in), 0.32 (6 in) | 7 in + 3/4 in gap | **yes**: 2 granite ties per bar; skin stands on its land | stone ties: proven material; cellular glass is glass, 84-year record, no ageing mechanism known in a dark cavity | boards are watertight and vapour-tight; sandstone at ≥ 16 °C, never freezes | **0.7–1.1** + window, pier and roof redesign | **best** |
| 5 | **B. Point stone ties + stone screen + loose fill** | **0.30** (8 in perlite), 0.30 (20 in pumice) | 9 1/2–21 1/2 in | **yes**; the screen is a third stone leaf on the same ties | fill is replaceable: vacuum it out and top it up; pumice is a geological material | screen sheds the cavity water; 20 g/m² a month of frost on the screen at -35 °C, dries in spring | **0.9–1.4** | **second: the only option where the insulation itself can be renewed** |
| 6 | Loose fill straight into the drained cavity (foamed-glass gravel) | 0.30 at 17 in | 17 in | yes | free-draining glass, but it abrades and fines wash in | wet; λ rises | 1.0–1.5, thick wall | no: a screen (B) is cheaper than the extra 9 in |
| 7 | Low-e multi-cell air spaces (polished stainless, hard-coat glass, gold leaf) | 0.33 new → 0.65 once dusty (6 × 13 mm) | 3–5 in | yes, on the same ties | low-e surfaces degrade with dust and oxide; nothing proven past decades | cells must stay still and dry | 1.0–1.5 | no: cellular glass does the same with nothing to degrade |
| 8 | Dynamic insulation (air or the heater's combustion air drawn in through the wall) | 0.22 with combustion air, 0.09 with 60 L/s through 150 m² | needs permeable insulation | yes | fans; dust and insects in the fill | reverses in wind; depressurises the house against the masonry heater | 1.2+ | no: it is a 35–50% heat exchanger, and the HRV already does 75–85% |
| 9 | Mass + solar + masonry heater instead of insulation | annual wall loss unchanged (± 5%) | — | — | — | — | — | **no**: mass does not cut conduction here and buys only about 2 K in a cold snap. Mass *inside* outboard insulation (A) is worth up to about 8% of whole-house heating [^ornl] |
| 10 | Lightweight volcanic middle leaf (pumice stone, tuff) | 0.45 at 12 in pumice; tuff needs 50 in for 0.30 | 12–50 in | yes, keyed | pumice is weak and absorbent; tuff weathers | wet stone loses R | 1.5+ | no |
| 11 | Hollow-cored CNC sandstone with perlite cells | 0.98 at 19.5 in | — | yes | sealed cells unproven | | 1.5+ | no: the webs carry the heat (k_eq 0.4–0.76) |
| 12 | Earth berm on the north | ≈ 1 at 1 m of soil, only below the berm | 1–3 m soil | yes | soil and water against open joints | wets the wall; would need a membrane | high on bedrock | no |
| 13 | Snow | seasonal | | | | wets the joints | | no |
| 14 | Glazed buffer on the south porch | halves the loss behind it | porch | yes | glass, frames | | high | maybe, for the porch only; architecture |
| 15 | Leaning (battered) skin on compression-only struts | as A | as A | needs about a 21° batter | stone | | large redesign | no |
| 16 | Thick inner sandstone leaf (6–8 in) tied across cellular glass to the 24 in wall | ≈ 0.28 | inside | yes | stone | as 0a | 1.2–1.5 | possible upgrade of 0a: real stone inside, but the big wall stays cold |

## 3. Ranked shortlist

### 1. A — Point-tied skin with cellular glass between the leaves

![Concept A](img/ii_concept_A_tied_cellular_glass.png)

The build-up, outside to room:

- granite bar 11.5 in, unchanged except for one more saw pass: a 1 in kerf along its back face;
- drained gap 3/4 in;
- **7 in of cellular glass** in two dry-laid boards with staggered joints;
- 24 in sandstone, bare to the room.

Total thickness is 43 1/4 in, against 44 3/8 in for the lined wall today.

- **Ties.** Two loose granite ties per 36 in bar, about 4.1 per m², at the sandstone bed joint where the tail is now. Each is 1 5/8 in
  square and about 11 in long. Its nose sits in the kerf in the back of the granite bar. Its inner end lies in the sandstone's existing
  front-edge rebate, and a lug rises into the groove of the course above, as the tail does today. Ties have 3/8 in clearance, so the skin
  can move against the warm wythe. The top of each tie falls outward, and it has a drip notch in the gap.
- **U 0.29 W/m²K**, with the ties counted by axisymmetric finite volumes (ΔU 0.057 with bearing bosses) and the ISO 6946 level-2
  air-gap allowance for dry-laid boards (ΔU 0.032) [^iso6946]. Six inches gives 0.32 and 8 in gives 0.26.
- **Strength.** The design lateral load is 2.0 kPa. That is the larger of corner-zone wind suction (about 1.7 kPa) and the NBC force on a
  non-ductile wall connection, 0.3 S(0.2) IE Sp Wp with Cp 2.0, Rp 1.0 and Sp at its cap of 4 (about 1.9 kPa) [^nbc4818]. That is 0.49 kN per tie at two
  per bar. A 1 5/8 in granite tie carries it at 0.30 MPa in tension. The repo's long-term limit is 0.2 × MOR = 2.06 MPa, so the
  margin is 6.8. With one tie missing per bar it is still 3.4. Lug bearing is 0.8 MPa on sandstone against a long-term limit of 14 MPa.
- **What it fixes beyond energy.** At -35 °C the whole sandstone wythe stays at 16.4 °C or warmer, so it never freezes again. Today the
  bare wythe's outer part freezes every winter. Under the lining all of it would sit below freezing. Only the granite stays in the frost
  zone, and granite resists frost far better than sandstone. Seen from the room the wall's 7-day heat capacity is 414 kJ/m²K, against 126
  behind the slips, so it holds heat from the masonry heater and the sun through dull spells (section 4.8).
- **Durability.** The ties are stone in a dark, sheltered cavity. The insulation is glass and has no ageing mechanism known in
  this position. It has been made since 1942, so its record is about 84 years, not 10,000. The maker reports unchanged conductivity after almost 50 years on a flat roof [^cg]. Unlike the lining it cannot be reached from inside. To
  replace a board, take the skin down course by course. The kit's loose bars and ties make that possible, but it is a major job.
- **Cost.** Per m² it is probably 0.7 to 1.1 times the lining. It adds 27% more cellular glass, about 4 small sawn ties per m², and one
  extra through pass on each granite bar and each sandstone bar. It drops the render, the collar, the 1 7/8 in slips, the duplex anchors
  and the support angles. The real cost is the redesign of windows, piers and the roof (section 5).

### 2. B — Point-tied skin, stone screen, replaceable loose fill

![Concept B](img/ii_concept_B_screened_fill.png)

The ties are as in A but longer. They pass through a **third leaf**: a 1 1/2 in sawn sandstone (or granite) screen, one
piece per course, rebated at its joints. The screen keeps the drained gap's water and draughts out of a closed cavity of loose fill.

- **Fill options at U 0.30:**
  - hydrophobic expanded perlite, 8 in (λ about 0.05) [^perlite];
  - pumice gravel, about 20 in (λ about 0.12 to 0.13, a material that has lasted geologically) [^pumice];
  - aerogel granules, about 3 in (λ about 0.02) [^aerogel].
- **Renewable insulation.** The fill is topped up through stone-plugged ports at the wall head inside the rec room. It can be vacuumed out
  through clean-outs at the base and replaced with something better in a thousand years. No other concept lets the insulation itself be renewed
  without taking the skin down.
- **Moisture.** Perlite is vapour-open, so room vapour reaches the cold screen. The 24 in sandstone is a vapour control layer in itself
  (s_d about 18 m), so at -35 °C only about 20 g/m² of frost a month forms on the screen. At the January mean (-11 °C) it is zero. Spring
  dries it out.
- **Risks.**
  - Perlite settles little: the Perlite Institute measured 0.4% in a 6 m wall column, then none [^perlite]. Top-ups should be rare, but the ports are what make the fill renewable.
  - Its silicone treatment does not last 10,000 years. Pumice needs none but costs 12 in more wall.
  - The screen is another 2,000 pieces per 1,000 m² of wall.
  - Every joint of the screen must hold fine grains without sealant, so it needs rebates.
- **Cost:** about 0.9 to 1.4 times the lining.

### 3. Keep the interior slip lining (0a) as the fallback

It already works: U 0.28, Glaser clean, corner returns checked. Its slips are real sandstone, so the room looks the same. Its weaknesses
are the ones the owner noticed. The 24 in wythe sits cold and outside the insulation, so it freezes, and its mass is cut off from the
room. The lining also hangs on duplex anchors, although it is not part of the shell, so the stone-only rule is not at stake. Choose
this if the engineer finds the pier thrust path through A's insulation too hard (section 5.2).

**Not worth pursuing:** the vacuum ideas (2, 3), low-e cells (7), dynamic insulation (8), mass instead of insulation (9), and the
volcanic and hollow stones (10, 11). Section 4 gives the numbers for each.

## 4. Idea by idea

### 4.1 The present tail, stretched (idea 1)

The kit tail is 4 in thick and continuous along every 21 in course, so granite fills 19% of the plane where the insulation would go. A
2-D section by finite volumes, with 5.5 in of cellular glass and the tail running 6 in into the sandstone bed, gives **U 1.16**. Without
the tail the same build-up gives 0.25. Parallel paths, which ignore spreading in the leaves, give 0.54, so the leaves funnel heat into the
fin. A key that continuous cannot be insulated around. It has to become discrete.

### 4.2 Vacuum between the stones (idea 2)

Plainly: **this cannot work for 10,000 years without sealant, and gives a poor wall even if it could.**

- **Load.** The atmosphere pushes on the evacuated faces at 101 kPa, 10.3 t/m². Vacuum glazing carries it on 0.25 to 0.5 mm metal or
  ceramic pillars at a 20 to 50 mm pitch, in a 0.1 to 0.2 mm gap [^vig]. Stone would carry it on stone bosses sized at the repo's long-term stress on
  sandstone (0.2 × 70 MPa). Their contact area is 0.72% of the wall whatever the pitch. Their heat flow is constriction-limited, two
  1/(4ka) resistances per pillar [^yovanovich]. ΔU is 0.24 at a 1 m pitch (96 mm bosses) and 4.8 at a 50 mm pitch. A sparse pitch
  works because the 11.5 in granite spans 1 m at 0.4 MPa. A **pillar ΔU of at least 0.24** is the floor.
- **Radiation.** Stone has an emissivity of about 0.9. Between two such faces at -10 °C, radiation alone is 3.4 W/m²K, so a
  perfect vacuum with no pillars still leaves a wall **U of 1.20**, and 1.44 with the pillars. Vacuum glazing gets around this with
  low-e coatings, around 0.03 to 0.1. A coating on stone would need a hermetic, polished, metallised face.
- **Gas.** The vacuum must stay below about 0.1 Pa: at 1 Pa air in a 10 mm gap still conducts 0.0076 W/mK. Letting the pressure
  rise from 0.01 to 0.1 Pa over 10,000 years allows 3 × 10⁻¹⁵ Pa·m³/s per m². Air passes through the granite leaf, with
  intrinsic permeability 10⁻²⁰ to 10⁻¹⁷ m² (intact samples; in place, with cracks, about 1,000 times more) [^perm], at 10⁻⁵ to 10⁻² Pa·m³/s per m². Sandstone (10⁻¹⁶ to 10⁻¹³ m² here; building sandstones measure 10⁻¹⁷ to 10⁻¹² [^perm]) passes 0.05 to 50.
  **That is 10 to 16 orders of magnitude too much**, before the stone's own outgassing (water and CO₂ from its pores) is counted. Even
  clean unbaked stainless outgasses at about 10⁻⁷. So a vacuum needs metal or glass envelopes, welded or soldered edges and
  getters. Those are sealants by another name, and vacuum glazing seals are expected to last decades, not millennia [^vig].
- **Bonus fact:** a vacuum would clamp the skin onto the wall at 10 t/m², 5,000 times the design wind suction. The day it leaks, that
  clamp vanishes, so the ties would still be needed.

### 4.3 Vacuum insulation panels (idea 3)

- **Performance.** A fumed-silica VIP is about 0.004 W/mK new. With ageing the design value is 0.007 to 0.008 for metallised-film envelopes [^annex39].
  25 mm between the leaves gives U 0.16 new and **0.24 at the design value** (0.28 with an edge and tie allowance).
- **Service life.** Annex 39 gives 30 to 50 years, limited by air permeation, and 25-year safe values for the design conductivity [^annex39]. That means 200 to 330 replacements in
  10,000 years.
- **Replacement.** Every replacement means lifting the skin off, because panels cannot be cut around ties on site. A punctured panel
  falls back to fumed silica at atmospheric pressure, about 0.020 W/mK [^annex39]. The wall then sits at **U 0.60**, still comfortable but
  not code.
- **Fails the brief.** VIPs are foil-sealed products: no sealant and no maintenance are exactly what they cannot offer. One honest use
  would be cassettes slid into a fill cavity like B's. But aerogel granules in B reach 0.30 at 3 in with nothing to fail.

### 4.4 Point-contact stone ties (the heart of A and B)

How little heat can stone ties carry? The tie is a rod in series with a constriction into each leaf: R ≈ L/(kA) + 1/(4k·b) per end, where b
is the bearing radius [^yovanovich]. The axisymmetric finite-volume model puts one tie in its share of wall, with the leaves, the
ventilated gap (its faces and the tie's flank in it at outdoor temperature through 0.13), Rsi and Rse.

The table gives χ, the heat one tie carries per kelvin, and ΔU, what the ties add to the wall U. The basis is 5.5 in (140 mm) of cellular
glass plus the 3/4 in gap.

| Tie | Section | Per bar | Bearing | χ (W/K each) | ΔU (W/m²K) |
|---|---|---|---|---|---|
| granite (k 2.8) | 40 mm sq. | 1 | full face | 0.018 | 0.037 |
| granite | 40 mm sq. | 2 | full face | 0.018 | 0.073 |
| granite | 40 mm sq. | 2 | 16 mm bosses | 0.014 | **0.057** |
| granite | 50 mm sq. | 2 | full face | 0.025 | 0.103 |
| basalt (k ≈ 1.8) | 40 mm sq. | 2 | 16 mm bosses | 0.010 | 0.042 |
| obsidian / borosilicate glass (k ≈ 1.15, assumed) | 40 mm sq. | 2 | 16 mm bosses | 0.007 | 0.029 |

The closed form agrees within about 25%: it gives 0.023 W/K for the 40 mm granite tie with full bearing.

- **Lower-conductivity tie stone.** Granite ranges 1.7 to 4.0 W/mK by source, dense basalt about 2.0 and slate across its cleavage about 1.5 [^rocks]. The model takes basalt at 1.8 and glass or obsidian at 1.15 (obsidian is about 1.2 to 1.5, an estimate). Basalt saves 0.015 W/m²K against granite, about 0.4 in of cellular glass. That is not worth a
  second stone supply. Obsidian and glass save more, but glass in sustained tension suffers static fatigue (stress corrosion) [^glassfatigue]. Its
  long-term tensile strength falls to about a quarter of its short-term value over 10,000 years, so glass ties would have to work in compression only.
  **Granite is the choice.**
- **Long, slender ties.** χ ∝ A/L. Doubling the length doubles the insulation, so it is the same thing as more insulation. Making the tie thinner
  is limited by the head and lug: below about 1 1/4 in the lug's shear plane and chipping at the sawn edges govern.
- **Hardness, creep and wear at small contacts.**
  - A 16 mm boss bearing 0.49 kN is stressed to 2.4 MPa. That is 3.5% of the sandstone's 70 MPa and 1.9% of the granite's 131 MPa.
  - Sustained stress in crystalline rock has a long-term damage threshold of about 40% of UCS [^damjanac]; the repo's limit is 20%.
  - Stone creep at under 5% of strength is negligible.
  - The skin moves daily against the warm wythe by up to ±2.8 mm at 10 m height over a 35 K swing (granite α 8 × 10⁻⁶). The ties slide
    rather than restrain. Archard wear, at K of about 10⁻³, a 10 N tie weight and 1 km of cumulative slip in 10,000 years, removes about
    10 mm³ of sandstone per tie: nothing.
  - Chamfer the bosses so the sawn edges do not spall.
- **Stone-only stability.** The skin still stands on its land, with its centre of gravity over the land as in the kit. The ties, like the tail,
  only hold it back against suction and earthquake, and they are stone.

### 4.5 Loose granular fills (B, and idea 6)

| Fill | λ dry (W/mK) | For U 0.30 (with ties) | Water | Settling | 10,000 years |
|---|---|---|---|---|---|
| hydrophobic expanded perlite | about 0.049 at 112 kg/m³ [^perlite] | 7.6 in | silicone treatment sheds water for decades; untreated perlite soaks it up | 0.4% measured in a 6 m column [^perlite] | glass grains, inert when dry; renew the treatment by replacing the fill |
| foamed-glass gravel | 0.08 dry, about 0.11 design moist [^fgg] | 17 in | free-draining, closed cells | small; abrades | glass; fines and crushing over centuries |
| pumice gravel | about 0.12 [^pumice] | 20 in | absorbs slowly; keep dry | small | **geological**: pumice beds last 10⁵ years and more |
| aerogel granules | 0.018–0.023 [^aerogel] | 3.1 in | hydrophobic surface; liquid water collapses it if that is lost | small | unknown; amorphous silica slowly dissolves if wet |

Every fill wants a dry, still cavity, so each one wants B's screen. Pouring fill straight into the drained cavity (idea 6) only works
with free-draining foamed-glass gravel. That needs 17 in, more than B's 8 in plus 1.5 in screen.

### 4.6 Low-emissivity multi-cell air spaces (idea 7)

Six cells, each 13 mm wide and 21 in tall, between sheets. The vertical-cavity correlation of ISO 15099 [^iso15099] gives Ra 2,600,
so Nu is about 1: conduction only. Radiation follows the emissivity of the faces:

| Faces | ε | R per cell (m²K/W) | λ effective | U, 6 cells (78 mm) |
|---|---|---|---|---|
| gold leaf | 0.03 | 0.52 | 0.025 | 0.27 |
| polished stainless | 0.10 | 0.48 | 0.027 | 0.29 |
| pyrolytic hard-coat glass / plain glass | 0.17 / 0.84 [^emis] | 0.39 | 0.033 | 0.35 |
| weathered stainless | 0.30 | 0.38 | 0.034 | 0.35 |
| dusty, low-e lost | 0.9 | 0.18 | 0.070 | 0.61 |

Add about 0.04 for spacers and ties. When new it matches cellular glass for thickness. But the low-e surfaces are the whole
performance. Handbook tables put weathered stainless at 0.85 [^emis], and nothing shows they stay clean for centuries in a stone cavity with stone dust. Gold does not tarnish, but dust
settles on it all the same. Failed, it gives U 0.6. Cellular glass is also glass, needs no low-e, and has no such failure. **No.**

### 4.7 Dynamic ("breathing") insulation (idea 8)

Air drawn inward through the insulation at velocity u carries conducted heat back. The outward conduction falls to
U_dyn = ρcu / (e^(ρcuR) − 1) [^dynamic]. But the house still has to supply the air's heat, so the fair comparison is the
total of wall plus air:

| Air source | Wall area | U static | U_dyn | Wall + air, dynamic | Wall + air through a 75% HRV | Heat-recovery effectiveness of the wall |
|---|---|---|---|---|---|---|
| masonry heater combustion air, about 10 L/s on average | 150 m² | 0.25 | 0.22 | 0.30 | (cannot use an HRV) 0.33 | 47% |
| whole-house ventilation 60 L/s | 150 m² | 0.25 | 0.09 | 0.57 | **0.37** | 35% |
| whole-house ventilation 60 L/s | 400 m² | 0.25 | 0.17 | 0.35 | **0.30** | 44% |

- **It loses to an HRV.** A dynamic wall is a heat exchanger with 35 to 50% effectiveness. A modern HRV manages 75 to 85%, and the two
  cannot be stacked: air preheated in the wall leaves the HRV nothing to recover. Through the bare 24 in sandstone it is impossible in
  any case. Sandstone permeability of 10⁻¹³ m² passes about 10⁻⁷ m/s at 10 Pa, a thousandth of what is needed.
- **Risks:**
  - It needs a steady depressurised house, which is the wrong condition for a wood-fired masonry heater: spillage.
  - Wind reverses the flow on the leeward side.
  - The drained cavity holds rain, insects and dust.
- **Masonry heater.** Give it its own outdoor combustion-air duct. Preheating that air in the wall saves 0.04 W/m²K, about half an inch
  of insulation.

### 4.8 What about thermal mass, the sun and the masonry heater? (idea 9)

**Annual energy.** For a linear wall the year's mean heat flow is U × (mean indoor − mean outdoor), whatever the mass. The 1-D
transient model ran an hourly synthetic district year: monthly normals, a ±5 K daily swing, and sun on a south wall absorbed at 0.55
on the bare granite. The bare 24 in wall loses 273 kWh/m² over its heating hours. A massless wall of the same U loses 287, so mass
saves 5%, all of it from the sun in shoulder seasons. With the insulation outboard the difference is 0.4%. **Through the wall itself, mass does
not replace insulation in Muskoka.** ORNL's whole-house simulations agree on the bare case: in Minneapolis and Chicago, the worst climates
studied, low-R massive walls can *increase* energy use. But ORNL also found that walls of about RSI 3 with the insulation outside and the
mass inside are worth about 1.5 times their steady R (the "dynamic benefit for massive systems"), and save up to 8% of whole-house heating
in Minneapolis. The saving comes from using solar and internal gains, not from less conduction [^ornl]. That is the effect measured below.

**Cold snaps.** Heat takes about 4 days to diffuse through 24 in of sandstone (L²/α, with α = 1.1 × 10⁻⁶ m²/s). In a 5-day snap
(-25 °C by day, -35 °C at night) the bare wall's still-air surface bottoms at -1.9 °C, against -4.2 °C in steady state. So mass buys
about 2 K, which is nowhere near the 8 to 17 °C the criteria need.

**Where mass does help** is storing the heater's firings and the sun through the big south glass. That depends on which side of the
insulation the mass is on. ISO 13786 areal heat capacity, seen from the room [^iso13786]:

| Period | Bare wall | A: insulation outboard | Slip lining |
|---|---|---|---|
| 24 h (one heater firing, one sunny day) | 82 kJ/m²K | 79 | 74 |
| 7 days (a dull week, or the heater off) | 376 | **414** | 126 |

For daily cycles the slips already give 95% of the useful storage. The hall's bare 2 ft cross walls and stone floors add more on top.
Over a week, A gives the room 3.3 times the store of the lining. On the ISO 13790 utilisation curve, at gains equal to losses, the
share of solar and heater gain that is used rises from 0.81 at a 50 h time constant to 0.92 at 150 h and 0.97 at 400 h [^iso13790].
A is the better wall for a house heated by a masonry stove and the sun, as ORNL found for insulation-outside walls. That is an argument for putting the insulation outboard,
not for leaving it out.

### 4.9 Different stones (ideas 10, 11)

- **Pumice stone middle leaf** (natural pumice block, about 700 kg/m³, λ about 0.15 to 0.2, an estimate; loose pumice measures 0.12 [^pumice]): a 12 in leaf gives U 0.45,
  and 0.30 needs 20 in. The compressive strength is a few MPa. Pumice absorbs water, and a wet leaf loses much of its R. It would be the
  middle link of a keyed chain, granite to pumice to sandstone, with every key a stone-to-stone bridge.
- **Tuff** (λ 0.40 to 0.50 for Italian building tuffs, UCS as low as 4.5 MPa [^tuff]): 50 in for 0.30. Roman and Cappadocian tuffs weather visibly over two millennia.
  **No**, but light tuff could make the tie stone if a low-k, workable stone were wanted.
- **Hollow-cored CNC sandstone** with perlite-filled cells and solid key webs: by 2-D plan finite volumes with staggered cells, webs of
  1 to 2 in give an equivalent λ of 0.40 to 0.76 W/mK, because sandstone's 2.3 W/mK webs carry the heat. A 19.5 in bar reaches U 0.98.
  Insulating clay blocks work because fired clay is 0.3 to 0.4 W/mK. Stone is 6 to 8 times worse. **No.**

### 4.10 Anything else (ideas 12 to 16)

- **Earth berm, north side.** Soil is about 1.5 to 2 W/mK, so 1 m of berm adds about R 0.6 and damps the swing, but only below the
  berm. It puts wet soil against open-jointed granite and wets the sandstone. Without a membrane it breaks the "no sealant" rule in
  spirit. On a bedrock lot every cubic metre is imported. **No.**
- **Snow.** Settled snow is about 0.1 to 0.3 W/mK, but it is seasonal, it slides off a 49° roof, and banked against the wall it melts
  into the joints. **No.**
- **Glazed buffer.** Glazing the 14 ft south porch would make a sunspace. An unheated buffer typically runs about halfway between inside
  and outside in winter, which halves the loss through the wall and the big window behind it. That is a large architectural change that
  covers only one elevation. **Maybe, as architecture, not as the answer.**
- **Leaning skin.** A skin battered inward, resting on compression-only struts (pillars, no tension), would avoid hooked ties. To
  resist the 2.0 kPa design load with the bar's own weight (7.7 kPa) and a factor of 1.5 it needs tan θ ≥ 0.39, a **21° batter**.
  **No.**
- **Thick inner sandstone leaf.** A real 6 to 8 in self-supporting sandstone leaf, tied across cellular glass to the 24 in wall,
  instead of 1 7/8 in slips. The room then sees solid stone, but the big wythe stays cold. It is an upgrade of the lining (0a), not an
  answer to the owner's wish.

## 5. What the shortlist changes elsewhere in the house

Outboard insulation is only as good as its weakest junction. In the kit three junctions break it.

### 5.1 Windows

Windows now sit at the inner sandstone face. With the insulation outboard, the 24 in sandstone reveal outside the glass becomes a cooling
fin. By 2-D plan finite volumes:

![Reveals](img/ii_reveals.png)

| Window position | ψ (W/mK) | Coldest jamb at -35 °C |
|---|---|---|
| At the inner face, reveal bare (as now) | 1.85 | **-5.7 °C**: frost and mould at every jamb |
| At the inner face, reveal lined with 2 in cellular glass and a 1 1/2 in granite slip | 0.55 | 13.0 °C |
| **In the insulation plane** (sandstone becomes a deep, warm interior reveal) | **0.02** | 19.4 °C |

At ψ 1.85 the jambs and head of a 4 × 8 ft window lose as much as about 50 m² of wall. **The windows have to move out to the insulation plane.** The room
gains 24 in sandstone window seats and reveals. The glass then sits about 19 in behind the granite face instead of 36 in, so the rain
checks on the big window and the main-floor wing windows (README limits 7 and 9) must be redone. The flat-arch heads and through-wall
sills must be split at the insulation plane: a granite head in the skin and a sandstone arch inside.

### 5.2 Piers and the stone-only thrust path

The kit carries each granite pier through the skin zone to the sandstone face, and `thrust.py` treats wall, skin and pier as one section.

- **Pier through the insulation:** a 3 ft pier with that contact has ψ 1.88 W/mK, about 19 W/K per 10 m pier, as much as 65 m² of wall.
- **Insulation running on behind the pier:** ψ 0.0.

The rib thrust then has to cross the insulation. Two ways to do it:

- stone compression struts, the ties' heavy cousins, sized at the long-term stress, like vacuum-glazing pillars;
- a load-bearing cellular glass course. Ordinary boards are rated at about 0.6 MPa [^cg]. Denser grades and load-bearing thermal-break
  blocks for the foot of masonry walls are sold, but their long-term values must come from the maker.

**The safe-theorem analysis has to be redone with the thrust line confined to the struts.** This is the largest structural question
in concept A.

### 5.3 The roof

The same idea applies to the roof: 140 mm of cellular glass between the planks and the granite roof bars takes the roof from 1.59 to
**0.26**, and 8 in to about 0.19 before ties. Roof bars are different from wall bars, though, because they **hang** on their tails:

- each bar weighs 7.8 kN, with 5.9 kN acting down the slope and only 3.0 kN that friction can hold at 49°;
- a cantilevered tie across a 6 in gap would see 23 MPa of bending, against the 2.06 MPa long-term limit.

So roof ties must be **inclined compression struts**: about 420 mm² of bearing per bar at the sandstone long-term stress, for example
two 1 in square granite struts per bar, plus a suction tie. The eave and ridge geometry grows by the insulation thickness.

### 5.4 Elsewhere

- **Overall thickness.** Concept A is 43 1/4 in against 44 3/8 in for the lined wall, so the outside lines can stay put. But the
  kit lattice, the plank seats and the footings move with the sandstone.
- **Wing walls.** If only the bare-stone rooms get A, the junction with the framed wing walls becomes a new bridge. A is simpler
  applied to the whole house, and the wings then need no insulated framing.
- **Construction moisture.** The sandstone can now dry only to the room. At 2% moisture by mass, 24 in of quarry-wet stone holds
  about 28 kg/m² of water that comes out over the first winters. Plan for dehumidification, or season the bars.

## 6. Open questions for the engineer

1. **Thrust path with the insulation in place (A, B).** With all steel gone, can the rib, wall and pier arches still be proven
   (safe theorem) when skin and pier reach the sandstone only through discrete stone struts or a load-bearing cellular glass course?
   What strut area is needed, and does the geometric safety factor stay near 2?
2. **Tie design.** Confirm the 2.0 kPa lateral design load: cladding Sp and Rp, corner-zone wind and partial pressure equalisation.
   Then check the tie lug, the kerf cheek in the granite and the sandstone rebate. Does one tie per bar suffice, or does it have to be two
   for redundancy? A full-size pull-out and cyclic test of the tie in the actual stones is needed.
3. **Skin stability with a wider cavity.** The cavity grows from 1/2 in to 3/4 in plus 7 in of insulation. Check the skin's
   out-of-plane stability between tie rows, and its earthquake behaviour, with the ties' 3/8 in play.
4. **Windows.** Moving the glass to the insulation plane needs new rain-reach checks, new head and sill stones split at the insulation,
   and a fresh look at the big window between its piers.
5. **Roof.** Are compression struts plus suction ties for hanging roof bars feasible? Is the code roof value (U 0.20, about 8 in)
   needed, or is a performance-path trade acceptable?
6. **Cellular glass in this position.** Dry-laid with no adhesive, in the cold drained cavity, behind open joints: confirm that the
   manufacturer accepts it, and confirm its freeze-thaw and surface-wetting behaviour (EN 13167 tests). Also get the creep design value
   for the high-strength grade if it carries pier thrust.
7. **Moisture.** Run a WUFI or Delphin 2-D model of A and B, including the ties, construction moisture in the sandstone, and the
   drained gap's real ventilation.
8. **Fill containment (B).** How to keep perlite fines in behind a dry-jointed stone screen. Port details for top-up and clean-out.
   Lateral fill pressure on the screen (Janssen; small in a 9 in cavity).
9. **Quarry data.** The real λ of the sandstone and granite: the repo values (2.3 and 2.8) are handbook values [^rocks], and the result
   is sensitive to them only through the ties. Also the sandstone's moisture content at delivery and its vapour μ.
10. **Code path.** Does NBC 9.36 / SB-12 prescriptive compliance apply, or the performance path, given the bare-stone rooms and the
    U 1.59 attic roof?

## 7. Method and assumptions

- **Thermal values** are from the v2 `thermal:` block: λ granite 2.8, sandstone 2.3; Rsi 0.13, 0.25 still, 0.10 up; Rse 0.04;
  21 °C and 35% RH inside, -35 °C outside.
- **Build-ups.** With insulation outboard, the granite and gap count as a well-ventilated layer and are ignored, with Rse 0.13
  (ISO 6946 6.9) [^iso6946]. That is conservative: the repo's bare wall uses Rse 0.04 with the granite also ignored.
- **Ties:** axisymmetric finite volumes, 2.5 mm cells, one tie at the centre of a circle of its tributary area, gap faces and the
  tie's flank in the gap at outdoor temperature through 0.13. Bosses are modelled as a full-face air film except over the boss.
- **Tail, reveals, piers and hollow cores:** 2-D finite volumes (2 to 10 mm cells), solved the same way as the repo's `junction()`.
- **Mass:** implicit 1-D finite differences at 1 h steps. The synthetic year uses approximate 1981–2010 monthly normals for the district
  and approximate south-wall irradiation. It is a comparison of walls, not a prediction of the house.
- **Low-e cells:** the vertical-cavity Nusselt correlation of ISO 15099 (Wright), at a mean of -5 °C.
- **Costs** are relative judgements against the lining, not quotes; see `kit/costs.yaml` on v2 for the unit-rate basis.
- **Not modelled:** 3-D corners, thermal bypass in detail (an ISO 6946 Annex F level-2 allowance of ΔU 0.032 is added), radiation
  in the drained gap, moisture-dependent λ, and the real geometry of piers and heads.

[^iso13788]: EN ISO 13788:2012, *Hygrothermal performance of building components — Internal surface temperature to avoid critical surface humidity and interstitial condensation*, clause 5 (temperature factor f_Rsi, 80% surface RH criterion for mould).
[^din4108]: DIN 4108-2:2013, *Wärmeschutz und Energie-Einsparung in Gebäuden — Teil 2: Mindestanforderungen an den Wärmeschutz*, 6.2: f_Rsi ≥ 0.70 (θsi ≥ 12.6 °C at 20 / -5 °C, Rsi 0.25). Confirmed through secondary sources; the standard itself was not read.
[^phcomfort]: Passive House Institute, *Criteria and Algorithms for Certified Passive House Components: Transparent Building Components*, v5.2, 2019: 3.2 |θsi − θop| ≤ 4.2 K; Table 1 f_Rsi=0.25 ≥ 0.70 cool-temperate, 0.75 cold, 0.80 arctic.
[^ash55]: ANSI/ASHRAE Standard 55-2010, Addendum f, Table 5.2.4.1: radiant temperature asymmetry limits, cool wall < 10 K.
[^nbc936]: National Research Council Canada, *National Building Code of Canada 2020*, Vol. 2, Division B, Tables 9.36.2.6.-A (without HRV) and 9.36.2.6.-B (with an HRV to 9.36.3.9), pp. 9-240/241. Zone 6 (4000–4999 HDD): walls RSI 3.08 / 2.97, ceilings below attics 8.67, cathedral ceilings and flat roofs 4.67; zone 7A: walls 3.08 / 2.97, cathedral 5.02. https://publications.gc.ca/collections/collection_2022/cnrc-nrc/NR24-28-2020-eng.pdf
[^sb12]: Ontario, *2024 Building Code Compendium*, SB-12 *Energy Efficiency for Housing*, Tables 3.1.1.2.A (Zone 1, < 5000 HDD) and 3.1.1.3.A (Zone 2): package A1 above-grade walls effective RSI 3.00 (Zone 1) / 3.58 (Zone 2); ceiling without attic effective RSI 4.87; HRV 75% / 81%. https://www.ontario.ca/document/2024-building-code-compendium/sb-12-energy-efficiency-housing
[^hdd]: Ontario, *2024 Building Code Compendium*, SB-1 *Climatic and Seismic Data*, Table 2: Huntsville 4,850 HDD, January 2.5% / 1% -26 / -29 °C; Bracebridge 4,800, -26 / -28 °C; Gravenhurst (Muskoka Airport) 4,760, -26 / -28 °C. https://www.ontario.ca/document/2024-building-code-compendium/sb-1-climatic-and-seismic-data
[^nbc4818]: NBC 2020, Vol. 1, Division B, Sentence 4.1.8.18 and Table 4.1.8.18 (pp. 4-73/74): Vp = 0.3 S(0.2) IE Sp Wp, Sp = Cp Ar Ax / Rp with 0.7 ≤ Sp ≤ 4.0, Ax = 1 + 2 hx/hn; Category 1 exterior walls Cp 1.00, Ar 1.00, Rp 2.50; Sentence (7)(g): non-ductile connections of such walls above the first level take Cp 2.0 and Rp 1.0, and (7)(a) friction from gravity is not counted.
[^iso6946]: EN ISO 6946:2017, *Building components and building elements — Thermal resistance and thermal transmittance — Calculation methods*, 6.9 (ventilated air layers) and Annex F (corrections for air voids, ΔU″ = 0.01 / 0.04 for levels 1 / 2, and for mechanical fasteners).
[^cg]: EN 13167, *Thermal insulation products for buildings — Factory made cellular glass (CG) products*. Example data: FOAMGLAS T4+ EPD (IBU, EPD-PCE-20200299-IBB1-EN): λD 0.041 W/mK, 110 kg/m³, compressive strength 0.6 MPa, μ practically infinite. History: Pittsburgh Corning launched FOAMGLAS in 1942 (https://www.foamglas.com/en/about-fg). Unchanged λ after almost 50 years on a flat roof is a maker's claim citing FIW Munich, 2017, not independently seen: https://www.foamglas.com/en/advice-center/protection-areas/temperature
[^annex39]: IEA ECBCS Annex 39, *High Performance Thermal Insulation — Summary Subtask A+B*: fumed-silica core about 0.004 W/mK evacuated and about 0.020 W/mK at ambient pressure (3.3); 25-year safe values λ < 0.007–0.008 W/mK for multi-metallised films (Table 3); Swiss design values 0.006 (Al foil) / 0.008 (metallised film) (Table 4); service life 30–50 years, limited by air permeation. https://annex53.iea-ebc.org/Data/publications/EBC_Annex_39_Report_Summary_Subtask-A-B.pdf ; H. Simmler and S. Brunner, "Vacuum insulation panels for building application", *Energy and Buildings* 37 (2005) 1122–1131.
[^vig]: R. E. Collins and T. M. Simko, "Current status of the science and technology of vacuum glazing", *Solar Energy* 62(3), 1998, 189–213; T. M. Simko, R. E. Collins, F. A. Beck, D. Arasteh, *Edge Conduction in Vacuum Glazing*, LBL-36958, 1995 (0.25 mm pillars, solder-glass edge fused at about 500 °C, < 0.1 Pa; measured gap conductance 1.2 W/m²K, 0.8 of it radiation and 0.4 pillars); N. Kocer et al., *Predicting Thermal Transmittance of Vacuum Insulating Glazing Units — Center of Glazing*, LBNL, 2025, 2.2 (pillars 0.3–0.5 mm at 20–50 mm; Rp = 1/(4k₁r) + 1/(4k₂r) + h/(kₚπr²)).
[^yovanovich]: Constriction resistance of an isothermal circular contact of radius a on a half-space, R = 1/(4ka): M. M. Yovanovich, 1975, as used in Kocer et al., LBNL 2025, Eq. 2.7 (see the vacuum-glazing footnote).
[^perm]: W. F. Brace, "Permeability of crystalline and argillaceous rocks", *Int. J. Rock Mech. Min. Sci.* 17, 1980, 241–251 (crystalline rock in place about 10⁻¹⁸–10⁻¹³ m², intact laboratory samples about 1,000 times lower); M. Filomena, J. Hornung, H. Stollhofen, "Assessing accuracy of gas-driven permeability measurements", *Solid Earth* 5, 2014, 1–11 (German building sandstones 0.02 to about 1,800 mD, 2 × 10⁻¹⁷ to 2 × 10⁻¹² m²).
[^perlite]: Perlite Institute, *Silicone treated Perlite — Loose Fill Insulation* (ASTM C549, 32–176 kg/m³, water-repellent) and *Thermal Performance of Masonry Walls Insulated with Perlite* (0.34 Btu·in/h·ft²·°F at 7 lb/ft³ = 0.049 W/mK; field settlement 0.41% in a 20 ft column after 235 days, then stable). https://www.perlite.org/wp-content/uploads/2018/03/thermal-performance-perlite-insulated-masonary.pdf
[^fgg]: GEOCELL foamed-glass gravel technical data sheet, 2018 (EN 13055-2; λ ≤ 0.080 declared, design 0.11 W/mK; 0.00 vol% internal water absorption; frost resistant); J. Zegowitz, "Cellular Glass Aggregate Serving as Thermal Insulation and a Drainage Layer", *Buildings XI*, 2010 (dry 0.08–0.095, design 0.11–0.14 W/mK; 7–15 vol% water after 28 days submerged).
[^pumice]: Hekla Pumice 10–35 technical sheet: loose bulk 260–490 kg/m³, 0.10 kcal/m·h·°C = 0.116 W/mK (moisture state not stated). The value for solid pumice stone is an estimate.
[^aerogel]: Cabot Lumira aerogel granules: R 8 per inch (about 0.018 W/mK), hydrophobic; Aspen Aerogels Spaceloft blanket data sheet: 0.015 W/mK.
[^glassfatigue]: S. M. Wiederhorn, "Influence of water vapor on crack propagation in soda-lime glass", *J. Am. Ceram. Soc.* 50(8), 1967; long-term design strengths of glass in sustained tension, e.g. ASTM E1300 load-duration factors.
[^damjanac]: B. Damjanac and C. Fairhurst, "Evidence for a long-term strength threshold in crystalline rock", *Rock Mechanics and Rock Engineering* 43, 2010, 513–531 (threshold about 0.4 of short-term UCS).
[^iso15099]: ISO 15099:2003, *Thermal performance of windows, doors and shading devices — Detailed calculations*, 5.3.3.2 (Nusselt number for vertical cavities, after J. L. Wright 1996).
[^emis]: Engineering ToolBox, "Emissivity Coefficients" (from handbook tables): stainless polished 0.075, type 301 0.54–0.63, weathered 0.85; gold highly polished 0.02–0.04; granite 0.96. Pilkington technical bulletin ATS-138: uncoated glass 0.84, low-e coatings 0.04–0.20; pyrolytic (hard-coat) products about 0.10–0.20.
[^dynamic]: B. J. Taylor, D. A. Cawthorne and M. S. Imbabi, "Analytical investigation of the steady-state behaviour of dynamic and diffusive building envelopes", *Building and Environment* 31(6), 1996, 519–525: U_dyn = ρc u / (exp(ρc u R) − 1). Monitored buildings report savings of 10% or more (J. Samuel, MSc thesis, Univ. of Strathclyde, 2002).
[^ornl]: J. Kośny, T. Petrie, D. Gawin, P. Childs, A. Desjarlais, J. Christian, "Energy Benefits of Application of Massive Walls in Residential Buildings", *Buildings VIII*, ORNL, 2001: for RSI 3 walls DBMS is about 1.5 even in the worst climates (Minneapolis, Chicago), 1.4–2.8 for walls with insulation outside and mass inside; whole-house savings up to 8% in Minneapolis; low-R massive walls can increase energy use there. https://web.ornl.gov/sci/buildings/conf-archive/2001%20B8%20papers/080_Kosny.pdf
[^iso13786]: EN ISO 13786:2017, *Thermal performance of building components — Dynamic thermal characteristics — Calculation methods* (areal heat capacity κ1 by the transfer-matrix method).
[^iso13790]: EN ISO 13790:2008, *Energy performance of buildings — Calculation of energy use for space heating and cooling*, 12.2.1 (gain utilisation factor, a = 1 + τ/15 h).
[^rocks]: E. C. Robertson, *Thermal Properties of Rocks*, USGS Open-File Report 88-441, 1988 (dense basalt about 2.0 W/mK; slate 1.5 across / 2.5 along the cleavage); Natural Stone Institute, *R-Value for Natural Stone* (granite 1.73–3.98, sandstone 1.83–2.90 W/mK).
[^tuff]: M. J. Heap et al., "Fire resistance of the Mt. Epomeo Green Tuff", *Volcanica* 1(1), 2018, 33–48, Table 3: Epomeo Green Tuff 0.50, Neapolitan Yellow Tuff 0.40, Campanian Ignimbrite 0.41 W/mK; Epomeo UCS 4.5 MPa at 44% porosity.
