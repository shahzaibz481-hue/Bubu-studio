"""The mini-movie engine (Phase 22): a dialogue story -> a real animated 3D film with voices and lip-sync.

    python -m movie.film plan  <story> <work>              voices + lip-sync + timeline -> <work>/plan.json
    python -m movie.film chunk <work> <k> <N>              render the k-th of N frame ranges (20 GitHub machines)
    python -m movie.film finish <work> <out.mp4>           frames + sound + subtitles -> video, quality report

Plan (no Blender needed): each line is voiced in its character's voice (studio/movie/voices.py), its lip-sync track
is made from the words + the recording (lipsync.py), and the beats become one timeline: every action, face, gaze,
prop event, camera shot, sound effect and subtitle with an absolute time. Render: Blender builds the set
(render3d.Sets), the two rigged characters (toon.py) and the props, then for every frame poses both characters
(acting.py: body + face + gaze + lip-sync for whoever speaks), moves props held in hands, places the camera for the
current shot (director below) and renders with Cycles. Finish: frames + mixed soundtrack (dialogue, effects,
footsteps, garden ambience, music under the voices, mastered to -14 LUFS) -> MP4, plus the quality gate (qc.py).
"""
import json
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
STUDIO = os.path.dirname(HERE)
ROOT = os.path.dirname(STUDIO)
FPS = 30
ARM_GESTURES = {"wave", "point", "clap", "shrug", "think", "hips", "cross", "behind", "give", "eat", "wipe", "talk", "laugh",
                "surprised", "scared", "angry", "sad"}
HEAD_Z = 1.62  # head-centre height used by the camera (kids are ~2.15 tall, big heads)


# ====================================================================== plan
def plan(story, work, cfg=None):
    from . import lipsync, voices
    os.makedirs(work, exist_ok=True)
    cfg = cfg or {}
    vdir = os.path.join(work, "voice")
    cast = list(story["cast"])
    props = {p["id"]: p for p in story.get("props", [])}
    t = 0.0
    beats, speech, sfx, subs, shots, prop_ev = [], [], [], [], [], []
    perf = {c: {"start": story["cast"][c]["start"], "facing": story["cast"][c].get("facing", 0), "actions": [], "face": [], "look": []} for c in cast}
    engines = {}
    for i, b in enumerate(story["beats"]):
        start = t
        if b.get("who"):
            v = voices.say(b["who"], b, vdir, cfg)
            trk = lipsync.track(b["hi"], v["wav"], FPS)
            engines[v["engine"]] = engines.get(v["engine"], 0) + 1
            lead_in = b.get("lead_in", 0.12)
            speech.append({"who": b["who"], "t0": round(start + lead_in, 3), "t1": round(start + lead_in + v["dur"], 3), "wav": v["wav"],
                           "track": trk, "hi": b["hi"], "ur": b.get("ur", ""), "engine": v["engine"], "emo": b.get("emo")})
            subs.append({"t0": round(start + lead_in, 3), "t1": round(start + lead_in + v["dur"] + 0.15, 3), "hi": b["hi"], "ur": b.get("ur", ""), "who": b["who"]})
            dur = lead_in + v["dur"] + b.get("pad", 0.25)
        else:
            dur = b.get("dur", 1.0)
        end = start + dur
        # acting
        for c, acts in (b.get("do") or {}).items():
            for a in acts:
                aa = {k: v for k, v in a.items() if k not in ("t", "dur")}
                t0 = start + (dur if a.get("t") == "end" else a.get("t", 0.0))
                aa["t0"], aa["t1"] = round(t0, 3), round(t0 + a.get("dur", dur), 3)
                perf[c]["actions"].append(aa)
        if b.get("who") and not any(a["a"] in ARM_GESTURES for a in (b.get("do") or {}).get(b["who"], [])):
            sp = speech[-1]
            perf[b["who"]]["actions"].append({"a": "talk", "t0": sp["t0"], "t1": sp["t1"], "side": "R" if i % 2 else "L",
                                              "amount": 0.7, "both": len(b["hi"]) > 28})
        for c in cast:
            emo = (b.get("face") or {}).get(c) or (b.get("emo") if b.get("who") == c else None)
            if emo is None and i == 0:
                emo = "neutral"
            if emo:
                perf[c]["face"].append({"t": round(start, 3), "emo": emo})
            tgt = (b.get("look") or {}).get(c)
            if tgt is not None:
                if isinstance(tgt, str) and tgt in props:
                    p = props[tgt]
                    at = p.get("at") or [0, 0]
                    tgt = [at[0], at[1], p.get("z", 0.95)]
                perf[c]["look"].append({"t": round(start, 3), "at": tgt})
        for s in b.get("sfx", []):
            sfx.append([round(start + s[0], 3), s[1]] + list(s[2:]))
        for e in b.get("props", []):
            prop_ev.append(dict(e, t=round(start + e["t"], 3)))
        shot = b.get("shot", "two")
        shots.append({"t0": round(start, 3), "t1": round(end, 3), "kind": shot, "who": b.get("who"), "beat": i})
        beats.append({"i": i, "t0": round(start, 3), "t1": round(end, 3), "who": b.get("who"), "line": b.get("hi")})
        t = end
    total = round(t + 0.35, 3)
    # gestures on the same arms do not add up: an earlier one ends (with a short cross-fade) when a later one starts
    for c in cast:
        acts = sorted(perf[c]["actions"], key=lambda a: a["t0"])
        arm = [a for a in acts if a["a"] in ARM_GESTURES]
        for k in range(len(arm) - 1):
            nxt = arm[k + 1]
            if arm[k]["t1"] > nxt["t0"] + 0.25:
                arm[k]["t1"] = round(nxt["t0"] + 0.25, 3)
        perf[c]["actions"] = [a for a in acts if a["t1"] > a["t0"] + 0.05]
        # footsteps under every walk / run
        for a in perf[c]["actions"]:
            if a["a"] in ("walk", "run"):
                step = 1.0 / (2.6 if a["a"] == "run" else 1.75)
                tt = a["t0"] + step * 0.5
                while tt < a["t1"]:
                    sfx.append([round(tt, 3), "step", 0.5])
                    tt += step
    P = {"story": story["id"], "title": story["title"], "set": story.get("set", "garden"), "light": story.get("light"), "fmt": story.get("fmt", "short"),
         "fps": FPS, "duration": total, "n_frames": int(math.ceil(total * FPS)), "cast": cast, "perf": perf, "speech": speech,
         "sfx": sorted(sfx), "subs": subs, "shots": shots, "beats": beats, "props": story.get("props", []), "prop_events": prop_ev,
         "voice_engines": engines, "music": story.get("music", "silly"), "seed": story.get("seed", 7)}
    json.dump(P, open(os.path.join(work, "plan.json"), "w"), ensure_ascii=False, indent=1)
    return P


