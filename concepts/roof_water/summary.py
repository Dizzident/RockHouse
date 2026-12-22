"""One picture of the three studies: roof lift by place, wear, snow, flood -> out/roof_water/summary.png"""
import json, sys
from pathlib import Path
R = Path(__file__).resolve().parents[2]; sys.path.insert(0, str(R)); O = R / "out/roof_water"
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
from rockhouse.model import House
J = lambda n: json.loads((O / f"{n}.json").read_text()); h = House(); fig, ax = plt.subplots(2, 2, figsize=(17, 12)); ink, blue, red, grey = "#222", "#2b6cb0", "#c0392b", "#9aa5b1"
a = ax[0, 0]; Z = [("field", "Open roof"), ("ridge", "Ridge"), ("eave", "Eave"), ("hallstep", "Step to the hall roof"), ("verge", "Gable edge"), ("stack", "Chimney")]
for i, (z, n) in enumerate(Z):
    for k, (o, c) in enumerate((("A", grey), ("A2", blue))): v = J(f"leak_{z}_{o}")["as_built"]; y = -i + .19 - .38 * k; a.barh(y, v, .34, color=c); a.text(v + .8, y, f"{v:.0f}", va="center", fontsize=11)
a.axvline(36, color=red, ls="--"); a.text(36.6, -5.42, "25% of the design gust", color=red, fontsize=11); a.set_yticks([-i for i in range(6)], [n for _, n in Z], fontsize=12); a.set_xlim(0, 56); a.set_xlabel("height wind must lift water before it gets behind the granite, mm (more is better)", fontsize=11)
a.set_title("Where water gets in first", fontsize=15, loc="left"); a.legend([plt.Rectangle((0, 0), 1, 1, color=c) for c in (grey, blue)], ["today, gutter 2 in deep", "gutter 1 in deep"], loc="upper right", bbox_to_anchor=(1, .45), frameon=False, fontsize=11)
a = ax[0, 1]
for f, c, ls, n in (("8.7_0.1", blue, "-", "average wear, joints sheltered"), ("25_0.1", blue, "--", "fastest wear, joints sheltered"), ("8.7_1", red, "-", "average wear, joints wear as fast as the face")):
    S = J(f"age_field_A2_{f}")["steps"]; a.plot([q["year"] for q in S], [q["lift"] or 0 for q in S], color=c, ls=ls, marker="o", lw=2, label=n)
a.set_title("The open roof as it wears (gutter 1 in deep)", fontsize=15, loc="left"); a.set_xlabel("years", fontsize=11); a.set_ylabel("lift, mm", fontsize=11); a.set_ylim(0, 50); a.set_xlim(0, 10300); a.legend(frameon=False, fontsize=11)
a = ax[1, 0]; b = [.15, .5, 1, 2]; Q = json.loads((R / "out/snow_flood/base.json").read_text()); v = [Q["slide"][f"bond {x if x < 1 else float(x)} kPa, friction 0.3"]["depth_m"]["settled"] for x in b]
a.bar(range(4), v, .55, color=grey); [a.text(i, q + .03, f"{q:.1f} m", ha="center", fontsize=12) for i, q in enumerate(v)]; m = Q["roof_snow_kPa_if_none_slides"]
for T, c in (("50", ink), ("10000", red)): d = m[T] * 1000 / 9.81 / 250; a.axhline(d, color=c, ls="--"); a.text(-.4, d + .03, f"all the snow of a 1-in-{int(T):,}-year winter, none sliding: {d:.1f} m", color=c, fontsize=11)
a.set_xticks(range(4), ["weak bond\n0.15 kPa", "0.5 kPa", "1 kPa", "strongest measured\n2 kPa"], fontsize=11); a.set_ylim(0, 2.6); a.set_ylabel("settled snow on the roof when it lets go, m", fontsize=11); a.set_title("How deep snow gets before it slides", fontsize=15, loc="left")
a = ax[1, 1]; L = h.lv; g, B, rk = L["grade"], L["basement"], L["rock"]
a.fill_between([-30, 80], -22, rk, color="#d9d4cb"); a.fill_between([-30, 80], rk, g, color="#c9d6b8"); a.fill_between([-1.7, 51.7], B - 2.3, g, color="#fff"); a.fill_between([0, 50], B, g - 1.5, color="#9cc9ee"); a.fill_between([-1.7, 51.7], B - 2.3, B, color="#9cc9ee")
for x in (-1.7, 49.7): a.add_patch(plt.Rectangle((x, B - 2.3), 2, 2.3 - B + 14, color="#d8b98a"))
a.add_patch(plt.Rectangle((0, B - 1.7), 50, 1, color="#555")); a.add_patch(plt.Rectangle((0, B - .7), 50, .7, color="#8d99a6")); a.add_patch(plt.Rectangle((0, -.8), 50, .8, color="#8d99a6"))
a.annotate("", (25, B + 1.4), (25, B - 1.4), arrowprops=dict(arrowstyle="-|>", color=red, lw=3)); a.text(54, B + .5, "0.55 m of water trapped\nunder an empty basement\nlifts the floor", color=red, fontsize=11)
a.text(3, -7.5, "with no working drain the rock pit\nfills like a bath, about 2,000 m³", fontsize=12); a.plot([-1.7, -30], [B - 2.3, B - 3], color=blue, lw=4); a.text(-29.5, B - 5.4, "gravity drain to lower ground:\nthe one part that must keep working", color=blue, fontsize=11)
a.text(25, 5, "main floor, 1.5 ft above ground", ha="center", fontsize=11); a.set_xlim(-30, 80); a.set_ylim(-22, 15); a.axis("off"); a.set_title("If the drain fails, the basement fills", fontsize=15, loc="left")
for q in ax.flat: q.spines[["top", "right"]].set_visible(False)
fig.tight_layout(pad=2.2); fig.savefig(O / "summary.png", dpi=95)
