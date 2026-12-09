"""Munna & Mama story engine (Dec 2026): the only two characters of Bubu Toons.

Munna (girl, 6-7, very fair, long dark-brown hair, pink bow, pink floral dress) and Mama (boy, 9, her best friend,
fair, blue hoodie and jeans, the same height). Official look: docs/cast/reference_official.png; 3D models:
studio/cast3d. Every story: a hook in the first seconds, a situation, the two of them together, a little adventure,
a happy ending and, where it fits, a lesson said by one of them.

Stories are written by hand as beats with Hindi + Urdu lines (the voice reads the Hindi line, subtitles show both).
The places, colours and small choices inside a story change with the seed, and data/munna_history.json keeps every
story made, so the same story is not repeated within REPEAT_DAYS. Fully offline, no AI service.
"""
import datetime as dt
import json
import os
import random

from . import saga
from .narrate import L

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HISTORY = os.path.join(ROOT, "data", "munna_history.json")
REPEAT_DAYS = 14

# cast3d: the 3D models (studio/cast3d). The other keys draw them in the 2D engine if 3D ever fails, in the same colours.
CAST = {"munna": {"cast3d": "munna", "kid": 1, "skin": "#FBDCCB", "hair": "long", "hair_color": "#3A2216", "shirt": "#F25C9B",
                  "dress": True, "pants": "#F77FB0", "shoes": "#FF8FC0", "acc": "bow", "acc_color": "#FF6FAE", "eyes": "big"},
        "mama": {"cast3d": "mama", "kid": 1, "skin": "#EDC09E", "hair": "short", "hair_color": "#2E1C12", "shirt": "#1F4FC8",
                 "pants": "#2F4B7C", "shoes": "#2457D6", "eyes": "big"}}
REFERENCE = os.path.join(ROOT, "docs", "cast", "reference_official.png")
NAMES = {"munna": ("मुन्ना", "منا", "Munna"), "mama": ("मामा", "ماما", "Mama")}
# Edge TTS voices (the tuning the owner already heard for the kids in Dec 2026): Munna a little girl, Mama a boy of 9.
# 9 Dec 2026, owner's pick from the voice samples (tools/voice_samples.py): narrator = Hindi Madhur, male (C; first B, then C).
# Munna and Mama: the owner wants natural children's voices; until a real child-voice path is ready, Pakistani Urdu
# voices with a light child shift (samples Munna C, Mama C) -- reading the Urdu line, so the pronunciation is Urdu.
saga.VOICES.update({
    "narrator": dict(voice="hi-IN-MadhurNeural", rate="+2%", pitch="+0Hz", kid=1.0),  # owner changed his pick to C
    "munna": dict(voice="ur-PK-UzmaNeural", rate="+5%", pitch="+12Hz", kid=1.07, script="ur"),
    "mama": dict(voice="ur-PK-AsadNeural", rate="+6%", pitch="+2Hz", kid=1.1, script="ur"),  # owner: a bit more manly
})
KIDS = ("munna", "mama")

# ------------------------------------------------------------------ the names the two are called by (owner, 9 Dec 2026)
# The stories are written with "Munna" and "Mama"; from 10 Dec 2026 the owner calls them Churail (the girl) and
# Kharoos (the boy). config.json "cast_names" says what each is called; every line, title, description and tag is
# switched before the voices are made. Their looks, voices and the official picture stay the same.
import re as _re

_DEFAULT_NAMES = {"munna": {"hi": "मुन्ना", "ur": "منا", "roman": "Munna"}, "mama": {"hi": "मामा", "ur": "ماما", "roman": "Mama"}}


def cast_names():
    try:
        cfg = json.load(open(os.path.join(ROOT, "config.json"))).get("cast_names") or {}
    except Exception:
        cfg = {}
    return {k: dict(v, **(cfg.get(k) or {})) for k, v in _DEFAULT_NAMES.items()}


_HI, _UR = "\u0900-\u0963\u0966-\u097F", "\u0621-\u064A\u0670-\u06D3"


def rename(text):
    """Munna/Mama -> the names in config.json, in Hindi, Urdu and Roman (whole words only: Urdu 'تمنا' stays)."""
    if not text or not isinstance(text, str):
        return text
    names = cast_names()
    a, b = names["munna"], names["mama"]
    pair = (a["roman"] + "aur" + b["roman"]).lower().replace(" ", "")
    text = text.replace("munnaaurmama", pair).replace("MunnaAurMama", pair)
    for k, n in names.items():
        o = _DEFAULT_NAMES[k]
        if n == o:
            continue
        text = _re.sub(f"(?<![{_HI}]){o['hi']}(?![{_HI}])", n["hi"], text)
        text = _re.sub(f"(?<![{_UR}]){o['ur']}(?![{_UR}])", n["ur"], text)
        text = _re.sub(f"\\b{o['roman']}\\b", n["roman"], text)
        text = _re.sub(f"\\b{o['roman'].lower()}\\b", n["roman"].lower(), text)
        text = _re.sub(f"\\b{o['roman'].upper()}\\b", n["roman"].upper(), text)
    return text


# ------------------------------------------------------------------ the narrator tells the whole story (owner, 9 Dec 2026)
# "Narrator ki awaz hi rakho, main characters ko sirf acting karwao, narrator hi explain karta rahe": with
# config.json "narrator_only" (default on) every line of the children is told by the narrator ("Churail boli, ...")
# while the child acts it on screen (the camera goes to them, their action plays; their mouth stays still).
SAID = {  # how the narrator introduces a line, by the action it is said with: (girl hi, boy hi, girl ur, boy ur)
    "surprised": ("चौंक कर बोली", "चौंक कर बोला", "چونک کر بولی", "چونک کر بولا"),
    "laugh": ("हँस कर बोली", "हँस कर बोला", "ہنس کر بولی", "ہنس کر بولا"),
    "sad": ("उदास हो कर बोली", "उदास हो कर बोला", "اداس ہو کر بولی", "اداس ہو کر بولا"),
    "jump": ("ख़ुशी से उछल कर बोली", "ख़ुशी से उछल कर बोला", "خوشی سے اچھل کر بولی", "خوشی سے اچھل کر بولا"),
    "dance": ("नाचते हुए बोली", "नाचते हुए बोला", "ناچتے ہوئے بولی", "ناچتے ہوئے بولا"),
    "clap": ("ताली बजा कर बोली", "ताली बजा कर बोला", "تالی بجا کر بولی", "تالی بجا کر بولا"),
    None: ("बोली", "बोला", "بولی", "بولا"),
}


def narrator_only():
    try:
        return bool(json.load(open(os.path.join(ROOT, "config.json"))).get("narrator_only", True))
    except Exception:
        return True


def _narrate(lines, last=None):
    """Children's lines -> the narrator's, with "<name> boli," when the speaker changes. Returns (lines, last speaker)."""
    out = []
    for ln in lines:
        w = ln[0]
        if w not in KIDS or len(ln) < 3:
            out.append(ln)
            if w == "N":
                last = None
            continue
        act = ln[3] if len(ln) > 3 else None
        if w != last:
            v = SAID.get(act) or SAID[None]
            g = 0 if w == "munna" else 1
            name_hi, name_ur = _DEFAULT_NAMES[w]["hi"], _DEFAULT_NAMES[w]["ur"]
            hi, ur = f"{name_hi} {v[g]}, {ln[1]}", f"{name_ur} {v[2 + g]}، {ln[2]}"
        else:
            hi, ur = ln[1], ln[2]
        out.append(("N", hi, ur, act, w))
        last = w
    return out, last


def _rename_line(ln):
    if len(ln) >= 3 and isinstance(ln[1], str) and isinstance(ln[2], str):
        return (ln[0], rename(ln[1]), rename(ln[2])) + tuple(ln[3:])
    return ln


def N(hi, ur, who=None, act=None):
    """A narrator line. who/act: the child who acts it out on screen while the narrator tells it (the camera goes to
    them and they play the action), e.g. N("चुड़ैल ख़ुशी से उछल पड़ी!", "...", who="munna", act="jump")."""
    return ("N", hi, ur, act, who) if who else ("N", hi, ur)


def M(hi, ur, act=None):
    return ("munna", hi, ur, act) if act else ("munna", hi, ur)


def K(hi, ur, act=None):  # K for "Mama" (M is Munna)
    return ("mama", hi, ur, act) if act else ("mama", hi, ur)


COLORS = {  # colour of the day for the props: (prop colour, hi, ur)
    "red": ("लाल", "لال"), "blue": ("नीली", "نیلی"), "yellow": ("पीली", "پیلی"), "green": ("हरी", "ہری"), "pink": ("गुलाबी", "گلابی"),
}
BYE = [("बाय बाय दोस्तो! मुन्ना और मामा की अगली कहानी देखना मत भूलना!", "بائے بائے دوستو! منا اور ماما کی اگلی کہانی دیکھنا مت بھولنا!"),
       ("कहानी अच्छी लगी? लाइक करो और चैनल को सब्सक्राइब करो!", "کہانی اچھی لگی؟ لائک کرو اور چینل کو سبسکرائب کرو!")]


