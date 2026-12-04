"""Full episodes (4-6 min), one topic each: ABC A-Z, Colors, Counting stars, Shapes, Animals, Vehicles,
Fruits, Good habits, and story episodes (a story + a small learning corner + a moral).

Built for energy ("vibes"): hello song, every item taught with "say it with me", a dance break every
few items, a quiz game ("where is RED?") with a reveal and cheering, a fast chant of everything,
then the lesson and bye-bye. Every narrator line is made with the TTS voice while building, so the
timeline fits the voice exactly.
"""
import random

from . import cast, narrate, songs, writer
from .narrate import COUNT, L, NAMES

ABC_FULL = [("A", "apple", "red", "APPLE", "सेब", "سیب"), ("B", "ball", "blue", "BALL", "गेंद", "گیند"),
            ("C", "car", "red", "CAR", "गाड़ी", "گاڑی"), ("D", "duck", None, "DUCK", "बतख", "بطخ"),
            ("E", "elephant", None, "ELEPHANT", "हाथी", "ہاتھی"), ("F", "fish", None, "FISH", "मछली", "مچھلی"),
            ("G", "gift", "purple", "GIFT", "तोहफ़ा", "تحفہ"), ("H", "heart", "pink", "HEART", "दिल", "دل"),
            ("I", "ice_cream", None, "ICE CREAM", "आइसक्रीम", "آئس کریم"), ("J", "juice", "orange", "JUICE", "जूस", "جوس"),
            ("K", "kite", "red", "KITE", "पतंग", "پتنگ"), ("L", "lion", None, "LION", "शेर", "شیر"),
            ("M", "moon", None, "MOON", "चाँद", "چاند"), ("N", "nest", None, "NEST", "घोंसला", "گھونسلا"),
            ("O", "orange_fruit", None, "ORANGE", "संतरा", "سنگترہ"), ("P", "plane", "white", "PLANE", "हवाई जहाज़", "ہوائی جہاز"),
            ("Q", "crown", None, "QUEEN", "रानी", "ملکہ"), ("R", "rainbow", None, "RAINBOW", "इंद्रधनुष", "قوس قزح"),
            ("S", "star", "yellow", "STAR", "तारा", "تارا"), ("T", "train", "red", "TRAIN", "रेलगाड़ी", "ریل گاڑی"),
            ("U", "umbrella", "yellow", "UMBRELLA", "छाता", "چھتری"), ("V", "van", "teal", "VAN", "वैन", "وین"),
            ("W", "watermelon", None, "WATERMELON", "तरबूज़", "تربوز"), ("X", "xylophone", None, "XYLOPHONE", "ज़ाइलोफ़ोन", "زائلوفون"),
            ("Y", "yoyo", "purple", "YO-YO", "यो-यो", "یو یو"), ("Z", "zebra", None, "ZEBRA", "ज़ेबरा", "زیبرا")]

COLOR_EXAMPLES = {  # three things of each colour
    "red": [("apple", "red", "सेब", "سیب"), ("car", "red", "गाड़ी", "گاڑی"), ("heart", "red", "दिल", "دل")],
    "orange": [("orange_fruit", None, "संतरा", "سنگترہ"), ("ball", "orange", "गेंद", "گیند"), ("juice", "orange", "जूस", "جوس")],
    "yellow": [("star", "yellow", "तारा", "تارا"), ("banana", None, "केला", "کیلا"), ("umbrella", "yellow", "छाता", "چھتری")],
    "green": [("apple", "green", "सेब", "سیب"), ("frog", None, "मेंढक", "مینڈک"), ("balloon", "green", "गुब्बारा", "غبارہ")],
    "blue": [("ball", "blue", "गेंद", "گیند"), ("car", "blue", "गाड़ी", "گاڑی"), ("balloon", "blue", "गुब्बारा", "غبارہ")],
    "purple": [("butterfly", "purple", "तितली", "تتلی"), ("gift", "purple", "तोहफ़ा", "تحفہ"), ("yoyo", "purple", "यो-यो", "یو یو")],
    "pink": [("heart", "pink", "दिल", "دل"), ("flower", "pink", "फूल", "پھول"), ("balloon", "pink", "गुब्बारा", "غبارہ")],
    "brown": [("ball", "brown", "गेंद", "گیند"), ("nest", None, "घोंसला", "گھونسلا"), ("block", "brown", "ब्लॉक", "بلاک")],
}

QUIZ_HABIT = {"BRUSH TEETH": ("दाँत किससे साफ़ करते हैं?", "دانت کس سے صاف کرتے ہیں؟"),
              "WASH HANDS": ("हाथ किससे धोते हैं?", "ہاتھ کس سے دھوتے ہیں؟"),
              "EAT HEALTHY": ("सेहतमंद खाना कौन सा है?", "صحت مند کھانا کون سا ہے؟"),
              "TIDY UP": ("खिलौने कहाँ रखते हैं?", "کھلونے کہاں رکھتے ہیں؟"),
              "GO TO SLEEP": ("रात को कहाँ सोते हैं?", "رات کو کہاں سوتے ہیں؟")}

