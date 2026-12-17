"""
A1 air taxi: parametric airframe, concept v2 ("future" styling).

Fixed by the Air Taxi HQ decision log (16 Dec 2026, provisional):
  - pilotless 2-seat pod, ~200 kg payload, cargo first; sizing estimate ~1,040 kg
  - 8 folding lift rotors, 1.95 m diameter, on 4 booms at 1.9 m and 4.1 m from centre
  - 8.6 m high wing, V-tail, ducted rear pusher, wheels
  - in cruise the rotors stop, park in line with the boom, lower into it and
    close behind covers

v2 styling (assumptions, not engineering):
  - bullet-nose pod with one continuous wraparound glass canopy that runs under the wing
  - swept wing with raked winglets; streamlined nacelle booms with rotor bays and covers
  - pusher fan buried in the tail: dorsal intake, internal fan, exhaust nozzle
    (no exposed ring or struts)
  - retractable gear (shown only in the hover/landing state), side light strips
  - interior: 2 side-by-side seats and a cargo module behind them

Axes: x aft (nose at x=0), y to the right, z up, metres. Ground at z=0.

Run:  python3 a1_airframe.py        -> writes STEP + STL files into ./out
"""
import math
import os

import cadquery as cq
from cadquery import Vector, Wire, Edge, Solid

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "out")

# ---------------------------------------------------------------- parameters
P = dict(
    # lift system (from decision log)
    rotor_d=1.95,
    boom_y=(1.9, 4.1),
    rotor_x=(1.15, 4.65),      # front / rear hub stations (assumed)
    # wing (span from decision log; the rest assumed)
    span=8.6,
    wing_root_chord=1.20,
    wing_tip_chord=0.70,
    wing_le_x=2.30,
    wing_sweep_le=0.25,
    wing_z=1.90,
    wing_dihedral_deg=2.0,
    winglet_h=0.45,
    # nacelle booms
    nac_x=(-0.10, 6.00),
    nac_w=0.24,
    nac_h=0.26,
    slot_w=0.17,
    slot_d=0.07,
    mast_h=0.13,
    blade_root_chord=0.15,
    blade_tip_chord=0.07,
    blade_t=0.03,
    # buried pusher
    nozzle_r=0.21,
    nozzle_x0=6.35,
    # V-tail
    vtail_root_x=5.55,
    vtail_root_chord=0.85,
    vtail_tip_chord=0.40,
    vtail_sweep=0.55,
    vtail_span=1.25,
    vtail_dihedral_deg=38.0,
)

# fuselage stations: (x, width, height, z centre) - bullet nose, raised tail, nozzle
FUSE = [
    (0.00, 0.06, 0.06, 0.80),
    (0.20, 0.62, 0.52, 0.84),
    (0.70, 1.12, 1.00, 0.95),
    (1.50, 1.42, 1.40, 1.08),
    (2.60, 1.48, 1.50, 1.14),
    (3.60, 1.36, 1.36, 1.18),
    (4.60, 0.96, 0.96, 1.32),
    (5.60, 0.66, 0.66, 1.45),
    (6.50, 0.62, 0.62, 1.50),
    (6.90, 0.58, 0.58, 1.50),
]


# ---------------------------------------------------------------- helpers
def ellipse_section(x, w, h, zc, yc=0.0):
    """Elliptic cross-section in the plane x = const. Built as a periodic
    spline that always starts at +y, so lofted sections never twist."""
    n = 48
    pts = [Vector(x, yc + w / 2 * math.cos(2 * math.pi * k / n),
                  zc + h / 2 * math.sin(2 * math.pi * k / n)) for k in range(n)]
    return Wire.assembleEdges([Edge.makeSpline(pts, periodic=True)])


