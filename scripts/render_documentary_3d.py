#!/usr/bin/env python3
"""Procedural cinematic 3D reconstruction shots for the Great Pyramid documentary.
Runs inside Blender. Outputs animated 3D chapter clips; no still-image zoom plates.
"""
import bpy, math, os, sys, subprocess, json
from mathutils import Vector
from pathlib import Path

args=sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else []
root=Path(args[0] if args else "docs/rendered").resolve()
root.mkdir(parents=True,exist_ok=True)
W,H,FPS=1920,1080,6  # render at 6 fps on a 50% internal scale, then upscale/encode to 1080p24 for CPU feasibility
voice_files=sorted(root.glob("voice-*.mp3"))
if not voice_files: raise RuntimeError("Narration segments missing; run build_documentary.py first")

def dur(p):
    return float(subprocess.check_output(["ffprobe","-v","error","-show_entries","format=duration","-of","csv=p=0",str(p)],text=True).strip())

def mat(name,color,metal=0.0,rough=.7):
    m=bpy.data.materials.new(name); m.diffuse_color=(*color,1); m.use_nodes=True
    bs=m.node_tree.nodes.get("Principled BSDF"); bs.inputs["Base Color"].default_value=(*color,1)
    bs.inputs["Metallic"].default_value=metal; bs.inputs["Roughness"].default_value=rough
    return m

sand=mat("Warm limestone",(.62,.40,.21)); pale=mat("Sunlit limestone",(.82,.66,.43))
shadow=mat("Deep stone",(.16,.12,.09)); gold=mat("Warm gold",(.95,.55,.16),.35,.3)
blue=mat("Muon cyan",(.08,.55,.72),.25,.28); dark=mat("Interior stone",(.10,.075,.055))
water=mat("Nile water",(.025,.22,.31),.2,.25); white=mat("Ivory",(.88,.85,.75))
def cube(name,loc,scale,material,bevel=0):
    bpy.ops.mesh.primitive_cube_add(size=1,location=loc); o=bpy.context.object; o.name=name; o.dimensions=scale
    bpy.ops.object.transform_apply(location=False,rotation=False,scale=True); o.data.materials.append(material)
    if bevel:
        mod=o.modifiers.new("Worn stone edges","BEVEL"); mod.width=bevel; mod.segments=2
        o.modifiers.new("Weighted corner normals","WEIGHTED_NORMAL")
    return o
def uv(name,loc,scale,material):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=24,ring_count=12,radius=1,location=loc); o=bpy.context.object
    o.name=name; o.scale=scale; o.data.materials.append(material); bpy.ops.object.shade_smooth(); return o
def cylinder(name,loc,radius,depth,material,vertices=24):
    bpy.ops.mesh.primitive_cylinder_add(vertices=vertices,radius=radius,depth=depth,location=loc); o=bpy.context.object
    o.name=name; o.data.materials.append(material); return o
def text3d(body,loc,size,material,rot=(0,0,0)):
    bpy.ops.object.text_add(location=loc,rotation=rot); o=bpy.context.object; o.data.body=body; o.data.size=size
    o.data.extrude=.008; o.data.materials.append(material); return o
