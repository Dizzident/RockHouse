"""Building services geometry (owner, 2026-12-19): the plant room, the chases, the trunk runs, the sleeves set in the stone as it is laid, the
visible terminals and the site services. Pure numbers and simple boxes, like rockhouse.heater: the scene, the drawings, the audit (j) and the
calcs (rockhouse.calcs.mep) read this one layout. Feet; x east, y north, z up; z 0 = finished main floor.

Rules (owner): services never cut into the stone and never cover bare stone; they are replaceable from inside (chases in the laundry, the baths and
the pantry, the floor service zones under the joists, the drywall rooms' 2 1/2 in service layer); the bare-stone rooms get floor slots only; the
heater's stack stays the only roof penetration. Every crossing of a stone wall is a sleeve stone (SLEEVES) set in its course when it is laid, the
only services in stone. In the plant room nothing is fixed to the stone: equipment stands on the floor, panels and manifolds on free-standing frames.
E-W runs under the floors cross the N-S frame beams through designed web openings (reinforced; listed by the audit)."""
import math

B = -14.0                                                                             # basement floor
ZONE = dict(main=(-1.9, -0.95), second=(12.1, 13.05), attic=(26.1, 27.05), attic_hall=(24.1, 27.05))   # free depth: over the ceiling board, under the joists
Z1, Z2, Z3 = -1.45, 12.575, 26.575                                                    # run centre lines in the main, second and attic floor zones
ZD, ZP, ZX = -2.55, -3.25, -4.0                                                       # plant room: supply ducts, pipes, outdoor air (under the beams, 1.97 ft)

# ---------------------------------------------------------------- vertical chases (drywall, an access panel each storey): plan box, storeys (z0, z1)
CHASES = {
    # Nothing in front of a window (owner, 2026-12-20): CW and CE stood in front of W21 / W22 and their mirror. They now stand on the solid stone between
    # two windows, on the frame lines x 18 and 94, the pipes kept west (east) of the frame's beams. On the second floor the rib haunch springs from the
    # wall there, so the chase stands in front of its casing (CW2, CE), 2.7 ft off the wall face, where the soffit is over the ceiling and the
    # attic floor zone above is clear of the stone; on the main floor (CW) it runs back to the wall.
    "CW": dict(box=(16.6, 44.3, 18.2, 49.6), z=[(0.0, 12.0)], rooms="study / laundry (between W19 and W21)",
               holds="4 in stack W, DOAS supply riser (8 in) to the west attic, radiant supply/return to the second floor and attic, conduits"),
    "CW2": dict(box=(16.6, 44.3, 18.2, 47.1), z=[(14.0, 26.0)], rooms="bedroom 2 (against the ensuite wall, in front of the rib casing between W20 and W22)",
                holds="stack W, the DOAS riser and the radiant risers on up to the west attic"),
    "CE": dict(box=(93.8, 44.3, 95.4, 47.1), z=[(14.0, 26.0)], rooms="bedroom 3 (against the ensuite wall, in front of the rib casing)", holds="4 in stack E from the attic bath, DOAS and radiant risers to the east attic and the rec room"),
    "CP": dict(box=(99.5, 42.4, 101.1, 45.0), z=[(0.0, 12.0)], rooms="pantry (west wall, at the north end of the shelving; clear of W31)", holds="the east drop: 4 in stack E, DOAS supply (10 in), radiant mains east, conduits to panel E"),
}
def off_chase(x, y, z, m=.35):
    """A ceiling light (blender/build_scene.py lighting(), rockhouse.audit predicted_lights) that would fall in a chase moves out past its nearest side."""
    for c in CHASES.values():
        x0, y0, x1, y1 = c["box"]
        if any(z0 < z <= z1 + .1 for z0, z1 in c["z"]) and x0 - m < x < x1 + m and y0 - m < y < y1 + m:
            x, y = min([(x0 - m, y), (x1 + m, y), (x, y0 - m), (x, y1 + m)], key=lambda p: abs(p[0] - x) + abs(p[1] - y))
    return x, y