# Shorts: the teaser said in the first two seconds ({T} = the story's thing; {ka}/{gaya}... follow its gender)
HOOKS = {
    "lost": ("अरे! मुन्ना {ka} {T} ग़ायब हो {gaya}! कहाँ {gaya}?", "ارے! منا {ka} {T} غائب ہو {gaya}! کہاں {gaya}؟"),
    "share": ("एक {T}, और दो दोस्त! अब क्या होगा?", "ایک {T}، اور دو دوست! اب کیا ہوگا؟"),
    "count": ("क्या मुन्ना पाँच तक गिन पाएगी? चलो देखें!", "کیا منا پانچ تک گن پائے گی؟ چلو دیکھیں!"),
    "broken": ("धड़ाम! मुन्ना {ka} {T} टूट {gaya}! अब क्या?", "دھڑام! منا {ka} {T} ٹوٹ {gaya}! اب کیا؟"),
    "magic": ("ये {T} तो चमक {raha} है! जादू?", "یہ {T} تو چمک {raha} ہے! جادو؟"),
    "stuck": ("ओह नो! {T} ऊपर अटक {gaya}! अब क्या करें?", "اوہ نو! {T} اوپر اٹک {gaya}! اب کیا کریں؟"),
    "gift": ("श्श्श! मामा के लिए एक सीक्रेट सरप्राइज़!", "شش! ماما کے لیے ایک سیکرٹ سرپرائز!"),
    "animal": ("ये नन्हा सा दोस्त इतना भूखा क्यों है?", "یہ ننھا سا دوست اتنا بھوکا کیوں ہے؟"),
    "plant": ("एक छोटा सा बीज! इसमें से क्या निकलेगा?", "ایک چھوٹا سا بیج! اس میں سے کیا نکلے گا؟"),
    "tidy": ("इतना गंदा कमरा! सफ़ाई की रेस कौन जीतेगा?", "اتنا گندا کمرہ! صفائی کی ریس کون جیتے گا؟"),
    "sorry": ("धड़ाम! मुन्ना का टावर किसने गिराया?", "دھڑام! منا کا ٹاور کس نے گرایا؟"),
    "ball": ("ओह नो! गेंद पेड़ पे अटक गई! अब कैसे उतरेगी?", "اوہ نو! گیند پیڑ پہ اٹک گئی! اب کیسے اترے گی؟"),
    "apple": ("एक सेब, और दो भूखे दोस्त! अब?", "ایک سیب، اور دو بھوکے دوست! اب؟"),
    "rainbow": ("मुन्ना की जादू की छड़ी! क्या बारिश रुक जाएगी?", "منا کی جادو کی چھڑی! کیا بارش رک جائے گی؟"),
    "butterfly": ("एक प्यारी सी तितली! क्या वो मुन्ना की दोस्त बनेगी?", "ایک پیاری سی تتلی! کیا وہ منا کی دوست بنے گی؟"),
    "stars": ("रात को आसमान में कितने तारे हैं? गिनें?", "رات کو آسمان میں کتنے تارے ہیں؟ گنیں؟"),
    "balloons": ("इतने सारे गुब्बारे! कौन सा रंग किसका?", "اتنے سارے غبارے! کون سا رنگ کس کا؟"),
    "umbrella": ("बारिश आ गई! और छाता सिर्फ़ एक! अब?", "بارش آ گئی! اور چھتری صرف ایک! اب؟"),
}
HOOKS_BY_CAT = {"manners": HOOKS["sorry"], "sharing": HOOKS["share"], "counting": HOOKS["count"], "magic": HOOKS["magic"]}
HOOK_ANY = ("रुको! देखो आज मुन्ना और मामा के साथ क्या हुआ!", "رکو! دیکھو آج منا اور ماما کے ساتھ کیا ہوا!")


class Story:
    def __init__(self, voice, seed, kind, thing="ball", animal="dog"):
        self.r = random.Random(seed)
        self.seed, self.kind = seed, kind
        self.thing, self.animal = thing, animal
        from .trend_engine import VOCAB
        cols = (VOCAB.get(thing) or {}).get("colors") or [None]
        self.thing_color = self.r.choice(cols)
        self.slots = saga.Slots(thing if thing in VOCAB else "cup")
        self.st = saga.Stage(voice, self.r, self.slots, "garden", route=["garden"])
        self.st.narrow = kind == "short"
        self.scenes = []
        self.moral = ("", "")
        self.title = dict(roman="", hi="", ur="", thumb="")
        self.category = ""

    def add(self, lines, trees=None, **k):
        if narrator_only():
            lines, self._last_said = _narrate(lines, getattr(self, "_last_said", None))
        lines = [_rename_line(ln) for ln in lines]
        for t in k.get("text") or []:
            t["value"] = rename(t.get("value"))
        k.setdefault("who", ["munna", "mama"])
        if self.kind == "short":  # Shorts flow straight from line to line and scene to scene: less air at the edges
            k.setdefault("start", 0.2)
            k.setdefault("pad", 0.3)
            k.setdefault("min_d", 1.8)
        sc = self.st.scene(lines, **k)
        self._funny(sc)
        if trees:
            sc["trees"] = trees
        self.scenes.append(sc)
        return sc

    def _funny(self, sc):
        """Owner (9 Dec 2026): laughter and a comic shock sound. After a line said laughing, children giggle; a line
        said in surprise gets the "dun dun DUNNN" (unless the scene's comic zoom already put one there)."""
        acts = {}
        for w, ch in sc.get("characters", {}).items():
            for e in ch.get("actions", []):
                acts.setdefault((w, round(e[0], 2)), e[1])
        have = {e[1] for e in sc["sfx"]}
        says = sc.get("say", [])
        for i, (t, w, line) in enumerate(says):
            if isinstance(line, dict) and line.get("actor"):
                w = line["actor"]
            a = acts.get((w, round(t, 2)))
            dur = line.get("dur", 1.0) if isinstance(line, dict) else 1.0
            if a == "laugh" and "giggle" not in have:
                after = t + dur + 0.05
                nxt = says[i + 1][0] if i + 1 < len(says) else None
                at = after if nxt is None or nxt - after > 1.0 else t + 0.15  # never over the next person's words
                sc["sfx"].append([round(at, 2), "giggle", 0.75 if at == after else 0.5]); have.add("giggle")
            elif a == "surprised" and "shock" not in have:
                sc["sfx"].append([round(max(0.0, t - 0.1), 2), "shock", 0.7]); have.add("shock")
        if sc["sfx"] and any(e[1] == "giggle" for e in sc["sfx"]):  # let the giggle finish (at most 0.7 s longer)
            end = max(e[0] for e in sc["sfx"] if e[1] == "giggle") + 0.9
            sc["duration"] = max(sc["duration"], min(round(end, 2), sc["duration"] + (0.4 if self.kind == "short" else 0.7)))

    def P(self, *a, **k):
        return self.st.P(*a, **k)

    def color(self):
        c = self.r.choice(sorted(COLORS))
        return c, COLORS[c]

    def interlude(self, bg=None):
        """A short fun moment in the middle of a long story (a different one each time): dance, joke, counting,
        washing hands, a deep breath, a little song."""
        used = getattr(self, "_used_beats", set())
        opts = [k for k in BEATS if k not in used] or list(BEATS)
        k = self.r.choice(opts)
        self._used_beats = used | {k}
        lines, kw = BEATS[k](self)
        kw = dict(kw)
        if bg:
            kw.setdefault("bg", bg)
        return self.add(lines, **kw)

    def cold(self, lines, bg="park", props=()):
        """Cold open: the most exciting moment first, then 'let's go back'."""
        rw = self.r.choice(saga.REWIND)
        sc = self.add(lines + [N(*rw)], bg=bg, props=list(props), trans="none", cam={"zoom": [1.15, 1.03], "focus": [0.5, 0.6]},
                      fx=[[0.3, "stars", 0.5, 0.35]], sfx=[[0.2, "whoosh"]], acts={"munna": [[0, "surprised"]], "mama": [[0, "surprised"]]})
        sc["sfx"].append([sc["duration"] - 0.6, "whoosh", 1.0])

    def hook(self):
        """Shorts (9 Dec 2026, owner: children must be hooked the moment they tap): the first ~2 seconds are a teaser
        question over a quick push-in, the story's big word on screen and a whoosh, before the story starts.
        Built after the story, then put in front of it, in the place where the story begins."""
        if self.kind != "short" or not self.scenes:
            return
        key = getattr(self, "key", "")
        pat = key.split(":")[1] if key.startswith("gen:") else key
        hi, ur = HOOKS.get(pat) or HOOKS_BY_CAT.get(self.category) or HOOK_ANY
        first = self.scenes[0]
        keep = (self.st.last_bg, dict(self.st.last_x))
        self.st.last_bg, self.st.last_x = None, {}  # nobody walks in: they are already standing there
        sc = self.st.scene([N(rename(hi), rename(ur))], who=list(first["characters"]) or ["munna", "mama"], bg=first["background"],
                           props=[dict(p) for p in first.get("props", [])], trans="none", start=0.05, pad=0.12, min_d=1.2,
                           cam={"zoom": [1.3, 1.05], "focus": [0.5, 0.55]},
                           text=[{"value": rename(self.title["thumb"]), "start": 0.05, "end": 30, "color": "#FF4D8B", "y": 0.18, "size": 0.13}],
                           sfx=[[0.02, "whoosh"]], fx=[[0.15, "stars", 0.5, 0.35]],
                           acts={"munna": [[0, "surprised"]], "mama": [[0, "surprised"]]})
        self.st.last_bg, self.st.last_x = keep
        first["transition"] = "none"  # a hard cut from the teaser into the story
        self.scenes.insert(0, sc)

    def title_card(self):
        t = self.title
        self.add([N(f"आज की कहानी: {t['hi']}!", f"آج کی کہانی: {t['ur']}!")], bg="party",
                 text=[{"value": t["thumb"], "start": 0.2, "end": 30, "color": "#FF4D8B", "y": 0.2, "size": 0.12}],
                 acts={"munna": [[0, "jump"], [1.0, "dance"]], "mama": [[0.2, "jump"], [1.2, "dance"]]},
                 fx=[[0.3, "confetti", 0.5, 0.3]], sfx=[[0.1, "tada"]], boost=True, min_d=3.0)

    def ending(self, who, q_hi, q_ur):
        self.add([(who, self.moral[0], self.moral[1], "nod"), N(q_hi, q_ur)], fx=[[0.4, "hearts", 0.5, 0.45]],
                 acts={("mama" if who == "munna" else "munna"): [[0.5, "clap"]]})
        self.bye()

    def bye(self):
        hi, ur = self.r.choice(BYE)
        self.add([N(hi, ur)], acts={"munna": [[0, "wave"]], "mama": [[0.2, "wave"]]}, fx=[[0.2, "sparkles", 0.5, 0.4]],
                 sfx=[[0.1, "twinkle"]])

    def done(self):
        self.title = {k: rename(v) for k, v in self.title.items()}
        self.moral = tuple(rename(x) for x in self.moral)
        return {"title": self.title["roman"], "music": "playful", "seed": self.seed, "music_seed": 2024 + self.seed % 7,
                "scenes": self.scenes, "cast": CAST, "topic": f"munna-{self.category}-{self.seed % 10000}",
                "munna": dict(category=self.category, title=self.title, moral=list(self.moral), kind=self.kind, thing=self.thing)}


