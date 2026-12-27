"""Regression tests: problems that were found and fixed must never come back (owner, 13 Dec 2026).

    python tests/run_regressions.py          (needs ffmpeg + requirements.txt; no Blender, no network)

Each test is a plain function; the script prints PASS/FAIL per test and exits 1 if any failed.
"""
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import traceback

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "studio"))
TMP = tempfile.mkdtemp(prefix="bubu_tests_")


class StubVoice:
    """Speech-like test tone instead of Edge TTS (no network in tests)."""
    fallbacks = 0

    def make(self, line, prof=None):
        text = line.get("ur") or line.get("hi") or "x"
        d = max(0.8, min(6.0, 0.075 * len(text)))
        wav = os.path.join(TMP, "v_" + hashlib.md5(f"{d}".encode()).hexdigest()[:8] + ".wav")
        if not os.path.exists(wav):
            subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", f"sine=f=220:d={d}", "-af", "volume=0.3,tremolo=f=5:d=0.9",
                            "-ar", "44100", "-ac", "1", wav], check=True)
        return wav, d


_STORIES = {}


def story(key, kind):
    if (key, kind) not in _STORIES:
        from bot import munna
        st = munna.make(StubVoice(), 12345, key, kind)
        st["brand"] = "Bubu Toons"
        _STORIES[(key, kind)] = st
    return _STORIES[(key, kind)]


def clip(path, color="0x66CCFF", size="1080x1920", d=3, black_start=False, freq=330):
    """A small test video (optionally starting with 0.5 s of black)."""
    vf = "drawbox=t=fill:c=black:enable='lt(t,0.5)'" if black_start else "null"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", f"color=c={color}:s={size}:d={d}:r=30",
                    "-f", "lavfi", "-i", f"sine=f={freq}:d={d}", "-vf", vf, "-c:v", "libx264", "-pix_fmt", "yuv420p",
                    "-c:a", "aac", "-ar", "48000", "-ac", "2", "-shortest", path], check=True)
    return path


# ------------------------------------------------------------------ stories
def test_every_story_pattern_generates():
    """13 Dec: all story patterns (Shorts and long) build with a test voice; Shorts stay short, mains are 2 stories."""
    from bot import munna, munna_gen as G
    keys = [("main", f"gen:{p}:{t[0]}" + (":dog" if p == "lost_animal" else "")) for p, (_, t) in G.MAIN_PATTERNS.items()]
    keys += [("short", f"gen:{p}:{t[0]}" + (":cat" if p in G.ANIMAL_SHORTS else "")) for p, (_, t) in G.SHORT_PATTERNS.items()]
    keys += [("main", k) for k in munna.MAINS] + [("short", k) for k in munna.SHORTS]
    for kind, k in keys:
        st = story(k, kind)
        total = sum(float(s["duration"]) for s in st["scenes"])
        if kind == "short":
            pat = k.split(":")[1] if k.startswith("gen:") else k
            assert total <= (75 if pat in getattr(G, "MINI_SHORTS", ()) else 40), f"{k}: Short of {total:.0f} s"
        else:
            assert total >= 150, f"{k}: main of only {total:.0f} s (the bonus story is missing?)"


def test_long_video_has_one_goodbye_and_no_repeated_moments():
    """13 Dec: a main video = story + bonus story: one goodbye at the very end, in-between moments not repeated."""
    from bot import munna
    st = story("gen:race:ball", "main")
    assert st["munna"].get("bonus"), "no bonus story"
    byes = {munna.rename(h) for h, _ in munna.BYE}
    lines = [e[2].get("hi", "") for sc in st["scenes"] for e in sc.get("say", []) if isinstance(e[2], dict)]
    n_bye = sum(1 for ln in lines if ln in byes)
    assert n_bye == 1 and lines[-1] in byes, f"{n_bye} goodbyes"
    dance = [ln for ln in lines if "छोटा सा डांस" in ln]
    assert len(dance) <= 1, "the dance moment is told twice"


