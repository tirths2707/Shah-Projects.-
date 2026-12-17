"""Render PNG previews of the A1 v2 airframe offscreen (PyVista/VTK + OSMesa)."""
import os, sys
import numpy as np
import pyvista as pv
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import a1_airframe as A

FINE = {"fuselage", "belly_trim", "canopy", "wing", "vtail", "nacelles", "nozzle_lip", "light_strip"}
GLASS_OPACITY = 0.55
FACETED = {"fuselage", "belly_trim", "canopy", "nacelles", "motor_pods", "boom_graphic", "light_strip"}


def meshes(parts):
    out = []
    for name, solids in parts.items():
        tol = 0.002 if name in FINE else 0.006
        for s in solids:
            vs, fs = s.tessellate(tol, 0.12)
            V = np.array([v.toTuple() for v in vs])
            F = np.hstack([[3, *f] for f in fs])
            m = pv.PolyData(V, F).compute_normals(split_vertices=True, feature_angle=40)
            out.append((name, m))
    return out


def add_parts(p, M, discs=()):
    for name, m in M:
        kw = dict(color=A.COLORS[name], smooth_shading=name not in FACETED, specular=0.35,
                  specular_power=25, ambient=0.15, diffuse=0.85)
        if name == "canopy":
            kw.update(opacity=GLASS_OPACITY, specular=1.0, specular_power=60)
        if name == "light_strip":
            kw.update(ambient=1.0, diffuse=0.0, specular=0.0)  # glows
        p.add_mesh(m, **kw)
    for d in discs:
        p.add_mesh(d, color="#7fd6ff", opacity=0.10)


def discs(stowed):
    if stowed:
        return []
    out = []
    for y0 in A.P["boom_y"]:
        for s in (1, -1):
            for z in A.rotor_planes(s * y0):
                for x in A.P["rotor_x"]:
                    out.append(pv.Disc(center=(x, s * y0, z), inner=0.0,
                                       outer=A.P["rotor_d"] / 2, normal=(0, 0, 1), c_res=72))
    return out


def ground(p):
    g = pv.Plane(center=(3.4, 0, -0.002), direction=(0, 0, 1), i_size=40, j_size=40)
    p.add_mesh(g, color="#141b26", specular=0.6, specular_power=30, ambient=0.3)


def studio(p):
    p.set_background("#0a0f18", top="#223247")
    p.remove_all_lights()
    p.add_light(pv.Light(position=(-8, -10, 12), focal_point=(3, 0, 1), intensity=1.0))
    p.add_light(pv.Light(position=(10, 8, 6), focal_point=(3, 0, 1), intensity=0.45))
    p.add_light(pv.Light(position=(3, 0, 20), focal_point=(3, 0, 1), intensity=0.35))


VIEWS = [
    ("3/4 front", (-5.2, -8.0, 4.6), (3.4, 0, 1.3), (0, 0, 1), 0.0),
    ("top", (3.4, 0, 30), (3.4, 0, 1.3), (-1, 0, 0), 5.6),
    ("side", (3.4, -30, 1.3), (3.4, 0, 1.3), (0, 0, 1), 2.3),
    ("rear 3/4", (13.0, 7.5, 4.2), (3.4, 0, 1.4), (0, 0, 1), 0.0),
]

os.makedirs(A.OUT, exist_ok=True)
for tag, stowed in (("hover", False), ("cruise", True)):
    M = meshes(A.build(stowed))
    D = discs(stowed)
    label = ("HOVER / LANDING  16 coaxial propellers turning, legs down" if not stowed
             else "CRUISE  lift propellers stopped in line with booms, legs folded")

    # hero shot
    p = pv.Plotter(off_screen=True, window_size=(2200, 1240))
    studio(p)
    if not stowed:
        ground(p)
    add_parts(p, M, D)
    p.camera_position = [(-6.0, -8.6, 4.4) if not stowed else (-6.2, -8.4, 3.4),
                         (3.3, 0, 1.25), (0, 0, 1)]
    p.camera.view_angle = 30
    p.add_text("A1  autonomous air taxi  |  concept v3", font_size=16, color="white",
               position="upper_left")
    p.add_text(label, font_size=11, color="#7fd6ff", position="lower_left")
    out = os.path.join(A.OUT, f"A1_v3_{tag}_hero.png")
    p.screenshot(out); p.close(); print(out)

    # 4-view sheet
    p = pv.Plotter(off_screen=True, shape=(2, 2), window_size=(2400, 1500), border=False)
    for i, (title, pos, foc, up, scale) in enumerate(VIEWS):
        p.subplot(i // 2, i % 2)
        studio(p)
        add_parts(p, M, D)
        p.add_text(title, font_size=12, color="white", position="upper_left")
        p.camera_position = [pos, foc, up]
        if scale:
            p.enable_parallel_projection()
            p.camera.parallel_scale = scale
        else:
            p.camera.view_angle = 30
    p.subplot(0, 0)
    p.add_text(label, font_size=9, color="#7fd6ff", position="lower_left")
    out = os.path.join(A.OUT, f"A1_v3_{tag}_views.png")
    p.screenshot(out); p.close(); print(out)
