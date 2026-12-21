#!/usr/bin/env python3
"""Procedural cinematic documentary renderer. Run inside Blender's Python runtime.

Input JSON includes title, language, narration script lines, sources and shots.
Each shot supports: pyramid, excavation, map, artifact, chamber, landscape.
Builds a 3D scene with animated camera, lighting, atmosphere and real geometry;
audio narration and subtitle muxing are handled by the workflow.
"""
import argparse, json, math, os, subprocess, tempfile
from pathlib import Path

import bpy
from mathutils import Vector

def material(name, color, metallic=0.0, roughness=0.7, emission=0.0):
    m=bpy.data.materials.new(name); m.diffuse_color=(*color,1); m.use_nodes=True
    bs=m.node_tree.nodes.get("Principled BSDF")
    bs.inputs["Base Color"].default_value=(*color,1)
    bs.inputs["Metallic"].default_value=metallic
    bs.inputs["Roughness"].default_value=roughness
    if emission:
        bs.inputs["Emission Color"].default_value=(*color,1); bs.inputs["Emission Strength"].default_value=emission
    return m

SAND=material("warm limestone",(0.58,0.39,0.22))
DARK=material("deep shadow",(0.035,0.045,0.06))
GOLD=material("aged gold",(0.55,0.34,0.09),0.72,0.26)
ROCK=material("weathered stone",(0.25,0.22,0.18))
BLUE=material("night blue",(0.018,0.045,0.085),0.1,0.5)
ACCENT=material("warm practical light",(1.0,0.47,0.12),0.0,0.35,1.5)

def cube(name, loc, scale, mat, bevel=0):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc); o=bpy.context.object; o.name=name; o.dimensions=scale
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    o.data.materials.append(mat)
    if bevel:
        mod=o.modifiers.new("worn edges","BEVEL"); mod.width=bevel; mod.segments=2
    return o

def uv(name, loc, scale, mat):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=24, ring_count=12, location=loc); o=bpy.context.object
    o.name=name; o.scale=scale; o.data.materials.append(mat); bpy.ops.object.shade_smooth(); return o

def text_obj(body, loc, size, mat):
    cu=bpy.data.curves.new("documentary typography","FONT"); cu.body=body; cu.size=size; cu.extrude=0.002
    ob=bpy.data.objects.new(body,cu); bpy.context.collection.objects.link(ob); ob.location=loc; ob.data.materials.append(mat); return ob

def look_at(obj, point):
    obj.rotation_euler=(Vector(point)-obj.location).to_track_quat("-Z","Y").to_euler()

def setup_world():
    w=bpy.data.worlds.new("cinematic dusk"); bpy.context.scene.world=w; w.use_nodes=True
    w.node_tree.nodes["Background"].inputs["Color"].default_value=(0.018,0.028,0.05,1)
    w.node_tree.nodes["Background"].inputs["Strength"].default_value=0.32
    bpy.ops.object.light_add(type="AREA", location=(-7,-8,10)); key=bpy.context.object; key.data.energy=1800; key.data.shape="DISK"; key.data.size=9; look_at(key,(0,0,1))
    bpy.ops.object.light_add(type="AREA", location=(6,4,7)); rim=bpy.context.object; rim.data.energy=2200; rim.data.color=(0.35,0.52,1); rim.data.size=7; look_at(rim,(0,0,1))
    bpy.ops.object.light_add(type="AREA", location=(0,-2,4)); fill=bpy.context.object; fill.data.energy=500; fill.data.color=(1,0.62,0.34); fill.data.size=5; look_at(fill,(0,0,0))

def terrain():
    bpy.ops.mesh.primitive_plane_add(size=200); o=bpy.context.object; o.name="desert floor"; o.data.materials.append(SAND)
    for i in range(110):
        x=((i*37)%97-48)*0.34; y=((i*61)%113-56)*0.32
        if abs(x)<2.8 and abs(y)<2.8: continue
        ob=uv("scattered desert rubble",(x,y,0.08),(0.12+(i%4)*0.05,0.1,0.06+(i%3)*0.04),ROCK)
        ob.rotation_euler[1]=(i%7)*0.13

def pyramid():
    terrain()
    # stepped, irregular limestone mass with inset courses and visible block joints
    for level in range(13):
        width=7.2-level*0.48; z=level*0.42+0.22
        cube("pyramid course %02d"%level,(0,0,z),(width,width,0.44),SAND,0.035)
        if level%2==0:
            for side in (-1,1):
                for n in range(5):
                    x=-width*0.42+n*width*0.21
                    cube("limestone joint",(x,side*(width/2+0.008),z),(0.012,0.018,0.34),ROCK)
    # broken casing stones at the base
    for i in range(28):
        a=i*math.tau/28; r=4.2+(i%3)*0.24
        b=cube("fallen casing block",(math.cos(a)*r,math.sin(a)*r,0.22),(0.75,0.55,0.42),ROCK,0.06); b.rotation_euler[2]=a

def excavation():
    terrain()
    cube("excavation trench",(0,0,0.28),(9,6,0.55),ROCK)
    cube("inner trench",(0,0,0.58),(7.7,4.7,0.18),DARK)
    for x in range(-4,5):
        for y in range(-2,3):
            if (x+y)%2==0:
                b=cube("exposed masonry",(x*0.72,y*0.72,0.82),(0.66,0.66,0.36),SAND,0.035)
                b.rotation_euler[2]=((x*3+y)%4)*0.035
    for i in range(8):
        cube("survey marker",(i-4, -3.5,0.45),(0.045,0.045,0.9),ACCENT)