# ====================================================================== little moments for the middle of long stories
def _b_dance(s):
    return [K("मुन्ना, थोड़ा थक गए। चलो, एक छोटा सा डांस!", "منا، تھوڑا تھک گئے۔ چلو، ایک چھوٹا سا ڈانس!", "dance"),
            M("ला ला ला! हम हैं दोस्त, सबसे प्यारे दोस्त!", "لا لا لا! ہم ہیں دوست، سب سے پیارے دوست!", "dance")], dict(boost=True, fx=[[0.5, "stars", 0.5, 0.35]])


def _b_joke(s):
    return [K("मुन्ना, एक जोक सुनोगी?", "منا، ایک جوک سنو گی؟", "nod"), K("हाथी ने कंप्यूटर क्यों नहीं लिया?", "ہاتھی نے کمپیوٹر کیوں نہیں لیا؟", "surprised"),
            M("क्यों?", "کیوں؟", "surprised"), K("क्योंकि वो माउस से डरता है!", "کیونکہ وہ ماؤس سے ڈرتا ہے!", "laugh"), M("हाहाहा!", "ہاہاہا!", "laugh")], {}


def _b_hands(s):
    return [M("मुझे भूख लगी है! सेब खाएँ?", "مجھے بھوک لگی ہے! سیب کھائیں؟", "jump"), K("रुको! पहले हाथ धोते हैं, साबुन से!", "رکو! پہلے ہاتھ دھوتے ہیں، صابن سے!", "nod"),
            M("साफ़ हाथ, स्वस्थ बच्चे!", "صاف ہاتھ، صحت مند بچے!", "clap")], dict(props=[s.P("soap", 0.5, y=0.45, size=0.07, motion="float")])


def _b_breath(s):
    return [M("मामा, मुझे थोड़ा डर लग रहा है।", "ماما، مجھے تھوڑا ڈر لگ رہا ہے۔", "sad"), K("चलो, गहरी साँस लेते हैं। अंदर... और बाहर।", "چلو، گہری سانس لیتے ہیں۔ اندر... اور باہر۔", "nod"),
            M("अब अच्छा लग रहा है!", "اب اچھا لگ رہا ہے!", "laugh")], {}


def _b_count3(s):
    return [M("चलो गिनें! एक, दो, तीन!", "چلو گنیں! ایک، دو، تین!", "wave"), K("तीन {T}! शाबाश!", "تین {T}! شاباش!", "clap")], \
        dict(props=[s.P(s.st.P(s.thing if s.thing else "ball", 0.5)["type"], x, y=0.55, size=0.07, color=s.thing_color, start=0.4 + i * 0.6, motion="bounce")
                    for i, x in enumerate((0.35, 0.5, 0.65))], sfx=[[0.4 + i * 0.6, "ding"] for i in range(3)])


def _b_colour(s):
    c = s.r.choice(sorted(COLORS))
    return [K("मुन्ना, ये फूल कौन से रंग का है?", "منا، یہ پھول کس رنگ کا ہے؟", "nod"), M(f"{COLORS[c][0]}!", f"{COLORS[c][1]}!", "jump"), K("बिल्कुल सही!", "بالکل صحیح!", "clap")], \
        dict(props=[s.P("flower", 0.5, size=0.09, color=c)], text=[{"value": c.upper(), "start": 1.5, "end": 9, "color": c, "y": 0.2, "size": 0.12}])


def _b_kind(s):
    return [M("मामा, तुम मेरे बेस्ट फ्रेंड क्यों हो?", "ماما، تم میرے بیسٹ فرینڈ کیوں ہو؟", "nod"), K("क्योंकि तुम मुझसे सब कुछ शेयर करती हो!", "کیونکہ تم مجھ سے سب کچھ شیئر کرتی ہو!", "laugh"),
            M("और तुम हमेशा मेरी मदद करते हो!", "اور تم ہمیشہ میری مدد کرتے ہو!", "dance")], dict(fx=[[1.0, "hearts", 0.5, 0.4]])


def _b_wind(s):
    return [N("अचानक ज़ोर की हवा चली!", "اچانک زور کی ہوا چلی!"), M("मामा, मेरा हाथ पकड़ो!", "ماما، میرا ہاتھ پکڑو!", "surprised"),
            K("पकड़ लिया! साथ रहेंगे तो कुछ नहीं होगा!", "پکڑ لیا! ساتھ رہیں گے تو کچھ نہیں ہوگا!", "nod")], dict(sfx=[[0.2, "whoosh"]])


BEATS = {"dance": _b_dance, "joke": _b_joke, "hands": _b_hands, "breath": _b_breath, "count3": _b_count3, "colour": _b_colour, "kind": _b_kind, "wind": _b_wind}


# ====================================================================== Shorts (20-25 s, one little story each)
def s_ball(s):
    """Problem solving: the ball is stuck in the tree."""
    c, (chi, cur) = s.color()
    s.category = "problem-solving"
    s.title = dict(roman="Ped Pe Atki Gend", hi="पेड़ पे अटकी गेंद", ur="پیڑ پہ اٹکی گیند", thumb="GEND KAHAN?")
    ball = s.P("ball", 0.62, y=0.3, size=0.11, color=c)
    s.add([M(f"मामा! मेरी {chi} गेंद पेड़ पे अटक गई!", f"ماما! میری {cur} گیند پیڑ پہ اٹک گئی!", "surprised"),
           K("फ़िक्र मत करो मुन्ना, मैं हूँ ना!", "فکر مت کرو منا، میں ہوں نا!", "nod")],
          bg="garden", props=[ball], trans="none", cam={"zoom": [1.15, 1.02], "focus": [0.5, 0.6]}, trees=[0.62])
    s.add([K("मैं कूद के पकड़ता हूँ!", "میں کود کے پکڑتا ہوں!", "jump"),
           M("अरे, अभी भी ऊपर है!", "ارے، ابھی بھی اوپر ہے!", "laugh")], bg="garden", props=[ball], sfx=[[0.9, "boing"]], trees=[0.62])
    fall = s.P("ball", 0.62, y=[[0, 0.3], [1.6, 0.3], [2.2, 0.78]], size=0.11, color=c)
    s.add([M("चलो, मिल के पेड़ हिलाते हैं!", "چلو، مل کے پیڑ ہلاتے ہیں!", "nod"),
           K("एक, दो, तीन!", "ایک، دو، تین!", "jump")], bg="garden", props=[fall], sfx=[[2.2, "drop"]],
          acts={"munna": [[1.8, "jump"]]}, trees=[0.62])
    s.moral = ("मिल के करो तो हर काम आसान!", "مل کے کرو تو ہر کام آسان!")
    s.add([M(*s.moral, "clap"), K("हाँ! दोस्ती ज़िंदाबाद!", "ہاں! دوستی زندہ باد!", "dance")], bg="garden",
          props=[s.P("ball", 0.5, size=0.11, color=c, motion="bounce")], fx=[[0.3, "confetti", 0.5, 0.3]], boost=True)