# ---------------------------------------------------------------- plant room 0E1 (x 76-112, y 0-50): equipment and the side its working space is on
PLANT = [
    dict(id="HP-1", name="Ground-source heat pump, module 1 (water to water)", box=(79.0, 3.0, B, 81.7, 6.0, B + 4.3), svc="N"),
    dict(id="HP-2", name="Ground-source heat pump, module 2 (water to water)", box=(83.0, 3.0, B, 85.7, 6.0, B + 4.3), svc="N"),
    dict(id="BT", name="Heating / cooling buffer tank, 500 L, with a 10 kW element that runs only when a heat pump module is out", cyl=(89.5, 4.6, 1.5), z=(B, B + 6.5), svc="N"),
    dict(id="DHW-1", name="Hot water storage, 400 L", cyl=(93.6, 4.4, 1.2), z=(B, B + 6.0), svc="N"),
    dict(id="DHW-2", name="Hot water storage, 400 L", cyl=(96.6, 4.4, 1.2), z=(B, B + 6.0), svc="N"),
    dict(id="HP-W", name="Hot water heat pump (water to water, 8 kW)", box=(99.0, 3.2, B, 101.3, 5.6, B + 3.5), svc="N"),
    dict(id="GLH", name="Ground loop header and loop pumps (frame)", box=(108.5, 5.0, B, 109.5, 11.5, B + 6.5), svc="W"),
    dict(id="DOAS", name="Dedicated outdoor-air unit: ERV, chilled-water coil, DX dehumidifying stage, reheat, evaporative humidifier", box=(79.0, 12.0, B, 86.0, 16.0, B + 5.0), svc="N"),
    dict(id="HYD", name="Radiant distribution: mixing, zone pumps, basement manifolds (frame)", box=(89.0, 13.0, B, 99.0, 14.0, B + 6.5), svc="S"),
    dict(id="CIS-1", name="Water cistern, 2000 L", cyl=(80.6, 31.0, 2.25), z=(B, B + 6.5), svc="N"),
    dict(id="CIS-2", name="Water cistern, 2000 L", cyl=(86.0, 31.0, 2.25), z=(B, B + 6.5), svc="N"),
    dict(id="PT", name="Pressure tank and booster pump", cyl=(90.2, 30.0, 1.0), z=(B, B + 5.0), svc="N"),
    dict(id="WT", name="Water treatment: sediment, softener, UV (frame)", box=(92.0, 29.0, B, 99.0, 30.5, B + 6.0), svc="N"),
    dict(id="EJ", name="Above-floor sewage ejector (plant room drains, condensate)", box=(101.0, 30.0, B, 103.5, 32.0, B + 2.5), svc="N"),
    dict(id="ESW", name="Plant sub-panel and controls frame: the basement's own circuits only (the service and the main panel stand outdoors, SITE service, 2026-12-22)", box=(80.0, 45.5, B, 88.0, 46.5, B + 7.0), svc="S", clear=3.3),
    dict(id="CU-W", name="Wine cooling: three-circuit condensing unit for the cellar units WC-1, WC-2 and WC-3 (1.2, 1.2 and 0.6 kW at 13 C)", box=(98.0, 44.5, B, 101.0, 47.0, B + 3.0), svc="S"),   # its working space on the main aisle, beside ESW (2026-12-20)
    dict(id="CU", name="Walk-in condensing units, freezer and cooler: water-cooled, rejecting to the ground loop (frame)", box=(108.5, 26.0, B, 110.9, 31.0, B + 4.0), svc="W"),   # under the boxes
    dict(id="MAU", name="Kitchen make-up air unit: filter, fan, glycol coil off the buffer tank; runs with the hood and the hood only with it (2026-12-23)", box=(108.4, 15.0, B, 110.9, 22.0, B + 3.6), svc="W"),
]
# ---------------------------------------------------------------- wine cooling (owner 2026-12-20): the lounge is open to the stair wells, so the room stays at the house's
# 22-24 C and the wine lives in glass-fronted vaults, insulated enclosures (the north wall's between the stairs, the west wall's north of D21, the lobby's
# south of it) at 13 C and 60-70% RH; the reserve cellar 0W3 is a closed room at the same. Each has a ducted split cellar unit (evaporator, fans,
# humidifier on the cold water, its own controls) in the main-floor zone over it, supply and return dropping through the ceiling into the vault's head
# plenum or the cellar; the condensing unit CU-W stands in the plant room, its line sets in the floor zone (R-W) and through SL-10 and SL-11. Their heat
# goes to the plant room, not the rooms. H walkway (2026-12-20): the vaults moved with the lounge; WC-1 over the north wall's, WC-3 over the west wall's.
CELLAR = dict(t=13.0, rh=(.60, .70), units={
    "WC-1": dict(box=(54.0, 47.6, -1.85, 58.0, 49.6, -1.0), serves="Lounge vaults (0H4): the north wall's, between the stairs", kw=1.2),
    "WC-3": dict(box=(38.2, 34.8, -1.85, 40.4, 36.4, -1.0), serves="Lounge vaults (0H4): the west wall's, north of D21 (compact unit beside the west well)", kw=.6),
    "WC-2": dict(box=(27.5, 47.6, -1.85, 31.5, 49.6, -1.0), serves="Wine cellar 0W3, the reserve: the whole room", kw=1.2)})
# the route the heavy plant comes in by (2026-12-20): the areaway (model.House.areaway), D22, then level floor to every unit. (x0, y0, x1, y1) clear
# floor bands, nothing standing in them below 7 ft; the narrowest is ROUTE_W. D14 joins the lounge to the mid aisle (H walkway, 2026-12-20: D14 in the
# lounge's south-east corner, past the bar, 3 ft and more from the east stair's glass).
ROUTE = {"door aisle": (104.0, 34.0, 112.0, 40.0), "main aisle": (76.0, 33.5, 104.0, 41.5), "spine": (104.0, 7.0, 108.0, 40.0), "south aisle": (79.0, 7.0, 104.0, 11.0),
         "mid aisle": (79.0, 19.0, 104.0, 23.0), "D14 landing": (76.0, 22.5, 80.0, 28.7),
         "frame bay": (76.0, 41.5, 80.0, 48.0)}                                 # the old D14 landing, kept: the electrical frame's working space opens onto it
ROUTE_W = 4.0
PANELS = [dict(id="W", name="Panel W (west wing)", box=(18.5, 27.5, 3.0, 18.7, 29.1, 6.5), room="1W7", level="main"),   # on partitions, never on stone
          dict(id="E", name="Panel E (east wing)", box=(101.3, 44.8, 3.0, 102.9, 45.0, 6.5), room="1E4", level="main")]       # on the pantry's jog wall, beside CP