def artifact():
    terrain()
    bpy.ops.mesh.primitive_cylinder_add(vertices=64, radius=1.15, depth=0.18, location=(0,0,0.2)); base=bpy.context.object; base.data.materials.append(GOLD)
    uv("ancient relic",(0,0,1.35),(0.58,0.48,1.1),GOLD)
    for i in range(8):
        a=i*math.tau/8
        uv("engraved stud",(math.cos(a)*0.52,math.sin(a)*0.43,1.35),(0.08,0.08,0.08),ACCENT)
    for z in (0.72,1.0,1.65,1.95):
        bpy.ops.mesh.primitive_torus_add(major_radius=0.52 if z<1.8 else 0.34, minor_radius=0.035, location=(0,0,z))
        bpy.context.object.data.materials.append(ROCK)

def chamber():
    cube("chamber floor",(0,0,0),(8,8,0.25),ROCK)
    for x in (-3.8,3.8):
        cube("massive chamber wall",(x,0,2.2),(0.3,8,4.4),SAND)
    for y in (-3.8,3.8):
        cube("massive chamber wall",(0,y,2.2),(8,0.3,4.4),SAND)
    for i in range(7):
        cube("ceiling beam",(-3+i,0,4.25),(0.22,7.4,0.3),ROCK)
    cube("stone sarcophagus",(0,0,0.9),(2.8,1.4,1.1),GOLD,0.12)
    for x in (-2.8,2.8):
        uv("torch glow",(x,-2.5,2.5),(0.22,0.22,0.35),ACCENT)

def map_scene():
    cube("dark map surface",(0,0,-0.15),(9,6,0.25),BLUE)
    # raised topographic rings and a glowing route
    for i in range(6):
        bpy.ops.mesh.primitive_torus_add(major_radius=0.65+i*0.43, minor_radius=0.018, location=(0,0,0.02+i*0.003))
        bpy.context.object.data.materials.append(GOLD if i%2==0 else ACCENT)
    for i in range(9):
        uv("survey point",(-3.4+i*0.82, math.sin(i*0.8)*1.25,0.18),(0.07,0.07,0.07),ACCENT)
    for i in range(8):
        cube("route segment",(-3+i*0.85, math.sin(i*0.8)*1.25,0.12),(0.9,0.025,0.025),ACCENT)

def build_shot(shot, index, total_frames, out_dir, fps, width, height):
    bpy.ops.object.select_all(action="SELECT"); bpy.ops.object.delete(use_global=False)
    setup_world()
    kind=shot.get("visual","pyramid")
    {"pyramid":pyramid,"excavation":excavation,"artifact":artifact,"chamber":chamber,"map":map_scene,"landscape":terrain}.get(kind,pyramid)()
    title=shot.get("label","")
    if title:
        t=text_obj(title,(-3.7,-3.5,0.35),0.42,ACCENT); t.rotation_euler[0]=math.radians(72)
    bpy.ops.object.camera_add(location=(0,-12,6.0)); cam=bpy.context.object; bpy.context.scene.camera=cam
    scene=bpy.context.scene
    engines=bpy.types.RenderSettings.bl_rna.properties["engine"].enum_items.keys()
    scene.render.engine="BLENDER_EEVEE_NEXT" if "BLENDER_EEVEE_NEXT" in engines else "BLENDER_EEVEE"
    try: scene.eevee.taa_render_samples=16
    except Exception: pass
    scene.render.resolution_x=width; scene.render.resolution_y=height; scene.render.resolution_percentage=100
    scene.render.image_settings.file_format="PNG"
    scene.view_settings.view_transform="AgX"
    scene.camera.data.lens=42
    look_at(cam,(0,0,1.5))
    # Slow crane/orbit move, ending closer than it began
    start=1; end=total_frames
    for frame,loc,target in [(start,(0,-14,7),(0,0,1.5)),(end,(4,-9,4.3),(0,0,1.2))]:
        cam.location=loc; look_at(cam,target); cam.keyframe_insert(data_path="location",frame=frame); cam.keyframe_insert(data_path="rotation_euler",frame=frame)
    for fc in cam.animation_data.action.fcurves:
        for kp in fc.keyframe_points: kp.interpolation="BEZIER"
    scene.frame_start=1; scene.frame_end=total_frames
    for frame in range(1,total_frames+1):
        scene.frame_set(frame)
        scene.render.filepath=str(Path(out_dir)/("%06d.png"%frame))
        bpy.ops.render.render(write_still=True)

def main():
    argv=__import__("sys").argv
    if "--" in argv: argv=argv[argv.index("--")+1:]
    else: argv=[]
    p=argparse.ArgumentParser(); p.add_argument("--input",required=True); p.add_argument("--frames",required=True); p.add_argument("--fps",type=int,default=24); p.add_argument("--width",type=int,default=1280); p.add_argument("--height",type=int,default=720)
    a=p.parse_args(argv); data=json.loads(Path(a.input).read_text(encoding="utf-8"))
    shots=data.get("shots") or [{"visual":"pyramid","label":data.get("title","") ,"seconds":8}]
    Path(a.frames).mkdir(parents=True,exist_ok=True)
    for n,shot in enumerate(shots):
        count=max(24,int(float(shot.get("seconds",6))*a.fps))
        shot_dir=Path(a.frames)/("shot_%03d"%(n+1)); shot_dir.mkdir(parents=True,exist_ok=True)
        build_shot(shot,n,count,shot_dir,a.fps,a.width,a.height)
    print("Rendered %d 3D documentary shots"%len(shots))

if __name__=="__main__": main()
