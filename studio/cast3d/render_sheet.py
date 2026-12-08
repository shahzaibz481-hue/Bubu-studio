import bpy, sys, math, os
sys.path.insert(0, os.path.dirname(__file__))
from mathutils import Vector
bpy.ops.wm.read_factory_settings(use_empty=True)
import build_cast as B
who = sys.argv[sys.argv.index("--")+1]; out = sys.argv[sys.argv.index("--")+2]
d = B.MUNNA if who == "munna" else B.MAMA
c = B.build(who, d)
sc = bpy.context.scene
sc.render.engine = "CYCLES"; sc.cycles.samples = 48; sc.cycles.use_denoising = True
sc.view_settings.view_transform = "AgX"; sc.view_settings.look = "AgX - Medium High Contrast"
sc.render.resolution_x, sc.render.resolution_y = 720, 960
w = bpy.data.worlds.new("w"); sc.world = w; w.use_nodes = True
w.node_tree.nodes["Background"].inputs[0].default_value = B.hexc("#DDEBFF"); w.node_tree.nodes["Background"].inputs[1].default_value = 0.8
bpy.ops.mesh.primitive_plane_add(size=30); g = bpy.context.object; g.data.materials.append(B.mat("floor", "#F6EBDD", 0.9))
def area(loc, energy, size, col, tgt):
    bpy.ops.object.light_add(type="AREA", location=loc); l = bpy.context.object
    l.data.energy = energy; l.data.size = size; l.data.color = col
    l.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat("-Z", "Y").to_euler(); return l
H = d["H"]
area((-2.5*H, -3*H, 2.5*H), 350*H*H, 2.5*H, (1, 0.93, 0.84), (0, 0, H*0.6))
area((3*H, -2*H, 1.5*H), 120*H*H, 3*H, (0.85, 0.92, 1), (0, 0, H*0.6))
area((1.5*H, 2.5*H, 2.5*H), 260*H*H, 1.5*H, (0.8, 0.9, 1), (0, 0, H*0.8))
bpy.ops.object.camera_add(); cam = bpy.context.object; sc.camera = cam; cam.data.lens = 60
rig = c.rig
def lift(bone, deg):
    """Raise (deg > 0) or lower a bone's tip, whichever local X sign does it."""
    pb = rig.pose.bones[bone]; pb.rotation_mode = "XYZ"
    best = None
    for sgn in (1, -1):
        pb.rotation_euler = (math.radians(deg) * sgn, 0, 0); bpy.context.view_layer.update()
        z = (rig.matrix_world @ pb.tail).z
        if best is None or (z > best[1] if deg > 0 else z < best[1]): best = (sgn, z)
    pb.rotation_euler = (math.radians(deg) * best[0], 0, 0); bpy.context.view_layer.update()
def shot(yaw, path, pose=None, expr=None):
    rig.rotation_euler = (0, 0, math.radians(yaw))
    for pb in rig.pose.bones: pb.rotation_mode = "XYZ"; pb.rotation_euler = (0, 0, 0)
    bpy.context.view_layer.update()
    if pose == "wave":
        lift("upper_arm.L", 80); lift("forearm.L", 45); lift("upper_arm.R", -30); lift("forearm.R", -10)
        rig.pose.bones["head"].rotation_euler = (0, 0, math.radians(-6))
    c.mouth.scale = (1, 1, 1.6 if expr == "open" else 1)
    dist = H * 3.1
    cam.location = (0, -dist, H*0.58); cam.rotation_euler = (math.radians(88), 0, 0)
    sc.render.filepath = path; bpy.ops.render.render(write_still=True)
os.makedirs(out, exist_ok=True)
shot(0, f"{out}/{who}_front.png")
shot(-35, f"{out}/{who}_34.png")
shot(-90, f"{out}/{who}_side.png")
shot(-25, f"{out}/{who}_wave.png", "wave", "open")
bpy.ops.wm.save_as_mainfile(filepath=f"{out}/{who}.blend")