def test_shorts_open_on_a_close_shot():
    """13 Dec: the Shorts' first scene is a close shot (no wide shot of two small kids in an empty room)."""
    st = story("gen:lost:ball", "short")
    assert st["scenes"][0].get("shot") in ("single", "insert"), st["scenes"][0].get("shot")



def test_long_video_story_starts_within_8_seconds():
    """13 Dec (YouTube retention: half the viewers gone by 14 s, before the story began): no logo intro, no
    'today's story' scene, no break in the first 40 s."""
    import engine
    for key in ("gen:race:ball", "puppy"):
        scenes, _ = engine.compile_story(story(key, "main"), "long")
        assert not scenes[0].get("_brand"), "the logo intro is back"
        hi = [e[2].get("hi", "") for e in scenes[1].get("say", []) if isinstance(e[2], dict)]
        assert scenes[1]["_t0"] <= 8.0, f"{key}: the story starts at {scenes[1]['_t0']:.1f} s"
        assert not any("आज की कहानी" in h for h in hi), "the 'today's story' scene is back"

# ------------------------------------------------------------------ picture
def test_no_black_first_frame():
    """13 Dec: videos used to fade in from black; the overlay at T=0 must not darken the picture."""
    import cairo
    import engine
    r = engine.Renderer(story("gen:lost:ball", "short"), "short", None, None)
    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, r.W, r.H)
    ctx = cairo.Context(surf)
    r.frame(ctx, 0.0, overlay=True)
    surf.flush()
    import numpy as np
    a = np.ndarray((r.H, r.W, 4), np.uint8, buffer=surf.get_data(), strides=(surf.get_stride(), 4, 1))
    dark = ((a[:, :, 3] > 200) & (a[:, :, :3].max(axis=2) < 20)).mean()
    assert dark < 0.2, f"{dark:.0%} of the first frame is covered black"


def test_quality_gate_catches_a_black_start():
    from bot import review
    bad = review.check_video(clip(os.path.join(TMP, "bad.mp4"), black_start=True), "short")[0]
    good = review.check_video(clip(os.path.join(TMP, "good.mp4")), "short")[0]
    assert any("black/dark frame" in p for p in bad), bad
    assert not any("black/dark frame" in p for p in good), good


# ------------------------------------------------------------------ sound
def test_soundtrack_never_wraps_or_pumps():
    """13 Dec: loud samples wrapped round to -1 in the 16-bit file (clicks); the music pumped between words."""
    import numpy as np
    import audio
    n = audio.SR * 6
    voice = np.zeros(n)
    for k in range(5):  # loud words with short gaps
        s = int((0.5 + k * 1.0) * audio.SR)
        voice[s:s + int(0.7 * audio.SR)] = 1.4 * np.sin(np.arange(int(0.7 * audio.SR)) / audio.SR * 2 * np.pi * 200)
    duck = audio.duck_envelope(voice)
    mid = duck[int(1.0 * audio.SR):int(4.5 * audio.SR)]
    assert mid.min() > 0.5, f"music comes back up between words (envelope {mid.min():.2f})"
    out = audio.soft_clip(voice * 3)
    assert np.abs(out).max() <= 1.0, "soft clip lets samples over full scale"
    path = os.path.join(TMP, "a.wav")
    from scipy.io import wavfile
    wavfile.write(path, audio.SR, (np.clip(np.stack([voice, voice], 1), -1, 1) * 32767).astype(np.int16))
    _, x = wavfile.read(path)
    assert np.abs(np.diff(x[:, 0].astype(int))).max() < 40000, "wrap-around click in the 16-bit file"


def test_stereo_is_phone_safe():
    """13 Dec: the old 12 ms delay on one side made a hollow sound on mono phone speakers."""
    import numpy as np
    import audio
    rng = np.random.default_rng(1)
    mus = rng.standard_normal(audio.SR * 4) * 0.2
    side = audio._decorrelate(mus)
    L, R = mus + side * 0.18, mus - side * 0.18
    assert np.allclose((L + R) / 2, mus), "the side signal does not cancel in mono"