def s_apple(s):
    """Sharing: one apple, two friends."""
    s.category = "sharing"
    s.title = dict(roman="Ek Seb Do Dost", hi="एक सेब, दो दोस्त", ur="ایک سیب، دو دوست", thumb="EK SEB!")
    s.add([M("मामा, मुझे बहुत भूख लगी है!", "ماما، مجھے بہت بھوک لگی ہے!", "sad"),
           K("मेरे पास बस एक सेब है...", "میرے پاس بس ایک سیب ہے", "surprised")],
          bg=s.r.choice(["garden", "park"]), props=[s.P("apple", 0.62, size=0.1, color="red", held_by="mama")], trans="none",
          cam={"zoom": [1.12, 1.0], "focus": [0.5, 0.6]})
    s.add([K("कोई बात नहीं! आधा तुम्हारा, आधा मेरा!", "کوئی بات نہیں! آدھا تمہارا، آدھا میرا!", "nod"),
           M("सच्ची? थैंक यू मामा!", "سچی؟ تھینک یو ماما!", "jump")],
          props=[s.P("apple", 0.5, size=0.1, color="red", motion="spin")], fx=[[1.2, "sparkles", 0.5, 0.45]], sfx=[[1.0, "ding"]])
    s.moral = ("बाँट के खाने से मज़ा दुगना हो जाता है!", "بانٹ کے کھانے سے مزہ دگنا ہو جاتا ہے!")
    s.add([M("म्म्म! बहुत मीठा है!", "ممم! بہت میٹھا ہے!", "eat"), K(*s.moral, "laugh")],
          fx=[[0.4, "hearts", 0.5, 0.4]], boost=True)


def s_rainbow(s):
    """Magic: Munna's 'magic stick' and the rain."""
    s.category = "magic"
    s.title = dict(roman="Munna Ki Jadu Chhari", hi="मुन्ना की जादू की छड़ी", ur="منا کی جادو کی چھڑی", thumb="JADU!")
    s.add([K("ओह नो! बारिश! अब हम बाहर कैसे खेलेंगे?", "اوہ نو! بارش! اب ہم باہر کیسے کھیلیں گے؟", "sad"),
           M("रुको! मेरे पास जादू की छड़ी है!", "رکو! میرے پاس جادو کی چھڑی ہے!", "jump")],
          bg="rain", props=[s.P("star", 0.38, y=0.42, size=0.06, color="yellow", motion="spin")], trans="none",
          cam={"zoom": [1.12, 1.0], "focus": [0.5, 0.6]})
    s.add([M("आबरा का डाबरा! बारिश जाओ!", "آبرا کا ڈابرا! بارش جاؤ!", "spin"),
           K("हाहा! ये बस एक लकड़ी है, मुन्ना!", "ہاہا! یہ بس ایک لکڑی ہے، منا!", "laugh")], bg="rain",
          fx=[[0.8, "sparkles", 0.4, 0.4]], sfx=[[0.7, "twinkle"]])
    s.add([K("अरे! बारिश रुक गई! और वो देखो, इंद्रधनुष!", "ارے! بارش رک گئی! اور وہ دیکھو، قوسِ قزح!", "surprised"),
           M("मैंने कहा था ना! जादू!", "میں نے کہا تھا نا! جادو!", "dance")], bg="meadow",
          props=[s.P("rainbow", 0.5, y=0.25, size=0.35, reveal_time=0.4)], fx=[[0.5, "stars", 0.5, 0.3]], sfx=[[0.4, "tada"]], boost=True)
    s.moral = ("जादू हो या ना हो, उम्मीद कभी मत छोड़ो!", "جادو ہو یا نہ ہو، امید کبھی مت چھوڑو!")
    s.add([K(*s.moral, "nod")], bg="meadow", fx=[[0.3, "hearts", 0.5, 0.4]])


def s_butterfly(s):
    """Animals and nature: the butterfly that liked Munna's bow."""
    s.category = "animals"
    s.title = dict(roman="Titli Ki Dost", hi="तितली की दोस्त", ur="تتلی کی دوست", thumb="TITLI!")
    fly = s.P("butterfly", [[0, 0.2], [2.5, 0.75], [5, 0.4]], y=0.35, size=0.07, color="purple", motion="float")
    s.add([M("मामा, देखो! एक प्यारी सी तितली!", "ماما، دیکھو! ایک پیاری سی تتلی!", "surprised"),
           K("चलो, उसके पीछे चलते हैं!", "چلو، اس کے پیچھے چلتے ہیں!", "walk")], bg="garden", props=[fly], trans="none")
    s.add([K("पकड़ो पकड़ो!", "پکڑو پکڑو!", "jump"), M("नहीं मामा! तितली को पकड़ते नहीं, उसे चोट लगती है!", "نہیں ماما! تتلی کو پکڑتے نہیں، اسے چوٹ لگتی ہے!", "shake")],
          bg="garden", props=[s.P("butterfly", 0.55, y=0.38, size=0.07, color="purple", motion="float")])
    s.add([K("अरे! वो तो ख़ुद तुम्हारे बो पे बैठ गई!", "ارے! وہ تو خود تمہارے بو پہ بیٹھ گئی!", "laugh"),
           M("क्योंकि हम उसके दोस्त हैं!", "کیونکہ ہم اس کے دوست ہیں!", "dance")], bg="garden",
          props=[s.P("butterfly", 0.4, y=0.2, size=0.06, color="purple", motion="float")], fx=[[0.6, "hearts", 0.4, 0.3]], boost=True)
    s.moral = ("जानवरों से प्यार करो, उन्हें तंग मत करो!", "جانوروں سے پیار کرو، انہیں تنگ مت کرو!")
    s.add([M(*s.moral, "nod")], bg="garden", fx=[[0.3, "sparkles", 0.5, 0.4]])


def s_stars(s):
    """Learning: counting stars at night, 1 to 5."""
    s.category = "counting"
    s.title = dict(roman="Chalo Taare Ginein", hi="चलो तारे गिनें", ur="چلو تارے گنیں", thumb="1 2 3 4 5")
    star = lambda x, y, t0: s.P("star", x, y=y, size=0.06, color="yellow", start=t0, motion="spin")
    s.add([K("मुन्ना, नींद नहीं आ रही?", "منا، نیند نہیں آ رہی؟", "surprised"),
           M("नहीं! चलो मामा, तारे गिनते हैं!", "نہیں! چلو ماما، تارے گنتے ہیں!", "jump")], bg="night", trans="none",
          cam={"zoom": [1.12, 1.0], "focus": [0.5, 0.6]})
    s.add([M("एक!", "ایک!", "wave"), K("दो!", "دو!", "wave"), M("तीन!", "تین!", "wave")], bg="night",
          props=[star(0.3, 0.18, 0.3), star(0.5, 0.12, 1.2), star(0.7, 0.2, 2.1)], sfx=[[0.3, "twinkle"], [1.2, "twinkle"], [2.1, "twinkle"]])
    s.add([K("चार!", "چار!", "wave"), M("और... पाँच!", "اور... پانچ!", "jump")], bg="night",
          props=[star(0.3, 0.18, 0), star(0.5, 0.12, 0), star(0.7, 0.2, 0), star(0.4, 0.28, 0.3), star(0.6, 0.3, 1.2)],
          text=[{"value": "5", "start": 1.2, "end": 9, "color": "#FFD23F", "y": 0.42, "size": 0.16}], fx=[[1.3, "sparkles", 0.5, 0.25]], boost=True)
    s.moral = ("पाँच तारे! अब गुड नाइट!", "پانچ تارے! اب گڈ نائٹ!")
    s.add([M(*s.moral, "sleep"), K("गुड नाइट मुन्ना!", "گڈ نائٹ منا!", "sleep")], bg="night", props=[s.P("moon", 0.75, y=0.12, size=0.1)])


def s_sorry(s):
    """Good manners: saying sorry (the block tower)."""
    s.category = "manners"
    s.title = dict(roman="Sorry Bolna Seekho", hi="सॉरी बोलना सीखो", ur="سوری بولنا سیکھو", thumb="SORRY!")
    tower = lambda end=None: [s.P("block", 0.45, y=y, size=0.08, color=c, label=l, end=end)
                              for y, c, l in ((0.62, "red", "A"), (0.54, "blue", "B"), (0.46, "yellow", "C"))]
    s.add([M("देखो मामा, मेरा ऊँचा टावर!", "دیکھو ماما، میرا اونچا ٹاور!", "clap"),
           K("वाह! मैं भी पास से देखूँ...", "واہ! میں بھی پاس سے دیکھوں", "walk")], bg="living", props=tower(), trans="none")
    s.add([N("धड़ाम! टावर गिर गया!", "دھڑام! ٹاور گر گیا!"), M("मेरा टावर!", "میرا ٹاور!", "sad")], bg="living",
          props=tower(0.6), sfx=[[0.5, "drop"]], fx=[[0.5, "pop", 0.45, 0.6]])
    s.add([K("सॉरी मुन्ना! मुझसे ग़लती हो गई।", "سوری منا! مجھ سے غلطی ہو گئی۔", "sad"),
           K("चलो, मैं नया टावर बनाने में मदद करता हूँ!", "چلو، میں نیا ٹاور بنانے میں مدد کرتا ہوں!", "nod")], bg="living")
    s.moral = ("ग़लती हो जाए तो सॉरी बोलो, और मदद करो!", "غلطی ہو جائے تو سوری بولو، اور مدد کرو!")
    s.add([M("ये तो पहले से भी ऊँचा है!", "یہ تو پہلے سے بھی اونچا ہے!", "jump"), K(*s.moral, "laugh")], bg="living",
          props=tower() + [s.P("block", 0.45, y=0.38, size=0.08, color="green", label="D")], fx=[[0.4, "confetti", 0.5, 0.3]], boost=True)


