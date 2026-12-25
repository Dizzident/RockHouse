"""Every run of slope.py behind the roof's shaking table: today's bars, the large ones, the hall's joints, and the large ones damaged. Writes the table to concepts/allstone/results.json ("shake_bay").

  MJ=<folder with mujoco> RH_ROOF_BARS=bay .venv/bin/python concepts/v2_roof/shake_all.py [processes, 4] [folder, out/v2_roof/shake]

One file a run; runs that are already in the folder are kept, so it can be stopped and started again. A run takes 2 to 10 minutes on one core; there are 99."""
import json, os, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import numpy as np, yaml

HERE = Path(__file__).resolve().parent; ROOT = HERE.parents[1]; TABLE = ROOT / "concepts/allstone/results.json"; WAYS = ("down", "up", "east"); BAY = yaml.safe_load((ROOT / "params.yaml").read_text())["roof"]["bay"]
SERIES = (("hall", 5, "1.0"), ("hall", 5, "2.1"), ("hall", 5, "3.15"), ("bay", 16, "1.0"), ("bay", 16, "2.1"), ("bay", 5, "3.15"), ("now", 5, "1.0"), ("now", 5, "2.1"))      # kind, records, strength
DAMAGE = dict(noA=("bay", "one plate missing under every stone (A, left)", dict(DROP=0), 5), noB=("bay", "one plate missing under every stone (B, left)", dict(DROP=1), 5), crackA=("bay", "every two-course stone cracked right through at mid-length and one plate (A, left) missing", dict(CRACK=1, DROP=0), 5),
              hall_noA=("hall", "over the hall, one plate missing under every stone (A, left)", dict(DROP=0), 5), mu4=("hall", "over the hall, friction .4", dict(MU=.4), 5), short_2mm=("bay", "every plate cut up to 2 mm short, at random", dict(TOL=2), 3))      # all at 2.1


def jobs():
    """name of the run -> (environment, arguments of slope.py)."""
    J = {f"{k}_ramp_{w}": ({}, (k, "ramp", w)) for k in ("hall", "bay", "now") for w in WAYS}
    J |= {f"{k}_{q}_{x}": ({}, (k, q, x)) for k, n, x in SERIES for q in range(n)}
    for d, (k, _, env, n) in DAMAGE.items(): J |= {f"{d}_{q}_2.1": (env, (k, q, "2.1")) for q in range(n)}
    return J


def run(out, name, env, args):
    p = out / f"{name}.json"
    if p.exists(): return
    e = dict(os.environ, OMP_NUM_THREADS="1", **{k: str(v) for k, v in env.items()}); r = subprocess.run([sys.executable, str(HERE / "slope.py"), *map(str, args)], env=e, capture_output=True, text=True); L = [l for l in r.stdout.splitlines() if l.startswith("{")]
    if r.returncode or not L: print(name, "failed:", (r.stderr.strip().splitlines() or ["no output"])[-1], flush=True); return
    p.write_text(L[-1]); print(name, L[-1][:200], flush=True)


def table(out):
    get = lambda n: json.loads((out / f"{n}.json").read_text()); med = lambda v: round(float(np.median(v)), 1)
    def quakes(v): return dict(runs=len(v), fallen=sum(d["plates_fallen"] > 0 or d["max_mm"] > 300 for d in v), max_mm=round(max(d["max_mm"] for d in v), 1), median_mm=med([d["max_mm"] for d in v]), typical_mm=med([d["median_mm"] for d in v]))
    def lean(n): return {w: {a: d[a] for a in ("5", "25", "falls") if a in d} for w in WAYS for d in [get(f"{n}_ramp_{w}")]}
    T = {k: {x: quakes([get(f"{k}_{q}_{x}") for q in range(n)]) for l, n, x in SERIES if l == k} for k in ("bay", "hall", "now")}; T = T.pop("bay") | T
    T |= dict(layout="both plates of an end in one lane over the rib, heads at 46.5 and 49.75 in; ridge stones one plate an end", plate_in=[BAY["strut_in"], BAY["strut_w"]], lean_g={k: lean(k) for k in ("now", "bay", "hall")},
              variants={d: {"what": w, "2.1": quakes([get(f"{d}_{q}_2.1") for q in range(n)])} for d, (_, w, _, n) in DAMAGE.items()},
              note="A whole slope from eave to ridge, stones of 10 ft, three wide; hall: 36 in stones across the ribs and 9 ft ones between them (concepts/v2_roof/slope.py); three-way records matched to the site through a stiff 0.2 s building, x 1.5 at the roof, friction 0.5; the ridge row has no stop against the other slope")
    return T


if __name__ == "__main__":
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 4; out = Path(sys.argv[2]) if len(sys.argv) > 2 else ROOT / "out/v2_roof/shake"; out.mkdir(parents=True, exist_ok=True); J = jobs()
    with ThreadPoolExecutor(n) as X: list(X.map(lambda k: run(out, k, *J[k]), J))
    left = [k for k in J if not (out / f"{k}.json").exists()]
    if left: sys.exit(f"{len(left)} of {len(J)} runs are missing: {' '.join(left[:9])}")
    R = json.loads(TABLE.read_text()); R["shake_bay"] = table(out); TABLE.write_text(json.dumps(R, indent=1)); print("table written to", TABLE)
