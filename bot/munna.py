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
PATTERN_COOLDOWN_DAYS = 2  # Phase 21: a story shape rests 2 days when others are free
TITLE_DAYS = 30  # Phase 21: a title is not reused within 30 days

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
# The stories are written with "Munna" and "Mama"; from 10 Dec 2026 the owner called them Churail and Kharoos; from 13 Dec 2026
# Mishi (the girl) and Bobo (the boy). config.json "cast_names" says what each is called; every line, title, description and tag is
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
# config.json "narrator_only" (default on) every line of the children is told by the narrator ("Mishi boli, ...")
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
    "thanks": ("ये {T} तो बहुत भारी {tha}! मुन्ना अकेले उठा पाएगी?", "یہ {T} تو بہت بھاری {tha}! منا اکیلے اٹھا پائے گی؟"),
    "healthy": ("मामा इतना थका हुआ क्यों है? क्या खाने से ताक़त आएगी?", "ماما اتنا تھکا ہوا کیوں ہے؟ کیا کھانے سے طاقت آئے گی؟"),
    "fair": ("एक {T}, दो टुकड़े... बड़ा वाला किसका?", "ایک {T}، دو ٹکڑے... بڑا والا کس کا؟"),
    "choice": ("कोई नहीं देख रहा... मुन्ना क्या करेगी?", "کوئی نہیں دیکھ رہا... منا کیا کرے گی؟"),
    "twist": ("मुन्ना ने मामा को दिया एक ग़ायब {T}! अब क्या होगा?", "منا نے ماما کو دیا ایک غائب {T}! اب کیا ہوگا؟"),
    "hiccup": ("हिच! हिच! ये हिचकी रुकेगी कैसे?", "ہچ! ہچ! یہ ہچکی رکے گی کیسے؟"),
    "box": ("ये डिब्बा अपने आप उछल रहा है! अंदर क्या है?", "یہ ڈبہ اپنے آپ اچھل رہا ہے! اندر کیا ہے؟"),
    "kite": ("दो पतंगें, एक आसमान... कौन जीतेगा?", "دو پتنگیں، ایک آسمان... کون جیتے گا؟"),
    "guess": ("आवाज़ सुनो! क्या आप पहचान पाओगे?", "آواز سنو! کیا آپ پہچان پاؤ گے؟"),
}
HOOKS_BY_CAT = {"manners": HOOKS["sorry"], "sharing": HOOKS["share"], "counting": HOOKS["count"], "magic": HOOKS["magic"]}
HOOK_ANY = ("रुको! देखो आज मुन्ना और मामा के साथ क्या हुआ!", "رکو! دیکھو آج منا اور ماما کے ساتھ کیا ہوا!")


# ------------------------------------------------------------------ the children act what the narrator says (owner, 11 Dec 2026)
# "jo narrator bol rha models waisy act b krin": every narrator line is read for what happens in it (runs, hides,
# screams, laughs, dances, jumps, sleeps, cries, eats, walks...) and the child it is about acts it on screen; when
# the line is about both ("dono"), both act. Lines that already name an action keep it. Moving words make the child
# really move across the set, so the picture is never still for long.
ACT_WORDS = [  # (words in the Hindi line, action, moves across the set)
    (("भाग",), "walk", 0.16),
    (("चीख", "डर", "आआ", "चौंक", "अचानक"), "surprised", 0),
    (("छुप", "काँप", "थर थर"), "shiver", 0),
    (("हँस", "हंस", "हाहा", "मज़े"), "laugh", 0),
    (("नाच",), "dance", 0),
    (("ताली",), "clap", 0),
    (("उछल", "कूद"), "jump", 0),
    (("सो रहा", "सो रही", "सो गया", "सो गई", "नींद", "ख़र्राटे"), "sleep", 0),
    (("उदास", "रो ", "रोने", "आँसू"), "sad", 0),
    (("खाया", "खा रहा", "खा रही", "खा गया", "खाने लगा", "चाट"), "eat", 0),
    (("घूम",), "spin", 0),
    (("बाय", "हाथ हिला"), "wave", 0),
    (("गए", "गई", "आया", "आई", "चले", "चला", "चली", "पहुँच", "बढ़ा", "बढ़ी", "निकला", "निकली", "दौड़"), "walk", 0.1),
    (("ढूँढ", "देखा", "देखो", "सोच", "सुना"), "nod", 0),
]
LONG_ACTS = ("laugh", "sad", "sleep", "dance", "shiver", "eat")


def _act_of(text):
    for words, act, move in ACT_WORDS:
        if any(w in text for w in words):
            return act, move
    return None, 0


def act_out(sc, kind="main"):
    chars = sc.get("characters") or {}
    kids = [w for w in KIDS if w in chars]
    if not kids:
        return
    for t, who, line in sc.get("say", []):
        if who != "narrator" or not isinstance(line, dict):
            continue
        text = line.get("hi", "")
        if any(v in text for v in ("बोला,", "बोली,", "बोले,")):
            continue  # a child's own words told by the narrator: the line already carries their action
        act, move = _act_of(text)
        if not act:
            continue
        dur = float(line.get("dur", 1.5))
        actor = line.get("actor")
        both = "दोनों" in text or "सब" in text
        targets = kids if both or actor not in kids else [actor]
        for w in targets:
            ch = chars[w]
            if isinstance(ch.get("x"), list):
                continue  # the scene already moves this child: keep what the story set up
            if act == "walk" and not move:
                continue
            have = [e for e in ch["actions"] if abs(e[0] - t) < 0.05 and e[1] != "idle"]
            if have and not both:
                act_w = have[0][1]  # the line's own action stays; it may still move
            elif move:
                act_w = act  # the walk itself is added below with the move
            else:
                act_w = act
                ch["actions"].append([round(t + (0.15 if w != targets[0] else 0.0), 2), act_w])
                if act_w not in LONG_ACTS:
                    ch["actions"].append([round(t + min(dur, 1.4), 2), "idle"])
            if move:  # really move across the set while the line is said
                x0 = float(ch["x"])
                lo, hi = (0.28, 0.72) if kind == "short" else (0.15, 0.85)
                dx = move if x0 < 0.5 else -move
                if "भाग" in text and kind != "short":
                    dx = -move * 2 if x0 < 0.5 else move * 2  # running away: off toward the near edge
                x1 = max(lo, min(hi, x0 + dx))
                t1 = round(t + min(dur, 2.2), 2)
                ch["x"] = [[0, x0], [round(t, 2), x0], [t1, round(x1, 3)]]
                ch["actions"] = [e for e in ch["actions"] if not (t < e[0] < t1 and e[1] == "idle")]  # no sliding
                ch["actions"].append([round(t, 2), "walk"])
                ch["actions"].append([t1, act_w if act_w in LONG_ACTS else "idle"])
        for w in kids:
            chars[w]["actions"] = sorted(chars[w]["actions"], key=lambda e: e[0])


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
        shot = k.pop("shot", None)
        if getattr(self, "_title_on_next", False):
            self._title_on_next = False
            k["text"] = list(k.get("text") or []) + [{"value": rename(self.title["thumb"]), "start": 0.2, "end": 3.2, "color": "#FF4D8B", "y": 0.2, "size": 0.12}]
        sc = self.st.scene(lines, **k)
        if shot:
            sc["shot"] = shot  # one framing for the whole scene (studio/render3d.py shot_plan)
        act_out(sc, self.kind)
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
        if self.kind == "main" and sum(float(x.get("duration", 0)) for x in self.scenes) < 40:
            return None  # Dec 13: no break in the first 40 s: the story has to get going first (viewers left early)
        used = getattr(self, "_used_beats", set()) | _BUILD.get("used", set())  # Dec 13: none twice in one long video
        opts = [k for k in BEATS if k not in used] or list(BEATS)
        k = self.r.choice(opts)
        self._used_beats = used | {k}
        if "used" in _BUILD:
            _BUILD["used"].add(k)
        lines, kw = BEATS[k](self)
        kw = dict(kw)
        if bg:
            kw.setdefault("bg", bg)
        return self.add(lines, **kw)

    def cold(self, lines, bg="park", props=()):
        """Cold open: the most exciting moment first, then 'let's go back'."""
        # Dec 13 (YouTube retention: half the viewers gone by 14 s, before the story began): a 2-word bridge instead of
        # "let's go back to the start..."
        rw = self.r.choice(SHORT_REWIND)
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
        hi, ur = getattr(self, "hook_say", None) or HOOKS.get(pat) or HOOKS_BY_CAT.get(self.category) or HOOK_ANY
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
        # Dec 13 (views stuck at ~200): the first second is a close shot of the girl, surprised, not two small kids in
        # an empty room
        sc["shot"] = "single"  # (an insert on a thing high in the sky left the girl cut off at the bottom: 14 Dec)
        sc["shot_subj"] = "munna" if "munna" in (sc.get("characters") or {}) else next(iter(sc.get("characters") or {"munna": 0}))
        ln = sc["say"][0][2] if sc.get("say") and isinstance(sc["say"][0][2], dict) else {}
        self.hook_line = (ln.get("hi", ""), ln.get("ur", ""))  # the filled-in teaser, for the description
        first["transition"] = "none"  # a hard cut from the teaser into the story
        self.scenes.insert(0, sc)

    def title_card(self):
        t = self.title
        if _BUILD.get("bonus"):  # Dec 13: the second story of a long video
            self.add([N(f"और अब, एक और मज़ेदार कहानी: {t['hi']}!", f"اور اب، ایک اور مزے دار کہانی: {t['ur']}!")], bg="party",
                     text=[{"value": t["thumb"], "start": 0.2, "end": 30, "color": "#FF4D8B", "y": 0.2, "size": 0.12}],
                     acts={"munna": [[0, "jump"], [1.0, "dance"]], "mama": [[0.2, "jump"], [1.2, "dance"]]},
                     fx=[[0.3, "confetti", 0.5, 0.3]], sfx=[[0.1, "tada"]], boost=True, min_d=3.0)
            return
        if self.kind == "main":  # Dec 13: no 3 s "today's story" scene before the story: its name is drawn on the first scene
            self._title_on_next = True
            return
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

    def _unique_title(self):
        """Phase 21: two different videos never carry the same title (14 Dec: "Bobo Ke Liye Surprise" twice in one
        batch). A title already used in the last 30 days or earlier today gets the story's thing added."""
        taken = recent_titles()
        if not self.title.get("roman") or self.title["roman"].lower() not in taken:
            _TODAY_TITLES.add(self.title.get("roman", "").lower())
            return
        try:
            V = saga.thing_info(self.thing)
            add = (V.get("roman") or self.thing.title(), V.get("hi") or "", V.get("ur") or "")
        except Exception:
            add = (self.thing.replace("_", " ").title(), "", "")
        if add[0].lower() in self.title["roman"].lower():  # the thing is already in the title: a new-episode word
            for ro, hi, ur in (("Phir Se!", "फिर से!", "پھر سے!"), ("Naya Kissa", "नया क़िस्सा", "نیا قصہ"),
                               ("Dobara!", "दोबारा!", "دوبارہ!"), ("Ek Aur Din", "एक और दिन", "ایک اور دن")):
                if f"{self.title['roman']} {ro}".lower() not in taken:
                    self.title.update(roman=f"{self.title['roman']} {ro}", hi=f"{self.title['hi']} {hi}", ur=f"{self.title['ur']} {ur}")
                    break
            _TODAY_TITLES.add(self.title["roman"].lower())
            return
        self.title["roman"] = f"{self.title['roman']}: {add[0]}"
        if add[1]:
            self.title["hi"] = f"{self.title['hi']}: {add[1]}"
        if add[2]:
            self.title["ur"] = f"{self.title['ur']}: {add[2]}"
        _TODAY_TITLES.add(self.title["roman"].lower())

    def _slot(self, text, sc):
        """Dec 14: a moral / title written with slots ("पाँच {T}!") is filled like the spoken lines are; it used to
        reach the posting text raw ("پانچ {T}!" in the 14 Dec TikTok caption)."""
        try:
            return self.slots.fmt(text, sc) if "{" in (text or "") else text
        except (KeyError, ValueError, IndexError):
            return text

    def done(self):
        self.title = {k: rename(self._slot(v, 1 if k == "ur" else 0)) for k, v in self.title.items()}
        self._unique_title()
        self.moral = tuple(rename(self._slot(x, i)) for i, x in enumerate(self.moral))
        if getattr(self, "hook_line", None):
            self.hook_line = tuple(self._slot(x, i) for i, x in enumerate(self.hook_line))
        return {"title": self.title["roman"], "music": "playful", "seed": self.seed, "music_seed": 2024 + self.seed % 7,
                "scenes": self.scenes, "cast": CAST, "topic": f"munna-{self.category}-{self.seed % 10000}",
                "intro": False,  # Dec 13: no 3 s logo jingle before the story (viewers left in the first seconds)
                "munna": dict(category=self.category, title=self.title, moral=list(self.moral), kind=self.kind, thing=self.thing,
                              hook=list(getattr(self, "hook_line", ("", ""))), series=getattr(self, "series", None))}