def pyramid(cx,cy,base=38,levels=24):
    # Build all masonry blocks into ONE mesh object. Geometry remains real 3D,
    # but hundreds of Blender objects are replaced by a single draw object.
    verts=[]; faces=[]; material_ids=[]
    for row in range(levels):
        width=base*(1-row/levels); z=row*.62+.31; count=max(4,int(width/1.7))
        for j in range(count):
            x=cx-width/2+(j+.5)*width/count
            sx=width/count*.96; sy=1.35; sz=.58
            x0,x1=x-sx/2,x+sx/2; y0,y1=cy-sy/2,cy+sy/2; z0,z1=z-sz/2,z+sz/2
            base_idx=len(verts)
            verts.extend([(x0,y0,z0),(x1,y0,z0),(x1,y1,z0),(x0,y1,z0),
                          (x0,y0,z1),(x1,y0,z1),(x1,y1,z1),(x0,y1,z1)])
            faces.extend([tuple(base_idx+a for a in face) for face in
                          ((0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7))])
            material_ids.extend([1 if (row+j)%5==0 else 0]*6)
    mesh=bpy.data.meshes.new("Merged limestone masonry mesh")
    mesh.from_pydata(verts,[],faces); mesh.materials.append(pale); mesh.materials.append(sand)
    mesh.update()
    obj=bpy.data.objects.new("Pyramid | merged individual limestone blocks",mesh)
    bpy.context.collection.objects.link(obj); obj.location=(0,0,0)
    for poly,idx in zip(mesh.polygons,material_ids): poly.material_index=idx
    bevel=obj.modifiers.new("Subtle worn block edges","BEVEL"); bevel.width=.035; bevel.segments=1
    obj.modifiers.new("Weighted stone normals","WEIGHTED_NORMAL")
    return obj

def light_camera(target=(0,0,8),distance=80,angle=0,elev=28):
    bpy.ops.object.camera_add(location=(distance*math.cos(angle),distance*math.sin(angle),elev))
    cam=bpy.context.object; direction=Vector(target)-cam.location; cam.rotation_euler=direction.to_track_quat("-Z","Y").to_euler()
    bpy.context.scene.camera=cam; cam.data.lens=48
    return cam
def setup(frame_end):
    bpy.ops.object.select_all(action="SELECT"); bpy.ops.object.delete(use_global=False)
    sc=bpy.context.scene
    # Blender packages on Ubuntu runners differ: Blender 4.x exposes EEVEE_NEXT,
    # while some distro builds expose the legacy BLENDER_EEVEE identifier.
    engines={item.identifier for item in sc.render.bl_rna.properties["engine"].enum_items}
    sc.render.engine=("BLENDER_EEVEE_NEXT" if "BLENDER_EEVEE_NEXT" in engines
                      else "BLENDER_EEVEE" if "BLENDER_EEVEE" in engines
                      else "CYCLES")
    # Renderer properties vary between Blender distro builds.
    eevee=getattr(sc,"eevee",None)
    if eevee is not None and hasattr(eevee,"taa_render_samples"):
        eevee.taa_render_samples=16
    sc.render.resolution_x=W; sc.render.resolution_y=H; sc.render.resolution_percentage=50
    sc.render.fps=FPS; sc.frame_start=1; sc.frame_end=frame_end
    sc.world.color=(.22,.22,.22)
    sc.view_settings.view_transform="AgX"
    # Render PNG frames; encode with system ffmpeg for Blender-version stability.
    sc.render.image_settings.file_format="PNG"
    sc.render.image_settings.color_mode="RGB"
    # Bright warm key + cool fill, deliberately avoiding muddy low-key lighting.
    bpy.ops.object.light_add(type="AREA",location=(25,-35,48)); key=bpy.context.object
    key.data.energy=5200; key.data.shape="DISK"; key.data.size=28
    bpy.ops.object.light_add(type="AREA",location=(-30,15,25)); fill=bpy.context.object
    fill.data.energy=2400; fill.data.color=(.45,.72,1); fill.data.size=24
    bpy.ops.object.light_add(type="SUN",location=(0,0,50)); sun=bpy.context.object
    sun.rotation_euler=(math.radians(24),math.radians(-18),math.radians(-28)); sun.data.energy=2.2
    sc.render.image_settings.color_mode="RGB"
    return sc
def floor(material=sand,size=240):
    cube("Desert ground",(0,0,-.7),(size,size,1.2),material)
def animate_camera(cam,start,end,loc_a,loc_b,target_a,target_b):
    cam.location=loc_a; cam.rotation_euler=(Vector(target_a)-cam.location).to_track_quat("-Z","Y").to_euler()
    cam.keyframe_insert(data_path="location",frame=start); cam.keyframe_insert(data_path="rotation_euler",frame=start)
    cam.location=loc_b; cam.rotation_euler=(Vector(target_b)-cam.location).to_track_quat("-Z","Y").to_euler()
    cam.keyframe_insert(data_path="location",frame=end); cam.keyframe_insert(data_path="rotation_euler",frame=end)
    # Blender 5.x may use layered/slotted Actions without the legacy fcurves API.
    # Linear interpolation is a safe fallback; the animated camera still moves.
    try:
        for fc in cam.animation_data.action.fcurves:
            for k in fc.keyframe_points: k.interpolation="BEZIER"
    except (AttributeError, TypeError):
        pass