STORY_CORNER = {"balloons": "colors", "snow": "numbers", "fruits": "fruits", "bedtime": "numbers", "bath": "habits",
                "rain": "colors", "beach": "shapes", "birthday": "numbers", "cars": "vehicles", "butterflies": "colors",
                "abc": "phonics", "numbers": "numbers", "music": "animals", "bubbles": "numbers", "sharing": "fruits",
                "zoo": "animals", "kite": "colors", "icecream": "fruits", "train": "vehicles", "moon": "numbers", "farm": "animals",
                "tidy": "habits", "brushing": "habits", "boat": "numbers", "garden": "colors"}

FLOATING = writer.FLOATING + ("kite", "moon")
CHEERS = [("शाबाश!", "شاباش!"), ("वाह वाह!", "واہ واہ!"), ("बहुत अच्छे!", "بہت اچھے!"), ("कमाल है!", "کمال ہے!"), ("सही जवाब!", "صحیح جواب!")]
DANCE = [("वाह! अब थोड़ा नाचें! हाथ ऊपर, ताली बजाओ!", "واہ! اب تھوڑا ناچیں! ہاتھ اوپر، تالی بجاؤ!"),
         ("चलो, कूदो कूदो! घूमो घूमो!", "چلو، کودو کودو! گھومو گھومو!"),
         ("डांस पार्टी! सब मिलकर नाचो!", "ڈانس پارٹی! سب مل کر ناچو!"),
         ("ताली बजाओ, एक, दो, तीन!", "تالی بجاؤ، ایک، دو، تین!")]


# The Bubu chorus: our own lyrics (no rhyme or tune from anybody else), the same every episode so
# kids learn it and sing along. {t} = today's topic. Said on the beat over the Bubu theme tune.
CHORUS = [("आओ बच्चो, आओ आओ!", "آؤ بچو، آؤ آؤ!"),
          ("{t}, {t}, सीखें हम!", "{t}، {t}، سیکھیں ہم!"),
          ("{a}, {b}, ताली बजाओ!", "{ua}، {ub}، تالی بجاؤ!"),
          ("हाथ ऊपर, झूमो गाओ!", "ہاتھ اوپر، جھومو گاؤ!")]
THEME_SEED = 2024  # fixed melody = the channel's recognisable tune
YOUR_TURN = [("अब आप बोलो!", "اب آپ بولو!"), ("आपकी बारी!", "آپ کی باری!"), ("ज़ोर से बोलो!", "زور سے بولو!")]


