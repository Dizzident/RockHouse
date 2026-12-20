"""Build the whole set: uv run python -m rockhouse.drawings.build"""
import shutil
import matplotlib
from matplotlib.backends.backend_pdf import PdfPages
matplotlib.rcParams["figure.max_open_warning"] = 0
from ..model import House, ROOT
from . import arch, details as D, stones as K, heater as HD, mep as M


def main():
    h = House(); p = h.p["project"]; out = ROOT / "out"; dx = out / "dxf"; shutil.rmtree(dx, ignore_errors=True); dx.mkdir(parents=True)
    S = ([D.criteria(h, p)] + arch.plans(h, p) + [arch.roof_plan(h, p)] + arch.elevations(h, p) + arch.sections(h, p)
         + [D.kitchen(h, p), D.stairs_sheet(h, p), D.bar_wine(h, p), D.windows(h, p), D.envelope_sheet(h, p), HD.sheet(h, p), D.schedules(h, p)] + D.framing(h, p)
         + [D.steel(h, p), D.ribs(h, p), K.block_types(h, p), K.bars(h, p), K.edges(h, p), K.kitgrid(h, p), K.rib_pier_head(h, p), K.catalogue(h, p)] + M.sheets(h, p))
    idx = [["G-001", "Cover and index"]] + [[s.no, s.title] for s in S]
    S.insert(0, D.cover(h, p, idx))
    with PdfPages(out / "RockHouse_drawings.pdf") as pdf:
        for s in S: s.save(pdf, dx)
        pdf.infodict().update(Title=f"RockHouse drawings, {p.get('version', '')} Rev {p['rev']}", Subject="Issued for engineering review, not for construction")
    print(len(S), "sheets")


if __name__ == "__main__": main()