def s_balloons(s):
    """Learning colours with balloons."""
    s.category = "colours"
    s.title = dict(roman="Rang Birange Gubbare", hi="रंग बिरंगे गुब्बारे", ur="رنگ برنگے غبارے", thumb="RANG!")
    picks = s.r.sample(["red", "blue", "yellow", "green", "pink"], 3)
    bal = lambda c, x, t0=0: s.P("balloon", x, y=0.3, size=0.1, color=c, start=t0)
    s.add([K("मुन्ना, मेरे पास तीन गुब्बारे हैं!", "منا، میرے پاس تین غبارے ہیں!", "jump"),
           M("बताओ, कौन कौन से रंग के?", "بتاؤ، کون کون سے رنگ کے؟", "surprised")], bg="park", trans="none",
          props=[bal(c, x) for c, x in zip(picks, (0.35, 0.5, 0.65))])
    for c, x in zip(picks, (0.35, 0.5, 0.65)):
        hi, ur = COLORS[c]
        s.add([K(f"ये कौन सा रंग है?", "یہ کون سا رنگ ہے؟", "nod"), M(f"{hi}!", f"{ur}!", "jump")], bg="park",
              props=[s.P("balloon", 0.5, y=0.3, size=0.13, color=c, motion="float")],
              text=[{"value": c.upper(), "start": 1.0, "end": 9, "color": c, "y": 0.18, "size": 0.12}], sfx=[[1.0, "ding"]])
    s.moral = ("शाबाश मुन्ना! तुम्हें सारे रंग आते हैं!", "شاباش منا! تمہیں سارے رنگ آتے ہیں!")
    s.add([K(*s.moral, "clap")], bg="park", props=[bal(c, x) for c, x in zip(picks, (0.35, 0.5, 0.65))],
          fx=[[0.3, "confetti", 0.5, 0.3]], boost=True)


def s_umbrella(s):
    """Friendship: one umbrella in the rain."""
    s.category = "friendship"
    s.title = dict(roman="Ek Chhatri Do Dost", hi="एक छाता, दो दोस्त", ur="ایک چھتری، دو دوست", thumb="BARISH!")
    s.add([N("अचानक बारिश शुरू हो गई!", "اچانک بارش شروع ہو گئی!"),
           M("मामा! मेरे पास छाता नहीं है!", "ماما! میرے پاس چھتری نہیں ہے!", "surprised")], bg="rain", trans="none", sfx=[[0.2, "splash"]])
    s.add([K("आओ, मेरे छाते के नीचे आ जाओ!", "آؤ، میری چھتری کے نیچے آ جاؤ!", "wave"),
           M("पर ये तो छोटा है!", "پر یہ تو چھوٹی ہے!", "laugh")], bg="rain", pos=[0.42, 0.58],
          props=[s.P("umbrella", 0.5, y=0.3, size=0.16, color="yellow")])
    s.add([K("छोटा है तो क्या? पास पास खड़े हो जाओ!", "چھوٹی ہے تو کیا؟ پاس پاس کھڑے ہو جاؤ!", "laugh"),
           M("हाहा! अब हम दोनों सूखे हैं!", "ہاہا! اب ہم دونوں سوکھے ہیں!", "dance")], bg="rain", pos=[0.45, 0.55],
          props=[s.P("umbrella", 0.5, y=0.3, size=0.16, color="yellow")], fx=[[0.6, "hearts", 0.5, 0.35]], boost=True)
    s.moral = ("सच्चे दोस्त मुश्किल में साथ देते हैं!", "سچے دوست مشکل میں ساتھ دیتے ہیں!")
    s.add([M(*s.moral, "nod")], bg="meadow", props=[s.P("rainbow", 0.5, y=0.25, size=0.35, reveal_time=0.3)], sfx=[[0.3, "tada"]])


SHORTS = {"ball": s_ball, "apple": s_apple, "rainbow": s_rainbow, "butterfly": s_butterfly, "stars": s_stars, "sorry": s_sorry,
          "balloons": s_balloons, "umbrella": s_umbrella}


# ====================================================================== main stories (2-3 min)
def m_treasure(s):
    """Mystery + counting: a treasure hunt from clue 1 to clue 3."""
    s.category = "treasure-hunt"
    s.title = dict(roman="Khazane Ki Talash", hi="ख़ज़ाने की तलाश", ur="خزانے کی تلاش", thumb="KHAZANA!")
    gift = s.P("gift", 0.5, size=0.14, color="red", motion="bounce")
    s.add([M("मामा! ये देखो! एक बड़ा सा तोहफ़ा!", "ماما! یہ دیکھو! ایک بڑا سا تحفہ!", "surprised"),
           K("पर ये आया कहाँ से?", "پر یہ آیا کہاں سے؟", "surprised"),
           N("रुको रुको! ये सब हुआ कैसे? चलो, थोड़ा पीछे चलते हैं!", "رکو رکو! یہ سب ہوا کیسے؟ چلو، تھوڑا پیچھے چلتے ہیں!")],
          bg="park", props=[gift], trans="none", cam={"zoom": [1.15, 1.03], "focus": [0.5, 0.6]},
          fx=[[0.3, "stars", 0.5, 0.35]], sfx=[[0.2, "whoosh"]])
    s.add([N("आज की कहानी: ख़ज़ाने की तलाश!", "آج کی کہانی: خزانے کی تلاش!")], bg="party",
          text=[{"value": s.title["thumb"], "start": 0.2, "end": 30, "color": "#FF4D8B", "y": 0.2, "size": 0.12}],
          acts={"munna": [[0, "jump"], [1.0, "dance"]], "mama": [[0.2, "jump"], [1.2, "dance"]]},
          fx=[[0.3, "confetti", 0.5, 0.3]], sfx=[[0.1, "tada"]], boost=True, min_d=3.0)
    clue = lambda n, x: s.P("block", x, size=0.09, color="yellow", label=str(n), motion="bounce")
    s.add([N("सुबह सुबह, मुन्ना को सोफ़े के नीचे एक पीला डिब्बा मिला।", "صبح صبح، منا کو صوفے کے نیچے ایک پیلا ڈبہ ملا۔"),
           M("मामा! इस पे नंबर एक लिखा है!", "ماما! اس پہ نمبر ایک لکھا ہے!", "surprised"),
           K("और अंदर एक चिट्ठी है! लिखा है: जहाँ ठंडी ठंडी चीज़ें रहती हैं!", "اور اندر ایک چٹھی ہے! لکھا ہے: جہاں ٹھنڈی ٹھنڈی چیزیں رہتی ہیں!", "nod")],
          bg="living", props=[clue(1, 0.5)])
    s.add([M("ठंडी चीज़ें... बर्फ़? पहाड़? पेंगुइन?", "ٹھنڈی چیزیں؟ برف؟ پہاڑ؟ پینگوئن؟", "laugh"),
           K("हाहा! हम पेंगुइन के घर कैसे जाएँगे?", "ہاہا! ہم پینگوئن کے گھر کیسے جائیں گے؟", "laugh")], bg="living")
    s.add([K("रुको! घर में सबसे ठंडी चीज़ कौन सी है?", "رکو! گھر میں سب سے ٹھنڈی چیز کون سی ہے؟", "nod"),
           M("फ़्रिज! चलो किचन में!", "فریج! چلو کچن میں!", "jump")], bg="living", sfx=[[1.4, "ding"]])
    s.add([N("किचन तक कितने क़दम हैं? चलो मुन्ना और मामा के साथ गिनते हैं!", "کچن تک کتنے قدم ہیں؟ چلو منا اور ماما کے ساتھ گنتے ہیں!"),
           M("एक, दो, तीन, चार, पाँच!", "ایک، دو، تین، چار، پانچ!", "walk"), K("पाँच क़दम! पहुँच गए!", "پانچ قدم! پہنچ گئے!", "jump")],
          bg="kitchen", text=[{"value": "5", "start": 3.0, "end": 9, "color": "#FF4D8B", "y": 0.2, "size": 0.12}])
    s.add([K("मिल गया! डिब्बा नंबर दो!", "مل گیا! ڈبہ نمبر دو!", "jump"),
           M("इसमें लिखा है: जहाँ पेड़ पे चिड़िया गाती है!", "اس میں لکھا ہے: جہاں پیڑ پہ چڑیا گاتی ہے!", "nod"),
           K("एक डिब्बा, दो डिब्बे! अब तीसरा कहाँ होगा?", "ایک ڈبہ، دو ڈبے! اب تیسرا کہاں ہوگا؟", "surprised")],
          bg="kitchen", props=[clue(2, 0.5)], sfx=[[0.3, "ding"]])
    s.add([M("चिड़िया? चिड़िया तो पेड़ पे रहती है!", "چڑیا؟ چڑیا تو پیڑ پہ رہتی ہے!", "surprised"),
           K("बग़ीचे वाला पेड़! चलो जल्दी!", "باغیچے والا پیڑ! چلو جلدی!", "jump")], bg="kitchen",
          props=[s.P("bird", 0.5, y=0.25, size=0.07, color="sky", motion="float")])
    s.add([N("बग़ीचे में, बड़े से पेड़ के नीचे...", "باغیچے میں، بڑے سے پیڑ کے نیچے"),
           K("मुन्ना, यहाँ तो कुछ नहीं है!", "منا، یہاں تو کچھ نہیں ہے!", "sad"),
           M("रुको! ऊपर देखो! वो रहा, नंबर तीन!", "رکو! اوپر دیکھو! وہ رہا، نمبر تین!", "surprised")],
          bg="garden", props=[s.P("block", 0.62, y=0.3, size=0.09, color="yellow", label="3")], trees=[0.62])
    s.add([K("मैं लंबा हूँ, मैं पकड़ता हूँ!", "میں لمبا ہوں، میں پکڑتا ہوں!", "jump"),
           M("हम दोनों तो बराबर हैं, मामा!", "ہم دونوں تو برابر ہیں، ماما!", "laugh"),
           K("अच्छा अच्छा! तो दोनों मिल के कूदते हैं!", "اچھا اچھا! تو دونوں مل کے کودتے ہیں!", "laugh")],
          bg="garden", props=[s.P("block", 0.62, y=0.3, size=0.09, color="yellow", label="3")], sfx=[[1.0, "boing"]], trees=[0.62])
    s.add([N("एक, दो, तीन, और... कूदो!", "ایک، دو، تین، اور... کودو!")], bg="garden",
          props=[s.P("block", 0.62, y=[[0, 0.3], [1.6, 0.3], [2.2, 0.78]], size=0.09, color="yellow", label="3")], trees=[0.62],
          acts={"munna": [[1.2, "jump"]], "mama": [[1.2, "jump"]]}, sfx=[[2.2, "drop"]], fx=[[2.2, "stars", 0.55, 0.6]])
    s.add([M("आख़िरी चिट्ठी: पार्क में, झूले के पास!", "آخری چٹھی: پارک میں، جھولے کے پاس!", "nod"),
           K("चलो! ख़ज़ाना हमारा इंतज़ार कर रहा है!", "چلو! خزانہ ہمارا انتظار کر رہا ہے!", "walk")], bg="garden")
    s.add([N("और पार्क में, उन्हें वही बड़ा तोहफ़ा मिला।", "اور پارک میں، انہیں وہی بڑا تحفہ ملا۔"),
           M("तुमने खोलो मामा!", "تم کھولو ماما!", "clap"), K("नहीं, साथ में खोलते हैं!", "نہیں، ساتھ میں کھولتے ہیں!", "nod")],
          bg="park", props=[gift], fx=[[2.5, "confetti", 0.5, 0.3]], sfx=[[2.4, "tada"]])
    s.add([M("अरे! इसमें तो हमारी दोस्ती की तस्वीरें हैं!", "ارے! اس میں تو ہماری دوستی کی تصویریں ہیں!", "surprised"),
           K("और लिखा है: सबसे बड़ा ख़ज़ाना, सच्चा दोस्त!", "اور لکھا ہے: سب سے بڑا خزانہ، سچا دوست!", "laugh")],
          bg="park", props=[s.P("heart", 0.5, y=0.35, size=0.12, color="pink", motion="float")], fx=[[0.6, "hearts", 0.5, 0.4]], boost=True)
    s.moral = ("सच्चा दोस्त सबसे बड़ा ख़ज़ाना होता है!", "سچا دوست سب سے بڑا خزانہ ہوتا ہے!")
    s.add([M(*s.moral, "nod"), N("आपका सबसे अच्छा दोस्त कौन है? कमेंट में बताओ!", "آپ کا سب سے اچھا دوست کون ہے؟ کمنٹ میں بتاؤ!")],
          bg="park", fx=[[0.4, "hearts", 0.5, 0.45]], acts={"mama": [[0.5, "clap"]]})
    s.bye()


