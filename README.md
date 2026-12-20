# Workcell Parts

**Parametric industrial components for robot manipulation.** Download a part, inspect its collision geometry, or change the dimensions and generate a new variant.

![A blue slotted angle bracket, keyed connector housings, sealed bearings, turned spacers and locating pins rendered from the included GLBs](docs/workcell.jpg)

[Explore 28 parts in 3D](https://arpitg1304.github.io/workcell-parts/) · [Download files](assets/) · [Machine-readable catalog](assets/catalog.json) · [Part definitions](parts.py) · [Fit tests](tests/test_parts.py)

Try a 7.8 mm pin in an 8 mm spacer. Then swap it for an 8.2 mm pin. Both look plausible on screen. In MuJoCo, one clears the opening and the other hits the rim.

## Pick a part

| Family | Dimensions in mm | Example | Intended use |
|---|---|---|---|
| Turned spacers | 8, 10, 12 bore | [16 × 8 × 12](assets/spacer-16-8-12/) | Pick by the upper land and slide over a pin |
| Sealed bearings | 22, 26, 32 outside diameter | [32 × 12 × 10](assets/bearing-32-12-10/) | Seat a ring with a clear center |
| Locating pins | 7.8 to 12.2 diameter, 32 long | [7.8 × 32](assets/pin-78-32/) | Test positive and negative clearance |
| Keyed housings | 2 × 2, 2 × 3, 2 × 4 contacts | [Eight contacts](assets/socket-2x4/) | Orient a keyed part for kitting |
| Angle brackets | 36 or 48 wide, 30 high | [48 × 30](assets/angle-48-30/) | Handle an asymmetric load by its upright |
| Square pegs | 5, 10, 15, 20 across flats | [10 × 32](assets/square-peg-10-32/) | Rotate a peg to align its faces |
| Square guides | 5.2, 10.2, 15.2, 20.2 opening | [10.2 opening](assets/square-guide-10/) | Check lateral and angular alignment |
| Flanged bushings | 8, 10, 12 bore | [10 × 16 × 10](assets/bushing-10-16-10/) | Grip the flange and probe the shoulder |

Each directory contains **model.step** for CAD, **visual.glb** with PBR materials and **collision.xml** with a free MuJoCo body, explicit inertia and compound contact geometry. The files are ready to use without running the generator.

## Try a matched pair

Open the [10 mm square peg](https://arpitg1304.github.io/workcell-parts/#square-peg-10-32) and follow **View matching square guide**. The opening measures 10.2 mm, leaving 0.1 mm on each side when centered. A quarter turn still fits. At 45°, the peg spans about 14.14 mm across the opening and hits the rim. In the catalog, follow `features.mate_id` in either direction.

The four peg widths come from the [NIST insertion taskboard study, p. 6](https://tsapps.nist.gov/publication/get_pdf.cfm?pub_id=923756#page=6). The individual guides, 32 mm peg length and clearances are project choices. The [flanged bushings](https://arpitg1304.github.io/workcell-parts/#bushing-10-16-10) use the stepped profile and nominal dimensions described in the [SKF solid bronze bushing table, p. 26](https://cdn.skfmediahub.skf.com/api/public/0901d19680090e01/pdf_preview_medium/0901d19680090e01_pdf_preview_medium.pdf#page=26). The models use simplified edge breaks and an assumed bronze density of 8,800 kg/m³.

## Inspect in the browser

[Open the 48 × 30 angle bracket in 3D](https://arpitg1304.github.io/workcell-parts/#angle-48-30). Drag to orbit, scroll to zoom and switch between **Visual**, **Collision** and **Grasp**. The orange pads mark a candidate grasp. Select another part and copy the URL to share it.

### Run locally

In a clone of this repository with Node.js, npm and Python 3 installed, run

```sh
npm ci
npm run preview
```

Open [the local inspector](http://127.0.0.1:8041/#bearing-32-12-10). The viewer loads Three.js locally.

## Run a contact check

With Python 3.12 and [uv](https://docs.astral.sh/uv/), run the tests against the included assets.

```sh
uv venv --python 3.12
uv pip install -r requirements.txt
.venv/bin/python -m unittest discover -s tests -v
```

The tests load STEP solids and GLB meshes, check their bounds, compile each MJCF model and probe the two contact surfaces of each candidate grasp. For all nine circular bores, MuJoCo checks 25 axial positions with a centered pin 0.2 mm smaller than the bore. A pin 0.2 mm larger or a 0.35 mm radial offset must produce contact.

The square tests sweep each matched pair at 0° and 90°, check lateral offsets of 0.08 and 0.12 mm, and verify contact at 45°. A separate probe checks the underside of each bushing flange.

These are static collision checks. A successful pick, insertion under load or transfer to hardware requires separate testing.

## Build a variant

Edit the dimensions in [catalog()](parts.py), then run `.venv/bin/python generate.py` and the tests above. Keep distinct IDs for parts with different fit or grasp geometry. The [README render](tools/render.py) optionally uses Blender's Python module.

### Coordinates and assumptions

- STEP and Python dimensions use millimeters. The catalog and MJCF use SI units with +Z up and the origin on the support plane. The GLB uses meters and +Y up. Map catalog coordinates to GLB as `(x, z, -y)`.
- Box sizes are full extents in JSON and half extents in MJCF. Box yaw is about +Z. Inertia at the center of mass follows MuJoCo order `xx yy zz xy xz yz`. Rotational symmetry order zero means continuous symmetry.
- Each candidate gives a closing axis, approach direction, center and span. Check finger clearance, reachability and stability with your robot.
- Mass and inertia come from modeled volumes and assumed densities. Contact parameters inherit MuJoCo defaults. Bearing interiors approximate mass with a rigid annulus. There is no rolling joint.
- Round pins and rings use 32 tangent boxes per cylindrical section. Each flanged bushing uses two sections. Their outer corners can extend up to 0.49% beyond the nominal radius. The spacer waist and chamfers are visual details. Housing cavities and bracket slots are filled for collision. Use the catalog's per-part limitations before selecting a task.

## License

[Apache-2.0](LICENSE) covers the original source, models, exported assets, metadata and project imagery. These are generic designs for simulation. Dimensions and material properties are illustrative. No vendor certification or manufacturing tolerances are implied.
