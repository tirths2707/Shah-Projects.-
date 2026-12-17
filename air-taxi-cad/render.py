"""Render PNG previews of the A1 airframe offscreen (PyVista/VTK, OSMesa)."""
import os, sys
import numpy as np
import pyvista as pv
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import a1_airframe as A

FINE = {"fuselage", "canopy", "wing", "vtail", "duct"}


def meshes(parts):
    out = []
    for name, solids in parts.items():
        tol = 0.003 if name in FINE else 0.008
        for s in solids:
            vs, fs = s.tessellate(tol, 0.15)
            V = np.array([v.toTuple() for v in vs])
            F = np.hstack([[3, *f] for f in fs])
            out.append((name, pv.PolyData(V, F).compute_normals(split_vertices=True,
                                                               feature_angle=35)))
    return out


def discs(stowed):
    if stowed:
        return []
    z = A.P["wing_z"] - 0.06 + A.P["boom_r"] + A.P["mast_h"]
    return [pv.Disc(center=(x, s * y, z), inner=0.0, outer=A.P["rotor_d"] / 2,
                    normal=(0, 0, 1), c_res=72)
            for y in A.P["boom_y"] for s in (1, -1) for x in A.P["rotor_x"]]


VIEWS = [
    ("3/4 front", (-5.5, -8.5, 6.0), (3.3, 0, 1.3), (0, 0, 1), 0.0),
    ("top", (3.3, 0, 30), (3.3, 0, 1.3), (-1, 0, 0), 5.6),
    ("side", (3.3, -30, 1.3), (3.3, 0, 1.3), (0, 0, 1), 2.4),
    ("front", (-30, 0, 1.3), (3.3, 0, 1.3), (0, 0, 1), 3.0),
]

os.makedirs(A.OUT, exist_ok=True)
for tag, stowed in (("hover", False), ("cruise", True)):
    M = meshes(A.build(stowed))
    D = discs(stowed)
    p = pv.Plotter(off_screen=True, shape=(2, 2), window_size=(2400, 1500), border=False)
    for i, (title, pos, foc, up, scale) in enumerate(VIEWS):
        p.subplot(i // 2, i % 2)
        p.set_background("white", top="#dde6ef")
        for name, m in M:
            glossy = name == "canopy"
            p.add_mesh(m, color=A.COLORS[name], smooth_shading=True,
                       specular=0.8 if glossy else 0.25, specular_power=40 if glossy else 15)
        for d in D:
            p.add_mesh(d, color="#5b7da3", opacity=0.13)
        p.add_text(title, font_size=12, color="black", position="upper_left")
        p.camera_position = [pos, foc, up]
        if scale:
            p.enable_parallel_projection()
            p.camera.parallel_scale = scale
        else:
            p.camera.view_angle = 30
            p.camera.zoom(1.05)
    p.subplot(0, 0)
    label = ("hover: rotors deployed (discs shown)" if not stowed
             else "cruise: rotors stopped, parked along booms")
    p.add_text(f"A1 first-pass airframe | {label}", font_size=10, color="#333333",
               position="lower_left")
    out = os.path.join(A.OUT, f"A1_airframe_{tag}.png")
    p.screenshot(out)
    p.close()
    print(out)
