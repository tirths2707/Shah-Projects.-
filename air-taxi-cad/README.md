# A1 air taxi: first-pass airframe (CAD)

A concept-level parametric model of the A1 layout from the Air Taxi HQ decision log (16 Dec 2026):
8 folding lift rotors (1.95 m) on 4 booms at 1.9 m and 4.1 m from the centreline,
an 8.6 m high wing, a V-tail, a ducted rear pusher and a pod body on wheels.
Fuselage stations, chords, airfoils (NACA 2412 wing, NACA 0010 tail), boom length, tail size and gear positions are **assumptions** made for this first look, not engineering.

| File | What it is |
|---|---|
| `out/A1_airframe_hover.step` | Rotors deployed. Open in Fusion 360, FreeCAD or AutoCAD. Each part is named and coloured. |
| `out/A1_airframe_cruise.step` | Rotors stopped and parked along the booms. |
| `out/*.stl` | Meshes for 3D printing or quick viewing. |
| `out/*.png` | Preview renders (3/4, top, side, front). |
| `a1_airframe.py` | The model. Change the numbers in `P` and `FUSE` and run it again. |
| `render.py` | Makes the PNG previews. |

Axes: x aft from the nose, y right, z up, metres, ground at z = 0.
Overall size: about 6.8 m long, 8.6 m wingspan (10.0 m across rotor tips in hover), 2.5 m tall.

```bash
pip install cadquery pyvista     # pyvista only for render.py (needs libosmesa6 headless)
python3 a1_airframe.py           # writes out/*.step and out/*.stl
python3 render.py                # writes out/*.png
```
