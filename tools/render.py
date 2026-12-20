"""Optional README image. Run from repository root with bpy 4.5."""

from pathlib import Path
import bpy
from mathutils import Vector

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.render.engine = "CYCLES"
scene.cycles.samples = 48
scene.cycles.use_denoising = True
scene.render.resolution_x, scene.render.resolution_y = 1540, 840
scene.render.image_settings.file_format = "JPEG"
scene.render.image_settings.quality = 94
scene.render.filepath = str(Path("docs/workcell.jpg").resolve())
scene.world = bpy.data.worlds.new("Studio")
scene.world.color = (0.19, 0.225, 0.28)
scene.view_settings.look = "AgX - Medium High Contrast"

items = [
    ("angle-48-30", -40, 14, -0.18),
    ("socket-2x4", 2, 17, 2.86),
    ("bearing-32-12-10", -15, -19, 0),
    ("bearing-26-10-8", 17, -18, 0),
    ("spacer-20-10-16", 47, -13, 0),
    ("spacer-16-8-12", 49, 12, 0),
    ("pin-78-32", 24, 15, 0),
    ("pin-98-32", 34, 15, 0),
    ("socket-2x2", -49, -19, -0.16),
]
for name, x, y, angle in items:
    bpy.ops.object.select_all(action="DESELECT")
    bpy.ops.import_scene.gltf(
        filepath=str(Path("assets", name, "visual.glb").resolve())
    )
    for obj in bpy.context.selected_objects:
        if obj.parent is None:
            obj.scale *= 100
            obj.location = (x / 10, y / 10, 0)
            obj.rotation_mode = "XYZ"
            obj.rotation_euler.z += angle

bpy.ops.mesh.primitive_plane_add(size=100, location=(0, 0, -0.003))
base = bpy.data.materials.new("Graphite")
base.use_nodes = True
shader = base.node_tree.nodes.get("Principled BSDF")
shader.inputs["Base Color"].default_value = (0.035, 0.052, 0.072, 1)
shader.inputs["Roughness"].default_value = 0.49
bpy.context.object.data.materials.append(base)


def aim(target):
    obj = bpy.context.object
    obj.rotation_euler = (
        (Vector(target) - obj.location).to_track_quat("-Z", "Y").to_euler()
    )


for pos, power, width, height, color in [
    ((-6, -4, 11), 1700, 9, 6, (1, 0.93, 0.82)),
    ((3, 9, 7), 1850, 12, 3, (0.72, 0.85, 1)),
    ((10, -3, 4), 820, 2, 9, (0.87, 0.92, 1)),
    ((-9, 4, 2), 430, 1.5, 7, (1, 1, 1)),
]:
    bpy.ops.object.light_add(type="AREA", location=pos)
    lamp = bpy.context.object.data
    lamp.shape, lamp.energy, lamp.size, lamp.size_y, lamp.color = (
        "RECTANGLE",
        power,
        width,
        height,
        color,
    )
    aim((0, 0, 0))
bpy.ops.object.camera_add(location=(4, -26, 21))
scene.camera = bpy.context.object
scene.camera.data.type = "ORTHO"
scene.camera.data.ortho_scale = 15.7
aim((0, 0, 1.52))
bpy.ops.render.render(write_still=True)
