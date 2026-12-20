"""The heater's fire (2026-12-20): the logs, embers and flame cards stay inside the firebox, and every card plays its own flipbook cell."""
import numpy as np
from rockhouse import heater as HT


def test_fire_inside_the_firebox():
    S = HT.solids(); cx, cy = HT.C; w, d, zf = HT.FB["w"] / 2, HT.FB["d"] / 2, HT.FB["zf"]; head = zf + HT.FB["dz"] + HT.FB["door"][1]
    for n, m in (("heater_embers", 1 / 6), ("heater_logs", 1 / 3), ("heater_fire", 1 / 3)):                    # the bed spreads nearer the brick
        x0, y0, z0, x1, y1, z1 = S[n][1].bounding_box(); assert x0 > cx - w + m and x1 < cx + w - m and y0 > cy - d + m and y1 < cy + d - m, n
        assert z0 >= zf - 1e-6 and z1 < head, n                                             # the flames' tips show through the glass, not cut off by its head
    assert (S["heater_logs"][1] ^ S["heater_firebox"][1]).volume() < 1e-6


def test_each_card_has_its_own_cell():
    Q = HT.flame_cards(); cells = {(int(np.mean([u for u, _ in U]) * HT.FLIP), int(np.mean([v for _, v in U]) * HT.FLIP)) for _, U in Q}
    assert len(cells) == len(Q) <= HT.FLIP ** 2
    assert all(0 < c < 1 for _, U in Q for q in U for c in q)