def shot(index,frames,out,start_frame=1,end_frame=None,encode=True):
    sc=setup(frames); floor()
    if index in (0,2,5,9,10):
        pyramid(0,0,44 if index==0 else 38,26)
        # distant plateau silhouettes and sunlit atmosphere anchors
        for x,y,s in [(-58,34,.48),(62,28,.35)]:
            pyramid(x,y,24*s,18)
        uv("Low desert sun",(38,35,37),(5,5,5),gold)
        if index==2:
            cylinder("Height marker",(27,-2,14),.16,28,blue)
            for z in range(0,29,4): cube("Measurement tick",(27,-2,z),(.8,.35,.12),white)
            text3d("146.6 m",(29,-2,24),2.2,white)
        if index==5:
            # A clearly visible external ramp hypothesis
            ramp=cube("Ascending construction ramp",(-4,-5,5),(8,42,2),gold,.2); ramp.rotation_euler[1]=math.radians(-22)
        if index==9: text3d("EVIDENCE  /  HYPOTHESIS",( -16,-28,2),2.0,white)
    elif index==1:
        floor(water); # river and 3D chronology markers
        cube("Nile bank",(0,0,0),(150,90,1),sand)
        for j,(yr,label) in enumerate([(0,"KHUFU"),(1,"2017 VOID"),(2,"2023 CORRIDOR")]):
            x=-28+j*28; cylinder("Timeline marker",(x,-5,2),2.3,1.2,gold)
            text3d(label,(x-7,-8,4),2.1,white)
            cube("Timeline rail",(x,-5,1),(25,.35,.3),blue)
        pyramid(-30,20,18,14)
    elif index==3:
        # 3D Nile transport diorama with cargo boats and stone blocks
        cube("Nile river",(0,0,-.1),(110,34,.5),water)
        for j in range(5):
            x=-38+j*18
            rig=bpy.data.objects.new("Animated cargo barge rig",None); sc.collection.objects.link(rig)
            rig.location=(x,0,0)
            hull=cube("Cargo barge",(0,0,1),(12,3,1.2),shadow,.3); hull.parent=rig
            for k in range(4):
                cargo=cube("Stone cargo",(-3+k*2,0,2),(1.7,2,1.8),pale,.1); cargo.parent=rig
            mast=cylinder("Mast",(0,0,5),.18,7,white); mast.rotation_euler[1]=.08; mast.parent=rig
            rig.keyframe_insert(data_path="location",frame=1)
            rig.location.x+=9
            rig.keyframe_insert(data_path="location",frame=frames)
        text3d("RIVER  /  QUARRY  /  SUPPLY",( -34,-22,2),2.3,white)
    elif index==4:
        floor()
        # Human-scale worksite: articulated stylised worker figures and stone sledges.
        for j in range(7):
            x=-24+j*8
            uv("Worker head",(x,-4,5.5),(.75,.75,.85),gold)
            cube("Worker torso",(x,-4,3.7),(1.5,1.1,2.5),blue,.2)
            for side in (-1,1):
                leg=cube("Worker leg",(x+side*.5,-4,1.5),(.38,.45,2),shadow,.12)
                arm=cube("Worker arm",(x+side*1.1,-4,3.9),(.35,.4,2),sand,.12)
                arm.rotation_euler[1]=side*.25
                # Small repeated limb motion makes the worksite more than a camera pan.
                arm.keyframe_insert(data_path="rotation_euler",frame=1)
                arm.rotation_euler[1]+=side*.32
                arm.keyframe_insert(data_path="rotation_euler",frame=max(2,frames//2))
                arm.rotation_euler[1]-=side*.32
                arm.keyframe_insert(data_path="rotation_euler",frame=frames)
                leg.keyframe_insert(data_path="rotation_euler",frame=1)
                leg.rotation_euler[1]=side*.16
                leg.keyframe_insert(data_path="rotation_euler",frame=max(2,frames//2))
                leg.rotation_euler[1]=0
                leg.keyframe_insert(data_path="rotation_euler",frame=frames)
        sledge=cube("Stone sledge",(0,3,1),(26,5,1),shadow,.3)
        sledge.keyframe_insert(data_path="location",frame=1)
        sledge.location.x+=3
        sledge.keyframe_insert(data_path="location",frame=frames)
        for j in range(4): cube("Sledge stone",(-8+j*5,3,2.5),(4.5,4,3),pale,.2)
    elif index==6:
        # Cutaway pyramid with open stone shell and interior chambers.
        pyramid(0,0,42,22)
        cube("Grand gallery",(0,-3,9),(4,24,5),dark)
        cube("King chamber",(0,-15,5),(12,8,5),shadow)
        for j in range(7):
            cube("Ascending passage",(0,8-j*2,5+j*.7),(2,4,1),blue,.1)
        text3d("CHAMBER",(7,-16,7),1.5,white)
    elif index==7:
        pyramid(0,0,40,23)
        # Muon path lines and a translucent 3D void volume.
        bpy.ops.mesh.primitive_uv_sphere_add(segments=32,ring_count=16,radius=1,location=(0,1,18))
        void=bpy.context.object; void.name="Detected large void"; void.scale=(8,3,2); void.data.materials.append(blue)
        for j in range(9):
            curve=bpy.data.curves.new("Muon scan path","CURVE"); curve.dimensions="3D"; curve.bevel_depth=.045; curve.bevel_resolution=2
            spline=curve.splines.new("POLY"); spline.points.add(1)
            spline.points[0].co=(-24+j*6,-18,30,1); spline.points[1].co=(24-j*3,18,5,1)
            ob=bpy.data.objects.new("Muon scan ray",curve); sc.collection.objects.link(ob); ob.data.materials.append(blue)
        text3d("MUON SCAN  /  DETECTED SPACE",(-20,-25,2),2.0,white)
    elif index==8:
        # Narrow north-face passage with repeating stone voussoirs and travelling light.
        for j in range(14):
            z=j*2.2
            cube("Corridor left wall",(-3,0,z),(1,16,2.1),pale,.08)
            cube("Corridor right wall",(3,0,z),(1,16,2.1),sand,.08)
            cube("Corridor ceiling",(0,0,z+1.5),(6,16,.7),shadow,.05)
        uv("Corridor light",(0,5,24),(2,2,2),gold)
        text3d("NORTH FACE PASSAGE",( -5,-10,1),1.2,white)
    else:
        pyramid(0,0,40,24)
    # Camera choreography varies per chapter, with real parallax and moving 3D objects.
    target=(0,0,8)
    if index==8:
        a=(0,-24,14); b=(0,10,12); target=(0,0,12)
    elif index==6:
        a=(30,-44,25); b=(8,-28,12); target=(0,0,9)
    elif index in (1,3):
        a=(72,-34,28); b=(22,-62,19); target=(0,0,5)
    elif index in (4,7):
        a=(38,-58,24); b=(12,-35,17); target=(0,0,8)
    else:
        a=(65,-75,42); b=(42,-58,28); target=(0,0,9)
    cam=light_camera(target,distance=100,angle=0,elev=32)
    animate_camera(cam,1,frames,a,b,target,(0,0,9))
    # Animate a few visible elements so shots are not static image pans.
    for ob in [o for o in sc.objects if o.name in ("Detected large void","Low desert sun")]:
        ob.location.z-=1.5; ob.keyframe_insert(data_path="location",frame=1)
        ob.location.z+=3; ob.keyframe_insert(data_path="location",frame=frames)
    sc.frame_set(1)
    frame_dir=root/(out.stem+"-frames")
    frame_dir.mkdir(parents=True,exist_ok=True)
    end_frame = min(frames, end_frame if end_frame is not None else frames)
    for f in range(max(1, start_frame), end_frame + 1):
        frame_path = frame_dir / f"frame_{f:04d}.png"
        if frame_path.exists() and frame_path.stat().st_size > 256:
            with frame_path.open("rb") as check:
                if check.read(8) == b"\\x89PNG\\r\\n\\x1a\\n":
                    continue
            frame_path.unlink(missing_ok=True)
        sc.frame_set(f)
        temp_path = frame_dir / f"frame_{f:04d}.tmp.png"
        sc.render.filepath = str(temp_path)
        bpy.ops.render.render(write_still=True)
        if not temp_path.exists() or temp_path.stat().st_size <= 256:
            raise RuntimeError(f"FRAME_WRITE_FAILED:{f}")
        os.replace(temp_path, frame_path)
    if not encode:
        print("FRAME_BATCH_COMPLETE", index + 1, start_frame, end_frame, flush=True)
        return
    pattern=str(frame_dir/"frame_%04d.png")
    subprocess.run(["ffmpeg","-y","-framerate",str(FPS),"-i",pattern,
                    "-vf",f"scale={W}:{H}:flags=lanczos",
                    "-c:v","libx264","-preset","veryfast","-crf","18",
                    "-pix_fmt","yuv420p","-r","24","-movflags","+faststart",str(out)],check=True)
    if not out.exists() or out.stat().st_size<100_000:
        raise RuntimeError("Encoded chapter is missing or unexpectedly small: "+str(out))
    import shutil
    shutil.rmtree(frame_dir,ignore_errors=True)

if "--chapter" in args:
    def arg_value(flag):
        try: return args[args.index(flag)+1]
        except (ValueError,IndexError): raise RuntimeError("Missing argument: "+flag)
    chapter=int(arg_value("--chapter"))
    start_frame=int(arg_value("--start-frame"))
    end_frame=int(arg_value("--end-frame"))
    if chapter < 1 or chapter > len(voice_files):
        raise RuntimeError("CHAPTER_INDEX_OUT_OF_RANGE")
    voice=voice_files[chapter-1]
    frame_count=max(36,int((dur(voice)+.35)*FPS))
    shot(chapter-1,frame_count,root/f"3d-chapter-{chapter:02d}.mp4",
         start_frame=start_frame,end_frame=end_frame,encode=False)
else:
    for i,v in enumerate(voice_files):
        frames=max(36,int((dur(v)+.35)*FPS))
        out=root/f"3d-chapter-{i+1:02d}.mp4"
        if out.exists() and out.stat().st_size>100_000:
            try:
                meta=json.loads(subprocess.check_output(
                    ["ffprobe","-v","error","-show_streams","-show_format","-of","json",str(out)],text=True))
                video=next(s for s in meta["streams"] if s.get("codec_type")=="video")
                actual=float(meta["format"]["duration"])
                expected=dur(v)
                fps_num,fps_den=map(int,video.get("avg_frame_rate","0/1").split("/"))
                fps=fps_num/max(1,fps_den)
                valid=(video.get("codec_name")=="h264" and video.get("width")==W and
                       video.get("height")==H and abs(fps-24)<0.1 and
                       abs(actual-expected)<1.0 and out.stat().st_size>100_000)
                if valid:
                    probe=subprocess.run(["ffmpeg","-v","error","-i",str(out),"-f","null","-"],
                                         stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
                    valid=(probe.returncode==0)
                if valid:
                    print("REUSE_VALID_CHAPTER",i+1,str(out),flush=True)
                    continue
            except Exception as exc:
                print("CHECKPOINT_REJECTED",i+1,str(exc),flush=True)
            out.unlink(missing_ok=True)
        print("RENDER_3D_CHAPTER",i+1,"frames",frames,flush=True)
        shot(i,frames,out)
    print("TRUE_3D_CHAPTERS_COMPLETE",len(voice_files),flush=True)