# ---------------------------------------------------------------- sleeve stones: the only services in stone (box through the wall), what they carry
SLEEVES = [
    dict(id="SL-1", wall="E gable", box=(111.9, 7.4, -7.5, 115.6, 8.6, -6.3), holds="ground loop supply and return (2 x 3 in), below frost"),
    dict(id="SL-2", wall="E gable", box=(111.9, 19.4, -6.6, 115.6, 21.0, -5.4), holds="underground feeders from the outdoor service cabinet (conduits, sealed watertight)"),
    dict(id="SL-3", wall="E gable", box=(111.9, 12.35, -2.15, 115.6, 13.65, -0.95), holds="DOAS exhaust (12 in) to its snorkel, under the hood's outlet (intake and exhaust changed places, 2026-12-23)"),
    dict(id="SL-4", wall="E gable", box=(111.9, 22.55, -2.15, 115.6, 23.85, -0.95), holds="DOAS outdoor-air intake (12 in) to the intake snorkel, 10 ft from the exhaust and from the hood's outlet"),
    dict(id="SL-5", wall="E gable", box=(111.9, 16.35, -1.85, 115.6, 16.95, -1.35), holds="propane to the range (sleeved, vented)"),
    dict(id="SL-6", wall="E gable", box=(111.9, 12.35, 10.25, 115.6, 13.65, 11.35), holds="range hood exhaust (12 in), back-draft damper; make-up air by the MAU (SL-14)"),
    dict(id="SL-7", wall="N wall", box=(97.9, 49.9, -3.6, 99.1, 53.6, -2.4), holds="building sewer (4 in) to the septic tank, insulated, below frost"),
    dict(id="SL-8", wall="N wall", box=(76.6, 49.9, -7.1, 77.4, 53.6, -6.3), holds="water line from the well (1 1/4 in), below frost"),
    dict(id="SL-9", wall="N wall", box=(99.6, 49.9, -3.6, 100.4, 53.6, -2.8), holds="main vent (3 in), buried to the vent pillar"),
    # H walkway (2026-12-20): the spirals' wells now stand where the trunks crossed the hall (y 44-47.4). The trunks cross between the wells and the
    # heater's basin instead (main-floor zone, y 32-34.5), and the sleeves moved with them
    dict(id="SL-10", wall="E cross wall", box=(73.9, 29.9, -1.9, 76.1, 34.8, -1.0), holds="hall and west trunks: DOAS, radiant mains, drain W, the cellar line sets; the bar's water and circuits"),
    dict(id="SL-11", wall="W cross wall", box=(35.9, 31.9, -1.9, 38.1, 34.8, -1.0), holds="west wing trunks: DOAS, radiant mains, drain W, the cellar line set"),
    dict(id="SL-12", wall="E cross wall", box=(73.9, 32.9, 26.15, 76.1, 34.3, 26.95), holds="rec room DOAS supply, from chase CE (south of the east well)"),
    dict(id="SL-13", wall="E cross wall", box=(73.9, 16.3, -3.0, 76.1, 17.7, -2.1), holds="hall supply duct (12 x 7 in) into the basement storage, under its beams"),
    dict(id="SL-14", wall="E gable", box=(111.9, 25.3, -2.25, 115.6, 26.7, -0.85), holds="kitchen make-up air intake (14 in) from the intake snorkel"),
    dict(id="SL-15", wall="E gable", box=(111.9, 19.5, -2.2, 115.6, 20.7, -1.0), holds="the heater's outdoor combustion air (8 in, insulated) from the intake snorkel"),
    dict(id="SL-16", wall="E cross wall", box=(73.9, 5.6, -5.8, 76.1, 6.8, -4.6), holds="the heater's combustion air into the basement storage"),
    dict(id="SL-17", wall="round room's north arch, threshold", box=(55.3, 28.2, -14.7, 56.7, 30.6, -13.99), holds="the heater's combustion air: a 14 x 5 in slot in the top of the threshold under the arch, which carries no wall, lidded"),
    dict(id="SL-18", wall="E gable", box=(111.9, 3.6, -2.15, 115.6, 4.4, -1.35), holds="radon exhaust (6 in) to its own snorkel, 16 ft from the intakes"),
]
# ---------------------------------------------------------------- trunk runs: size in inches (round) or (w, h) rectangular; level centre lines (drains fall in the zone)
RUNS = [
    # H walkway (2026-12-20): the hall trunks keep their lines in the wings (y 44-47.3) and jog south just inside each cross wall to cross the hall
    # between the spirals' wells and the heater's basin (y 32-34.5, the wells' ring curbs 5.96 ft round): in the same order, so no two cross
    dict(id="D-S", kind="duct", size=(16, 7), pts=[(82.5, 16.0, B + 5.0), (82.5, 16.0, ZD), (82.5, 46.0, ZD), (82.5, 46.0, Z1), (79.0, 46.0, Z1), (79.0, 33.15, Z1), (33.0, 33.15, Z1),
                                                   (33.0, 46.0, Z1), (17.2, 46.0, Z1)], what="DOAS supply west: entry slots, west wing, CW"),
    dict(id="D-CW", kind="duct", size=8, pts=[(17.2, 46.0, Z1), (17.2, 46.0, Z3)], what="riser in CW and CW2: second floor and west attic"),
    dict(id="D-H", kind="duct", size=(12, 7), pts=[(82.5, 17.0, ZD), (70.8, 17.0, ZD), (70.8, 2.0, ZD), (70.8, 2.0, Z1), (52.2, 2.0, Z1)], what="hall: through the storage to the south slot and the hall fan-coil"),
    dict(id="D-E", kind="duct", size=10, pts=[(84.5, 16.0, B + 5.0), (84.5, 16.0, ZD), (84.5, 26.7, ZD), (100.55, 26.7, ZD), (100.55, 43.0, ZD), (100.55, 43.0, Z2), (94.9, 43.0, Z2), (94.9, 44.9, Z2), (94.9, 44.9, Z3)],
         what="DOAS supply east: up CP, the second floor east, CE to the attic"),
    dict(id="D-R", kind="duct", size=(12, 7), pts=[(94.9, 44.9, Z3), (94.9, 44.0, Z3), (77.5, 44.0, Z3), (77.5, 33.6, Z3), (60.5, 33.6, Z3), (60.5, 6.0, Z3), (42.0, 6.0, Z3)],
         what="rec room: south floor slot (through SL-12, south of the east spiral's well, then between the wells and the heater)"),
    dict(id="D-R2", kind="duct", size=(12, 7), pts=[(60.5, 33.6, Z3), (60.5, 44.0, Z3), (52.0, 44.0, Z3)], what="rec room: north floor slot (between the two wells)"),
    dict(id="D-I", kind="duct", size=12, pts=[(85.5, 13.0, B + 5.0), (85.5, 13.0, ZX), (111.0, 13.0, ZX), (111.0, 13.0, -1.55), (115.6, 13.0, -1.55)], what="DOAS exhaust to its snorkel"),
    dict(id="D-X", kind="duct", size=12, pts=[(80.0, 15.5, B + 5.0), (80.0, 15.5, ZX), (80.0, 23.2, ZX), (111.0, 23.2, ZX), (111.0, 23.2, -1.55), (115.6, 23.2, -1.55)], what="DOAS outdoor air from the intake snorkel"),
    dict(id="D-K", kind="duct", size=12, pts=[(110.8, 13.0, 8.6), (110.8, 13.0, 10.8), (115.6, 13.0, 10.8)], what="range hood exhaust (in the hood's chimney cover)"),
    dict(id="H-M", kind="pipe", size=3, pts=[(95.0, 14.0, B + 6.5), (95.0, 14.0, ZP), (95.0, 45.0, ZP), (95.0, 45.0, -1.2), (80.0, 45.0, -1.2), (80.0, 32.2, -1.2), (31.9, 32.2, -1.2),
                                             (31.9, 44.6, -1.2), (16.95, 44.6, -1.2), (16.95, 44.6, Z3)], what="radiant mains west: hall, west wing, CW"),
    dict(id="H-E", kind="pipe", size=2, pts=[(97.0, 14.0, B + 6.5), (97.0, 14.0, ZP), (97.0, 25.85, ZP), (99.8, 25.85, ZP), (99.8, 43.75, ZP), (99.8, 43.75, Z2)], what="radiant mains east (CP)"),
    dict(id="G-L", kind="pipe", size=3, pts=[(115.6, 8.0, -6.9), (109.0, 8.0, -6.9)], what="ground loop to the header"),
    dict(id="S-W", kind="drain", size=4, pts=[(16.85, 46.85, Z3), (16.85, 46.85, -1.7), (16.85, 47.0, -1.7), (34.0, 47.0, -1.7), (34.0, 34.35, -1.7), (77.8, 34.35, -1.7), (77.8, 47.0, -1.7),
                                              (98.5, 47.0, -1.7), (98.5, 47.0, -3.0), (98.5, 53.6, -3.0)], what="stack W and the building drain to the sewer"),
    dict(id="S-AW", kind="drain", size=2, pts=[(22.0, 49.04, Z3), (22.0, 46.85, Z3), (16.85, 46.85, Z3)], what="west attic bath: the shower's linear drain (trap under it) to the head of stack W"),
    dict(id="S-AE", kind="drain", size=2, pts=[(88.9, 49.04, Z3), (88.9, 46.85, Z3), (95.15, 46.85, Z3)], what="east attic bath: the shower's linear drain to the head of stack E"),
    dict(id="V-AW", kind="vent", size=1.5, pts=[(22.0, 49.04, Z3), (22.0, 49.59, Z3), (22.0, 49.59, 34.5)], what="vent of stack W up the west attic shower's wet wall to its air admittance valve, behind the removable top tile panel of the back lining"),
    dict(id="V-AE", kind="vent", size=1.5, pts=[(88.9, 49.04, Z3), (88.9, 49.59, Z3), (88.9, 49.59, 34.5)], what="vent of stack E up the east attic shower's wet wall to its air admittance valve"),
    dict(id="S-L", kind="drain", size=2, pts=[(21.75, 31.4, 1.0), (21.75, 31.4, -1.7), (16.3, 31.4, -1.7), (16.3, 47.0, -1.7), (16.85, 47.0, -1.7)],
         what="study / laundry: the washer's standpipe and the deep basin (in the joinery's basin bay) to the building drain at the foot of stack W"),
    dict(id="S-W1", kind="drain", size=3, pts=[(34.0, 7.0, Z2), (34.0, 46.85, Z2), (16.85, 46.85, Z2)], what="primary ensuite to CW in the second-floor zone, 1%"),
    dict(id="S-E", kind="drain", size=4, pts=[(95.15, 46.85, Z3), (95.15, 46.85, Z2), (99.75, 46.85, Z2), (99.75, 44.4, Z2), (99.75, 44.4, -2.6), (99.0, 44.4, -2.6), (99.0, 47.4, -2.6), (99.0, 47.4, -3.0), (98.5, 47.4, -3.0)], what="stack E: CE, the second-floor zone, down CP to the building drain"),
    dict(id="S-E1", kind="drain", size=3, pts=[(79.0, 7.0, Z2), (88.9, 7.0, Z2), (88.9, 27.2, Z2)], what="ensuite (bedroom 4) to stack E, 1%"),
    dict(id="S-K", kind="drain", size=3, pts=[(98.5, 1.3, 2.0), (98.5, 1.3, -1.7), (98.5, 47.0, -1.7)], what="kitchen sink and dishwashers, straight down"),
    dict(id="S-KI", kind="drain", size=2, pts=[(103.7, 13.4, 2.0), (103.7, 13.4, 1.5), (102.2, 13.4, 1.5), (102.2, 13.4, -1.7), (98.5, 13.4, -1.7)], what="island sink and dishwasher (drops west of the floor beam at x 103)"),
    dict(id="V-M", kind="vent", size=3, pts=[(98.5, 47.0, -1.7), (100.0, 47.0, -1.7), (100.0, 47.0, -3.2), (100.0, 53.6, -3.2)], what="main vent to the vent pillar (alternative solution)"),
    dict(id="W-M", kind="water", size=1.25, pts=[(77.0, 53.6, -6.7), (77.0, 49.2, -6.7), (77.0, 49.2, -4.6), (77.0, 31.0, -4.6), (80.6, 31.0, -4.6), (80.6, 31.0, B + 6.5)], what="well water to the cisterns"),
    dict(id="E-S", kind="conduit", size=4, pts=[(115.6, 20.2, -6.0), (100.0, 20.2, -6.0), (100.0, 44.0, -6.0), (86.6, 44.0, -6.0), (86.6, 44.0, -7.0)], what="feeders to panels W and E and to the plant sub-panel, wet-rated"),
    # walk-in cooler and freezer (2026-12-20): line sets from the unit coolers in the boxes through the box wall into the east gable's service layer, down
    # to the main-floor zone and to the condensing units below; trapped, heated drains (the freezer's) to the ejector; condenser water off the loop header
    dict(id="R-F", kind="pipe", size=1.5, pts=[(110.6, 37.5, 7.7), (111.89, 37.5, 7.7), (111.89, 37.5, -1.45), (111.89, 30.0, -1.45), (110.3, 30.0, -1.45), (110.3, 30.0, B + 4.0)], what="freezer line set (insulated suction, liquid) to CU"),
    dict(id="R-C", kind="pipe", size=1.5, pts=[(110.6, 27.5, 7.7), (111.89, 27.5, 7.7), (111.89, 27.5, -1.45), (109.3, 27.5, -1.45), (109.3, 27.5, B + 4.0)], what="cooler line set to CU"),
    dict(id="C-F", kind="drain", size=1.5, pts=[(110.6, 39.0, 7.4), (111.89, 39.0, 7.4), (111.89, 39.0, -1.7), (102.0, 39.0, -1.7), (102.0, 31.4, -1.7), (102.0, 31.4, B + 2.5)], what="freezer defrost drain, heat-traced, trapped, air gap at the ejector"),
    dict(id="C-C", kind="drain", size=1.5, pts=[(110.6, 29.5, 7.4), (111.89, 29.5, 7.4), (111.89, 29.5, -1.7), (102.5, 29.5, -1.7), (102.5, 30.6, -1.7), (102.5, 30.6, B + 2.5)], what="cooler condensate drain, trapped, air gap at the ejector"),
    dict(id="G-CU", kind="pipe", size=1.5, pts=[(109.0, 11.0, B + 6.5), (109.0, 11.0, ZP), (109.0, 27.0, ZP), (109.0, 27.0, B + 4.0)], what="condenser water to the walk-in units, off the ground-loop header"),
    dict(id="E-L", kind="conduit", size=1.0, pts=[(18.6, 28.3, 3.0), (18.6, 28.3, -1.1), (18.6, 31.4, -1.1), (18.6, 31.4, 1.0)],
         what="washer, heat-pump dryer and basin-bay circuits from panel W, up into the joinery's washer bay"),
    dict(id="P-R", kind="gas", size=0.75, pts=[(115.6, 16.65, -1.6), (110.8, 16.65, -1.6), (110.8, 15.0, -1.6), (110.8, 15.0, 0.0)], what="propane to the range"),
    # 2026-12-23: make-up air for the hood, the heater's own outdoor air, radon suction
    dict(id="D-MI", kind="duct", size=14, pts=[(115.6, 26.0, -1.62), (111.0, 26.0, -1.62), (111.0, 26.0, -5.6), (111.0, 21.4, -5.6), (110.0, 21.4, -5.6), (110.0, 21.4, B + 3.6)], what="outdoor air to the kitchen make-up air unit"),
    dict(id="D-MS", kind="duct", size=(14, 8), pts=[(110.0, 17.4, B + 3.6), (110.0, 17.4, .3)], what="tempered make-up air up into the plinth of the base cabinets, out by their toe-kick grilles"),
    dict(id="D-MS2", kind="duct", size=(14, 8), pts=[(110.0, 17.4, -5.1), (110.0, 7.5, -5.1), (110.0, 7.5, .3)], what="tempered make-up air to the base cabinets on the range's other side"),
    dict(id="H-K", kind="pipe", size=1.25, pts=[(98.6, 14.0, B + 6.5), (98.6, 14.0, ZP), (98.6, 19.3, ZP), (108.6, 19.3, ZP), (108.6, 19.3, B + 3.6)], what="glycol to the make-up air unit's coil"),
    dict(id="A-F", kind="duct", size=10, serves="heater", pts=[(115.6, 20.1, -1.6), (111.2, 20.1, -1.6), (111.2, 20.1, -5.2), (111.2, 6.2, -5.2), (69.2, 6.2, -5.2), (69.2, 22.0, -5.2), (69.2, 22.0, B)],
         what="the heater's outdoor combustion air, 8 in in 1 in of insulation: plant room and storage room, down to the floor; tight motorized damper just inside the gable, with a hand lever; switch and light by the heater"),
    dict(id="A-FC", kind="duct", size=(14, 5), serves="heater", pts=[(69.2, 22.0, B), (69.2, 22.0, -14.4), (69.2, 31.5, -14.4), (56.0, 31.5, -14.4), (56.0, 23.0, -14.4)],
         what="the same air in a lidded channel in the 12 in basement floor (2 in stone lids, 4 in of stone left under it), under the north arch into the table's pedestal"),
    dict(id="V-RN", kind="vent", size=6, stand=True, pts=[(110.9, 4.0, B), (110.9, 4.0, -1.75), (115.6, 4.0, -1.75)], what="radon suction from the gravel under the floor's membrane, its fan in the plant room, to its own snorkel"),
    # the lounge's wine walls and bar (owner 2026-12-20; H walkway, 2026-12-20)
    dict(id="R-W", kind="pipe", size=1.5, pts=[(99.5, 45.75, B + 3.0), (99.5, 45.75, -2.5), (99.5, 47.3, -2.5), (99.5, 47.3, -1.4), (77.2, 47.3, -1.4), (77.2, 34.35, -1.4), (34.6, 34.35, -1.4),
                                               (34.6, 47.3, -1.4), (29.5, 47.3, -1.4), (29.5, 47.8, -1.4)], what="refrigerant line sets from CU-W to the cellar units (through SL-10 and SL-11, over the drain)"),
    dict(id="R-W1", kind="pipe", size=1.5, pts=[(56.0, 34.35, -1.4), (56.0, 47.6, -1.4)], what="refrigerant branch to WC-1, between the wells, over the north wine wall"),
    dict(id="R-W3", kind="pipe", size=1.5, pts=[(39.0, 34.35, -1.4), (39.0, 34.8, -1.4)], what="refrigerant branch to WC-3, over the west wine wall"),
    dict(id="D-WC1", kind="duct", size=6, pts=[(55.0, 48.8, -1.85), (55.0, 48.8, -2.3)], what="WC-1 supply into the vault head"),
    dict(id="D-WC1R", kind="duct", size=6, pts=[(57.0, 48.8, -1.85), (57.0, 48.8, -2.3)], what="WC-1 return from the vault head"),
    dict(id="D-WC3", kind="duct", size=6, pts=[(39.1, 35.25, -1.85), (39.1, 35.25, -2.3)], what="WC-3 supply into the west vault's head"),
    dict(id="D-WC3R", kind="duct", size=6, pts=[(39.85, 35.95, -1.85), (39.85, 35.95, -2.3)], what="WC-3 return from the west vault's head"),
    dict(id="D-WC2", kind="duct", size=6, pts=[(28.5, 48.0, -1.85), (28.5, 48.0, -2.1)], what="WC-2 supply grille, the reserve cellar's ceiling"),
    dict(id="D-WC2R", kind="duct", size=6, pts=[(30.5, 48.0, -1.85), (30.5, 48.0, -2.1)], what="WC-2 return grille"),
    # the bar stands on the east cross wall (H walkway, 2026-12-20): its services come through SL-10 and drop through the lounge ceiling into the back
    # bar, which meets the ceiling and stands in front of the bare stone (the runs never touch it)
    dict(id="S-B", kind="drain", size=1.25, pts=[(72.6, 34.35, B + 1.0), (72.6, 34.35, -1.7)],
         what="bar sink: drain pump under the back bar, its discharge up inside the back bar to the building drain (S-W) overhead"),
    dict(id="W-B", kind="water", size=1.0, pts=[(96.0, 29.75, B + 6.0), (96.0, 29.75, -1.45), (96.0, 30.2, -1.45), (72.6, 30.2, -1.45), (72.6, 30.2, B + 2.0)],
         what="hot and cold water to the bar sink and the ice maker, from the treatment frame (through SL-10, down inside the back bar)"),
    dict(id="E-B", kind="conduit", size=1.25, pts=[(90.0, 46.3, B + 7.0), (90.0, 46.3, -3.6), (90.0, 30.6, -3.6), (76.8, 30.6, -3.6), (76.8, 30.6, -1.1), (72.9, 30.6, -1.1), (72.9, 30.6, B + 1.5)],
         what="bar and lounge circuits from panel W (under the plant room's beams, then through SL-10): refrigerators, ice maker, sink pump, back bar and vault lighting, arcade"),
]
# ---------------------------------------------------------------- concealed fan-coils: candidate places by load zone; the calcs say which are fitted
FANCOIL_SPOTS = {
    "hall": dict(box=(44.0, 1.0, -1.85, 52.0, 3.5, -1.0), grille=None, where="main-floor zone under the big window, into the south floor slot"),
    "1E1": dict(box=(104.0, 1.0, -2.95, 108.0, 4.0, -2.1), grille=(104.0, 2.3, -0.06, 108.0, 2.65, -0.01), where="plant-room ceiling under the kitchen, toe-kick floor slot"),
    "1E4": dict(box=(103.2, 45.4, -2.95, 106.8, 48.4, -2.1), grille=(103.2, 46.9, -0.06, 106.8, 47.25, -0.01), where="plant-room ceiling under the pantry, floor slot at the toe-kick of the north cabinet (2026-12-23: the stack draws the cold in low)"),
    "1W4": dict(box=(3.0, 44.0, -1.85, 7.0, 47.0, -1.0), grille=(3.0, 48.6, -0.06, 7.0, 49.0, -0.01), where="main-floor zone under the mudroom, floor slot at its north wall (2026-12-23)"),
    "0W1": dict(box=(27.0, 2.0, -1.85, 33.0, 6.0, -1.0), grille=(27.0, 1.0, -2.06, 33.0, 1.4, -2.0), where="main-floor zone over the theater's back, slot in its ceiling"),
    "0H1": dict(box=(39.0, 11.0, -1.85, 44.5, 14.7, -1.0), grille=(44.1, 11.0, -2.06, 44.5, 14.7, -2.0), where="main-floor zone under the hall, ceiling slot in the lobby, west of the heater's round wall and 1 ft clear of its ring beam (2026-12-20: 1 ft west, the pit grew)"),
    "0H4": dict(box=(39.0, 25.6, -1.85, 42.5, 29.0, -1.0), grille=(39.0, 29.0, -2.06, 42.5, 29.4, -2.0), where="main-floor zone over the wine room's south end, ceiling slot (2026-12-20: the round room took some of its floor)"),
    "1W6": dict(box=(12.6, 44.0, 12.1, 16.4, 48.0, 12.95), grille=(12.6, 43.4, 11.94, 16.4, 43.8, 12.0), where="second-floor zone over the laundry, ceiling slot"),
    "2E11": dict(box=(88.0, 20.5, 26.1, 93.0, 24.5, 26.95), grille=(93.8, 21.0, 24.2, 93.84, 24.0, 25.0), where="over the walk-in closet's ceiling, high slot in the partition"),
    "2W11": dict(box=(19.0, 20.5, 26.1, 24.0, 24.5, 26.95), grille=(18.16, 21.0, 24.2, 18.2, 24.0, 25.0), where="over the walk-in closet's ceiling, high slot in the partition"),
    "2E21": dict(box=(88.0, 30.5, 26.1, 93.0, 34.5, 26.95), grille=(93.8, 31.0, 24.2, 93.84, 34.0, 25.0), where="over the walk-in closet's ceiling, high slot in the partition"),
    "2W21": dict(box=(19.0, 30.5, 26.1, 24.0, 34.5, 26.95), grille=(18.16, 31.0, 24.2, 18.2, 34.0, 25.0), where="over the walk-in closet's ceiling, high slot in the partition"),
    "0E1": dict(box=(100.0, 20.0, -4.6, 103.0, 22.0, -2.6), grille=None, where="hydronic unit heater hung from the frame in the plant room"),
}
# floor slot diffusers (brushed stainless, flush) in the bare-stone rooms: (x0, y0, x1, y1, z of the floor top)
SPANS = [(40.5, 48.4), (51.6, 60.4), (63.6, 72.0)]                                    # clear of the frames (x 50, 62) and their ribs
SLOTS = [(a, 1.0, b, 1.6, 0.0) for a, b in SPANS] + [(a, 48.2, b, 48.8, 0.0) for a, b in SPANS if b < 51 or a > 61] + [(a, 1.6, b, 2.2, 28.0) for a, b in SPANS] + [(a, 48.0, b, 48.6, 28.0) for a, b in SPANS]

