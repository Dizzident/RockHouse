"""Comparison sheets for the walkway concept: compare_<view>.png, the four options A-D in a 2 x 2 grid, each labelled, with a caption bar.
Run: uv run python -m concepts.walkway.sheet [views...]"""
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

from concepts.walkway import walk as W

OUT = Path(W.OUT); TW, TH, BAR = 1200, 675, 56
NOTES = {"entry": "Just inside the front door, looking south: is the fire front and centre, with the walkway overhead?",
         "entry_wide": "Same position, wider lens (11 mm): the stairs at the sides.",
         "bridge": "Second floor, bridge's north edge, looking north at the entry, the stairs and the north windows.",
         "gallery": "West gallery near the south end, looking north along the leg.",
         "basement": "Basement, middle of the north half, looking south toward the pier ring / round room.",
         "basement_stairs": "Basement, looking north-west at the west stair's landing."}


def font(sz):
    for f in ["/usr/share/fonts/TTF/DejaVuSans.ttf", "/usr/share/fonts/dejavu/DejaVuSans.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"]:
        if Path(f).exists(): return ImageFont.truetype(f, sz)
    return ImageFont.load_default()


def sheet(view):
    im = Image.new("RGB", (2 * TW, 2 * TH + BAR), (24, 24, 26)); d = ImageDraw.Draw(im)
    d.text((16, 6), f"Walkway concept: {view}", fill=(240, 230, 210), font=font(24)); d.text((16, 34), NOTES[view], fill=(190, 185, 175), font=font(15))
    for i, (o, name) in enumerate(W.OPTIONS.items()):
        p = OUT / f"{o}_{view}.png"
        if not p.exists(): continue
        x, y = (i % 2) * TW, BAR + (i // 2) * TH; im.paste(Image.open(p).convert("RGB").resize((TW, TH), Image.LANCZOS), (x, y))
        lab = f"{o}  {name}"; d.rectangle((x + 10, y + 10, x + 24 + 11 * len(lab), y + 42), fill=(0, 0, 0)); d.text((x + 17, y + 13), lab, fill=(255, 255, 255), font=font(20))
    q = OUT / f"compare_{view}.png"; im.save(q); print("SHEET", q)


if __name__ == "__main__":
    for v in (sys.argv[1:] or list(W.CAMERAS)): sheet(v)
