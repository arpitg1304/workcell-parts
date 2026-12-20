"""Build STEP, GLB, MJCF and the machine-readable manifest from one source."""

import json
from pathlib import Path
import xml.etree.ElementTree as ET
import numpy as np
import trimesh as tm
import cadquery as cq
from parts import MATERIALS, catalog


def vec(values):
    return " ".join(f"{x:.12g}" for x in values)


def emit(p, root):
    dest = root / p.id
    dest.mkdir(parents=True, exist_ok=True)
    shapes = [solid for name, solid in p.solids]
    shape = cq.Compound.makeCompound(shapes)
    bounds = shape.BoundingBox()
    scene = tm.Scene()
    masses, centers = [], []
    for i, (name, solid) in enumerate(p.solids):
        assert solid.isValid() and solid.Volume() > 0
        color, metal, rough, density = MATERIALS[name]
        masses.append(solid.Volume() * 1e-9 * density)
        centers.append(np.array(solid.Center().toTuple()) / 1000)
        points, faces = solid.tessellate(0.015, 0.11)
        mesh = tm.Trimesh(np.array([v.toTuple() for v in points]) / 1000, faces)
        assert mesh.is_volume, (p.id, i)
        mesh = tm.graph.smooth_shade(mesh, angle=0.39, facet_minarea=None)
        mesh.metadata.clear()
        rgb = np.array(list(bytes.fromhex(color))) / 255
        linear = np.where(rgb <= 0.04045, rgb / 12.92, ((rgb + 0.055) / 1.055) ** 2.4)
        mat = tm.visual.material.PBRMaterial(
            name=name,
            baseColorFactor=np.append(linear, 1.0),
            metallicFactor=metal,
            roughnessFactor=rough,
        )
        mesh.visual = tm.visual.TextureVisuals(material=mat)
        # Standard glTF frame from right-handed Z up.
        mesh.apply_transform(tm.transformations.rotation_matrix(-np.pi / 2, [1, 0, 0]))
        scene.add_geometry(mesh, geom_name=f"{name}-{i}", node_name=f"{name}-{i}")
    scene.export(dest / "visual.glb", include_normals=True)
    cq.exporters.export(shape, str(dest / "model.step"))
    mass = sum(masses)
    com = np.average(centers, weights=masses, axis=0)
    inertia = np.zeros((3, 3))
    for solid, m, c in zip(shapes, masses, centers):
        offset = c - com
        inertia += m * (
            np.array(cq.Shape.matrixOfInertia(solid)) * 1e-6 / solid.Volume()
            + np.eye(3) * offset.dot(offset)
            - np.outer(offset, offset)
        )
    moments = inertia[[0, 1, 2, 0, 0, 1], [0, 1, 2, 1, 2, 2]]
    model = ET.Element("mujoco", model=p.id)
    ET.SubElement(model, "compiler", angle="radian")
    world = ET.SubElement(model, "worldbody")
    body = ET.SubElement(world, "body", name=p.id)
    ET.SubElement(body, "freejoint")
    ET.SubElement(
        body, "inertial", mass=str(mass), pos=vec(com), fullinertia=vec(moments)
    )
    for box in p.boxes:
        ET.SubElement(
            body,
            "geom",
            type="box",
            pos=vec(box["center_m"]),
            size=vec(np.array(box["size_m"]) / 2),
            euler=vec([0, 0, box["yaw_rad"]]),
        )
    ET.indent(model)
    ET.ElementTree(model).write(dest / "collision.xml")
    return dict(
        id=p.id,
        family=p.family,
        features=p.features,
        symmetry_order_z=p.symmetry,
        bounds_m=[
            [getattr(bounds, axis + side) / 1000 for axis in "xyz"]
            for side in ("min", "max")
        ],
        candidate_grasp=dict(
            center_m=(np.array(p.center) / 1000).tolist(),
            approach=[0, 0, -1],
            closing=[1, 0, 0],
            span_m=p.grip / 1000,
        ),
        mass_kg=mass,
        com_m=com.tolist(),
        inertia_kg_m2=moments.tolist(),
        collision_boxes=p.boxes,
        limitations=p.limitation,
        triangles=len(scene.triangles),
    )


if __name__ == "__main__":
    root = Path(__file__).resolve().parent / "assets"
    records = []
    for part in catalog():
        print(part.id, flush=True)
        records.append(emit(part, root))
    (root / "catalog.json").write_text(
        json.dumps({"version": 1, "parts": records}, indent=2) + "\n"
    )