def naca4(code, n=40):
    """Closed (x, t) list for a NACA 4-digit airfoil, unit chord,
    TE upper -> LE -> TE lower."""
    m = int(code[0]) / 100
    p = int(code[1]) / 10
    t = int(code[2:]) / 100
    xs = [(1 - math.cos(math.pi * i / n)) / 2 for i in range(n + 1)]
    up, lo = [], []
    for x in xs:
        yt = 5 * t * (0.2969 * math.sqrt(x) - 0.1260 * x - 0.3516 * x**2
                      + 0.2843 * x**3 - 0.1036 * x**4)
        if m == 0:
            yc, dy = 0.0, 0.0
        elif x < p:
            yc, dy = m / p**2 * (2 * p * x - x**2), 2 * m / p**2 * (p - x)
        else:
            yc = m / (1 - p) ** 2 * ((1 - 2 * p) + 2 * p * x - x**2)
            dy = 2 * m / (1 - p) ** 2 * (p - x)
        th = math.atan(dy)
        up.append((x - yt * math.sin(th), yc + yt * math.cos(th)))
        lo.append((x + yt * math.sin(th), yc - yt * math.cos(th)))
    return list(reversed(up)) + lo[1:]


def airfoil_wire(code, le, chord, ex=Vector(1, 0, 0), ez=Vector(0, 0, 1)):
    pts = [le + ex * (x * chord) + ez * (z * chord) for x, z in naca4(code)]
    edges = [Edge.makeSpline(pts)]
    if (pts[0] - pts[-1]).Length > 1e-6:
        edges.append(Edge.makeLine(pts[-1], pts[0]))
    return Wire.assembleEdges(edges)


def box(x0, x1, y0, y1, z0, z1):
    return (cq.Workplane("XY").box(x1 - x0, y1 - y0, z1 - z0, centered=False)
            .val().translate((x0, y0, z0)))


def fuse_all(shapes):
    out = shapes[0]
    for s in shapes[1:]:
        out = out.fuse(s)
    return out.clean()


def mirror_y(shape):
    return shape.mirror("XZ")


def both_sides(shape):
    return shape.fuse(mirror_y(shape)).clean()


def wing_z_at(y):
    return P["wing_z"] + abs(y) * math.tan(math.radians(P["wing_dihedral_deg"]))


# ---------------------------------------------------------------- pod
def make_pod(scale=1.0):
    return Solid.makeLoft(
        [ellipse_section(x, w * scale, h * scale, zc) for x, w, h, zc in FUSE], False)


def canopy_region():
    """One continuous wraparound glass: lower edge rises gently aft, rear
    edge sweeps back under the wing."""
    big = box(-6, 6, -2, 2, 0, 4)
    above = big.rotate(Vector(0, 0, 0), Vector(0, 1, 0), -6).translate((0.25, 0, 0.78))
    behind_tip = box(0.22, 12, -2, 2, -4, 4)
    ahead = (box(-12, 0, -2, 2, -4, 4)
             .rotate(Vector(0, 0, 0), Vector(0, 1, 0), 35).translate((2.75, 0, 1.06)))
    return above.intersect(behind_tip).intersect(ahead)


def light_strips(pod):
    """Thin light bands along each flank, behind the canopy."""
    skin = make_pod(1.012)
    slab = box(3.3, 6.25, -2, 2, -0.015, 0.015)
    slab = slab.rotate(Vector(3.3, 0, 0), Vector(3.3, 1, 0), -math.degrees(math.atan(0.11)))
    slab = slab.translate((0, 0, 1.12))
    return skin.intersect(slab).cut(pod)


def make_intake():
    """Dorsal intake hump feeding the buried pusher fan."""
    secs = [(4.30, 0.34, 0.24, 1.80), (4.85, 0.34, 0.24, 1.80),
            (5.50, 0.10, 0.06, 1.74)]
    hump = Solid.makeLoft([ellipse_section(*s) for s in secs], False)
    mouth = Solid.makeLoft([ellipse_section(4.295, 0.30, 0.20, 1.80),
                            ellipse_section(4.31, 0.30, 0.20, 1.80)], True)
    return hump, mouth