# ------------------------------------------------------------------ outputs
def test_weekly_compilation_joins_4k_and_1080p():
    """13 Dec: the Sunday compilation failed joining 4K and 1080p episodes in one ffmpeg concat."""
    from bot import daily
    root = os.path.join(TMP, "wkroot")
    os.makedirs(os.path.join(root, "docs"), exist_ok=True)
    files = [clip(os.path.join(TMP, f"ep{i}.mp4"), size=s, d=35, freq=300 + 50 * i)
             for i, s in enumerate(("3840x2160", "1920x1080", "3840x2160"))]
    batches = {"batches": [{"id": f"b{i}", "status": "published", "topic_keys": {"main": f"munna-x-{i}"},
                            "items": [{"key": "main", "url": "file://" + f, "title": f"Kahani {i} | Urdu"}]} for i, f in enumerate(files)]}
    json.dump(batches, open(os.path.join(root, "docs", "batches.json"), "w"))
    old = daily.ROOT
    daily.ROOT = root
    try:
        out = os.path.join(TMP, "wkout")
        os.makedirs(out, exist_ok=True)
        r = daily.weekly_compilation(out, max_min=40)
    finally:
        daily.ROOT = old
    assert r, "no compilation made"
    w = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height:format=duration", "-of", "csv=p=0",
                        os.path.join(out, "weekly.mp4")], capture_output=True, text=True).stdout.split()
    assert w[0].startswith("1920,1080"), w
    assert r[1][0][1] == "Kahani 0", r[1]


def test_instagram_caption_has_at_most_5_hashtags():
    from bot import instagram, munna
    st = story("gen:lost:ball", "short")
    for text in (instagram.caption("T", munna.description(st, "Bubu Toons", "short")),
                 munna.platform_captions(st, "Bubu Toons", "short")["instagram"]):
        assert len(re.findall(r"#\w+", text)) <= 5, text


def test_thumbnail_thing_is_the_storys_star():
    from bot import munna
    st = story("puppy", "main")
    assert munna.story_thing(st)[0] == "dog", munna.story_thing(st)


def test_living_room_has_one_rug():
    """13 Dec: two rugs in one plane rendered as a black oval (checked in the source: Blender is not needed)."""
    src = open(os.path.join(ROOT, "studio", "render3d.py")).read()
    living = src[src.index("    def _living(self, n):"):src.index("    def _room(self, n):")]
    assert '"_rug"' not in living, "the living room makes its own rug again (room() already lays one)"



def _blender():
    """The tests machine on GitHub has no Blender: the checks that need it run on the render side / locally only."""
    import importlib.util
    if importlib.util.find_spec("bpy"):
        return True
    print("(skipped: no Blender here)")
    return False


def test_black_hole_is_found():
    """15 Dec: a machine that loses the lawn's material leaves a black area; the check must see it, dark hair must pass."""
    if not _blender():
        return
    import numpy as np
    from PIL import Image
    import render3d
    rng = np.random.default_rng(1)
    a = rng.integers(60, 255, (810, 1440, 3), dtype=np.uint8)
    good, bad = os.path.join(TMP, "g.jpg"), os.path.join(TMP, "b.jpg")
    a[100:300, 500:800] = rng.integers(0, 60, (200, 300, 3), dtype=np.uint8)  # hair: dark, never flat black
    Image.fromarray(a).save(good, quality=93)
    a[600:700, 0:500] = 0
    Image.fromarray(a).save(bad, quality=93)
    assert not render3d.black_hole(good) and render3d.black_hole(bad)


def test_voice_hiss_is_held_back():
    """20 Dec: "s" and "ch" came out nearly as loud as the vowels; they are turned down, the rest of the line is not touched."""
    import wave
    import numpy as np
    from bot import narrate
    sr, t = 44100, np.arange(44100 * 2) / 44100
    x = .25 * np.sin(2 * np.pi * 220 * t) * (np.abs((t * 2) % 1 - .5) > .12)
    r = np.random.RandomState(1).randn(len(t))
    hiss = np.diff(r, prepend=0) * .16 * ((t > 1.0) & (t < 1.1))
    p = os.path.join(TMP, "hiss.wav")
    with wave.open(p, "wb") as f:
        f.setnchannels(1); f.setsampwidth(2); f.setframerate(sr); f.writeframes((np.clip(x + hiss, -1, 1) * 32767).astype("<i2").tobytes())
    narrate.soften_s(p)
    with wave.open(p, "rb") as f:
        y = np.frombuffer(f.readframes(f.getnframes()), dtype="<i2") / 32767
    k = (t > 1.02) & (t < 1.08)
    rms = lambda a: float(np.sqrt((a ** 2).mean()))
    assert rms(np.diff(y[k])) < .45 * rms(np.diff((x + hiss)[k])), "the hiss is as loud as before"
    q = t < .9
    assert np.abs(y[q] - x[q]).max() < .01, "the clean part of the line changed"


