"""Headless Blender 3D documentary renderer with resumable frame output."""
from __future__ import annotations
import os
import shutil, subprocess
from pathlib import Path
from typing import Any

def blender_executable() -> str | None:
    configured = os.environ.get("BLENDER_BIN", "").strip()
    if configured and Path(configured).is_file():
        return configured
    return shutil.which("blender")

def is_blender_available() -> bool:
    return blender_executable() is not None

def get_blender_version() -> str | None:
    executable = blender_executable()
    if not executable:
        print(f"[blender] Binary not found. BLENDER_BIN={os.environ.get('BLENDER_BIN', '')!r}; PATH={os.environ.get('PATH', '')}")
        return None
    try:
        p = subprocess.run([executable, "--version"], capture_output=True, text=True, check=False, timeout=60)
        if p.returncode == 0 and p.stdout:
            return p.stdout.splitlines()[0].strip()
        print(f"[blender] Version probe failed: returncode={p.returncode}; stderr={(p.stderr or '')[-1200:]}")
    except Exception as exc:
        print(f"[blender] Version probe exception: {exc}")
    return None

def build_blender_scene_script(output_dir: Path, *, scene_type: str = "ancient_monument",
    frames: int = 120, fps: int = 24, width: int = 1920, height: int = 1080,
    chart_values: list[float] | None = None, chart_labels: list[str] | None = None,
    timeline_labels: list[str] | None = None) -> str:
    prefix = str((output_dir / "frame_").resolve())
    return f'''import bpy, math, os
from mathutils import Vector
bpy.ops.wm.read_factory_settings(use_empty=True)
scene=bpy.context.scene
available_engines = {item.identifier for item in scene.render.bl_rna.properties["engine"].enum_items}
scene.render.engine = "BLENDER_EEVEE" if "BLENDER_EEVEE" in available_engines else ("BLENDER_EEVEE_NEXT" if "BLENDER_EEVEE_NEXT" in available_engines else "CYCLES")
if hasattr(scene,'eevee'): scene.eevee.taa_render_samples=16
scene.render.resolution_x={width}; scene.render.resolution_y={height}; scene.render.resolution_percentage=100
scene.render.fps={fps}; scene.frame_start=1; scene.frame_end={frames}
scene.render.image_settings.file_format='PNG'; scene.render.image_settings.color_mode='RGBA'
scene.view_settings.view_transform='AgX'
world=bpy.data.worlds.new("DocWorld"); scene.world=world; world.use_nodes=True
bg=world.node_tree.nodes.get("Background")
if bg: bg.inputs[0].default_value=(0.008,0.015,0.035,1); bg.inputs[1].default_value=0.45

def mat(name,color,metal=0.0,rough=0.55,emission=0.0):
    m=bpy.data.materials.new(name); m.diffuse_color=(*color,1); m.use_nodes=True
    bs=m.node_tree.nodes.get("Principled BSDF")
    if bs:
        bs.inputs["Base Color"].default_value=(*color,1)
        bs.inputs["Metallic"].default_value=metal; bs.inputs["Roughness"].default_value=rough
        if "Emission Color" in bs.inputs: bs.inputs["Emission Color"].default_value=(*color,1)
        if "Emission Strength" in bs.inputs: bs.inputs["Emission Strength"].default_value=emission
    return m

def cube(name,loc,scale,material):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc); o=bpy.context.object; o.name=name
    o.dimensions=scale; bpy.ops.object.transform_apply(location=False,rotation=False,scale=True)
    o.data.materials.append(material); return o

def label(body,loc,size,material):
    bpy.ops.object.text_add(location=loc, rotation=(math.radians(68),0,0))
    o=bpy.context.object; o.data.body=body; o.data.size=size; o.data.extrude=0.006; o.data.materials.append(material); return o

kind={scene_type!r}
chart_values={chart_values!r} or [22.0, 38.0, 29.0, 50.0]
chart_labels={chart_labels!r} or ["Metric A", "Metric B", "Metric C", "Metric D"]
timeline_labels={timeline_labels!r} or ["ORIGIN", "RISE", "TURNING POINT", "LEGACY"]
sand=mat("Warm Limestone",(0.62,0.43,0.23),rough=0.82)
blue=mat("Electric Blue",(0.025,0.38,0.95),metal=0.35,emission=0.45)
gold=mat("Warm Gold",(0.95,0.48,0.08),metal=0.55,emission=0.22)
white=mat("Soft White",(0.78,0.88,1.0),emission=0.18)
dark=mat("Dark Ground",(0.018,0.035,0.065),rough=0.92)

if kind=="cosmos":
    bpy.ops.mesh.primitive_uv_sphere_add(segments=64, ring_count=32, radius=2.0, location=(0,0,0))
    core=bpy.context.object; core.name="Black Hole"; core.data.materials.append(mat("Event Horizon",(0.001,0.001,0.002),rough=1))
    bpy.ops.mesh.primitive_torus_add(major_radius=3.3,minor_radius=0.42,major_segments=128,minor_segments=24)
    disk=bpy.context.object; disk.name="Accretion Disk"; disk.rotation_euler=(math.radians(18),math.radians(12),0); disk.data.materials.append(gold)
    disk.keyframe_insert(data_path="rotation_euler",frame=1); disk.rotation_euler.z=math.radians(150); disk.keyframe_insert(data_path="rotation_euler",frame={frames})
    for i in range(28):
        a=i*math.tau/28; r=4.8+(i%4)*0.35
        bpy.ops.mesh.primitive_uv_sphere_add(segments=12,ring_count=8,radius=0.045+(i%3)*0.018,location=(math.cos(a)*r,math.sin(a)*r,((i%5)-2)*0.25))
        bpy.context.object.data.materials.append(white)
elif kind=="data_showcase":
    cube("Data Floor",(0,0,-0.25),(22,14,0.5),dark)
    values=[float(v) for v in chart_values[:6]]
    labels=chart_labels[:len(values)]
    peak=max(values) if values else 1.0
    for i,value in enumerate(values):
        h=1.0+4.2*(value/peak)
        x=(i-(len(values)-1)/2)*2.35
        bar=cube("Source Data Bar",(x,0,h/2),(1.05,1.05,h),[blue,gold,white][i%3])
        bar.scale.z=0.02; bar.keyframe_insert(data_path="scale",frame=1)
        bar.scale.z=1.0; bar.keyframe_insert(data_path="scale",frame=max(2,int({frames}*0.62)))
        bar.keyframe_insert(data_path="scale",frame={frames})
        label(f"{{value:g}}",(x-0.48,0.9,h+0.25),0.38,white)
        label(str(labels[i])[:22],(x-0.95,1.7,0.12),0.20,white)
    for x in range(-10,11,2): cube("Grid Line",(x,0,0.02),(0.025,12,0.025),blue)
elif kind=="timeline_corridor":
    cube("Timeline Base",(0,0,-0.25),(20,8,0.5),dark)
    for i,year in enumerate(timeline_labels[:4]):
        x=(i-1.5)*4.2
        pillar=cube("Timeline Marker",(x,0,1.7),(0.18,0.18,3.4),blue if i%2==0 else gold)
        bpy.ops.mesh.primitive_uv_sphere_add(segments=24,ring_count=12,radius=0.42,location=(x,0,3.5))
        orb=bpy.context.object; orb.data.materials.append(gold if i%2==0 else blue)
        orb.keyframe_insert(data_path="location",frame=1); orb.location.z=4.15; orb.keyframe_insert(data_path="location",frame={frames})
        label(str(year)[:32],(x-1.4,1.0,4.35),0.30,white)
    cube("Timeline Rail",(0,0,0.4),(16,0.12,0.12),gold)
elif kind=="industrial_facility":
    cube("Factory Floor",(0,0,-0.3),(24,18,0.6),dark)
    for row in range(3):
        for col in range(4):
            x=-8+col*5.2; y=-4+row*4.0
            cube("Industrial Server Rack",(x,y,2.1),(1.8,1.5,4.2),blue)
            for level in range(5):
                cube("Rack Module",(x,y-0.82,0.55+level*0.72),(1.35,0.12,0.38),white if level%2 else gold)
    cube("Conveyor Belt",(0,-7,0.25),(18,1.8,0.35),sand)
    for i in range(8):
        bpy.ops.mesh.primitive_cylinder_add(vertices=32,radius=0.34,depth=1.6,location=(-7+i*2,-7,0.45),rotation=(math.radians(90),0,0))
        roller=bpy.context.object; roller.name="Conveyor Roller"; roller.data.materials.append(gold)
        roller.keyframe_insert(data_path="rotation_euler",frame=1); roller.rotation_euler.y=math.tau; roller.keyframe_insert(data_path="rotation_euler",frame={frames})
    bpy.ops.mesh.primitive_cylinder_add(vertices=64,radius=2.1,depth=0.25,location=(0,2,0.3))
    wafer=bpy.context.object; wafer.name="Semiconductor Wafer"; wafer.data.materials.append(blue)
    for i in range(12):
        cube("Wafer Circuit Trace",(-1.6+(i%4)*1.05,1.0+(i//4)*0.7,0.48),(0.72,0.06,0.035),gold)
elif kind=="terrain_expedition":
    bpy.ops.mesh.primitive_grid_add(x_subdivisions=48,y_subdivisions=48,size=16,location=(0,0,0))
    terrain=bpy.context.object; terrain.name="Geographic Terrain"
    for v in terrain.data.vertices:
        x,y=v.co.x,v.co.y
        v.co.z=0.9*math.sin(x*0.75)*math.cos(y*0.62)+0.35*math.sin((x+y)*1.1)
    terrain.data.materials.append(mat("Terrain Surface",(0.22,0.34,0.22),rough=0.95))
    cube("Ocean Plane",(0,0,-1.4),(80,80,0.6),blue)
    for i in range(7):
        x=-8+i*2.6
        bpy.ops.mesh.primitive_cone_add(vertices=8,radius1=1.6+(i%3)*0.4,radius2=0.05,depth=4.5+(i%4)*1.3,location=(x,4+(i%2)*2,1.8))
        peak=bpy.context.object; peak.name="Mountain Peak"; peak.data.materials.append(sand if i%2 else white)
elif kind=="archaeological_dig":
    cube("Excavation Ground",(0,0,-0.35),(22,18,0.7),sand)
    cube("Excavation Trench",(0,0,0.05),(10,6,0.12),dark)
    for x in (-4.6,4.6):
        cube("Trench Wall",(x,0,0.7),(0.35,6,1.4),gold)
    for y in (-2.7,2.7):
        cube("Trench Wall",(0,y,0.7),(9.5,0.35,1.4),gold)
    bpy.ops.mesh.primitive_torus_add(major_radius=1.15,minor_radius=0.22,location=(0,0,1.0),rotation=(math.radians(22),0,0))
    artifact=bpy.context.object; artifact.name="Recovered Artifact"; artifact.data.materials.append(gold)
    artifact.keyframe_insert(data_path="rotation_euler",frame=1); artifact.rotation_euler.z=math.tau; artifact.keyframe_insert(data_path="rotation_euler",frame={frames})
    for i in range(6):
        cube("Survey Marker",(-3.8+i*1.5,3.9,0.4),(0.12,0.12,0.8),blue)
elif kind=="rescue_scene":
    cube("Ocean Surface",(0,0,-0.6),(70,70,0.8),blue)
    cube("Rescue Vessel Hull",(0,-1,0.2),(8,2.2,0.8),dark)
    cube("Rescue Vessel Deck",(0,-1,0.75),(6.5,1.9,0.35),sand)
    cube("Rescue Cabin",(0,-1,1.55),(2.6,1.5,1.4),white)
    cube("Bridge Span",(0,6,2.5),(18,0.8,0.55),gold)
    for x in range(-8,9,4):
        cube("Bridge Support",(x,6,1.0),(0.55,0.55,2.0),sand)
    bpy.ops.object.light_add(type="SPOT",location=(0,-1,3.2))
    beacon=bpy.context.object; beacon.data.energy=800; beacon.data.color=(0.2,0.6,1.0); beacon.rotation_euler=(0,0,0)
    bpy.context.object.keyframe_insert(data_path="rotation_euler",frame=1)
    beacon.rotation_euler.z=math.radians(35); beacon.keyframe_insert(data_path="rotation_euler",frame={frames})
    boat=bpy.data.objects.get("Rescue Vessel Hull")
    boat.keyframe_insert(data_path="location",frame=1); boat.location.x=1.4; boat.keyframe_insert(data_path="location",frame={frames})
elif kind=="ancient_city":
    cube("Indus Valley City Ground",(0,0,-0.35),(24,24,0.7),sand)
    for i in range(-4,5,2):
        cube("Ancient Street",(i*1.8,0,0.03),(0.42,22,0.08),dark)
        cube("Ancient Street",(0,i*1.8,0.03),(22,0.42,0.08),dark)
    for row in range(5):
        for col in range(5):
            x=-8+col*4; y=-8+row*4
            if abs(x)<1 and abs(y)<1: continue
            cube("Baked Brick Building",(x,y,0.75),(2.6,2.4,1.5),sand if (row+col)%2 else gold)
    for x in (-3.6,3.6):
        cube("Covered Drain Channel",(x,0,0.16),(0.42,20,0.18),blue)
    for y in (-3.6,3.6):
        cube("Covered Drain Channel",(0,y,0.16),(20,0.42,0.18),blue)
    for x,y in [(-7,-7),(7,-7),(-7,7),(7,7),(0,0)]:
        bpy.ops.mesh.primitive_cylinder_add(vertices=48,radius=0.62,depth=1.1,location=(x,y,0.6))
        well=bpy.context.object; well.name="Ancient Well"; well.data.materials.append(blue)
else:
    cube("Desert Ground",(0,0,-0.35),(70,70,0.7),sand)
    bpy.ops.mesh.primitive_cone_add(vertices=4,radius1=5.0,radius2=0.08,depth=6.4,location=(0,0,3.0))
    monument=bpy.context.object; monument.name="Monument Reconstruction"; monument.rotation_euler.z=math.radians(45); monument.data.materials.append(sand)
    for i in range(9):
        x=-7+(i%3)*2.2; y=4+(i//3)*2.0
        cube("Ancient Building",(x,y,0.55),(1.7,1.5,1.1),gold if i%2 else sand)

# Grounded cinematic lighting and animated tracking camera
bpy.ops.object.light_add(type='SUN',location=(10,-12,18)); sun=bpy.context.object
sun.data.energy=2.4; sun.rotation_euler=(math.radians(35),math.radians(-18),math.radians(-28))
bpy.ops.object.light_add(type='AREA',location=(-8,-5,10)); fill=bpy.context.object
fill.data.energy=1800; fill.data.shape='DISK'; fill.data.size=10; fill.data.color=(0.34,0.58,1.0)
bpy.ops.object.camera_add(location=(13,-18,9)); cam=bpy.context.object; scene.camera=cam
bpy.ops.object.empty_add(location=(0,0,1.4)); target=bpy.context.object
track=cam.constraints.new(type='TRACK_TO'); track.target=target; track.track_axis='TRACK_NEGATIVE_Z'; track.up_axis='UP_Y'
cam.keyframe_insert(data_path="location",frame=1); cam.location=(-9,-15,6.2); cam.keyframe_insert(data_path="location",frame={frames})
for action in bpy.data.actions:
    for fc in action.fcurves:
        for kp in fc.keyframe_points: kp.interpolation='BEZIER'
# Render only missing frames so reruns preserve completed work.
for frame in range(1,{frames}+1):
    out={prefix!r}+f"{{frame:05d}}.png"
    if os.path.exists(out) and os.path.getsize(out)>1024: continue
    scene.frame_set(frame); scene.render.filepath=out
    bpy.ops.render.render(write_still=True)
'''
def render_blender_chapter(output_dir: Path, *, scene_type: str = "ancient_monument",
    frames: int = 120, fps: int = 24, width: int = 1920, height: int = 1080,
    chart_values: list[float] | None = None, chart_labels: list[str] | None = None,
    timeline_labels: list[str] | None = None) -> dict[str, Any]:
    output_dir.mkdir(parents=True, exist_ok=True)
    script_path=output_dir/"render_scene.py"
    script_path.write_text(build_blender_scene_script(output_dir,scene_type=scene_type,frames=frames,fps=fps,width=width,height=height,
        chart_values=chart_values,chart_labels=chart_labels,timeline_labels=timeline_labels),encoding="utf-8")
    version=get_blender_version()
    if not version:
        return {"rendered":False,"engine":"blender_unavailable","script_path":str(script_path),"reason":"Blender binary unavailable."}
    proc=subprocess.run([blender_executable() or "blender","--background","--python",str(script_path)],capture_output=True,text=True,check=False,timeout=3600)
    if proc.returncode!=0:
        return {"rendered":False,"engine":"blender_failed","version":version,"script_path":str(script_path),"reason":(proc.stderr or proc.stdout)[-3000:]}
    expected=[output_dir/f"frame_{i:05d}.png" for i in range(1,frames+1)]
    missing=[str(p.name) for p in expected if not p.exists() or p.stat().st_size<=1024]
    if missing:
        output_tail = (proc.stderr or proc.stdout or "")[-5000:]
        reason = (
            f"Blender returned code {proc.returncode} but {len(missing)} of {frames} expected PNG frames "
            f"are missing or too small: {missing[:12]}. Blender output: {output_tail}"
        )
        print(f"[blender] {reason}")
        return {"rendered":False,"engine":"blender_incomplete","version":version,"missing_frames":missing[:20],"script_path":str(script_path),"reason":reason}
    return {"rendered":True,"engine":"blender_3d","version":version,"frames":frames,"script_path":str(script_path)}