# ====================================================================== the Blender side
class Scene:
    def __init__(self, P, res=None, samples=None):
        import bpy
        sys.path.insert(0, STUDIO)
        import render3d
        from . import acting, toon
        self.bpy, self.P = bpy, P
        bpy.ops.wm.read_factory_settings(use_empty=True)
        render3d._MATS.clear()
        toon._M.clear()  # materials of an earlier scene are gone after the reset
        sc = bpy.context.scene
        self.sc = sc
        vertical = P["fmt"] == "short"
        h = int(res or os.environ.get("BUBU_MOVIE_RES", "1080"))
        W, H = (h, int(round(h * 16 / 9))) if vertical else (int(round(h * 16 / 9)), h)
        sc.render.resolution_x, sc.render.resolution_y = W // 2 * 2, H // 2 * 2
        sc.render.engine = "CYCLES"
        sc.cycles.samples = int(samples or os.environ.get("BUBU_MOVIE_SAMPLES", "20"))
        sc.cycles.use_adaptive_sampling = True
        sc.cycles.use_denoising = True
        sc.cycles.max_bounces = 3
        sc.cycles.diffuse_bounces = 2
        sc.cycles.glossy_bounces = 1
        sc.cycles.transmission_bounces = 0
        sc.cycles.transparent_max_bounces = 4
        sc.cycles.caustics_reflective = sc.cycles.caustics_refractive = False
        sc.render.use_persistent_data = True
        sc.view_settings.view_transform = "AgX"
        for lk in ("AgX - Punchy", "Punchy", "None"):
            try:
                sc.view_settings.look = lk
                break
            except TypeError:
                pass
        sc.view_settings.exposure = 0.1
        sc.render.image_settings.file_format = "JPEG"
        sc.render.image_settings.quality = 94
        world = bpy.data.worlds.new("w")
        sc.world = world
        world.use_nodes = True
        bg = world.node_tree.nodes["Background"]
        bg.inputs[0].default_value = (0.62, 0.78, 1.0, 1)
        bg.inputs[1].default_value = 0.75
        self.sets = render3d.Sets(P.get("seed", 7))
        self.sets.get(P["set"])
        # light: warm late-afternoon sun with soft shadows + a soft key that follows the camera for faces
        sun_d = bpy.data.lights.new("sun", "SUN")
        sun_d.energy = 3.6
        sun_d.angle = math.radians(6)
        sun_d.color = (1.0, 0.92, 0.80)
        sun = bpy.data.objects.new("sun", sun_d)
        sc.collection.objects.link(sun)
        sun.rotation_euler = (math.radians(52), math.radians(8), math.radians(-38))
        if P.get("light") == "evening":  # spooky stories: a low orange sun and a blue dusk sky
            sun_d.energy, sun_d.color = 2.0, (1.0, 0.62, 0.38)
            sun.rotation_euler = (math.radians(76), 0, math.radians(-60))
            bg.inputs[0].default_value, bg.inputs[1].default_value = (0.35, 0.4, 0.75, 1), 0.45
        kd = bpy.data.lights.new("facekey", "AREA")
        kd.energy = 140
        kd.size = 2.5
        kd.color = (1.0, 0.95, 0.9)
        self.key = bpy.data.objects.new("facekey", kd)
        sc.collection.objects.link(self.key)
        cam_d = bpy.data.cameras.new("cam")
        cam_d.sensor_fit = "VERTICAL" if vertical else "HORIZONTAL"
        cam_d.sensor_height = cam_d.sensor_width = 24.0
        cam_d.dof.use_dof = True
        cam_d.dof.aperture_fstop = 2.8
        self.cam = bpy.data.objects.new("cam", cam_d)
        sc.collection.objects.link(self.cam)
        sc.camera = self.cam
        self.toons, self.actors = {}, {}
        for i, c in enumerate(P["cast"]):
            tn = toon.Toon(c, loc=(*P["perf"][c]["start"], 0))
            self.toons[c] = tn
            self.actors[c] = acting.Actor(tn, P["perf"][c], seed=i + 1)
        self.props = {p["id"]: self._prop(p) for p in P["props"]}

    # -------------------------------------------------- props
    def _prop(self, p):
        bpy = self.bpy
        from mathutils import Vector
        from . import toon
        c = self.sc.collection
        at = p.get("at") or [0, 0]
        z = p.get("z", 0.0)
        root = bpy.data.objects.new("prop_" + p["id"], None)
        c.objects.link(root)
        root.location = (at[0], at[1], z)
        k = p["kind"]
        made = []
        if k == "table":
            wood = toon.mat("wood", "#B87B4B", rough=0.55, coat=0.3)
            top = toon.ball("table_top", 0.55, (at[0], at[1], 0.87), (1, 1, 0.055), wood, c, seg=48, rings=16)
            leg = toon.capsule("table_leg", (at[0], at[1], 0.05), (at[0], at[1], 0.85), 0.06, 0.05, wood, c)
            foot = toon.ball("table_foot", 0.22, (at[0], at[1], 0.03), (1, 1, 0.15), wood, c)
            made = [top, leg, foot]
        elif k == "plate":
            pm = toon.mat("plate", "#FFFFFF", rough=0.2, coat=0.6)
            made = [toon.ball("plate", 0.24, (at[0], at[1], z), (1, 1, 0.08), pm, c, seg=48, rings=12),
                    toon.ring("plate_rim", 0.22, 0.018, (at[0], at[1], z + 0.012), toon.mat("plate_rim", "#F06FA0", 0.3), c)]
        elif k in ("crumbs", "facecrumbs"):
            cm = toon.mat("laddoo", "#F59A1C", rough=0.7)
            import random
            r = random.Random(3)
            if k == "crumbs":
                for i in range(9):
                    made.append(toon.ball(f"crumb{i}", 0.014, (at[0] + r.uniform(-0.12, 0.12), at[1] + r.uniform(-0.1, 0.1), z), (1, 1, 0.7), cm, c, seg=8, rings=6))
            else:  # on Bobo's mouth corner and hoodie: they give him away
                tn = self.toons[p["on"]]
                hc = tn.head_c + tn.arm.location
                for i in range(7):
                    pos = hc + Vector((r.uniform(-0.08, 0.1), -0.44 * tn.s, -0.22 * tn.s + r.uniform(-0.05, 0.03)))
                    made.append(toon.ball(f"fcrumb{i}", 0.013, pos, (1, 1, 0.8), cm, c, seg=8, rings=6))
                self._bone_attach(made, tn, "head")
                chest = []
                for i in range(6):
                    pos = tn.arm.location + Vector((r.uniform(-0.1, 0.1), -0.2 * tn.s, (tn.hz + 0.25 + r.uniform(-0.12, 0.12)) * tn.s))
                    chest.append(toon.ball(f"ccrumb{i}", 0.016, pos, (1, 1, 0.8), cm, c, seg=8, rings=6))
                self._bone_attach(chest, tn, "chest")
                made += chest
                return {"root": None, "objs": made, "def": p}
        elif k == "laddoo":  # the food held in the hand: laddoo / samosa / jalebi / gulab jamun / mango
            look = p.get("look", "laddoo")
            if look == "samosa":
                me = bpy.data.meshes.new("samosa")
                import bmesh
                bm = bmesh.new()
                bmesh.ops.create_cone(bm, cap_ends=True, segments=3, radius1=0.09, radius2=0.0, depth=0.12)
                bmesh.ops.bevel(bm, geom=bm.edges[:], offset=0.015, segments=3)
                bm.to_mesh(me)
                bm.free()
                o = bpy.data.objects.new("samosa", me)
                c.objects.link(o)
                me.materials.append(toon.mat("samosa", "#D99A3E", rough=0.6))
                for f_ in me.polygons:
                    f_.use_smooth = True
                made = [o]
            elif look == "jalebi":
                made = [toon.ring("jalebi", 0.06, 0.018, (0, 0, 0), toon.mat("jalebi", "#F7931E", rough=0.25, coat=0.6), c, rot=(1.57, 0, 0))]
            elif look == "gulabjamun":
                made = [toon.ball("gulabjamun", 0.065, (0, 0, 0), (1, 1, 1), toon.mat("gulabjamun", "#6B2E12", rough=0.25, coat=0.7), c)]
            elif look == "mango":
                made = [toon.ball("mango", 0.08, (0, 0, 0), (0.85, 0.85, 1.15), toon.mat("mango", "#FFB020", rough=0.4, coat=0.3), c)]
            else:
                made = [toon.ball("laddoo", 0.075, (0, 0, 0), (1, 1, 1), self._laddoo_mat(), c, seg=24, rings=14)]
        elif k == "rope":  # looks like a snake from far away
            rm = toon.mat("rope", "#5E6B2E", rough=0.85)  # olive-brown: from far away it could be a snake
            zz = max(z, 0.09)
            pts = [(at[0] + 0.11 * i - 0.55, at[1] + 0.1 * math.sin(i * 0.9), zz) for i in range(11)]
            for i in range(10):
                made.append(toon.capsule(f"rope{i}", pts[i], pts[i + 1], 0.036, 0.036, rm, c, seg=12))
        elif k == "sheet":  # a washing line with a white sheet that waves in the wind
            pole = toon.mat("pole", "#6E5338", rough=0.8)
            made += [toon.capsule("pole1", (at[0] - 1.3, at[1], 0), (at[0] - 1.3, at[1], 2.6), 0.04, 0.04, pole, c),
                     toon.capsule("pole2", (at[0] + 1.3, at[1], 0), (at[0] + 1.3, at[1], 2.6), 0.04, 0.04, pole, c),
                     toon.capsule("line", (at[0] - 1.3, at[1], 2.5), (at[0] + 1.3, at[1], 2.5), 0.01, 0.01, toon.mat("line", "#DDDDDD"), c)]
            import bmesh
            me = bpy.data.meshes.new("sheet")
            bm = bmesh.new()
            bmesh.ops.create_grid(bm, x_segments=24, y_segments=18, size=0.5)
            bm.to_mesh(me)
            bm.free()
            sh = bpy.data.objects.new("sheet", me)
            c.objects.link(sh)
            sh.rotation_euler = (math.pi / 2, 0, 0)
            sh.scale = (1.9, 2.3, 1)
            sh.location = (at[0], at[1], 2.5 - 1.15)
            me.materials.append(toon.mat("sheet", "#F4F6FA", rough=0.8, sheen=0.5))
            sol = sh.modifiers.new("t", "SOLIDIFY")
            sol.thickness = 0.01
            self._wave = (sh, [v.co.copy() for v in me.vertices])
            made.append(sh)
        elif k == "ghostsheet":  # the same sheet over Bobo's head: a funny ghost with his shoes showing
            tn = self.toons[p["on"]]
            import bmesh
            me = bpy.data.meshes.new("ghost")
            bm = bmesh.new()
            bmesh.ops.create_cone(bm, cap_ends=False, segments=40, radius1=0.66, radius2=0.55, depth=1.6)
            bm.to_mesh(me)
            bm.free()
            g = bpy.data.objects.new("ghost", me)
            c.objects.link(g)
            g.location = tn.arm.location + Vector((0, 0, 1.0))
            me.materials.append(toon.mat("sheet", "#F4F6FA"))
            for f_ in me.polygons:
                f_.use_smooth = True
            cap = toon.ball("ghostcap", 0.6, tn.arm.location + Vector((0, 0, 1.82)), (1, 1, 0.95), toon.mat("sheet", "#F4F6FA"), c)
            eyes = [toon.ball(f"ghosteye{i}", 0.065, tn.arm.location + Vector((0.16 * sx, -0.57, 1.86)), (1, 0.4, 1.3), toon.mat("ghosteye", "#111111"), c)
                    for i, sx in enumerate((1, -1))]
            made = [g, cap] + eyes
            self._bone_attach(made, tn, "head")
            return {"root": None, "objs": made, "def": p}
        for o in made:
            o.parent = root
            o.matrix_parent_inverse = root.matrix_world.inverted() if k != "laddoo" else o.matrix_parent_inverse
        self.bpy.context.view_layer.update()
        return {"root": root, "objs": made, "def": p}

    def _laddoo_mat(self):
        from . import toon
        m = toon.mat("laddoo_ball", "#F4A11E", rough=0.75)
        nt = m.node_tree
        b = nt.nodes["Principled BSDF"]
        vo = nt.nodes.new("ShaderNodeTexVoronoi")
        vo.inputs["Scale"].default_value = 140.0
        bump = nt.nodes.new("ShaderNodeBump")
        bump.inputs["Strength"].default_value = 0.6
        nt.links.new(vo.outputs["Distance"], bump.inputs["Height"])
        nt.links.new(bump.outputs["Normal"], b.inputs["Normal"])
        return m

    def _bone_attach(self, objs, tn, bone):
        from mathutils import Matrix
        self.bpy.context.view_layer.update()
        b = tn.arm.data.bones[bone]
        tail = tn.arm.matrix_world @ b.matrix_local @ Matrix.Translation((0, b.length, 0))
        for o in objs:
            mw = o.matrix_world.copy()
            o.parent = tn.arm
            o.parent_type = "BONE"
            o.parent_bone = bone
            o.matrix_parent_inverse = tail.inverted()

    def prop_state(self, pid, t):
        vis = not self.P_prop(pid).get("hide", False)
        att = None
        for e in self.P["prop_events"]:
            if e["prop"] != pid or e["t"] > t:
                continue
            if e["to"] == "hide":
                vis = False
            elif e["to"] == "show":
                vis = True
            else:
                att = e["to"]
        return vis, att

    def P_prop(self, pid):
        return next(p for p in self.P["props"] if p["id"] == pid)

    # -------------------------------------------------- one frame
    def apply(self, t):
        from mathutils import Matrix, Vector
        bpy = self.bpy
        for c, a in self.actors.items():  # roots first, so gaze can find the other character
            x, y, f = a.root(t)
            a.c.arm.location = (x, y, 0.0)
            a.c.arm.rotation_euler = (0, 0, math.radians(f))
        bpy.context.view_layer.update()
        speaking = self.speaking(t)
        for c, a in self.actors.items():
            mouth = None
            if speaking and speaking["who"] == c:
                from .lipsync import at
                mouth = at(speaking["track"], t - speaking["t0"])
            a.pose(t, self.actors, mouth)
            self._puff(a, t)
        bpy.context.view_layer.update()
        for pid, pr in self.props.items():
            vis, att = self.prop_state(pid, t)
            for o in pr["objs"]:
                o.hide_render = not vis
            if att and pr["root"] is not None:
                who, _, bone = att.partition(".")
                arm = self.toons[who].arm
                pb = arm.pose.bones[bone]
                m = arm.matrix_world @ pb.matrix @ Matrix.Translation((0, pb.length * 0.9, -0.05))
                pr["root"].matrix_world = Matrix.Translation(m.translation)
        if getattr(self, "_wave", None):
            sh, base = self._wave
            from .acting import noise
            gust = 1.0 + 1.5 * max(0.0, noise(t, 9, 0.8))
            for v, b0 in zip(sh.data.vertices, base):
                down = (0.5 - b0.y)  # 0 at the line, 1 at the hem (grid y runs -0.5..0.5)
                v.co.z = b0.z + 0.06 * gust * down * math.sin(t * 3.1 + b0.x * 7.0) + 0.03 * down * math.sin(t * 5.3 + b0.y * 9.0)
            sh.data.update()
        self.camera(t)

    def _puff(self, a, t):
        """Cheeks puff out with a full mouth."""
        from .acting import face_at
        f = face_at(a.perf.get("face", []), t)
        k = 1 + 0.32 * f.get("puff", 0.0)
        for o in a.c.parts:
            if "_cheek" in o.name:
                o.scale = (1.0 * k, 0.75 * k, 0.8 * k)  # (rest 1, 0.75, 0.8: toon.py)

    def speaking(self, t):
        for s in self.P["speech"]:
            if s["t0"] - 0.05 <= t <= s["t1"] + 0.05:
                return s
        return None

    # -------------------------------------------------- the director
    def head(self, c):
        from mathutils import Vector
        a = self.toons[c].arm
        return Vector((a.location.x, a.location.y, HEAD_Z * self.toons[c].s))

    def facing(self, c):
        from mathutils import Vector
        f = self.toons[c].arm.rotation_euler.z
        return Vector((math.sin(f), -math.cos(f), 0.0))

    def head_forward(self, c):
        from mathutils import Vector
        tn = self.toons[c]
        m = tn.arm.matrix_world @ tn.arm.pose.bones["head"].matrix
        fwd = Vector((m[0][2], m[1][2], 0.0))  # the head bone's Z axis is the face's forward (-Y at rest)
        if fwd.length < 1e-4:
            return self.facing(c)
        fwd.normalize()
        return fwd

    def shot_at(self, t):
        for s in self.P["shots"]:
            if s["t0"] <= t < s["t1"]:
                return s
        return self.P["shots"][-1]

    def camera(self, t):
        from mathutils import Vector
        from .acting import noise
        s = self.shot_at(t)
        kind, _, arg = s["kind"].partition(":")
        cast = self.P["cast"]
        spk = s.get("who") or cast[0]
        other = next((c for c in cast if c != spk), spk)
        u = (t - s["t0"]) / max(s["t1"] - s["t0"], 1e-3)  # 0..1 through the shot
        A, B = self.head(cast[0]), self.head(cast[1]) if len(cast) > 1 else self.head(cast[0])
        mid = (A + B) / 2
        sep = (B - A)
        sep.z = 0
        n = Vector((-sep.y, sep.x, 0.0))
        if n.length < 1e-4:
            n = Vector((0, -1, 0))
        n.normalize()
        if n.y > 0:
            n = -n  # the camera stays on the audience side (-Y)
        vertical = self.P["fmt"] == "short"
        aspect = (9 / 16) if vertical else (16 / 9)

        def dist_for(frame_h, lens_mm, need_w=0.0):
            """Camera distance so the frame shows frame_h metres top to bottom (and at least need_w side to side)."""
            fov_v = 2 * math.atan(12.0 / lens_mm)  # 24 mm sensor height (sensor_fit VERTICAL)
            h = max(frame_h, need_w / aspect)
            return (h / 2) / math.tan(fov_v / 2)
        if kind in ("cu", "react"):
            who = spk if kind == "cu" else other
            if kind == "react" and s.get("who") is None:
                who = cast[1]
            h = self.head(who)
            fd = self.head_forward(who)  # where the FACE points (the head turns to look at things), not the body
            dirv = (fd * 1.0 + n * 0.32)  # a gentle 3/4: mostly the face, turned a little to the audience side
            dirv.z = 0
            dirv.normalize()
            lens = 50
            d = dist_for(1.55 - 0.15 * u, lens, need_w=1.0)  # head and shoulders, with a slow push-in
            tgt = h + Vector((0, 0, -0.32))
            pos = tgt + dirv * d + Vector((0, 0, 0.05))
        elif kind == "ots":
            listener = other
            hl, hs = self.head(listener), self.head(spk)
            back = (hl - hs)
            back.z = 0
            back.normalize()
            perp = Vector((-back.y, back.x, 0))
            if perp.dot(n) < 0:
                perp = -perp
            lens = 35
            pos = hl + back * 1.7 + perp * 1.0 + Vector((0, 0, 0.1))
            tgt = hs + Vector((0, 0, -0.4))
        elif kind == "track":
            who = arg or spk
            h = self.head(who)
            lens = 32
            d = dist_for(2.9, lens)
            tgt = h + Vector((0, 0, -0.75))
            pos = tgt + n * d + Vector((0, 0, 0.1))
        elif kind == "insert":
            pr = self.props.get(arg)
            if pr and pr["objs"]:  # the middle of what the prop really is (a sheet hangs high, a rope lies low)
                vis = [o for o in pr["objs"] if not o.hide_render] or pr["objs"]
                p = sum((o.matrix_world.translation for o in vis), Vector()) / len(vis)
                if pr["def"]["kind"] == "sheet":
                    p = next(o for o in pr["objs"] if o.name.startswith("sheet")).matrix_world.translation
            else:
                p = mid
            lens = 50
            d = dist_for(0.75, lens)
            dirv = Vector((0.15, -0.8, 0.58)).normalized()
            tgt = p + Vector((0, 0, 0.03))
            pos = tgt + dirv * d * (1.0 - 0.12 * u)
        elif kind == "wide":
            lens = 28
            d = dist_for(4.6, lens, need_w=sep.length + 3.0)
            tgt = mid + Vector((0, 0, -0.75))
            pos = tgt + n * (d * (1.0 - 0.06 * u)) + Vector((0, 0, 0.25))
        else:  # two-shot: both, full body
            lens = 35
            d = dist_for(2.7, lens, need_w=sep.length + 1.5)
            tgt = mid + Vector((0, 0, -0.65))
            pos = tgt + n * (d * (1.0 - 0.05 * u)) + Vector((0, 0, 0.15))
        # a living camera: tiny hand-held drift
        pos = pos + Vector((0.012 * noise(t, 1, 0.6), 0.01 * noise(t, 2, 0.5), 0.01 * noise(t, 3, 0.7)))
        cam = self.cam
        cam.location = pos
        cam.rotation_euler = (tgt - pos).to_track_quat("-Z", "Y").to_euler()
        cam.data.lens = lens
        cam.data.dof.focus_distance = (tgt - pos).length
        # the face key light sits up and to the side of the camera
        right = (tgt - pos).cross(Vector((0, 0, 1)))
        right.normalize() if right.length else None
        self.key.location = pos + right * 1.4 + Vector((0, 0, 1.2))
        self.key.rotation_euler = (tgt - self.key.location).to_track_quat("-Z", "Y").to_euler()

    def metrics(self, f):
        """What the frame really shows, for the quality gate: mouth opening, joint angles, position, speaker."""
        t = f / self.P["fps"]
        sp = self.speaking(t)
        out = {"f": f, "speaking": sp["who"] if sp else None, "mouth": {}, "joints": {}, "pos": {}}
        for c, tn in self.toons.items():
            out["mouth"][c] = round(tn.keys["open"].value + 0.6 * tn.keys["round"].value + 0.3 * tn.keys["wide"].value, 3)
            out["joints"][c] = [round(math.degrees(v), 2) for pb in tn.arm.pose.bones for v in pb.rotation_euler]
            out["pos"][c] = [round(v, 3) for v in tn.arm.location[:2]]
        return out

    def render_frame(self, f, path, log=None):
        self.apply(f / self.P["fps"])
        self.sc.render.filepath = path
        self.bpy.ops.render.render(write_still=True)
        if log is not None:
            log.write(json.dumps(self.metrics(f)) + "\n")
            log.flush()


