import bpy, sys, math, os, random
sys.path.insert(0, os.path.dirname(__file__))
from mathutils import Vector
bpy.ops.wm.read_factory_settings(use_empty=True)
import build_cast as B
out = sys.argv[sys.argv.index("--")+1]
mu = B.build("munna", B.MUNNA); ma = B.build("mama", B.MAMA)
mu.rig.location = (-0.36, 0, 0); mu.rig.rotation_euler = (0, 0, math.radians(14))
ma.rig.location = (0.36, 0.05, 0); ma.rig.rotation_euler = (0, 0, math.radians(-14))
def lift(rig, bone, deg):
    pb = rig.pose.bones[bone]; pb.rotation_mode = "XYZ"; best = None
    for sgn in (1, -1):
        pb.rotation_euler = (math.radians(deg)*sgn, 0, 0); bpy.context.view_layer.update()
        z = (rig.matrix_world @ pb.tail).z
        if best is None or (z > best[1] if deg > 0 else z < best[1]): best = (sgn, z)
    pb.rotation_euler = (math.radians(deg)*best[0], 0, 0); bpy.context.view_layer.update()
for r in (mu.rig, ma.rig):
    lift(r, "upper_arm.R", -38); lift(r, "forearm.R", -8)
lift(mu.rig, "upper_arm.L", -38)
lift(ma.rig, "upper_arm.L", 75); lift(ma.rig, "forearm.L", 40)   # Mama waves
mu.rig.pose.bones["head"].rotation_mode = "XYZ"; mu.rig.pose.bones["head"].rotation_euler = (0, math.radians(-6), 0)
M = B.mat
sc = bpy.context.scene
# garden set: grass, sandy path, picket fence, flowers, trees, house wall
bpy.ops.mesh.primitive_plane_add(size=40); bpy.context.object.data.materials.append(M("grass", "#6CC24A", 0.9))
bpy.ops.mesh.primitive_plane_add(size=1, location=(0, 3, 0.002)); p = bpy.context.object; p.scale = (1.6, 12, 1); p.data.materials.append(M("path", "#E3C79A", 0.95))
rng = random.Random(3)
for i in range(-14, 15):
    x = i * 0.32
    if abs(x) < 0.9: continue
    bpy.ops.mesh.primitive_cube_add(size=1, location=(x, 2.2, 0.42)); o = bpy.context.object; o.scale = (0.12, 0.05, 0.84)
    o.modifiers.new("b", "BEVEL").width = 0.02; o.data.materials.append(M("wood", "#D9A066", 0.7))
for side in (-1, 1):
    for z in (0.3, 0.62):
        bpy.ops.mesh.primitive_cube_add(size=1, location=(side*2.6, 2.17, z)); o = bpy.context.object; o.scale = (3.4, 0.04, 0.08); o.data.materials.append(M("wood", "#D9A066", 0.7))
cols = ("#FF5FA2", "#FFD23F", "#B07CFF", "#FF8A3D", "#FFFFFF", "#FF4D6D")
for i in range(140):
    x = rng.uniform(-4.5, 4.5); y = rng.uniform(1.6, 2.15) if rng.random() < 0.6 else rng.uniform(-1.2, 1.5)
    if abs(x) < 1.0 and y < 1.7: continue
    bpy.ops.mesh.primitive_uv_sphere_add(radius=0.05, location=(x, y, rng.uniform(0.08, 0.3)), segments=10, ring_count=6)
    o = bpy.context.object; o.scale = (1, 1, 0.6); o.data.materials.append(M("fl"+str(i % 6), cols[i % 6], 0.5))
    bpy.ops.mesh.primitive_uv_sphere_add(radius=0.09, location=(x, y + 0.02, 0.05), segments=10, ring_count=6)
    o = bpy.context.object; o.scale = (1, 1, 0.7); o.data.materials.append(M("leaf", "#3E9A3A", 0.8))
for (x, y, h) in ((-3.2, 4.5, 2.8), (3.4, 3.8, 3.2), (5.5, 7, 3.6), (-6, 8, 3.4)):
    bpy.ops.mesh.primitive_cylinder_add(radius=0.14, depth=h*0.6, location=(x, y, h*0.3)); bpy.context.object.data.materials.append(M("bark", "#7A5132", 0.85))
    for k in range(6):
        bpy.ops.mesh.primitive_ico_sphere_add(radius=h*rng.uniform(0.2, 0.28), subdivisions=3, location=(x + rng.uniform(-0.5, 0.5), y + rng.uniform(-0.3, 0.3), h*rng.uniform(0.62, 0.9)))
        o = bpy.context.object; bpy.ops.object.shade_smooth(); o.data.materials.append(M("lv"+str(k % 3), ("#3F9E43", "#58B84E", "#2F8A3B")[k % 3], 0.8))
bpy.ops.mesh.primitive_cube_add(size=1, location=(-4.2, 4.5, 1.4)); o = bpy.context.object; o.scale = (3.5, 2.5, 2.8); o.data.materials.append(M("house", "#F2D2A9", 0.9))
bpy.ops.mesh.primitive_cube_add(size=1, location=(-3.3, 3.24, 1.5)); o = bpy.context.object; o.scale = (0.9, 0.04, 0.8); o.data.materials.append(M("win", "#7FB7E6", 0.15))
# sky + lights
w = bpy.data.worlds.new("w"); sc.world = w; w.use_nodes = True; nt = w.node_tree
sky = nt.nodes.new("ShaderNodeTexSky")
try: sky.sky_type = "MULTIPLE_SCATTERING"
except Exception:
    try: sky.sky_type = "NISHITA"
    except Exception: pass
try: sky.sun_elevation = math.radians(35); sky.sun_rotation = math.radians(200)
except Exception: pass
nt.links.new(sky.outputs["Color"], nt.nodes["Background"].inputs["Color"]); nt.nodes["Background"].inputs["Strength"].default_value = 0.35
bpy.ops.object.light_add(type="SUN", rotation=(math.radians(50), 0, math.radians(-30))); s_ = bpy.context.object; s_.data.energy = 3.2; s_.data.angle = math.radians(6); s_.data.color = (1, 0.95, 0.86)
def area(loc, e, size, col, tgt):
    bpy.ops.object.light_add(type="AREA", location=loc); l = bpy.context.object; l.data.energy = e; l.data.size = size; l.data.color = col
    l.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
area((-2.2, -3.2, 2.4), 260, 2.5, (1, 0.93, 0.85), (0, 0, 0.7))
area((1.6, 2.0, 2.2), 180, 1.5, (0.85, 0.92, 1), (0, 0, 0.9))
bpy.ops.object.camera_add(location=(0.15, -3.3, 0.78)); cam = bpy.context.object; sc.camera = cam; cam.data.lens = 40
cam.rotation_euler = (Vector((0, 0, 0.62)) - cam.location).to_track_quat("-Z", "Y").to_euler()
cam.data.dof.use_dof = True; cam.data.dof.focus_distance = 3.3; cam.data.dof.aperture_fstop = 4.0
sc.render.engine = "CYCLES"; sc.cycles.samples = 64; sc.cycles.use_denoising = True
sc.view_settings.view_transform = "AgX"; sc.view_settings.look = "AgX - Punchy"
sc.render.resolution_x, sc.render.resolution_y = 1600, 900
sc.render.filepath = out; bpy.ops.render.render(write_still=True)
