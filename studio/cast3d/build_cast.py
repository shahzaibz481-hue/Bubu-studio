"""Bubu Toons cast builder (prototype): Munna (girl, ~5) and Mama (her maternal uncle).
Each body is ONE smooth fused mesh (parts -> voxel remesh -> smooth), rigged with an armature
(automatic weights); eyes, brows, mouth and hair ride on the head bone."""
import bpy, bmesh, math, sys, os  # noqa
from mathutils import Vector  # noqa: F811
from mathutils import Vector

def hexc(h):
    h = h.lstrip("#"); c = [int(h[i:i+2], 16)/255 for i in (0, 2, 4)]
    return tuple((x/12.92 if x <= 0.04045 else ((x+0.055)/1.055)**2.4) for x in c) + (1.0,)

_M = {}
def mat(name, col, rough=0.5, sss=0.0, sheen=0.0, emit=0.0, coat=0.0):
    if name in _M: return _M[name]
    m = bpy.data.materials.new(name); m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = hexc(col); b.inputs["Roughness"].default_value = rough
    if sss:
        b.inputs["Subsurface Weight"].default_value = sss
        b.inputs["Subsurface Radius"].default_value = (1.0, 0.4, 0.25); b.inputs["Subsurface Scale"].default_value = 0.03
    if sheen: b.inputs["Sheen Weight"].default_value = sheen
    if coat: b.inputs["Coat Weight"].default_value = coat
    if emit:
        b.inputs["Emission Color"].default_value = hexc(col); b.inputs["Emission Strength"].default_value = emit
    m.diffuse_color = hexc(col); _M[name] = m; return m

def floral(name, base, dot, scale=22.0):
    """Pink cloth with small white flowers (Voronoi cells -> round dots), like Munna's dress."""
    if name in _M: return _M[name]
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree
    b = nt.nodes["Principled BSDF"]; b.inputs["Roughness"].default_value = 0.75; b.inputs["Sheen Weight"].default_value = 0.5
    tc = nt.nodes.new("ShaderNodeTexCoord"); vo = nt.nodes.new("ShaderNodeTexVoronoi"); vo.inputs["Scale"].default_value = float(scale)
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.16; ramp.color_ramp.elements[0].color = hexc(dot)
    ramp.color_ramp.elements[1].position = 0.2; ramp.color_ramp.elements[1].color = hexc(base)
    nt.links.new(tc.outputs["Object"], vo.inputs["Vector"]); nt.links.new(vo.outputs["Distance"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], b.inputs["Base Color"])
    m.diffuse_color = hexc(base); _M[name] = m; return m

def denim(name, col):
    if name in _M: return _M[name]
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree
    b = nt.nodes["Principled BSDF"]; b.inputs["Roughness"].default_value = 0.85
    tc = nt.nodes.new("ShaderNodeTexCoord"); nz = nt.nodes.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 180
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    c0 = hexc(col); ramp.color_ramp.elements[0].color = tuple(x*0.8 for x in c0[:3]) + (1,); ramp.color_ramp.elements[1].color = tuple(min(1, x*1.25) for x in c0[:3]) + (1,)
    nt.links.new(tc.outputs["Object"], nz.inputs["Vector"]); nt.links.new(nz.outputs["Fac"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], b.inputs["Base Color"])
    m.diffuse_color = c0; _M[name] = m; return m

def activate(o):
    for x in bpy.context.selected_objects: x.select_set(False)
    o.select_set(True); bpy.context.view_layer.objects.active = o

def sphere(name, loc, scale, seg=48):
    bpy.ops.mesh.primitive_uv_sphere_add(radius=1, location=loc, segments=seg, ring_count=seg//2)
    o = bpy.context.object; o.name = name; o.scale = scale
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    bpy.ops.object.shade_smooth()
    return o

def tube(name, pts, radii):
    """A smooth tube through pts with per-point radius (skin modifier), applied."""
    me = bpy.data.meshes.new(name); me.from_pydata(pts, [(i, i+1) for i in range(len(pts)-1)], [])
    o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o)
    o.modifiers.new("skin", "SKIN")
    for i, r in enumerate(radii):
        me.skin_vertices[0].data[i].radius = (r, r)
    me.skin_vertices[0].data[0].use_root = True
    o.modifiers.new("sub", "SUBSURF").levels = 2
    activate(o)
    for md in list(o.modifiers): bpy.ops.object.modifier_apply(modifier=md.name)
    return o

