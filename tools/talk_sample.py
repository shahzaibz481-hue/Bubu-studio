"""A vertical 20-second story in which the two children speak themselves (own voices, lips on the words). Never posted.
python tools/talk_sample.py plan out/sample [--stub]   |   join out/sample frames out/sample.mp4"""
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [ROOT, os.path.join(ROOT, "studio"), os.path.join(ROOT, "tests")]
from bot import narrate  # noqa: E402

VOICE = {"munna": dict(voice="ur-PK-UzmaNeural", script="ur", rate=6, pitch=26, kid=1.22),
         "mama": dict(voice="ur-PK-AsadNeural", script="ur", rate=5, pitch=12, kid=1.17)}
EMO = {"happy": (4, 6), "excited": (10, 14), "shock": (8, 20), "sad": (-12, -8), "kind": (-5, 2), "": (0, 0)}


def profile(who, emo):
    v, (r, p) = VOICE[who], EMO[emo]
    return dict(voice=v["voice"], script=v["script"], rate=f"{v['rate'] + r:+d}%", pitch=f"{v['pitch'] + p:+d}Hz", kid=v["kid"])


def build(voice):
    S = []

    def scene(bg, lines, munna, mama, shot="two", subj=None, start=.35, pad=.45, **k):
        t, say = start, []
        for who, emo, hi, ur in lines:
            ln = {"hi": hi, "ur": ur, "en": ""}
            wav, d = voice.make(ln, profile(who, emo))
            say.append([round(t, 2), who, dict(ln, wav=wav, dur=round(d, 2))])
            t += d + .18
        sc = dict(duration=round(max(t + pad if lines else 0, k.pop("min_d", 1.6)), 2), background=bg, say=say, props=k.pop("props", []), shot=shot, transition="none",
                  characters={n: c for n, c in (("munna", munna), ("mama", mama)) if c})
        if subj:
            sc["shot_subj"] = subj
        sc.update(k)
        S.append(sc)
        return sc
    L, R_ = .385, .625
    bal = dict(type="balloon", size=.075, color="yellow", pop_in=False)
    scene("garden", [("munna", "excited", "देखो बोबो! मेरा जादुई गुब्बारा!", "دیکھو بوبو! میرا جادوئی غبارہ!")],
          {"x": L, "actions": [[0, "idle"]]}, {"x": R_, "actions": [[0, "idle"], [1.2, "clap"]]},
          props=[dict(bal, held_by="munna", hand=1, x=.5)], text=[{"value": "JADUI GHUBBARA!", "start": .05, "end": 2.3, "color": "#FF4D8B", "y": .14, "size": .1}], sfx=[[.1, "twinkle"]])
    scene("garden", [("munna", "shock", "अरे! मेरा गुब्बारा उड़ गया!", "ارے! میرا غبارہ اڑ گیا!")],
          {"x": .5, "actions": [[0, "surprised"]]}, None, shot="single", subj="munna",
          props=[dict(bal, x=[[0, .66], [2.2, .80]], y=[[0, .50], [2.2, -.2]])], sfx=[[.1, "whoosh"]])
    scene("garden", [], {"x": L, "actions": [[0, "sad"]], "mood": [[0, "sad"]]}, {"x": [[0, .92], [1.25, .615]], "actions": [[0, "walk"], [1.25, "idle"]]}, min_d=1.5)
    scene("garden", [("mama", "kind", "उदास मत हो मिशी... मैं हूँ ना!", "اداس مت ہو مشی... میں ہوں نا!")], None, {"x": .5, "actions": [[0, "idle"]]}, shot="single", subj="mama", start=.25)
    scene("park", [("mama", "excited", "पकड़ लिया! ये लो!", "پکڑ لیا! یہ لو!")],
          {"x": L, "actions": [[0, "surprised"], [1.3, "clap"]]}, {"x": R_, "actions": [[0, "jump"], [1.5, "idle"]]}, start=1.0,
          props=[dict(bal, x=.74, y=[[0, .02], [.55, .20]], end=.6), dict(bal, held_by="mama", hand=1, x=.7, start=.6)], sfx=[[.2, "boing"], [.9, "twinkle"]])
    scene("park", [("munna", "happy", "शुक्रिया बोबो! तुम मेरे सबसे अच्छे दोस्त हो!", "شکریہ بوبو! تم میرے سب سے اچھے دوست ہو!")],
          {"x": .5, "actions": [[0, "idle"]]}, None, shot="single", subj="munna", props=[dict(bal, held_by="munna", hand=1, x=.8)])
    scene("park", [("mama", "happy", "और आपका सबसे अच्छा दोस्त कौन है?", "اور آپ کا سب سے اچھا دوست کون ہے؟")], None, {"x": .5, "actions": [[0, "idle"]]}, shot="single", subj="mama", start=.2)
    scene("park", [("munna", "excited", "बाय बाय!", "بائے بائے!")], {"x": L, "actions": [[0, "wave"]]}, {"x": R_, "actions": [[0, "idle"], [.2, "wave"]]},
          props=[dict(bal, held_by="munna", hand=-1, x=.3)], effects=[[.4, "hearts", .5, .35]], pad=1.1)
    cast = {n: dict(cast3d=n, kid=1) for n in ("munna", "mama")}
    return dict(brand="Bubu Toons", seed=515, music="playful", music_seed=5, intro=False, outro=False, cast=cast, scenes=S, topic="talk-sample")


if __name__ == "__main__":
    mode, out = sys.argv[1], sys.argv[2]
    if mode == "plan":
        os.makedirs(out, exist_ok=True)
        if "--stub" in sys.argv:
            import run_regressions as RR
            voice = RR.StubVoice()
        else:
            voice = narrate.Voice(json.load(open(os.path.join(ROOT, "config.json")))["narration"], os.path.join(out, "tts"))
        st = build(voice)
        if getattr(voice, "fallbacks", 0):
            raise SystemExit("the real voice was not reachable")
        p = os.path.join(out, "story.json")
        json.dump(st, open(p, "w"), ensure_ascii=False)
        json.dump({"videos": [["sample", "short", p]]}, open(os.path.join(out, "plan.json"), "w"))
        print("seconds:", round(sum(sc["duration"] for sc in st["scenes"]), 1))
    else:
        import render3d
        st = json.load(open(os.path.join(out, "story.json")))
        fd = os.path.join(sys.argv[3], "sample")
        miss = render3d.missing_frames(fd, render3d.n_frames(st, "short"))
        if miss:
            render3d.render_frames(st, "short", fd, frames=miss)
        print("seconds:", render3d.assemble(st, sys.argv[4], "short", fd))
