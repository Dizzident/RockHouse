"""Checks the written files from the files alone, then the CSV mode and the fleet limits on the small example.   .venv/bin/python concepts/transport/test_plan.py"""
import csv
import datetime as dt
import json
import math
import subprocess
import sys
import tempfile
from collections import Counter, defaultdict
from pathlib import Path
import yaml

H = Path(__file__).resolve().parent; D = dt.date.fromisoformat; read = lambda p: list(csv.DictReader(open(p)))


def run(*a):
    """plan.py in a new folder. Returns the exit code, what it printed, and the folder."""
    d = tempfile.mkdtemp(); q = subprocess.run([sys.executable, str(H / "plan.py"), "--out", d, *a], capture_output=True, text=True); return q.returncode, q.stdout + q.stderr, Path(d)


def check(R):
    """One results folder, against the inputs it says it used."""
    cfg = yaml.safe_load((R / "inputs_used.yaml").read_text()); loads, parts, days = (read(R / f) for f in ("loads.csv", "load_pieces.csv", "days.csv")); when = {l["load"]: D(l["date"]) for l in loads}; W = defaultdict(float); st = defaultdict(lambda: defaultdict(lambda: 10 ** 9)); a, b = cfg["roads"]["spring_dates"]; use = Counter()
    assert len({p["piece"] for p in parts}) == len(parts); assert all((D(p["set_on"]) - when[p["load"]]).days >= cfg["site"]["days_ahead"] for p in parts)
    for p in parts: W[p["load"]] += float(p["kg"]) / 1000; q = st[p["load"], p["deck_x_m"], p["deck_y_m"]]; k = int(p["level_from_top"]); q[k] = min(q[k], int(p["order_in_build"]))
    assert all([q[k] for k in sorted(q)] == sorted(q.values()) for q in st.values()), "a piece needed first is under another"
    for l in loads:
        F = cfg["fleet"][l["truck"]]; m = float(l["cargo_t"]); half = cfg["roads"]["spring_limit"] and a <= l["date"][5:] <= b; assert m >= W[l["load"]] - .02 and m <= F["payload_spring_t" if half else "payload_t"] + .01 and D(l["date"]).weekday() < cfg["schedule"]["days_week"]; use[l["truck"], l["date"]] += 1
        assert l["source"] in cfg["sources"] and l["truck"] in cfg["sources"][l["source"]]["trucks"]
    for (v, _), n in use.items(): F = cfg["fleet"][v]; mid = lambda k: F[k][1]; km = min(q["km"] for q in cfg["sources"].values() if v in q.get("trucks", [])); h = mid("load_h") + mid("unload_h") + mid("wait_h") + 2 * km / cfg["roads"]["speed_kmh"][1]; assert n <= F["count"] * max(1, math.floor(cfg["roads"]["shift_h"] / h)), "more loads than the trucks can bring"
    assert max(Counter(l["date"] for l in loads).values()) <= cfg["site"]["trucks_day"]; assert max(float(d["yard_m2"]) for d in days) <= cfg["site"]["yard_m2"] + .1; s = 0.
    for d in days: s += float(d["delivered_t"]) - float(d["set_t"]); assert s > -1.5 and abs(s - float(d["stock_t"])) < 1.5            # rounding of the daily figures
    assert sum(int(r["loads"]) for r in read(R / "rates.csv")) == len(loads); return cfg, loads, parts


def test_house():
    cfg, loads, parts = check(H / "results"); p = Path(cfg["pieces"]["bill"]); p = p if p.is_absolute() else Path(cfg["pieces"]["house"] or H.parents[1]) / p; bill = json.loads(p.read_text())["pieces"]; C = Counter(q["code"] for q in parts); assert len(parts) == sum(t["count"] for t in bill) and all(C[t["code"]] == t["count"] for t in bill if t["kind"] not in ("steel", "granite_stack"))
    kg = {t["code"]: t["ft3"] * .3048 ** 3 * (yaml.safe_load((H.parents[1] / "params.yaml").read_text())["materials"]["sandstone"]["gamma"] if t["mat"] == "sandstone" else None or 0) / 9.81 * 1000 for t in bill if t["kind"] not in ("steel", "granite_stack")}; assert all(abs(float(q["kg"]) - kg[q["code"]]) < 1 for q in parts if kg.get(q["code"]))
    S = json.loads((H / "results/summary.json").read_text()); assert S["floor"] <= S["cost_mid"]["total"]


def test_example():
    c, t, d = run("--pieces", str(H / "example_pieces.csv"), "--crews", "1", "--km", "60"); assert c == 0, t; cfg, loads, parts = check(d); want = {r["code"]: (int(r["count"]), float(r["weight_kg"])) for r in read(H / "example_pieces.csv")}; got = Counter(p["code"] for p in parts); assert got == {k: n for k, (n, _) in want.items()} and all(abs(float(p["kg"]) - want[p["code"]][1]) < .01 for p in parts)
    top = Counter((p["load"], p["deck_x_m"], p["deck_y_m"]) for p in parts if p["code"] == "WINDOW"); assert set(top.values()) == {1}, "a fragile piece is stacked"


def test_finish():
    c, t, d = run("--pieces", str(H / "example_pieces.csv"), "--finish", "2027-09-30"); assert c == 0, t; last = max(D(p["set_on"]) for p in check(d)[2]); assert dt.timedelta(0) <= D("2027-09-30") - last < dt.timedelta(4)


def test_too_few_trucks():
    f = H / "example_pieces.csv"; c, t, d = run("--pieces", str(f), "--crews", "12", "--km", "400", "--trucks", "quad=1,tridem=1,crane_truck=1"); assert c == 2 and "TOO TIGHT" in t and "trucks:" in t and "time:" in t and not (d / "loads.csv").exists(), t


def test_bad_input():
    with tempfile.NamedTemporaryFile("w", suffix=".csv") as f: f.write("code,count,weight_kg,length_m,width_m,height_m\nA,2,100,1,1,1\nB,x,5,1,1,1\n"); f.flush(); c, t, _ = run("--pieces", f.name); assert c == 1 and "line 3" in t, t
    with tempfile.NamedTemporaryFile("w", suffix=".csv") as f: f.write("code,count,weight_kg,length_m,width_m,height_m\nBIG,1,60000,2,2,2\n"); f.flush(); c, t, _ = run("--pieces", f.name); assert c == 1 and "No truck" in t, t


def test_feet_and_pounds():
    r = read(H / "example_pieces.csv")
    with tempfile.NamedTemporaryFile("w", suffix=".csv") as f:
        w = csv.writer(f); w.writerow("code count weight_lb length_ft width_ft height_in stage order fragile stackable source".split()); w.writerows([[q["code"], q["count"], float(q["weight_kg"]) / .45359237, float(q["length_m"]) / .3048, float(q["width_m"]) / .3048, float(q["height_m"]) / .0254, q["stage"], q["order"], q["fragile"], q["stackable"], q["source"]] for q in r]); f.flush()
        a = run("--pieces", f.name, "--crews", "1", "--km", "60"); b = run("--pieces", str(H / "example_pieces.csv"), "--crews", "1", "--km", "60"); assert a[0] == b[0] == 0 and len(read(a[2] / "loads.csv")) == len(read(b[2] / "loads.csv"))


if __name__ == "__main__":
    for n, f in list(globals().items()):
        if n.startswith("test_"): f(); print("ok", n, flush=True)