def fuse(name, parts, voxel, smooth_iter=12):
    activate(parts[0])
    for p in parts[1:]: p.select_set(True)
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)  # every part's origin at the world centre
    bpy.ops.object.join()
    o = bpy.context.object; o.name = name
    o.data.remesh_voxel_size = voxel; o.data.remesh_voxel_adaptivity = 0.0
    bpy.ops.object.voxel_remesh()
    sm = o.modifiers.new("sm", "CORRECTIVE_SMOOTH"); sm.iterations = smooth_iter; sm.smooth_type = "LENGTH_WEIGHTED"
    sm.use_only_smooth = True
    bpy.ops.object.modifier_apply(modifier="sm")
    bpy.ops.object.shade_smooth()
    return o

def paint_regions(o, rule, mats):
    """Assign a material to every face from its centre (x, y, z) by rule() -> material index."""
    for m in mats: o.data.materials.append(m)
    for f in o.data.polygons:
        f.material_index = rule(f.center)

class Char:
    pass

def build(key, d):
    """d: the character sheet (proportions + colours)."""
    # render3d resets Blender between videos (main, then the Shorts, on one machine): cached materials are gone then
    for m_ in list(_M.values()):
        try:
            m_.name
        except ReferenceError:
            _M.clear()
            break
    H = d["H"]; c = Char(); c.key = key; c.d = d
    hr = d["head_r"]; hz = H - hr * 1.02           # head centre
    nz = hz - hr * 0.95                             # neck
    sh = nz - H * 0.025                             # shoulder line
    hip = d["hip"] * H
    sw = d["shoulder_w"] * H; hw = d["hip_w"] * H
    parts = []
    # head (slightly wider cheeks for a cute face), ears, nose
    parts.append(sphere(key+"_skull", (0, 0, hz), (hr*1.0, hr*0.94, hr*1.0)))
    parts.append(sphere(key+"_cheeks", (0, -hr*0.18, hz - hr*0.28), (hr*0.86, hr*0.74, hr*0.62)))
    for s in (-1, 1):
        parts.append(sphere(f"{key}_ear{s}", (s*hr*0.97, hr*0.05, hz - hr*0.08), (hr*0.16, hr*0.1, hr*0.22), 24))
    parts.append(sphere(key+"_nose", (0, -hr*0.93, hz - hr*0.2), (hr*0.1, hr*0.09, hr*0.08), 24))
    # neck + torso + belly + skirt / kurta flare
    parts.append(tube(key+"_neck", [(0, 0, nz - H*0.04), (0, 0, nz + hr*0.3)], [d["neck_r"]*H]*2))
    tz = (sh + hip) / 2
    parts.append(sphere(key+"_chest", (0, 0, sh - H*0.06), (sw*0.62, d["depth"]*H, H*0.09)))
    parts.append(sphere(key+"_belly", (0, -H*0.005, tz), (hw*0.95, d["depth"]*H*1.05, (sh - hip)*0.62)))
    parts.append(sphere(key+"_pelvis", (0, 0, hip), (hw, d["depth"]*H*0.95, H*0.07)))
    c.d = d
    # arms in an A-pose (45 deg) with mitten hands and a thumb
    ul, fl = d["arm"][0]*H, d["arm"][1]*H; ar = d["arm_r"]*H
    a = math.radians(48)
    c.arm_pts = {}
    for s in (-1, 1):
        p0 = Vector((s*sw*0.5, 0, sh - H*0.02))
        p1 = p0 + Vector((s*math.sin(a)*ul, 0, -math.cos(a)*ul))
        p2 = p1 + Vector((s*math.sin(a)*fl, -0.0, -math.cos(a)*fl))
        parts.append(tube(f"{key}_arm{s}", [tuple(p0), tuple(p1), tuple(p2)], [ar*1.05, ar*0.9, ar*0.8]))
        hc = p2 + Vector((s*math.sin(a), 0, -math.cos(a))) * ar*1.1
        parts.append(sphere(f"{key}_hand{s}", tuple(hc), (ar*1.25, ar*0.8, ar*1.45), 32))
        th = hc + Vector((s*0.2*ar, -ar*0.75, ar*0.45))
        parts.append(sphere(f"{key}_thumb{s}", tuple(th), (ar*0.45, ar*0.45, ar*0.6), 24))
        c.arm_pts[s] = (p0, p1, p2, hc + Vector((s*math.sin(a), 0, -math.cos(a)))*ar*1.2)
    # legs and shoes
    ll = d["leg"]*H; lr = d["leg_r"]*H; lx = hw*0.5
    c.leg_pts = {}
    for s in (-1, 1):
        p0 = Vector((s*lx, 0, hip)); p1 = Vector((s*lx*1.02, -0.005*H, hip - ll*0.5)); p2 = Vector((s*lx*1.04, 0, d["shoe_h"]*H))
        parts.append(tube(f"{key}_leg{s}", [tuple(p0), tuple(p1), tuple(p2)], [lr*1.15, lr*0.95, lr*0.8]))
        sz = d["shoe"]
        parts.append(sphere(f"{key}_shoe{s}", (p2.x, -sz[1]*H*0.35, sz[2]*H*0.5), (sz[0]*H, sz[1]*H, sz[2]*H*0.62), 32))
        c.leg_pts[s] = (p0, p1, p2, Vector((p2.x, -sz[1]*H*0.9, 0.01)))
    body = fuse(key+"_body", parts, d["voxel"])
    c.body = body
    c.skirt = None; c.extras = []
    if d.get("hood"):  # the hoodie's hood lying on the upper back
        hd_ = sphere(key + "_hood", (0, d["depth"]*H*0.95, sh + H*0.005), (sw*0.4, d["depth"]*H*0.6, H*0.07), 32)
        hd_.data.materials.append(mat(f"{key}_hoodie", d["hood"], 0.8, sheen=0.6)); c.extras.append((hd_, "chest"))
        for s_ in (-1, 1):  # drawstrings
            st = sphere(f"{key}_string{s_}", (s_*sw*0.13, -d["depth"]*H*1.02, sh - H*0.05), (H*0.006, H*0.006, H*0.04), 12)
            st.data.materials.append(mat("white_str", "#FFFFFF", 0.5)); c.extras.append((st, "chest"))
    if d.get("flare"):
        z0, z1, r1, col = d["flare"]
        r0 = hw * 1.08
        zm = z0 * H - (z0 - z1) * H * 0.35
        prof = [(r0 * 0.96, z0 * H + 0.01 * H), (r0, z0 * H), (r0 + (r1 * H - r0) * 0.45, zm), (r1 * H * 0.97, z1 * H + 0.015 * H), (r1 * H, z1 * H)]
        me = bpy.data.meshes.new(key + "_skirt")
        me.from_pydata([(x, 0, z) for x, z in prof], [(i, i + 1) for i in range(len(prof) - 1)], [])
        sk = bpy.data.objects.new(key + "_skirt", me); bpy.context.scene.collection.objects.link(sk)
        scr = sk.modifiers.new("lathe", "SCREW"); scr.steps = 64; scr.render_steps = 64; scr.use_merge_vertices = True
        sol = sk.modifiers.new("thick", "SOLIDIFY"); sol.thickness = 0.008 * H
        sk.modifiers.new("sub", "SUBSURF").levels = 2
        activate(sk)
        for md in list(sk.modifiers): bpy.ops.object.modifier_apply(modifier=md.name)
        sk.scale = (1, d["depth"] / d["hip_w"] * 1.15, 1); bpy.ops.object.transform_apply(scale=True)
        bpy.ops.object.shade_smooth(); sk.data.materials.append(floral(key + "_hem", *col[7:].split(",")) if col.startswith("floral:") else mat(key + "_hem", col, 0.75, sheen=0.5))
        # white lace band at the hem
        bpy.ops.mesh.primitive_torus_add(major_radius=r1 * H * 0.99, minor_radius=0.014 * H, location=(0, 0, z1 * H + 0.01 * H), major_segments=96, minor_segments=12)
        lace = bpy.context.object; lace.name = key + "_lace"; lace.scale = (1, d["depth"] / d["hip_w"] * 1.15, 0.9)
        bpy.ops.object.transform_apply(scale=True); bpy.ops.object.shade_smooth(); lace.data.materials.append(mat("lace", "#FFF8F4", 0.6, sheen=0.6))
        c.lace = lace
        c.skirt = sk
    # regions -> materials
    def cloth(n, col, r, sh_):
        if col.startswith("floral:"): return floral(f"{key}_{n}", *col[7:].split(","))
        if col.startswith("denim:"): return denim(f"{key}_{n}", col[6:])
        return mat(f"{key}_{n}", col, r, sheen=sh_)
    M = [mat(key+"_skin", d["skin"], 0.45, sss=0.15)] + [cloth(*x) for x in d["cloth"]]
    paint_regions(body, d["regions"](c, H, hz, hr, sh, hip, sw, hw), M)
    c.hz, c.hr, c.sh, c.hip, c.nz = hz, hr, sh, hip, nz
    face(c, d); hair(c, d)
    rig(c, d)
    return c

