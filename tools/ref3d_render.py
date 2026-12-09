"""Turntable pictures of the meshes TripoSR made from the official reference picture (run by ref3d-test.yml).
python tools/ref3d_render.py out/ref3d   (needs bpy; reads */0/mesh.obj, writes *_views.png)"""
import glob
import math
import os
import sys

import bpy
from mathutils import Vector

root = sys.argv[1]
for obj_path in sorted(glob.glob(os.path.join(root, "*", "0", "mesh.obj"))):
    name = obj_path.split(os.sep)[-3]
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.wm.obj_import(filepath=obj_path)
    o = bpy.context.selected_objects[0]
    bpy.context.view_layer.objects.active = o
    bpy.ops.object.shade_smooth()
    m = bpy.data.materials.new("vc"); m.use_nodes = True
    nt = m.node_tree; b = nt.nodes["Principled BSDF"]; b.inputs["Roughness"].default_value = 0.6
    if o.data.color_attributes:
        ca = nt.nodes.new("ShaderNodeVertexColor"); ca.layer_name = o.data.color_attributes[0].name
        nt.links.new(ca.outputs["Color"], b.inputs["Base Color"])
    o.data.materials.clear(); o.data.materials.append(m)
    # stand it up, centre it, height 2
    dims = o.dimensions; k = 2.0 / max(dims)
    o.scale = (k, k, k); bpy.ops.object.transform_apply(scale=True)
    bb = [o.matrix_world @ Vector(c) for c in o.bound_box]
    cz = min(v.z for v in bb); cx = sum(v.x for v in bb) / 8; cy = sum(v.y for v in bb) / 8
    o.location = (-cx, -cy, -cz)
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"; sc.cycles.samples = 24; sc.view_settings.view_transform = "AgX"
    sc.render.resolution_x, sc.render.resolution_y = 600, 800
    w = bpy.data.worlds.new("w"); sc.world = w; w.use_nodes = True; w.node_tree.nodes["Background"].inputs[1].default_value = 1.2
    bpy.ops.object.light_add(type="SUN", rotation=(math.radians(45), 0, math.radians(-30))); bpy.context.object.data.energy = 3
    bpy.ops.object.camera_add(); cam = bpy.context.object; sc.camera = cam; cam.data.lens = 60
    paths = []
    for i, yaw in enumerate((0, 45, 90, 180)):
        a = math.radians(yaw)
        cam.location = (6 * math.sin(a), -6 * math.cos(a), 1.2)
        cam.rotation_euler = (Vector((0, 0, 1.0)) - cam.location).to_track_quat("-Z", "Y").to_euler()
        p = os.path.join(root, f"{name}_{i}.png"); sc.render.filepath = p; bpy.ops.render.render(write_still=True); paths.append(p)
    os.system("ffmpeg -y -loglevel error " + " ".join(f"-i {p}" for p in paths) + f" -filter_complex hstack=inputs=4 {os.path.join(root, name + '_views.png')}")
    print("views:", name)