class Builder:
    def __init__(self, voice, seed, bg="meadow"):
        self.v = voice
        self.r = random.Random(seed)
        self.bg = bg
        self.a, self.b = ("dudi", "damdam") if self.r.random() < 0.5 else ("damdam", "dudi")
        self._gag_i = self.r.randrange(len(self.GAGS))

    # every narrator line goes through here: returns the time the line ends
    def line(self, sc, t, hi, ur, en=""):
        wav, d = self.v.make(L(hi, ur, en))
        sc.setdefault("say", []).append([round(t, 2), "narrator", dict(L(hi, ur, en), wav=wav, dur=round(d, 2))])
        return t + d

    def fit(self, sc, end, pad=0.7):
        sc["duration"] = round(max(sc.get("duration", 3.0), end + pad), 2)
        busy = [(e[0] - 0.15, e[0] + e[2]["dur"] + 0.15) for e in sc.get("say", []) if e[1] == "narrator"]
        sc["say"] = [e for e in sc["say"] if e[1] == "narrator" or not any(x <= e[0] <= y for x, y in busy)]
        sc["_narrated"] = True
        return sc

    def chars(self, xa=0.3, xb=0.7, acts_a=None, acts_b=None, size=None):
        A = {"x": xa, "actions": acts_a or [[0, "idle"]]}
        B = {"x": xb, "facing": -1, "actions": acts_b or [[0, "idle"]]}
        if size:
            A["size"] = B["size"] = size
        return {self.a: A, self.b: B}

    # ------------------------------------------------------------ scenes
    def hello(self, topic_hi, topic_ur):
        A, B = NAMES[self.a], NAMES[self.b]
        sc = {"duration": 4, "background": self.bg, "camera": {"zoom": [1.25, 1.0], "focus": [0.5, 0.6]},
              "characters": self.chars(0.35, 0.65, [[0, "wave"], [2.5, "jump"], [3.4, "dance"]], [[0, "wave"], [2.7, "jump"], [3.6, "dance"]]),
              "effects": [[0.2, "confetti", 0.5, 0.3]], "sfx": [[0.1, "tada"]], "say": []}
        t = self.line(sc, 0.3, f"हेलो बच्चो! मैं हूँ {A[0]}, और ये हैं {B[0]}!", f"ہیلو بچو! میں ہوں {A[1]}، اور یہ ہیں {B[1]}!")
        t = self.line(sc, t + 0.3, f"आज हम सीखेंगे {topic_hi}! तैयार हो? चलो!", f"آج ہم سیکھیں گے {topic_ur}! تیار ہو؟ چلو!")
        sc["say"] += [[t + 0.1, self.a, "yay!"], [t + 0.4, self.b, "yaaay!"]]
        sc["effects"].append([t, "confetti", 0.5, 0.3])
        return self.fit(sc, t + 0.8)

    def chorus(self, topic_hi, topic_ur):
        """The sing-along chorus (same every episode)."""
        n = self.names()
        return self.song([(hi.format(t=topic_hi, **n), ur.format(t=topic_ur, **n)) for hi, ur in CHORUS])

    def names(self):
        A, B = NAMES[self.a], NAMES[self.b]
        return {"a": A[0], "b": B[0], "ua": A[1], "ub": B[1]}

    def song(self, lines, bg="party"):
        """Sing-along lines: one line per bar, music up, characters dancing, music notes flying."""
        beat = 60.0 / 124 * 4  # one bar of the party tune
        notes = [{"type": "music_note", "color": c, "x": [x, x + 0.05], "y": [0.6, 0.12], "size": 0.07, "start": st}
                 for c, x, st in (("pink", 0.2, 0.2), ("blue", 0.8, 0.8), ("orange", 0.3, 1.6), ("purple", 0.7, 2.4),
                                  ("green", 0.5, 3.2), ("pink", 0.25, 4.4), ("blue", 0.75, 5.4))]
        sc = {"duration": 8, "background": bg, "camera": {"zoom": [1.05, 1.15], "focus": [0.5, 0.6]},
              "characters": self.chars(0.35, 0.65, [[0, "dance"], [beat * 2, "clap"], [beat * 3, "jump"], [beat * 3.5, "dance"]],
                                       [[0, "dance"], [beat * 2, "clap"], [beat * 3.1, "jump"], [beat * 3.6, "dance"]]),
              "props": notes, "effects": [[0.1, "confetti", 0.5, 0.3]], "say": [], "sfx": [], "music_boost": True}
        t0 = 0.3
        for k, ln in enumerate(lines):
            n = self.names()
            hi, ur = ln[0].format(**n), ln[1].format(**n)
            start = max(t0 + k * beat, sc["say"][-1][0] + sc["say"][-1][2]["dur"] + 0.15 if sc["say"] else 0)
            self.line(sc, start, hi, ur)
            if k == 2:
                sc["sfx"] += [[start + 0.9, "clap"], [start + 1.2, "clap"]]
        end = sc["say"][-1][0] + sc["say"][-1][2]["dur"]
        sc["say"] += [[end + 0.2, self.a, "yay!"], [end + 0.5, self.b, "yaaay!"]]
        sc["effects"].append([end, "stars", 0.5, 0.35])
        return self.fit(sc, end + 0.9)

    def your_turn(self, sc, t, word):
        """Ask the child to say it, leave a real pause (Ms Rachel style), then praise."""
        hi, ur = self.r.choice(YOUR_TURN)
        t = self.line(sc, t + 0.3, hi, ur)
        gap = 2.0
        sc["sfx"] = sc.get("sfx", []) + [[t + 0.3, "twinkle", 0.4]]
        acts = sc["characters"][self.a].setdefault("actions", [[0, "idle"]])
        acts += [[t, "nod"], [t + gap, "clap"]]
        sc["characters"][self.a]["actions"] = sorted(acts, key=lambda a: a[0])
        ch = self.r.choice(CHEERS)
        return self.line(sc, t + gap, f"{word}! {ch[0]}", f"{word}! {ch[1]}")

    # ------------------------------------------------------------ funny moments (slapstick kids love)
    GAGS = ["banana", "bonk", "sneeze", "hiccup", "peekaboo", "copycat", "bubble"]

    def gag(self, kind=None):
        """A 4-6 s silly moment: something funny happens, the narrator laughs, both friends giggle."""
        kind = kind or self.GAGS[self._gag_i % len(self.GAGS)]
        self._gag_i += 1
        A, B = NAMES[self.a], NAMES[self.b]
        sc = {"duration": 5, "background": self.bg, "say": [], "sfx": [], "effects": [], "props": [], "transition": "none",
              "characters": self.chars(0.35, 0.65)}
        ca, cb = sc["characters"][self.a], sc["characters"][self.b]
        if kind == "banana":
            sc["props"] = [{"type": "banana", "x": 0.47, "size": 0.13, "start": 0, "end": 1.6}]
            ca.update(x=[[0, 0.15], [1.2, 0.45], [2.0, 0.42]], actions=[[0, "walk"], [1.2, "roll"], [2.2, "surprised"], [3.0, "laugh"]])
            cb["actions"] = [[0, "idle"], [1.4, "laugh"]]
            sc["sfx"] += [[1.2, "slide"], [1.7, "boing"]]; sc["effects"].append([1.7, "stars", 0.45, 0.45])
            sc["say"] += [[1.3, self.a, "wooo!"], [1.9, self.b, "hahaha!"]]
            t = self.line(sc, 2.2, f"अरे अरे! केले पे फिसल गए {A[0]}! हाहाहा!", f"ارے ارے! کیلے پہ پھسل گئے {A[1]}! ہاہاہا!")
            t = self.line(sc, t + 0.2, "ध्यान से चलो!", "دھیان سے چلو!")
        elif kind == "bonk":
            sc["props"] = [{"type": "ball", "color": "red", "x": [[0, 0.35], [1.0, 0.35], [2.4, 0.9]], "y": [[0, -0.1], [1.0, 0.42], [1.4, 0.25], [2.4, 0.8]],
                            "size": 0.1, "start": 0}]
            ca["actions"] = [[0, "idle"], [1.0, "surprised"], [1.5, "spin"], [2.6, "laugh"]]
            cb["actions"] = [[0, "idle"], [1.3, "laugh"]]
            sc["sfx"] += [[1.0, "boing"], [2.0, "drop"]]; sc["effects"].append([1.05, "stars", 0.35, 0.4])
            sc["say"] += [[1.1, self.a, "oof!"], [1.6, self.b, "hihihi!"]]
            t = self.line(sc, 2.0, f"टन्न! गेंद गिरी {A[0]} के सिर पे! हाहाहा!", f"ٹن! گیند گری {A[1]} کے سر پہ! ہاہاہا!")
        elif kind == "sneeze":
            ca["actions"] = [[0, "idle"], [0.4, "surprised"], [2.0, "jump"], [2.8, "laugh"]]
            cb.update(x=[[0, 0.65], [2.0, 0.65], [2.6, 0.85]], actions=[[0, "idle"], [2.0, "roll"], [3.0, "laugh"]])
            sc["say"] += [[0.4, self.a, "aaah..."], [1.2, self.a, "aaaah..."], [2.0, self.a, "choo!"]]
            sc["sfx"] += [[2.0, "pop"], [2.05, "whoosh"]]; sc["effects"] += [[2.0, "confetti", 0.45, 0.45]]
            t = self.line(sc, 2.7, f"आ... आ... आछू! {B[0]} तो उड़ गए! हाहाहा!", f"آ... آ... آچھو! {B[1]} تو اڑ گئے! ہاہاہا!")
        elif kind == "hiccup":
            ca["actions"] = [[0, "idle"], [0.5, "hop"], [1.0, "idle"], [1.4, "hop"], [1.9, "idle"], [2.3, "hop"], [3.2, "laugh"]]
            cb["actions"] = [[0, "idle"], [1.5, "laugh"]]
            for k, tt in enumerate((0.5, 1.4, 2.3)):
                sc["say"].append([tt, self.a, "hic!"]); sc["sfx"].append([tt, "boing", 0.5])
            t = self.line(sc, 2.9, f"हिच! हिच! {A[0]} को हिचकी आ गई! हाहाहा!", f"ہچ! ہچ! {A[1]} کو ہچکی آ گئی! ہاہاہا!")
        elif kind == "peekaboo":
            ca.update(x=[[0, 0.35], [0.8, -0.25], [2.6, -0.25], [3.0, 0.4]], actions=[[0, "hop"], [3.0, "jump"], [3.6, "laugh"]])
            cb["actions"] = [[0, "idle"], [1.0, "surprised"], [3.0, "surprised"], [3.5, "laugh"]]
            cb["look"] = [-1, 0]
            t = self.line(sc, 1.0, f"अरे! {A[0]} कहाँ गए? ढूँढो ढूँढो!", f"ارے! {A[1]} کہاں گئے؟ ڈھونڈو ڈھونڈو!")
            sc["say"].append([3.0, self.a, "boo!"]); sc["sfx"] += [[3.0, "tada"]]; sc["effects"].append([3.0, "confetti", 0.4, 0.35])
            t = self.line(sc, max(t, 3.4), "झा! हाहाहा!", "جھا! ہاہاہا!")
        elif kind == "copycat":
            ca["actions"] = [[0, "jump"], [1.2, "idle"], [2.4, "clap"], [3.4, "laugh"]]
            cb["actions"] = [[0, "idle"], [1.2, "spin"], [2.2, "roll"], [3.2, "laugh"]]
            t = self.line(sc, 0.2, f"{A[0]} कूदे, अब {B[0]} भी कूदो!", f"{A[1]} کودے، اب {B[1]} بھی کودو!")
            t = self.line(sc, max(t + 0.2, 2.4), f"अरे! {B[0]} तो लुढ़क गए! हाहाहा!", f"ارے! {B[1]} تو لڑھک گئے! ہاہاہا!")
            sc["sfx"] += [[1.2, "whoosh"], [2.2, "slide"]]
        else:  # bubble on the nose
            sc["props"] = [{"type": "bubble", "x": [[0, 0.8], [1.6, 0.37]], "y": [[0, 0.3], [1.6, 0.5]], "size": 0.08, "start": 0.2, "pop_at": 1.7}]
            ca["actions"] = [[0, "idle"], [1.7, "surprised"], [2.4, "laugh"]]
            cb["actions"] = [[0, "clap"], [1.8, "laugh"]]
            sc["say"] += [[1.8, self.a, "oooh!"]]
            t = self.line(sc, 2.2, f"पॉप! बुलबुला {A[0]} की नाक पे फूटा! हाहाहा!", f"پاپ! بلبلہ {A[1]} کی ناک پہ پھوٹا! ہاہاہا!")
        sc["say"] += [[t + 0.15, self.b, "hahaha!"], [t + 0.5, self.a, "hihihi!"]]
        return self.fit(sc, t + 1.0)

    def dance_break(self):
        hi, ur = self.r.choice(DANCE)
        notes = [{"type": "music_note", "color": c, "x": [x, x + 0.04], "y": [0.55, 0.15], "size": 0.07, "start": st}
                 for c, x, st in (("purple", 0.25, 0.3), ("pink", 0.75, 1.0), ("blue", 0.45, 1.8), ("orange", 0.6, 2.6), ("green", 0.35, 3.4))]
        sc = {"duration": 6, "background": "party", "camera": {"zoom": [1.0, 1.12], "focus": [0.5, 0.6]},
              "characters": self.chars(0.35, 0.65, [[0, "dance"], [2.0, "spin"], [2.8, "jump"], [3.6, "dance"]],
                                       [[0, "dance"], [2.2, "spin"], [3.0, "jump"], [3.8, "dance"]]),
              "props": notes, "effects": [[0.2, "confetti", 0.5, 0.3], [2.8, "stars", 0.5, 0.35]],
              "say": [], "sfx": [[2.8, "boing"], [3.0, "boing"]], "music_boost": True}
        t = self.line(sc, 0.3, hi, ur)
        sc["say"] += [[t + 0.3, self.a, "lalala la la!"], [t + 1.4, self.b, "dam dam dam!"], [t + 2.4, self.a, "yay!"]]
        return self.fit(sc, t + 3.0)

    def teach(self, teacher, Lcat, cat, it, i):
        """One item: the existing learning scene + narrator + 'say it with me'."""
        sc = teacher.item_scene(Lcat, it, i, self.a, self.b, False)
        sc["say"] = [e for e in sc["say"] if e[1] != "narrator"]
        lines = narrate.learning_lines(dict(sc, _beat="item", _item=it), cat)
        t0, ln = lines[0]
        t = self.line(sc, t0, ln["hi"], ln["ur"], ln.get("en", ""))
        en = it.get("en_say") or it["say"].rstrip("!").split(". ")[-1]
        if cat == "habits":
            t = self.line(sc, t + 0.4, "बोलो मेरे साथ!", "بولو میرے ساتھ!")
            t = self.line(sc, t + 0.2, en + "!", en + "!")
        elif "count" not in it:
            t = self.line(sc, t + 0.4, f"बोलो मेरे साथ... {en}!", f"بولو میرے ساتھ... {en}!")
            if i % 2 == 0:  # every other item: the child's turn, with a pause to answer
                t = self.your_turn(sc, t, it.get("letter") or en)
        sc["say"].append([t + 0.2, self.a, self.r.choice(["yay!", "wooo!", "hihihi"])])
        sc["effects"] = sc.get("effects", []) + [[t, "sparkles", 0.5, 0.45]]
        sc["sfx"] = sc.get("sfx", []) + [[t + 0.05, "ding", 0.7]]
        sc["transition"] = "none" if i % 4 else "iris"
        return self.fit(sc, t + 0.6)

    def examples(self, color, word_hi, word_ur):
        ex = COLOR_EXAMPLES.get(color, [])
        props, sc = [], {"duration": 5, "background": self.bg, "say": [], "effects": [], "sfx": [], "transition": "none",
                         "characters": self.chars(0.1, 0.9, [[0, "clap"]], [[0, "hop"]], size=0.6)}
        t = 0.3
        for k, (kind, c, hi, ur) in enumerate(ex):
            x = [0.3, 0.5, 0.7][k]
            p = {"type": kind, "color": c, "x": x, "size": 0.15, "start": t}
            if kind in FLOATING:
                p["y"] = 0.5; p["motion"] = "float"; p["size"] = 0.12
            props.append(p)
            sc["sfx"].append([t, "pop", 0.8]); sc["effects"].append([t, "sparkles", x, 0.55])
            t = self.line(sc, t + 0.1, f"{word_hi} {hi}!", f"{word_ur} {ur}!") + 0.25
        sc["props"] = props
        sc["text"] = [{"value": color.upper(), "start": 0.2, "end": t + 1, "color": color, "y": 0.17, "size": 0.14}]
        return self.fit(sc, t + 0.4)

    def game_intro(self):
        sc = {"duration": 4, "background": self.bg, "say": [], "camera": {"zoom": [1.15, 1.0], "focus": [0.5, 0.6]},
              "characters": self.chars(0.38, 0.62, [[0, "surprised"], [1.5, "hop"]], [[0, "hop"]]),
              "text": [{"value": "QUIZ TIME!", "start": 0.3, "end": 6, "color": "#FF4D4D", "y": 0.2, "size": 0.13}],
              "effects": [[0.3, "stars", 0.5, 0.3]], "sfx": [[0.2, "twinkle"]]}
        t = self.line(sc, 0.4, "अब खेलते हैं एक मज़ेदार खेल! ध्यान से देखो!", "اب کھیلتے ہیں ایک مزے دار کھیل! دھیان سے دیکھو!")
        return self.fit(sc, t + 0.5)

    def quiz(self, cat, target, pool, i):
        """3 options, a question, 'think' pause, then the answer pops and everybody cheers."""
        others = [p for p in pool if p is not target and (p["kind"], p.get("color")) != (target["kind"], target.get("color"))]
        self.r.shuffle(others)
        opts = [target] + others[:2]
        self.r.shuffle(opts)
        sc = {"duration": 8, "background": self.bg, "say": [], "effects": [], "sfx": [], "transition": "iris" if i == 0 else "none",
              "characters": self.chars(0.09, 0.91, [[0, "idle"]], [[0, "idle"]], size=0.55)}
        # question
        if cat == "numbers":
            n = target["count"]
            q = ("बताओ, कितने हैं?", "بتاؤ، کتنے ہیں؟")
        elif cat == "habits":
            q = QUIZ_HABIT.get(target["word"], ("कौन सा है?", "کون سا ہے؟"))
        elif cat in ("animals", "vehicles") and target.get("sound"):
            q = ("ये आवाज़ किसकी है?", "یہ آواز کس کی ہے؟")
        elif "letter" in target:
            q = (f"बताओ, {target['letter']} for {target['en_say']} कहाँ है?", f"بتاؤ، {target['letter']} for {target['en_say']} کہاں ہے؟")
        else:
            q = (f"बताओ, {target['hi']} कौन सा है?", f"بتاؤ، {target['ur']} کون سا ہے؟")
        props = []
        if cat == "numbers":
            n = target["count"]
            for k in range(n):
                x = 0.5 + (k - (n - 1) / 2) * 0.12
                p = {"type": target["kind"], "color": target["color"], "x": x, "size": 0.12, "start": 0.2 + k * 0.15}
                if target["kind"] in FLOATING:
                    p["y"] = 0.45; p["motion"] = "float"
                props.append(p)
        else:
            for k, o in enumerate(opts):
                x = [0.3, 0.5, 0.7][k]
                p = {"type": o["kind"], "color": o.get("color"), "x": x, "size": 0.2, "start": 0.2 + k * 0.2}
                if o["kind"] in FLOATING:
                    p["y"] = 0.5; p["motion"] = "float"; p["size"] = 0.15
                if "letter" in o:
                    p = {"type": "block", "color": ["red", "blue", "green", "orange", "purple"][k], "label": o["letter"], "x": x, "size": 0.2, "start": 0.2 + k * 0.2}
                props.append(p)
                sc["sfx"].append([0.2 + k * 0.2, "pop", 0.6])
        sc["props"] = props
        t = 0.6
        if cat in ("animals", "vehicles") and target.get("sound"):
            sc["sfx"].append([0.6, target["sound"], 1.0]); t = 2.2
        t = self.line(sc, t, *q)
        think = t + 0.2
        t = self.line(sc, think, "सोचो सोचो... उंगली से बताओ!", "سوچو سوچو... انگلی سے بتاؤ!") + 2.2  # time to point
        sc["sfx"] += [[think + 0.6, "twinkle", 0.6]]
        reveal = t
        # reveal: wrong options vanish, the right one sparkles
        if cat != "numbers":
            for p, o in zip(props, opts):
                if o is not target:
                    p["end"] = reveal
                else:
                    sc["effects"].append([reveal, "sparkles", p["x"], 0.5]); sc["effects"].append([reveal + 0.2, "stars", p["x"], 0.35])
        else:
            sc["effects"].append([reveal, "stars", 0.5, 0.35])
        sc["text"] = [{"value": "?", "start": 0.3, "end": reveal, "color": "purple", "y": 0.18, "size": 0.18}]
        sc["sfx"].append([reveal, "tada", 0.9])
        ch = self.r.choice(CHEERS)
        if cat == "numbers":
            c = COUNT[target["count"] - 1]
            ans = (f"{c[0]}! {target['count']}! {ch[0]}", f"{c[1]}! {target['count']}! {ch[1]}")
            sc["text"].append({"value": str(target["count"]), "start": reveal, "end": reveal + 6, "color": "orange", "y": 0.18, "size": 0.2})
        elif "letter" in target:
            ans = (f"हाँ! {target['letter']} for {target['en_say']}! {ch[0]}", f"ہاں! {target['letter']} for {target['en_say']}! {ch[1]}")
        else:
            ans = (f"हाँ! {target['hi']}! {ch[0]}", f"ہاں! {target['ur']}! {ch[1]}")
            sc["text"].append({"value": target["word"], "start": reveal, "end": reveal + 6, "color": target.get("color") or "orange", "y": 0.18, "size": 0.13})
        t = self.line(sc, reveal + 0.1, *ans)
        sc["characters"][self.a]["actions"] = [[0, "idle"], [think, "nod"], [reveal, "jump"], [reveal + 0.9, "clap"]]
        sc["characters"][self.b]["actions"] = [[0, "idle"], [think, "shake"], [reveal + 0.1, "jump"], [reveal + 1.0, "dance"]]
        sc["say"] += [[t + 0.1, self.b, "yay!"]]
        return self.fit(sc, t + 0.6)

    def chant(self, items, cat):
        """Fast run through everything: one short scene per item, a beat each."""
        out = []
        first = {"duration": 3, "background": "party", "say": [], "characters": self.chars(0.38, 0.62, [[0, "dance"]], [[0, "dance"]]),
                 "effects": [[0.2, "confetti", 0.5, 0.3]]}
        t = self.line(first, 0.3, "अब सब एक साथ, जल्दी जल्दी!", "اب سب ایک ساتھ، جلدی جلدی!")
        out.append(self.fit(first, t + 0.2))
        for k, it in enumerate(items):
            sc = {"duration": 1.2, "background": "party", "say": [], "transition": "none",
                  "characters": self.chars(0.15, 0.85, [[0, "dance"]], [[0, "dance"]], size=0.6), "sfx": [[0.05, "pop", 0.6]]}
            if "count" in it:
                word, txt = COUNT[it["count"] - 1][0], str(it["count"])
                p = {"type": it["kind"], "color": it["color"], "x": 0.5, "size": 0.18, "pop_in": True}
            else:
                word = (it["letter"] if "letter" in it else it["en_say"]) + "!"
                txt = it["letter"] if "letter" in it else it["word"]
                p = {"type": it["kind"], "color": it.get("color"), "x": 0.5, "size": 0.2}
            if p["type"] in FLOATING:
                p["y"] = 0.5; p["motion"] = "float"
            sc["props"] = [p]
            sc["text"] = [{"value": txt, "start": 0.0, "end": 2.0, "color": it.get("color") or "orange", "y": 0.17, "size": 0.15}]
            wav, d = self.v.make(L(word if "count" in it else word, COUNT[it["count"] - 1][1] if "count" in it else word, ""))
            sc["say"].append([0.05, "narrator", dict(L(word, COUNT[it["count"] - 1][1] if "count" in it else word, ""), wav=wav, dur=round(d, 2))])
            out.append(self.fit(sc, 0.05 + d, pad=0.25))
        return out

    def lesson_and_bye(self, teacher, Lcat, items, cat, lesson):
        out = []
        rc = teacher.recap(Lcat, items[:6], self.a, self.b)
        rc["say"] = [e for e in rc["say"] if e[1] != "narrator"]
        t = self.line(rc, 0.3, "शाबाश बच्चो! आज आपने बहुत अच्छा सीखा!", "شاباش بچو! آج آپ نے بہت اچھا سیکھا!")
        t = self.line(rc, t + 0.3, "याद रखना: " + lesson[0], "یاد رکھنا: " + lesson[1])
        out.append(self.fit(rc, t + 0.5))
        bye = {"duration": 4, "background": self.bg, "say": [], "characters": self.chars(0.38, 0.62, [[0, "wave"]], [[0, "wave"]]),
               "effects": [[0.3, "hearts", 0.5, 0.5]], "sfx": [[0.2, "kiss"]]}
        t = self.line(bye, 0.3, "बाय बाय बच्चो! कल फिर मिलेंगे, नई कहानी के साथ!", "بائے بائے بچو! کل پھر ملیں گے، نئی کہانی کے ساتھ!")
        t = self.line(bye, t + 0.2, "सब्सक्राइब करना मत भूलना!", "سبسکرائب کرنا مت بھولنا!")
        out.append(self.fit(bye, t + 0.6))
        return out