def _surface(body, x, z, fallback_y):
    """Where a ray from the front hits the face at (x, z): (point, outward normal)."""
    ok, loc, nrm, _ = body.ray_cast(Vector((x, -5.0, z)), Vector((0, 1, 0)))
    if not ok:
        return Vector((x, fallback_y, z)), Vector((0, -1, 0))
    return Vector(loc), Vector(nrm).normalized()


def _place(name, at, rot, local, scale, mat_, seg=24):
    """A small ellipsoid in a part's own frame (rot: quaternion, local: offset in that frame)."""
    o = sphere(name, (0, 0, 0), scale, seg)
    o.location = at + rot @ Vector(local)
    o.rotation_mode = "QUATERNION"; o.rotation_quaternion = rot
    o.data.materials.append(mat_)
    return o


def _arc(name, at, rot, R, r, z_min, mat_):
    """The upper arc of a thin ring lying on the face (eyeliner, brows)."""
    bpy.ops.mesh.primitive_torus_add(major_radius=R, minor_radius=r, major_segments=48, minor_segments=8, rotation=(math.pi / 2, 0, 0))
    o = bpy.context.object; o.name = name
    bpy.ops.object.transform_apply(rotation=True)
    bm = bmesh.new(); bm.from_mesh(o.data)
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if v.co.z < z_min], context="VERTS"); bm.to_mesh(o.data); bm.free()
    bpy.ops.object.shade_smooth()
    o.location = at; o.rotation_mode = "QUATERNION"; o.rotation_quaternion = rot
    o.data.materials.append(mat_)
    return o


