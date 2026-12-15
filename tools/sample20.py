"""A 20-second sample that shows the studio's look in one go (for the owner to watch; never posted).
python tools/sample20.py plan out/sample        writes story.json + plan.json (voices: Edge; --stub for tests)
python tools/sample20.py join out/sample frames out/sample.mp4"""
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [ROOT, os.path.join(ROOT, "studio"), os.path.join(ROOT, "tests")]
from bot import munna, narrate  # noqa: E402


def build(voice):
    s = munna.Story(voice, 515, "short", "ball", "dog")
    s.key, s.category = "sample", "friendship"
    s.title = dict(roman="Dosti Ka Bagh", hi="दोस्ती का बाग़", ur="دوستی کا باغ", thumb="NAYA LOOK!")
    s.moral = ("सच्ची दोस्ती सबसे प्यारा तोहफ़ा है!", "سچی دوستی سب سے پیارا تحفہ ہے!")
    N = munna.N
    s.add([N("देखो! मुन्ना और मामा का रंग बिरंगा बाग़!", "دیکھو! منا اور ماما کا رنگ برنگا باغ!", who="munna", act="wave")], bg="garden", trans="none",
          shot="two", acts={"mama": [[0.3, "wave"]], "munna": [[0.2, "wave"]]}, fx=[[0.2, "sparkles", 0.5, 0.3]], sfx=[[0.1, "twinkle"]],
          text=[{"value": s.title["thumb"], "start": 0.1, "end": 2.6, "color": "#FF4D8B", "y": 0.16, "size": 0.12}])
    s.add([N("मामा गेंद के साथ ख़ुशी से उछल पड़ा!", "ماما گیند کے ساتھ خوشی سے اچھل پڑا!", who="mama", act="jump"), ("dog", "woof woof!")], bg="park", shot="two",
          props=[s.P("ball", 0.5, size=0.1, color="red", motion="bounce"), s.P("dog", 0.4, size=0.09, baby=True)], sfx=[[0.4, "boing"]])
    s.add([N("फिर आया केक, ग़ुब्बारा, और एक तोहफ़ा! वाह!", "پھر آیا کیک، غبارہ، اور ایک تحفہ! واہ!", who="munna", act="dance")], bg="party", shot="wide",
          props=[s.P("cake", 0.42, size=0.11), s.P("gift", 0.58, size=0.1, color="blue"), s.P("balloon", 0.5, y=0.6, size=0.09, color="yellow", motion="float")],
          acts={"mama": [[0.5, "clap"]], "munna": [[0.3, "dance"]]}, fx=[[0.3, "confetti", 0.5, 0.3]], sfx=[[0.1, "tada"]])
    s.add([N("मुन्ना हँस कर बोली, मामा, तुम मेरे सबसे अच्छे दोस्त हो!", "منا ہنس کر بولی، ماما، تم میرے سب سے اچھے دوست ہو!", who="munna", act="laugh")], bg="meadow", shot="single")
    s.scenes[-1]["shot_subj"] = "munna"
    s.add([N(*s.moral, who="mama", act="wave")], bg="meadow", trans="none", shot="two", acts={"munna": [[0.4, "clap"]], "mama": [[0.3, "wave"]]},
          fx=[[0.3, "hearts", 0.5, 0.4]], sfx=[[0.3, "kiss"]], pad=1.3)
    st = s.done()
    st["intro"] = st["outro"] = False
    st["brand"] = "Bubu Toons"
    return st


if __name__ == "__main__":
    mode, out = sys.argv[1], sys.argv[2]
    if mode == "plan":
        os.makedirs(out, exist_ok=True)
        if "--stub" in sys.argv:
            import run_regressions as RR
            voice = RR.StubVoice()
        else:
            cfg = json.load(open(os.path.join(ROOT, "config.json")))["narration"]
            voice = narrate.Voice(cfg, os.path.join(out, "tts"))
        st = build(voice)
        if getattr(voice, "fallbacks", 0):
            raise SystemExit("the real voice was not reachable")
        p = os.path.join(out, "story.json")
        json.dump(st, open(p, "w"), ensure_ascii=False)
        json.dump({"videos": [["sample", "long", p]]}, open(os.path.join(out, "plan.json"), "w"))
        print("seconds:", round(sum(sc["duration"] for sc in st["scenes"]), 1))
    else:
        import render3d
        st = json.load(open(os.path.join(out, "story.json")))
        fd = os.path.join(sys.argv[3], "sample")
        miss = render3d.missing_frames(fd, render3d.n_frames(st, "long"))
        if miss:
            render3d.render_frames(st, "long", fd, frames=miss)
        print("seconds:", render3d.assemble(st, sys.argv[4], "long", fd))
