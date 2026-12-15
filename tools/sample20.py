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
    def walk(sc, **x):
        for n, kf in x.items():
            sc["characters"][n]["x"] = kf

    def act(sc, **a):  # exactly these actions, nothing guessed from the words
        for n, l in a.items():
            sc["characters"][n]["actions"] = l
    sc = s.add([N("मुन्ना और मामा बाग़ में आए, और सबको सलाम किया!", "منا اور ماما باغ میں آئے، اور سب کو سلام کیا!", who="munna", act="wave")], bg="garden", trans="none", shot="two", pad=0.8)
    walk(sc, munna=[[0, 0.1], [1.9, 0.36]], mama=[[0, 0.92], [1.9, 0.64]])
    act(sc, munna=[[0, "walk"], [1.9, "wave"]], mama=[[0, "walk"], [2.0, "wave"]])
    sc = s.add([N("मामा ने लगाई एक ऊँची छलाँग! मुन्ना ने तालियाँ बजाईं!", "ماما نے لگائی ایک اونچی چھلانگ! منا نے تالیاں بجائیں!", who="mama", act="jump")], bg="park", shot="two", pad=0.7,
               props=[s.P("ball", 0.5, size=0.09, color="red", motion="bounce")], sfx=[[0.5, "boing"]])
    walk(sc, munna=0.34, mama=0.66)
    act(sc, mama=[[0, "idle"], [0.5, "jump"], [1.95, "jump"], [3.3, "laugh"]], munna=[[0, "idle"], [0.4, "surprised"], [1.5, "clap"]])
    sc = s.add([N("फिर दोनों ने मिल के किया मज़ेदार डांस!", "پھر دونوں نے مل کے کیا مزے دار ڈانس!", who="munna", act="dance")], bg="party", shot="two", pad=1.0,
               props=[s.P("cake", 0.5, size=0.1)], fx=[[0.2, "confetti", 0.5, 0.3]], sfx=[[0.1, "tada"]])
    walk(sc, munna=0.34, mama=0.66)
    act(sc, munna=[[0, "dance"]], mama=[[0.25, "dance"]])
    sc = s.add([N("अरे! मुन्ना का ग़ुब्बारा उड़ गया... वो उदास हो गई।", "ارے! منا کا غبارہ اڑ گیا... وہ اداس ہو گئی۔", who="munna", act="sad")], bg="meadow", shot="two", pad=0.5,
               props=[s.P("balloon", [[0, 0.46], [3.0, 0.6]], y=[[0, 0.55], [3.0, -0.2]], size=0.08, color="yellow")])
    walk(sc, munna=0.34, mama=0.72)
    act(sc, munna=[[0, "surprised"], [1.5, "sad"]], mama=[[0, "idle"], [0.5, "surprised"], [2.2, "idle"]])
    sc = s.add([N("मामा पास आया और बोला, मैं हूँ ना! और मुन्ना हँस पड़ी!", "ماما پاس آیا اور بولا، میں ہوں نا! اور منا ہنس پڑی!", who="mama", act="walk")], bg="meadow", trans="none", shot="two", pad=1.2,
               fx=[[2.6, "hearts", 0.5, 0.4]], sfx=[[2.6, "kiss"]])
    walk(sc, munna=0.36, mama=[[0, 0.72], [1.4, 0.6]])
    act(sc, mama=[[0, "walk"], [1.5, "idle"], [3.2, "clap"]], munna=[[0, "sad"], [2.4, "laugh"], [4.0, "wave"]])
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
