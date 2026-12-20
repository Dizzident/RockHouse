"""python blender/assemble.py  ->  out/RockHouse_walkthrough.mp4 (needs ffmpeg and all frames in out/frames)"""
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent; FR = ROOT / "out" / "frames"; FPS = 24; FONT = "/usr/share/fonts/liberation/LiberationSans-Bold.ttf"
# shot: seconds, [(start, title, line 2)]
SHOTS = {
    "01_approach": (12, [(1, "RockHouse", "Granite, sandstone and stainless steel. Design proposal, not for construction")]),
    "02_front_door": (10, [(.5, "North entry", "Double doors between granite piers")]),
    "03_entry_stairs": (17, [(.5, "Entry", "Two spiral stairs of granite fins on brushed stainless, basement to attic"), (8, "West spiral stair", "Up 14 ft, stepping off onto the gallery tip")]),
    "04_gallery": (16, [(.5, "Gallery and bridge", "Galleries on both sides of the hall, joined by a bridge")]),
    "05_suite": (13, [(4, "Bedroom 4", "421 sq ft, 12 ft ceiling, with ensuite and walk-in closet. One of four suites")]),
    "06_attic": (15, [(.5, "East spiral stair", "22 risers up under the roof, past the crown ring"), (10, "Rec room", "The finished attic, under the sandstone ribs")]),
    "07_down": (12, [(1, "West spiral stair", "Back down two storeys to the entry")]),
    "08_cellar": (18, [(3, "West spiral stair", "Down into the wine room"), (14, "Wine cellar", "The 13 C reserve, racks on three walls")]),
    "09_theater": (15, [(4, "Theater lobby", "Popcorn and arcade, open to the wine room and bar"), (10, "Movie theater", "Basement, seats on three levels")]),
    "10_great_hall": (16, [(1, "Great hall", "24 ft ceiling. Three 9 ft x 22 ft 9 in panels set between stone piers")]),
    "11_interlock": (18, [(.5, "Granite interlock: wall", "Each bar's hooked tail lies in the sandstone bed joint. No sealant"), (5, "Granite interlock: wall", "A loose granite baffle drops into the kerfs of every vertical joint"), (9.5, "Granite interlock: roof", "Bars lap sideways and up the slope, heels seated in the sandstone planks")]),
}


def esc(t): return t.replace("\\", "\\\\").replace(":", "\\:").replace("'", "\u2019").replace("%", "\\%").replace(",", "\\,")


def main():
    cmd = ["ffmpeg", "-y", "-loglevel", "error"]; f = []; total = 0
    for i, (n, (sec, caps)) in enumerate(SHOTS.items()):
        have = len(list((FR / n).glob("[0-9][0-9][0-9][0-9].png")))
        if have != sec * FPS: sys.exit(f"{n}: {have} of {sec * FPS} frames")
        first = min(int(p.stem) for p in (FR / n).glob("[0-9][0-9][0-9][0-9].png")); cmd += ["-framerate", str(FPS), "-start_number", str(first), "-i", str(FR / n / "%04d.png")]; v = f"[{i}:v]"; parts = []
        for k, (t, a, b) in enumerate(caps):
            end = min(t + 5, sec - .3, caps[k + 1][0] - .3 if k + 1 < len(caps) else 99); al = f"if(lt(t\\,{t + .5})\\,(t-{t})/.5\\,if(gt(t\\,{end - .5})\\,({end}-t)/.5\\,1))"
            for s, size, y in ((a, 46, 150), (b, 28, 92)): parts.append(f"drawtext=fontfile={FONT}:text='{esc(s)}':fontsize={size}:fontcolor=white:shadowcolor=black@0.75:shadowx=2:shadowy=2:x=80:y=h-{y}:enable='between(t,{t},{end})':alpha='{al}'")
        if i == 0: parts.append("fade=t=in:d=0.8")
        if i == len(SHOTS) - 1: parts.append(f"fade=t=out:st={sec - 1}:d=1")
        f.append(v + ",".join(parts) + f",format=yuv420p[v{i}]"); total += sec
    f.append("".join(f"[v{i}]" for i in range(len(SHOTS))) + f"concat=n={len(SHOTS)}:v=1[o]"); out = ROOT / "out" / "RockHouse_walkthrough.mp4"
    subprocess.run(cmd + ["-filter_complex", ";".join(f), "-map", "[o]", "-c:v", "libx264", "-crf", "18", "-preset", "slow", "-movflags", "+faststart", str(out)], check=True); print(out, total, "s")


main()
