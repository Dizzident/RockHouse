"""Fixes, extra test: every stone that passes the 10,000-year stress limit in any resting run, listed for geometry.py (WH_CRACK) to break right through at mid-length.
  .venv/bin/python concepts/whole_house/cracked.py [LIMIT .2]     -> WH_OUT/crack.json"""
import glob, json, sys
import numpy as np
import sim
lim = float(sys.argv[1]) if len(sys.argv) > 1 else .2; z = np.load(sim.OUT / "blocks.npz"); k = np.char.startswith(z["kind"].astype(str), "sandstone") | (z["kind"] == "footing") | (z["kind"] == "granite_pier"); u = 0; n = 0
for f in glob.glob(str(sim.OUT / "imperfect_*.npz")): u = np.maximum(u, np.load(f)["use"]); n += 1
q = np.nonzero(k & (u > lim))[0]; (sim.OUT / "crack.json").write_text(json.dumps(q.tolist())); from collections import Counter; print(n, "resting runs;", len(q), "stones cracked", Counter(z["code"][q].astype(str)).most_common(12))