def m_puppy(s):
    """Animals + kindness: a lost puppy is taken home."""
    s.category = "animal-adventure"
    s.title = dict(roman="Bhoola Hua Pilla", hi="भूला हुआ पिल्ला", ur="بھولا ہوا پلا", thumb="PILLA KAHAN?")
    pup = lambda x, **k: s.P("dog", x, size=0.09, baby=True, **k)
    s.add([M("मामा! सुनो! कोई रो रहा है!", "ماما! سنو! کوئی رو رہا ہے!", "surprised"), K("ये आवाज़ तो झाड़ी के पीछे से आ रही है!", "یہ آواز تو جھاڑی کے پیچھے سے آ رہی ہے!", "surprised"),
           N("रुको रुको! ये सब हुआ कैसे? चलो, थोड़ा पीछे चलते हैं!", "رکو رکو! یہ سب ہوا کیسے؟ چلو، تھوڑا پیچھے چلتے ہیں!")],
          bg="park", trans="none", cam={"zoom": [1.15, 1.03], "focus": [0.5, 0.6]}, fx=[[0.3, "stars", 0.5, 0.35]], sfx=[[0.2, "whoosh"]])
    s.add([N("आज की कहानी: भूला हुआ पिल्ला!", "آج کی کہانی: بھولا ہوا پلا!")], bg="party",
          text=[{"value": s.title["thumb"], "start": 0.2, "end": 30, "color": "#FF4D8B", "y": 0.2, "size": 0.12}],
          acts={"munna": [[0, "jump"], [1.0, "dance"]], "mama": [[0.2, "jump"], [1.2, "dance"]]}, fx=[[0.3, "confetti", 0.5, 0.3]],
          sfx=[[0.1, "tada"]], boost=True, min_d=3.0)
    s.add([N("आज मुन्ना और मामा पार्क में खेल रहे थे।", "آج منا اور ماما پارک میں کھیل رہے تھے۔"),
           K("मुन्ना, पकड़ो गेंद!", "منا، پکڑو گیند!", "jump"), M("पकड़ ली!", "پکڑ لی!", "jump")], bg="park",
          props=[s.P("ball", [[0, 0.65], [1.5, 0.35]], y=[[0, 0.6], [0.8, 0.4], [1.5, 0.6]], size=0.08, color="red")])
    s.add([M("मामा, सुनो! कोई रो रहा है!", "ماما، سنو! کوئی رو رہا ہے!", "surprised"), K("चलो, देखते हैं!", "چلو، دیکھتے ہیں!", "walk")], bg="park")
    s.add([N("झाड़ी के पीछे, एक छोटा सा पिल्ला बैठा था।", "جھاڑی کے پیچھے، ایک چھوٹا سا پلا بیٹھا تھا۔"),
           M("अरे! कितना प्यारा पिल्ला! पर ये रो क्यों रहा है?", "ارے! کتنا پیارا پلا! پر یہ رو کیوں رہا ہے؟", "sad"),
           K("लगता है ये अपना घर भूल गया है।", "لگتا ہے یہ اپنا گھر بھول گیا ہے۔", "sad")], bg="park", props=[pup(0.5)])
    s.add([M("डरो मत छोटू! हम तुम्हारा घर ढूँढेंगे!", "ڈرو مت چھوٹو! ہم تمہارا گھر ڈھونڈیں گے!", "nod"),
           K("पहले इसे थोड़ा पानी पिलाते हैं।", "پہلے اسے تھوڑا پانی پلاتے ہیں۔", "nod")], bg="park", props=[pup(0.5)])
    s.add([N("पिल्ले ने पानी पिया, और ख़ुशी से पूँछ हिलाई!", "پلے نے پانی پیا، اور خوشی سے دم ہلائی!"),
           M("देखो! अब ये मुस्कुरा रहा है!", "دیکھو! اب یہ مسکرا رہا ہے!", "laugh")], bg="park", props=[pup(0.5)], fx=[[1.5, "hearts", 0.5, 0.5]])
    s.add([K("इसके गले में एक पट्टा है! इस पे लिखा है: नीला दरवाज़ा।", "اس کے گلے میں ایک پٹہ ہے! اس پہ لکھا ہے: نیلا دروازہ۔", "surprised"),
           M("नीला दरवाज़ा! यानी इसका घर नीले दरवाज़े वाला है!", "نیلا دروازہ! یعنی اس کا گھر نیلے دروازے والا ہے!", "jump")], bg="park", props=[pup(0.5)])
    s.add([K("चलो गली में ढूँढते हैं!", "چلو گلی میں ڈھونڈتے ہیں!", "walk")], bg="park", props=[pup([[0, 0.5], [2.5, 1.2]])])
    s.add([N("गली में बहुत सारे दरवाज़े थे।", "گلی میں بہت سارے دروازے تھے۔"),
           M("ये लाल दरवाज़ा है! नीला नहीं।", "یہ لال دروازہ ہے! نیلا نہیں۔", "shake"),
           K("ये हरा है! ये भी नहीं।", "یہ ہرا ہے! یہ بھی نہیں۔", "shake")], bg="street", props=[pup(0.5)])
    s.add([K("मुन्ना, हम थक गए। शायद हमें नहीं मिलेगा।", "منا، ہم تھک گئے۔ شاید ہمیں نہیں ملے گا۔", "sad"),
           M("हार नहीं मानते मामा! एक बार और देखते हैं!", "ہار نہیں مانتے ماما! ایک بار اور دیکھتے ہیں!", "nod")], bg="street", props=[pup(0.5)])
    s.add([N("तभी पिल्ला ज़ोर से भौंका, और भागने लगा!", "تبھی پلا زور سے بھونکا، اور بھاگنے لگا!"),
           M("रुको छोटू! कहाँ जा रहे हो?", "رکو چھوٹو! کہاں جا رہے ہو؟", "walk")], bg="street",
          props=[pup([[0, 0.5], [2.0, 1.2]])], sfx=[[0.6, "boing"]])
    s.add([K("वो देखो! नीला दरवाज़ा!", "وہ دیکھو! نیلا دروازہ!", "surprised"),
           M("पिल्ले ने ख़ुद अपना घर ढूँढ लिया!", "پلے نے خود اپنا گھر ڈھونڈ لیا!", "jump")], bg="garden", props=[pup(0.5)],
          fx=[[0.4, "stars", 0.5, 0.4]], sfx=[[0.3, "tada"]])
    s.add([N("पिल्ले के घरवाले बहुत ख़ुश हुए, और उन्होंने मुन्ना और मामा को शुक्रिया कहा।", "پلے کے گھر والے بہت خوش ہوئے، اور انہوں نے منا اور ماما کو شکریہ کہا۔"),
           K("हमें भी बहुत ख़ुशी हुई!", "ہمیں بھی بہت خوشی ہوئی!", "laugh")], bg="garden", props=[pup(0.5)], fx=[[0.5, "hearts", 0.5, 0.45]], boost=True)
    s.add([M("बाय बाय छोटू! फिर मिलेंगे!", "بائے بائے چھوٹو! پھر ملیں گے!", "wave"), K("अब कभी खोना मत!", "اب کبھی کھونا مت!", "wave")], bg="garden",
          props=[pup(0.5)])
    s.moral = ("जानवरों की मदद करो, और कभी हार मत मानो!", "جانوروں کی مدد کرو، اور کبھی ہار مت مانو!")
    s.add([M(*s.moral, "nod"), N("आपके पास कोई पालतू जानवर है? कमेंट में बताओ!", "آپ کے پاس کوئی پالتو جانور ہے؟ کمنٹ میں بتاؤ!")],
          bg="park", fx=[[0.4, "hearts", 0.5, 0.45]], acts={"mama": [[0.5, "clap"]]})
    s.bye()