def test_4k_is_as_bright_as_the_render_and_fits_the_upload():
    """20 Dec: the 4K copy had a dark vignette; long stories missed 4K because the file came out over the limit."""
    from bot import daily
    p = clip(os.path.join(TMP, "for4k.mp4"), size="1920x1080", d=2)

    def corner(q):
        raw = subprocess.run(["ffmpeg", "-v", "error", "-ss", "1", "-i", q, "-frames:v", "1", "-vf", "scale=320:180,format=gray", "-f", "rawvideo", "-"], capture_output=True, check=True).stdout
        return raw[5 * 320 + 5], raw[90 * 320 + 160]
    a = corner(p)
    daily.to_4k({}, p)
    w = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width", "-of", "csv=p=0", p], capture_output=True, text=True).stdout.strip().strip(",")
    assert w == "3840", w
    b = corner(p)
    assert abs(a[0] - b[0]) <= 3 and abs(a[1] - b[1]) <= 3, (a, b)


def test_children_have_lace_and_clean_arms():
    """20 Dec: lace frills on cuffs and hem, an even hem, nothing but skin on the forearms, denim (not a plain patch) under the shirt."""
    import numpy as np
    from cast3d import solid
    V, parts = solid.build("munna")
    P = {p["name"]: p for p in parts}
    assert {"arm_lace0", "arm_lace1", "skirt_lace"} <= set(P), sorted(P)
    z = P["skirt"]["v"][:, 2]
    low = P["skirt"]["v"][z < z.min() + .004]
    assert np.ptp(low[:, 0]) > .40, "the hem comes in to a point"
    for key in ("munna", "mama"):
        V, parts = solid.build(key)
        A = solid.arm_picture(key, V)
        for i in (0, 1):
            _, e, d, n = solid.arm_frame(key, i, V, solid.apose_off(V), 2)
            for t in (60, 110, 160):
                r, g, b = A[int(e[1] + d[1] * t), int(e[0] + d[0] * t), :3]
                assert r > .65 and r > g > b, (key, i, t, r, g, b)
        assert all(np.isfinite(p["v"]).all() for p in parts)
    assert "jeansfront" in {p["tex"] for p in solid.build("mama")[1]}


def test_official_colours_hips_hair_and_folded_arms():
    """22 Dec: dress pink and hoodie blue as deep as the official picture (skin and white lace untouched), Munna's hair
    down to the hips, and the moral is said with folded arms (the official picture's pose), held for the whole line."""
    import numpy as np
    from cast3d import solid, solid_actor
    px = np.array([[[246, 140, 178, 255], [240, 195, 164, 255], [250, 250, 250, 255], [15, 102, 210, 255]]], float) / 255
    m, k = solid.richer(px, "munna") * 255, solid.richer(px, "mama") * 255
    pink, skin, white = m[0, 0], m[0, 1], m[0, 2]
    assert pink[1] < 130 and pink[0] > 235, pink  # deeper pink, not darker
    assert np.abs(skin - px[0, 1] * 255).max() < 1 and np.abs(white - px[0, 2] * 255).max() < 1, (skin, white)
    assert k[0, 3][1] < 100 and k[0, 3][2] > 195, k[0, 3]
    V, parts = solid.build("munna")
    locks = next(p for p in parts if p["name"] == "locks")
    assert 1 - locks["v"][:, 2].min() > .58, 1 - locks["v"][:, 2].min()
    p = solid_actor.action("proud", 1.5, 10.0, 3.7, 0)
    assert p["fold"] > .9 and p["hL"][0] < 0 and p["hR"][0] < 0 and p["hL"][2] > .5, p
    st = story("gen:race:train", "main")
    held = [a for sc in st["scenes"][-3:] for ch in sc.get("characters", {}).values() for a in zip(ch["actions"], ch["actions"][1:]) if a[0][1] == "proud"]
    assert held and all(b[0] - a[0] > 2.0 for a, b in held), held



