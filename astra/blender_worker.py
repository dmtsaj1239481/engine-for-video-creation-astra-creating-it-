"""Executed inside background Blender, receiving scene data only on stdin."""

import base64
import json
import math
from pathlib import Path
import sys

import bpy
import numpy as np
from mathutils import Matrix, Vector

# A right-handed basis change. Keep all meshes in model space for linked editing.
TO_BLENDER = Matrix(((1, 0, 0, 0), (0, 0, -1, 0), (0, 1, 0, 0), (0, 0, 0, 1)))


def create(name, data):
    obj = bpy.data.objects.new(name, data)
    bpy.context.scene.collection.objects.link(obj)
    return obj


def setup(width, height, samples):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = samples
    scene.cycles.max_bounces = 4
    scene.cycles.diffuse_bounces = 2
    scene.cycles.glossy_bounces = 2
    scene.cycles.sample_clamp_indirect = 3
    scene.cycles.use_denoising = False
    try:
        scene.cycles.denoiser = "OPENIMAGEDENOISE"
        scene.cycles.use_denoising = True
    except TypeError:
        pass  # Some Linux distributions build Cycles without OpenImageDenoise.
    scene.render.resolution_percentage = 100
    scene.render.resolution_x = width
    scene.render.resolution_y = height
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGB"
    scene.render.image_settings.compression = 15
    scene.render.use_persistent_data = True
    scene.view_settings.view_transform = "AgX"
    scene.view_settings.look = "AgX - Medium High Contrast"
    scene.world = bpy.data.worlds.new("Skylight")
    scene.world.use_nodes = True
    bg = scene.world.node_tree.nodes.get("Background")
    bg.inputs["Color"].default_value = (0.49, 0.70, 1.0, 1.0)
    bg.inputs["Strength"].default_value = 0.68
    # Tint only camera rays so the backdrop can vary without shifting the light.
    tree = scene.world.node_tree
    coord = tree.nodes.new("ShaderNodeTexCoord")
    split = tree.nodes.new("ShaderNodeSeparateXYZ")
    ramp = tree.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.16
    ramp.color_ramp.elements[0].color = (0.18, 0.54, 0.93, 1)
    ramp.color_ramp.elements[1].position = 0.76
    ramp.color_ramp.elements[1].color = (1, 0.82, 0.59, 1)
    rays = tree.nodes.new("ShaderNodeLightPath")
    mix = tree.nodes.new("ShaderNodeMixRGB")
    mix.inputs[1].default_value = (0.49, 0.70, 1, 1)
    tree.links.new(coord.outputs["Generated"], split.inputs[0])
    density = tree.nodes.new("ShaderNodeMath")
    density.operation = "ABSOLUTE"
    tree.links.new(split.outputs["Z"], density.inputs[0])
    tree.links.new(density.outputs[0], ramp.inputs[0])
    tree.links.new(rays.outputs["Is Camera Ray"], mix.inputs[0])
    tree.links.new(ramp.outputs[0], mix.inputs[2])
    tree.links.new(mix.outputs[0], bg.inputs["Color"])
    for name, position, tint, energy, angle in (
        ("Apricot key", (-4, -5, 7), (1, 0.84, 0.65), 3.8, 10),
        ("Cool rim", (3, 5, 4), (0.64, 0.83, 1), 2.1, 16),
    ):
        lamp = bpy.data.lights.new(name, "SUN")
        lamp.color = tint
        lamp.energy = energy
        lamp.angle = math.radians(angle)
        obj = create(name, lamp)
        obj.location = position
        obj.rotation_euler = Vector(position).to_track_quat("Z", "Y").to_euler()
    scene.camera = create("Director", bpy.data.cameras.new("Portrait lens"))
    scene.camera.data.sensor_fit = "VERTICAL"
    scene.camera.data.clip_start = 0.01
    scene.camera.data.clip_end = 10000
    return scene