def face(c, d):
    """Eyes, brows, cheeks and mouth placed ON the face surface (ray cast), each turned to follow the head's curve."""
    key, hz, hr = c.key, c.hz, c.hr
    c.face = []
    er = hr * d["eye"]; ex = hr * d["eye_x"]; ez = hz - hr*0.08
    white = mat("eye_white", "#FFFFFF", 0.35, coat=0.3, emit=0.35)  # stays white in shade (no grey "glasses")
    iris = mat(key+"_iris", d["iris"], 0.25, coat=0.25)
    dark = mat("eye_pupil", "#120A06", 0.35, coat=0.15); shine = mat("eye_shine", "#FFFFFF", 0.1, emit=4.0)
    liner = mat(key + "_liner", "#2A160E", 0.4); browm = mat(key+"_brows", d["hair_col"], 0.5)
    c.eyes = []
    for s_ in (-1, 1):
        at, n = _surface(c.body, s_*ex, ez, -hr*0.85)
        rot = n.to_track_quat("-Y", "Z")
        C = at - n * (er * 0.3)                                     # the eyeball sits a little inside the face
        e = _place(f"{key}_eyeW{s_}", C, rot, (0, 0, 0), (er, er*0.62, er*1.12), white, 32)
        i = _place(f"{key}_iris{s_}", C, rot, (0, -er*0.56, -er*0.05), (er*0.74, er*0.1, er*0.84), iris, 32)
        p = _place(f"{key}_pupil{s_}", C, rot, (0, -er*0.62, -er*0.05), (er*0.4, er*0.06, er*0.46), dark, 24)
        h1 = _place(f"{key}_sh{s_}", C, rot, (-er*0.26, -er*0.69, er*0.3), (er*0.2, er*0.04, er*0.2), shine, 16)
        h2 = _place(f"{key}_sh2{s_}", C, rot, (er*0.26, -er*0.69, -er*0.35), (er*0.09, er*0.03, er*0.09), shine, 12)
        ln = _arc(f"{key}_liner{s_}", C + rot @ Vector((0, -er*0.5, -er*0.05)), rot, er*1.0, er*(0.075 if d.get("lashes") else 0.05),
                  er*(0.25 if d.get("lashes") else 0.45), liner)
        parts = [e, i, p, h1, h2, ln]
        if d.get("lashes"):  # two little flicks at the outer corner
            for k in range(2):
                l = _place(f"{key}_lash{s_}{k}", C, rot, (s_*er*(0.9 + 0.12*k), -er*0.5, er*(0.55 - 0.3*k)), (er*0.22, er*0.05, er*0.06), liner, 12)
                l.rotation_quaternion = rot @ Vector((0, 1, 0)).to_track_quat("Y", "Z") if False else l.rotation_quaternion
                parts.append(l)
        bat, bn = _surface(c.body, s_*ex, ez + er*1.3, -hr*0.8)
        brot = bn.to_track_quat("-Y", "Z")
        br = _arc(f"{key}_brow{s_}", bat + bn * (er*0.02) - brot @ Vector((0, 0, er*0.75)), brot, er*0.85, er*0.07, er*0.62, browm)
        c.eyes.append(dict(white=e, iris=i, pupil=p, shine=(h1, h2), liner=ln, brow=br))
        cat_, cn = _surface(c.body, s_*hr*0.58, hz - hr*0.36, -hr*0.7)
        bl = _place(f"{key}_blush{s_}", cat_ + cn * (hr*0.005), cn.to_track_quat("-Y", "Z"), (0, 0, 0), (hr*0.17, hr*0.02, hr*0.1),
                    mat("blush", "#FF9DB2", 0.6), 24)
        c.face += parts + [br, bl]
    # mouth: a soft "D" smile (lower half of a flat disc) lying on the face
    mz = hz - hr*0.5
    mat_at, mn = _surface(c.body, 0, mz + hr*0.06, -hr*0.83)
    bpy.ops.mesh.primitive_cylinder_add(vertices=48, radius=hr*0.2, depth=hr*0.04, rotation=(math.pi/2, 0, 0))
    m = bpy.context.object; m.name = key + "_mouth"
    bm = bmesh.new(); bm.from_mesh(m.data)
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if v.co.y > 0.0], context="VERTS")
    bm.to_mesh(m.data); bm.free()
    bpy.ops.object.shade_smooth()
    m.location = mat_at + mn * (hr*0.005); m.rotation_euler = (math.pi/2 + math.asin(max(-0.6, min(0.6, mn.z))) * -1, 0, 0)
    m.data.materials.append(mat("mouth", "#8A2234", 0.35))
    c.mouth = m; c.face.append(m)

