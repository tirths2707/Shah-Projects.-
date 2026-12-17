# A1 air taxi: airframe concept v2 (CAD)

Concept-level parametric model of the A1 layout from the Air Taxi HQ decision log (16 Dec 2026):
8 folding lift rotors (1.95 m) on 4 booms at 1.9 m and 4.1 m from the centreline,
an 8.6 m high wing, a V-tail, a ducted rear pusher and a pod body on wheels.

v2 restyles v1 (in git history) for a more futuristic look:
- bullet nose and one continuous wraparound tinted canopy that runs back under the wing
- swept wing with raked winglets; slim streamlined nacelle booms
- rotor bays on top of each nacelle: in cruise the blades park along the boom, drop into the bay and a cover closes over them
- pusher fan buried inside the tail (dorsal intake, internal fan, exhaust nozzle), with no exposed ring or struts
- retractable gear (down only in the hover/landing state), cyan light strips on the flanks
- interior: 2 side-by-side seats and a cargo module behind them, visible through the glass

Shapes, chords, airfoils, tail size, gear and interior positions are **assumptions** for the look, not engineering.

| File | What it is |
|---|---|
| `out/A1_v2_hover.step` | Hover/landing: rotors deployed, gear down. Open in Fusion 360, FreeCAD or AutoCAD. Each part is named and coloured. |
| `out/A1_v2_cruise.step` | Cruise: rotors folded under covers, gear up. |
| `out/*.stl` | Meshes for 3D printing or quick viewing. |
| `out/*.png` | Hero renders and 4-view sheets. |
| `a1_airframe.py` | The model. Change the numbers in `P` and `FUSE` and run it again. |
| `render.py` | Makes the PNG previews. |

Axes: x aft from the nose, y right, z up, metres, ground at z = 0.
Overall size: about 7.2 m long, 8.8 m across the winglets (10.0 m across rotor tips in hover), 2.5 m tall in hover.

```bash
pip install cadquery pyvista     # pyvista only for render.py (needs libosmesa6 headless)
python3 a1_airframe.py           # writes out/*.step and out/*.stl
python3 render.py                # writes out/*.png
```