def make_pusher(pod):
    """Fan buried in the tail cone, exhausting through a nozzle."""
    zc = FUSE[-1][3]
    x0, x1 = P["nozzle_x0"], FUSE[-1][0]
    r = P["nozzle_r"]
    bore = Solid.makeCylinder(r, x1 - x0 + 0.05, Vector(x0, 0, zc), Vector(1, 0, 0))
    lip = pod.intersect(box(6.74, 7.0, -1, 1, 0, 3)).cut(bore)
    fan = [Solid.makeCylinder(0.09, 0.08, Vector(x0 + 0.03, 0, zc), Vector(1, 0, 0))]
    for k in range(9):
        bl = box(-0.015, 0.015, -0.045, 0.045, 0.08, r - 0.01)
        bl = (bl.rotate(Vector(0, 0, 0), Vector(0, 0, 1), 30)
                .rotate(Vector(0, 0, 0), Vector(1, 0, 0), k * 40)
                .translate((x0 + 0.07, 0, zc)))
        fan.append(bl)
    fan = fuse_all(fan)
    cone = Solid.makeCone(0.10, 0.015, 0.62, Vector(x0 + 0.11, 0, zc), Vector(1, 0, 0))
    return bore, lip, fan, cone


# ---------------------------------------------------------------- wing
def make_wing():
    half = P["span"] / 2
    root = airfoil_wire("2412", Vector(P["wing_le_x"], 0, P["wing_z"]),
                        P["wing_root_chord"])
    tip_le = Vector(P["wing_le_x"] + P["wing_sweep_le"], half, wing_z_at(half))
    tip = airfoil_wire("2412", tip_le, P["wing_tip_chord"])
    right = Solid.makeLoft([root, tip], True)
    cant = math.radians(15)
    up = Vector(0, math.sin(cant), math.cos(cant))
    nrm = Vector(0, math.cos(cant), -math.sin(cant))
    wl_root_le = tip_le + Vector(0.02, -0.04, 0.01)
    wl_tip_le = wl_root_le + up * P["winglet_h"] + Vector(0.38, 0, 0)
    wl = Solid.makeLoft([
        airfoil_wire("0010", wl_root_le, P["wing_tip_chord"] * 0.95, ez=nrm),
        airfoil_wire("0010", wl_tip_le, 0.28, ez=nrm)], True)
    return both_sides(right.fuse(wl))


def make_vtail():
    a = math.radians(P["vtail_dihedral_deg"])
    span_dir = Vector(0, math.cos(a), math.sin(a))
    thick_dir = Vector(0, -math.sin(a), math.cos(a))
    root_le = Vector(P["vtail_root_x"], 0.10, 1.60)
    tip_le = root_le + span_dir * P["vtail_span"] + Vector(P["vtail_sweep"], 0, 0)
    right = Solid.makeLoft([
        airfoil_wire("0009", root_le, P["vtail_root_chord"], ez=thick_dir),
        airfoil_wire("0009", tip_le, P["vtail_tip_chord"], ez=thick_dir)], True)
    return both_sides(right)


# ---------------------------------------------------------------- booms + rotors
def nacelle_zc(y):
    return wing_z_at(y) - 0.04


def make_nacelle(y):
    x0, x1 = P["nac_x"]
    w, h = P["nac_w"], P["nac_h"]
    zc = nacelle_zc(y)
    nose, tail = 0.55, 0.90

    def scale(x):  # elliptic nose, long tapered tail, constant in between
        d, e = x - x0, x1 - x
        if d < nose:
            return max(0.06, math.sqrt(1 - (1 - d / nose) ** 2))
        if e < tail:
            return max(0.06, (e / tail) ** 0.6)
        return 1.0

    # evenly spaced stations: an uneven spacing makes the smooth loft overshoot
    n = 40
    xs = [x0 + (x1 - x0) * k / n for k in range(n + 1)]
    return Solid.makeLoft([ellipse_section(x, w * scale(x), h * scale(x), zc, y)
                           for x in xs], False)