def hair(c, d):
    key, hz, hr = c.key, c.hz, c.hr
    hm = mat(key+"_hairm", d["hair_col"], 0.55, coat=0.1)
    # a closed cap set back and up: the face pokes out in front of it, so forehead and face stay open
    parts = [sphere(key+"_hcap", (0, hr*0.2, hz + hr*0.13), (hr*1.07, hr*1.0, hr*1.0))]
    style = d["hair"]
    if style == "pigtails":
        for k, x in enumerate((-0.55, -0.2, 0.2, 0.55)):  # soft bangs
            parts.append(sphere(f"{key}_bang{k}", (x*hr, -hr*0.72, hz + hr*0.5 - abs(x)*hr*0.25), (hr*0.3, hr*0.2, hr*0.22), 24))
        for s in (-1, 1):
            parts.append(sphere(f"{key}_pig{s}", (s*hr*1.12, hr*0.25, hz + hr*0.15), (hr*0.34, hr*0.3, hr*0.42), 32))
            parts.append(sphere(f"{key}_pigb{s}", (s*hr*1.28, hr*0.3, hz - hr*0.25), (hr*0.24, hr*0.22, hr*0.34), 24))
    elif style == "long":  # long, slightly wavy hair falling down the back, strands framing the face
        parts.append(sphere(key+"_back", (0, hr*0.45, hz - hr*0.75), (hr*1.08, hr*0.55, hr*1.35), 40))
        for k, x in enumerate((-0.42, 0.0, 0.42)):  # a soft fringe, swept a little to the side
            parts.append(sphere(f"{key}_fr{k}", (x*hr, -hr*0.66, hz + hr*0.6 - abs(x - 0.15)*hr*0.28), (hr*0.46, hr*0.24, hr*0.22), 32))
        for s_ in (-1, 1):  # two soft wavy locks on each side, one smooth tube each
            for k, (dx, dy, n, r) in enumerate(((0.95, 0.05, 9, 0.27), (0.85, 0.35, 10, 0.3))):
                pts = [(s_*(hr*(dx + 0.05*j) + hr*0.07*math.sin(j*1.1 + k)), hr*(dy + 0.03*j), hz + hr*0.2 - j*hr*0.24) for j in range(n)]
                parts.append(tube(f"{key}_lock{s_}{k}", pts, [hr*r*(1.0 - 0.25*j/n) for j in range(n)]))
    elif style == "messy":  # thick, tousled boy's hair with a fringe
        parts.append(sphere(key+"_top", (0, hr*0.05, hz + hr*0.55), (hr*1.02, hr*0.95, hr*0.6), 36))
        for k, (x, y, z, a) in enumerate(((-0.45, -0.72, 0.58, 0.35), (0.12, -0.78, 0.6, -0.15), (0.62, -0.55, 0.55, -0.55),
                                          (0.0, -0.2, 1.0, 0.0), (-0.55, 0.05, 0.92, 0.4))):
            t = sphere(f"{key}_tuft{k}", (x*hr, y*hr, hz + z*hr), (hr*0.42, hr*0.3, hr*0.24), 24); t.rotation_euler = (0.3, a, 0); parts.append(t)
        for s_ in (-1, 1):
            parts.append(sphere(f"{key}_side{s_}", (s_*hr*0.92, hr*0.1, hz + hr*0.15), (hr*0.18, hr*0.5, hr*0.45), 20))
    elif style == "quiff":
        parts.append(sphere(key+"_quiff", (hr*0.12, -hr*0.5, hz + hr*0.7), (hr*0.66, hr*0.42, hr*0.3), 32))
        parts.append(sphere(key+"_quiff2", (-hr*0.25, -hr*0.62, hz + hr*0.55), (hr*0.38, hr*0.28, hr*0.22), 24))
    h = fuse(key + "_hair", parts, hr*0.025, 18); h.data.materials.append(hm)
    c.hair = h
    if d.get("headband"):  # Munna's pink headband with a big bow on the left
        bw = mat(key+"_bow", d["headband"], 0.45, sheen=0.6)
        bpy.ops.mesh.primitive_torus_add(major_radius=hr*1.09, minor_radius=hr*0.06, location=(0, hr*0.05, hz + hr*0.12),
                                         rotation=(math.radians(90 - 22), 0, 0), major_segments=64, minor_segments=12)
        hb = bpy.context.object; hb.name = key + "_band"
        bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
        bm = bmesh.new(); bm.from_mesh(hb.data)  # keep only the arc over the head (no strap under the chin)
        bmesh.ops.delete(bm, geom=[v for v in bm.verts if v.co.z < hz + hr*0.35], context="VERTS"); bm.to_mesh(hb.data); bm.free()
        bpy.ops.object.shade_smooth(); hb.data.materials.append(bw); c.face.append(hb)
        bx, by, bz = -hr*0.55, -hr*0.25, hz + hr*0.98
        for t in (-1, 1):
            b = sphere(f"{key}_bowl{t}", (bx + t*hr*0.26, by, bz + hr*0.04), (hr*0.26, hr*0.12, hr*0.2), 24); b.rotation_euler = (0.2, t*0.35, 0.3)
            b.data.materials.append(floral(key+"_bowf", d["headband"], "#FFFFFF", 60.0)); c.face.append(b)
        k = sphere(key+"_bowk", (bx, by - hr*0.04, bz), (hr*0.1, hr*0.1, hr*0.1), 16); k.data.materials.append(bw); c.face.append(k)
    if style == "pigtails":  # bows
        bw = mat(key+"_bow", d["bow"], 0.35, sheen=0.4)
        for s in (-1, 1):
            for t in (-1, 1):
                b = sphere(f"{key}_bow{s}{t}", (s*hr*1.05 + t*hr*0.13, hr*0.12, hz + hr*0.5), (hr*0.14, hr*0.07, hr*0.1), 20)
                b.rotation_euler = (0, t*0.5, 0); b.data.materials.append(bw); c.face.append(b)
            k = sphere(f"{key}_bowk{s}", (s*hr*1.05, hr*0.1, hz + hr*0.5), (hr*0.06, hr*0.06, hr*0.06), 16); k.data.materials.append(bw); c.face.append(k)