def test_mama_hair_close_at_the_sides_arms_relaxed_tiled_bathroom():
    """23 Dec: Mama's hair is full on top but close over the ears (it made a wide bowl that hid the ears), the arms hang
    near the body at rest (they stood out like a doll's), the bathroom has a tiled floor, the new Shorts build."""
    import numpy as np
    from cast3d import solid, solid_actor
    V, parts = solid.build("mama")
    head = next(p for p in parts if p["name"] == "head")["v"]
    locks = next(p for p in parts if p["name"] == "locks")["v"]
    ear = solid.EAR["mama"]
    band = locks[np.abs((1 - locks[:, 2]) - (ear["y"] - ear["r"][2])) < .012]  # the hair at the top of the ear
    assert np.abs(band[:, 0]).max() < ear["x"] + .016, np.abs(band[:, 0]).max()
    assert np.abs(head[:, 0]).max() < .142, np.abs(head[:, 0]).max()
    p = solid_actor.action("idle", 1.0, 5.0, 3.7, 0)
    assert p["hL"][0] < .17 and p["hR"][0] < .17, p
    import render3d
    assert "#7FD0E8" in render3d.TILES and hasattr(render3d.Sets, "floor_tile_mat")
    for k in ("gen:jhappi:balloon", "gen:jhappi:kite", "gen:wash:banana"):
        st = story(k, "short")
        assert 15 < sum(float(s["duration"]) for s in st["scenes"]) <= 40, k
    acts = {a[1] for sc in story("gen:jhappi:kite", "short")["scenes"] for ch in sc["characters"].values() for a in ch["actions"]}
    assert {"sad", "hug"} <= acts, acts

def test_spinning_things_stay_above_the_ground():
    """20 Dec: a spinning ball sank into the lawn half of the time."""
    import importlib.util
    if not importlib.util.find_spec("bpy"):
        return
    import bpy
    import render3d
    seen = 0
    for pat in ("gen:share:ball", "gen:share:car"):
        st = story(pat, "short")
        G = render3d.Stage3D(st, "short", None, None, TMP)
        for sc in G.r2d.scenes:
            if not any(p.get("motion") == "spin" for p in sc.get("props", [])):
                continue
            for k in range(8):
                G.frame_props_only = True
                G.frame(sc["_t0"] + .3 + k * .31, "")
                for o in G.cards.cards.values():
                    if not o.hide_render:
                        bpy.context.view_layer.update()
                        low = min((o.matrix_world @ v.co).z for v in o.data.vertices)
                        assert low > -.12, (pat, k, low)
                        seen += 1
    assert seen >= 8, seen


def test_sounds_have_no_clicks():
    """15 Dec: no effect starts with a jump (the hearts sound did), the place's sound bed stays quiet and never silent."""
    import numpy as np
    import audio
    for k in ("kiss", "clap", "tada"):
        x = np.asarray(audio.sfx(k))
        assert abs(x[0]) < 0.02 and np.isfinite(x).all(), k
    bed = audio.ambience_track(audio.SR * 8, [(0, 4, "park"), (4, 8, "living")])
    assert len(bed) == audio.SR * 8 and 1e-4 < np.abs(bed).max() < 0.08


def test_every_3d_prop_builds():
    """15 Dec: each 3D prop model builds, stands about on the ground and has the size of the card it replaces."""
    if not _blender():
        return
    import bpy
    import props3d
    import render3d
    bpy.ops.wm.read_factory_settings(use_empty=True)
    render3d._MATS.clear()
    for k in props3d.MODELS:
        o = props3d.build(k, "red", render3d.mat)
        ys, xs = [v.co.y for v in o.data.vertices], [v.co.x for v in o.data.vertices]
        assert 0.25 < max(ys) < 0.72 and min(ys) > (-0.05 if k != "balloon" else -0.5) and max(xs) - min(xs) < 0.85, k
    assert props3d.build("no_such_thing", "red", render3d.mat) is None