def make_blade(R):
    secs = []
    for r, c, t in ((0.09, P["blade_root_chord"], P["blade_t"]),
                    (0.45 * R, P["blade_root_chord"] * 0.95, P["blade_t"] * 0.8),
                    (R, P["blade_tip_chord"], P["blade_t"] * 0.45)):
        secs.append(Wire.makeEllipse(c / 2, t / 2, Vector(r, 0, 0), Vector(1, 0, 0),
                                     Vector(0, 1, 0)))
    return Solid.makeLoft(secs, False)


def make_rotor(hub, angle_deg):
    R = P["rotor_d"] / 2
    b = make_blade(R)
    pair = b.fuse(b.rotate(Vector(0, 0, 0), Vector(0, 0, 1), 180))
    hubcap = Solid.makeSphere(0.075, Vector(0, 0, 0), angleDegrees1=0, angleDegrees2=90)
    rotor = pair.fuse(hubcap).clean()
    return rotor.rotate(Vector(0, 0, 0), Vector(0, 0, 1), angle_deg).translate(hub)


def make_lift_system(stowed):
    """Returns nacelles, rotors, masts, covers (cruise) and bay liners (hover)."""
    nacelles, rotors, masts, covers, bays = [], [], [], [], []
    phase = [35, -55, 80, -10]
    R = P["rotor_d"] / 2
    sw = P["slot_w"] / 2
    i = 0
    for y0 in P["boom_y"]:
        for s in (1, -1):
            y = s * y0
            nac = make_nacelle(y)
            top = nacelle_zc(y) + P["nac_h"] / 2
            floor = top - P["slot_d"]
            for x in P["rotor_x"]:
                sx0, sx1 = x - R - 0.05, x + R + 0.05
                nac = nac.cut(box(sx0, sx1, y - sw, y + sw, floor, top + 0.1))
                if stowed:
                    # blades parked along the boom, lowered into the bay, cover closed
                    rotors.append(make_rotor(Vector(x, y, floor + 0.02), 0))
                    covers.append(make_nacelle(y).intersect(
                        box(sx0, sx1, y - sw, y + sw, top - 0.012, top + 0.1)))
                else:
                    bays.append(box(sx0, sx1, y - sw, y + sw, floor, floor + 0.004))
                    masts.append(Solid.makeCylinder(0.03, P["mast_h"] + P["slot_d"],
                                                    Vector(x, y, floor), Vector(0, 0, 1)))
                    rotors.append(make_rotor(Vector(x, y, top + P["mast_h"]),
                                             phase[i % 4] + (90 if s < 0 else 0)))
                    i += 1
            nacelles.append(nac.clean())
    return nacelles, rotors, masts, covers, bays


# ---------------------------------------------------------------- interior + gear
def make_interior(pod_inner):
    seats = []
    for y in (-0.32, 0.32):
        pan = box(1.55, 2.08, y - 0.24, y + 0.24, 0.62, 0.74)
        back = (box(0.0, 0.10, -0.24, 0.24, 0.0, 0.72)
                .rotate(Vector(0, 0, 0), Vector(0, 1, 0), 14).translate((2.04, y, 0.72)))
        head = (box(0.0, 0.08, -0.14, 0.14, 0.0, 0.20)
                .rotate(Vector(0, 0, 0), Vector(0, 1, 0), 14).translate((2.22, y, 1.42)))
        seats.append(pan.fuse(back).fuse(head).clean())
    floor = box(0.9, 3.5, -0.55, 0.55, 0.52, 0.56).intersect(pod_inner)
    cargo = box(2.40, 3.45, -0.42, 0.42, 0.66, 1.26).intersect(pod_inner)
    return seats, floor, cargo


def make_gear():
    wr, ww = 0.18, 0.09
    parts = [Solid.makeCylinder(wr, ww, Vector(0.95, -ww / 2, wr), Vector(0, 1, 0)),
             Solid.makeCylinder(0.03, 0.30, Vector(0.95, 0, wr), Vector(0, 0, 1))]
    for s in (1, -1):
        parts.append(Solid.makeCylinder(wr, ww, Vector(3.30, s * 0.62 - ww / 2, wr),
                                        Vector(0, 1, 0)))
        parts.append(Solid.makeCylinder(0.035, 0.34, Vector(3.30, s * 0.62, wr),
                                        Vector(0, 0, 1)))
    return fuse_all(parts)