MAINS = {"treasure": m_treasure, "puppy": m_puppy}


# ====================================================================== the day's plan
def _load(p, default):
    try:
        return json.load(open(p))
    except Exception:
        return default


def recent(days=REPEAT_DAYS, today=None):
    today = today or dt.date.today()
    rows = _load(HISTORY, [])
    cut = str(today - dt.timedelta(days=days))
    return {r["story"] for r in rows if r.get("date", "") >= cut}


CALENDAR = os.path.join(ROOT, "data", "munna_calendar.json")


def plan_day(seed, n_shorts=2, today=None):
    today = today or dt.date.today()
    cal = _load(CALENDAR, {}).get("days", {})
    day = cal.get(str(today))
    if day:
        used = recent(today=today)
        if "main:" + day["main"] not in used:
            shorts = list(day["shorts"][:n_shorts])
            if any(_long_short(k) for k in shorts):  # owner: Shorts of 15-20 s; these patterns run 25+ s
                alt = [k for k in random_plan(seed, n_shorts + 2, today)["shorts"] if k not in shorts]
                shorts = [alt.pop(0) if _long_short(k) and alt else k for k in shorts]
            return {"main": day["main"], "shorts": shorts, "from": "calendar"}
    return random_plan(seed, n_shorts, today)


LONG_SHORTS = {"tidy", "plant"}  # story patterns that come out at 25+ s even told faster (test run 9 Dec 2026)


def _long_short(key):
    return (key.split(":")[1] if key.startswith("gen:") else key) in LONG_SHORTS


def random_plan(seed, n_shorts=2, today=None):
    from . import munna_gen as G
    r = random.Random(seed)
    used = recent(today=today)
    gm = [f"gen:{p}:{t}" + (f":{r.choice(sorted(G.ANIMALS))}" if p == "lost_animal" else "") for p, (_, things) in G.MAIN_PATTERNS.items() for t in things]
    gs = [f"gen:{p}:{t}" + (f":{r.choice(sorted(G.ANIMALS))}" if p == "animal" else "") for p, (_, things) in G.SHORT_PATTERNS.items()
          for t in things if p not in LONG_SHORTS]
    mains = [k for k in list(MAINS) + gm if "main:" + k not in used] or list(MAINS)
    shorts = [k for k in list(SHORTS) + gs if "short:" + k not in used] or list(SHORTS)
    r.shuffle(shorts)
    out, pats = [], set()
    for k in shorts:  # two different kinds of story on the same day
        p = k.split(":")[1] if k.startswith("gen:") else k
        if p not in pats:
            out.append(k); pats.add(p)
        if len(out) == n_shorts:
            break
    return {"main": r.choice(mains), "shorts": out, "from": "random"}


SHORT_MAX = 21.0  # seconds
SHORT_SPEED = 12  # Shorts: every voice speaks this many percent faster (owner: Shorts of 15-20 seconds)


def _faster(rate, extra):
    try:
        return f"{int(str(rate).strip().rstrip('%')) + extra:+d}%"
    except ValueError:
        return rate


def make(voice, seed, key, kind, _extra=None):
    """key: a hand-written story ('treasure', 'ball' ...) or a pattern 'gen:<pattern>:<thing>[:<animal>]' (bot/munna_gen.py).
    Shorts aim at 15-20 s: told a little faster, and told faster still once more if the first telling runs long."""
    saved = {}
    extra = SHORT_SPEED if _extra is None else _extra
    if kind == "short":  # a brisker telling for Shorts (the voice cache keys on the rate, so nothing mixes up)
        for k in ("munna", "mama", "narrator"):
            if k in saga.VOICES:
                saved[k] = saga.VOICES[k]
                saga.VOICES[k] = dict(saved[k], rate=_faster(saved[k].get("rate", "+0%"), extra))
    try:
        if key.startswith("gen:"):
            from . import munna_gen as G
            _, pat, thing, *rest = key.split(":")
            s = Story(voice, seed, kind, thing, rest[0] if rest else "dog")
            s.key = key
            (G.MAIN_PATTERNS if kind == "main" else G.SHORT_PATTERNS)[pat][0](s)
        else:
            s = Story(voice, seed, kind)
            s.key = key
            (MAINS if kind == "main" else SHORTS)[key](s)
        s.hook()
    finally:
        saga.VOICES.update(saved)
    st = s.done()
    total = sum(float(x.get("duration", 0)) for x in st["scenes"])
    if kind == "short" and total > SHORT_MAX and _extra is None:
        print(f"short {key}: {total:.1f} s, telling it faster")
        return make(voice, seed, key, kind, _extra=SHORT_SPEED + 10)
    st["munna"]["key"] = key
    st["topic"] = "munna-" + key.replace(":", "-").replace("gen-", "") + f"-{seed % 1000}"
    return st


def register(story, today=None):
    rows = _load(HISTORY, [])
    m = story["munna"]
    rows.append({"date": str(today or dt.date.today()), "story": f"{m['kind']}:{m['key']}", "title": m["title"]["roman"], "seed": story["seed"]})
    os.makedirs(os.path.dirname(HISTORY), exist_ok=True)
    json.dump(rows[-400:], open(HISTORY, "w"), ensure_ascii=False, indent=1)


# ====================================================================== posting text
def title(story, brand, kind):
    return rename(_title(story, brand, kind))


def _title(story, brand, kind):
    t = story["munna"]["title"]
    if kind == "main":
        return saga._fit([f"{t['roman']} | Munna Aur Mama | {t['ur']} | {t['hi']} | {brand}",
                          f"{t['roman']} | Munna Aur Mama | {t['ur']} | {t['hi']}", f"{t['roman']} | Munna Aur Mama"])
    return saga._fit([f"{t['roman']} | Munna Aur Mama | {t['ur']} #shorts #cartoon", f"{t['roman']} | Munna Aur Mama #shorts"])


def description(story, brand, kind):
    return rename(_description(story, brand, kind))


def _description(story, brand, kind):
    m = story["munna"]
    t, moral = m["title"], m.get("moral") or ["", ""]
    tag = "#munnaaurmama #hindicartoon #urducartoon #kidscartoon #3dcartoon #moralstories #" + brand.replace(" ", "").lower()
    head = (f"💖 {t['hi']} | {t['ur']}\n"
            "मुन्ना और उसका बेस्ट फ्रेंड मामा: हर दिन एक नई कहानी, आसान हिंदी में।\n"
            "منا اور اس کا بیسٹ فرینڈ ماما: ہر دن ایک نئی کہانی، آسان اردو میں۔\n\n")
    if moral[0]:
        head += f"✨ सीख: {moral[0]}\n✨ سبق: {moral[1]}\n"
    if kind != "main":
        return f"{head}\n#shorts {tag}"
    return (head + f"\n{t['roman']}: a 3D cartoon story for kids with Munna and her best friend Mama, in Hindi and Urdu.\n\n"
            "💬 कहानी कैसी लगी? कमेंट में बताओ! | کہانی کیسی لگی؟ کمنٹ میں بتاؤ!\n"
            f"🔔 {brand} को सब्सक्राइब करें | سبسکرائب کریں!\n\n{tag}")


def tags(story, brand, kind):
    return [rename(t) for t in _tags(story, brand, kind)]


