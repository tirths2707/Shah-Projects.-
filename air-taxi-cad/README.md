# A1 air taxi: airframe concept v3 (CAD)

Concept-level parametric model of the A1 layout from the Air Taxi HQ decision log (16 Dec 2026):
8 lift-rotor positions (1.95 m) on 4 booms at 1.9 m and 4.1 m from the centreline,
an 8.6 m high wing, a V-tail and a rear pusher.

v3 takes its style from reference images Tirth shared (a faceted two-seat eVTOL pod with stacked twin propellers). It is not a copy:
- faceted, gem-cut pod with angular wraparound glass, a dark belly trim and cyan light strips
- **coaxial lift**: an upper and a lower propeller at every rotor position (16 in total) on angular, finned motor pods
- hexagonal booms with a geometric graphic on the sides
- pusher fan buried in the tail behind a hexagonal nozzle, fed by a dorsal intake
- four folding insect-style legs with small wheels (down only in hover/landing)
- cabin for 2 passengers side by side, cargo module behind them

v1 and v2 are in git history. Shapes, chords, airfoils, the coaxial gap, tail size, legs and interior positions are **assumptions** for the look, not engineering.

| File | What it is |
|---|---|
| `out/A1_v3_hover.step` | Hover/landing: 16 propellers turning, legs down. Open in Fusion 360, FreeCAD or AutoCAD. Each part is named and coloured. |
| `out/A1_v3_cruise.step` | Cruise: lift propellers stopped in line with the booms, legs folded. |
| `out/*.stl` | Meshes for 3D printing or quick viewing. |
| `out/*.png` | Hero renders and 4-view sheets. |
| `a1_airframe.py` | The model. Change the numbers in `P` and `FUSE` and run it again. |
| `render.py` | Makes the PNG previews. |

Axes: x aft from the nose, y right, z up, metres, ground at z = 0.
Overall size: about 7.2 m long, 8.8 m across the winglets, 10.2 m across the rotor tips, 2.5 m tall.

```bash
pip install cadquery pyvista     # pyvista only for render.py (needs libosmesa6 headless)
python3 a1_airframe.py           # writes out/*.step and out/*.stl
python3 render.py                # writes out/*.png
```
