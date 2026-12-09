"""Turns the TripoSR meshes (ref3d-test release: munna_mesh.obj, mama_mesh.obj) into studio/cast3d/assets/<key>.blend:
upright and facing the camera, 1.15 tall, feet on the ground, centred, reduced to about 60k triangles, vertex-colour
material. python -I tools/prepare_scans.py <folder with munna_mesh.obj and mama_mesh.obj>"""
import math
import os
import sys

import bpy
from mathutils import Vector

src = sys.argv[-1]
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
out_dir = os.path.join(ROOT, "studio", "cast3d", "assets")
os.makedirs(out_dir, exist_ok=True)
for key in ("munna", "mama"):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.wm.obj_import(filepath=os.path.join(src, f"{key}_mesh.obj"), forward_axis="NEGATIVE_Y", up_axis="Z")
    o = bpy.context.selected_objects[0]
    o.name = key + "_scan"
    bpy.context.view_layer.objects.active = o
    o.rotation_euler = (0, 0, math.radians(-90))  # TripoSR looks along +X; turn it to face the camera (-Y)
    bpy.ops.object.transform_apply(rotation=True)
    k = 1.15 / o.dimensions.z
    o.scale = (k, k, k)
    bpy.ops.object.transform_apply(scale=True)
    bb = [Vector(c) for c in o.bound_box]
    for v in o.data.vertices:
        v.co -= Vector((sum(b.x for b in bb) / 8, sum(b.y for b in bb) / 8, min(b.z for b in bb)))
    n0 = len(o.data.polygons)
    if n0 > 60000:
        md = o.modifiers.new("dec", "DECIMATE"); md.ratio = 60000 / n0
        bpy.ops.object.modifier_apply(modifier="dec")
    bpy.ops.object.shade_smooth()
    m = bpy.data.materials.new(key + "_scan"); m.use_nodes = True
    nt = m.node_tree; b = nt.nodes["Principled BSDF"]
    b.inputs["Roughness"].default_value = 0.55
    b.inputs["Subsurface Weight"].default_value = 0.05
    ca = nt.nodes.new("ShaderNodeVertexColor"); ca.layer_name = o.data.color_attributes[0].name
    nt.links.new(ca.outputs["Color"], b.inputs["Base Color"])
    o.data.materials.clear(); o.data.materials.append(m)
    o.data.name = key + "_scan"
    print(key, "faces", n0, "->", len(o.data.polygons), "dims", tuple(round(x, 3) for x in o.dimensions))
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(out_dir, key + ".blend"), compress=True)