def test_children_have_real_hair_and_animals_one_skin():
    """16 Dec: both solid children build with their locks of hair (the girl with her band), and an animal's body is one closed
    skin instead of a string of balls."""
    if not _blender():
        return
    import bpy
    import numpy as np
    import render3d
    from cast3d import solid
    for key in ("munna", "mama"):
        _, parts = solid.build(key)
        got = {p["name"]: p for p in parts}
        assert "locks" in got and len(got["locks"]["v"]) > 3000 and ("band" in got) == (key == "munna"), key
        assert all(np.isfinite(p["v"]).all() and np.isfinite(p["w"]).all() for p in parts), key
    bpy.ops.wm.read_factory_settings(use_empty=True)
    render3d._MATS.clear()
    a = render3d.Animal("t", "dog")
    assert a.height > 0.4 and len(bpy.data.objects["t_torso"].data.vertices) > 300


def test_footsteps_follow_the_walk():
    """16 Dec: a child who walks across makes soft steps in the sound, one who stands makes none; they start without a click."""
    import numpy as np
    import audio
    for k in ("step_grass_0", "step_earth_1", "step_floor_3"):
        x = np.asarray(audio.sfx(k))
        assert abs(x[0]) < 0.02 and 0.1 < np.abs(x).max() < 1.0 and np.isfinite(x).all(), k
    if not _blender():
        return
    import engine
    import render3d
    sc = {"duration": 3, "background": "park", "say": [], "props": [], "characters": {
        "munna": {"x": [[0, .2], [2, .8]]}, "mama": {"x": .9}}}
    r = engine.Renderer({"intro": False, "outro": False, "cast": {n: {"cast3d": n, "kid": 1} for n in ("munna", "mama")}, "scenes": [sc]}, "long", None, None)
    steps = render3d.footsteps(r)
    assert 4 <= len(steps) <= 14 and all(0 <= s[0] <= 2.1 for s in steps), steps


def test_story_things_have_3d_models():
    """17 Dec: the seaside stories' own things (castle, sand pile) are real 3D models, and each castle scene shows the castle."""
    src = open(os.path.join(ROOT, "studio", "props3d.py")).read()
    assert "sandcastle, sandpile" in src
    st = story("gen:castle:crown", "short")
    seen = [p.get("type") for sc in st["scenes"] for p in sc.get("props", [])]
    assert "sandcastle" in seen and "sandpile" in seen, seen


def test_music_is_stereo_and_mono_safe():
    """17 Dec: the width of the music cancels out on a one-speaker phone, and the bass goes on under the voices."""
    import audio
    st, _ = audio.build_soundtrack(6.0, "happy", 3, [], [], places=[(0, 6, "garden")])
    mid, side = st.mean(axis=1), (st[:, 0] - st[:, 1]) / 2
    assert 0.02 < side.std() / mid.std() < 0.6, side.std() / mid.std()


def test_daily_stats_calculations():
    """13 Dec: yesterday vs the day before, 7-day growth, best video, missing days never counted as zero,
    unavailable platforms keep their reason, posting status per platform."""
    from bot import daily_stats as D
    def yt(views, subs, vids):
        return {"available": True, "followers": subs, "views_total": views,
                "videos": {k: {"title": k, "views": v, "short": k.startswith("s")} for k, v in vids.items()}}
    days = {}
    base = __import__("datetime").date(2026, 11, 20)
    for i in range(22):
        d = (base + __import__("datetime").timedelta(days=i)).isoformat()
        days[d] = {"youtube": yt(1000 + 100 * i, 10 + i, {"s1": 10 * i, "long1": 90 * i}),
                   "tiktok": {"available": False, "reason": "not connected"}}
    hist = {"days": days}
    s = D.platform_summary(hist, "youtube", "2026-12-12")
    assert s["yesterday"]["date"] == "2026-12-11" and s["yesterday"]["views"] == 100 and s["yesterday"]["new_followers"] == 1, s["yesterday"]
    assert s["yesterday"]["shorts_views"] == 10 and s["yesterday"]["long_views"] == 90, s["yesterday"]
    assert s["best_video_yesterday"]["id"] == "long1", s.get("best_video_yesterday")
    assert s["last_7_days"]["views"] == 700 and s["last_7_days"]["views_growth_pct"] == 0.0, s["last_7_days"]
    del hist["days"]["2026-12-10"]  # a missing day: yesterday's gain is unknown, not zero
    s = D.platform_summary(hist, "youtube", "2026-12-12")
    assert s["yesterday"]["views"] is None, s["yesterday"]
    t = D.platform_summary(hist, "tiktok", "2026-12-12")
    assert not t["available"] and "not connected" in (t["reason"] or ""), t


