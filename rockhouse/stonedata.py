"""The structural stone of the inner leaf, walls, ribs and planks, from params.yaml (materials.sandstone): one source for its weight, strength and name.

The code, the pieces and the bill call this part of the house "sandstone" (sandstone_wall, sandstone_rib ...). To try another stone, change that line
of params.yaml (add `name`), the thermal values beside it and kit/stones.yaml slots.backing, then rerun concepts/allstone/calc.py. `label` puts the
real name on everything people read. Dolostone was tried on 2026-12-22 (README, open items): 5 of 267 checks failed."""
import re
from pathlib import Path

import yaml

_M = yaml.safe_load((Path(__file__).resolve().parents[1] / "params.yaml").read_text())["materials"]["sandstone"]
GAMMA = float(_M["gamma"]); FC = float(_M["fc"]); NAME = _M.get("name", "sandstone")      # kN/m3, MPa
KG_M3 = GAMMA / 9.81 * 1000; PCF = GAMMA * 6.3659


def label(s):
    """Text for people: "sandstone" by the stone's real name, in the same case."""
    if not isinstance(s, str) or NAME == "sandstone": return s
    return re.sub("sandstone", lambda m: NAME.upper() if m[0].isupper() else NAME.capitalize() if m[0][0].isupper() else NAME, s, flags=re.I)