def rig(c, d):
    key = c.key
    arm = bpy.data.armatures.new(key + "_rig"); ob = bpy.data.objects.new(key + "_rig", arm)
    bpy.context.scene.collection.objects.link(ob); activate(ob)
    bpy.ops.object.mode_set(mode="EDIT")
    eb = arm.edit_bones
    def B(n, h, t, parent=None):
        b = eb.new(n); b.head = Vector(h); b.tail = Vector(t)
        if parent: b.parent = eb[parent]; b.use_connect = False
        return b
    H = d["H"]
    B("root", (0, 0, 0), (0, 0.2*H, 0))
    B("hips", (0, 0, c.hip), (0, 0, c.hip + H*0.08), "root")
    B("spine", (0, 0, c.hip + H*0.08), (0, 0, c.sh - H*0.08), "hips")
    B("chest", (0, 0, c.sh - H*0.08), (0, 0, c.nz - H*0.02), "spine")
    B("neck", (0, 0, c.nz - H*0.02), (0, 0, c.hz - c.hr*0.5), "chest")
    B("head", (0, 0, c.hz - c.hr*0.5), (0, 0, c.hz + c.hr*1.1), "neck")
    for s, side in ((-1, "R"), (1, "L")):
        p0, p1, p2, p3 = c.arm_pts[s]
        B("upper_arm."+side, p0, p1, "chest"); B("forearm."+side, p1, p2, "upper_arm."+side); B("hand."+side, p2, p3, "forearm."+side)
        q0, q1, q2, q3 = c.leg_pts[s]
        B("thigh."+side, q0, q1, "hips"); B("shin."+side, q1, q2, "thigh."+side); B("foot."+side, q2, q3, "shin."+side)
    bpy.ops.object.mode_set(mode="OBJECT")
    activate(c.body); ob.select_set(True); bpy.context.view_layer.objects.active = ob
    bpy.ops.object.parent_set(type="ARMATURE_AUTO")
    for o in c.face + [c.hair]:
        o.parent = ob; o.parent_type = "BONE"; o.parent_bone = "head"
        o.matrix_parent_inverse = (ob.matrix_world @ ob.pose.bones["head"].matrix @ __import__("mathutils").Matrix.Translation((0, ob.pose.bones["head"].length, 0))).inverted() if False else o.matrix_parent_inverse
    # BONE parenting: keep world position -> set inverse to the bone's tail matrix
    bpy.context.view_layer.update()
    pb = ob.pose.bones["head"]
    import mathutils
    inv = (ob.matrix_world @ pb.matrix @ mathutils.Matrix.Translation((0, pb.length, 0))).inverted()
    for o in c.face + [c.hair]:
        o.matrix_parent_inverse = inv
    if c.skirt is not None:
        hb = ob.pose.bones["hips"]
        c.skirt.parent = ob; c.skirt.parent_type = "BONE"; c.skirt.parent_bone = "hips"
        inv_h = (ob.matrix_world @ hb.matrix @ mathutils.Matrix.Translation((0, hb.length, 0))).inverted()
        for o in (c.skirt, getattr(c, "lace", None)):
            if o is None: continue
            o.parent = ob; o.parent_type = "BONE"; o.parent_bone = "hips"; o.matrix_parent_inverse = inv_h
    for o, bn in c.extras:
        b_ = ob.pose.bones[bn]
        o.parent = ob; o.parent_type = "BONE"; o.parent_bone = bn
        o.matrix_parent_inverse = (ob.matrix_world @ b_.matrix @ mathutils.Matrix.Translation((0, b_.length, 0))).inverted()
    c.rig = ob
    nverts = len(c.body.data.vertices)
    ok = sum(1 for v in c.body.data.vertices if len(v.groups) > 0)
    print(f"{key}: body {nverts} verts, weighted {ok}/{nverts}")

