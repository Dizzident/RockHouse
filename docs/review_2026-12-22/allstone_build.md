# Building the all-stone roof: support frame and order (first pass, team lead)
Script: frame.py. Structure of the solid ribs: see REPORT.md (sceptic-structure).

- RS11 to RS19 are flat-bedded and their joint centre of weight stays over the wall (12 in inside its face at z 35 ft): they go up with the wall, no support. TO CONFIRM by the structure study.
- Voussoirs RK20, RW22-31, RC1-3: 217 kN a side, 44 t a rib, heaviest 2.3 t at 36 in wide and solid. These need the frame.
- Frame: two-plane truss on the attic floor beams. Worst member 0.39 (1.5 load factor). Drop 1.5 mm. About 4.6 t bare, 8 t with lagging, bracing, jacks and rollers (x1.7 ASSUMED). Joint bending of the top chord between nodes not checked.
- Each foot 255 kN, 2.0 m from the wall: 674 kNm factored in the attic beam under it, against 2,750 (T1) and 1,040 (B1, taken over the full 50 ft). Floor dead load on top not added yet.
- A finished rib is a 3 ft blade: it needs temporary struts to the gable or the last rib until the planks between them are laid.
- Setting: 20,891 pieces, 8,570 of them hand-set; 3,460 to 7,600 crew hours at the cost file's rates = 86 to 190 weeks for ONE crew of four. The setting time, not the frame, drives the programme.
- Frame cost (ASSUMED): 8 t at $6-15k/t + 8 moves of 2 crew days + bracing $30-80k = about $150-300k direct on one house.

Order: footings and basement; walls, piers and floors to the attic deck with RS11-19 built in; frame on the attic deck at the gable end; rib, lower 1/2 in, brace, roll 9 ft; planks from both eaves up in step, bay by bay behind the frame; keys; glass, struts and bars from both eaves up in step; ridge.

## Update from the structure study
- Self-standing up to RK20 (factor 1.5 or more), but ONLY if the granite pier and its struts keep level with it, never more than a course behind; otherwise prop from RS17.
- Frame from RW22: 403 kN ring, 506 kN with the crown courses. frame2.py: worst member 0.46; one half alone pushes 81 kN sideways: wedge the frame's feet to the walls.
- Lay the ring, close the key, lower the frame, then the crown courses. Lower before any plank goes on.
- Planks, then bars, from both eaves: never more than 4 courses ahead on one side (calculated limit 9 and 14).
- Sideways bracing load of a bare rib: pending.
