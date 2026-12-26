"""The one place that decides v3's and v4's roof; which block goes where and what marks it carries is rockhouse/rejects.py, shared with v2. No Blender here.

MODE: RH_ROOF if it is set (empty or "chosen": v3's chosen granite; "mixed"; "sorted"), else "sorted" for v4 (RH_FINISH=plain) and the chosen granite for v3."""
import importlib.util, os
from pathlib import Path

# by its file: with RH_MAIN set, `rockhouse` is the main checkout's package, and the roof must come from the same checkout as this code
spec = importlib.util.spec_from_file_location("rejects_shared", Path(__file__).resolve().parents[2] / "rockhouse/rejects.py"); R = importlib.util.module_from_spec(spec); spec.loader.exec_module(R)

MODE = os.environ.get("RH_ROOF", "sorted" if os.environ.get("RH_FINISH", "") == "plain" else "")
MODE = "" if MODE == "chosen" else MODE
if MODE not in ("", "mixed", "sorted"): raise SystemExit("RH_ROOF: chosen (or empty), mixed or sorted, not " + MODE)


def lay(stones, mode=MODE, seed=17):
    """As rockhouse.rejects.lay, in the mode above unless one is given."""
    return R.lay(stones, mode, seed)