# ---------------------------------------------------------------- the two characters
def along_arm(c, p):
    """0 at the shoulder .. 1 at the wrist, or None when p is not on an arm."""
    p = Vector(p)
    for s in (-1, 1):
        p0, p1, p2, p3 = c.arm_pts[s]
        if s * p.x < abs(p0.x) * 0.9:
            continue
        L = (p3 - p0).length; u = (p3 - p0) / L
        t = max(0.0, min(L, (p - p0).dot(u)))
        if (p - (p0 + u * t)).length < c.d["arm_r"] * c.d["H"] * 2.4:
            return t / L
    return None

def munna_regions(c, H, hz, hr, sh, hip, sw, hw):
    def rule(p):
        if p.z > sh + H*0.035: return 0                     # head / neck: skin
        a = along_arm(c, p)
        if a is not None and p.z < sh + H*0.035:
            if a > 0.8: return 0                            # hands
            return 4 if a > 0.68 else 1                     # 3/4 sleeve with a white lace cuff
        if p.z < 0.06*H: return 3                           # pink shoes
        if p.z < 0.47*H: return 2                           # pink leggings
        return 1                                            # floral dress
    return rule
MUNNA = dict(H=1.15, head_r=0.235, hip=0.38, shoulder_w=0.27, hip_w=0.18, depth=0.095, neck_r=0.04,
             arm=(0.15, 0.13), arm_r=0.04, leg=0.33, leg_r=0.05, shoe=(0.05, 0.08, 0.075), shoe_h=0.05,
             flare=(0.5, 0.25, 0.27, "floral:#F25C9B,#FFFFFF,11"), voxel=0.006, skin="#FBDCCB", eye=0.3, eye_x=0.4, iris="#4A2A14",
             lashes=True, hair="long", hair_col="#3A2216", headband="#FF6FAE",
             cloth=[("dress", "floral:#F25C9B,#FFFFFF,11", 0.7, 0.5), ("leggings", "#F77FB0", 0.7, 0.4), ("shoes", "#FF8FC0", 0.3, 0.0),
                    ("lace", "#FFF8F4", 0.6, 0.6)], regions=munna_regions)

