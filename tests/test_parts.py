import json
from pathlib import Path
import unittest
import xml.etree.ElementTree as ET

import cadquery as cq
import mujoco as mj
import numpy as np
import trimesh as tm


ROOT = Path(__file__).resolve().parents[1] / "assets"
PARTS = json.loads((ROOT / "catalog.json").read_text())["parts"]


def body(part_id):
    return ET.parse(ROOT / part_id / "collision.xml").find("worldbody/body")


def pair(part, other):
    root = ET.fromstring('<mujoco><compiler angle="radian"/><worldbody/></mujoco>')
    fixed = body(part["id"])
    fixed.remove(fixed.find("freejoint"))
    root.find("worldbody").extend([fixed, other])
    model = mj.MjModel.from_xml_string(ET.tostring(root, encoding="unicode"))
    data = mj.MjData(model)

    def touches(x, y, z, yaw=0):
        data.qpos[3:7] = np.cos(yaw / 2), 0, 0, np.sin(yaw / 2)
        data.qpos[:3] = x, y, z
        mj.mj_forward(model, data)
        return data.ncon > 0

    return touches


class PartChecks(unittest.TestCase):
    def test_formats(self):
        self.assertEqual(len(PARTS), len(set(p["id"] for p in PARTS)))
        for p in PARTS:
            folder = ROOT / p["id"]
            with self.subTest(id=p["id"]):
                shape = cq.importers.importStep(str(folder / "model.step")).val()
                self.assertTrue(shape.isValid())
                bounds = np.array(p["bounds_m"])
                bb = shape.BoundingBox()
                np.testing.assert_allclose(
                    np.array([bb.xlen, bb.ylen, bb.zlen]) / 1000,
                    bounds[1] - bounds[0],
                    atol=1e-6,
                )
                scene = tm.load_scene(folder / "visual.glb")
                gltf = bounds[:, [0, 2, 1]].copy()
                gltf[:, 2] = -gltf[::-1, 2].copy()
                np.testing.assert_allclose(scene.bounds, gltf, atol=2e-5)
                self.assertEqual(len(scene.triangles), p["triangles"])
                for mesh in scene.geometry.values():
                    mesh.merge_vertices(merge_norm=True)
                    self.assertTrue(mesh.is_volume)
                model = mj.MjModel.from_xml_path(str(folder / "collision.xml"))
                self.assertEqual(model.ngeom, len(p["collision_boxes"]))
                self.assertLessEqual(model.ngeom, 64)
                self.assertAlmostEqual(model.body_mass[1], p["mass_kg"])
                self.assertTrue((model.body_inertia[1] > 0).all())
                np.testing.assert_allclose(model.body_ipos[1], p["com_m"], atol=1e-8)

    def test_insertion_sweep(self):
        for p in PARTS:
            if "bore_m" not in p["features"]:
                continue
            nominal = round(p["features"]["bore_m"] * 10000)
            with self.subTest(id=p["id"]):
                go = pair(p, body(f"pin-{nominal - 2}-32"))
                stop = pair(p, body(f"pin-{nominal + 2}-32"))
                height = p["bounds_m"][1][2]
                for z in np.linspace(height + 0.001, -0.001, 25):
                    self.assertFalse(go(0, 0, z))
                self.assertFalse(stop(0, 0, height + 0.001))
                self.assertTrue(stop(0, 0, height / 2))
                self.assertTrue(go(0.00035, 0, height / 2))

    def test_grasp_span(self):
        # Two small independent finger pads probe opposing collision surfaces.
        pad = ET.fromstring(
            '<body><freejoint/><geom type="box" size=".001 .001 .001"/></body>'
        )
        for p in PARTS:
            with self.subTest(id=p["id"]):
                test = pair(p, pad)
                grasp = p["candidate_grasp"]
                x, y, z = grasp["center_m"]
                half = grasp["span_m"] / 2
                for sign in (-1, 1):
                    self.assertFalse(test(x + sign * (half + 0.0012), y, z))
                    self.assertTrue(test(x + sign * (half + 0.0008), y, z))

    def test_square_alignment(self):
        by_id = {p["id"]: p for p in PARTS}
        guides = [p for p in PARTS if p["family"] == "square-guide"]
        self.assertEqual(len(guides), 4)
        for guide in guides:
            with self.subTest(id=guide["id"]):
                peg = by_id[guide["features"]["mate_id"]]
                self.assertEqual(peg["features"]["mate_id"], guide["id"])
                side = peg["features"]["side_m"]
                self.assertAlmostEqual(guide["features"]["opening_m"] - side, 0.0002)
                touches = pair(guide, body(peg["id"]))
                height = guide["bounds_m"][1][2]
                for yaw in (0, np.pi / 2):
                    for z in np.linspace(height + 0.001, -0.001, 25):
                        self.assertFalse(touches(0, 0, z, yaw))
                self.assertFalse(touches(0.00008, 0, 0, 0))
                self.assertTrue(touches(0, 0.00012, 0, 0))
                self.assertFalse(touches(0, 0, height + 0.001, np.pi / 4))
                self.assertTrue(touches(0, 0, height / 2, np.pi / 4))

    def test_flange_shoulder(self):
        probe = ET.fromstring(
            '<body><freejoint/><geom type="box" size=".00025 .00025 .00025"/></body>'
        )
        for p in PARTS:
            if p["family"] != "flanged-bushing":
                continue
            with self.subTest(id=p["id"]):
                features = p["features"]
                shoulder = p["bounds_m"][1][2] - features["flange_thickness_m"]
                x = (features["barrel_m"] + features["flange_m"]) / 4
                touches = pair(p, probe)
                self.assertFalse(touches(x, 0, shoulder - 0.0004))
                self.assertTrue(touches(x, 0, shoulder - 0.0001))
