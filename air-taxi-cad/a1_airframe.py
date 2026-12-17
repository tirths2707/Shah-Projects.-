"""
A1 air taxi: first-pass parametric airframe (concept level, not engineering).

Source of the layout: Air Taxi HQ decision log, 16 Dec 2026 (provisional):
  - pilotless 2-seat pod, ~200 kg payload, sizing estimate ~1,040 kg
  - 8 folding lift rotors, 1.95 m diameter, on 4 booms at 1.9 m and 4.1 m from centre
  - 8.6 m high wing, V-tail, ducted rear pusher, wheels
  - in cruise the rotors stop, park in line with the boom and lower into it

Everything not in that list (fuselage stations, chords, airfoils, boom length,
gear positions, tail size) is an assumption picked here for a first look.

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
    # wing (span from decision log; the rest assumed)
    span=8.6,
    wing_root_chord=1.15,
    wing_tip_chord=0.80,
    wing_le_x=2.30,
    wing_sweep_le=0.10,      # tip LE moves aft this much
    wing_z=1.88,             # root chord line height
    wing_dihedral_deg=1.0,
    # booms / rotors (assumed)
    boom_r=0.09,
    boom_x=(0.45, 5.25),
    rotor_x=(0.95, 4.75),    # front / rear hub stations
    mast_h=0.13,
    blade_root_chord=0.15,
    blade_tip_chord=0.08,
    blade_t=0.025,
    # pusher (assumed)
    duct_x=(6.25, 6.75),
    duct_r_out=0.56,
    duct_r_in=0.49,
    duct_zc=1.50,
    # V-tail (assumed)
    vtail_root_x=5.45,
    vtail_root_chord=0.80,
    vtail_tip_chord=0.45,
    vtail_span=1.30,
    vtail_dihedral_deg=40.0,
)

# fuselage stations: (x, width, height, z centre) - pod with a raised tail
FUSE = [
    (0.00, 0.10, 0.10, 0.95),
    (0.25, 0.70, 0.66, 0.96),
    (0.85, 1.15, 1.12, 1.02),
    (1.75, 1.40, 1.46, 1.12),
    (2.80, 1.45, 1.52, 1.16),
    (3.80, 1.32, 1.40, 1.18),
    (4.80, 0.92, 0.98, 1.32),
    (5.70, 0.52, 0.58, 1.46),
    (6.30, 0.34, 0.36, 1.50),
]


# ---------------------------------------------------------------- helpers
def ellipse_section(x, w, h, zc):
    c = Vector(x, 0, zc)
    n = Vector(1, 0, 0)
    if w >= h:
        return Wire.makeEllipse(w / 2, h / 2, c, n, Vector(0, 1, 0))
    return Wire.makeEllipse(h / 2, w / 2, c, n, Vector(0, 0, 1))


def naca4(code, n=40):
    """Return closed list of (x, t) for a NACA 4-digit airfoil, unit chord,
    running TE upper -> LE -> TE lower."""
    m = int(code[0]) / 100
    p = int(code[1]) / 10
    t = int(code[2:]) / 100
    beta = [math.pi * i / n for i in range(n + 1)]
    xs = [(1 - math.cos(b)) / 2 for b in beta]
    up, lo = [], []
    for x in xs:
        yt = 5 * t * (0.2969 * math.sqrt(x) - 0.1260 * x - 0.3516 * x**2
                      + 0.2843 * x**3 - 0.1036 * x**4)
        if m == 0:
            yc, dy = 0.0, 0.0
        elif x < p:
            yc = m / p**2 * (2 * p * x - x**2)
            dy = 2 * m / p**2 * (p - x)
        else:
            yc = m / (1 - p) ** 2 * ((1 - 2 * p) + 2 * p * x - x**2)
            dy = 2 * m / (1 - p) ** 2 * (p - x)
        th = math.atan(dy)
        up.append((x - yt * math.sin(th), yc + yt * math.cos(th)))
        lo.append((x + yt * math.sin(th), yc - yt * math.cos(th)))
    return list(reversed(up)) + lo[1:]


def airfoil_wire(code, le, chord, ex=Vector(1, 0, 0), ez=Vector(0, 0, 1)):
    pts = [le + ex * (x * chord) + ez * (z * chord) for x, z in naca4(code)]
    spline = Edge.makeSpline(pts)
    if (pts[0] - pts[-1]).Length > 1e-6:
        close = Edge.makeLine(pts[-1], pts[0])
        return Wire.assembleEdges([spline, close])
    return Wire.assembleEdges([spline])


def mirror_y(shape):
    return shape.mirror("XZ")


def blade(length, c_root, c_tip, t):
    """Single tapered blade along +x from the hub axis (local frame)."""
    r0 = 0.10
    s0 = cq.Workplane("YZ", origin=(r0, 0, 0)).rect(c_root, t)
    s1 = cq.Workplane("YZ", origin=(length, 0, 0)).rect(c_tip, t * 0.6)
    return Solid.makeLoft([s0.wires().val(), s1.wires().val()], True)


# ---------------------------------------------------------------- parts
def make_fuselage():
    wires = [ellipse_section(*s) for s in FUSE]
    return Solid.makeLoft(wires, False)


def canopy_region():
    """Region of the pod that is glass: a wraparound windscreen whose lower
    edge rises toward the wing and whose rear edge leans back."""
    big = cq.Workplane("XY").box(12, 4, 4, centered=(True, True, False)).val()
    above = big.rotate(Vector(0, 0, 0), Vector(0, 1, 0), -13).translate((0.20, 0, 0.78))
    behind_nose = (cq.Workplane("XY").box(12, 4, 8, centered=(False, True, True)).val()
                   .translate((0.32, 0, 0)))
    ahead = (cq.Workplane("XY").box(12, 4, 8, centered=(False, True, True)).val()
             .translate((-12, 0, 0))
             .rotate(Vector(0, 0, 0), Vector(0, 1, 0), 30).translate((2.05, 0, 1.20)))
    return above.intersect(behind_nose).intersect(ahead)


def make_wing():
    half = P["span"] / 2
    dz = half * math.tan(math.radians(P["wing_dihedral_deg"]))
    root = airfoil_wire("2412", Vector(P["wing_le_x"], 0, P["wing_z"]),
                        P["wing_root_chord"])
    tip = airfoil_wire("2412",
                       Vector(P["wing_le_x"] + P["wing_sweep_le"], half, P["wing_z"] + dz),
                       P["wing_tip_chord"])
    right = Solid.makeLoft([root, tip], True)
    return right.fuse(mirror_y(right)).clean()


def make_booms():
    x0, x1 = P["boom_x"]
    r = P["boom_r"]
    z = P["wing_z"] - 0.06
    out = None
    for y in P["boom_y"]:
        for s in (1, -1):
            body = Solid.makeCylinder(r, x1 - x0, Vector(x0, s * y, z), Vector(1, 0, 0))
            nose = Solid.makeSphere(r, Vector(x0, s * y, z), angleDegrees1=-90, angleDegrees2=90)
            tail = Solid.makeCone(r, 0.02, 0.35, Vector(x1, s * y, z), Vector(1, 0, 0))
            b = body.fuse(nose).fuse(tail)
            out = b if out is None else out.fuse(b)
    return out.clean(), z


def make_rotor(hub, angle_deg, stowed=False):
    """2-blade lift rotor. stowed=True parks the blades along the boom and
    lowers them to the boom top (cruise)."""
    R = P["rotor_d"] / 2
    b = blade(R, P["blade_root_chord"], P["blade_tip_chord"], P["blade_t"])
    pair = b.fuse(b.rotate(Vector(0, 0, 0), Vector(0, 0, 1), 180))
    hubcap = Solid.makeCylinder(0.09, 0.06, Vector(0, 0, -0.03), Vector(0, 0, 1))
    rotor = pair.fuse(hubcap).clean()
    ang = 0 if stowed else angle_deg
    rotor = rotor.rotate(Vector(0, 0, 0), Vector(0, 0, 1), ang)
    return rotor.translate(hub)


def make_mast(base, h):
    return Solid.makeCylinder(0.035, h, base, Vector(0, 0, 1))


def make_lift_system(boom_z, stowed=False):
    rotors, masts = [], []
    angles = [35, -55, 80, -10]  # vary hover phase so it reads as spinning
    i = 0
    for y in P["boom_y"]:
        for s in (1, -1):
            for x in P["rotor_x"]:
                top = boom_z + P["boom_r"]
                if stowed:
                    hub = Vector(x, s * y, top + 0.015)
                else:
                    masts.append(make_mast(Vector(x, s * y, top), P["mast_h"]))
                    hub = Vector(x, s * y, top + P["mast_h"])
                rotors.append(make_rotor(hub, angles[i % 4] + (90 if s < 0 else 0), stowed))
                i += 1
    return rotors, masts


def make_pusher():
    x0, x1 = P["duct_x"]
    zc = P["duct_zc"]
    L = x1 - x0
    outer = Solid.makeCylinder(P["duct_r_out"], L, Vector(x0, 0, zc), Vector(1, 0, 0))
    inner = Solid.makeCylinder(P["duct_r_in"], L, Vector(x0, 0, zc), Vector(1, 0, 0))
    duct = outer.cut(inner)
    # 4 support struts from tail cone to duct
    struts = None
    for a in (45, 135, 225, 315):
        st = cq.Workplane("XY").box(0.10, 0.03, P["duct_r_in"] + 0.02,
                                    centered=(True, True, False)).val()
        st = st.rotate(Vector(0, 0, 0), Vector(1, 0, 0), a).translate((x0 + 0.12, 0, zc))
        struts = st if struts is None else struts.fuse(st)
    duct = duct.fuse(struts).clean()
    # fan: hub + 5 blades
    hub = Solid.makeCylinder(0.13, 0.25, Vector(x0 + 0.05, 0, zc), Vector(1, 0, 0))
    spinner = Solid.makeCone(0.13, 0.01, 0.18, Vector(x0 + 0.30, 0, zc), Vector(1, 0, 0))
    fan = hub.fuse(spinner)
    for k in range(5):
        bl = cq.Workplane("XY").box(0.04, 0.11, P["duct_r_in"] - 0.15,
                                    centered=(True, True, False)).val()
        bl = (bl.rotate(Vector(0, 0, 0), Vector(0, 0, 1), 25)
                .translate((0, 0, 0.12))
                .rotate(Vector(0, 0, 0), Vector(1, 0, 0), k * 72)
                .translate((x0 + 0.20, 0, zc)))
        fan = fan.fuse(bl)
    return duct, fan.clean()


def make_vtail():
    a = math.radians(P["vtail_dihedral_deg"])
    span_dir = Vector(0, math.cos(a), math.sin(a))
    thick_dir = Vector(0, -math.sin(a), math.cos(a))
    root_le = Vector(P["vtail_root_x"], 0.12, 1.62)
    tip_le = root_le + span_dir * P["vtail_span"] + Vector(0.35, 0, 0)
    root = airfoil_wire("0010", root_le, P["vtail_root_chord"], ez=thick_dir)
    tip = airfoil_wire("0010", tip_le, P["vtail_tip_chord"], ez=thick_dir)
    right = Solid.makeLoft([root, tip], True)
    return right.fuse(mirror_y(right)).clean()


def make_gear():
    parts = []
    wr, ww = 0.20, 0.10
    # nose wheel
    parts.append(Solid.makeCylinder(wr, ww, Vector(0.85, -ww / 2, wr), Vector(0, 1, 0)))
    parts.append(Solid.makeCylinder(0.03, 0.30, Vector(0.85, 0, wr), Vector(0, 0, 1)))
    # main wheels + angled struts
    for s in (1, -1):
        parts.append(Solid.makeCylinder(wr, ww, Vector(3.25, s * 0.85 - ww / 2, wr),
                                        Vector(0, 1, 0)))
        a = Vector(3.25, s * 0.80, wr)
        b = Vector(3.25, s * 0.35, 0.55)
        d = b - a
        parts.append(Solid.makeCylinder(0.035, d.Length, a, d.normalized()))
    out = parts[0]
    for p in parts[1:]:
        out = out.fuse(p)
    return out.clean()


# ---------------------------------------------------------------- build
COLORS = {
    "fuselage": (0.93, 0.94, 0.96),
    "canopy": (0.10, 0.16, 0.24),
    "wing": (0.88, 0.89, 0.91),
    "booms": (0.30, 0.33, 0.38),
    "masts": (0.25, 0.25, 0.28),
    "rotors": (0.12, 0.12, 0.14),
    "duct": (0.30, 0.33, 0.38),
    "fan": (0.12, 0.12, 0.14),
    "vtail": (0.88, 0.89, 0.91),
    "gear": (0.15, 0.15, 0.17),
}


def build(stowed=False):
    """Return dict name -> list of solids."""
    pod = make_fuselage()
    region = canopy_region()
    canopy = pod.intersect(region)
    fus = pod.cut(region)
    wing = make_wing()
    booms, boom_z = make_booms()
    rotors, masts = make_lift_system(boom_z, stowed)
    duct, fan = make_pusher()
    vtail = make_vtail()
    gear = make_gear()
    parts = {
        "fuselage": [fus],
        "canopy": [canopy],
        "wing": [wing],
        "booms": [booms],
        "rotors": rotors,
        "duct": [duct],
        "fan": [fan],
        "vtail": [vtail],
        "gear": [gear],
    }
    if masts:
        parts["masts"] = masts
    return parts


def export(parts, tag):
    os.makedirs(OUT, exist_ok=True)
    assy = cq.Assembly(name=f"A1_{tag}")
    allsolids = []
    for name, solids in parts.items():
        for i, s in enumerate(solids):
            nm = name if len(solids) == 1 else f"{name}_{i + 1}"
            assy.add(s, name=nm, color=cq.Color(*COLORS[name]))
            allsolids.append(s)
    step = os.path.join(OUT, f"A1_airframe_{tag}.step")
    assy.export(step)
    comp = cq.Compound.makeCompound(allsolids)
    stl = os.path.join(OUT, f"A1_airframe_{tag}.stl")
    cq.exporters.export(cq.Workplane().add(comp), stl, tolerance=0.004, angularTolerance=0.2)
    bb = comp.BoundingBox()
    return step, stl, bb


if __name__ == "__main__":
    for tag, stowed in (("hover", False), ("cruise", True)):
        parts = build(stowed)
        step, stl, bb = export(parts, tag)
        print(f"{tag}: {step}")
        print(f"   overall L x W x H = {bb.xlen:.2f} x {bb.ylen:.2f} x {bb.zlen:.2f} m")
        for n, ss in parts.items():
            bad = [s for s in ss if not s.isValid()]
            if bad:
                print(f"   WARNING: {n} has {len(bad)} invalid solid(s)")