# ---------------------------------------------------------------- site (ft)
SITE = dict(
    well=dict(c=(-70.0, 150.0), r=.5, name="Drilled well, cased and grouted, sanitary cap 1 ft above grade"),
    tank=dict(box=(94.0, 80.0, 110.0, 88.0), name="Septic tanks (two in series) and the treatment unit"),
    bed=dict(box=(160.0, 80.0, 211.5, 181.0), name="Type A dispersal bed on imported fill, with its mantle"),
    generator=dict(box=(131.0, 39.5, 139.0, 43.0), h=4.0, pad=(129.5, 38.0, 140.5, 44.5), name="Propane standby generator, auto-start"),
    ess=dict(box=(150.0, 4.0, 160.0, 12.0), h=8.5, pad=(148.5, 2.5, 161.5, 13.5), name="Battery: listed outdoor ESS enclosure with its PCS"),
    service=dict(box=(130.5, 49.5, 138.5, 51.7), h=6.5, pad=(129.5, 48.5, 139.5, 55.2), name="Electrical service cabinet, weatherproof, on a granite plinth: main disconnect, transfer switches, main panel MDP, panel EP, surge, battery and generator ties"),   # out of the basement (2026-12-22): a flood there must not take the house's power
    propane=dict(box=(152.0, 52.0, 168.0, 55.4), h=3.6, name="Propane tank, 1000 USWG, above ground"),
    pedestal=dict(box=(130.0, 60.0, 131.5, 61.0), h=5.0, name="Meter pedestal (utility underground from the lot line)"),
    snorkels=[dict(box=(115.6, 12.0, 117.6, 14.0), top=4.0, name="DOAS exhaust snorkel (granite)"), dict(box=(115.6, 19.6, 117.6, 27.2), top=4.0, name="Intake snorkel (granite), three cells: heater, DOAS, kitchen make-up air"),
              dict(box=(115.6, 3.0, 117.6, 5.0), top=4.0, name="Radon exhaust snorkel (granite)")],
    vent=dict(box=(118.0, 77.0, 120.0, 79.0), h=7.5, name="Vent pillar: granite post round the main vent, 7 1/2 ft over grade"),
)
SITE_LINES = [                                                                        # buried: (what, kind, points)
    ("Building sewer, insulated", "drain", [(98.5, 53.6), (98.5, 80.0)]), ("Effluent to the bed (pumped)", "drain", [(110.0, 84.0), (160.0, 100.0)]),
    ("Main vent to the pillar", "vent", [(100.0, 53.6), (100.0, 78.0), (118.0, 78.0)]),
    ("Water line from the well", "water", [(-70.0, 150.0), (-70.0, 66.0), (77.0, 66.0), (77.0, 53.6)]),
    ("Ground loop headers", "loop", [(115.6, 8.0), (140.0, 8.0), (140.0, -88.0)]),
    ("Electrical service, underground", "elec", [(130.75, 300.0), (130.75, 61.0)]), ("Service to the cabinet, feeders on to the house", "elec", [(130.75, 60.0), (130.75, 20.2), (115.6, 20.2)]),
    ("Generator feeder", "elec", [(131.0, 41.0), (130.75, 41.0)]), ("Battery feeder", "elec", [(150.0, 8.0), (130.75, 8.0), (130.75, 20.2)]),
    ("Propane to the house", "gas", [(152.0, 53.7), (145.0, 53.7), (145.0, 36.0), (128.0, 36.0), (128.0, 16.65), (115.6, 16.65)]),        # round the cabinet's and the generator's pads, not under them (2026-12-23)
    ("Propane to the generator", "gas", [(145.0, 41.25), (139.0, 41.25)]),
]


