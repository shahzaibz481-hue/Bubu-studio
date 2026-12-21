#!/usr/bin/env python3
"""CPU-friendly, procedural 3D Great Pyramid cinematic render test for Blender."""
import bpy, math, os
from mathutils import Vector

OUT = os.environ.get("RENDER_OUT", "docs/rendered/great-pyramid-cinematic-test.mp4")
THUMB = os.environ.get("THUMB_OUT", "docs/rendered/great-pyramid-thumb.png")
os.makedirs(os.path.dirname(OUT), exist_ok=True)
os.makedirs(os.path.dirname(THUMB), exist_ok=True)
FRAME_DIR = os.environ.get("FRAME_DIR", "/tmp/bubu-documentary-frames")
os.makedirs(FRAME_DIR, exist_ok=True)

bpy.ops.object.select_all(action="SELECT")
bpy.ops.object.delete(use_global=False)
for datablocks in (bpy.data.materials, bpy.data.cameras, bpy.data.lights):
    pass
scene = bpy.context.scene
available_engines = {item.identifier for item in bpy.types.RenderSettings.bl_rna.properties["engine"].enum_items}
scene.render.engine = next((engine for engine in ("BLENDER_EEVEE_NEXT", "BLENDER_EEVEE", "BLENDER_WORKBENCH") if engine in available_engines), None)
if scene.render.engine is None:
    raise RuntimeError(f"No supported Blender render engine found: {sorted(available_engines)}")
if hasattr(scene, "eevee"):
    scene.eevee.taa_render_samples = 16
scene.render.resolution_x = 1920
scene.render.resolution_y = 1080
scene.render.resolution_percentage = 100
scene.render.fps = 24
scene.frame_start = 1
scene.frame_end = 720
scene.render.image_settings.file_format = "PNG"
scene.world.color = (0.018, 0.024, 0.04)
scene.view_settings.view_transform = "Standard"
scene.view_settings.look = "Medium High Contrast"
scene.view_settings.exposure = 0
scene.view_settings.gamma = 1

def mat(name, color, metallic=0.0, rough=0.8, emission=0.0):
    m = bpy.data.materials.new(name)
    m.diffuse_color = (*color, 1)
    m.use_nodes = True
    bs = m.node_tree.nodes.get("Principled BSDF")
    bs.inputs["Base Color"].default_value = (*color, 1)
    bs.inputs["Metallic"].default_value = metallic
    bs.inputs["Roughness"].default_value = rough
    if emission:
        emission_input = bs.inputs.get("Emission Color") or bs.inputs.get("Emission")
        if emission_input:
            emission_input.default_value = (*color, 1)
        bs.inputs["Emission Strength"].default_value = emission
    return m

sand = mat("Warm desert sandstone", (0.48, 0.28, 0.12))
stone_a = mat("Pyramid sunlit limestone", (0.78, 0.59, 0.34))
stone_b = mat("Pyramid shadow limestone", (0.48, 0.34, 0.21))
dark = mat("Deep blue night sky", (0.012, 0.022, 0.05))
gold = mat("Golden atmospheric glints", (1.0, 0.52, 0.12), emission=1.5)

def cube(name, loc, scale, material):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc)
    o=bpy.context.object; o.name=name; o.dimensions=scale
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    o.data.materials.append(material)
    return o

# Desert plane and softly rolling dunes.
cube("Endless desert", (0,0,-0.35), (240,240,0.5), sand)
for i in range(9):
    x=-48+i*12
    bpy.ops.mesh.primitive_uv_sphere_add(segments=24, ring_count=12, radius=1, location=(x,26+(i%3)*8,-0.6))
    dune=bpy.context.object; dune.name=f"Distant dune {i+1}"; dune.scale=(10,18,1.8); dune.data.materials.append(sand)

# True 3D square pyramid with four separate triangular faces.
verts=[(-14,-14,0),(14,-14,0),(14,14,0),(-14,14,0),(0,0,19)]
faces=[(0,1,4),(1,2,4),(2,3,4),(3,0,4),(0,3,2,1)]
mesh=bpy.data.meshes.new("Four triangular pyramid faces"); mesh.from_pydata(verts,[],faces); mesh.materials.append(stone_a); mesh.materials.append(stone_b)
pyr=bpy.data.objects.new("Great Pyramid 3D reconstruction",mesh); scene.collection.objects.link(pyr)
for idx,poly in enumerate(mesh.polygons):
    poly.material_index=0 if idx in (0,2,4) else 1