# ====================================================================== little moments for the middle of long stories
# Narrator-led like the stories (owner, 9 Dec 2026): the narrator tells the moment, the child of each line acts it.
def _b_dance(s):
    return [N("थोड़े थक गए? चलो, एक छोटा सा डांस!", "تھوڑے تھک گئے؟ چلو، ایک چھوٹا سا ڈانس!", who="mama", act="dance"),
            N("मुन्ना और मामा नाचने लगे, ला ला ला!", "منا اور ماما ناچنے لگے، لا لا لا!", who="munna", act="dance")], dict(boost=True, fx=[[0.5, "stars", 0.5, 0.35]])


def _b_joke(s):
    return [N("तभी मामा ने एक जोक सुनाया।", "تبھی ماما نے ایک جوک سنایا۔", who="mama", act="nod"),
            N("हाथी ने कंप्यूटर क्यों नहीं लिया?", "ہاتھی نے کمپیوٹر کیوں نہیں لیا؟", who="mama", act="surprised"),
            N("मुन्ना ने पूछा, क्यों?", "منا نے پوچھا، کیوں؟", who="munna", act="surprised"),
            N("क्योंकि वो माउस से डरता है!", "کیونکہ وہ ماؤس سے ڈرتا ہے!", who="mama", act="laugh"),
            N("मुन्ना हँसते हँसते लोटपोट हो गई!", "منا ہنستے ہنستے لوٹ پوٹ ہو گئی!", who="munna", act="laugh")], {}


def _b_hands(s):
    return [N("मुन्ना को भूख लगी। वो सेब खाने चली।", "منا کو بھوک لگی۔ وہ سیب کھانے چلی۔", who="munna", act="jump"),
            K("रुको! पहले हाथ धोते हैं, साबुन से!", "رکو! پہلے ہاتھ دھوتے ہیں، صابن سے!", "nod"),
            N("साफ़ हाथ, स्वस्थ बच्चे! आप भी धोते हो ना?", "صاف ہاتھ، صحت مند بچے! آپ بھی دھوتے ہو نا؟", who="munna", act="clap")],\
        dict(props=[s.P("soap", 0.5, y=0.45, size=0.07, motion="float")])


def _b_breath(s):
    return [N("मुन्ना को थोड़ा डर लगने लगा।", "منا کو تھوڑا ڈر لگنے لگا۔", who="munna", act="sad"),
            N("मामा बोला, चलो गहरी साँस लें। अंदर... और बाहर।", "ماما بولا، چلو گہری سانس لیں۔ اندر... اور باہر۔", who="mama", act="nod"),
            N("अब मुन्ना को अच्छा लगा! आप भी करके देखो!", "اب منا کو اچھا لگا! آپ بھی کر کے دیکھو!", who="munna", act="laugh")], {}


def _b_count3(s):
    return [N("चलो, साथ में गिनें! एक, दो, तीन!", "چلو، ساتھ میں گنیں! ایک، دو، تین!", who="munna", act="wave"),
            N("तीन {T}! शाबाश!", "تین {T}! شاباش!", who="mama", act="clap")], \
        dict(props=[s.P(s.st.P(s.thing if s.thing else "ball", 0.5)["type"], x, y=0.55, size=0.07, color=s.thing_color, start=0.4 + i * 0.6, motion="bounce")
                    for i, x in enumerate((0.35, 0.5, 0.65))], sfx=[[0.4 + i * 0.6, "ding"] for i in range(3)])


def _b_colour(s):
    c = s.r.choice(sorted(COLORS))
    rang = {"red": ("लाल", "لال"), "blue": ("नीला", "نیلا"), "yellow": ("पीला", "پیلا"), "green": ("हरा", "ہرا"), "pink": ("गुलाबी", "گلابی")}[c]  # रंग is masculine
    return [N("मामा ने एक फूल दिखाया। ये किस रंग का है?", "ماما نے ایک پھول دکھایا۔ یہ کس رنگ کا ہے؟", who="mama", act="nod"),
            N(f"मुन्ना बोली, {rang[0]}!", f"منا بولی، {rang[1]}!", who="munna", act="jump"),
            N("बिल्कुल सही! आपने भी बताया ना?", "بالکل صحیح! آپ نے بھی بتایا نا؟", who="mama", act="clap")], \
        dict(props=[s.P("flower", 0.5, size=0.09, color=c)], text=[{"value": c.upper(), "start": 1.5, "end": 9, "color": c, "y": 0.2, "size": 0.12}])


def _b_kind(s):
    return [N("मुन्ना ने पूछा, तुम मेरे बेस्ट फ्रेंड क्यों हो?", "منا نے پوچھا، تم میرے بیسٹ فرینڈ کیوں ہو؟", who="munna", act="nod"),
            N("मामा हँसा, क्योंकि तुम सब कुछ शेयर करती हो!", "ماما ہنسا، کیونکہ تم سب کچھ شیئر کرتی ہو!", who="mama", act="laugh"),
            N("और मामा हमेशा मुन्ना की मदद करता है!", "اور ماما ہمیشہ منا کی مدد کرتا ہے!", who="munna", act="dance")], dict(fx=[[1.0, "hearts", 0.5, 0.4]])


def _b_wind(s):
    return [N("अचानक ज़ोर की हवा चली! वूऊऊ!", "اچانک زور کی ہوا چلی! ووو!"),
            N("मुन्ना डर गई, और मामा का हाथ पकड़ लिया।", "منا ڈر گئی، اور ماما کا ہاتھ پکڑ لیا۔", who="munna", act="surprised"),
            N("साथ रहो, तो कुछ नहीं होता!", "ساتھ رہو، تو کچھ نہیں ہوتا!", who="mama", act="nod")], dict(sfx=[[0.2, "whoosh"]])


BEATS = {"dance": _b_dance, "joke": _b_joke, "hands": _b_hands, "breath": _b_breath, "count3": _b_count3, "colour": _b_colour, "kind": _b_kind, "wind": _b_wind}


# ====================================================================== Shorts (15-20 s, one little story each)
# Narrator-led (owner, 9 Dec 2026): the narrator tells it, the child of each moment acts it. ~30-35 words + the hook.
def s_ball(s):
    """Problem solving: the ball is stuck in the tree."""
    c, (chi, cur) = s.color()
    s.category = "problem-solving"
    s.title = dict(roman="Ped Pe Atki Gend", hi="पेड़ पे अटकी गेंद", ur="پیڑ پہ اٹکی گیند", thumb="GEND KAHAN?")
    ball = s.P("ball", 0.62, y=0.3, size=0.11, color=c)
    s.add([N(f"मुन्ना की {chi} गेंद पेड़ पे अटक गई!", f"منا کی {cur} گیند پیڑ پہ اٹک گئی!", who="munna", act="surprised")],
          bg="garden", props=[ball], trans="none", cam={"zoom": [1.15, 1.02], "focus": [0.5, 0.6]}, trees=[0.62])
    s.add([N("मामा कूदा, फिर कूदा... पर गेंद ऊपर ही!", "ماما کودا، پھر کودا... پر گیند اوپر ہی!", who="mama", act="jump")],
          bg="garden", props=[ball], sfx=[[0.9, "boing"]], trees=[0.62])
    fall = s.P("ball", 0.62, y=[[0, 0.3], [1.6, 0.3], [2.2, 0.78]], size=0.11, color=c)
    s.add([N("फिर दोनों ने पेड़ हिलाया... धप्प! गेंद नीचे!", "پھر دونوں نے پیڑ ہلایا... دھپ! گیند نیچے!", who="mama", act="nod")],
          bg="garden", props=[fall], sfx=[[2.2, "drop"]], acts={"munna": [[1.8, "jump"]]}, trees=[0.62])
    s.moral = ("मिल के करो तो हर काम आसान!", "مل کے کرو تو ہر کام آسان!")
    s.add([N(*s.moral, who="munna", act="clap"), N("दोस्ती ज़िंदाबाद!", "دوستی زندہ باد!", who="mama", act="dance")], bg="garden",
          props=[s.P("ball", 0.5, size=0.11, color=c, motion="bounce")], fx=[[0.3, "confetti", 0.5, 0.3]], boost=True)


