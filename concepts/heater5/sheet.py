"""Contact sheets for round 5: sheet_<id>.png, 2 x 3 (entry, seated, upstairs / ceiling, detail, night) with a caption bar.
Run: python -m concepts.heater5.sheet [ids...]"""
import sys
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
from concepts.heater5.forms5 import VARIANTS

OUT = Path("/games/Projects/RockHouse/out/heater_concepts5"); VIEWS = ["entry", "seated", "upstairs", "ceiling", "detail", "night"]; TW, TH, BAR = 800, 450, 64

def font(sz):
    for f in ["/usr/share/fonts/TTF/DejaVuSans.ttf", "/usr/share/fonts/dejavu/DejaVuSans.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"]:
        if Path(f).exists(): return ImageFont.truetype(f, sz)
    return ImageFont.load_default()

def sheet(vid):
    V = VARIANTS[vid]; im = Image.new("RGB", (3 * TW, 2 * TH + BAR), (24, 24, 26)); d = ImageDraw.Draw(im)
    d.text((16, 8), V["title"], fill=(240, 230, 210), font=font(26)); d.text((16, 38), V["note"][:190], fill=(190, 185, 175), font=font(15))
    for i, v in enumerate(VIEWS):
        p = OUT / f"{V['name']}_{v}.png"
        if not p.exists(): continue
        t = Image.open(p).convert("RGB").resize((TW, TH), Image.LANCZOS); x, y = (i % 3) * TW, BAR + (i // 3) * TH; im.paste(t, (x, y))
        d.rectangle((x + 8, y + 8, x + 18 + 11 * len(v), y + 32), fill=(0, 0, 0)); d.text((x + 13, y + 10), v, fill=(255, 255, 255), font=font(17))
    q = OUT / f"sheet_{vid}.png"; im.save(q); print("SHEET", q)

if __name__ == "__main__":
    for vid in (sys.argv[1:] or list(VARIANTS)): sheet(vid)