def _tags(story, brand, kind):
    """Owner (9 Dec 2026): trending tags. The phrases parents are typing into YouTube right now come from YouTube's
    own search suggestions (bot/growth.py -> data/keywords.json, refreshed by the growth workflow, free). Only the
    first 15 tags are sent, so: the series, this story, then trending phrases, then the steady ones."""
    m = story["munna"]
    kw = _load(os.path.join(ROOT, "data", "keywords.json"), {})
    short = kind != "main"
    good = ("cartoon", "kahani", "kahaniyan", "story", "कहानी", "कार्टून", "کہانی", "کارٹون")
    bad = ("song", "rhyme", "poem", "pashto", "koo koo", "network", "bollywood", "written", "baby", "babies")
    trend = [k for k in kw.get("generic", []) if any(g in k.lower() for g in good) and not any(b in k.lower() for b in bad) and len(k) <= 40]
    if short:  # Shorts first take the phrases that say short
        trend = sorted(trend, key=lambda k: 0 if "short" in k.lower() else 1)
    groups = {}  # take turns between the families (urdu ..., hindi ..., bachon ki ...) so no one language fills all
    for k in trend:
        groups.setdefault(k.split()[0].lower(), []).append(k)
    trend = [g[i] for i in range(max(map(len, groups.values()), default=0)) for g in groups.values() if i < len(g)]
    topics = kw.get("topics", {})
    thing = (m.get("thing") or "").lower()
    keys = [thing, thing + "s", "t_" + thing, m.get("category", "").split("-")[0]]
    topical = [k for key in keys for k in topics.get(key, []) if not any(b in k.lower() for b in bad + ("bubu",))]
    out = (["munna aur mama", m["title"]["roman"].lower()] + trend[:7] + topical[:2]
           + ["3d cartoon for kids", "moral stories for kids", m["category"].replace("-", " "), brand, "munna mama cartoon",
              "hindi cartoon", "urdu cartoon", "bachon ki kahani"])
    if short:
        out += ["shorts", "cartoon shorts"]
    seen, tags = set(), []
    for t in out:
        if t and t.lower() not in seen:
            seen.add(t.lower()); tags.append(t)
    return tags


# ====================================================================== thumbnail: this video's own scene + the two + the title
THUMB_CAST = {"munna": os.path.join(ROOT, "docs", "cast", "thumb_churail.png"), "mama": os.path.join(ROOT, "docs", "cast", "thumb_kharoos.png")}


def _peak_time(story):
    """Seconds into the long video of the story's big moment (the first celebration after the cold open: tada or
    confetti), for the thumbnail's background; else the middle. The long video starts with a 3 s intro."""
    t, starts = 3.0, []
    for sc in story["scenes"]:
        starts.append((t, float(sc.get("duration", 3.0)), sc))
        t += float(sc.get("duration", 3.0))
    for i, (t0, d, sc) in enumerate(starts):
        if i >= 2 and (any(e[1] == "tada" for e in sc.get("sfx", [])) or any(e[1] in ("confetti", "stars") for e in sc.get("effects", []))):
            return t0 + d * 0.55
    return 3.0 + (t - 3.0) * 0.5


def thumb(story, out_jpg, size=(1280, 720), video=None):
    """Owner (9 Dec 2026): every main video gets its own thumbnail: a frame of that day's story as the background,
    the owner's own pictures of the girl (left) and the boy (right) big and cut out, the story's big word on top and
    its title at the bottom. Without the video, the official picture is the background."""
    import subprocess
    import sys
    import cairo
    sys.path.insert(0, os.path.join(ROOT, "studio"))
    import engine
    W, H = size
    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)
    ctx = cairo.Context(surf)
    bg_png = out_jpg.rsplit(".", 1)[0] + "_bg.png"
    got = False
    if video and os.path.exists(video):
        r = subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-ss", f"{_peak_time(story):.2f}", "-i", video, "-frames:v", "1",
                            "-vf", f"scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},eq=saturation=1.3:brightness=0.02,gblur=sigma=9",
                            bg_png], capture_output=True)
        got = r.returncode == 0 and os.path.exists(bg_png)
    img = cairo.ImageSurface.create_from_png(bg_png if got else REFERENCE)
    iw, ih = img.get_width(), img.get_height()
    k = max(W / iw, H / ih)
    ctx.save(); ctx.scale(k, k); ctx.set_source_surface(img, -(iw * k - W) / 2 / k, -(ih * k - H) * 0.15 / k); ctx.paint(); ctx.restore()
    if got:
        # a soft light behind each child so they pop off the scene
        for cx in (W * 0.2, W * 0.8):
            g = cairo.RadialGradient(cx, H * 0.55, 0, cx, H * 0.55, H * 0.6)
            g.add_color_stop_rgba(0, 1, 1, 1, 0.55); g.add_color_stop_rgba(1, 1, 1, 1, 0)
            ctx.rectangle(0, 0, W, H); ctx.set_source(g); ctx.fill()
        # the two, cut out, from the head to below the waist, big on both sides
        for key, cx, tilt in (("munna", W * 0.2, -0.05), ("mama", W * 0.8, 0.05)):
            c = cairo.ImageSurface.create_from_png(THUMB_CAST[key])
            cw, ch = c.get_width(), c.get_height()
            sc_ = (H * 1.18) / ch  # the body runs off the bottom: faces big
            ctx.save(); ctx.translate(cx, H * 0.08); ctx.rotate(tilt); ctx.scale(sc_, sc_)
            ctx.set_source_surface(c, -cw / 2, 0); ctx.paint(); ctx.restore()
    # a soft dark band at the bottom so the words read on any phone
    g = cairo.LinearGradient(0, H * 0.6, 0, H)
    g.add_color_stop_rgba(0, 0, 0, 0, 0); g.add_color_stop_rgba(1, 0, 0, 0, 0.6)
    ctx.rectangle(0, H * 0.6, W, H * 0.4); ctx.set_source(g); ctx.fill()
    t = story["munna"]["title"]
    if got and t.get("thumb"):
        engine.bubble_text(ctx, t["thumb"], W * 0.5, H * 0.17, H * 0.15, "#FF3D7F", 1.0, max_w=W * 0.5)
    engine.bubble_text(ctx, t["roman"].upper(), W * 0.5, H * 0.87, H * 0.12, "#FFD23F", 1.0, max_w=W * 0.94)
    png = out_jpg.rsplit(".", 1)[0] + ".png"
    surf.write_to_png(png)
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", png, "-q:v", "2", out_jpg], check=True)
    return out_jpg


# ------------------------------------------------------------------ dashboard ("Kahani tool" card, docs/saga.json)
DASH_CAST = [("👧", "Munna", "6-7 saal ki pyari si larki: lambe baal, gulabi bow aur gulabi phoolon wali frock"),
             ("👦", "Mama", "9 saal ka larka, Munna ka best friend: neeli hoodie aur jeans, har mushkil mein saath")]
DASH_MAINS = {"lost_animal": ("🐶", "Bhoola hua janwar", "khoye hue janwar ke bachay ko ghar pohnchana"),
              "treasure": ("🗺️", "Khazane ki talaash", "naqsha, suraagh aur aakhir mein khazana"),
              "wishes": ("✨", "Teen khwahishein", "jadui cheez, teen khwahishein, aur asli khushi"),
              "race": ("🏁", "Bari daud", "dono dost race lagate hain: jeet se zyada dosti")}
DASH_SHORTS = {"lost": ("🔎", "Kahan gaya?", "cheez gum, dhoondo aur rakhne ki jagah seekho"), "share": ("🤝", "Pehle main!", "baari baari khelna"),
               "count": ("🔢", "Chalo ginein", "1 se 5 tak ginti"), "broken": ("🙏", "Sorry", "ghalti ho to sorry bolo"),
               "magic": ("🪄", "Jadui", "chhota sa jadu"), "stuck": ("🌳", "Upar atka", "mil kar hal nikalo"),
               "gift": ("🎁", "Surprise", "dost ke liye tohfa"), "animal": ("🐷", "Bhooka janwar", "janwaron se pyar"),
               "plant": ("🌱", "Chhota sa beej", "sabr ka phal"), "tidy": ("🧹", "Safai ki race", "achhi aadat")}


def variety():
    """How many different stories the patterns can make (pattern x thing [x animal]), plus the hand-written ones."""
    from . import munna_gen as G
    na = len(G.ANIMALS)
    mains = sum(len(t) * (na if p == "lost_animal" else 1) for p, (_, t) in G.MAIN_PATTERNS.items()) + len(MAINS)
    shorts = sum(len(t) * (na if p == "animal" else 1) for p, (_, t) in G.SHORT_PATTERNS.items()) + len(SHORTS)
    return mains, shorts


def write_dashboard(path=None, plan=None, main=None):
    from . import munna_gen as G
    path = path or os.path.join(ROOT, "docs", "saga.json")
    d = _load(os.path.join(ROOT, "docs", "batches.json"), {})
    recent_rows = []
    for b in d.get("batches", []):
        if b.get("status") in ("cancelled", "redone"):
            continue
        if any(str(t).startswith("munna-") for t in (b.get("topic_keys") or {}).values()):
            recent_rows.append({"date": b.get("date"), "status": b.get("status"),
                                "titles": [it.get("title", "").split(" | ")[0] for it in b.get("items", [])]})
    nm, ns = variety()
    out = {"engine": "munna", "variety_mains": nm, "variety_shorts": ns,
           "cast": [dict(emoji=e, name=rename(n), about=rename(a)) for e, n, a in DASH_CAST],
           "genres": [dict(emoji=e, name=n, about=a) for k, (e, n, a) in DASH_MAINS.items() if k in G.MAIN_PATTERNS],
           "shorts": [dict(emoji=e, name=n, about=a) for k, (e, n, a) in DASH_SHORTS.items() if k in G.SHORT_PATTERNS],
           "recent": recent_rows[:14], "updated": dt.datetime.now(dt.timezone.utc).isoformat(timespec="minutes")}
    if main:
        out["today"] = {"title": main["munna"]["title"]["roman"], "why": rename("Munna & Mama: ") + main["munna"].get("category", "")}
    else:
        old = _load(path, {})
        if old.get("today") and old.get("engine") == "munna":
            out["today"] = old["today"]
    json.dump(out, open(path, "w"), indent=1, ensure_ascii=False)
    return out