def s_apple(s):
    """Sharing: one apple, two friends."""
    s.category = "sharing"
    s.title = dict(roman="Ek Seb Do Dost", hi="एक सेब, दो दोस्त", ur="ایک سیب، دو دوست", thumb="EK SEB!")
    s.add([N("मुन्ना को भूख लगी थी।", "منا کو بھوک لگی تھی۔", who="munna", act="sad"),
           N("पर मामा के पास बस एक सेब था।", "پر ماما کے پاس بس ایک سیب تھا۔", who="mama", act="surprised")],
          bg=s.r.choice(["garden", "park"]), props=[s.P("apple", 0.62, size=0.1, color="red", held_by="mama")], trans="none",
          cam={"zoom": [1.12, 1.0], "focus": [0.5, 0.6]})
    s.add([N("मामा ने आधा सेब मुन्ना को दिया!", "ماما نے آدھا سیب منا کو دیا!", who="mama", act="nod"),
           N("मुन्ना उछल पड़ी!", "منا اچھل پڑی!", who="munna", act="jump")],
          props=[s.P("apple", 0.5, size=0.1, color="red", motion="spin")], fx=[[1.2, "sparkles", 0.5, 0.45]], sfx=[[1.0, "ding"]])
    s.moral = ("बाँट के खाने से मज़ा दुगना हो जाता है!", "بانٹ کے کھانے سے مزہ دگنا ہو جاتا ہے!")
    s.add([N("म्म्म! बहुत मीठा!", "ممم! بہت میٹھا!", who="munna", act="eat"), N(*s.moral, who="mama", act="laugh")],
          fx=[[0.4, "hearts", 0.5, 0.4]], boost=True)


def s_rainbow(s):
    """Magic: Munna's 'magic stick' and the rain."""
    s.category = "magic"
    s.title = dict(roman="Munna Ki Jadu Chhari", hi="मुन्ना की जादू की छड़ी", ur="منا کی جادو کی چھڑی", thumb="JADU!")
    s.add([N("बारिश में मामा उदास था।", "بارش میں ماما اداس تھا۔", who="mama", act="sad"),
           N("पर मुन्ना के पास थी जादू की छड़ी!", "پر منا کے پاس تھی جادو کی چھڑی!", who="munna", act="jump")],
          bg="rain", props=[s.P("star", 0.38, y=0.42, size=0.06, color="yellow", motion="spin")], trans="none",
          cam={"zoom": [1.12, 1.0], "focus": [0.5, 0.6]})
    s.add([M("आबरा का डाबरा! बारिश जाओ!", "آبرا کا ڈابرا! بارش جاؤ!", "spin"),
           N("मामा हँस पड़ा!", "ماما ہنس پڑا!", who="mama", act="laugh")], bg="rain",
          fx=[[0.8, "sparkles", 0.4, 0.4]], sfx=[[0.7, "twinkle"]])
    s.add([N("पर ये क्या? बारिश रुकी, और निकला इंद्रधनुष!", "پر یہ کیا؟ بارش رکی، اور نکلی قوسِ قزح!", who="munna", act="dance")], bg="meadow",
          props=[s.P("rainbow", 0.5, y=0.25, size=0.35, reveal_time=0.4)], fx=[[0.5, "stars", 0.5, 0.3]], sfx=[[0.4, "tada"]], boost=True)
    s.moral = ("उम्मीद कभी मत छोड़ो!", "امید کبھی مت چھوڑو!")
    s.add([N(*s.moral, who="mama", act="nod")], bg="meadow", fx=[[0.3, "hearts", 0.5, 0.4]])


def s_butterfly(s):
    """Animals and nature: the butterfly that liked Munna's bow."""
    s.category = "animals"
    s.title = dict(roman="Titli Ki Dost", hi="तितली की दोस्त", ur="تتلی کی دوست", thumb="TITLI!")
    fly = s.P("butterfly", [[0, 0.2], [2.5, 0.75], [5, 0.4]], y=0.35, size=0.07, color="purple", motion="float")
    s.add([N("बाग़ में एक तितली उड़ रही थी।", "باغ میں ایک تتلی اڑ رہی تھی۔", who="munna", act="surprised")],
          bg="garden", props=[fly], trans="none")
    s.add([N("मामा उसे पकड़ने भागा!", "ماما اسے پکڑنے بھاگا!", who="mama", act="jump"),
           M("नहीं मामा! उसे चोट लगेगी!", "نہیں ماما! اسے چوٹ لگے گی!", "shake")],
          bg="garden", props=[s.P("butterfly", 0.55, y=0.38, size=0.07, color="purple", motion="float")])
    s.add([N("और फिर? तितली ख़ुद मुन्ना के बो पे आ बैठी!", "اور پھر؟ تتلی خود منا کے بو پہ آ بیٹھی!", who="munna", act="dance")], bg="garden",
          props=[s.P("butterfly", 0.4, y=0.2, size=0.06, color="purple", motion="float")], fx=[[0.6, "hearts", 0.4, 0.3]], boost=True)
    s.moral = ("जानवरों को तंग मत करो, प्यार करो!", "جانوروں کو تنگ مت کرو، پیار کرو!")
    s.add([N(*s.moral, who="munna", act="nod")], bg="garden", fx=[[0.3, "sparkles", 0.5, 0.4]])


def s_stars(s):
    """Learning: counting stars at night, 1 to 5."""
    s.category = "counting"
    s.title = dict(roman="Chalo Taare Ginein", hi="चलो तारे गिनें", ur="چلو تارے گنیں", thumb="1 2 3 4 5")
    star = lambda x, y, t0: s.P("star", x, y=y, size=0.06, color="yellow", start=t0, motion="spin")
    s.add([N("मुन्ना को नींद नहीं आ रही थी।", "منا کو نیند نہیں آ رہی تھی۔", who="munna", act="sad"),
           N("तो मामा बोला, चलो तारे गिनें!", "تو ماما بولا، چلو تارے گنیں!", who="mama", act="jump")], bg="night", trans="none",
          cam={"zoom": [1.12, 1.0], "focus": [0.5, 0.6]})
    s.add([N("एक!", "ایک!", who="munna", act="wave"), N("दो!", "دو!", who="mama", act="wave"), N("तीन!", "تین!", who="munna", act="wave")], bg="night",
          props=[star(0.3, 0.18, 0.3), star(0.5, 0.12, 1.2), star(0.7, 0.2, 2.1)], sfx=[[0.3, "twinkle"], [1.2, "twinkle"], [2.1, "twinkle"]])
    s.add([N("चार!", "چار!", who="mama", act="wave"), N("और... पाँच!", "اور... پانچ!", who="munna", act="jump")], bg="night",
          props=[star(0.3, 0.18, 0), star(0.5, 0.12, 0), star(0.7, 0.2, 0), star(0.4, 0.28, 0.3), star(0.6, 0.3, 1.2)],
          text=[{"value": "5", "start": 1.2, "end": 9, "color": "#FFD23F", "y": 0.42, "size": 0.16}], fx=[[1.3, "sparkles", 0.5, 0.25]], boost=True)
    s.moral = ("पाँच तारे! अब गुड नाइट!", "پانچ تارے! اب گڈ نائٹ!")
    s.add([N(*s.moral, who="munna", act="sleep"), N("और दोनों मीठी नींद सो गए।", "اور دونوں میٹھی نیند سو گئے۔", who="mama", act="sleep")],
          bg="night", props=[s.P("moon", 0.75, y=0.12, size=0.1)])


def s_sorry(s):
    """Good manners: saying sorry (the block tower)."""
    s.category = "manners"
    s.title = dict(roman="Sorry Bolna Seekho", hi="सॉरी बोलना सीखो", ur="سوری بولنا سیکھو", thumb="SORRY!")
    tower = lambda end=None: [s.P("block", 0.45, y=y, size=0.08, color=c, label=l, end=end)
                              for y, c, l in ((0.62, "red", "A"), (0.54, "blue", "B"), (0.46, "yellow", "C"))]
    s.add([N("मुन्ना ने ऊँचा टावर बनाया!", "منا نے اونچا ٹاور بنایا!", who="munna", act="clap"),
           N("मामा देखने आया, और...", "ماما دیکھنے آیا، اور...", who="mama", act="walk")], bg="living", props=tower(), trans="none")
    s.add([N("धड़ाम! टावर गिर गया!", "دھڑام! ٹاور گر گیا!", who="munna", act="sad")], bg="living",
          props=tower(0.6), sfx=[[0.5, "drop"]], fx=[[0.5, "pop", 0.45, 0.6]])
    s.add([N("मामा बोला, सॉरी मुन्ना!", "ماما بولا، سوری منا!", who="mama", act="sad"),
           N("फिर दोनों ने और भी ऊँचा टावर बनाया!", "پھر دونوں نے اور بھی اونچا ٹاور بنایا!", who="mama", act="nod")], bg="living")
    s.moral = ("ग़लती हो तो सॉरी बोलो, और मदद करो!", "غلطی ہو تو سوری بولو، اور مدد کرو!")
    s.add([N(*s.moral, who="munna", act="jump")], bg="living",
          props=tower() + [s.P("block", 0.45, y=0.38, size=0.08, color="green", label="D")], fx=[[0.4, "confetti", 0.5, 0.3]], boost=True)