def fixtures(h):
    """Plumbing fixtures: the model's items and those it does not draw (laundry tub, floor drains, hose bibbs).
    group: the stack or drain that takes it: stack W (chase CW), stack E (CE and the east drop CP), kitchen (straight down), pumped (the bar sink's
    drain pump and the plant room's ejector)."""
    out = []
    def add(t, x, y, lv):
        g = "pumped" if lv == "basement" else "kitchen" if lv == "main" and x > 94 else "stack W" if x < 56 else "stack E"; out.append(dict(type=t, x=x, y=y, level=lv, group=g))
    for i in h.items:
        n = i.name.lower(); x, y = (i.x0 + i.x1) / 2, (i.y0 + i.y1) / 2
        t = "wc" if " wc" in " " + n else "lav" if "vanity" in n else "shower" if "shower" in n else "tub" if n.startswith("tub") else "bar" if "bar sink" in n else "sink" if "sink" in n else "dishwasher" if "dishwasher" in n else "washer" if "washer" in n else None
        if t: add(t, x, y, i.level)
        if t == "lav" and "powder" not in n: add("lav", x + 1, y, i.level)      # the suites' and the attic baths' vanities are doubles
    for t, x, y, lv in (("laundry_tub", 21.75, 31.4, "main"), ("floor_drain", 101.0, 33.0, "basement"),
                        ("floor_drain", 88.0, 18.0, "basement"), ("hose", 116.0, 26.0, "main"), ("hose", 50.0, -4.0, "main"), ("hose", -4.0, 40.0, "main")):
        add(t, x, y, lv)
    return out