# ---------------------------------------------------------------- build
COLORS = {
    "fuselage": (0.95, 0.96, 0.97),
    "canopy": (0.05, 0.09, 0.15),
    "light_strip": (0.20, 0.85, 1.00),
    "intake_mouth": (0.06, 0.07, 0.09),
    "nozzle_lip": (0.22, 0.24, 0.28),
    "fan": (0.08, 0.08, 0.10),
    "exhaust_cone": (0.30, 0.32, 0.36),
    "wing": (0.93, 0.94, 0.95),
    "vtail": (0.93, 0.94, 0.95),
    "nacelles": (0.88, 0.89, 0.91),
    "rotor_covers": (0.70, 0.73, 0.77),
    "rotor_bays": (0.10, 0.11, 0.13),
    "masts": (0.25, 0.25, 0.28),
    "rotors": (0.10, 0.10, 0.12),
    "seats": (0.20, 0.55, 0.85),
    "cabin_floor": (0.25, 0.27, 0.30),
    "cargo_module": (0.95, 0.55, 0.15),
    "gear": (0.12, 0.12, 0.14),
}


def build(stowed=False):
    """stowed=False: hover / landing (rotors out, gear down).
    stowed=True: cruise (rotors parked under covers, gear up)."""
    pod = make_pod()
    region = canopy_region()
    hump, mouth = make_intake()
    bore, lip, fan, cone = make_pusher(pod)
    canopy = pod.intersect(region)
    body = pod.cut(region).cut(bore).cut(lip).fuse(hump).clean()
    nacelles, rotors, masts, covers, bays = make_lift_system(stowed)
    seats, floor, cargo = make_interior(make_pod(0.94))
    parts = {
        "fuselage": [body],
        "canopy": [canopy],
        "light_strip": [light_strips(pod)],
        "intake_mouth": [mouth],
        "nozzle_lip": [lip],
        "fan": [fan],
        "exhaust_cone": [cone],
        "wing": [make_wing()],
        "vtail": [make_vtail()],
        "nacelles": nacelles,
        "rotors": rotors,
        "seats": seats,
        "cabin_floor": [floor],
        "cargo_module": [cargo],
    }
    if covers:
        parts["rotor_covers"] = covers
    if bays:
        parts["rotor_bays"] = bays
        parts["masts"] = masts
    if not stowed:
        parts["gear"] = [make_gear()]
    return parts


def export(parts, tag):
    os.makedirs(OUT, exist_ok=True)
    assy = cq.Assembly(name=f"A1_v2_{tag}")
    allsolids = []
    for name, solids in parts.items():
        for i, s in enumerate(solids):
            nm = name if len(solids) == 1 else f"{name}_{i + 1}"
            assy.add(s, name=nm, color=cq.Color(*COLORS[name]))
            allsolids.append(s)
    step = os.path.join(OUT, f"A1_v2_{tag}.step")
    assy.export(step)
    comp = cq.Compound.makeCompound(allsolids)
    stl = os.path.join(OUT, f"A1_v2_{tag}.stl")
    cq.exporters.export(cq.Workplane().add(comp), stl, tolerance=0.004, angularTolerance=0.2)
    return step, stl, comp.BoundingBox()


if __name__ == "__main__":
    for tag, stowed in (("hover", False), ("cruise", True)):
        parts = build(stowed)
        step, stl, bb = export(parts, tag)
        print(f"{tag}: {step}")
        print(f"   overall L x W x H = {bb.xlen:.2f} x {bb.ylen:.2f} x {bb.zlen:.2f} m")
        for n, ss in parts.items():
            bad = [s for s in ss if not s.isValid() or s.Volume() <= 0]
            if bad:
                print(f"   WARNING: {n} has {len(bad)} invalid/empty solid(s)")