def s_balloons(s):
    """Learning colours with balloons."""
    s.category = "colours"
    s.title = dict(roman="Rang Birange Gubbare", hi="रंग बिरंगे गुब्बारे", ur="رنگ برنگے غبارے", thumb="RANG!")
    picks = s.r.sample(["red", "blue", "yellow", "green", "pink"], 3)
    bal = lambda c, x, t0=0: s.P("balloon", x, y=0.3, size=0.1, color=c, start=t0)
    s.add([N("मामा के पास तीन गुब्बारे थे। कौन कौन से रंग?", "ماما کے پاس تین غبارے تھے۔ کون کون سے رنگ؟", who="mama", act="jump")], bg="park", trans="none",
          props=[bal(c, x) for c, x in zip(picks, (0.35, 0.5, 0.65))])
    asks = [("ये कौन सा रंग है?", "یہ کون سا رنگ ہے؟"), ("और ये?", "اور یہ؟"), ("और ये वाला?", "اور یہ والا؟")]
    for (c, x), (q_hi, q_ur) in zip(zip(picks, (0.35, 0.5, 0.65)), asks):
        hi, ur = {"red": ("लाल", "لال"), "blue": ("नीला", "نیلا"), "yellow": ("पीला", "پیلا"), "green": ("हरा", "ہرا"), "pink": ("गुलाबी", "گلابی")}[c]  # रंग: masculine
        s.add([N(q_hi, q_ur, who="mama", act="nod"), N(f"{hi}!", f"{ur}!", who="munna", act="jump")], bg="park",
              props=[s.P("balloon", 0.5, y=0.3, size=0.13, color=c, motion="float")],
              text=[{"value": c.upper(), "start": 1.0, "end": 9, "color": c, "y": 0.18, "size": 0.12}], sfx=[[1.0, "ding"]])
    s.moral = ("शाबाश मुन्ना! और शाबाश आपको भी!", "شاباش منا! اور شاباش آپ کو بھی!")
    s.add([N(*s.moral, who="mama", act="clap")], bg="park", props=[bal(c, x) for c, x in zip(picks, (0.35, 0.5, 0.65))],
          fx=[[0.3, "confetti", 0.5, 0.3]], boost=True)


def s_umbrella(s):
    """Friendship: one umbrella in the rain."""
    s.category = "friendship"
    s.title = dict(roman="Ek Chhatri Do Dost", hi="एक छाता, दो दोस्त", ur="ایک چھتری، دو دوست", thumb="BARISH!")
    s.add([N("अचानक बारिश! मुन्ना के पास छाता नहीं था।", "اچانک بارش! منا کے پاس چھتری نہیں تھی۔", who="munna", act="surprised")],
          bg="rain", trans="none", sfx=[[0.2, "splash"]])
    s.add([N("मामा ने बुलाया, मेरे छाते में आओ!", "ماما نے بلایا، میری چھتری میں آؤ!", who="mama", act="wave"),
           N("पर छाता तो छोटा था!", "پر چھتری تو چھوٹی تھی!", who="munna", act="laugh")], bg="rain", pos=[0.42, 0.58],
          props=[s.P("umbrella", 0.5, y=0.3, size=0.16, color="yellow")])
    s.add([N("दोनों पास पास खड़े हुए, और दोनों सूखे!", "دونوں پاس پاس کھڑے ہوئے، اور دونوں سوکھے!", who="munna", act="dance")], bg="rain", pos=[0.45, 0.55],
          props=[s.P("umbrella", 0.5, y=0.3, size=0.16, color="yellow")], fx=[[0.6, "hearts", 0.5, 0.35]], boost=True)
    s.moral = ("सच्चे दोस्त मुश्किल में साथ देते हैं!", "سچے دوست مشکل میں ساتھ دیتے ہیں!")
    s.add([N(*s.moral, who="mama", act="nod")], bg="meadow", props=[s.P("rainbow", 0.5, y=0.25, size=0.35, reveal_time=0.3)], sfx=[[0.3, "tada"]])


SHORTS = {"ball": s_ball, "apple": s_apple, "rainbow": s_rainbow, "butterfly": s_butterfly, "stars": s_stars, "sorry": s_sorry,
          "balloons": s_balloons, "umbrella": s_umbrella}


# ====================================================================== main stories (2-3 min)
def m_treasure(s):
    """Mystery + counting: a treasure hunt from clue 1 to clue 3."""
    s.category = "treasure-hunt"
    s.title = dict(roman="Khazane Ki Talash", hi="ख़ज़ाने की तलाश", ur="خزانے کی تلاش", thumb="KHAZANA!")
    gift = s.P("gift", 0.5, size=0.14, color="red", motion="bounce")
    s.add([N("मुन्ना और मामा को मिला, एक बड़ा सा तोहफ़ा!", "منا اور ماما کو ملا، ایک بڑا سا تحفہ!", who="munna", act="surprised"),
           N("पर ये आया कहाँ से?", "پر یہ آیا کہاں سے؟", who="mama", act="surprised"),
           N(*SHORT_REWIND[0])],
          bg="park", props=[gift], trans="none", cam={"zoom": [1.15, 1.03], "focus": [0.5, 0.6]},
          fx=[[0.3, "stars", 0.5, 0.35]], sfx=[[0.2, "whoosh"]])
    s.title_card()  # Dec 13: the name goes on the first story scene (no 3 s card)
    clue = lambda n, x: s.P("block", x, size=0.09, color="yellow", label=str(n), motion="bounce")
    s.add([N("सुबह सुबह, मुन्ना को सोफ़े के नीचे एक पीला डिब्बा मिला।", "صبح صبح، منا کو صوفے کے نیچے ایک پیلا ڈبہ ملا۔", who="munna", act="surprised"),
           N("उस पे लिखा था, नंबर एक! अंदर थी एक चिट्ठी।", "اس پہ لکھا تھا، نمبر ایک! اندر تھی ایک چٹھی۔"),
           N("मामा ने पढ़ा: जहाँ ठंडी ठंडी चीज़ें रहती हैं!", "ماما نے پڑھا: جہاں ٹھنڈی ٹھنڈی چیزیں رہتی ہیں!", who="mama", act="nod")],
          bg="living", props=[clue(1, 0.5)])
    s.add([N("मुन्ना ने सोचा, बर्फ़? पहाड़? पेंगुइन?", "منا نے سوچا، برف؟ پہاڑ؟ پینگوئن؟", who="munna", act="laugh"),
           N("मामा हँस पड़ा। पेंगुइन के घर कैसे जाएँगे?", "ماما ہنس پڑا۔ پینگوئن کے گھر کیسے جائیں گے؟", who="mama", act="laugh")], bg="living")
    s.add([N("बच्चो, घर में सबसे ठंडी चीज़ कौन सी है?", "بچو، گھر میں سب سے ٹھنڈی چیز کون سی ہے؟", who="mama", act="nod"),
           M("फ़्रिज! चलो किचन में!", "فریج! چلو کچن میں!", "jump")], bg="living", sfx=[[1.4, "ding"]])
    s.add([N("किचन तक कितने क़दम हैं? चलो, साथ गिनते हैं!", "کچن تک کتنے قدم ہیں؟ چلو، ساتھ گنتے ہیں!"),
           N("एक, दो, तीन, चार, पाँच!", "ایک، دو، تین، چار، پانچ!", who="munna", act="walk"),
           N("पाँच क़दम! पहुँच गए!", "پانچ قدم! پہنچ گئے!", who="mama", act="jump")],
          bg="kitchen", text=[{"value": "5", "start": 3.0, "end": 9, "color": "#FF4D8B", "y": 0.2, "size": 0.12}])
    s.add([N("और फ़्रिज के पास मिला, डिब्बा नंबर दो!", "اور فریج کے پاس ملا، ڈبہ نمبر دو!", who="mama", act="jump"),
           N("इसमें लिखा था: जहाँ पेड़ पे चिड़िया गाती है!", "اس میں لکھا تھا: جہاں پیڑ پہ چڑیا گاتی ہے!", who="munna", act="nod"),
           N("एक डिब्बा, दो डिब्बे! अब तीसरा कहाँ होगा?", "ایک ڈبہ، دو ڈبے! اب تیسرا کہاں ہوگا؟", who="mama", act="surprised")],
          bg="kitchen", props=[clue(2, 0.5)], sfx=[[0.3, "ding"]])
    s.add([N("चिड़िया तो पेड़ पे रहती है!", "چڑیا تو پیڑ پہ رہتی ہے!", who="munna", act="surprised"),
           N("दोनों भागे, बग़ीचे वाले पेड़ की तरफ़!", "دونوں بھاگے، باغیچے والے پیڑ کی طرف!", who="mama", act="jump")], bg="kitchen",
          props=[s.P("bird", 0.5, y=0.25, size=0.07, color="sky", motion="float")])
    s.add([N("बग़ीचे में, बड़े से पेड़ के नीचे... कुछ नहीं था!", "باغیچے میں، بڑے سے پیڑ کے نیچے... کچھ نہیں تھا!", who="mama", act="sad"),
           N("तभी मुन्ना ने ऊपर देखा। वो रहा, नंबर तीन!", "تبھی منا نے اوپر دیکھا۔ وہ رہا، نمبر تین!", who="munna", act="surprised")],
          bg="garden", props=[s.P("block", 0.62, y=0.3, size=0.09, color="yellow", label="3")], trees=[0.62])
    s.add([K("मैं लंबा हूँ, मैं पकड़ता हूँ!", "میں لمبا ہوں، میں پکڑتا ہوں!", "jump"),
           N("मुन्ना हँसी। दोनों तो बराबर हैं!", "منا ہنسی۔ دونوں تو برابر ہیں!", who="munna", act="laugh"),
           N("तो दोनों ने मिल के कूदने की सोची!", "تو دونوں نے مل کے کودنے کی سوچی!", who="mama", act="laugh")],
          bg="garden", props=[s.P("block", 0.62, y=0.3, size=0.09, color="yellow", label="3")], sfx=[[1.0, "boing"]], trees=[0.62])
    s.add([N("एक, दो, तीन, और... कूदो!", "ایک، دو، تین، اور... کودو!")], bg="garden",
          props=[s.P("block", 0.62, y=[[0, 0.3], [1.6, 0.3], [2.2, 0.78]], size=0.09, color="yellow", label="3")], trees=[0.62],
          acts={"munna": [[1.2, "jump"]], "mama": [[1.2, "jump"]]}, sfx=[[2.2, "drop"]], fx=[[2.2, "stars", 0.55, 0.6]])
    s.add([N("आख़िरी चिट्ठी में लिखा था: पार्क में, झूले के पास!", "آخری چٹھی میں لکھا تھا: پارک میں، جھولے کے پاس!", who="munna", act="nod"),
           N("चलो! ख़ज़ाना इंतज़ार कर रहा है!", "چلو! خزانہ انتظار کر رہا ہے!", who="mama", act="walk")], bg="garden")
    s.add([N("और पार्क में, उन्हें वही बड़ा तोहफ़ा मिला।", "اور پارک میں، انہیں وہی بڑا تحفہ ملا۔"),
           N("मुन्ना बोली, तुम खोलो मामा!", "منا بولی، تم کھولو ماما!", who="munna", act="clap"),
           K("नहीं, साथ में खोलते हैं!", "نہیں، ساتھ میں کھولتے ہیں!", "nod")],
          bg="park", props=[gift], fx=[[2.5, "confetti", 0.5, 0.3]], sfx=[[2.4, "tada"]])
    s.add([N("अंदर थीं, उनकी दोस्ती की तस्वीरें!", "اندر تھیں، ان کی دوستی کی تصویریں!", who="munna", act="surprised"),
           N("और लिखा था: सबसे बड़ा ख़ज़ाना, सच्चा दोस्त!", "اور لکھا تھا: سب سے بڑا خزانہ، سچا دوست!", who="mama", act="laugh")],
          bg="park", props=[s.P("heart", 0.5, y=0.35, size=0.12, color="pink", motion="float")], fx=[[0.6, "hearts", 0.5, 0.4]], boost=True)
    s.moral = ("सच्चा दोस्त सबसे बड़ा ख़ज़ाना होता है!", "سچا دوست سب سے بڑا خزانہ ہوتا ہے!")
    s.add([N(*s.moral, who="munna", act="nod"), N("आपका सबसे अच्छा दोस्त कौन है? कमेंट में बताओ!", "آپ کا سب سے اچھا دوست کون ہے؟ کمنٹ میں بتاؤ!")],
          bg="park", fx=[[0.4, "hearts", 0.5, 0.45]], acts={"mama": [[0.5, "clap"]]})
    s.bye()


