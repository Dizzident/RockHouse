"""Roof side-joint options (owner, 2026-12-22): what each does to cutting, cover and cost. Nothing in rockhouse/ uses this.
  A  today: a sawn half-lap with a gutter slot under the neighbour's lip
  B  a butt joint closed by one loose granite strip in two saw kerfs, as on the walls
  C  B with a second strip behind the first and a drained slot between them
Real solids, counted by rockhouse.bill.cuts and priced by rockhouse.cost on the v2 bill (field and eave bars; other roof bars unchanged).
  uv run python concepts/roof_joint/study.py      -> out/roof_joint/options.png, options.json"""
import copy
import json
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from rockhouse import cost
from rockhouse.bill import cuts, shape
from rockhouse.model import House, ROOT
from rockhouse.stone import Joint, bar, cube, roof_bar, roof_section

KW, KD, SEC = .375, 1.5, 1.9            # kerf width and depth, distance to the second strip (in)
FRONT = 11.0                            # the strip in front of the bearing land (11.5 to 13.75 in), so what it stops drains down the wash with no weep notch, as on the walls
OUT = ROOT / "out/roof_joint"; OUT.mkdir(parents=True, exist_ok=True)


def option(J, kind, which):
    if which == "A": return roof_bar(J, kind)
    w = J.width - J.gap; m = bar(roof_section(J, kind), 0, w) if which == "B" else roof_bar(J, kind, left=False, right=False) ^ cube(0, -99, -99, w, 99, 199)      # C keeps the weep: its second strip drains behind the land
    for n in ([FRONT] if which == "B" else [FRONT, FRONT + SEC]):
        for x in (-1, w - KD): m -= cube(x, n, -60, x + KD + 1, n + KW, 120)
    return m


def main():
    J = Joint(House(), "roof"); B = json.loads((ROOT / "out/v2/bill.json").read_text()); up = 25.0 * 10; res = {}
    for o in "ABC":
        b = copy.deepcopy(B); ft = {}
        for code, kind in (("RF", "field"), ("REF", "eave")):
            m = option(J, kind, o).scale((1 / 12,) * 3); v, a, f, _, _, dims = shape(m); thru, pos = cuts(m); t = next(t for t in b["pieces"] if t["id"] == code)
            if o != "A": t.update(ft3=v, ft2=a, faces=f, passes=int(thru), positioned=int(pos))
            bb = option(J, kind, o).bounding_box(); ft[code] = dict(ft3=round(v, 2), positioned=int(pos), box_in=[round(bb[i + 3] - bb[i], 1) for i in range(3)])
            if o != "A":                                                                   # the loose strips themselves
                n = t["count"] * (1 if o == "B" else 2); L = J.slope and 41 / 12; b["pieces"].append(dict(id="RB", name="Roof baffle strip", kind="granite_baffle", mat="granite", count=n, ft3=round(L * 2.7 / 12 * .25 / 12, 4), ft2=round(2 * L * (2.95 / 12), 2), faces=6, passes=6, positioned=0, dims=[.02, .23, 3.4], chiral=False, shape_of="BF"))
        tot = [cost.price(b, s)["total"] / 1e6 for s in cost.SC]; e = [39.37, 31.5, 59.06]
        res[o] = dict(bars=ft, total_musd=[round(x, 2) for x in tot], cover_mm=round((J.side_lip if o == "A" else FRONT) * 25.4), upper_loss_mm=up, fits_reject=all(p <= q for p, q in zip(sorted(ft["RF"]["box_in"]), sorted(e))), barriers={"A": 1, "B": 1, "C": 2}[o])
    for o in "BC": res[o]["saving"] = [round(x - y, 2) for x, y in zip(res["A"]["total_musd"], res[o]["total_musd"])]
    (OUT / "options.json").write_text(json.dumps(res, indent=1)); print(json.dumps(res, indent=1))
    fig, ax = plt.subplots(1, 3, figsize=(18, 6.4)); names = dict(A="A. Today: sawn half-lap", B="B. One loose strip", C="C. Two loose strips, drained between")
    col = ("#8d99a6", "#a7b1bb")
    for q, o in zip(ax, "ABC"):
        m = option(J, "field", o); sec = lambda dx: m.translate((dx, 0, 0))
        for dx, c in ((-J.width, col[0]), (0, col[1])):                                     # cut square to the slope line, 24 in up the bar: both layers present
            s = m.translate((dx, 0, 0)).transform([[1, 0, 0, 0], [0, 1, 0, 0], [0, 0, 1, -24]]).slice(0)
            for p in s.to_polygons(): q.fill([v[0] for v in p], [-v[1] for v in p], fc=c, ec="#222", lw=1.3)
        g = J.gap
        if o != "A":
            for n in ([FRONT] if o == "B" else [FRONT, FRONT + SEC]): q.fill([-g - KD + .1, KD - .1, KD - .1, -g - KD + .1], [-n - .06, -n - .06, -n - .31, -n - .31], fc="#b5472f", ec="#5e1f12", lw=.8)
        q.plot([-14, 18], [0, 0], color="#222", lw=.8); q.text(2, .6, "weather", fontsize=11); q.axhline(-up / 25.4, color="#c0392b", ls="--", lw=1.2); q.text(-13.6, -up / 25.4 + .2, "worst-case wear, 10,000 years", color="#c0392b", fontsize=9)
        r = res[o]; q.set_title(names[o], fontsize=15, weight="bold"); q.set_xlim(-14, 18); q.set_ylim(-16, 2); q.set_aspect("equal"); q.axis("off")
        d = f"{r['bars']['RF']['positioned']} positioned cuts a bar     mid total ${r['total_musd'][1]:.1f}M" + ("" if o == "A" else (f"\nsaves ${r['saving'][1]:.1f}M mid (${r['saving'][0]:.1f}M low, ${r['saving'][2]:.1f}M high)" if r["saving"][1] > 0 else f"\ncosts ${-r['saving'][1]:.1f}M more mid: its second strip needs a drain notch"))
        q.text(2, -16.4, d + f"\n{r['barriers']} line{'s' if r['barriers'] > 1 else ''} of defence     fits a reject block: {'yes' if r['fits_reject'] else 'no'}", ha="center", va="top", fontsize=12)
    fig.suptitle("Roof side joint, cut across two neighbouring bars", fontsize=18); fig.subplots_adjust(bottom=.2, top=.86, wspace=.05); fig.savefig(OUT / "options.png", dpi=110)


if __name__ == "__main__": main()