# ------------------------------------------------------------------ items
def items_for(cat, r):
    if cat == "phonics":
        return [dict(kind=k, color=c, letter=Lt, word=f"{Lt} is for {w.title()}", say=f"{Lt}. {w.title()}!", en_say=w.title(), hi=hi, ur=ur)
                for Lt, k, c, w, hi, ur in ABC_FULL]
    its = writer.learn_items(cat, r)
    for it in its:
        it.setdefault("en_say", it["say"].rstrip("!").split(". ")[-1])
        key = it.get("word", "")
        if cat == "colors":
            key = it["word"]
        t = narrate.WORDS.get(key) or narrate.WORDS.get(it.get("word", "").split(" ")[-1])
        if t:
            it["hi"], it["ur"] = t
        elif cat == "habits":
            it["hi"], it["ur"] = narrate.HABITS[it["word"]]
        else:
            it["hi"] = it["ur"] = it["en_say"]
    if cat == "animals":  # all 10, not 8
        import audio
        have = {i["kind"] for i in its}
        for k in ["cow", "dog", "cat", "duck", "pig", "lion", "elephant", "frog", "bird", "chick"]:
            if k not in have:
                t = narrate.WORDS[k.upper()]
                its.append(dict(kind=k, color=None, word=k.upper(), say=f"{k.title()}!", en_say=k.title(),
                                sound=audio.CREATURE_SOUNDS.get(k), hi=t[0], ur=t[1]))
    return its