# Layer courses create visible geometric relief.
for level in range(1,13):
    z=level*1.35
    half=14*(1-z/19)
    if half<=0: continue
    bpy.ops.mesh.primitive_cube_add(size=1, location=(0,0,z))
    course=bpy.context.object; course.name=f"Stone course {level}"
    course.dimensions=(half*2,half*2,0.10); bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    course.data.materials.append(stone_b if level%3==0 else stone_a)

# A few nearby carved blocks give depth and scale.
for i in range(7):
    cube(f"Foreground limestone block {i}",(-24+i*7,-20+(i%2)*4,0.6),(3.5,2.5,1.2),stone_b)

# Camera with continuous slow cinematic dolly/orbit.
bpy.ops.object.camera_add(location=(42,-72,27))
cam=bpy.context.object; cam.name="Cinematic camera"; scene.camera=cam
cam.data.lens=42
target=Vector((0,0,8))
def aim(frame, loc):
    cam.location=loc
    direction=target-cam.location
    cam.rotation_euler=direction.to_track_quat("-Z","Y").to_euler()
    cam.keyframe_insert(data_path="location",frame=frame)
    cam.keyframe_insert(data_path="rotation_euler",frame=frame)
aim(1,(42,-72,27)); aim(240,(28,-62,22)); aim(480,(10,-72,25)); aim(720,(-18,-68,30))
# Blender's default Bezier interpolation keeps the camera move smooth.

# Warm key light, cool rim light, and animated golden sun.
bpy.ops.object.light_add(type="AREA", location=(-30,-35,45))
key=bpy.context.object; key.data.energy=5200; key.data.shape="DISK"; key.data.size=28
key.rotation_euler=(math.radians(25),0,math.radians(-25))
bpy.ops.object.light_add(type="AREA", location=(25,18,30))
rim=bpy.context.object; rim.data.energy=2600; rim.data.color=(0.25,0.42,1.0); rim.data.size=22
rim.rotation_euler=(math.radians(20),0,math.radians(145))
bpy.ops.object.light_add(type="POINT", location=(-40,30,24))
sun=bpy.context.object; sun.data.energy=1800; sun.data.color=(1.0,0.42,0.12); sun.data.shadow_soft_size=18
sun.location=(-40,30,24); sun.keyframe_insert(data_path="location",frame=1)
sun.location=(10,34,28); sun.keyframe_insert(data_path="location",frame=720)

# Sparse animated dust motes in the foreground.
for i in range(28):
    x=((i*17)%53)-26; y=((i*11)%38)-19; z=1+(i%6)*0.7
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1, radius=0.08+(i%3)*0.035, location=(x,y,z))
    mote=bpy.context.object; mote.name=f"Dust mote {i+1}"; mote.data.materials.append(gold)
    mote.location.x=x-1.5; mote.keyframe_insert(data_path="location",frame=1)
    mote.location.x=x+2.0; mote.location.z=z+0.8; mote.keyframe_insert(data_path="location",frame=720)

# Render a thumbnail, then encode the animation directly to H.264.
# Direct video output avoids writing 720 full-resolution PNG frames to disk.
scene.frame_set(1)
scene.render.image_settings.file_format="PNG"
scene.render.filepath=os.path.abspath(THUMB)
bpy.ops.render.render(write_still=True)
scene.render.image_settings.file_format="FFMPEG"
scene.render.ffmpeg.format="MPEG4"
scene.render.ffmpeg.codec="H264"
scene.render.ffmpeg.constant_rate_factor="HIGH"
scene.render.ffmpeg.ffmpeg_preset="GOOD"
scene.render.filepath=os.path.abspath(OUT)
scene.frame_set(1)
bpy.ops.render.render(animation=True)
if not os.path.isfile(OUT) or os.path.getsize(OUT) == 0:
    raise RuntimeError("Direct H.264 render did not create the output video")
print(f"RENDER_VIDEO_OK:{OUT}:{os.path.getsize(OUT)}")