def test_full_hair_curtain_and_birthday_story():
    """24 Dec (also the rainy-day story): Munna's long hair is one wide curtain below the shoulders as in the official picture (from the front it read
    as two narrow bunches); the birthday main story builds, keeps Mama out of the secret scenes and is on the dashboard."""
    from bot import munna, munna_gen as G
    from cast3d import solid
    V, parts = solid.build("munna")
    v = next(p for p in parts if p["name"] == "locks")["v"]
    q = 1 - v[:, 2]
    low = v[(q > .45) & (q < .52)]
    assert abs(low[:, 0]).max() > .285, abs(low[:, 0]).max()  # (it was .266)
    assert "birthday" in G.MAIN_PATTERNS and "birthday" in munna.DASH_MAINS
    st = story("gen:birthday:kite", "main")
    secret = [sc for sc in st["scenes"] if sc.get("background") in ("bedroom", "kitchen") and sc["characters"].keys() == {"munna"}]
    assert len(secret) >= 3, len(secret)
    st = story("gen:rainy:boat", "main")
    assert "rainy" in munna.DASH_MAINS and {"rain", "living"} <= {sc.get("background") for sc in st["scenes"]}

def test_mood_voices_and_colour_shorts():
    """25 Dec: a line's acting colours the voice a little (never a neutral line); the voice cache key keeps neutral lines as
    they were; the colour Short shows all five colours inside the narrow picture."""
    from bot import munna, narrate, saga  # noqa: F401  (munna fills saga.MOOD_VOICE)
    base = saga.VOICES["munna"]
    assert saga.mood_voice(base, None) is base and saga.mood_voice(base, "nod") is base
    sad, joy = saga.mood_voice(base, "sad"), saga.mood_voice(base, "jump")
    assert int(sad["rate"][:-1]) < int(base["rate"][:-1]) < int(joy["rate"][:-1]) and sad["lufs"] < -17 < joy["lufs"]
    assert "loudnorm=I=-18.5:" in narrate.voice_filter(1.0, -18.5) and "loudnorm=I=-17:" in narrate.voice_filter(1.0)
    st = story("gen:colours:balloon", "short")
    cols = {p.get("color") for sc in st["scenes"] for p in sc.get("props", [])}
    assert {"red", "yellow", "green", "blue", "pink"} <= cols, cols
    assert all(0.3 <= p["x"] <= 0.7 for sc in st["scenes"] for p in sc.get("props", []) if p.get("type") == "balloon")
    story("gen:shadow:ball", "short")


