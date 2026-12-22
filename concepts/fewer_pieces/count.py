"""How few stones can the shell be built from? Re-runs the real wall filler (rockhouse.pieces) with longer stock and counts what it sets, without
making the new solids. Nothing in rockhouse/ uses this.   uv run python concepts/fewer_pieces/count.py [stock] """
import sys
from collections import Counter
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from rockhouse import pieces as P
from rockhouse.model import House

CASES = {"today": {}, "54": {54: .9}, "48": {48: .9}, "54+42": {54: .9, 42: 1.2}}


def count(extra):
    base = [dict(d) for d in (P.WALL, P.CROSS)]; [d.update(extra) for d in (P.WALL, P.CROSS)]; n = Counter(); real = P.Shell.leaf; other = P.Shell.put; stacked = []
    def put(self, code, T, key, *a, **k): n[code] += 1
    class S(P.Shell):
        def put(self, code, *a, **k): n[code] += 1
        def steel(self): pass
        def stack(self): pass
        def ribs(self): pass
        def planks(self): pass
        def roof(self): pass
    try: s = S(House()); stacked = s.stacked
    finally: [(d.clear(), d.update(b)) for d, b in zip((P.WALL, P.CROSS), base)]
    return n, stacked


if __name__ == "__main__":
    for name in (sys.argv[1:] or CASES):
        n, st = count(CASES[name]); w = {k: v for k, v in n.items() if k[:2] in ("SC", "SR", "ST")}
        print(f"{name:8s} sandstone wall bars {sum(w.values()):5d}  stacked perpends {st}  ", dict(sorted(w.items(), key=lambda q: -q[1])))