def plan(p):
    """Plan box (x0, y0, x1, y1) of a plant item (box or cylinder)."""
    if "box" in p: b = p["box"]; return (b[0], b[1], b[3], b[4])
    cx, cy, r = p["cyl"]; return (cx - r, cy - r, cx + r, cy + r)


def zr(p): return (p["box"][2], p["box"][5]) if "box" in p else p["z"]


def svc_box(p, d=3.0):
    """The working space in front of its service side (3 ft; CEC 2-308: 1 m in front of the electrical frame)."""
    x0, y0, x1, y1 = plan(p); d = p.get("clear", d)
    return {"N": (x0, y1, x1, y1 + d), "S": (x0, y0 - d, x1, y0), "E": (x1, y0, x1 + d, y1), "W": (x0 - d, y0, x0, y1)}[p["svc"]]


def half(r):
    """Half sizes (across in plan, up) of a run in feet, with its insulation or flange allowance."""
    s = r["size"]; w, hh = (s if isinstance(s, tuple) else (s, s)); e = .02 if r["kind"] != "duct" else .04
    return w / 24 + e, hh / 24 + e


def segments(r):
    """Axis-aligned boxes (x0, y0, z0, x1, y1, z1, axis) along a run's legs (every leg runs along one axis)."""
    w, hh = half(r); out = []
    for a, b in zip(r["pts"], r["pts"][1:]):
        ax = next((i for i in range(3) if abs(a[i] - b[i]) > 1e-9), 2)
        if ax == 2: lo = (a[0] - w, a[1] - w, min(a[2], b[2])); hi = (a[0] + w, a[1] + w, max(a[2], b[2]))
        elif ax == 0: lo = (min(a[0], b[0]), a[1] - w, a[2] - hh); hi = (max(a[0], b[0]), a[1] + w, a[2] + hh)
        else: lo = (a[0] - w, min(a[1], b[1]), a[2] - hh); hi = (a[0] + w, max(a[1], b[1]), a[2] + hh)
        out.append((*lo, *hi, ax))
    return out