def test_mama_hood_green_living_room_and_road_short():
    """26 Dec: Mama's hood lies round his neck as in the official picture (his neck stood bare like a stalk): a blue roll
    outside the neck, on the shoulders, open in front; the living room is leaf green (it was peach like the kitchen); the
    road-safety Short builds in the street, a car goes by, and the moral says to cross with a grown-up."""
    import numpy as np
    from cast3d import solid
    V, parts = solid.build("mama")
    hood = next(p for p in parts if p["name"] == "hood")
    v = hood["v"]
    r = np.hypot(v[:, 0], v[:, 1])
    assert r.max() > .10 and np.percentile(r, 20) > .035, (r.max(), np.percentile(r, 20))  # round the neck (radius .042), not in it
    q = 1 - v[:, 2]
    assert .30 < q.min() and q.max() < .37, (q.min(), q.max())  # at the shoulders, under the jaw
    assert v[:, 1].min() > -.045  # open in front (the zip and the shirt show)
    a = solid.hood_picture(V.card)
    assert a[..., 2].mean() > 1.8 * a[..., 0].mean(), a[..., :3].mean((0, 1))  # blue
    assert not any(p["name"] == "hood" for p in solid.build("munna")[1])
    src = open(os.path.join(ROOT, "studio", "render3d.py")).read()
    assert '"#F3E2C7": ("#B9E98A"' in src
    from bot import munna_gen as G
    assert "road" in G.SHORT_PATTERNS
    st = story("gen:road:ball", "short")
    assert {sc.get("background") for sc in st["scenes"]} == {"street"}
    assert any(p.get("type") == "car" for sc in st["scenes"] for p in sc.get("props", []))
    lines = [e[2].get("hi", "") for sc in st["scenes"] for e in sc.get("say", []) if isinstance(e[2], dict)]
    assert any("बड़े के साथ" in ln for ln in lines) and sum(float(sc["duration"]) for sc in st["scenes"]) <= 40


def test_mama_warm_skin_party_dots_and_picnic_story():
    """27 Dec: Mama's skin is warmed and lifted (it rendered a dull grey-beige against the official picture's peach), but only
    skin: his dark hair, the white T-shirt and the blue hoodie stay as painted, and Munna is not touched; the party room has
    the confetti-dot wallpaper; the new long story `picnic` builds (kitchen, park, meadow, a little goat)."""
    import numpy as np
    from cast3d import solid
    px = np.array([[[.78, .52, .35, 1], [.95, .76, .63, 1], [.24, .11, .04, 1], [.96, .95, .94, 1], [.06, .31, .78, 1]]], np.float32)
    out = solid.skin_glow(px, "mama")
    assert out[0, 0, :3].max() > px[0, 0, :3].max() + .02 and out[0, 0, 2] < out[0, 0, 0]  # shaded skin: lighter, still warm
    for i in (2, 3, 4):  # hair, white shirt, blue hoodie
        assert np.abs(out[0, i] - px[0, i]).max() < .01, (i, out[0, i])
    assert np.abs(solid.skin_glow(px, "munna") - px).max() < 1e-6
    src = open(os.path.join(ROOT, "studio", "render3d.py")).read()
    assert "def dots_wallpaper" in src and 'PARTY_WALLS = ("#FFD6E8",)' in src
    sa = open(os.path.join(ROOT, "studio", "cast3d", "solid_actor.py")).read()
    assert "solid.skin_glow(a, key)" in sa
    from bot import munna, munna_gen as G
    assert "picnic" in G.MAIN_PATTERNS and "picnic" in munna.DASH_MAINS
    st = story("gen:picnic:apple", "main")
    assert {"kitchen", "meadow", "park"} <= {sc.get("background") for sc in st["scenes"]}
    assert any(p.get("type") == "goat" for sc in st["scenes"] for p in sc.get("props", []))
    assert '"goat": dict(fur="#F6F1E6"' in src and 'ears == "goat"' in src  # a white kid goat (the tan one read as a puppy)
    assert "tap" in G.SHORT_PATTERNS and "tap" in munna.HOOKS and "tap" in munna.DASH_SHORTS
    st = story("gen:tap:star", "short")
    assert {sc.get("background") for sc in st["scenes"]} == {"bathroom"} and sum(float(sc["duration"]) for sc in st["scenes"]) <= 40


TESTS = [v for k, v in list(globals().items()) if k.startswith("test_")]


if __name__ == "__main__":
    failed = 0
    for t in TESTS:
        try:
            t()
            print("PASS", t.__name__)
        except Exception:
            failed += 1
            print("FAIL", t.__name__)
            traceback.print_exc()
    shutil.rmtree(TMP, ignore_errors=True)
    print(f"{len(TESTS) - failed}/{len(TESTS)} passed")
    sys.exit(1 if failed else 0)