def set_camera(camera, pose):
    eye = Vector(pose["eye"])
    back = (eye - Vector(pose["target"])).normalized()
    right = Vector(pose["up"]).cross(back).normalized()
    up = back.cross(right).normalized()
    transform = Matrix((right, up, back)).transposed().to_4x4()
    transform.translation = eye
    camera.matrix_world = TO_BLENDER @ transform
    camera.data.lens = camera.data.sensor_height / (2 * math.tan(math.radians(pose["fov"]) / 2))


def geometry(name, packed):
    verts = np.frombuffer(base64.b64decode(packed), dtype="<f4").reshape(-1, 3, 6)
    a, b, c = verts[:, 0, :3], verts[:, 1, :3], verts[:, 2, :3]
    crosses = np.cross(b - a, c - a)
    directions = (crosses * verts[:, :, 3:].mean(axis=1)).sum(axis=1)
    verts = np.where((directions < 0)[:, None, None], verts[:, ::-1], verts)
    verts = verts[np.linalg.norm(crosses, axis=1) > 1e-12].reshape(-1, 6)
    points, indices = np.unique(verts[:, :3], axis=0, return_inverse=True)
    data = bpy.data.meshes.new(name)
    data.from_pydata(points.tolist(), [], indices.reshape(-1, 3).tolist())
    data.update()
    data.polygons.foreach_set("use_smooth", np.ones(len(data.polygons), dtype=bool))
    data.normals_split_custom_set(verts[:, 3:].tolist())
    return data


def material(rgb):
    name = "%02X%02X%02X" % tuple(rgb)
    current = bpy.data.materials.get(name)
    if current:
        return current
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True

    def linear(byte):
        x = byte / 255
        return x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4

    color = (*map(linear, rgb), 1.0)
    mat.diffuse_color = color
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = color
    bsdf.inputs["Roughness"].default_value = 0.56
    return mat


def main():
    folder, width, height, samples, save = sys.argv[sys.argv.index("--") + 1 :]
    folder = Path(folder)
    scene = setup(int(width), int(height), int(samples))
    if not scene.cycles.use_denoising:
        print("ASTRA_NO_OIDN", flush=True)
    geometries, pool = {}, {}
    basis = create("Astra basis", None)
    basis.matrix_world = TO_BLENDER
    for line in sys.stdin:
        packet = json.loads(line)
        set_camera(scene.camera, packet["camera"])
        for key, data in packet["geometries"].items():
            geometries[key] = geometry(key, data)
        count = {}
        for key, flat, rgb in packet["instances"]:
            index = count.get(key, 0)
            count[key] = index + 1
            objects = pool.setdefault(key, [])
            mat = material(rgb)
            if index >= len(objects):
                mesh = geometries[key]
                if not mesh.materials:
                    mesh.materials.append(mat)
                obj = create(key, mesh)
                obj.parent = basis
                obj.material_slots[0].link = "OBJECT"
                objects.append(obj)
            obj = objects[index]
            obj.hide_render = False
            obj.material_slots[0].material = mat
            # A Blender object decomposes matrix_world into TRS and drops shear.
            # Preserve arbitrary affine triangle bases via the parent offset.
            transform = Matrix([flat[i : i + 4] for i in range(0, 16, 4)])
            if key == "tri" or not transform.to_3x3().is_orthogonal_axis_vectors:
                obj.matrix_basis = Matrix.Identity(4)
                obj.matrix_parent_inverse = transform
            else:
                obj.matrix_parent_inverse = Matrix.Identity(4)
                obj.matrix_basis = transform
        for key, objects in pool.items():
            for obj in objects[count.get(key, 0) :]:
                obj.hide_render = True
        if int(save):
            scene.render.filepath = "//beauty.png"
            bpy.ops.wm.save_as_mainfile(filepath=str(folder / "scene.blend"), compress=True)
        scene.render.filepath = str(folder / "frame.png")
        bpy.ops.render.render(write_still=True)
        print("ASTRA_RENDER_OK", flush=True)


if __name__ == "__main__":
    main()
