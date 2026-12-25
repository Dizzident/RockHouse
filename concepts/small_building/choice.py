"""One page for the owner: the three outsides side by side, each with its name, size and middle price. `python concepts/small_building/choice.py` writes out/small_building/choice.png."""
import sys
from PIL import Image, ImageDraw, ImageFont
import matplotlib.font_manager as fm
import price as PR, shell as SH

W, GAP, PW, PH = 2400, 24, 768, 720
INK, SOFT = "#24282b", "#5f666b"
font = lambda size, bold=False: ImageFont.truetype(fm.findfont(fm.FontProperties(family="DejaVu Sans", weight="bold" if bold else "normal")), size)
ft = lambda v: f"{int(round(v * 12)) // 12} ft {int(round(v * 12)) % 12} in"
money = lambda v: f"${v / 1000:,.0f}k" if v < 999500 else f"${v / 1e6:.2f} million"

page = Image.new("RGB", (W, PH + 330), "white"); D = ImageDraw.Draw(page)
for i, n in enumerate("ABC"):
    x = GAP + i * (PW + GAP); im = Image.open(SH.OUT / f"{n}_outside.png").convert("RGB"); w, h = im.size; cw = round(h * PW / PH); page.paste(im.crop(((w - cw) // 2, 0, (w + cw) // 2, h)).resize((PW, PH), Image.LANCZOS), (x, GAP))
    g = SH.build(n); top = max(p["m"].bounding_box()[5] for p in g.S); wide = (g.X[1] - g.X[0]) + SH.M_
    y = PH + 2 * GAP + 8
    for text, f, c, step in ((f"{n}  {SH.NAMES[n]}", font(46, True), INK, 70), (f"{ft(wide)} x {ft(g.D)}, ridge {ft(top)}", font(32), SOFT, 70), (f"first one  {money(PR.price(n, 'mid', True)['total'])}", font(40), INK, 56), (f"a repeat  {money(PR.price(n, 'mid', False)['total'])}", font(40), INK, 56)):
        assert D.textlength(text, font=f) <= PW, text; D.text((x + 8, y), text, font=f, fill=c); y += step
page.save(SH.OUT / "choice.png"); print(page.size, "written")
