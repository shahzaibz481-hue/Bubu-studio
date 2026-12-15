"""The two Bubu Toons children as "picture actors" in the 3D world (owner's choice, 9 Dec 2026: "need best videos").

The owner's own pictures (docs/cast/munna_pose.jpg = the girl, mama_pose.jpg = the boy), cut out by
tools/make_cards.py into assets/card_<key>.png, stand in the 3D sets as cards that always turn to face the camera.
So they look exactly like the owner's art in every shot, lit and framed by the 3D camera, with a soft contact shadow.

They come alive with:
  * blinking (painted eyelids from the picture's own skin colour, with a lash line),
  * talking (the mouth closes and opens with the voice: a closed smile, the picture's open smile, a wide open mouth),
  * breathing, a bob while talking, bouncing walks, jumps with squash and stretch, dance sways, a happy little
    flip for "spin", leaning toward whoever is talking, drooping when sad, a pop when surprised.
  * Dec 15: forearms that swing at the elbow (tools/make_arms.py cuts them out of the picture), a head that tilts and
    nods on its own (the picture is a fine net whose upper part turns about the neck; long hair follows softly), a
    dress that swings a little.
Limits: they are seen from the front (the camera never goes behind them); upper arms and legs do not bend.
The interface matches ScanActor (root/rig, objs, pose, look, mouth_parts/mouth_hidden), so render3d uses it the same way.
"""
import math
import os

import bpy

ASSETS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "assets")
WORLD_H = 2.15  # render3d's kid height in world units

# measured on the cut-out pictures (fractions of the card: x from the left, y from the top)
FACE = {
    "munna": dict(eyes=((0.388, 0.238), (0.585, 0.238)), eye_w=0.118, eye_h=0.05, mouth=(0.49, 0.303), mouth_w=0.13, mouth_h=0.024,
                  height=1.04),  # the bow sits above her head
    "mama": dict(eyes=((0.355, 0.228), (0.63, 0.228)), eye_w=0.15, eye_h=0.044, mouth=(0.495, 0.294), mouth_w=0.19, mouth_h=0.022,
                 height=1.0),
}


# Dec 15: the neck (the head turns about it) and how far the forearms may swing from the picture's own pose:
# (down, up) in degrees and degrees per unit of the pose's arm_l / arm_r (0.35 = at rest)
NECK = {"munna": (0.5, 0.362), "mama": (0.5, 0.338)}
SWING = {"munna": (-7.0, 36.0, 34.0), "mama": (-4.0, 72.0, 62.0)}
NET = (30, 44)


def _ss(a, b, x):
    u = min(1.0, max(0.0, (x - a) / (b - a)))
    return u * u * (3 - 2 * u)


def _head_weight(key, fx, fy):
    """How much of the head's movement a point of the picture follows: 1 the head, 0 from the collar down; the girl's
    long hair beside the shoulders fades out slowly, so it swings after the head."""
    n = NECK[key][1]
    w = 1.0 - _ss(n - 0.012, n + 0.03, fy)
    if key == "munna":
        side = _ss(0.17, 0.27, abs(fx - 0.5))
        w = w * (1 - side) + side * (1.0 - _ss(n - 0.06, 0.57, fy))
    return w


def _net(name, w, h, nx, nz):
    """The picture plane as a fine net (upright, standing on z = 0), so that it can bend."""
    me = bpy.data.meshes.new(name)
    vs = [((i / nx - 0.5) * w, 0.0, j / nz * h) for j in range(nz + 1) for i in range(nx + 1)]
    fs = [(j * (nx + 1) + i, j * (nx + 1) + i + 1, (j + 1) * (nx + 1) + i + 1, (j + 1) * (nx + 1) + i) for j in range(nz) for i in range(nx)]
    me.from_pydata(vs, [], fs)
    uv = me.uv_layers.new(name="UVMap")
    for lp in me.loops:
        x, _, z = vs[lp.vertex_index]
        uv.data[lp.index].uv = (x / w + 0.5, z / h)
    me.update()
    o = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(o)
    return o