def length(r): return sum(abs(a[0] - b[0]) + abs(a[1] - b[1]) + abs(a[2] - b[2]) for a, b in zip(r["pts"], r["pts"][1:]))


def dist(a, b):
    """Plan distance between two boxes (x0, y0, x1, y1) or points, ft."""
    a = a if len(a) == 4 else (*a, *a); b = b if len(b) == 4 else (*b, *b)
    dx = max(0.0, b[0] - a[2], a[0] - b[2]); dy = max(0.0, b[1] - a[3], a[1] - b[3]); return math.hypot(dx, dy)


def pads_crossed(kind="gas"):
    """Buried lines of one kind that run under a pad they do not serve: [(line, pad)] (review 2026-12-22, S10)."""
    import shapely.geometry as sg
    return [(n, k) for n, kd, pts in SITE_LINES if kd == kind for k in ("generator", "ess", "service") if not (k == "generator" and "generator" in n) and sg.LineString(pts).distance(sg.box(*SITE[k]["pad"])) < 1.0]


def separations(h):
    """(what, from, distance m, required m) for the Part 8, gas and battery separations, from SITE and the bores."""
    from .calcs.mep import run
    P = h.p["mep"]; S = P["sep"]; lot = P["lot"]; FTM = .3048; tw = h.tw
    house = (-tw, -tw, h.L + tw, h.D + tw); well = SITE["well"]["c"]
    def lotd(b): b = b if len(b) == 4 else (*b, *b); return min(b[0] - lot[0], b[1] - lot[1], lot[2] - b[2], lot[3] - b[3])
    T, Bd, G, E, Pr = SITE["tank"]["box"], SITE["bed"]["box"], SITE["generator"]["box"], SITE["ess"]["box"], SITE["propane"]["box"]
    out = [("septic tank", "house", dist(T, house), S["tank"]["building"]), ("septic tank", "well", dist(T, well), S["tank"]["well"]), ("septic tank", "lot line", lotd(T), S["tank"]["lot"]),
           ("dispersal bed", "house", dist(Bd, house), S["bed"]["building"]), ("dispersal bed", "well", dist(Bd, well), S["bed"]["well"]), ("dispersal bed", "lot line", lotd(Bd), S["bed"]["lot"]),
           ("well", "house", dist(well, house), S["well"]["building"]), ("well", "lot line", lotd(well), S["well"]["lot"]),
           ("propane tank", "house", dist(Pr, house), S["propane"]["building"]), ("propane tank", "lot line", lotd(Pr), S["propane"]["lot"]), ("propane tank", "generator", dist(Pr, G), S["propane"]["generator"]),
           ("generator", "house", dist(G, house), S["generator"]["building"]),
           ("battery enclosure", "house", dist(E, house), S["ess"]["building"]), ("battery enclosure", "lot line", lotd(E), S["ess"]["lot"]), ("battery enclosure", "generator", dist(E, G), S["ess"]["generator"]),
           ("battery enclosure", "propane tank", dist(E, Pr), S["ess"]["propane"])]
    I, X, Rn = (q["box"] for q in (SITE["snorkels"][1], SITE["snorkels"][0], SITE["snorkels"][2])); doas_in = (I[0], 22.6, I[2], I[3]); k = next(q for q in SLEEVES if q["id"] == "SL-6")["box"]      # the DOAS and make-up cells of the intake snorkel
    dz = (k[2] + k[5]) / 2 - SITE["snorkels"][1]["top"]
    out += [("range hood outlet", "fresh-air intakes", math.hypot(dist((k[3], k[1], k[3], k[4]), doas_in), dz), S["intake"]["hood"]), ("DOAS exhaust", "fresh-air intakes", dist(X, doas_in), S["intake"]["exhaust"]),
            ("radon exhaust", "fresh-air intakes", dist(Rn, I), S["intake"]["radon"]), ("generator exhaust", "fresh-air intakes", dist(G, doas_in), S["intake"]["generator"])]
    wins = [(o, (o.c - o.w / 2, -tw, o.c + o.w / 2, -tw) if o.wall == "S" else (h.L + tw, o.c - o.w / 2, h.L + tw, o.c + o.w / 2)) for o in h.openings if o.wall in "SE" and o.level in ("basement", "main") and o.kind != "bigwindow"]
    out.append(("radon exhaust", "nearest window or door", min(dist(Rn, b) for o, b in wins), S["intake"]["window"]))
    bs = run(h)["gshp"]["bores"]; fb = (min(b[0] for b in bs), min(b[1] for b in bs), max(b[0] for b in bs), max(b[1] for b in bs))
    out += [("bore field", "well", dist(fb, well), S["bore"]["well"]), ("bore field", "house", dist(fb, house), S["bore"]["building"]), ("bore field", "dispersal bed", dist(fb, Bd), S["bore"]["bed"]),
            ("bore field", "septic tank", dist(fb, T), S["bore"]["tank"]), ("bore field", "lot line", lotd(fb), S["bore"]["lot"]), ("bore field", "battery enclosure", dist(fb, E), S["bore"]["ess"])]
    return [(a, b, d * FTM, req) for a, b, d, req in out]
