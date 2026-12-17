"""Build the whole set: uv run python -m rockhouse.drawings.build"""
import shutil
from matplotlib.backends.backend_pdf import PdfPages
from ..model import House, ROOT
from . import arch, details as D


def main():
    h = House(); p = h.p["project"]; out = ROOT / "out"; dx = out / "dxf"; shutil.rmtree(dx, ignore_errors=True); dx.mkdir(parents=True)
    f = D.framing(h, p)
    S = [D.criteria(h, p)] + arch.plans(h, p) + [arch.roof_plan(h, p)] + arch.elevations(h, p) + arch.sections(h, p) + [D.kitchen(h, p), D.stair(h, p), D.windows(h, p), D.schedules(h, p)] + f + [D.steel(h, p), D.ribs(h, p), D.block_types(h, p), D.interlock(h, p), D.edges(h, p), D.services(h, p)]
    idx = [["G-001", "Cover and index"]] + [[s.no, s.title] for s in S]
    S.insert(0, D.cover(h, p, idx, out / "stills" / "exterior_south.png"))
    with PdfPages(out / "RockHouse_drawings.pdf") as pdf:
        for s in S: s.save(pdf, dx)
        pdf.infodict().update(Title="RockHouse drawings, Rev A", Subject="Issued for engineering review, not for construction")
    print(len(S), "sheets")


if __name__ == "__main__": main()