# ====================================================================== chunks and the finished film
def chunk(work, k, N, frames=None, res=None, samples=None, every=1):
    import time
    P = json.load(open(os.path.join(work, "plan.json")))
    n = P["n_frames"]
    a, b = n * k // N, n * (k + 1) // N
    fd = frames or os.path.join(work, "frames")
    os.makedirs(fd, exist_ok=True)
    S = Scene(P, res, samples)
    t0 = time.time()
    log = open(os.path.join(fd, f"metrics_{k:02d}.jsonl"), "a")
    for f in range(a, b, every):
        p = os.path.join(fd, f"f_{f:05d}.jpg")
        if os.path.exists(p):
            S.apply(f / P["fps"])  # already rendered (a resumed run): only its measurements
            log.write(json.dumps(S.metrics(f)) + "\n")
            continue
        S.render_frame(f, p, log)
        if (f - a) % 25 == 0:
            print(f"frame {f} ({f - a + 1}/{b - a}) {time.time() - t0:.0f}s", flush=True)
    return fd


def soundtrack(P, work):
    """Dialogue + effects + footsteps + garden ambience + music under the voices -> mastered WAV."""
    import numpy as np
    sys.path.insert(0, STUDIO)
    import audio
    from scipy.io import wavfile
    dur = P["duration"]
    voice_events = [(s["t0"], s["who"], {"wav": s["wav"]}) for s in P["speech"]]
    sfx_events = [(x[0], x[1], 0.6 * (x[2] if len(x) > 2 else 1.0)) for x in P["sfx"] if x[1] in audio.SFX_KINDS]
    # dialogue first: music low (and lower still under the voices), effects a little under the voices
    stereo, _ = audio.build_soundtrack(dur, P.get("music", "silly"), P.get("seed", 7), voice_events, sfx_events, music_gain=0.11, duck_amount=0.6)
    n = len(stereo)
    sr = audio.SR
    rng = np.random.default_rng(5)
    extra = np.zeros(n)
    for x in P["sfx"]:  # footsteps: a soft thump with a little grit
        if x[1] != "step":
            continue
        L = int(0.09 * sr)
        tt = np.arange(L) / sr
        s = (np.sin(2 * np.pi * 95 * tt) * np.exp(-tt * 45) + 0.25 * rng.standard_normal(L) * np.exp(-tt * 70)) * 0.22 * (x[2] if len(x) > 2 else 1)
        i = int(x[0] * sr)
        extra[i:i + L] += s[:max(0, n - i)]
    t = 0.4
    while t < dur - 0.5:  # garden birds, far away
        L = int(0.12 * sr)
        tt = np.arange(L) / sr
        f0 = rng.uniform(2600, 4200)
        chirp = np.sin(2 * np.pi * (f0 + 1800 * tt / 0.12) * tt) * np.sin(np.pi * tt / 0.12) * 0.025
        i = int(t * sr)
        extra[i:i + L] += chirp[:max(0, n - i)]
        t += rng.uniform(1.2, 3.4)
    stereo = stereo + np.stack([extra, extra], axis=1)
    wav = os.path.join(work, "mix.wav")
    wavfile.write(wav, sr, np.clip(stereo, -1, 1).astype(np.float32))
    audio.master_loudness(wav, target=-14.0)
    return wav