def available(key):
    return os.path.exists(os.path.join(ASSETS, f"card_{key}.png"))


def _skin(img, fx, fy, r=0.012):
    """Average colour of the picture around (fx, fy): the skin for eyelids and the closed mouth."""
    W, H = img.size
    box = (int((fx - r) * W), int((fy - r) * H), int((fx + r) * W), int((fy + r) * H))
    px = [p for p in img.crop(box).getdata() if p[3] > 250]
    n = max(1, len(px))
    return tuple(sum(p[i] for p in px) // n for i in range(3))


def _sprites(key, tmp):
    """Draw the eyelid and mouth pictures for one character (4x, then shrunk for clean edges)."""
    from PIL import Image, ImageDraw, ImageFilter
    f = FACE[key]
    img = Image.open(os.path.join(ASSETS, f"card_{key}.png")).convert("RGBA")
    W, H = img.size
    out = {}
    K = 4
    # Dec 10: eyelids made from the picture by tools/make_cards.py (skin shading carried across the eye, soft rim);
    # the drawn ovals below are the fallback (they showed as flat discs in close-ups)
    try:
        import json
        made = json.load(open(os.path.join(ASSETS, "card_lids.json"))).get(key)
    except (OSError, ValueError):
        made = None
    if made and all(os.path.exists(os.path.join(ASSETS, f"card_{key}_lid{i}.png")) for i in range(len(made))):
        for i, (fx, fy, fw, fh) in enumerate(made):
            out[f"lid{i}"] = (os.path.join(ASSETS, f"card_{key}_lid{i}.png"), fx, fy, fw, fh)
    # eyelid: a skin-coloured oval with the lash line along its lower curve
    for i, (ex, ey) in enumerate(f["eyes"] if not out else ()):
        skin = _skin(img, ex, ey + f["eye_h"] * 1.1, 0.01)
        w, h = int(f["eye_w"] * W * 1.2 * K), int(f["eye_h"] * H * 1.45 * K)
        s = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        d = ImageDraw.Draw(s)
        d.ellipse((0, 0, w - 1, h - 1), fill=skin + (255,))
        lw = max(2, int(h * 0.09))
        d.arc((int(w * 0.06), int(h * -0.2), int(w * 0.94), int(h * 0.78)), 25, 155, fill=(45, 28, 22, 255), width=lw)
        s = s.filter(ImageFilter.GaussianBlur(K * 0.6)).resize((w // K, h // K), Image.LANCZOS)
        p = os.path.join(tmp, f"card_{key}_lid{i}.png"); s.save(p)
        out[f"lid{i}"] = (p, ex, ey, w / K / W, h / K / H)
    # the talking mouths are made once by tools/make_cards.py from the picture itself: the open mouth painted out
    # (closed smile) and the picture's own open mouth (stretched by pose() as the voice gets louder)
    mx, my = f["mouth"]
    for nm in ("closed", "wide"):
        p = os.path.join(ASSETS, f"card_{key}_{nm}.png")
        m = Image.open(p)
        bw, bh = m.size[0] / W, m.size[1] / H
        out[nm] = (p, mx, my, bw, bh)
    return out, (W, H)


def _image_mat(name, path, strength=1.0):
    """Unlit picture with its alpha: the colours stay the owner's art; a touch of scene light keeps it in the world."""
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    for n in list(nt.nodes):
        nt.nodes.remove(n)
    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.image = bpy.data.images.load(path, check_existing=True)
    tex.interpolation = "Cubic"
    tex.extension = "CLIP"
    emit = nt.nodes.new("ShaderNodeEmission")
    emit.inputs["Strength"].default_value = strength
    diff = nt.nodes.new("ShaderNodeBsdfDiffuse")
    lit = nt.nodes.new("ShaderNodeMixShader")
    lit.inputs[0].default_value = 0.12  # 12% real light and shade from the scene
    trans = nt.nodes.new("ShaderNodeBsdfTransparent")
    mix = nt.nodes.new("ShaderNodeMixShader")
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    nt.links.new(tex.outputs["Color"], emit.inputs["Color"])
    nt.links.new(tex.outputs["Color"], diff.inputs["Color"])
    nt.links.new(emit.outputs[0], lit.inputs[1])
    nt.links.new(diff.outputs[0], lit.inputs[2])
    nt.links.new(tex.outputs["Alpha"], mix.inputs[0])
    nt.links.new(trans.outputs[0], mix.inputs[1])
    nt.links.new(lit.outputs[0], mix.inputs[2])
    nt.links.new(mix.outputs[0], out.inputs["Surface"])
    try:
        m.blend_method = "HASHED"
    except Exception:
        pass
    return m


def _quad(name, w, h, cx=0.0, bottom=0.0, y=0.0):
    """A w x h picture plane standing upright in the XZ plane (its face looks down -Y), UVs over the whole picture."""
    me = bpy.data.meshes.new(name)
    x0, x1 = cx - w / 2, cx + w / 2
    me.from_pydata([(x0, y, bottom), (x1, y, bottom), (x1, y, bottom + h), (x0, y, bottom + h)], [], [(0, 1, 2, 3)])
    uv = me.uv_layers.new(name="UVMap")
    for li, co in zip(range(4), ((0, 0), (1, 0), (1, 1), (0, 1))):
        uv.data[li].uv = co
    me.update()
    o = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(o)
    return o


def _empty(name, parent=None):
    o = bpy.data.objects.new(name, None)
    bpy.context.scene.collection.objects.link(o)
    if parent is not None:
        o.parent = parent
    return o


class CardActor:
    def __init__(self, key, tmp="/tmp"):
        self.key = key
        f = FACE[key]
        sprites, (W, H) = _sprites(key, tmp)
        self.H = WORLD_H
        ch = WORLD_H * f["height"]
        cw = ch * W / H
        self.cw, self.ch = cw, ch
        self.root = _empty(f"card_{key}_root")
        self.rig = self.root  # render3d treats actors with a rig like the scan characters
        self.pivot = _empty(f"card_{key}_pivot", self.root)
        cam = bpy.context.scene.camera
        if cam is not None:  # always turned to the camera, upright
            c = self.pivot.constraints.new("LOCKED_TRACK")
            c.target = cam
            c.track_axis = "TRACK_NEGATIVE_Y"
            c.lock_axis = "LOCK_Z"
        self.body = _empty(f"card_{key}_body", self.pivot)  # squash, lean and flip happen here, around the feet
        arms = self._arm_files(key)
        self.card = _net(f"card_{key}", cw, ch, *NET)
        self.card.parent = self.body
        self.card.data.materials.append(_image_mat(f"card_{key}_m", os.path.join(ASSETS, f"card_{key}{'_body' if arms else ''}.png")))
        nx, nz = NET
        self._rest = [tuple(v.co) for v in self.card.data.vertices]
        self._hw = [_head_weight(key, x / cw + 0.5, 1 - z / ch) for x, _, z in self._rest]
        # the skirt swings: nothing at the waist, most at the hem, the legs below stay put
        self._skirt = [(_ss(0.55, 0.8, 1 - z / ch) * (1 - _ss(0.825, 0.86, 1 - z / ch))) if key == "munna" else 0.0 for x, _, z in self._rest]
        self.arms = []
        for i, a in enumerate(arms):  # behind the card: the sleeve covers the joint
            (x0, y0, x1, y1), (ex, ey) = a["box"], a["elbow"]
            o = _quad(f"card_{key}_arm{i}", (x1 - x0) * cw, (y1 - y0) * ch, cx=((x0 + x1) / 2 - ex) * cw, bottom=(ey - y1) * ch)
            o.parent = self.body
            o.location = ((ex - 0.5) * cw, 0.004, (1 - ey) * ch)
            o.data.materials.append(_image_mat(f"card_{key}_arm{i}_m", os.path.join(ASSETS, f"card_{key}_arm{i}.png")))
            o.visible_shadow = False
            self.arms.append(o)
        self.card.visible_shadow = True  # Dec 15: the sun throws their real outline on the grass behind them
        self.parts = {}
        for nm, (p, fx, fy, fw, fh) in sprites.items():
            o = _quad(f"card_{key}_{nm}", fw * cw, fh * ch, bottom=-fh * ch / 2)  # centred on itself: scales in place
            o.parent = self.body
            o.location = ((fx - 0.5) * cw, -0.004 - (0.002 if nm == "wide" else 0.0), (1 - fy) * ch)
            o.data.materials.append(_image_mat(f"card_{key}_{nm}_m", p))
            o.visible_shadow = False
            self.parts[nm] = o
        self._place = {nm: tuple(o.location) for nm, o in self.parts.items()}
        self._head = (0.0, 0.0, 0.0, 0.0)
        # a soft round shadow on the ground under the feet
        self.shadow = _quad(f"card_{key}_shadow", cw * 1.15, cw * 0.62, cx=0.0, bottom=-cw * 0.33)
        self.shadow.rotation_euler = (math.radians(90), 0, 0)
        self.shadow.location = (0, 0, 0.01)
        self.shadow.parent = self.root
        self.shadow.data.materials.append(self._shadow_mat())
        self.shadow.visible_shadow = False
        self._wide_z, self._wide_h = self.parts["wide"].location.z, sprites["wide"][4] * ch
        self.mouth_parts = [self.parts["closed"], self.parts["wide"], self.parts["lid0"], self.parts["lid1"]]
        self.mouth_hidden = [True] * 4
        for o in self.mouth_parts:
            o.hide_render = True
        self.objs = [self.card, self.shadow] + self.arms + self.mouth_parts
        self._talk = False
        self._lean = 0.0

    @staticmethod
    def _shadow_mat():
        """Dark in the middle, fading to nothing at the rim (distance from the centre of the plane's UVs)."""
        m = bpy.data.materials.new("card_shadow")
        m.use_nodes = True
        nt = m.node_tree
        for n in list(nt.nodes):
            nt.nodes.remove(n)
        tc = nt.nodes.new("ShaderNodeTexCoord")
        dist = nt.nodes.new("ShaderNodeVectorMath"); dist.operation = "DISTANCE"; dist.inputs[1].default_value = (0.5, 0.5, 0.0)
        amt = nt.nodes.new("ShaderNodeMapRange")
        amt.inputs["From Min"].default_value = 0.0; amt.inputs["From Max"].default_value = 0.5
        amt.interpolation_type = "SMOOTHSTEP"
        amt.inputs["To Min"].default_value = 0.85;  # Dec 15: darker right under the shoes (they seemed to float)
        amt.inputs["To Max"].default_value = 0.0
        amt.clamp = True
        trans = nt.nodes.new("ShaderNodeBsdfTransparent")
        dark = nt.nodes.new("ShaderNodeBsdfDiffuse"); dark.inputs["Color"].default_value = (0.02, 0.02, 0.02, 1)
        mix = nt.nodes.new("ShaderNodeMixShader")
        out = nt.nodes.new("ShaderNodeOutputMaterial")
        nt.links.new(tc.outputs["UV"], dist.inputs[0])
        nt.links.new(dist.outputs["Value"], amt.inputs["Value"])
        nt.links.new(amt.outputs["Result"], mix.inputs[0])
        nt.links.new(trans.outputs[0], mix.inputs[1])
        nt.links.new(dark.outputs[0], mix.inputs[2])
        nt.links.new(mix.outputs[0], out.inputs["Surface"])
        return m

    @staticmethod
    def _arm_files(key):
        """The cut-out forearms (tools/make_arms.py), or [] when they are missing: then the whole picture is one card."""
        import json
        try:
            a = json.load(open(os.path.join(ASSETS, "card_arms.json"))).get(key) or []
        except (OSError, ValueError):
            return []
        need = [f"card_{key}_body.png"] + [f"card_{key}_arm{i}.png" for i in range(len(a))]
        return a if all(os.path.exists(os.path.join(ASSETS, f)) for f in need) else []

    def _bend(self, ang, dx, dz, skirt):
        """Turn the head by ang about the neck and shift it by (dx, dz); swing the skirt. The eyelids and mouths go along."""
        self._head = (ang, dx, dz, skirt)
        px, pz = (NECK[self.key][0] - 0.5) * self.cw, (1 - NECK[self.key][1]) * self.ch
        co = []
        for (x, y, z), w, sk in zip(self._rest, self._hw, self._skirt):
            if w > 0.0:
                c, s_ = math.cos(ang * w), math.sin(ang * w)
                rx, rz = x - px, z - pz
                x, z = px + rx * c + rz * s_ + dx * w, pz - rx * s_ + rz * c + dz * w
            co += (x + skirt * sk, y, z)
        self.card.data.vertices.foreach_set("co", co)
        self.card.data.update()
        c, s_ = math.cos(ang), math.sin(ang)
        for nm, o in self.parts.items():
            x, y, z = self._place[nm]
            rx, rz = x - px, z + (self._wide_drop if nm == "wide" else 0.0) - pz
            o.location = (px + rx * c + rz * s_ + dx, y, pz - rx * s_ + rz * c + dz)
            o.rotation_euler = (0, ang, 0)

    _wide_drop = 0.0

    def look(self, v):
        """Lean a little toward whoever is talking (render3d calls this after pose)."""
        self.body.rotation_euler.y += -v * 0.1
        a, dx, dz, sk = self._head
        self._bend(a + v * 0.16, dx + v * 0.03 * self.cw, dz, sk)  # Dec 15: the head turns to them first

    def pose(self, X, Y, st, T, facing, walking, mouth):
        ph0 = (sum(map(ord, self.key)) % 17) * 0.37
        lift = st.get("lift", 0.0) / max(1e-6, st.get("_s", 1.0)) * self.H * 0.2
        talk = min(1.0, mouth * 2.5)
        mood = st.get("mood", "happy")
        sx, sz = st.get("squash", (1.0, 1.0))
        roll = st.get("tilt", 0.0) * 0.45 + 0.015 * math.sin(T * 0.8 + ph0)
        bob = 0.0
        if walking:  # a bouncy walk: up and down with every step, rocking side to side
            bob = 0.05 * abs(math.sin(T * 8.5 + ph0))
            roll += 0.055 * math.sin(T * 8.5 + ph0)
            sx, sz = sx * (1 - 0.015 * math.cos(T * 17)), sz * (1 + 0.02 * math.cos(T * 17))
        else:
            sz *= 1 + 0.012 * math.sin(T * 2.3 + ph0)  # breathing
        if talk > 0.05:
            sz *= 1 + 0.016 * talk * math.sin(T * 9.5)
            roll += 0.02 * talk * math.sin(T * 4.6 + ph0)
        # the mood's own look; Dec 14: faded from the previous mood (render3d.blend_pose) instead of popping
        w = st.get("mood_w", 1.0)
        for md, k in ((mood, w), (st.get("mood_prev"), 1.0 - w)):
            if k <= 0.0:
                continue
            if md == "sad":
                sz *= 1 - 0.025 * k; roll += 0.04 * k
            elif md == "surprised":
                sx *= 1 + 0.03 * k; sz *= 1 + 0.05 * k
            elif md == "laugh":
                bob += 0.025 * k * abs(math.sin(T * 14)); roll += 0.03 * k * math.sin(T * 7)
        flip = 1.0
        if st.get("_spin"):  # a happy flip of the card instead of a 3D spin
            flip = math.cos(st["_spin"])
            if abs(flip) < 0.08:
                flip = 0.08 if flip >= 0 else -0.08
        self.root.location = (X, Y, lift + bob)
        self.root.rotation_euler = (0, 0, 0)
        self.body.rotation_euler = (0, max(-0.25, min(0.25, roll)), 0)
        self.body.scale = (sx * flip, 1.0, sz)
        self.shadow.scale = (1.0 / (1 + lift * 0.6),) * 3  # the shadow shrinks when they jump
        # face: eyelids and the talking mouth (same frame -> same picture, so the parallel machines agree)
        closed = mood == "sleep" or st.get("blink", 0.0) > 0.5
        o = min(1.0, mouth * 1.5)
        self._talk = talk > 0.05
        show_closed = mood == "sleep" or (self._talk and o < 0.35)
        show_wide = self._talk and o > 0.6
        for part, hidden in ((self.parts["closed"], not show_closed), (self.parts["wide"], not show_wide),
                             (self.parts["lid0"], not closed), (self.parts["lid1"], not closed)):
            part.hide_render = hidden
        if show_wide:  # the picture's own mouth, opened further: stretched downward from the upper lip
            k = 1.0 + 0.4 * (o - 0.6) / 0.4
            w0 = self.parts["wide"]
            w0.scale = (1.0 + 0.06 * (k - 1), 1.0, k)
            self._wide_drop = -self._wide_h * (k - 1) * 0.35
        else:
            self._wide_drop = 0.0
        # Dec 15: the head and the hands live too (all of it a pure function of the story and the time)
        act = st.get("_act", "idle")
        tl = st.get("_tl", 0.0)
        fade = min(1.0, tl / 0.3)
        ang = 0.028 * math.sin(T * 1.1 + ph0) + 0.012 * math.sin(T * 2.3 + ph0 * 2)
        dx = 0.0
        dz = 0.004 * self.ch * math.sin(T * 2.3 + ph0 - 0.5)
        if talk > 0.0:
            dz += 0.004 * self.ch * talk * math.sin(T * 9.5)
        if walking:
            ang += 0.03 * math.sin(T * 8.5 + ph0 - 0.6)
        if act == "nod":
            dz -= 0.014 * self.ch * fade * abs(math.sin(tl * 5))
        elif act == "shake":
            dx += 0.014 * self.cw * fade * math.sin(tl * 11); ang += 0.05 * fade * math.sin(tl * 11)
        elif act == "dance":
            ang += 0.07 * fade * math.sin(tl * 6.5 - 0.5)
        for md, k in ((mood, w), (st.get("mood_prev"), 1.0 - w)):
            if md == "sad":
                ang += 0.085 * k; dz -= 0.008 * self.ch * k
            elif md == "laugh":
                ang += 0.035 * k * math.sin(T * 7 + 0.6)
        ang = max(-0.12, min(0.12, ang))
        skirt = 0.010 * self.cw * math.sin(T * 1.7 + ph0) + (0.03 * self.cw * math.sin(T * 8.5 + ph0 - 0.9) if walking else 0.0) - 0.12 * self.cw * roll
        self._bend(ang, dx, dz, skirt)
        lo, hi, per = SWING[self.key]
        for i, o_ in enumerate(self.arms):  # 0 = left in the picture
            a = (st.get("arm_l" if i == 0 else "arm_r", 0.35) - 0.35) * per * (0.5 if act == "clap" else 1.0)
            # small natural movements: a breath, and hands that talk along while they act
            a += (0.5 + 0.5 * math.sin(T * 1.3 + ph0 + i * 2.1)) * 0.09 * hi + 0.3 * hi * st.get("_tell", 0.0) * (0.5 + 0.5 * math.sin(T * 2.9 + ph0 + i * 1.4))
            a = hi * math.tanh(a / hi) if a > 0 else max(lo, a)
            o_.rotation_euler = (0, math.radians(a) * (1 if i == 0 else -1), 0)
        self.mouth_hidden = [o_.hide_render for o_ in self.mouth_parts]
