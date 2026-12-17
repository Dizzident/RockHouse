"""seasons.json: leaf colour by species and season. Tints multiply the summer atlas in LINEAR space and may exceed 1 (they are ratios target / atlas mean)."""
import json
import numpy as np
from world import OUT
C = json.load(open(OUT / "_build/cards.json")); lin = lambda c: np.where(np.array(c) / 255. <= .04045, np.array(c) / 255. / 12.92, ((np.array(c) / 255. + .055) / 1.055) ** 2.4)
# target mean leaf colours, sRGB. autumn: variant -> (share of trees, colours lerped by vertex colour R)
D = dict(sugarmaple=dict(spring=(138, 152, 62), autumn=dict(orange=(.45, [(206, 122, 24), (214, 84, 22), (186, 52, 22)]), red=(.3, [(200, 70, 24), (176, 36, 22), (148, 26, 24)]), gold=(.25, [(214, 158, 34), (212, 128, 26), (200, 104, 24)])), peak=(.15, .9)),
         redmaple=dict(spring=(142, 134, 66), autumn=dict(scarlet=(.6, [(188, 34, 26), (164, 22, 26), (136, 18, 28)]), orange=(.2, [(206, 92, 24), (194, 56, 24), (168, 34, 24)]), yellow=(.2, [(208, 168, 44), (198, 138, 36), (188, 98, 30)])), peak=(.0, .7)),
         paperbirch=dict(spring=(142, 162, 64), autumn=dict(yellow=(.7, [(218, 182, 40), (208, 164, 34), (186, 140, 36)]), gold=(.3, [(204, 152, 32), (196, 136, 30), (168, 122, 40)])), peak=(.15, .85)),
         redoak=dict(spring=(146, 140, 78), autumn=dict(russet=(.5, [(146, 62, 28), (124, 48, 26), (104, 52, 30)]), brown=(.3, [(138, 88, 40), (118, 72, 36), (96, 62, 36)]), red=(.2, [(152, 40, 26), (128, 30, 26), (112, 44, 28)])), peak=(.4, 1.), winter_keep=.12),
         serviceberry=dict(spring=(150, 128, 86), autumn=dict(orange=(.6, [(206, 112, 34), (188, 72, 30), (160, 52, 34)]), red=(.4, [(176, 52, 32), (150, 36, 32), (140, 60, 36)])), peak=(.1, .8)),
         dogwood=dict(spring=(132, 152, 70), autumn=dict(purple=(.6, [(142, 44, 46), (120, 36, 48), (106, 52, 52)]), red=(.4, [(170, 56, 40), (148, 42, 42), (126, 64, 44)])), peak=(.05, .8)),
         blueberry=dict(spring=(126, 142, 74), autumn=dict(crimson=(.8, [(168, 36, 30), (146, 26, 32), (120, 28, 36)]), orange=(.2, [(190, 84, 34), (168, 52, 32), (146, 40, 34)])), peak=(.1, .8)),
         sweetfern=dict(spring=(124, 140, 66), autumn=dict(bronze=(1., [(150, 112, 54), (128, 88, 44), (104, 70, 40)])), peak=(.2, .9)),
         woodfern=dict(spring=(112, 150, 58), autumn=dict(straw=(1., [(134, 138, 56), (160, 136, 66), (126, 92, 48)])), peak=(.3, 1.)), bracken=dict(spring=(130, 156, 66), autumn=dict(rust=(1., [(186, 134, 56), (160, 100, 42), (126, 78, 38)])), peak=(.3, 1.)),
         grass=dict(spring=(108, 132, 60), summer=(122, 132, 72), autumn=dict(straw=(1., [(178, 152, 92), (166, 134, 76), (146, 124, 78)])), peak=(.3, 1.), winter=(168, 148, 104)),
         wildflowers=dict(spring=None, autumn=dict(late=(1., None)), peak=(.2, 1.)),
         whitepine=dict(spring=(90, 116, 80)), whitespruce=dict(spring=(92, 118, 88)), hemlock=dict(spring=(88, 114, 56)), juniper=dict(spring=(98, 118, 92), winter=(104, 100, 78)))
EV = {"whitepine", "whitespruce", "hemlock", "juniper"}; out = dict(_readme=dict(space="linear RGB multipliers on the leaf/needle atlas; values above 1 are intended", recolour="cleaner alternative: target_linear * luminance(texel) / luminance(atlas_mean_linear)", autumn="colours = 3 stops; lerp by vertex colour R (0, 0.5, 1). pick a variant per tree instance by `share`",
                                                                 drop="hide a leaf cluster when R < fallen fraction (0 none .. 1 all); drop_range = R range over which the species sheds between early autumn and bare", winter_keep="share of dead brown leaves a tree keeps all winter"))
for d in D.values(): d["autumn"] = {k: (w, cs and [tuple(round(.85 * x + .15 * (.3 * c[0] + .59 * c[1] + .11 * c[2])) for x in c) for c in cs]) for k, (w, cs) in d["autumn"].items()} if d.get("autumn") else {}      # a little less saturated than a single backlit leaf
for sp, d in D.items():
    m = np.array(C[sp]["mean_albedo_linear"]); tint = lambda c: [1., 1., 1.] if c is None else [round(float(x), 3) for x in lin(c) / m]; e = dict(evergreen=sp in EV, drops_leaves=sp not in EV, atlas_mean_linear=m.round(4).tolist(), spring=dict(tint=tint(d["spring"])), summer=dict(tint=tint(d.get("summer"))))
    if sp in EV: e["autumn"] = dict(tint=[1., 1., 1.]); e["winter"] = dict(tint=tint(d.get("winter")) if d.get("winter") else [.86, .9, .88])
    else: e["autumn"] = dict(variants={k: dict(share=w, tints=[tint(c) for c in (cs or [None] * 3)], targets_linear=[lin(c).round(4).tolist() for c in cs] if cs else None) for k, (w, cs) in d["autumn"].items()}, drop_range=list(d["peak"])); e["winter"] = dict(tint=tint(d.get("winter")), hidden=sp not in ("grass",), winter_keep=d.get("winter_keep", 0))
    out[sp] = e
for a, b in (("sapling_maple", "redmaple"), ("sapling_birch", "paperbirch"), ("sapling_hemlock", "hemlock"), ("sapling_pine", "whitepine")): out[a] = dict(same_as=b)
# grass: gentle hand-set tints, because a full recolour turns the tan seed heads pink
for v, t in zip([out["grass"]["autumn"]["variants"]["straw"]], [[[1.5, 1.22, .95], [1.35, 1.02, .75], [1.12, .88, .7]]]): v["tints"] = t; v["targets_linear"] = (np.array(t) * out["grass"]["atlas_mean_linear"]).round(4).tolist()
out["grass"]["winter"]["tint"] = [1.5, 1.2, .95]
json.dump(out, open(OUT / "seasons.json", "w"), indent=1); print("seasons", len(out) - 1)