def learning_episode(cat, voice, seed, min_s=240, max_s=360, friends=None):
    if friends:
        cast.use(friends)
    Lcat = writer.LEARN[cat]
    teacher = writer.Teacher(seed)
    B = Builder(voice, seed, Lcat["bg"])
    teacher.r = B.r
    its = items_for(cat, B.r)
    nm = narrate.LEARN_NAME[cat]
    scenes = [B.hello(*nm), B.chorus(*nm)]
    every = 5 if len(its) > 12 else 4
    half = len(its) // 2
    for i, it in enumerate(its):
        scenes.append(B.teach(teacher, Lcat, cat, it, i))
        if cat == "colors":
            scenes.append(B.examples(it["color"], it["hi"], it["ur"]))
        if i == 1:
            scenes.append(B.gag())  # an early laugh keeps kids watching
        elif i + 1 == half:
            scenes.append(B.song(songs.LEARN_SONGS[cat]))  # the topic's own song in the middle
        elif (i + 1) % every == 0 and i + 1 < len(its):
            scenes.append(B.gag() if (i + 1) // every % 2 else B.dance_break())  # funny moment / dance, in turns
    scenes.append(B.dance_break())
    scenes.append(B.game_intro())
    total = lambda: sum(s["duration"] for s in scenes)
    chant_len = len(its) * 1.3 + 4
    tail = 22
    pool = [it for it in its if cat != "numbers" or it["count"] <= 6]
    order = pool[:]
    B.r.shuffle(order)
    q = 0
    while q < 3 or (total() + chant_len + tail < min_s and q < 14):
        scenes.append(B.quiz(cat, order[q % len(order)], pool, q))
        q += 1
        if q % 4 == 0:
            scenes.append(B.gag())
    if total() + chant_len + tail < max_s:
        scenes += B.chant(its, cat)
    scenes.append(B.chorus(*nm))  # and once more before bye-bye
    scenes += B.lesson_and_bye(teacher, Lcat, its, cat, narrate.LEARN_LESSON[cat])
    out = {"title": "", "music": "party" if cat in ("phonics", "numbers", "colors") else Lcat["music"], "seed": seed,
            "music_seed": THEME_SEED, "scenes": scenes, "topic": cat, "format": "learning", "episode": True, "narrated": True}
    return cast.apply(out, friends) if friends else out


def story_episode(topic, voice, seed, min_s=240, max_s=360, friends=None):
    """Story acts + a learning corner tied to the topic + finale with the moral."""
    if friends:
        cast.use(friends)
    T = writer.TOPICS[topic]
    w = writer.Writer(seed)
    story = w.main_story(topic, "")
    narrate.apply(story, topic, voice)
    B = Builder(voice, seed, T["bg"])
    a, b = story["scenes"][0].get("_who", ["dudi"])[0], None
    B.a = a; B.b = "damdam" if a == "dudi" else "dudi"
    hi, ur, _ = narrate.names(topic)
    hello = B.hello(hi, ur)
    nm_c = narrate.LEARN_NAME[STORY_CORNER.get(topic, "colors")]
    sc = story["scenes"]
    cut = max(len(sc) - 3, 1)  # before the last parade + dance + celebrate
    cat = STORY_CORNER.get(topic, "colors")
    Lcat = writer.LEARN[cat]
    teacher = writer.Teacher(seed + 5)
    teacher.r = B.r
    its = items_for(cat, B.r)
    if cat == "numbers":
        its = its[:5]
    elif cat == "phonics":
        its = its[:6]
    else:
        its = its[:5]
    nm = narrate.LEARN_NAME[cat]
    corner_intro = {"duration": 4, "background": T["bg"], "say": [], "characters": B.chars(0.38, 0.62, [[0, "hop"]], [[0, "clap"]]),
                    "effects": [[0.3, "sparkles", 0.5, 0.4]], "sfx": [[0.2, "twinkle"]]}
    t = B.line(corner_intro, 0.3, f"अरे वाह! चलो {B.r.choice(['साथ में', 'मिलकर'])} सीखते हैं {nm[0]}!", f"ارے واہ! چلو مل کر سیکھتے ہیں {nm[1]}!")
    corner = [B.fit(corner_intro, t + 0.4)]
    for i, it in enumerate(its):
        corner.append(B.teach(teacher, Lcat, cat, it, i + 1))
        if i == 1:
            corner.append(B.gag())
    corner.append(B.dance_break())
    corner.append(B.game_intro())
    scenes = [hello] + sc[:cut] + corner
    total = lambda: sum(s["duration"] for s in scenes) + sum(s["duration"] for s in sc[cut:]) + 12
    pool = [it for it in its if cat != "numbers" or it["count"] <= 5]
    q = 0
    while q < 3 or (total() < min_s and q < 10):
        scenes.append(B.quiz(cat, pool[q % len(pool)], pool, q))
        q += 1
    scenes.append(B.gag())
    scenes.append(B.song(songs.STORY_SONGS[topic], T["bg"]) if topic in songs.STORY_SONGS else B.chorus(*nm_c))
    scenes += sc[cut:]
    scenes += B.lesson_and_bye(teacher, Lcat, its, cat, narrate.MORAL.get(topic, ("", "")))[1:]  # bye only (moral is in celebrate)
    out = {"title": "", "music": T["music"], "seed": seed, "music_seed": THEME_SEED, "scenes": scenes, "topic": topic,
           "episode": True, "narrated": True}
    return cast.apply(out, friends) if friends else out


def _merge_auto_topics():  # which learning corner each trend engine story gets
    from . import autodata
    for _k, _A in autodata.topics().items():
        STORY_CORNER.setdefault(_k, _A.get("corner", "colors"))


_merge_auto_topics()