def mama_regions(c, H, hz, hr, sh, hip, sw, hw):
    def rule(p):
        if p.z > sh + H*0.035: return 0
        a = along_arm(c, p)
        if a is not None and p.z < sh + H*0.035:
            if a > 0.84: return 0                                        # hands
            return 4 if a > 0.74 else 1                                  # blue hoodie sleeve, white striped cuff
        if p.z < 0.025*H: return 4                                       # white sneaker soles
        if p.z < 0.075*H: return 5                                       # blue sneakers
        if p.z < hip - H*0.02: return 3                                  # jeans
        if p.z < hip + H*0.03: return 4                                  # white striped hoodie hem
        if p.y < 0 and abs(p.x) < sw*0.19: return 2                      # white T-shirt in the open zip
        return 1                                                         # blue hoodie
    return rule
MAMA = dict(H=1.15, head_r=0.225, hip=0.4, shoulder_w=0.3, hip_w=0.17, depth=0.09, neck_r=0.042,
            arm=(0.16, 0.14), arm_r=0.042, leg=0.35, leg_r=0.055, shoe=(0.055, 0.09, 0.07), shoe_h=0.05,
            voxel=0.006, skin="#EDC09E", eye=0.28, eye_x=0.39, iris="#4A2A14", lashes=False,
            hair="messy", hair_col="#2E1C12", hood="#1F4FC8",
            cloth=[("hoodie", "#1F4FC8", 0.8, 0.6), ("tshirt", "#FAFAFA", 0.8, 0.3), ("jeans", "denim:#2F4B7C", 0.85, 0.2),
                   ("white", "#FFFFFF", 0.5, 0.2), ("sneaker", "#2457D6", 0.45, 0.0)], regions=mama_regions)