def m_puppy(s):
    """Animals + kindness: a lost puppy is taken home."""
    s.category = "animal-adventure"
    s.title = dict(roman="Bhoola Hua Pilla", hi="भूला हुआ पिल्ला", ur="بھولا ہوا پلا", thumb="PILLA KAHAN?")
    pup = lambda x, **k: s.P("dog", x, size=0.09, baby=True, **k)
    s.add([N("मुन्ना और मामा ने सुना, कोई रो रहा था!", "منا اور ماما نے سنا، کوئی رو رہا تھا!", who="munna", act="surprised"),
           N("आवाज़ झाड़ी के पीछे से आ रही थी!", "آواز جھاڑی کے پیچھے سے آ رہی تھی!", who="mama", act="surprised"),
           N(*SHORT_REWIND[0])],
          bg="park", trans="none", cam={"zoom": [1.15, 1.03], "focus": [0.5, 0.6]}, fx=[[0.3, "stars", 0.5, 0.35]], sfx=[[0.2, "whoosh"]])
    s.title_card()  # Dec 13: the name goes on the first story scene (no 3 s card)
    s.add([N("एक धूप वाले दिन, मुन्ना और मामा पार्क में खेल रहे थे।", "ایک دھوپ والے دن، منا اور ماما پارک میں کھیل رہے تھے۔"),
           N("मामा ने गेंद फेंकी...", "ماما نے گیند پھینکی...", who="mama", act="jump"),
           N("और मुन्ना ने झट से पकड़ ली!", "اور منا نے جھٹ سے پکڑ لی!", who="munna", act="jump")], bg="park",
          props=[s.P("ball", [[0, 0.65], [1.5, 0.35]], y=[[0, 0.6], [0.8, 0.4], [1.5, 0.6]], size=0.08, color="red")])
    s.add([N("तभी मुन्ना ने कुछ सुना। कोई रो रहा था!", "تبھی منا نے کچھ سنا۔ کوئی رو رہا تھا!", who="munna", act="surprised"),
           N("दोनों धीरे धीरे झाड़ी की तरफ़ गए।", "دونوں آہستہ آہستہ جھاڑی کی طرف گئے۔", who="mama", act="walk")], bg="park")
    s.add([N("झाड़ी के पीछे, एक छोटा सा पिल्ला बैठा था।", "جھاڑی کے پیچھے، ایک چھوٹا سا پلا بیٹھا تھا۔"),
           N("बेचारा रो रहा था। मुन्ना भी उदास हो गई।", "بےچارہ رو رہا تھا۔ منا بھی اداس ہو گئی۔", who="munna", act="sad"),
           K("लगता है ये अपना घर भूल गया है।", "لگتا ہے یہ اپنا گھر بھول گیا ہے۔", "sad")], bg="park", props=[pup(0.5)])
    s.add([M("डरो मत छोटू! हम तुम्हारा घर ढूँढेंगे!", "ڈرو مت چھوٹو! ہم تمہارا گھر ڈھونڈیں گے!", "nod"),
           N("फिर मामा ने उसे थोड़ा पानी पिलाया।", "پھر ماما نے اسے تھوڑا پانی پلایا۔", who="mama", act="nod")], bg="park", props=[pup(0.5)])
    s.add([N("पिल्ले ने पानी पिया, और ख़ुशी से पूँछ हिलाई!", "پلے نے پانی پیا، اور خوشی سے دم ہلائی!", who="munna", act="laugh"),
           N("देखो बच्चो, अब वो मुस्कुरा रहा है!", "دیکھو بچو، اب وہ مسکرا رہا ہے!")], bg="park", props=[pup(0.5)], fx=[[1.5, "hearts", 0.5, 0.5]])
    s.add([N("तभी मामा ने देखा, उसके गले में एक पट्टा था।", "تبھی ماما نے دیکھا، اس کے گلے میں ایک پٹہ تھا۔", who="mama", act="surprised"),
           N("उस पे लिखा था: नीला दरवाज़ा!", "اس پہ لکھا تھا: نیلا دروازہ!"),
           N("यानी उसके घर का दरवाज़ा नीला है!", "یعنی اس کے گھر کا دروازہ نیلا ہے!", who="munna", act="jump")], bg="park", props=[pup(0.5)])
    s.add([N("तो तीनों चल पड़े, गली की तरफ़!", "تو تینوں چل پڑے، گلی کی طرف!", who="mama", act="walk")], bg="park", props=[pup([[0, 0.5], [2.5, 1.2]])])
    s.add([N("गली में बहुत सारे दरवाज़े थे।", "گلی میں بہت سارے دروازے تھے۔"),
           N("ये लाल दरवाज़ा है। नीला नहीं!", "یہ لال دروازہ ہے۔ نیلا نہیں!", who="munna", act="shake"),
           N("ये हरा है। ये भी नहीं!", "یہ ہرا ہے۔ یہ بھی نہیں!", who="mama", act="shake")], bg="street", props=[pup(0.5)])
    s.add([N("चलते चलते मामा थक गया, और उदास हो गया।", "چلتے چلتے ماما تھک گیا، اور اداس ہو گیا۔", who="mama", act="sad"),
           M("हार नहीं मानते मामा! एक बार और!", "ہار نہیں مانتے ماما! ایک بار اور!", "nod")], bg="street", props=[pup(0.5)])
    s.add([N("तभी पिल्ला ज़ोर से भौंका, और भागने लगा!", "تبھی پلا زور سے بھونکا، اور بھاگنے لگا!"),
           N("मुन्ना उसके पीछे भागी। रुको छोटू!", "منا اس کے پیچھے بھاگی۔ رکو چھوٹو!", who="munna", act="walk")], bg="street",
          props=[pup([[0, 0.5], [2.0, 1.2]])], sfx=[[0.6, "boing"]])
    s.add([N("और वो देखो! नीला दरवाज़ा!", "اور وہ دیکھو! نیلا دروازہ!", who="mama", act="surprised"),
           N("पिल्ले ने ख़ुद अपना घर ढूँढ लिया था!", "پلے نے خود اپنا گھر ڈھونڈ لیا تھا!", who="munna", act="jump")], bg="garden", props=[pup(0.5)],
          fx=[[0.4, "stars", 0.5, 0.4]], sfx=[[0.3, "tada"]])
    s.add([N("पिल्ले के घरवाले बहुत ख़ुश हुए, और दोनों को शुक्रिया कहा।", "پلے کے گھر والے بہت خوش ہوئے، اور دونوں کو شکریہ کہا۔"),
           N("मुन्ना और मामा को भी बहुत ख़ुशी हुई!", "منا اور ماما کو بھی بہت خوشی ہوئی!", who="mama", act="laugh")],
          bg="garden", props=[pup(0.5)], fx=[[0.5, "hearts", 0.5, 0.45]], boost=True)
    s.add([N("मुन्ना ने हाथ हिलाया, बाय बाय छोटू!", "منا نے ہاتھ ہلایا، بائے بائے چھوٹو!", who="munna", act="wave"),
           K("अब कभी खोना मत!", "اب کبھی کھونا مت!", "wave")], bg="garden", props=[pup(0.5)])
    s.moral = ("जानवरों की मदद करो, और कभी हार मत मानो!", "جانوروں کی مدد کرو، اور کبھی ہار مت مانو!")
    s.add([N(*s.moral, who="munna", act="nod"), N("आपके पास कोई पालतू जानवर है? कमेंट में बताओ!", "آپ کے پاس کوئی پالتو جانور ہے؟ کمنٹ میں بتاؤ!")],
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


def series_on():
    try:
        return bool(json.load(open(os.path.join(ROOT, "config.json"))).get("shorts_series", True))
    except Exception:
        return True


def series_parts(n_shorts=2, today=None):
    """Owner (9 Dec 2026): "har scene ka alag part". The day's Shorts are the next parts of the running series story
    (Parts 1-2 one day, 3-4 the next), then the next story in bot/munna_series.ORDER. A second batch on the same day
    (Redo) makes the same parts again."""
    from . import munna_series as SR
    today = str(today or dt.date.today())
    rows = [r for r in _load(HISTORY, []) if str(r.get("story", "")).startswith("short:series:")]
    same = [r["story"].split(":", 1)[1] for r in rows if r.get("date") == today]
    if same:
        return same[:n_shorts]
    sid, n = None, 0
    if rows:
        _, _, sid, n = rows[-1]["story"].split(":")
        n = int(n)
    out = []
    while len(out) < n_shorts:
        if sid not in SR.SERIES or n >= len(SR.SERIES[sid]["parts"]):
            order = SR.ORDER
            sid = order[(order.index(sid) + 1) % len(order)] if sid in order else order[0]
            n = 0
        n += 1
        out.append(f"series:{sid}:{n}")
    return out


def plan_day(seed, n_shorts=2, today=None):
    today = today or dt.date.today()
    p = _plan_day(seed, n_shorts, today)
    if series_on():
        p["shorts"] = series_parts(n_shorts, today)
    return research_main(p, seed, today)


def research_main(p, seed, today):
    """Owner (13 Dec 2026): the day's main story follows the research (bot/munna_research.py: our own views a day per
    story kind + what is getting views this week in Hindi / Urdu kids cartoons). A weighted draw among the main
    stories not told recently, so the days still differ."""
    try:
        from . import munna_research as RS
        from . import munna_gen as G
        res = RS.refresh()
        r = random.Random(seed)
        used = recent(today=today)
        gm = [f"gen:{pt}:{t}" + (f":{r.choice(sorted(G.ANIMALS))}" if pt == "lost_animal" else "") for pt, (_, things) in G.MAIN_PATTERNS.items()
              for t in things]
        cands = [k for k in list(MAINS) + gm if "main:" + k not in used]
        pick = RS.pick_main(cands, seed, res)
        if pick:
            p["research_main"] = {"was": p.get("main"), "weight": RS.weight(pick, res)}
            p["main"] = pick
    except Exception as e:  # research is a help, never a reason to lose the day
        print("research skipped:", e)
    return p


def _plan_day(seed, n_shorts=2, today=None):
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


LONG_SHORTS = set()  # Dec 13: Shorts may run up to 35 s now (owner: micro comedy 20-35 s, learning Shorts 20-40 s); was {"tidy", "plant"}


def _long_short(key):
    return (key.split(":")[1] if key.startswith("gen:") else key) in LONG_SHORTS


def _pattern(key):
    return key.split(":")[1] if key.startswith("gen:") else key


def recent_patterns(days=PATTERN_COOLDOWN_DAYS, today=None):
    """Phase 21: story SHAPES told in the last days (not just exact stories): gift:balloon and gift:boat are the same
    story with another thing, so the same shape is not told again so soon when another one is free."""
    return {_pattern(s.split(":", 1)[1]) for s in recent(days, today) if ":" in s}


def random_plan(seed, n_shorts=2, today=None, avoid_patterns=()):
    from . import munna_gen as G
    r = random.Random(seed)
    used = recent(today=today)
    gm = [f"gen:{p}:{t}" + (f":{r.choice(sorted(G.ANIMALS))}" if p == "lost_animal" else "") for p, (_, things) in G.MAIN_PATTERNS.items() for t in things]
    gs = [f"gen:{p}:{t}" + (f":{r.choice(sorted(G.ANIMALS))}" if p in G.ANIMAL_SHORTS else "") for p, (_, things) in G.SHORT_PATTERNS.items()
          for t in things if p not in LONG_SHORTS]
    mains = [k for k in list(MAINS) + gm if "main:" + k not in used] or list(MAINS)
    shorts = [k for k in list(SHORTS) + gs if "short:" + k not in used] or list(SHORTS)
    r.shuffle(shorts)
    cool = recent_patterns(today=today)
    shorts.sort(key=lambda k: _pattern(k) in cool)  # stable: shapes not told lately first, still shuffled within
    out, pats = [], set(avoid_patterns)
    for k in shorts:  # every Short of the day a different kind of story (also against avoid_patterns)
        p = _pattern(k)
        if p not in pats:
            out.append(k); pats.add(p)
        if len(out) == n_shorts:
            break
    return {"main": r.choice(mains), "shorts": out, "from": "random"}


SHORT_MAX = 35.0  # seconds (Dec 13, owner: 20-35 s micro comedy, 20-40 s learning Shorts; was 21)
SHORT_SPEED = 4  # Shorts: every voice a little brisker (Dec 13: was 12%; at 35 s max the voices can sound natural again)


def _faster(rate, extra):
    try:
        return f"{int(str(rate).strip().rstrip('%')) + extra:+d}%"
    except ValueError:
        return rate


SHORT_REWIND = [("पर ये हुआ कैसे?", "پر یہ ہوا کیسے؟"), ("देखो, कैसे हुआ!", "دیکھو، کیسے ہوا!")]
_BUILD = {}  # Dec 13: set while the second story of a long video is built (its own title card)
MAIN_BONUS = True  # Dec 13 (owner: YouTube watch time): a main video is its story + a second, different story (4-5 min)


def bonus_key(seed, main_key, today=None):
    """A second main story for the same video: a story pattern different from the main one, not told recently."""
    from . import munna_gen as G
    r = random.Random(seed * 7 + 3)
    pat = main_key.split(":")[1] if main_key.startswith("gen:") else main_key
    used = recent(today=today)
    keys = [f"gen:{p}:{t}" + (f":{r.choice(sorted(G.ANIMALS))}" if p == "lost_animal" else "")
            for p, (_, things) in G.MAIN_PATTERNS.items() if p != pat and not (pat in ("puppy",) and p == "lost_animal")
            and not (pat == "treasure" and p == "treasure") for t in things]
    fresh = [k for k in keys if "main:" + k not in used] or keys
    return r.choice(sorted(fresh)) if fresh else None


def make(voice, seed, key, kind, _extra=None):
    _BUILD.clear()
    _BUILD["used"] = set()
    try:
        st = _make(voice, seed, key, kind, _extra)
    finally:
        used = _BUILD.pop("used", set())
    if kind != "main" or not MAIN_BONUS or key.startswith(("series:", "own:")) or os.environ.get("BUBU_NO_BONUS"):
        return st
    bk = bonus_key(seed, key)
    if not bk:
        return st
    try:
        _BUILD.update(bonus=True, used=used)
        b = _make(voice, seed + 7, bk, "main")
    except Exception as e:  # the main story alone is still a good video
        print("bonus story skipped:", bk, repr(e)[:160])
        return st
    finally:
        _BUILD.clear()
    # the first story's goodbye is replaced by the second story (it says goodbye at the very end)
    first = st["scenes"]
    if first and any(isinstance(e[2], dict) and any(e[2].get("hi", "") == rename(h) for h, _ in BYE) for e in first[-1].get("say", [])):
        first = first[:-1]
    sec = b["scenes"]
    tc = next((i for i, sc in enumerate(sec) if any(isinstance(e[2], dict) and "एक और मज़ेदार कहानी" in e[2].get("hi", "") for e in sc.get("say", []))), None)
    if tc:  # "and now, another story" comes first, then the second story's own exciting opening
        sec = [sec[tc]] + sec[:tc] + sec[tc + 1:]
    st["scenes"] = first + sec
    st["munna"]["bonus"] = {"key": bk, "title": b["munna"]["title"], "moral": b["munna"]["moral"]}
    return st


def _make(voice, seed, key, kind, _extra=None):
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
        if key.startswith("series:"):  # a part of a series story (bot/munna_series.py): "series:<id>:<part>"
            from . import munna_series as SR
            _, sid, n = key.split(":")
            s = Story(voice, seed, kind, SR.SERIES[sid].get("thing", "ball"))
            s.key = key
            SR.build(s, sid, int(n))
        elif key.startswith("gen:"):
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
    pat = key.split(":")[1] if key.startswith("gen:") else key
    from . import munna_gen as _G
    limit = 70.0 if pat in getattr(_G, "MINI_SHORTS", ()) else SHORT_MAX  # Dec 14: mini stories / games 40-70 s
    if kind == "short" and total > limit and _extra is None:
        print(f"short {key}: {total:.1f} s, telling it faster")
        return _make(voice, seed, key, kind, _extra=SHORT_SPEED + 10)
    st["munna"]["key"] = key
    st["topic"] = "munna-" + key.replace(":", "-").replace("gen-", "") + f"-{seed % 1000}"
    return st


_TODAY_TITLES = set()  # titles given in this run (two Shorts of one batch are compared before history is saved)


def recent_titles(days=TITLE_DAYS, today=None):
    today = today or dt.date.today()
    cut = str(today - dt.timedelta(days=days))
    return {str(r.get("title", "")).lower() for r in _load(HISTORY, []) if r.get("date", "") >= cut and r.get("title")} | _TODAY_TITLES


def line_prints(story):
    """Short fingerprints of every spoken line (Hindi), to see how much of a story repeats an earlier one."""
    import hashlib
    out = []
    for sc in story.get("scenes", []):
        for e in sc.get("say", []):
            if isinstance(e[2], dict) and e[2].get("hi"):
                t = _re.sub(r"\W+", " ", e[2]["hi"]).strip().lower()
                out.append(hashlib.sha1(t.encode()).hexdigest()[:8])
    return sorted(set(out))


def repeat_report(story, days=REPEAT_DAYS, today=None, limit=0.7):
    """-> None, or "x% of the lines were already said in <title> (<date>)" when a recent story shares more than
    limit of this story's lines (a reviewer note for the owner; the shape cooldown keeps this rare)."""
    mine = set(line_prints(story))
    if len(mine) < 4:
        return None
    today = today or dt.date.today()
    cut = str(today - dt.timedelta(days=days))
    worst = (0.0, None)
    m = story.get("munna", {})
    me = (f"{m.get('kind')}:{m.get('key')}", story.get("seed"))
    for r in _load(HISTORY, []):
        if (r.get("story"), r.get("seed")) == me:
            continue  # this very story (registered by the plan job)
        if r.get("date", "") >= cut and r.get("lines"):
            share = len(mine & set(r["lines"])) / len(mine)
            if share > worst[0]:
                worst = (share, r)
    if worst[0] > limit:
        return f"{worst[0]:.0%} of the spoken lines were already in '{worst[1].get('title')}' ({worst[1].get('date')})"
    return None


def register(story, today=None):
    rows = _load(HISTORY, [])
    m = story["munna"]
    rows.append({"date": str(today or dt.date.today()), "story": f"{m['kind']}:{m['key']}", "title": m["title"]["roman"], "seed": story["seed"],
                 "lines": line_prints(story)})
    if m.get("bonus"):  # the second story of the long video counts as told too
        rows.append({"date": str(today or dt.date.today()), "story": f"main:{m['bonus']['key']}", "title": m["bonus"]["title"]["roman"], "seed": story["seed"]})
    os.makedirs(os.path.dirname(HISTORY), exist_ok=True)
    json.dump(rows[-400:], open(HISTORY, "w"), ensure_ascii=False, indent=1)


# ====================================================================== posting text
def title(story, brand, kind):
    return rename(_title(story, brand, kind))


TITLE_EMOJI = {"manners": "😢", "sharing": "🤝", "counting": "🔢", "magic": "✨", "problem-solving": "😱", "friendship": "💖",
               "animals": "🐶", "colours": "🌈", "lost-and-found": "😱", "patience": "🌱", "good-habits": "🧹",
               "animal-adventure": "🐶", "treasure-hunt": "🗺️", "magic-adventure": "✨", "friendship-race": "🏁",
               "funny-ghost": "👻", "funny-mystery": "🕵️", "funny-animals": "🐼", "funny-magic": "✨", "funny-game": "🙈",
               "helping": "🤗", "healthy-food": "🥕", "funny-fair": "😂", "honesty": "🤔", "funny-twist": "😂", "mystery": "🕵️", "learning-game": "🎮"}


def _title(story, brand, kind):
    """9 Dec 2026 (views): short, emotional titles a parent can read at a glance, with the words parents search
    (Urdu / Hindi cartoon, kahani) instead of the same name three times in three scripts."""
    m = story["munna"]
    t = m["title"]
    e = TITLE_EMOJI.get(m.get("category", ""), "😂")
    # 13 Dec 2026 (research): YouTube's kids-content principles count keyword stuffing as low quality, so the title
    # says the story, the two names and "Cartoon" once; the searched words live in the description and tags.
    if kind == "main":
        return saga._fit([f"{t['roman']} {e} | Munna Aur Mama | Hindi Urdu Cartoon", f"{t['roman']} {e} | Munna Aur Mama"], 70)
    return saga._fit([f"{t['roman']} {e} | Munna Aur Mama #shorts", f"{t['roman']} {e} #shorts"], 70)


def description(story, brand, kind):
    return rename(_description(story, brand, kind))


CAT_TAGS = {  # Dec 11: a hashtag for what the story is, as parents search it
    "funny-ghost": ["#funnycartoon"], "funny-mystery": ["#funnycartoon", "#jasoos"],
    "funny-animals": ["#animalcartoon", "#funnycartoon"], "funny-magic": ["#jadui", "#magiccartoon"],
    "funny-game": ["#funnycartoon", "#chhupanchhupai"], "animal-adventure": ["#animalcartoon"], "magic-adventure": ["#jadui"],
    "treasure-hunt": ["#adventurecartoon"], "friendship-race": ["#dosti"], "friendship": ["#dosti"], "animals": ["#animalcartoon"],
}


def hashtags(story, brand, kind):
    """Owner (11 Dec 2026): trending hashtags. The first three show above the title, so they are the phrases parents
    are searching right now (YouTube's own search suggestions, data/keywords.json, refreshed daily by the growth
    workflow), then what the story is, then the series and our name. At most 12 (YouTube ignores a wall of tags)."""
    m = story["munna"]
    kw = _load(os.path.join(ROOT, "data", "keywords.json"), {})
    bad = ("song", "rhyme", "poem", "pashto", "koo koo", "network", "bollywood", "written", "baby", "babies", "new")
    good = ("cartoon", "kahani", "kahaniyan", "story")
    trend = []
    for k in kw.get("generic", []):
        k2 = k.lower()
        if k2.isascii() and any(g in k2 for g in good) and not any(b in k2 for b in bad) and len(k2.split()) <= 4:
            if kind != "main" or "short" not in k2:
                trend.append("#" + k2.replace(" ", ""))
    fam = {}  # take turns between the families (urdu ..., hindi ..., bachon ...) so one language does not take all
    for t in trend:
        fam.setdefault(t[1:5], []).append(t)
    trend = [f[i] for i in range(max(map(len, fam.values()), default=0)) for f in fam.values() if i < len(f)]
    lead = ["#shorts"] if kind != "main" else []
    base = ["#urducartoon", "#hindicartoon", "#bachonkikahani"]
    tags = lead + (trend[:3] or base) + CAT_TAGS.get(m.get("category", ""), []) + ["#munnaaurmama", "#" + brand.replace(" ", "").lower()] + \
        base + trend[3:6] + ["#kidsstories", "#moralstories", "#3dcartoon"]
    out, seen = [], set()
    for t in tags:
        if t not in seen:
            seen.add(t); out.append(t)
    return out[:12]


def _description(story, brand, kind):
    """The first two lines show in search and under the video: the hook question and the searched words first; the
    first three hashtags show above the title, so they are the searched ones (not our own name)."""
    m = story["munna"]
    t, moral = m["title"], m.get("moral") or ["", ""]
    hk = m.get("hook") if (m.get("hook") or [""])[0] else None
    if not hk:  # main stories have no teaser line: their cold open asks the question
        hk = ("आज की कहानी में देखो क्या हुआ!", "آج کی کہانی میں دیکھو کیا ہوا!") if kind == "main" else HOOK_ANY
    tag = " ".join(hashtags(story, brand, kind))
    head = (f"{hk[0]}\n{hk[1]}\n\n"
            f"💖 {t['roman']}: an Urdu / Hindi cartoon kahani for kids (bachon ki kahani) with Munna and Mama.\n"
            f"💖 {t['hi']} | {t['ur']}\n\n")
    if moral[0]:
        head += f"✨ सीख: {moral[0]}\n✨ سبق: {moral[1]}\n"
    bt = (m.get("bonus") or {}).get("title")
    if kind == "main" and bt:  # Dec 13: the second story of the video
        head += f"\n🎁 Bonus kahani: {bt['roman']} | {bt['hi']} | {bt['ur']}\n"
    if kind != "main":
        return f"{head}\n🔔 {brand} | سبسکرائب کریں!\n\n{tag}"
    return (head + "\n💬 कहानी कैसी लगी? कमेंट में बताओ! | کہانی کیسی لگی؟ کمنٹ میں بتاؤ!\n"
            f"🔔 {brand} को सब्सक्राइब करें | سبسکرائب کریں!\n\n{tag}")


IG_CAT_TAG = {"animal-adventure": "#animalcartoon", "animals": "#animalcartoon", "funny-animals": "#animalcartoon",
              "magic-adventure": "#jadui", "magic": "#jadui", "funny-magic": "#jadui", "friendship-race": "#dosti",
              "friendship": "#dosti", "helping": "#dosti", "sharing": "#dosti", "treasure-hunt": "#adventurecartoon",
              "counting": "#learningforkids", "healthy-food": "#healthyhabits", "good-habits": "#goodhabits",
              "manners": "#goodmanners", "patience": "#moralstories", "funny-ghost": "#funnycartoon",
              "funny-mystery": "#funnycartoon", "funny-game": "#funnycartoon", "problem-solving": "#moralstories",
              "lost-and-found": "#moralstories", "funny-fair": "#funnycartoon", "honesty": "#moralstories",
              "funny-twist": "#funnycartoon", "mystery": "#mysterystory", "learning-game": "#learningforkids"}


def platform_captions(story, brand, kind):
    """Dec 13 (owner: one master video, each platform its own text): ready captions for TikTok and Instagram from
    the same story. TikTok: hook, title, lesson, about 14 hashtags (search words + #fyp). Instagram: hook, title,
    lesson, a call to follow, exactly 5 hashtags (Instagram's limit per Reel since Dec 2025)."""
    m = story["munna"]
    t, moral = m["title"], m.get("moral") or ["", ""]
    hk = m.get("hook") if (m.get("hook") or [""])[0] else ("آج کی کہانی میں دیکھو کیا ہوا!", "")
    hook = hk[1] if len(hk) > 1 and hk[1] else hk[0]
    lesson = f"✨ سبق: {moral[1]}" if moral and moral[1] else ""
    base = f"{hook}\n{t['roman']} 💖 {t['ur']}\n\n{lesson}".strip()
    yt = [h for h in hashtags(story, brand, kind) if h.lower() not in ("#shorts",)]
    tk = []
    for h in yt[:9] + ["#fyp", "#foryou", "#cartoon", "#kidsstories", "#BubuToons"]:
        if h.lower() not in (x.lower() for x in tk):
            tk.append(h)
    ig = ["#urducartoon", "#hindicartoon", "#kidscartoon", "#bachonkikahani", IG_CAT_TAG.get(m.get("category"), "#moralstories")]
    tk = tk[:14] + (["#shorts"] if kind != "main" and "#shorts" not in (x.lower() for x in tk) else [])  # Phase 21: the studio writes the whole caption
    tiktok = f"{base}\n\n{' '.join(tk)}"
    insta = f"{base}\nFollow karein naye kartoon ke liye! 💖\n\n{' '.join(ig)}"
    # Phase 21: Facebook gets its own text too (Hindi + Urdu lesson, a follow line, a few relevant hashtags; the old
    # fallback added #kidssongs #nurseryrhymes to story videos, which do not match them)
    lesson_hi = f"✨ सीख: {moral[0]}" if moral and moral[0] else ""
    fbtags = ["#BubuToons", "#urducartoon", "#hindicartoon", "#kidscartoon", "#bachonkikahani", IG_CAT_TAG.get(m.get("category"), "#moralstories")]
    if kind != "main":
        fbtags.append("#reels")
    fb = f"{hook}\n{t['roman']} 💖 {t['hi']} | {t['ur']}\n\n{lesson_hi}\n{lesson}\n\n👶 Follow Bubu Toons: har din ek nayi kahani!\n\n{' '.join(dict.fromkeys(fbtags))}"
    return {"tiktok": rename(tiktok)[:2200], "instagram": rename(insta)[:2200], "facebook": rename(_re.sub(r"\n{3,}", "\n\n", fb))[:2200]}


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
    out = out[:30]
    for t in out:
        w = (t or "").split()
        if len(w) >= 4 and len(w) % 2 == 0 and w[:len(w) // 2] == w[len(w) // 2:]:
            t = " ".join(w[:len(w) // 2])  # "बच्चों की कहानी बच्चों की कहानी" -> once
        if t and t.lower() not in seen:
            seen.add(t.lower()); tags.append(t)
    return tags[:12]  # 13 Dec 2026: a short, relevant list (a wall of tags reads as keyword stuffing)


# ====================================================================== thumbnail: this video's own scene + the two + the title
THUMB_CAST = {"munna": os.path.join(ROOT, "docs", "cast", "thumb_churail.png"), "mama": os.path.join(ROOT, "docs", "cast", "thumb_kharoos.png")}


def _peak_time(story):
    """Seconds into the long video of the story's big moment (the first celebration after the cold open: tada or
    confetti), for the thumbnail's background; else the middle. The long video starts with a 3 s intro."""
    t0 = 3.0 if story.get("intro", True) else 0.0  # Dec 13: mains have no logo intro any more
    t, starts = t0, []
    for sc in story["scenes"]:
        starts.append((t, float(sc.get("duration", 3.0)), sc))
        t += float(sc.get("duration", 3.0))
    for i, (t0, d, sc) in enumerate(starts):
        if i >= 2 and (any(e[1] == "tada" for e in sc.get("sfx", [])) or any(e[1] in ("confetti", "stars") for e in sc.get("effects", []))):
            return t0 + d * 0.55
    return t0 + (t - t0) * 0.5


def story_thing(story):
    """The story's star object: the prop seen most in its scenes (a lost puppy, the kite, the star), with its colour."""
    import collections
    c = collections.Counter()
    for sc in story.get("scenes", []):
        for p in sc.get("props", []) or []:
            if p.get("type") and p.get("type") not in ("soap", "heart", "toybox"):
                c[(p["type"], p.get("color"), bool(p.get("baby")))] += 1
    if c:
        return c.most_common(1)[0][0]
    return ((story.get("munna") or {}).get("thing") or "ball", None, False)


THUMB_WORD_COLS = {"animal-adventure": "#FF8A00", "treasure-hunt": "#FFD000", "magic-adventure": "#B25BFF", "friendship-race": "#FF3D3D",
                   "magic": "#B25BFF", "animals": "#FF8A00", "helping": "#00B37A", "healthy-food": "#00B37A"}


def thumb(story, out_jpg, size=(1280, 720), video=None):
    """Every main video gets its own thumbnail (owner, 9 Dec; redesigned 13 Dec when YouTube views fell: every
    thumbnail looked the same, with ghostly blurred copies of the children behind them).
    - background: the place of the story's big moment, rendered clean in 3D without the children (falls back to a
      soft frame of the video, then to the official picture);
    - the story's own thing drawn big and glowing (the puppy, the kite, the star...);
    - the owner's own pictures of the girl and the boy, in one of three layouts chosen by the story, so two days in a
      row never look alike;
    - the story's big word on top (its colour follows the kind of story) and the title at the bottom."""
    import random
    import subprocess
    import sys
    import cairo
    sys.path.insert(0, os.path.join(ROOT, "studio"))
    import draw
    import engine
    W, H = size
    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)
    ctx = cairo.Context(surf)
    base = out_jpg.rsplit(".", 1)[0]
    bg_png = base + "_bg.png"
    got = False
    try:  # a clean 3D picture of the place (needs bpy: the GitHub finish job has it)
        import render3d
        raw = base + "_bd.png"
        render3d.backdrop(story, max(0.0, _peak_time(story) - (3.0 if story.get("intro", True) else 0.0)), raw, size=(W, H))
        r = subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", raw, "-vf",
                            "eq=saturation=1.45:contrast=1.08:brightness=0.03,colorbalance=rm=0.04:bm=-0.03,gblur=sigma=2.5", bg_png], capture_output=True)
        got = r.returncode == 0 and os.path.exists(bg_png)
    except Exception as e:  # no bpy here, or the render failed: the video frame
        print("thumb backdrop skipped:", repr(e)[:160])
    if not got and video and os.path.exists(video):
        r = subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-ss", f"{_peak_time(story):.2f}", "-i", video, "-frames:v", "1",
                            "-vf", f"scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},eq=saturation=1.3:brightness=0.02,gblur=sigma=9",
                            bg_png], capture_output=True)
        got = r.returncode == 0 and os.path.exists(bg_png)
    img = cairo.ImageSurface.create_from_png(bg_png if got else REFERENCE)
    iw, ih = img.get_width(), img.get_height()
    k = max(W / iw, H / ih)
    ctx.save(); ctx.scale(k, k); ctx.set_source_surface(img, -(iw * k - W) / 2 / k, -(ih * k - H) * 0.15 / k); ctx.paint(); ctx.restore()
    if got:
        r_ = random.Random(str(story.get("topic", "")) + str(story.get("seed", "")))
        layout = r_.randrange(3)
        # (child, centre x, height in H, tilt) and where the thing goes
        if layout == 0:
            kids, tx, ts = (("munna", 0.19, 1.18, -0.05), ("mama", 0.81, 1.18, 0.05)), 0.5, 0.42
        elif layout == 1:
            kids, tx, ts = (("mama", 0.93, 0.95, 0.08), ("munna", 0.24, 1.38, -0.04)), 0.64, 0.5
        else:
            kids, tx, ts = (("munna", 0.1, 0.95, -0.06), ("mama", 0.76, 1.38, 0.04)), 0.38, 0.5
        # a warm burst of light behind the thing
        g = cairo.RadialGradient(W * tx, H * 0.5, 0, W * tx, H * 0.5, H * 0.55)
        g.add_color_stop_rgba(0, 1, 0.97, 0.75, 0.85); g.add_color_stop_rgba(0.5, 1, 0.9, 0.55, 0.35); g.add_color_stop_rgba(1, 1, 0.9, 0.5, 0)
        ctx.rectangle(0, 0, W, H); ctx.set_source(g); ctx.fill()
        ctx.save()
        for a in range(16):  # soft rays
            ctx.move_to(W * tx, H * 0.5)
            ctx.arc(W * tx, H * 0.5, H * 0.75, a / 16 * 6.2832, (a + 0.45) / 16 * 6.2832)
            ctx.close_path()
        ctx.set_source_rgba(1, 1, 0.85, 0.14); ctx.fill(); ctx.restore()
        kind, color, baby = story_thing(story)
        try:  # drawn on its own sheet, then fitted into a box (every kind of thing is drawn at its own scale)
            import numpy as np
            S = 1024
            ps = cairo.ImageSurface(cairo.FORMAT_ARGB32, S, S)
            draw.draw_prop(cairo.Context(ps), kind, S / 2, S * 0.75, S * 0.35, 0.5, color or "red", {"baby": baby, "facing": 1})
            ps.flush()
            a = np.ndarray((S, S, 4), np.uint8, buffer=ps.get_data(), strides=(ps.get_stride(), 4, 1))[:, :, 3]
            ys, xs = np.nonzero(a > 10)
            if len(xs):
                x0, x1, y0, y1 = xs.min(), xs.max() + 1, ys.min(), ys.max() + 1
                box = H * ts * 1.15
                f = min(box / (x1 - x0), box / (y1 - y0))
                ctx.save(); ctx.translate(W * tx - (x0 + x1) / 2 * f, H * 0.52 - (y0 + y1) / 2 * f); ctx.scale(f, f)
                ctx.set_source_surface(ps, 0, 0); ctx.paint(); ctx.restore()
        except Exception as e:
            print("thumb thing skipped:", kind, repr(e)[:120])
        for key, cx, hk, tilt in kids:  # the owner's own pictures of the two, cut out, faces big
            c = cairo.ImageSurface.create_from_png(THUMB_CAST[key])
            cw, ch = c.get_width(), c.get_height()
            sc_ = (H * hk) / ch
            ctx.save(); ctx.translate(W * cx, H * (0.08 if hk > 1 else 0.3)); ctx.rotate(tilt); ctx.scale(sc_, sc_)
            ctx.set_source_surface(c, -cw / 2, 0); ctx.paint(); ctx.restore()
    # a soft dark band at the bottom so the words read on any phone
    g = cairo.LinearGradient(0, H * 0.6, 0, H)
    g.add_color_stop_rgba(0, 0, 0, 0, 0); g.add_color_stop_rgba(1, 0, 0, 0, 0.6)
    ctx.rectangle(0, H * 0.6, W, H * 0.4); ctx.set_source(g); ctx.fill()
    t = story["munna"]["title"]
    if got and t.get("thumb"):
        col = THUMB_WORD_COLS.get(story["munna"].get("category"), "#FF3D7F")
        engine.bubble_text(ctx, t["thumb"], W * 0.5, H * 0.15, H * 0.15, col, 1.0, max_w=W * 0.56)
    engine.bubble_text(ctx, t["roman"].upper(), W * 0.5, H * 0.87, H * 0.12, "#FFD23F", 1.0, max_w=W * 0.94)
    png = base + ".png"
    surf.write_to_png(png)
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", png, "-q:v", "2", out_jpg], check=True)
    return out_jpg


