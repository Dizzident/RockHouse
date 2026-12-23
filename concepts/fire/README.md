# A severe house fire that nobody puts out

Run `OMP_NUM_THREADS=2 .venv/bin/python concepts/fire/fire.py` (about two minutes). It writes `results.json`; `rockhouse.calcs.checks` reads it (group "Fire").

**Verdict.** The ribs, walls, piers, lintels and kitchen arch should still stand (fairly confident). Floors and stairs are lost. **The roof planks are the weak point:** they may crack through from the heat, and some or many could fall (moderate confidence that many crack; how many fall is not known). An engineer must inspect the shell before anyone goes in. The gables need shoring before the next winter if the damage is deep.

## Numbers

Fuel: 948 MJ/m2 of contents and 411 of building on every floor, 2,450 GJ in all.

| Fire | Hottest gas | Peak at | Stone past 573 C | past 460 C | past 300 C |
|---|---|---|---|---|---|
| Attic, bare ribs and planks | 787 C | 3.8 h | 30 mm (44) | 59 (87) | 136 (189) |
| Bedroom, plasterboard lined | 1,323 C | 0.8 h | 38 (60) | 49 (77) | 75 (110) |
| Great hall | 1,146 C | 0.5 h | 23 (35) | 32 (48) | 54 (77) |
| Whole shell, floors down | 1,191 C | 0.9 h | 35 (56) | 48 (75) | 79 (115) |
| The same, then 12 h of burning debris | 1,191 C | 0.9 h | 35 (56) | 60 (87) | 161 (223) |

In brackets: conductivity that does not fall with heat, the safe end. Bare floor steel passes 550 C in 4-7 minutes in the hot fires and about an hour in the attic.

Three depths of lost stone were tried on every exposed face: 30 mm (expected), 87 mm (severe), 189 mm (extreme: all stone past 300 C is gone).

| | New | 30 mm | 87 mm | 189 mm | Needs |
|---|---|---|---|---|---|
| Hall rib, safety at friction 0.6, snow one side | 2.10 | 2.05 | 1.97 | 1.82 | 1.5 |
| The same at friction 0.4 | 1.28 | 1.24 | 1.15 | falls | 1.0 |
| Hall plank bending, MPa, if not cracked | 0.90 | 0.98 | 1.26 | 2.49 | 1.2 for ever, 6.0 breaks |
| 9 ft lintel bending, MPa, if not cracked | 0.40 | 0.44 | 0.55 | 0.85 | 1.2 |
| Gable alone against 1/50 wind (111.9), kNm/m | 134 | 127 | 114 | 92 | 111.9 |

- **Cracking.** Hot faces and cold cores pull each other apart. The calculated tension inside a plank is about 25 MPa and the stone breaks at 6, so cracks are likely even if the sum is wrong by a factor of three. A cracked rib stone is still squeezed and stays; a cracked lintel has the wall arching over it; a cracked plank only stays if it wedges against its neighbours (62-100 kN a course), which nothing guarantees.
- **Beams pushing the walls.** A floor beam grows 120-129 mm by 600 C. The old 1 in gaps closed at about 280 C, when the steel could still push with up to 9.8 MN. Now 3 in at each end: the gap outlasts the steel's strength (it touches at about 690-735 C).
- **Falling floors.** Beam ends slide out of their pockets. The gable straps get a weak link at 25 kN; three floors pulling at once then bring 101 of the 127 kNm/m a gable resists.
- **How long it stands.** No limit was found for burnt ribs and walls at the expected depth, but with planks missing, rain and frost reach the ribs and beds. Re-roof and re-floor within years. The 10,000-year life is not shown for an unrepaired shell. A design earthquake before the floors are back could bring a gable down (0.091 g free against 0.123 g).

## Worth doing, cheapest first

1. 3 in free behind every beam end (done; no cost).
2. A weak link in each gable strap (specified; small cost, not priced).
3. Sprinklers, attic first: already the plan for the attic escape, not designed. They keep the planks from ever getting this hot.
4. Keep spare roof planks from the quarry's rejects on site.

## Sources

- Fire curves, fuel: EN 1991-1-2:2002 Annexes A and E (read). It covers rooms up to 500 m2 and 4 m high with no roof opening; the hall, attic and whole shell are outside that.
- Compression after heating: [Jankovicova et al. 2025](https://www.mdpi.com/2075-5309/15/13/2282) (read): full strength to 460 C, 76% at 620, 67% at 900. [Hajpal](https://www.irbnet.de/daten/iconda/CIB18738.pdf) (read): ten sandstones to 900 C; some gain strength, carbonate-cemented ones fall apart; fire peels faces like an onion. Other papers put the turn at 300 C to 800 C (abstracts and search summaries only).
- Seen only as search summaries: a heat-damaged crust of 2-3 cm in burnt buildings.
- Steel: EN 1993-1-2 formulas, from memory.

## Assumed or unproven

- Conductivity above 300 C (a published form for sedimentary rock, from memory, stretched). Bending strength of hot sandstone: no data found. Quartz expansion: half counted.
- One-way heating, so corners lose more than shown. No water: a fire hose on hot stone adds spalling. No moisture bursts. Real stone may be carbonate-cemented: test it.
- Ribs were tested as a line of force on fixed shapes, not as a collapse. The loss of cellular glass, pier struts and roof struts was not worked out: the back of the attic planks reaches about 100-125 C, below what softens the glass.
- The kitchen arch was checked by section only: 87 mm lost leaves its ring 436 mm thick of 610 and 675 mm deep of 762, about 2.3 MPa under its 339 kN thrust on half the depth. No thrust line was run for the burnt ring.
- A fallen plank or roof bar striking a rib was not simulated here (see `concepts/whole_house`).