def finish(work, out_mp4, frames=None):
    import subprocess
    P = json.load(open(os.path.join(work, "plan.json")))
    fd = frames or os.path.join(work, "frames")
    missing = [f for f in range(P["n_frames"]) if not os.path.exists(os.path.join(fd, f"f_{f:05d}.jpg"))]
    if missing:
        raise RuntimeError(f"{len(missing)} frames missing (first {missing[:5]})")
    wav = soundtrack(P, work)
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-framerate", str(P["fps"]), "-i", os.path.join(fd, "f_%05d.jpg"), "-i", wav,
                    "-c:v", "libx264", "-preset", "medium", "-crf", "18", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k",
                    "-shortest", "-movflags", "+faststart", out_mp4], check=True)
    srt = os.path.splitext(out_mp4)[0]
    for sc in ("hi", "ur"):
        with open(f"{srt}.{sc}.srt", "w") as f:
            for i, s in enumerate(P["subs"], 1):
                f.write(f"{i}\n{_ts(s['t0'])} --> {_ts(s['t1'])}\n{s[sc]}\n\n")
    return out_mp4


def _ts(x):
    h, m = int(x // 3600), int(x % 3600 // 60)
    s = x - h * 3600 - m * 60
    return f"{h:02d}:{m:02d}:{s:06.3f}".replace(".", ",")


if __name__ == "__main__":
    sys.path.insert(0, STUDIO)
    cmd = sys.argv[1]
    if cmd == "plan":
        from movie.story import STORIES
        if sys.argv[2] == "today":  # the research picks today's story
            from movie import story_gen
            st, why = story_gen.pick()
            print("story:", st["id"], "|", why)
            st["why"] = why
        elif sys.argv[2] in STORIES:
            st = STORIES[sys.argv[2]]
        else:
            from movie import story_gen
            st = story_gen.SHAPES[sys.argv[2]]()
        p = plan(st, sys.argv[3])
        print(json.dumps({k: p[k] for k in ("duration", "n_frames", "voice_engines")}, ensure_ascii=False))
    elif cmd == "chunk":
        chunk(sys.argv[2], int(sys.argv[3]), int(sys.argv[4]))
    elif cmd == "finish":
        finish(sys.argv[2], sys.argv[3])
        from movie import qc
        r = qc.check(sys.argv[2], sys.argv[3])
        print("QUALITY:", r["status"])
        for c in r["checks"]:
            print(("PASS " if c["ok"] else ("FAIL " if c["critical"] else "WARN ")) + c["check"], "|", str(c["detail"])[:160])