# ------------------------------------------------------------------ dashboard ("Kahani tool" card, docs/saga.json)
DASH_CAST = [("👧", "Munna", "a sweet 6-7 year old girl: long hair, pink bow and a pink flowery dress"),
             ("👦", "Mama", "a 9 year old boy, Munna's best friend: blue hoodie and jeans, always there to help")]
DASH_MAINS = {"lost_animal": ("🐶", "Lost animal", "bringing a lost baby animal home"),
              "treasure": ("🗺️", "Treasure hunt", "a map, clues and treasure at the end"),
              "wishes": ("✨", "Three wishes", "a magic thing, three wishes and real happiness"),
              "race": ("🏁", "The big race", "two friends race: friendship matters more than winning")}
DASH_SHORTS = {"lost": ("🔎", "Where did it go?", "something is lost: find it and learn where it belongs"), "share": ("🤝", "Me first!", "taking turns"),
               "count": ("🔢", "Let's count", "counting from 1 to 5"), "broken": ("🙏", "Sorry", "say sorry when you make a mistake"),
               "magic": ("🪄", "Magic", "a little magic"), "stuck": ("🌳", "Stuck up high", "solve it together"),
               "gift": ("🎁", "Surprise", "a gift for a friend"), "animal": ("🐷", "Hungry animal", "love for animals"),
               "plant": ("🌱", "A tiny seed", "patience pays off"), "tidy": ("🧹", "Cleanup race", "a good habit")}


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
