"""Saga: the Bubu Toons family story engine (Dec 2026).

Every video is a real story with a beginning, a middle and an end, made so that children AND their
parents watch it to the end:
  * a cold open (a flash of the funniest moment, then "how did this happen? let's go back...")
  * a family everyone knows: Bunty (6, naughty), Pari (8, smart elder sister), Dadi (forgetful, full of
    sayings), Abbu (lazy, loves food, terrible plans), Ammi (strict, counts "one... two..."), Mano the
    family cat, and an animal friend from the neighbourhood
  * a problem that grows three times, a funny suspect or a failed plan, a sad moment, a clever idea from
    the kids, a twist, a callback to the opening joke, a short moral said by a child, a question for the
    comments and a teaser for tomorrow
  * jokes for grown-ups (Abbu's "five minutes", Ammi's "one... two...", Dadi's glasses on her nose)
  * every character speaks with an own voice (Edge TTS), lips move with it, subtitles in Hindi + Urdu

The story is assembled from parts: genre x thing x place x guest x suspects x jokes x twist x ending x
lines (each line has several versions). That is billions of different stories (see variety()), and the
thing and genre of the day come from what is trending (docs/research.json, bot/trend_engine.VOCAB) and
what works on our own channel. Fully offline, no AI service, nothing posts without the owner's Approve.
"""
import datetime as dt
import json
import math
import os
import random

from . import cast as castmod
from . import narrate
from .narrate import L
from .trend_engine import VOCAB, heat as vocab_heat

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REGISTRY = os.path.join(ROOT, "data", "saga_topics.json")

# ------------------------------------------------------------------ the family
# Role keys: Bunty and Pari use the old "dudi"/"damdam" slots, so the channel intro, thumbnails and the
# rest of the pipeline show them without changes.
NAMES = {
    "dudi": ("बंटी", "بنٹی", "Bunty"), "damdam": ("परी", "پری", "Pari"), "dadi": ("दादी", "دادی", "Dadi"),
    "abbu": ("अब्बू", "ابو", "Abbu"), "ammi": ("अम्मी", "امی", "Ammi"), "mano": ("मानो", "مانو", "Mano"),
}
LOOKS = {
    "dudi": dict(kid=1, skin="#E8B48A", hair="spiky", hair_color="#2A1A12", shirt="#FF4D4D", pants="#2E4C9E", shoes="#FFD43B", pattern="star"),
    "damdam": dict(kid=1, skin="#F2C9A0", hair="ponytail", hair_color="#3B2A20", shirt="#B98CFF", dress=True, shoes="#FF6FAE", acc="clip", acc_color="#FFD43B"),
    "dadi": dict(grown=1, skin="#E8B48A", hair="bun", hair_color="#DCDCDC", shirt="#8E6CC9", pants="#F4F1EA", dupatta="#FFFFFF",
                 head_cover=True, glasses=True, wrinkles=True, stick=True, height=0.9, pattern="border"),
    "abbu": dict(grown=1, skin="#D9A273", hair="short", hair_color="#1E140E", shirt="#4AA3FF", pants="#F4F1EA", moustache=True, pattern="buttons"),
    "ammi": dict(grown=1, skin="#F2C9A0", hair="long", hair_color="#2B1B14", shirt="#3EC98A", pants="#FFF4C2", dupatta="#FF6FAE", pattern="border", height=0.96),
    "mano": dict(animal="cat", scale=0.62),  # a real-looking orange tabby (studio/animals.py)
}
KIDS = ("dudi", "damdam")
GROWN = ("dadi", "abbu", "ammi")
BABBLERS = ("mano", "pet")
STAGE_ORDER = ["dadi", "abbu", "damdam", "dudi", "ammi", "mano", "pet"]  # fixed left-to-right places on screen
GUESTS = {  # the neighbourhood animal friend of the day (role "pet")
    "golu": dict(kind="monkey", food=("केला", "کیلا", "banana"), sound="hihihi!"),
    "tommy": dict(kind="dog", food=("हड्डी वाला बिस्किट", "ہڈی والا بسکٹ", None), sound="woof woof!"),
    "moti": dict(kind="elephant", food=("गन्ना", "گنا", "carrot"), sound="paoo!"),
    "chuchu": dict(kind="chick", food=("दाना", "دانہ", None), sound="chuu chuu!"),
    "pinku": dict(kind="bunny", food=("गाजर", "گاجر", "carrot"), sound="hip hip!"),
    "bholu": dict(kind="bear", food=("शहद", "شہد", None), sound="hoo hoo!"),
    "cheeku": dict(kind="panda", food=("बाँस के पत्ते", "بانس کے پتے", None), sound="hum hum!"),
    "dino": dict(kind="dino", food=("हरे पत्ते", "ہرے پتے", None), sound="rawr rawr!"),
    "tappu": dict(kind="frog", food=("मीठी टॉफ़ी", "میٹھی ٹافی", None), sound="tarr tarr!"),
}
REAL_ANIMALS = {"dog": 0.66, "elephant": 0.9, "bear": 0.75, "panda": 0.72}  # drawn on four legs like the real animal
for _g in GUESTS:
    GUESTS[_g]["names"] = castmod.BY_KEY[_g]["names"]
    _k = GUESTS[_g]["kind"]
    GUESTS[_g]["look"] = dict(animal=_k, scale=REAL_ANIMALS[_k]) if _k in REAL_ANIMALS else dict(castmod.BY_KEY[_g]["look"])

VOICES = {  # studio-v2: every grown-up has a real voice of their own (Urdu voices read the Urdu line), and the kids'
    # voices are only lifted a little: the big pitch shifts were what made everybody sound like a robot.
    "narrator": dict(voice="hi-IN-SwaraNeural", rate="+5%", pitch="+0Hz", kid=1.0),
    "dudi": dict(voice="hi-IN-SwaraNeural", rate="+8%", pitch="+0Hz", kid=1.07),   # Bunty, 6 (cartoon boys are voiced by women)
    "damdam": dict(voice="ur-IN-GulNeural", script="ur", rate="+7%", pitch="+0Hz", kid=1.09),  # Pari, 8
    "dadi": dict(voice="ur-IN-GulNeural", script="ur", rate="-8%", pitch="-10Hz", kid=0.94),
    "abbu": dict(voice="ur-PK-AsadNeural", script="ur", rate="+3%", pitch="+0Hz", kid=1.0),
    "ammi": dict(voice="ur-PK-UzmaNeural", script="ur", rate="+5%", pitch="+0Hz", kid=1.0),
}

# 25 Dec 2026 (owner: realistic, smooth voices): a line's acting colours its voice a little: (rate %, pitch Hz, loudness LU)
# added to the speaker's own tuning. Happy jumps and surprises come out brighter and quicker, sad or sleepy lines slower,
# lower and softer, like a real child telling it. Empty here; a show fills it (bot/munna.py) so other shows stay as they were.
MOOD_VOICE = {}


def _shift(v, d, unit):
    try:
        x = int(round(float(str(v).replace(unit, "")) + d))
    except ValueError:
        return v
    return f"{x:+d}{unit}"


def mood_voice(prof, act, narrator=False):
    """The speaker's voice profile coloured by the line's act (MOOD_VOICE); the narrator only half as much."""
    m = MOOD_VOICE.get(act)
    if not m or prof is None:
        return prof
    k = 0.5 if narrator else 1.0
    p = dict(prof)
    p["rate"] = _shift(p.get("rate", "+0%"), m[0] * k, "%")
    p["pitch"] = _shift(p.get("pitch", "+0Hz"), m[1] * k, "Hz")
    if len(m) > 2 and m[2]:
        p["lufs"] = round(-17.0 + m[2] * k, 1)
    return p


FORMS = {  # words that change with the thing's gender: hi m, hi f, ur m, ur f
    "aa": ("ा", "ी", "ا", "ی"), "gaya": ("गया", "गई", "گیا", "گئی"), "naya": ("नया", "नई", "نیا", "نئی"),
    "hua": ("हुआ", "हुई", "ہوا", "ہوئی"), "aaya": ("आया", "आई", "آیا", "آئی"),
    "nanha": ("नन्हा", "नन्ही", "ننھا", "ننھی"), "nanhe": ("नन्हे", "नन्ही", "ننھے", "ننھی"),
    "liya": ("लिया", "ली", "لیا", "لی"), "diya": ("दिया", "दी", "دیا", "دی"), "yeh": ("ये", "ये", "یہ", "یہ"),
}
MORE_THINGS = {  # family things that are not in the trend vocabulary
    "cup": dict(kind="cup", colors=["pink", "blue"], en="Cup", roman="Cup", hi="कप", ur="کپ", g_hi="m", g_ur="m", group="home", words=[]),
    "umbrella": dict(kind="umbrella", colors=["yellow", "red"], en="Umbrella", roman="Chhatri", hi="छाता", ur="چھتری", g_hi="m", g_ur="f", group="home", words=["umbrella"]),
}


def thing_info(key):
    return VOCAB.get(key) or MORE_THINGS[key]


FLOAT = ("balloon", "kite", "bird", "butterfly", "plane", "bubble", "star", "cloud", "moon")


# ------------------------------------------------------------------ text helpers
class Slots:
    """Fills {B} {P} {D} {A} {M} {C} {G} {T} and the gender words in a line, for Hindi (0) and Urdu (1)."""

    def __init__(self, thing, guest=None, extra=None):
        V = thing_info(thing)
        self.v = [{}, {}]
        for sc in (0, 1):
            d = self.v[sc]
            for k, key in (("B", "dudi"), ("P", "damdam"), ("D", "dadi"), ("A", "abbu"), ("M", "ammi"), ("C", "mano")):
                d[k] = NAMES[key][sc]
            d["G"] = GUESTS[guest]["names"][sc] if guest else NAMES["mano"][sc]
            d["GF"] = GUESTS[guest]["food"][sc] if guest else ("मछली", "مچھلی")[sc]
            d["T"] = V["hi"] if sc == 0 else V["ur"]
            fem = (V["g_hi"] if sc == 0 else V["g_ur"]) == "f"
            for k, f in FORMS.items():
                d[k] = f[sc * 2 + (1 if fem else 0)]
        for k, (hi, ur) in (extra or {}).items():
            self.v[0][k], self.v[1][k] = hi, ur

    def set(self, k, hi, ur):
        self.v[0][k], self.v[1][k] = hi, ur

    def fmt(self, text, sc):
        return text.format_map(self.v[sc])


def _x(v):
    return v if isinstance(v, (int, float)) else v[-1][1]


# ------------------------------------------------------------------ the stager: lines -> scene dicts
class Stage:
    def __init__(self, voice, rnd, slots, bg, guest=None, route=None):
        self.v, self.r, self.s, self.bg, self.guest = voice, rnd, slots, bg, guest
        self.narrow = False  # Shorts are vertical: keep everybody near the middle
        self.route = route or [bg]
        self.n_default = 0  # scenes that used the story's own place (to know when to move on)
        self.last_bg, self.last_x = None, {}

    def _place(self):
        every = 2 if self.narrow else 3
        k = (self.n_default // every) % len(self.route)
        self.n_default += 1
        return self.route[k]

    def P(self, kind, x, y=None, size=0.14, color=None, start=0.0, end=None, motion=None, **kw):
        p = {"type": kind, "x": x, "size": size, "start": start}
        if color:
            p["color"] = color
        if y is not None:
            p["y"] = y
        elif kind in FLOAT:
            p["y"], p["motion"] = 0.45, "float"
        if end is not None:
            p["end"] = end
        if motion:
            p["motion"] = motion
        p.update(kw)
        return p

    def scene(self, lines, who=None, bg=None, props=(), fx=(), sfx=(), cam=None, text=None, pos=None, acts=None,
              trans="iris", start=0.3, gap=0.09, pad=0.45, boost=False, min_d=2.4):  # Dec 8: less dead air between lines
        """lines: (who, hindi, urdu[, action]) -- who 'N' = narrator; a pet's line is (who, 'meow!')."""
        if who is None:
            who = []
            for ln in lines:
                if ln[0] != "N" and ln[0] not in who:
                    who.append(ln[0])
            who = who or ["dudi", "damdam"]
        who = list(who)[:5]
        if pos is None:  # studio-v2: everybody keeps the same left-to-right order in every scene (no swapping sides)
            who = sorted(who, key=lambda w: STAGE_ORDER.index(w) if w in STAGE_ORDER else len(STAGE_ORDER))
            n = len(who)
            lo, span = (0.3, 0.4) if self.narrow else (0.18, 0.64)
            pos = [0.5] if n == 1 else [lo + k * (span / (n - 1)) for k in range(n)]
        bg = bg or self._place()
        new_place = bg != self.last_bg
        sc = {"duration": 3.0, "background": bg, "say": [], "sfx": [list(e) for e in sfx], "effects": [list(e) for e in fx],
              "props": [dict(p) for p in props], "transition": trans if (new_place or trans == "none") else "none", "characters": {}}
        kf = {}  # characters standing still (a plain x): we move them around ourselves
        for i, (w, x) in enumerate(zip(who, pos)):
            ch = {"x": x, "facing": 1 if _x(x) < 0.5 else -1, "actions": [[0, "idle"]],
                  "depth": 2 if w in KIDS else (1 if w in BABBLERS else 0)}
            if w in BABBLERS:
                ch["size"] = 0.8
            sc["characters"][w] = ch
            if isinstance(x, (int, float)):
                if w not in self.last_x and not new_place and self.last_bg is not None:  # joins a scene already going: walks in
                    x0 = -0.18 if x < 0.5 else 1.18
                    t1 = round(1.1 + 0.25 * i + abs(x - x0) * 0.5, 2)
                    kf[w] = [[0, x0], [t1, x]]
                    ch["actions"] = [[0, "walk"], [t1, "idle"]]
                    ch["facing"] = [[0, 1 if x0 < x else -1], [t1, ch["facing"]]]
                elif w in self.last_x and not new_place and abs(self.last_x[w] - x) > 0.04:  # same place: walk from where they stood to the new spot
                    x0 = self.last_x[w]
                    t1 = round(0.4 + abs(x - x0) * 2.2, 2)
                    kf[w] = [[0, x0], [t1, x]]
                    ch["actions"] = [[0, "walk"], [t1, "idle"]]
                    ch["facing"] = [[0, 1 if x0 < x else -1], [t1, ch["facing"]]]
                else:
                    kf[w] = [[0, x]]
        for w, a in (acts or {}).items():
            if w in sc["characters"]:
                a = [[e[0], ("wave" if e[1] == "hop" and w not in BABBLERS else e[1])] + list(e[2:]) for e in a]  # people don't hop in place
                if w in kf and len(kf[w]) > 1:  # keep the walk-in, start their acting after it
                    a = [[max(e[0], kf[w][-1][0]), e[1]] for e in a]
                sc["characters"][w]["actions"] += a
        if kf and any(len(v) > 1 for v in kf.values()):
            start = max(start, min(0.8, max(v[-1][0] for v in kf.values()) * 0.45))
        t = start
        punch = None
        for ln in lines:
            w = ln[0]
            act = ln[3] if len(ln) > 3 else None
            if w in BABBLERS or len(ln) == 2 or ln[2] is None:
                sc["say"].append([round(t, 2), w, ln[1]])
                d = 0.35 + 0.28 * len(ln[1].split())
            else:
                line = L(self.s.fmt(ln[1], 0), self.s.fmt(ln[2], 1))
                wav, d = self.v.make(line, mood_voice(VOICES.get("narrator" if w == "N" else w), act, w == "N"))
                info = dict(line, wav=wav, dur=round(d, 2))
                if w == "N" and len(ln) > 4 and ln[4]:  # 9 Dec 2026 (owner): the narrator tells it, this character acts it
                    info["actor"] = ln[4]
                sc["say"].append([round(t, 2), "narrator" if w == "N" else w, info])
                if w == "N" and len(ln) > 4 and ln[4]:
                    w = ln[4]
            if False:  # studio-v2: no random little walks while talking (owner: they keep moving back and forth)
                cur = kf[w][-1][1]
                if t > kf[w][-1][0] + 0.2:
                    tgt = min(0.85, max(0.15, cur + (0.06 if cur < 0.5 else -0.06) * self.r.choice((1, 1, -1))))
                    kf[w] += [[round(t, 2), cur], [round(t + 0.6, 2), round(tgt, 3)]]
                    sc["characters"][w]["actions"] += [[round(t, 2), "walk"], [round(t + 0.6, 2), "idle"]]
            if act in ("surprised", "laugh", "shake") and w in sc["characters"] and punch is None:
                punch = (round(t, 2), w, act)  # the funniest moment of the scene gets a comic zoom + sound
            if act and w in sc["characters"]:
                if act == "hop" and w not in BABBLERS:
                    act = "wave"
                sc["characters"][w]["actions"].append([round(t, 2), act])
                if act == "proud":  # 22 Dec: the folded arms stay for the whole line (and a moment after)
                    sc["characters"][w]["actions"].append([round(t + d + 0.4, 2), "idle"])
                elif act not in ("laugh", "sad", "sleep", "dance", "shiver", "eat"):
                    sc["characters"][w]["actions"].append([round(t + min(d, 1.4), 2), "idle"])
            t += d + gap
        for w, ch in sc["characters"].items():
            ch["actions"] = sorted(ch["actions"], key=lambda a: a[0])
            if w in kf and len(kf[w]) > 1:
                ch["x"] = kf[w]
        self.last_bg = bg
        self.last_x = {w: (kf[w][-1][1] if w in kf else _x(ch["x"])) for w, ch in sc["characters"].items()}
        if cam is not None:
            sc["camera"] = cam
        elif punch is not None:
            pt, pw, pa = punch
            fx_ = kf[pw][-1][1] if pw in kf else _x(sc["characters"][pw]["x"])
            fx_ = round(0.5 + (fx_ - 0.5) * (0.5 if self.narrow else 1.0), 3)
            sc["camera"] = {"zoom": [[0, 1.0], [pt, 1.0], [pt + 0.5, 1.16], [pt + 1.8, 1.16], [pt + 2.5, 1.0]], "focus": [0.5, 0.58],  # Dec 8: smooth, not a jolt
                            "focus_x": [[0, 0.5], [pt, 0.5], [pt + 0.5, fx_], [pt + 1.8, fx_], [pt + 2.5, 0.5]]}
            sc["sfx"].append([pt, {"surprised": "shock", "laugh": "giggle", "shake": "slide"}[pa], 0.8])  # 9 Dec: comic shock / giggle
        else:
            z = self.r.choice(([1.0, 1.07], [1.08, 1.0], [1.02, 1.1]))
            sc["camera"] = {"zoom": z, "focus": [0.5, 0.62]}
        if text:
            sc["text"] = text
        if boost:
            sc["music_boost"] = True
        sc["duration"] = round(max(t - gap + pad, min_d), 2)
        sc["_narrated"] = True
        return sc


def babble_sound(key):
    return GUESTS[key]["sound"] if key in GUESTS else "meow!"


# ------------------------------------------------------------------ jokes for the whole family (shared pools)
DADI_SAYINGS = [
    ("हमारे ज़माने में तो बच्चे एक गेंद से पूरा दिन खेलते थे, और वो भी बिना बैटरी के!", "ہمارے زمانے میں تو بچے ایک گیند سے پورا دن کھیلتے تھے، اور وہ بھی بغیر بیٹری کے!"),
    ("सब्र का फल मीठा होता है... और दादी का हलवा उससे भी मीठा!", "صبر کا پھل میٹھا ہوتا ہے... اور دادی کا حلوہ اس سے بھی میٹھا!"),
    ("जल्दी का काम शैतान का! पहले सोचो, फिर करो!", "جلدی کا کام شیطان کا! پہلے سوچو، پھر کرو!"),
    ("दादी के पास हर मुश्किल का नुस्ख़ा है... और वो नुस्ख़ा है अदरक वाली चाय!", "دادی کے پاس ہر مشکل کا نسخہ ہے... اور وہ نسخہ ہے ادرک والی چائے!"),
    ("तुम्हारे अब्बू भी बचपन में यही करते थे, फिर मैं उनके कान खींचती थी!", "تمہارے ابو بھی بچپن میں یہی کرتے تھے، پھر میں ان کے کان کھینچتی تھی!"),
    ("मैं बूढ़ी हूँ, पर मेरी आँखें अभी भी बाज़ जैसी हैं! ...ये मानो है या तकिया?", "میں بوڑھی ہوں، پر میری آنکھیں ابھی بھی باز جیسی ہیں! ...یہ مانو ہے یا تکیہ؟"),
    ("ज़्यादा मीठा खाओगे तो दाँतों में कीड़े पार्टी करेंगे!", "زیادہ میٹھا کھاؤ گے تو دانتوں میں کیڑے پارٹی کریں گے!"),
    ("आजकल के बच्चे! हम तो पेड़ पे चढ़ के आम तोड़ते थे!", "آج کل کے بچے! ہم تو پیڑ پہ چڑھ کے آم توڑتے تھے!"),
    ("एक और एक ग्यारह होते हैं, बच्चो! मिलकर करो!", "ایک اور ایک گیارہ ہوتے ہیں، بچو! مل کر کرو!"),
    ("जो बच्चा दादी की बात माने, उसको मिलती है डबल मिठाई!", "جو بچہ دادی کی بات مانے، اس کو ملتی ہے ڈبل مٹھائی!"),
    ("बेटा, किताबें पढ़ो... मोबाइल में तो बस आँखें ख़राब होती हैं!", "بیٹا، کتابیں پڑھو... موبائل میں تو بس آنکھیں خراب ہوتی ہیں!"),
    ("मेरे घुटनों में दर्द है... पर हलवा बनाने में बिल्कुल नहीं!", "میرے گھٹنوں میں درد ہے... پر حلوہ بنانے میں بالکل نہیں!"),
    ("तुम्हारे दादा कहते थे: हँसते रहो, दुनिया अपने आप ठीक हो जाती है!", "تمہارے دادا کہتے تھے: ہنستے رہو، دنیا اپنے آپ ٹھیک ہو جاتی ہے!"),
    ("आजकल के बच्चे चार क़दम चल के थक जाते हैं! मैं तो रोज़ दो किलोमीटर चलती थी... बस स्टॉप तक!", "آج کل کے بچے چار قدم چل کے تھک جاتے ہیں! میں تو روز دو کلومیٹر چلتی تھی... بس اسٹاپ تک!"),
]
ABBU_JOKES = [  # [(who, hi, ur, act), ...]
    [("abbu", "बस पाँच मिनट के लिए आँख बंद कर रहा हूँ...", "بس پانچ منٹ کے لیے آنکھ بند کر رہا ہوں...", "sleep"),
     ("N", "और अब्बू के पाँच मिनट... पूरे दो घंटे के होते हैं!", "اور ابو کے پانچ منٹ... پورے دو گھنٹے کے ہوتے ہیں!")],
    [("abbu", "जब मैं तुम्हारी उम्र का था, मैं क्लास में फ़र्स्ट आता था!", "جب میں تمہاری عمر کا تھا، میں کلاس میں فرسٹ آتا تھا!", "nod"),
     ("dadi", "झूठ! ये तो तीन बार फ़ेल हुआ था!", "جھوٹ! یہ تو تین بار فیل ہوا تھا!", "laugh")],
    [("abbu", "मेरे पास एक एक्सपर्ट प्लान है!", "میرے پاس ایک ایکسپرٹ پلان ہے!", "jump"),
     ("ammi", "पिछले एक्सपर्ट प्लान में पूरे किचन में पानी भर गया था!", "پچھلے ایکسپرٹ پلان میں پورے کچن میں پانی بھر گیا تھا!", "shake")],
    [("abbu", "कोई बात नहीं, अब्बू हैं ना! अब्बू सब ठीक कर देंगे!", "کوئی بات نہیں، ابو ہیں نا! ابو سب ٹھیک کر دیں گے!", "nod"),
     ("N", "और फिर... अब्बू ने सब कुछ और ख़राब कर दिया!", "اور پھر... ابو نے سب کچھ اور خراب کر دیا!")],
    [("abbu", "बेटा, पढ़ाई बहुत ज़रूरी है... पर पहले चाय और समोसे!", "بیٹا، پڑھائی بہت ضروری ہے... پر پہلے چائے اور سموسے!", "laugh")],
    [("abbu", "मैं डाइट पे हूँ! बस एक समोसा... दो... अच्छा, तीन!", "میں ڈائٹ پہ ہوں! بس ایک سموسہ... دو... اچھا، تین!", "eat"),
     ("ammi", "ये कौन सी डाइट है? समोसा डाइट?", "یہ کون سی ڈائٹ ہے؟ سموسہ ڈائٹ؟", "laugh")],
    [("abbu", "रिमोट कहाँ है? मैच शुरू होने वाला है!", "ریموٹ کہاں ہے؟ میچ شروع ہونے والا ہے!", "surprised"),
     ("dudi", "अब्बू... रिमोट आपके हाथ में है!", "ابو... ریموٹ آپ کے ہاتھ میں ہے!", "laugh")],
    [("abbu", "इस घर का बॉस कौन है? मैं!", "اس گھر کا باس کون ہے؟ میں!", "dance"), ("ammi", "अच्छा?", "اچھا؟", "nod"),
     ("abbu", "...अम्मी की इजाज़त से!", "...امی کی اجازت سے!", "shake")],
]
AMMI_JOKES = [
    [("ammi", "मैं गिनती गिन रही हूँ... एक... दो...", "میں گنتی گن رہی ہوں... ایک... دو...", "nod"),
     ("N", "और ढाई से पहले, सब लाइन में खड़े थे!", "اور ڈھائی سے پہلے، سب لائن میں کھڑے تھے!")],
    [("ammi", "तुम दोनों फिर लड़ रहे हो? मेरे तो जैसे दस हाथ हैं ना!", "تم دونوں پھر لڑ رہے ہو؟ میرے تو جیسے دس ہاتھ ہیں نا!", "shake")],
    [("ammi", "पूरे घर में मेरी बात सुनता कौन है? सिर्फ़ मानो!", "پورے گھر میں میری بات سنتا کون ہے؟ صرف مانو!", "shake"), ("mano", "meow!")],
    [("ammi", "एक बार और 'भूख लगी है' बोला, तो पूरी लौकी की सब्ज़ी खिलाऊँगी!", "ایک بار اور 'بھوک لگی ہے' بولا، تو پوری لوکی کی سبزی کھلاؤں گی!", "shake"),
     ("dudi", "...भूख नहीं लगी, अम्मी!", "...بھوک نہیں لگی، امی!", "nod")],
    [("ammi", "मेरे सर के पीछे भी आँखें हैं! मुझे सब दिखता है!", "میرے سر کے پیچھے بھی آنکھیں ہیں! مجھے سب دکھتا ہے!", "nod"),
     ("N", "आज तक कोई नहीं जान पाया... अम्मी को सब पता कैसे चलता है!", "آج تک کوئی نہیں جان پایا... امی کو سب پتا کیسے چلتا ہے!")],
]
CLIFFS = [
    ("कल क्या होगा? अब्बू ने एक बड़ा सरप्राइज़ छुपा रखा है... देखना मत भूलना!", "کل کیا ہوگا؟ ابو نے ایک بڑا سرپرائز چھپا رکھا ہے... دیکھنا مت بھولنا!"),
    ("पर रुको! ये खिड़की पे किसकी परछाईं है? जानने के लिए, अगली कहानी देखना!", "پر رکو! یہ کھڑکی پہ کس کی پرچھائیں ہے؟ جاننے کے لیے، اگلی کہانی دیکھنا!"),
    ("और कल? कल दादी के पुराने संदूक से कुछ अजीब निकलने वाला है!", "اور کل؟ کل دادی کے پرانے صندوق سے کچھ عجیب نکلنے والا ہے!"),
    ("अगली बार: मानो ग़ायब! पूरा घर ढूँढेगा... पर मानो मिलेगी कहाँ?", "اگلی بار: مانو غائب! پورا گھر ڈھونڈے گا... پر مانو ملے گی کہاں؟"),
    ("कल बंटी और परी का एक नया मिशन है... और इस बार अब्बू भी साथ हैं!", "کل بنٹی اور پری کا ایک نیا مشن ہے... اور اس بار ابو بھی ساتھ ہیں!"),
    ("पर अम्मी के बटुए में वो चिट्ठी किसकी थी? अगली कहानी में पता चलेगा!", "پر امی کے بٹوے میں وہ چٹھی کس کی تھی؟ اگلی کہانی میں پتا چلے گا!"),
    ("अगली कहानी में: दादी जा रही हैं गाँव... पर उनका सूटकेस इतना भारी क्यों है?", "اگلی کہانی میں: دادی جا رہی ہیں گاؤں... پر ان کا سوٹ کیس اتنا بھاری کیوں ہے؟"),
    ("कल अब्बू खाना बनाएँगे! ...घर बचेगा या नहीं? देखना ज़रूर!", "کل ابو کھانا بنائیں گے! ...گھر بچے گا یا نہیں؟ دیکھنا ضرور!"),
    ("और अगली बार? बंटी का पहला दिन... नए स्कूल में!", "اور اگلی بار؟ بنٹی کا پہلا دن... نئے اسکول میں!"),
    ("कल मानो को एक नया दोस्त मिलेगा... पर वो दोस्त है कौन?", "کل مانو کو ایک نیا دوست ملے گا... پر وہ دوست ہے کون؟"),
]
BYE = [("बाय बाय बच्चो! चैनल को सब्सक्राइब करना, और घंटी भी दबाना!", "بائے بائے بچو! چینل کو سبسکرائب کرنا، اور گھنٹی بھی دبانا!"),
       ("कहानी अच्छी लगी तो लाइक करो, और अम्मी अब्बू को भी दिखाओ!", "کہانی اچھی لگی تو لائک کرو، اور امی ابو کو بھی دکھاؤ!")]
REWIND = [("रुको रुको! ये सब हुआ कैसे? चलो, थोड़ा पीछे चलते हैं...", "رکو رکو! یہ سب ہوا کیسے؟ چلو، تھوڑا پیچھے چلتے ہیں..."),
          ("अरे! ये क्या हो रहा है? सब शुरू से देखते हैं!", "ارے! یہ کیا ہو رہا ہے؟ سب شروع سے دیکھتے ہیں!"),
          ("हैरान हो गए? हम भी! चलो, कहानी शुरू से सुनाते हैं...", "حیران ہو گئے؟ ہم بھی! چلو، کہانی شروع سے سناتے ہیں...")]


# ------------------------------------------------------------------ the story builder
class Saga:
    """One story. genre: chor, surprise, shart, sach, bhoot, madad. kind: 'main' (3-5 min) or 'short' (< 1 min)."""

    def __init__(self, voice, seed, thing, genre, guest=None, bg=None):
        self.r = random.Random(seed)
        self.seed, self.thing, self.genre = seed, thing, genre
        self.V = thing_info(thing)
        self.color = (self.V.get("colors") or [None])[0]
        self.guest = guest or self.r.choice(sorted(GUESTS))
        self.s = Slots(thing, self.guest)
        self.bg = bg or "living"
        route = list(ROUTES.get(genre, [self.bg]))
        if self.bg in route:
            route.remove(self.bg)
        self.st = Stage(voice, self.r, self.s, self.bg, self.guest, route=[self.bg] + route)
        self.scenes = []
        self.used = []  # which joke pools were used (for the callback)
        self.moral = ("", "")
        self.title = dict(roman="", hi="", ur="", thumb="")

    # helpers
    def pick(self, pool):
        return self.r.choice(pool)

    def alt(self, a, b):
        """Two written versions of the same moment."""
        return a if self.r.random() < 0.5 else b

    def add(self, *a, **k):
        sc = self.st.scene(*a, **k)
        self.scenes.append(sc)
        return sc

    def tp(self, x, y=None, size=0.15, **kw):
        """The thing of the day as a prop."""
        return self.st.P(self.V["kind"], x, y, size, self.color, **kw)

    def N(self, hi, ur):
        return ("N", hi, ur)

    # shared beats ------------------------------------------------------------
    def cold_open(self, lines, who, props=(), fx=(), bg=None, sfx=()):
        rw = self.pick(REWIND)
        sc = self.add(lines + [self.N(*rw)], who=who, bg=bg, props=props, fx=list(fx) + [[0.3, "stars", 0.5, 0.35]],
                      sfx=list(sfx) + [[0.2, "whoosh"]], cam={"zoom": [1.15, 1.04], "focus": [0.5, 0.6]}, trans="none",
                      acts={w: [[0, "surprised"]] for w in who})
        sc["sfx"].append([sc["duration"] - 0.6, "whoosh", 1.0])
        return sc

    def title_card(self):
        t = self.title
        self.add([self.N(f"आज की कहानी... {t['hi']}!", f"آج کی کہانی... {t['ur']}!")], who=["dudi", "damdam"], bg="party",
                 props=[self.tp(0.5, 0.5 if self.V["kind"] in FLOAT else None, 0.16)],
                 text=[{"value": t["thumb"], "start": 0.2, "end": 30, "color": "#FF4D4D", "y": 0.2, "size": 0.12}],
                 acts={"dudi": [[0, "jump"], [1.0, "dance"]], "damdam": [[0.2, "jump"], [1.2, "dance"]]},
                 fx=[[0.3, "confetti", 0.5, 0.3]], sfx=[[0.1, "tada"]], boost=True, min_d=3.2)

    def dadi_says(self, who=("dadi", "dudi", "damdam")):
        hi, ur = self.pick(DADI_SAYINGS)
        self.used.append("dadi")
        return self.add([("dadi", hi, ur, "nod"), ("dudi", "जी दादी!", "جی دادی!", "nod")], who=list(who))

    def abbu_joke(self, who=None):
        lines = self.pick(ABBU_JOKES)
        self.used.append("abbu")
        w = who or ["abbu"] + [x for x in ("dadi", "ammi") if any(l[0] == x for l in lines)] + ["dudi"]
        return self.add(lines, who=w, sfx=[[0.4, "snore", 0.5]] if lines[0][3] == "sleep" else [])

    def ammi_joke(self):
        lines = self.pick(AMMI_JOKES)
        self.used.append("ammi")
        w = ["ammi", "dudi", "damdam"] + (["mano"] if any(l[0] == "mano" for l in lines) else [])
        sc = self.add(lines, who=w)
        if "ढाई" in str(lines):  # everyone runs into line
            sc["characters"]["dudi"]["actions"].append([1.5, "jump"])
            sc["characters"]["damdam"]["actions"].append([1.6, "jump"])
        return sc

    def interlude(self):
        """A family joke moment: Dadi, Abbu or Ammi (a different pool each time in one story)."""
        opts = [("dadi", DADI_SAYINGS), ("abbu", ABBU_JOKES), ("ammi", AMMI_JOKES)]
        n = sum(len(p) for _, p in opts)
        k = self.r.randrange(n)
        for who, pool in opts:
            if k < len(pool):
                key = (who, k)
                if key in getattr(self, "_jokes", set()):
                    k = (k + 1) % len(pool); key = (who, k)
                self._jokes = getattr(self, "_jokes", set()) | {key}
                self.used.append(who)
                if who == "dadi":
                    hi, ur = pool[k]
                    return self.add([("dadi", hi, ur, "nod"), ("dudi", "जी दादी!", "جی دادی!", "nod")], who=["dadi", "dudi", "damdam"])
                lines = pool[k]
                if who == "abbu":
                    w = ["abbu"] + [x for x in ("dadi", "ammi", "dudi", "damdam") if any(l[0] == x for l in lines)]
                    return self.add(lines, who=w if len(w) > 1 else w + ["dudi"], sfx=[[0.4, "snore", 0.5]] if lines[0][3] == "sleep" else [])
                w = ["ammi", "dudi", "damdam"] + (["mano"] if any(l[0] == "mano" for l in lines) else [])
                sc = self.add(lines, who=w)
                if "ढाई" in str(lines):
                    sc["characters"]["dudi"]["actions"].append([1.5, "jump"]); sc["characters"]["damdam"]["actions"].append([1.6, "jump"])
                return sc
            k -= len(pool)

    def ending(self, moral_who, moral, question):
        self.moral = moral
        self.add([(moral_who, moral[0], moral[1], "nod"), self.N(*question)], who=["dudi", "damdam", "dadi"],
                 fx=[[0.4, "hearts", 0.5, 0.45]], acts={"dadi": [[0.5, "clap"]]})
        cl = self.pick(CLIFFS)
        bye = self.pick(BYE)
        self.add([self.N(*cl), self.N(*bye)], who=["dudi", "damdam", "mano"], bg="night" if self.r.random() < 0.4 else self.bg,
                 acts={"dudi": [[0, "surprised"], [3.0, "wave"]], "damdam": [[0, "surprised"], [3.2, "wave"]]},
                 fx=[[0.2, "sparkles", 0.5, 0.4]], sfx=[[0.1, "twinkle"]])

    def slip_gag(self, who="dudi", bg=None):
        props = [self.st.P("banana", 0.5, size=0.12, start=0, end=1.8)]
        acts = {who: [[0, "walk"], [1.2, "roll"], [2.2, "surprised"], [3.0, "laugh"]]}
        sc = self.add([self.N("धड़ाम! केले का छिलका! हाहाहा!", "دھڑام! کیلے کا چھلکا! ہاہاہا!")], who=[who], bg=bg, props=props, acts=acts,
                      pos=[[[0, 0.2], [1.2, 0.5], [2.0, 0.55]]], sfx=[[1.2, "slide"], [1.7, "boing"]], fx=[[1.7, "stars", 0.5, 0.45]],
                      start=2.0, trans="none")
        sc["say"].append([sc["duration"] - 0.4, who, "hihihi!"])
        sc["duration"] += 0.6
        return sc

    # ======================================================================== GENRES
    # ------------------------------------------------------------- 1. chor: who stole the thing?
    def g_chor(self):
        r = self.r
        food = self.V["group"] == "food"
        culprits = ["guest", "mano", "dadi", "self"] + (["abbu_food"] if food else ["abbu_fix"])
        culprit = r.choice(culprits)
        Tr = self.V["roman"]
        self.title = dict(roman=f"{Tr} Chor Kaun?", hi=f"{self.V['hi']} चोर कौन?", ur=f"{self.V['ur']} چور کون؟", thumb=f"{Tr.upper()} CHOR?")
        # cold open: the whole house running after a thief
        run = {"dudi": [[0, "walk"]], "damdam": [[0, "walk"]], "abbu": [[0, "walk"]]}
        self.cold_open([("dudi", "पकड़ो! पकड़ो! चोर भाग रहा है!", "پکڑو! پکڑو! چور بھاگ رہا ہے!", "jump"),
                        self.N("पूरा घर एक चोर के पीछे भाग रहा था!", "پورا گھر ایک چور کے پیچھے بھاگ رہا تھا!")],
                       who=["dudi", "damdam", "abbu"], bg="park",
                       props=[self.st.P("cloud", 0.8, 0.2, 0.1)], sfx=[[0.4, "slide"]])
        last = self.scenes[-1]
        for k, w in enumerate(("dudi", "damdam", "abbu")):
            last["characters"][w]["x"] = [[0, 0.15 + k * 0.12], [last["duration"], 0.55 + k * 0.12]]
            last["characters"][w]["actions"] += run[w]
        self.title_card()
        # 1. the new thing
        if r.random() < 0.5:
            self.add([("abbu", "परी बेटा, ये लो! तुम्हारे लिए {naya} {T}!", "پری بیٹا، یہ لو! تمہارے لیے {naya} {T}!", "wave"),
                      ("damdam", "वाह अब्बू! थैंक यू! ये तो बहुत प्यार{aa} है!", "واہ ابو! تھینک یو! یہ تو بہت پیار{aa} ہے!", "jump"),
                      ("dudi", "और मेरे लिए? मेरे लिए कुछ नहीं?", "اور میرے لیے؟ میرے لیے کچھ نہیں؟", "sad"),
                      ("abbu", "तुम्हारे लिए... अब्बू का ढेर सारा प्यार!", "تمہارے لیے... ابو کا ڈھیر سارا پیار!", "laugh")],
                     who=["abbu", "damdam", "dudi"], props=[self.tp(0.5)], fx=[[1.0, "sparkles", 0.5, 0.45]])
        else:
            self.add([("dadi", "परी ने इम्तिहान में पूरे नंबर लिए! इसलिए दादी की तरफ़ से ये {naya} {T}!", "پری نے امتحان میں پورے نمبر لیے! اس لیے دادی کی طرف سے یہ {naya} {T}!", "wave"),
                      ("damdam", "शुक्रिया दादी! आप दुनिया की सबसे अच्छी दादी हो!", "شکریہ دادی! آپ دنیا کی سب سے اچھی دادی ہو!", "jump"),
                      ("dudi", "दादी, मैंने भी तो इम्तिहान दिया था!", "دادی، میں نے بھی تو امتحان دیا تھا!", "sad"),
                      ("dadi", "हाँ बेटा, और तुमने उसमें हाथी की ड्रॉइंग बना दी थी!", "ہاں بیٹا، اور تم نے اس میں ہاتھی کی ڈرائنگ بنا دی تھی!", "laugh")],
                     who=["dadi", "damdam", "dudi"], props=[self.tp(0.5)], fx=[[1.0, "sparkles", 0.5, 0.45]])
        # 2. sibling teasing (foreshadowing)
        self.add([("dudi", "एक बार मुझे भी दो ना! बस एक मिनट!", "ایک بار مجھے بھی دو نا! بس ایک منٹ!", "hop"),
                  ("damdam", "बिल्कुल नहीं! तुम हर चीज़ तोड़ देते हो!", "بالکل نہیں! تم ہر چیز توڑ دیتے ہو!", "shake"),
                  ("dudi", "हुंह! देखना, एक दिन ये ग़ायब हो जाएग{aa}!", "ہنہ! دیکھنا، ایک دن یہ غائب ہو جائے گ{aa}!", "shake")],
                 who=["dudi", "damdam"], props=[self.tp(0.62, size=0.11)])
        self.interlude()
        # 3. night: safe in its place
        self.add([self.N("रात को परी ने अपन{aa} {T} संभाल कर रख{aa}, और सो गई।", "رات کو پری نے اپن{aa} {T} سنبھال کر رکھ{aa}، اور سو گئی۔"),
                  self.N("और अब्बू के ख़र्राटे? पूरे मोहल्ले को सुनाई दे रहे थे!", "اور ابو کے خراٹے؟ پورے محلے کو سنائی دے رہے تھے!")],
                 who=["damdam", "abbu"], bg="night", props=[self.tp(0.38, size=0.1)],
                 acts={"damdam": [[0, "sleep"]], "abbu": [[0, "sleep"]]}, sfx=[[2.5, "snore"], [4.0, "snore"]])
        # 4. it's gone!
        self.add(self.alt([("damdam", "मेर{aa} {T}! मेर{aa} {T} कहाँ {gaya}?!", "میر{aa} {T}! میر{aa} {T} کہاں {gaya}؟!", "surprised"),
                           ("ammi", "क्या हुआ? सुबह सुबह इतना शोर क्यों?", "کیا ہوا؟ صبح صبح اتنا شور کیوں؟", "surprised"),
                           ("damdam", "अम्मी, किसी ने मेर{aa} {T} चुरा {liya}!", "امی، کسی نے میر{aa} {T} چرا {liya}!", "sad")],
                          [("damdam", "अम्मी! दादी! मेर{aa} {T} {gaya}!", "امی! دادی! میر{aa} {T} {gaya}!", "surprised"),
                           ("ammi", "{gaya}? कहाँ {gaya}?", "{gaya}؟ کہاں {gaya}؟", "surprised"),
                           ("damdam", "अगर मुझे पता होता, तो मैं चिल्लाती क्यों?!", "اگر مجھے پتا ہوتا، تو میں چلاتی کیوں؟!", "shake")]),
                 who=["damdam", "ammi", "dudi"], cam={"zoom": [1.2, 1.0], "focus": [0.3, 0.55], "shake": True}, sfx=[[0.3, "drop"]])
        # 5. detective Bunty
        self.add(self.alt([("dudi", "घबराओ मत! जासूस बंटी आ गया है!", "گھبراؤ مت! جاسوس بنٹی آ گیا ہے!", "jump"),
                           ("damdam", "तुम? तुम तो अपनी चप्पल भी नहीं ढूँढ पाते!", "تم؟ تم تو اپنی چپل بھی نہیں ڈھونڈ پاتے!", "shake"),
                           ("dudi", "वो पुरानी बात है! आज जासूस बंटी हर चोर को पकड़ेगा!", "وہ پرانی بات ہے! آج جاسوس بنٹی ہر چور کو پکڑے گا!", "nod")],
                          [("dudi", "ये केस सुलझाएगा... जासूस बंटी!", "یہ کیس سلجھائے گا... جاسوس بنٹی!", "jump"),
                           ("damdam", "पिछली बार तुमने टिफ़िन चोरी का केस सुलझाया था... और चोर तुम ख़ुद निकले थे!", "پچھلی بار تم نے ٹفن چوری کا کیس سلجھایا تھا... اور چور تم خود نکلے تھے!", "shake"),
                           ("dudi", "पर केस तो सुलझा था ना!", "پر کیس تو سلجھا تھا نا!", "laugh")]),
                 who=["dudi", "damdam"], text=[{"value": "DETECTIVE BUNTY!", "start": 0.3, "end": 3.5, "color": "#4AA3FF", "y": 0.18, "size": 0.1}],
                 fx=[[0.4, "stars", 0.3, 0.4]], sfx=[[0.2, "tada"]])
        self.add([self.N("आपको क्या लगता है, चोर कौन है? सोचो... और कमेंट में बताओ!", "آپ کو کیا لگتا ہے، چور کون ہے؟ سوچو... اور کمنٹ میں بتاؤ!")],
                 who=["dudi", "mano", "dadi", "abbu"], text=[{"value": "?", "start": 0.3, "end": 9, "color": "purple", "y": 0.18, "size": 0.18}],
                 acts={w: [[0.2, "shake"]] for w in ("mano", "dadi", "abbu")}, sfx=[[0.3, "twinkle"]])
        # 6. two funny suspects (never the real thief)
        pool = [x for x in ("abbu", "dadi", "ammi", "mano") if not culprit.startswith(x)]
        for sus in r.sample(pool, 2):
            if sus == "abbu":
                self.used.append("abbu")
                self.add([("dudi", "अब्बू! कल रात आप कहाँ थे?", "ابو! کل رات آپ کہاں تھے؟", "nod"),
                          ("abbu", "मैं? मैं तो सो रहा था... और सपने में बिरयानी खा रहा था!", "میں؟ میں تو سو رہا تھا... اور سپنے میں بریانی کھا رہا تھا!", "laugh"),
                          ("damdam", "सपने वाली बिरयानी से पेट नहीं भरता, अब्बू!", "سپنے والی بریانی سے پیٹ نہیں بھرتا، ابو!", "shake"),
                          self.N("अब्बू बेक़सूर निकले... पर भूखे भी!", "ابو بے قصور نکلے... پر بھوکے بھی!")], who=["dudi", "abbu", "damdam"])
            elif sus == "dadi":
                self.used.append("dadi_glasses")
                self.add([("dudi", "दादी, आपने परी का {T} देखा?", "دادی، آپ نے پری کا {T} دیکھا؟", "nod"),
                          ("dadi", "मैं? मैं तो सुबह से अपना चश्मा ढूँढ रही हूँ!", "میں؟ میں تو صبح سے اپنا چشمہ ڈھونڈ رہی ہوں!", "shake"),
                          ("damdam", "दादी... चश्मा तो आपकी नाक पे है!", "دادی... چشمہ تو آپ کی ناک پہ ہے!", "laugh"),
                          ("dadi", "अरे! तभी तो आज सब इतना साफ़ दिख रहा है!", "ارے! تبھی تو آج سب اتنا صاف دکھ رہا ہے!", "laugh")], who=["dudi", "dadi", "damdam"])
            elif sus == "ammi":
                sc = self.add([("dudi", "अम्मी, आप पे भी शक है!", "امی، آپ پہ بھی شک ہے!", "nod"),
                               ("ammi", "मुझ पे? सुबह से तीन बार झाड़ू लगा चुकी हूँ, फ़ुर्सत कहाँ है!", "مجھ پہ؟ صبح سے تین بار جھاڑو لگا چکی ہوں، فرصت کہاں ہے!", "shake"),
                               ("ammi", "और अब किसी ने शक किया, तो मैं गिनती शुरू करूँगी... एक... दो...", "اور اب کسی نے شک کیا، تو میں گنتی شروع کروں گی... ایک... دو...", "nod"),
                               self.N("और ढाई से पहले, जासूस बंटी वहाँ से ग़ायब था!", "اور ڈھائی سے پہلے، جاسوس بنٹی وہاں سے غائب تھا!")], who=["dudi", "ammi"])
                sc["characters"]["dudi"]["x"] = [[0, 0.22], [sc["duration"] - 2.0, 0.22], [sc["duration"] - 0.6, -0.3]]
                sc["characters"]["dudi"]["actions"].append([sc["duration"] - 2.0, "walk"])
                self.used.append("ammi")
            else:
                self.add([("dudi", "मानो! सच सच बताओ, {T} कहाँ है?", "مانو! سچ سچ بتاؤ، {T} کہاں ہے؟", "nod"), ("mano", "meow?"),
                          ("damdam", "देखो, नज़रें चुरा रही है! बहुत शक वाली बात है!", "دیکھو، نظریں چرا رہی ہے! بہت شک والی بات ہے!", "surprised"),
                          self.N("पर मानो तो बस अपनी मछली छुपा रही थी!", "پر مانو تو بس اپنی مچھلی چھپا رہی تھی!")],
                         who=["dudi", "mano", "damdam"], props=[self.st.P("fish", 0.42, size=0.08, start=4.0)])
        self.interlude()
        # 7. a clue
        clue = {"guest": ("ये तो छोटे छोटे पंजों के निशान हैं! और ये बाहर जा रहे हैं!", "یہ تو چھوٹے چھوٹے پنجوں کے نشان ہیں! اور یہ باہر جا رہے ہیں!"),
                "mano": ("ये तो बिल्ली के पंजों के निशान हैं!", "یہ تو بلی کے پنجوں کے نشان ہیں!"),
                "dadi": ("ये देखो, ऊन का धागा! दादी के स्वेटर वाली ऊन!", "یہ دیکھو، اون کا دھاگا! دادی کے سویٹر والی اون!"),
                "self": ("यहाँ तो कुछ भी नहीं है... ना निशान, ना सबूत!", "یہاں تو کچھ بھی نہیں ہے... نہ نشان، نہ ثبوت!"),
                "abbu_food": ("ये देखो, चूरा! और ये सीधा अब्बू के कमरे तक जा रहा है!", "یہ دیکھو، چورا! اور یہ سیدھا ابو کے کمرے تک جا رہا ہے!"),
                "abbu_fix": ("ये देखो, एक पेचकस! कोई कुछ खोल रहा था!", "یہ دیکھو، ایک پیچ کس! کوئی کچھ کھول رہا تھا!")}[culprit]
        self.add([("dudi", "रुको! ये देखो... सबूत!", "رکو! یہ دیکھو... ثبوت!", "surprised"), ("damdam", clue[0], clue[1], "nod")],
                 who=["dudi", "damdam"], cam={"zoom": [1.0, 1.25], "focus": [0.5, 0.75]}, sfx=[[0.3, "twinkle"]], fx=[[0.5, "sparkles", 0.5, 0.75]])
        if culprit != "self":
            self.slip_gag("dudi", bg="park" if culprit == "guest" else None)
        # 8. the sad moment
        self.add(self.alt([("damdam", "शायद मेर{aa} {T} अब कभी नहीं मिलेग{aa}...", "شاید میر{aa} {T} اب کبھی نہیں ملے گ{aa}...", "sad"),
                           ("dudi", "परी... मैंने तुम्हें चिढ़ाया था, सॉरी। पर मैं वादा करता हूँ, हम इसे ढूँढ लेंगे!", "پری... میں نے تمہیں چڑایا تھا، سوری۔ پر میں وعدہ کرتا ہوں، ہم اسے ڈھونڈ لیں گے!", "nod"),
                           ("damdam", "सच्ची?", "سچی؟", "surprised"), ("dudi", "पक्का! भाई का वादा!", "پکا! بھائی کا وعدہ!", "jump")],
                          [("damdam", "वो {T} मुझे सबसे प्यार{aa} थ{aa}...", "وہ {T} مجھے سب سے پیار{aa} تھ{aa}...", "sad"),
                           ("dudi", "मुझसे भी ज़्यादा?", "مجھ سے بھی زیادہ؟", "surprised"), ("damdam", "...हाँ!", "...ہاں!", "nod"),
                           ("dudi", "ठीक है... फिर भी! भाई का वादा: हम इसे ढूँढ के रहेंगे!", "ٹھیک ہے... پھر بھی! بھائی کا وعدہ: ہم اسے ڈھونڈ کے رہیں گے!", "jump")]),
                 who=["dudi", "damdam"], fx=[[6.0, "hearts", 0.5, 0.45]], cam={"zoom": [1.0, 1.12], "focus": [0.5, 0.6]})
        # 9. clever idea + the thief
        G = "pet"
        if culprit == "guest":
            self.add([("dudi", "आइडिया! चोर को उसकी पसंद की चीज़ से पकड़ेंगे! यहाँ {GF} रखो, और छुप जाओ!", "آئیڈیا! چور کو اس کی پسند کی چیز سے پکڑیں گے! یہاں {GF} رکھو، اور چھپ جاؤ!", "jump"),
                      self.N("और फिर... धीरे धीरे... कोई आया!", "اور پھر... دھیرے دھیرے... کوئی آیا!")],
                     who=["dudi", "damdam"], bg="park", fx=[[0.5, "stars", 0.3, 0.35]])
            sc = self.add([(G, babble_sound(self.guest)), ("damdam", "पकड़ लिया! तो चोर हो तुम, {G}!", "پکڑ لیا! تو چور ہو تم، {G}!", "jump"),
                           ("damdam", "तुमने मेर{aa} {T} क्यों {liya}?", "تم نے میر{aa} {T} کیوں {liya}؟", "nod"),
                           self.N("{G} के पास खेलने के लिए कोई दोस्त नहीं था... वो बस साथ खेलना चाहता था।", "{G} کے پاس کھیلنے کے لیے کوئی دوست نہیں تھا... وہ بس ساتھ کھیلنا چاہتا تھا۔"),
                           ("damdam", "अरे, तो माँग लेते! आओ, आज से हम सब साथ खेलेंगे!", "ارے، تو مانگ لیتے! آؤ، آج سے ہم سب ساتھ کھیلیں گے!", "clap")],
                          who=["dudi", G, "damdam"], bg="park", pos=[0.25, [[0, 1.2], [1.0, 0.5]], 0.75], props=[self.tp(0.58, size=0.1, start=0.8)],
                          fx=[[1.3, "confetti", 0.5, 0.4]])
            sc["characters"][G]["actions"] += [[0, "hop"], [3.5, "sad"], [9.0, "jump"]]
            moral = ("दोस्ती में चीज़ें माँग के लो, छीनो मत!", "دوستی میں چیزیں مانگ کے لو، چھینو مت!")
        elif culprit == "mano":
            self.add([self.N("निशान सीधे मानो की टोकरी तक जा रहे थे... और वहाँ...", "نشان سیدھے مانو کی ٹوکری تک جا رہے تھے... اور وہاں..."),
                      ("mano", "purr purr..."), ("damdam", "मानो! तुम मेरे {T} के साथ सो रही हो?", "مانو! تم میرے {T} کے ساتھ سو رہی ہو؟", "laugh"),
                      self.N("मानो को {T} इतन{aa} पसंद {aaya}, कि वो उसे लेकर ही सो गई!", "مانو کو {T} اتن{aa} پسند {aaya}، کہ وہ اسے لے کر ہی سو گئی!"),
                      ("damdam", "ठीक है मानो... आज से ये हम तीनों क{aa}!", "ٹھیک ہے مانو... آج سے یہ ہم تینوں ک{aa}!", "clap")],
                     who=["dudi", "mano", "damdam"], props=[self.tp(0.5, size=0.1)], acts={"mano": [[0, "sleep"], [5.0, "hop"]]},
                     fx=[[5.0, "hearts", 0.5, 0.45]])
            moral = ("जानवर भी हमारे घर का हिस्सा हैं, उनसे भी प्यार से बाँटो!", "جانور بھی ہمارے گھر کا حصہ ہیں، ان سے بھی پیار سے بانٹو!")
        elif culprit == "dadi":
            self.add([self.N("धागा सीधा दादी की अलमारी तक जा रहा था!", "دھاگا سیدھا دادی کی الماری تک جا رہا تھا!"),
                      ("dudi", "दादी! आपकी अलमारी में परी का {T}?", "دادی! آپ کی الماری میں پری کا {T}؟", "surprised"),
                      ("dadi", "अरे हाँ! मैंने ही तो रख{aa} था, ताकि बंटी इसे तोड़ ना दे... और फिर... मैं भूल गई!", "ارے ہاں! میں نے ہی تو رکھ{aa} تھا، تاکہ بنٹی اسے توڑ نہ دے... اور پھر... میں بھول گئی!", "laugh"),
                      ("dudi", "दादी! जासूस बंटी का पूरा दिन ख़राब कर दिया!", "دادی! جاسوس بنٹی کا پورا دن خراب کر دیا!", "shake"),
                      ("dadi", "पर बदले में, सबको मिलेगा मेरा गरम गरम हलवा!", "پر بدلے میں، سب کو ملے گا میرا گرم گرم حلوہ!", "clap")],
                     who=["dudi", "dadi", "damdam"], props=[self.tp(0.5, size=0.1, start=2.0)], fx=[[2.0, "sparkles", 0.5, 0.5]])
            moral = ("चीज़ें हमेशा सही जगह रखो... और याद भी रखो!", "چیزیں ہمیشہ صحیح جگہ رکھو... اور یاد بھی رکھو!")
        elif culprit == "self":
            self.add([("dudi", "जासूसी का पहला उसूल: वहाँ देखो जहाँ कोई नहीं देखता... परी, तुम्हारा स्कूल बैग!", "جاسوسی کا پہلا اصول: وہاں دیکھو جہاں کوئی نہیں دیکھتا... پری، تمہارا اسکول بیگ!", "nod"),
                      ("damdam", "मेरा बैग? उसमें क्यों... अरे! ये रह{aa}!", "میرا بیگ؟ اس میں کیوں... ارے! یہ رہ{aa}!", "surprised"),
                      ("damdam", "मैंने ख़ुद ही रख{aa} था, सहेलियों को दिखाने के लिए... और भूल गई!", "میں نے خود ہی رکھ{aa} تھا، سہیلیوں کو دکھانے کے لیے... اور بھول گئی!", "sad"),
                      ("dudi", "और तुमने पूरे घर पे शक किया! मानो पे भी!", "اور تم نے پورے گھر پہ شک کیا! مانو پہ بھی!", "laugh"),
                      ("damdam", "सॉरी सबको... सॉरी मानो!", "سوری سب کو... سوری مانو!", "nod"), ("mano", "meow!")],
                     who=["dudi", "damdam", "mano"], props=[self.tp(0.5, size=0.1, start=3.0)], fx=[[3.0, "sparkles", 0.5, 0.5]])
            moral = ("किसी पे शक करने से पहले, अपनी चीज़ें भी देख लो!", "کسی پہ شک کرنے سے پہلے، اپنی چیزیں بھی دیکھ لو!")
        elif culprit == "abbu_food":
            self.used.append("abbu")
            self.add([("dudi", "अब्बू! दादी ने आपके लिए गरम गरम पकौड़े बनाए हैं!", "ابو! دادی نے آپ کے لیے گرم گرم پکوڑے بنائے ہیں!", "wave"),
                      ("abbu", "पकौड़े? कहाँ? कहाँ?", "پکوڑے؟ کہاں؟ کہاں؟", "jump"),
                      ("damdam", "अब्बू! आपकी मूँछों पे तो {T} लग{aa} है!", "ابو! آپ کی مونچھوں پہ تو {T} لگ{aa} ہے!", "surprised"),
                      ("abbu", "वो... वो मैं बस क्वालिटी चेक कर रहा था!", "وہ... وہ میں بس کوالٹی چیک کر رہا تھا!", "shake"),
                      ("ammi", "पूरा खाकर? वाह, क्या चेकिंग है!", "پورا کھا کر؟ واہ، کیا چیکنگ ہے!", "laugh")],
                     who=["dudi", "abbu", "damdam", "ammi"], pos=[0.15, [[0, 1.2], [1.2, 0.42]], 0.65, 0.85], sfx=[[0.6, "whoosh"]])
            self.add([("abbu", "सॉरी परी... चलो, मैं तुम्हें दो नए दिलाता हूँ!", "سوری پری... چلو، میں تمہیں دو نئے دلاتا ہوں!", "nod"),
                      ("damdam", "तीन! और एक बंटी के लिए भी!", "تین! اور ایک بنٹی کے لیے بھی!", "jump"), ("dudi", "यस!", "یس!", "dance")],
                     who=["abbu", "damdam", "dudi"], props=[self.tp(0.4, size=0.1, start=2.0), self.tp(0.5, size=0.1, start=2.3), self.tp(0.6, size=0.1, start=2.6)],
                     fx=[[2.6, "confetti", 0.5, 0.35]])
            moral = ("बिना पूछे किसी की चीज़ मत लो... अब्बू, आप भी नहीं!", "بغیر پوچھے کسی کی چیز مت لو... ابو، آپ بھی نہیں!")
        else:  # abbu_fix
            self.used.append("abbu")
            self.add([self.N("पेचकस वाला चोर मिला... अब्बू!", "پیچ کس والا چور ملا... ابو!"),
                      ("abbu", "मैं चोर नहीं हूँ! मैं तो इसे और अच्छ{aa} बना रहा था!", "میں چور نہیں ہوں! میں تو اسے اور اچھ{aa} بنا رہا تھا!", "shake"),
                      self.N("पर अब्बू ने उसे पूरा खोल डाला था... और अब वो जुड़ ही नहीं रह{aa} था!", "پر ابو نے اسے پورا کھول ڈالا تھا... اور اب وہ جڑ ہی نہیں رہ{aa} تھا!"),
                      ("damdam", "कोई बात नहीं! चलो, हम तीनों मिलकर जोड़ते हैं!", "کوئی بات نہیں! چلو، ہم تینوں مل کر جوڑتے ہیں!", "clap")],
                     who=["abbu", "dudi", "damdam"], props=[self.tp(0.5, size=0.1)])
            self.add([self.N("और तीनों ने मिलकर... जोड़ ही दिया!", "اور تینوں نے مل کر... جوڑ ہی دیا!"),
                      ("abbu", "देखा? अब्बू का एक्सपर्ट प्लान!", "دیکھا؟ ابو کا ایکسپرٹ پلان!", "dance"),
                      ("damdam", "अब्बू, जोड़ा हमने है!", "ابو، جوڑا ہم نے ہے!", "laugh")],
                     who=["abbu", "dudi", "damdam"], props=[self.tp(0.5, size=0.12)], fx=[[0.8, "confetti", 0.5, 0.35]], boost=True)
            moral = ("किसी की चीज़ लेने से पहले पूछ लो... चाहे मदद ही करनी हो!", "کسی کی چیز لینے سے پہلے پوچھ لو... چاہے مدد ہی کرنی ہو!")
        # 10. callback
        if "dadi_glasses" in self.used:
            self.add([("dadi", "अब सब ठीक है... पर मेरा चश्मा कहाँ गया?", "اب سب ٹھیک ہے... پر میرا چشمہ کہاں گیا؟", "shake"),
                      ("dudi", "आपकी नाक पे, दादी!", "آپ کی ناک پہ، دادی!", "laugh"), ("damdam", "आपकी नाक पे!", "آپ کی ناک پہ!", "laugh")],
                     who=["dadi", "dudi", "damdam"], fx=[[2.5, "stars", 0.5, 0.4]])
        elif "abbu" in self.used:
            self.add([("abbu", "चलो, सब ठीक हो गया! अब... बिरयानी हो जाए?", "چلو، سب ٹھیک ہو گیا! اب... بریانی ہو جائے؟", "dance"),
                      ("ammi", "पहले बर्तन, फिर बिरयानी!", "پہلے برتن، پھر بریانی!", "shake")], who=["abbu", "ammi", "dudi"])
        self.ending("damdam" if culprit == "self" else "dudi", moral,
                    ("आपने पहले ही अंदाज़ा लगा लिया था कि चोर कौन है? सच सच बताना, कमेंट में!", "آپ نے پہلے ہی اندازہ لگا لیا تھا کہ چور کون ہے؟ سچ سچ بتانا، کمنٹ میں!"))
        self.meta = dict(culprit=culprit)

    # ------------------------------------------------------------- 2. surprise: a secret party for Dadi or Ammi
    def g_surprise(self):
        r = self.r
        X = r.choice(["dadi", "ammi"])
        Xn = NAMES[X]
        self.s.set("X", Xn[0], Xn[1])
        Tr = self.V["roman"]
        self.title = dict(roman=f"Surprise for {Xn[2]}!", hi=f"{Xn[0]} का सरप्राइज़", ur=f"{Xn[1]} کا سرپرائز", thumb="SURPRISE!")
        mess = r.choice(["mano", "pet"])
        self.cold_open([("damdam", "नहीं नहीं नहीं! पार्टी में बस पाँच मिनट बचे हैं!", "نہیں نہیں نہیں! پارٹی میں بس پانچ منٹ بچے ہیں!", "surprised"),
                        self.N("सरप्राइज़ पार्टी से पहले... सब कुछ उलटा पुलटा!", "سرپرائز پارٹی سے پہلے... سب کچھ الٹا پلٹا!")],
                       who=["damdam", mess, "dudi"], bg="party", props=[self.tp(0.5, 0.3 if self.V["kind"] in FLOAT else None, 0.12, motion="spin")],
                       sfx=[[0.5, "drop"]])
        self.title_card()
        # 1. the secret
        self.add(self.alt([("damdam", "बंटी! पता है आज क्या है? आज {X} का जन्मदिन है!", "بنٹی! پتا ہے آج کیا ہے؟ آج {X} کی سالگرہ ہے!", "jump"),
                           ("dudi", "सच्ची? तो चलो, एक सरप्राइज़ पार्टी करते हैं!", "سچی؟ تو چلو، ایک سرپرائز پارٹی کرتے ہیں!", "jump"),
                           ("damdam", "श्श्श! धीरे! ये बात बिल्कुल सीक्रेट है!", "ششش! دھیرے! یہ بات بالکل سیکرٹ ہے!", "shake")],
                          [("dudi", "परी! कैलेंडर पे लाल गोला... आज क्या है?", "پری! کیلنڈر پہ لال گولا... آج کیا ہے؟", "surprised"),
                           ("damdam", "अरे! आज तो {X} का जन्मदिन है! और सब भूल गए!", "ارے! آج تو {X} کی سالگرہ ہے! اور سب بھول گئے!", "surprised"),
                           ("dudi", "सब नहीं! हम याद रखेंगे... सरप्राइज़ पार्टी!", "سب نہیں! ہم یاد رکھیں گے... سرپرائز پارٹی!", "jump")]),
                 who=["dudi", "damdam"], cam={"zoom": [1.0, 1.18], "focus": [0.5, 0.58]})
        self.add([("abbu", "सीक्रेट? मुझे भी शामिल करो! मैं सीक्रेट रखने में एक्सपर्ट हूँ!", "سیکرٹ؟ مجھے بھی شامل کرو! میں سیکرٹ رکھنے میں ایکسپرٹ ہوں!", "jump"),
                  self.N("और अब्बू ने... आज तक एक भी सीक्रेट नहीं रखा था!", "اور ابو نے... آج تک ایک بھی سیکرٹ نہیں رکھا تھا!")],
                 who=["dudi", "abbu", "damdam"], pos=[0.2, [[0, 1.2], [0.8, 0.5]], 0.8])
        self.used.append("abbu")
        # 2. the plan
        self.add([("damdam", "प्लान ये है: मैं {T} लाऊँगी, बंटी सजावट करेगा...", "پلان یہ ہے: میں {T} لاؤں گی، بنٹی سجاوٹ کرے گا...", "nod"),
                  ("damdam", "और अब्बू... {X} को बाहर घुमाने ले जाएँगे!", "اور ابو... {X} کو باہر گھمانے لے جائیں گے!", "wave"),
                  ("abbu", "डन! मिशन सरप्राइज़ शुरू!", "ڈن! مشن سرپرائز شروع!", "clap")],
                 who=["damdam", "dudi", "abbu"], props=[self.tp(0.5, size=0.1)], text=[{"value": "MISSION SURPRISE!", "start": 3.0, "end": 9, "color": "#FF6FAE", "y": 0.18, "size": 0.1}],
                 sfx=[[3.0, "tada"]])
        # 3. trouble 1: Abbu almost tells
        Xline = ("अच्छा? तुम्हारे अब्बू और पढ़ाई? आज सूरज कहाँ से निकला है!", "اچھا؟ تمہارے ابو اور پڑھائی؟ آج سورج کہاں سے نکلا ہے!")
        self.add([(X, "क्या खुसर फुसर हो रही है?", "کیا کھسر پھسر ہو رہی ہے؟", "nod"),
                  ("abbu", "कुछ नहीं! हम कोई पार्टी-वार्टी नहीं कर रहे!", "کچھ نہیں! ہم کوئی پارٹی وارٹی نہیں کر رہے!", "shake"),
                  (X, "पार्टी? कैसी पार्टी?", "پارٹی؟ کیسی پارٹی؟", "surprised"),
                  ("dudi", "पार्टी नहीं! अब्बू 'पढ़ाई' बोल रहे थे... पढ़ाई!", "پارٹی نہیں! ابو 'پڑھائی' بول رہے تھے... پڑھائی!", "nod"),
                  (X, Xline[0], Xline[1], "laugh")], who=[X, "abbu", "dudi", "damdam"])
        self.interlude()
        # 4. decorating
        self.add([self.N("बंटी ने सजावट शुरू की... पूरे जोश के साथ!", "بنٹی نے سجاوٹ شروع کی... پورے جوش کے ساتھ!"),
                  ("dudi", "एक गुब्बारा यहाँ... एक वहाँ... और एक... अब्बू के सर पे!", "ایک غبارہ یہاں... ایک وہاں... اور ایک... ابو کے سر پہ!", "laugh")],
                 who=["dudi", "abbu"], bg="party",
                 props=[self.st.P("balloon", 0.2, 0.3, 0.1, "red", start=1.5), self.st.P("balloon", 0.8, 0.3, 0.1, "blue", start=2.5),
                        self.st.P("balloon", 0.7, 0.18, 0.08, "yellow", start=4.5)], fx=[[1.5, "sparkles", 0.2, 0.3]], boost=True)
        self.interlude()
        # 5. trouble 2: the mess
        if mess == "mano":
            ml = [("mano", "meow!"), self.N("मानो ने {T} देखा... और छलाँग लगा दी! धड़ाम!", "مانو نے {T} دیکھا... اور چھلانگ لگا دی! دھڑام!")]
        else:
            ml = [("pet", babble_sound(self.guest)), self.N("तभी खिड़की से {G} कूद कर आया... और धड़ाम!", "تبھی کھڑکی سے {G} کود کر آیا... اور دھڑام!")]
        sc = self.add(ml + [("damdam", "नहीं! हमार{aa} {T}!", "نہیں! ہمار{aa} {T}!", "sad"),
                            ("dudi", "अब क्या करेंगे? पार्टी में बस दस मिनट बचे हैं!", "اب کیا کریں گے؟ پارٹی میں بس دس منٹ بچے ہیں!", "surprised")],
                      who=["damdam", mess, "dudi"], pos=[0.2, [[0, 1.2], [1.2, 0.5], [2.4, 0.55]], 0.8],
                      props=[self.tp(0.5, size=0.12, end=2.4)], sfx=[[2.2, "drop"], [2.3, "boing"]], fx=[[2.3, "stars", 0.5, 0.5]],
                      cam={"zoom": [1.0, 1.1], "focus": [0.5, 0.6], "shake": True})
        sc["characters"][mess]["actions"] += [[0, "hop"], [1.2, "jump"], [2.6, "surprised"]]
        # 6. Abbu tries to fix it (and makes it worse)
        self.add(self.alt([("abbu", "कोई बात नहीं, अब्बू हैं ना! अब्बू सब ठीक कर देंगे!", "کوئی بات نہیں، ابو ہیں نا! ابو سب ٹھیک کر دیں گے!", "nod"),
                           self.N("और फिर... अब्बू ने सब कुछ और ख़राब कर दिया!", "اور پھر... ابو نے سب کچھ اور خراب کر دیا!")],
                          [("abbu", "घबराओ मत! मेरे पास एक एक्सपर्ट प्लान है!", "گھبراؤ مت! میرے پاس ایک ایکسپرٹ پلان ہے!", "jump"),
                           self.N("अब्बू का एक्सपर्ट प्लान... पूरे दो सेकंड चला!", "ابو کا ایکسپرٹ پلان... پورے دو سیکنڈ چلا!")]),
                 who=["abbu", "dudi", "damdam"], acts={"abbu": [[3.5, "roll"]], "dudi": [[4.0, "shake"]], "damdam": [[4.1, "shake"]]},
                 sfx=[[3.6, "slide"], [4.0, "drop"]], fx=[[4.0, "stars", 0.3, 0.45]])
        # 7. the sad moment + the idea
        self.add([("damdam", "सब ख़राब हो गया... {X} का जन्मदिन ख़राब हो जाएगा...", "سب خراب ہو گیا... {X} کی سالگرہ خراب ہو جائے گی...", "sad"),
                  ("dudi", "नहीं परी! रुको... हम ख़ुद बनाएँगे! अपने हाथों से!", "نہیں پری! رکو... ہم خود بنائیں گے! اپنے ہاتھوں سے!", "jump"),
                  ("damdam", "हाँ! जो कुछ है, उसी से!", "ہاں! جو کچھ ہے، اسی سے!", "clap")], who=["dudi", "damdam"], fx=[[4.5, "stars", 0.3, 0.35]])
        self.add([self.N("दोनों ने मिलकर, अपने हाथों से, सब कुछ फिर से तैयार किया। एक कार्ड भी बनाया... बहुत सारे दिल वाला!", "دونوں نے مل کر، اپنے ہاتھوں سے، سب کچھ پھر سے تیار کیا۔ ایک کارڈ بھی بنایا... بہت سارے دلوں والا!")],
                 who=["dudi", "damdam"], bg="party", props=[self.tp(0.5, size=0.13, start=2.0), self.st.P("heart", 0.35, 0.35, 0.06, "pink", start=3.0),
                                                            self.st.P("heart", 0.65, 0.3, 0.06, "red", start=3.6)],
                 acts={"dudi": [[0, "dance"]], "damdam": [[0, "clap"]]}, fx=[[2.0, "sparkles", 0.5, 0.5], [3.6, "hearts", 0.5, 0.35]], boost=True)
        # 8. trouble 3: X comes back early, everyone hides, Abbu sneezes
        self.add([self.N("तभी... दरवाज़े की आवाज़! {X} जल्दी आ गईं!", "تبھی... دروازے کی آواز! {X} جلدی آ گئیں!"),
                  ("damdam", "छुपो! सब छुपो! बत्ती बंद!", "چھپو! سب چھپو! بتی بند!", "jump"),
                  ("abbu", "आ... आ... आछू!", "آ... آ... آچھو!", "surprised"),
                  ("dudi", "अब्बू! आपको अभी छींकना था?", "ابو! آپ کو ابھی چھینکنا تھا؟", "shake")],
                 who=["damdam", "abbu", "dudi"], bg="night", sfx=[[0.3, "drop", 0.5], [3.0, "pop"]])
        # 9. SURPRISE!
        self.add([("dudi", "सरप्राइज़!", "سرپرائز!", "jump"), ("damdam", "जन्मदिन मुबारक हो, {X}!", "سالگرہ مبارک ہو، {X}!", "jump"),
                  (X, "अरे! मेरे बच्चों ने... मेरे लिए?", "ارے! میرے بچوں نے... میرے لیے؟", "surprised"),
                  self.alt((X, "ये मेरी ज़िंदगी का सबसे प्यारा तोहफ़ा है!", "یہ میری زندگی کا سب سے پیارا تحفہ ہے!", "clap"),
                           (X, "इतना प्यार? मेरी तो आँखें भर आईं!", "اتنا پیار؟ میری تو آنکھیں بھر آئیں!", "clap"))],
                 who=["dudi", X, "damdam"], bg="party", props=[self.tp(0.5, size=0.12)],
                 fx=[[0.4, "confetti", 0.5, 0.3], [1.5, "confetti", 0.3, 0.3], [6.0, "hearts", 0.5, 0.4]], sfx=[[0.3, "tada"]], boost=True)
        # 10. the twist
        if r.random() < 0.5:
            self.add([(X, "वैसे... मुझे तो सुबह से पता था!", "ویسے... مجھے تو صبح سے پتا تھا!", "laugh"),
                      ("dudi", "क्या?! कैसे?", "کیا؟! کیسے؟", "surprised"),
                      (X, "तुम्हारे अब्बू ने नाश्ते पे ही बता दिया था!", "تمہارے ابو نے ناشتے پہ ہی بتا دیا تھا!", "nod"),
                      ("abbu", "मैंने? ...हाँ, थोड़ा सा!", "میں نے؟ ...ہاں، تھوڑا سا!", "laugh")], who=[X, "dudi", "damdam", "abbu"])
        else:
            self.add([(X, "अब मेरी बारी! मेरे पास भी तुम दोनों के लिए एक सरप्राइज़ है!", "اب میری باری! میرے پاس بھی تم دونوں کے لیے ایک سرپرائز ہے!", "wave"),
                      self.N("और {X} ने निकाले... दो छोटे छोटे तोहफ़े!", "اور {X} نے نکالے... دو چھوٹے چھوٹے تحفے!"),
                      ("dudi", "जन्मदिन आपका, और तोहफ़े हमें?", "سالگرہ آپ کی، اور تحفے ہمیں؟", "surprised"),
                      (X, "दादी और अम्मी ऐसी ही होती हैं, बेटा!", "دادی اور امی ایسی ہی ہوتی ہیں، بیٹا!", "laugh")],
                     who=[X, "dudi", "damdam"], props=[self.st.P("gift", 0.4, size=0.08, color="blue", start=3.0), self.st.P("gift", 0.6, size=0.08, color="red", start=3.2)],
                     fx=[[3.2, "sparkles", 0.5, 0.5]])
        self.ending("damdam", r.choice([("सबसे अच्छा तोहफ़ा वो है, जो प्यार से अपने हाथों से बनाया जाए!", "سب سے اچھا تحفہ وہ ہے، جو پیار سے اپنے ہاتھوں سے بنایا جائے!"),
                                         ("जब सब मिलकर काम करें, तो हर मुश्किल आसान है!", "جب سب مل کر کام کریں، تو ہر مشکل آسان ہے!")]),
                    ("आपने अपनी दादी या अम्मी के लिए कभी सरप्राइज़ बनाया है? कमेंट में बताओ!", "آپ نے اپنی دادی یا امی کے لیے کبھی سرپرائز بنایا ہے؟ کمنٹ میں بتاؤ!"))
        self.meta = dict(for_whom=X, mess=mess)

    # ------------------------------------------------------------- 3. shart: Abbu's challenge
    def g_shart(self):
        r = self.r
        Tr = self.V["roman"]
        self.title = dict(roman=f"Abbu vs Bachay: {Tr} Challenge", hi=f"{self.V['hi']} चैलेंज", ur=f"{self.V['ur']} چیلنج", thumb="CHALLENGE!")
        self.cold_open([("abbu", "नहीं! ये नहीं हो सकता! मैं हार गया?", "نہیں! یہ نہیں ہو سکتا! میں ہار گیا؟", "surprised"),
                        self.N("चैंपियन अब्बू... हार गए? पर कैसे?", "چیمپئن ابو... ہار گئے؟ پر کیسے؟")],
                       who=["abbu", "dudi", "damdam"], bg="park", props=[self.tp(0.5, 0.3 if self.V["kind"] in FLOAT else None, 0.12)])
        self.title_card()
        # 1. the challenge
        self.add([("abbu", "बच्चो! एक मुक़ाबला हो जाए? {T} वाला!", "بچو! ایک مقابلہ ہو جائے؟ {T} والا!", "jump"),
                  self.alt(("abbu", "जो जीतेगा, उसे मिलेगी आइसक्रीम! और जो हारेगा... वो सबके बर्तन धोएगा!", "جو جیتے گا، اسے ملے گی آئس کریم! اور جو ہارے گا... وہ سب کے برتن دھوئے گا!", "nod"),
                           ("abbu", "महा मुक़ाबला! अब्बू बनाम बच्चे! हारने वाला... आज रात सबके बर्तन धोएगा!", "مہا مقابلہ! ابو بمقابلہ بچے! ہارنے والا... آج رات سب کے برتن دھوئے گا!", "nod")),
                  ("dudi", "डन! हम दोनों आपको हरा देंगे!", "ڈن! ہم دونوں آپ کو ہرا دیں گے!", "jump")],
                 who=["abbu", "dudi", "damdam"], bg="park", props=[self.tp(0.5, size=0.11)], text=[{"value": "CHALLENGE!", "start": 0.4, "end": 4, "color": "#FF9F1C", "y": 0.18, "size": 0.12}],
                 sfx=[[0.4, "tada"]])
        self.add([("abbu", "हा हा! जब मैं तुम्हारी उम्र का था, मैं {T} का चैंपियन था!", "ہا ہا! جب میں تمہاری عمر کا تھا، میں {T} کا چیمپئن تھا!", "dance"),
                  ("dadi", "झूठ! ये हर बार हारता था, और रोता हुआ मेरे पास आता था!", "جھوٹ! یہ ہر بار ہارتا تھا، اور روتا ہوا میرے پاس آتا تھا!", "laugh"),
                  ("abbu", "अम्मी! बच्चों के सामने तो इज़्ज़त रखो!", "امی! بچوں کے سامنے تو عزت رکھو!", "shake")],
                 who=["abbu", "dadi", "dudi"], bg="park")
        self.used.append("abbu")
        # 2. try 1: rushing, alone
        sc = self.add([self.N("पहली कोशिश! बंटी ने जल्दी जल्दी अकेले ही शुरू कर दिया...", "پہلی کوشش! بنٹی نے جلدی جلدی اکیلے ہی شروع کر دیا..."),
                       self.N("और... धड़ाम!", "اور... دھڑام!"), ("dudi", "ऊफ़्फ़!", "اُف!", "sad")],
                      who=["dudi", "abbu"], bg="park", props=[self.tp([[0, 0.3], [2.5, 0.6], [3.5, 0.5]], [[0, 0.6], [2.5, 0.25], [3.5, 0.75]], 0.11)],
                      acts={"dudi": [[0, "walk"], [3.3, "roll"]], "abbu": [[3.6, "laugh"]]}, sfx=[[3.4, "drop"]], fx=[[3.4, "stars", 0.4, 0.5]])
        self.add([("abbu", "हा हा हा! एक नंबर अब्बू का!", "ہا ہا ہا! ایک نمبر ابو کا!", "dance")], who=["abbu", "dudi"], bg="park",
                 text=[{"value": "ABBU 1 - 0", "start": 0.3, "end": 5, "color": "#4AA3FF", "y": 0.18, "size": 0.11}])
        self.interlude()
        # 3. try 2: the siblings fight
        self.add([self.N("दूसरी कोशिश! इस बार दोनों साथ थे... पर...", "دوسری کوشش! اس بار دونوں ساتھ تھے... پر..."),
                  *self.alt([("damdam", "मेरी बारी!", "میری باری!", "nod"), ("dudi", "नहीं, मेरी बारी!", "نہیں، میری باری!", "shake"),
                             ("damdam", "तुम्हें तो कुछ आता ही नहीं!", "تمہیں تو کچھ آتا ہی نہیں!", "shake")],
                            [("damdam", "मैं बड़ी हूँ, मैं करूँगी!", "میں بڑی ہوں، میں کروں گی!", "nod"), ("dudi", "मैं ज़्यादा तेज़ हूँ, मैं करूँगा!", "میں زیادہ تیز ہوں، میں کروں گا!", "shake"),
                             ("dadi", "और मैं दादी हूँ... दोनों के कान खींचूँगी!", "اور میں دادی ہوں... دونوں کے کان کھینچوں گی!", "laugh")]),
                  self.N("और लड़ाई में... मौक़ा फिर हाथ से निकल गया!", "اور لڑائی میں... موقع پھر ہاتھ سے نکل گیا!")],
                 who=["damdam", "dudi", "abbu"], bg="park", props=[self.tp([[0, 0.5], [6, 0.5], [7.5, 1.2]], size=0.11)],
                 acts={"abbu": [[7.0, "dance"]]}, sfx=[[7.0, "whoosh"]])
        self.add([("abbu", "दो - शून्य! बर्तन तैयार रखो बच्चो!", "دو - صفر! برتن تیار رکھو بچو!", "dance")], who=["abbu", "dudi", "damdam"], bg="park",
                 text=[{"value": "ABBU 2 - 0", "start": 0.3, "end": 5, "color": "#4AA3FF", "y": 0.18, "size": 0.11}],
                 acts={"dudi": [[0.5, "sad"]], "damdam": [[0.5, "sad"]]})
        self.interlude()
        # 4. the sad moment + Dadi's advice
        self.add([("dudi", "हम कभी नहीं जीतेंगे...", "ہم کبھی نہیں جیتیں گے...", "sad"),
                  ("dadi", "जीतोगे... अगर लड़ना छोड़ दो। एक लकड़ी आसानी से टूट जाती है, पर दो लकड़ियाँ साथ हों तो?", "جیتو گے... اگر لڑنا چھوڑ دو۔ ایک لکڑی آسانی سے ٹوٹ جاتی ہے، پر دو لکڑیاں ساتھ ہوں تو؟", "nod"),
                  ("damdam", "तो नहीं टूटतीं! दादी, आप जीनियस हो!", "تو نہیں ٹوٹتیں! دادی، آپ جینیس ہو!", "jump"),
                  ("dudi", "सॉरी परी। तुम सोचो, मैं करूँगा!", "سوری پری۔ تم سوچو، میں کروں گا!", "nod")],
                 who=["dudi", "dadi", "damdam"], bg="park", fx=[[9.0, "hearts", 0.5, 0.45]])
        # 5. try 3: teamwork wins
        self.add([self.N("तीसरी और आख़िरी कोशिश! परी ने प्लान बनाया, बंटी ने पूरी ताक़त लगाई...", "تیسری اور آخری کوشش! پری نے پلان بنایا، بنٹی نے پوری طاقت لگائی..."),
                  ("damdam", "अभी!", "ابھی!", "jump"), ("dudi", "हाँ!", "ہاں!", "jump"),
                  self.N("और... कमाल हो गया!", "اور... کمال ہو گیا!")],
                 who=["dudi", "damdam"], bg="park", props=[self.tp([[0, 0.5], [6, 0.5]], [[0, 0.7], [5.0, 0.7], [6.5, 0.2]], 0.13, motion="spin")],
                 fx=[[6.5, "confetti", 0.5, 0.3], [7.0, "stars", 0.5, 0.25]], sfx=[[6.5, "tada"]], boost=True)
        self.add([("abbu", "नहीं! ये नहीं हो सकता! मैं हार गया?", "نہیں! یہ نہیں ہو سکتا! میں ہار گیا؟", "surprised"),
                  *self.alt([("dudi", "भाई बहन ज़िंदाबाद!", "بھائی بہن زندہ باد!", "dance"), ("damdam", "ज़िंदाबाद!", "زندہ باد!", "dance")],
                            [("abbu", "ठीक है, ठीक है... पर अगले हफ़्ते फिर मुक़ाबला!", "ٹھیک ہے، ٹھیک ہے... پر اگلے ہفتے پھر مقابلہ!", "shake"),
                             ("dudi", "डन! और अगले हफ़्ते भी आप ही हारोगे!", "ڈن! اور اگلے ہفتے بھی آپ ہی ہارو گے!", "dance")])],
                 who=["abbu", "dudi", "damdam"], bg="park", text=[{"value": "2 - 3 !", "start": 0.3, "end": 6, "color": "#FF4D4D", "y": 0.18, "size": 0.13}],
                 fx=[[2.0, "confetti", 0.5, 0.3]])
        # 6. callback: Abbu washes the dishes
        self.add([self.N("और उस रात... मुक़ाबले के चैंपियन अब्बू, बन गए... बर्तनों के चैंपियन!", "اور اس رات... مقابلے کے چیمپئن ابو، بن گئے... برتنوں کے چیمپئن!"),
                  ("abbu", "अम्मी, बच्चों को आइसक्रीम मत देना... मुझे भी चाहिए!", "امی، بچوں کو آئس کریم مت دینا... مجھے بھی چاہیے!", "sad"),
                  ("dadi", "पहले बर्तन, चैंपियन!", "پہلے برتن، چیمپئن!", "laugh")],
                 who=["abbu", "dadi", "dudi"], props=[self.st.P("ice_cream", 0.72, size=0.08)], acts={"dudi": [[1.0, "eat"]]})
        self.ending("dudi", r.choice([("लड़ने से कोई नहीं जीतता... मिलकर खेलने से सब जीतते हैं!", "لڑنے سے کوئی نہیں جیتتا... مل کر کھیلنے سے سب جیتتے ہیں!"),
                                       ("हारो तो रोओ मत, फिर से कोशिश करो... मिलकर!", "ہارو تو رو مت، پھر سے کوشش کرو... مل کر!")]),
                    ("आपके घर में मुक़ाबले में कौन जीतता है? आप या अब्बू? कमेंट में बताओ!", "آپ کے گھر میں مقابلے میں کون جیتتا ہے؟ آپ یا ابو؟ کمنٹ میں بتاؤ!"))
        self.meta = {}

    # ------------------------------------------------------------- 4. sach: the broken / eaten thing and the truth
    def g_sach(self):
        r = self.r
        food = self.V["group"] == "food"
        did = ("खा {liya}", "کھا {liya}") if food else ("तोड़ {diya}", "توڑ {diya}")
        self.s.set("DID", self.s.fmt(did[0], 0), self.s.fmt(did[1], 1))
        Tr = self.V["roman"]
        self.title = dict(roman=f"Bunty Ka Jhoot | {Tr} Kisne {'Khaya' if food else 'Toda'}?", hi=f"बंटी का झूठ", ur=f"بنٹی کا جھوٹ", thumb="SACH YA JHOOT?")
        self.cold_open([("ammi", "बंटी! सच सच बताओ... ये किसने किया?", "بنٹی! سچ سچ بتاؤ... یہ کس نے کیا؟", "nod"),
                        ("dudi", "म... म... मानो ने!", "م... م... مانو نے!", "shiver")],
                       who=["ammi", "dudi", "mano"])
        self.title_card()
        # 1. the special thing for guests
        self.add([self.alt(("ammi", "ये {T} बहुत ख़ास है! शाम को मेहमान आ रहे हैं, कोई इसे हाथ भी नहीं लगाएगा!", "یہ {T} بہت خاص ہے! شام کو مہمان آ رہے ہیں، کوئی اسے ہاتھ بھی نہیں لگائے گا!", "nod"),
                           ("ammi", "ख़बरदार! ये {T} नानी के घर ले जाना है! कोई इसे छुएगा भी नहीं!", "خبردار! یہ {T} نانی کے گھر لے جانا ہے! کوئی اسے چھوئے گا بھی نہیں!", "nod")),
                  ("dudi", "जी अम्मी! बिल्कुल नहीं!", "جی امی! بالکل نہیں!", "nod"),
                  self.N("पर बंटी की आँखें... {T} से हट ही नहीं रही थीं!", "پر بنٹی کی آنکھیں... {T} سے ہٹ ہی نہیں رہی تھیں!")],
                 who=["ammi", "dudi"], props=[self.tp(0.5, size=0.12)], cam={"zoom": [1.0, 1.2], "focus": [0.5, 0.6]})
        # 2. temptation
        lines = ([("dudi", "बस एक छोटा सा टुकड़ा... किसी को पता भी नहीं चलेगा!", "بس ایک چھوٹا سا ٹکڑا... کسی کو پتا بھی نہیں چلے گا!", "eat"),
                  self.N("एक टुकड़ा... फिर दूसरा... फिर तीसरा... और फिर...", "ایک ٹکڑا... پھر دوسرا... پھر تیسرا... اور پھر..."),
                  ("dudi", "ओह नो! मैंने तो पूरा ही {DID}!", "اوہ نو! میں نے تو پورا ہی {DID}!", "surprised")] if food else
                 [("dudi", "बस एक बार छू के देखता हूँ... किसी को पता भी नहीं चलेगा!", "بس ایک بار چھو کے دیکھتا ہوں... کسی کو پتا بھی نہیں چلے گا!", "hop"),
                  self.N("बंटी ने उठाया... घुमाया... और फिर... धड़ाम!", "بنٹی نے اٹھایا... گھمایا... اور پھر... دھڑام!"),
                  ("dudi", "ओह नो! मैंने तो {T} {DID}!", "اوہ نو! میں نے تو {T} {DID}!", "surprised")])
        self.add(lines, who=["dudi"], props=[self.tp(0.6, size=0.11, end=5.0)], sfx=[[5.0, "drop"]], fx=[[5.0, "stars", 0.6, 0.5]])
        # 3. cover-up 1
        self.add([("dudi", "जल्दी! कोई देख ना ले... इसे कालीन के नीचे छुपा देता हूँ!", "جلدی! کوئی دیکھ نہ لے... اسے قالین کے نیچے چھپا دیتا ہوں!", "walk"),
                  self.N("पहला झूठ... छोटा सा।", "پہلا جھوٹ... چھوٹا سا۔")], who=["dudi"], sfx=[[0.6, "whoosh"]])
        self.interlude()
        # 4. Ammi finds out, the lie grows
        self.add([self.alt(("ammi", "मेर{aa} {T}! किसने किया ये?", "میر{aa} {T}! کس نے کیا یہ؟", "surprised"),
                           ("ammi", "ये क्या? कालीन के नीचे से {T}? किसने किया ये?", "یہ کیا؟ قالین کے نیچے سے {T}؟ کس نے کیا یہ؟", "surprised")),
                  ("dudi", "म... म... मानो ने! मैंने ख़ुद देखा!", "م... م... مانو نے! میں نے خود دیکھا!", "shiver"),
                  ("ammi", "मानो! आज तुम्हें खाना नहीं मिलेगा!", "مانو! آج تمہیں کھانا نہیں ملے گا!", "shake"),
                  ("mano", "meow...")], who=["ammi", "dudi", "mano"], acts={"mano": [[6.0, "sad"]]}, cam={"zoom": [1.0, 1.1], "focus": [0.5, 0.6], "shake": True})
        self.add([self.N("दूसरा झूठ... थोड़ा बड़ा। और मानो... बेचारी मानो... कोने में अकेली बैठ गई।", "دوسرا جھوٹ... تھوڑا بڑا۔ اور مانو... بیچاری مانو... کونے میں اکیلی بیٹھ گئی۔"),
                  ("mano", "meow...")], who=["mano", "dudi"], bg="night", acts={"mano": [[0, "sad"]], "dudi": [[2.5, "sad"]]})
        self.interlude()
        # 5. Dadi's story about Abbu
        self.add([("dadi", "बंटी, इधर आओ। एक कहानी सुनाऊँ? जब तुम्हारे अब्बू छोटे थे, उन्होंने मेरा सबसे प्यारा गुलदान तोड़ दिया था।", "بنٹی، ادھر آؤ۔ ایک کہانی سناؤں؟ جب تمہارے ابو چھوٹے تھے، انہوں نے میرا سب سے پیارا گلدان توڑ دیا تھا۔", "nod"),
                  ("dadi", "और इल्ज़ाम लगा दिया... पड़ोस की बकरी पर!", "اور الزام لگا دیا... پڑوس کی بکری پر!", "laugh"),
                  ("dudi", "बकरी पर? हाहाहा! फिर?", "بکری پر؟ ہاہاہا! پھر؟", "laugh"),
                  ("dadi", "फिर बकरी को सज़ा मिली... और तुम्हारे अब्बू पूरी रात सो नहीं पाए। झूठ दिल पे बोझ बन जाता है, बेटा।", "پھر بکری کو سزا ملی... اور تمہارے ابو پوری رات سو نہیں پائے۔ جھوٹ دل پہ بوجھ بن جاتا ہے، بیٹا۔", "nod")],
                 who=["dadi", "dudi"], fx=[[12.0, "hearts", 0.5, 0.45]])
        self.add([("dudi", "बोझ... हाँ, मेरे दिल पे भी बहुत बोझ है।", "بوجھ... ہاں، میرے دل پہ بھی بہت بوجھ ہے۔", "sad")], who=["dudi", "mano"], bg="night",
                 acts={"mano": [[0, "sad"]]}, cam={"zoom": [1.1, 1.25], "focus": [0.4, 0.6]})
        # 6. the truth
        self.add([("dudi", "अम्मी... सॉरी। मानो ने नहीं, मैंने {DID}। और फिर झूठ भी बोला।", "امی... سوری۔ مانو نے نہیں، میں نے {DID}۔ اور پھر جھوٹ بھی بولا۔", "sad"),
                  ("ammi", "बंटी... {T} तो फिर से आ जाएग{aa}।", "بنٹی... {T} تو پھر سے آ جائے گ{aa}۔", "nod"),
                  self.alt(("ammi", "पर मुझे सबसे प्यारा है... मेरा सच्चा बेटा!", "پر مجھے سب سے پیارا ہے... میرا سچا بیٹا!", "clap"),
                           ("ammi", "सच बोलने के लिए बहुत हिम्मत चाहिए... और मेरे बेटे में वो हिम्मत है!", "سچ بولنے کے لیے بہت ہمت چاہیے... اور میرے بیٹے میں وہ ہمت ہے!", "clap")),
                  ("dudi", "और मानो... सॉरी मानो! आज मेरा खाना भी तुम्हारा!", "اور مانو... سوری مانو! آج میرا کھانا بھی تمہارا!", "jump"), ("mano", "meow meow!")],
                 who=["ammi", "dudi", "mano"], fx=[[6.0, "hearts", 0.4, 0.4], [10.0, "hearts", 0.7, 0.45]], acts={"mano": [[11.0, "jump"]]})
        # 7. twist: Abbu confesses 30 years late
        self.add([("abbu", "अम्मी... एक बात बतानी थी। वो गुलदान... बकरी ने नहीं, मैंने तोड़ा था!", "امی... ایک بات بتانی تھی۔ وہ گلدان... بکری نے نہیں، میں نے توڑا تھا!", "sad"),
                  ("dadi", "पता है! तीस साल से इसी दिन का इंतज़ार कर रही थी!", "پتا ہے! تیس سال سے اسی دن کا انتظار کر رہی تھی!", "laugh"),
                  self.N("और उस दिन, घर में सब बहुत हँसे... बकरी भी!", "اور اس دن، گھر میں سب بہت ہنسے... بکری بھی!")],
                 who=["abbu", "dadi", "dudi"], acts={"dudi": [[5.0, "laugh"]]}, fx=[[5.0, "stars", 0.5, 0.35]])
        self.used.append("abbu")
        self.ending("dudi", r.choice([("ग़लती हो जाए तो डरो मत, सच बोलो! सच बोलने वाला ही असली बहादुर है!", "غلطی ہو جائے تو ڈرو مت، سچ بولو! سچ بولنے والا ہی اصلی بہادر ہے!"),
                                       ("एक झूठ छुपाने के लिए दस झूठ बोलने पड़ते हैं... इसलिए हमेशा सच बोलो!", "ایک جھوٹ چھپانے کے لیے دس جھوٹ بولنے پڑتے ہیں... اس لیے ہمیشہ سچ بولو!")]),
                    ("क्या आपने कभी किसी और पे इल्ज़ाम लगाया है? सच सच... कमेंट में!", "کیا آپ نے کبھی کسی اور پہ الزام لگایا ہے؟ سچ سچ... کمنٹ میں!"))
        self.meta = {}

    # ------------------------------------------------------------- 5. bhoot: the ghost in the house at night
    def g_bhoot(self):
        r = self.r
        culprit = r.choice(["dadi", "ammi", "mano", "pet"])
        Tr = self.V["roman"]
        self.title = dict(roman="Ghar Mein Bhoot?!", hi="घर में भूत?!", ur="گھر میں بھوت؟!", thumb="BHOOT?!")
        self.bg = self.st.bg = "night"
        self.cold_open([("dudi", "भूऊऊत! भूत! भूत!", "بھوووت! بھوت! بھوت!", "jump"), ("abbu", "कहाँ? कहाँ? मुझे बचाओ!", "کہاں؟ کہاں؟ مجھے بچاؤ!", "shiver")],
                       who=["dudi", "abbu", "damdam"], sfx=[[0.6, "boing"]])
        self.title_card()
        # 1. bedtime + Dadi's spooky story
        self.add([self.alt(("dadi", "और उस पुराने घर में... हर रात... धप! धप! की आवाज़ आती थी!", "اور اس پرانے گھر میں... ہر رات... دھپ! دھپ! کی آواز آتی تھی!", "nod"),
                           ("dadi", "और फिर उस भूत ने धीरे से कहा... मुझे... भूख... लगी है!", "اور پھر اس بھوت نے دھیرے سے کہا... مجھے... بھوک... لگی ہے!", "nod")),
                  ("dudi", "द... दादी! अब सोने का टाइम है, ऐसी कहानी क्यों?", "د... دادی! اب سونے کا ٹائم ہے، ایسی کہانی کیوں؟", "shiver"),
                  ("dadi", "हाहा! डरपोक! चलो, अब सो जाओ!", "ہاہا! ڈرپوک! چلو، اب سو جاؤ!", "laugh")],
                 who=["dadi", "dudi", "damdam"], fx=[[0.4, "sparkles", 0.5, 0.3]])
        self.interlude()
        # 2. the noise
        noise = {"dadi": ("खट! खट! छन्न!", "کھٹ! کھٹ! چھن!"), "ammi": ("हाहाहा! ओहो! नहीं नहीं!", "ہاہاہا! اوہو! نہیں نہیں!"),
                 "mano": ("टन! टन! धप!", "ٹن! ٹن! دھپ!"), "pet": ("चप चप! खच खच!", "چپ چپ! کھچ کھچ!")}[culprit]
        self.add([self.N("आधी रात को... एक अजीब सी आवाज़ आई...", "آدھی رات کو... ایک عجیب سی آواز آئی..."), self.N(noise[0], noise[1]),
                  ("dudi", "प... परी! तुमने सुना?", "پ... پری! تم نے سنا؟", "shiver"), ("damdam", "हाँ! भ... भूत!", "ہاں! بھ... بھوت!", "shiver")],
                 who=["dudi", "damdam"], sfx=[[3.0, "drop", 0.6], [3.6, "drop", 0.6]], cam={"zoom": [1.0, 1.2], "focus": [0.5, 0.6]})
        # 3. wake up Abbu (he's scared too)
        self.add([("dudi", "अब्बू! अब्बू! उठो! घर में भूत है!", "ابو! ابو! اٹھو! گھر میں بھوت ہے!", "jump"),
                  ("abbu", "भूत? ...हुंह, भूत-वूत कुछ नहीं होता!", "بھوت؟ ...ہنہ، بھوت ووت کچھ نہیں ہوتا!", "nod"),
                  self.N(noise[0], noise[1]),
                  ("abbu", "मैं... डर नहीं रहा! मैं तो... ठंड से काँप रहा हूँ!", "میں... ڈر نہیں رہا! میں تو... ٹھنڈ سے کانپ رہا ہوں!", "shiver")],
                 who=["dudi", "abbu", "damdam"], acts={"abbu": [[0, "sleep"]]}, sfx=[[0.2, "snore"]])
        self.used.append("abbu")
        # 4. the brave team with an umbrella
        self.add([self.alt(("damdam", "डरो मत! हम तीनों साथ हैं! और मेरे पास... छाता है!", "ڈرو مت! ہم تینوں ساتھ ہیں! اور میرے پاس... چھتری ہے!", "jump"),
                           ("damdam", "बहादुर बनो! भूत से लड़ने के लिए मेरे पास... दादी का छाता है!", "بہادر بنو! بھوت سے لڑنے کے لیے میرے پاس... دادی کی چھتری ہے!", "jump")),
                  ("abbu", "छाता? भूत से बारिश होगी क्या?", "چھتری؟ بھوت سے بارش ہوگی کیا؟", "shake"),
                  self.N("और तीनों दबे पाँव चल पड़े... आवाज़ की तरफ़...", "اور تینوں دبے پاؤں چل پڑے... آواز کی طرف...")],
                 who=["damdam", "dudi", "abbu"], props=[self.st.P("umbrella", 0.3, size=0.1, color="yellow")],
                 acts={w: [[5.5, "walk"]] for w in ("damdam", "dudi", "abbu")})
        self.add([self.N("तभी... कोई पीछे से आया!", "تبھی... کوئی پیچھے سے آیا!"), ("mano" if culprit != "mano" else "pet", "meow!" if culprit != "mano" else babble_sound(self.guest)),
                  ("abbu", "आआआ! भूत!", "آآآ! بھوت!", "jump"),
                  self.N("पर वो तो... मानो थी! हाहाहा!", "پر وہ تو... مانو تھی! ہاہاہا!") if culprit != "mano" else
                  self.N("पर वो तो... {G} था! हाहाहा!", "پر وہ تو... {G} تھا! ہاہاہا!")],
                 who=["abbu", "dudi", "mano" if culprit != "mano" else "pet"], acts={"abbu": [[2.5, "jump"], [3.4, "roll"]]}, sfx=[[2.5, "boing"]])
        self.add([("abbu", "मैं डरा नहीं था! मैं तो... बच्चों को डराने की प्रैक्टिस कर रहा था!", "میں ڈرا نہیں تھا! میں تو... بچوں کو ڈرانے کی پریکٹس کر رہا تھا!", "shake"),
                  ("damdam", "हाँ हाँ अब्बू... हमें पता है!", "ہاں ہاں ابو... ہمیں پتا ہے!", "laugh")], who=["abbu", "damdam", "dudi"])
        self.add([self.N("आपको क्या लगता है, ये भूत कौन है? कमेंट में अपना अंदाज़ा लिखो!", "آپ کو کیا لگتا ہے، یہ بھوت کون ہے؟ کمنٹ میں اپنا اندازہ لکھو!"), self.N(noise[0], noise[1])],
                 who=["dudi", "damdam"], text=[{"value": "?", "start": 0.3, "end": 9, "color": "purple", "y": 0.18, "size": 0.18}], sfx=[[3.5, "drop", 0.6]])
        # 5. the reveal
        if culprit == "dadi":
            self.add([("damdam", "एक... दो... तीन... बत्ती जलाओ!", "ایک... دو... تین... بتی جلاؤ!", "jump"),
                      self.N("और भूत निकलीं... दादी! आधी रात को हलवा बना रही थीं!", "اور بھوت نکلیں... دادی! آدھی رات کو حلوہ بنا رہی تھیں!"),
                      ("dadi", "अरे! मुझे भूख लगी थी... और आधी रात का हलवा सबसे मीठा होता है!", "ارے! مجھے بھوک لگی تھی... اور آدھی رات کا حلوہ سب سے میٹھا ہوتا ہے!", "laugh"),
                      ("dudi", "दादी! आप ही तो भूतों की कहानी सुना रही थीं!", "دادی! آپ ہی تو بھوتوں کی کہانی سنا رہی تھیں!", "laugh")],
                     who=["damdam", "dadi", "dudi"], bg="room", fx=[[2.0, "sparkles", 0.5, 0.4]], sfx=[[1.8, "tada"]])
            moral = ("अंधेरे में डर लगे, तो पहले बत्ती जलाओ... ज़्यादातर भूत, दादी निकलती हैं!", "اندھیرے میں ڈر لگے، تو پہلے بتی جلاؤ... زیادہ تر بھوت، دادی نکلتی ہیں!")
        elif culprit == "ammi":
            self.add([("damdam", "एक... दो... तीन... बत्ती जलाओ!", "ایک... دو... تین... بتی جلاؤ!", "jump"),
                      self.N("और भूत निकलीं... अम्मी! आधी रात को अपना ड्रामा देख रही थीं!", "اور بھوت نکلیں... امی! آدھی رات کو اپنا ڈرامہ دیکھ رہی تھیں!"),
                      ("ammi", "श्श्श! आख़िरी क़िस्त है! आज पता चलेगा कि बहू ने सास को माफ़ किया या नहीं!", "ششش! آخری قسط ہے! آج پتا چلے گا کہ بہو نے ساس کو معاف کیا یا نہیں!", "shake"),
                      ("abbu", "इसके लिए मेरी नींद ख़राब की?", "اس کے لیے میری نیند خراب کی؟", "sad"), ("ammi", "बैठो, तुम भी देखो!", "بیٹھو، تم بھی دیکھو!", "laugh")],
                     who=["damdam", "ammi", "abbu"], bg="room", fx=[[2.0, "sparkles", 0.5, 0.4]], sfx=[[1.8, "tada"]])
            moral = ("डर लगे तो छुपो मत... बड़ों को बताओ और साथ मिलकर देखो!", "ڈر لگے تو چھپو مت... بڑوں کو بتاؤ اور ساتھ مل کر دیکھو!")
        elif culprit == "mano":
            self.add([("damdam", "एक... दो... तीन... बत्ती जलाओ!", "ایک... دو... تین... بتی جلاؤ!", "jump"),
                      self.N("और भूत निकली... मानो! {T} के साथ खेल रही थी!", "اور بھوت نکلی... مانو! {T} کے ساتھ کھیل رہی تھی!"), ("mano", "meow meow!"),
                      ("dudi", "मानो! तुमने तो हमारी जान ही निकाल दी!", "مانو! تم نے تو ہماری جان ہی نکال دی!", "laugh")],
                     who=["damdam", "mano", "dudi"], bg="room", props=[self.tp(0.5, size=0.1, motion="spin")], acts={"mano": [[2.0, "jump"], [3.0, "roll"]]},
                     fx=[[2.0, "sparkles", 0.5, 0.4]], sfx=[[1.8, "tada"]])
            moral = ("अंधेरे से डरो मत! पहले देखो, फिर सोचो... भूत अक्सर बिल्ली निकलते हैं!", "اندھیرے سے ڈرو مت! پہلے دیکھو، پھر سوچو... بھوت اکثر بلی نکلتے ہیں!")
        else:
            self.add([("damdam", "एक... दो... तीन... बत्ती जलाओ!", "ایک... دو... تین... بتی جلاؤ!", "jump"),
                      self.N("और भूत निकला... {G}! खिड़की से अंदर आकर {GF} खा रहा था!", "اور بھوت نکلا... {G}! کھڑکی سے اندر آ کر {GF} کھا رہا تھا!"), ("pet", babble_sound(self.guest)),
                      ("damdam", "{G}, तुम्हें भूख लगी थी? तो दरवाज़े से आते, भूत बनकर नहीं!", "{G}، تمہیں بھوک لگی تھی؟ تو دروازے سے آتے، بھوت بن کر نہیں!", "laugh")],
                     who=["damdam", "pet", "dudi"], bg="room", acts={"pet": [[2.0, "eat"], [5.0, "hop"]]}, fx=[[2.0, "sparkles", 0.5, 0.4]], sfx=[[1.8, "tada"]])
            moral = ("डर लगे तो बड़ों के साथ जाकर देखो... ज़्यादातर डर सिर्फ़ हमारे दिमाग़ में होता है!", "ڈر لگے تو بڑوں کے ساتھ جا کر دیکھو... زیادہ تر ڈر صرف ہمارے دماغ میں ہوتا ہے!")
        self.interlude()
        # 6. callback: Abbu
        self.add([("dudi", "वैसे अब्बू... आप तो डरे ही नहीं थे ना?", "ویسے ابو... آپ تو ڈرے ہی نہیں تھے نا؟", "laugh"),
                  self.alt(("abbu", "बिल्कुल नहीं! ...अच्छा, आज रात मैं तुम्हारे कमरे में सो जाऊँ?", "بالکل نہیں! ...اچھا، آج رات میں تمہارے کمرے میں سو جاؤں؟", "shiver"),
                           ("abbu", "बिल्कुल नहीं! पर... आज रात बत्ती जला के सोते हैं। तुम्हारे लिए!", "بالکل نہیں! پر... آج رات بتی جلا کے سوتے ہیں۔ تمہارے لیے!", "shiver"))],
                 who=["dudi", "abbu", "damdam"], bg="room", fx=[[4.5, "stars", 0.5, 0.35]], acts={"damdam": [[4.6, "laugh"]]})
        self.ending("damdam", moral, ("आपको सबसे ज़्यादा डर किस चीज़ से लगता है? कमेंट में बताओ!", "آپ کو سب سے زیادہ ڈر کس چیز سے لگتا ہے؟ کمنٹ میں بتاؤ!"))
        self.meta = dict(culprit=culprit)

    # ------------------------------------------------------------- 6. madad: a lost baby animal finds its mama
    def g_madad(self):
        r = self.r
        k = self.V["kind"]
        Tr = self.V["roman"]
        self.title = dict(roman=f"Baby {Tr} Ki Mama Kahan?", hi=self.s.fmt("{nanhe} {T} की मम्मा", 0), ur=self.s.fmt("{nanhe} {T} کی ماما", 1), thumb="MAMA KAHAN?")
        fly = k in FLOAT
        baby = lambda x, y=None, **kw: self.tp(x, y if y is not None else (0.5 if fly else None), 0.09, baby=True, **kw)
        mama = lambda x, **kw: self.tp(x, 0.4 if fly else None, 0.17, **kw)
        self.cold_open([("damdam", "देखो! वो रही! वो रही उसकी मम्मा!", "دیکھو! وہ رہی! وہ رہی اس کی ماما!", "jump"),
                        self.N("एक नन्हा सा {T}... और उसकी मम्मा... क्या वो मिल पाएँगे?", "ایک ننھا سا {T}... اور اس کی ماما... کیا وہ مل پائیں گے؟")],
                       who=["damdam", "dudi"], bg=self.bg, props=[baby(0.5)])
        self.title_card()
        # 1. finding the baby
        self.add([self.N("एक दिन, बंटी और परी पार्क में खेल रहे थे... तभी...", "ایک دن، بنٹی اور پری پارک میں کھیل رہے تھے... تبھی..."),
                  ("damdam", "श्श्श! सुनो... कोई रो रहा है!", "ششش! سنو... کوئی رو رہا ہے!", "surprised"),
                  ("dudi", "अरे! ये तो एक छोट{aa} स{aa} {T} है! अकेल{aa}!", "ارے! یہ تو ایک چھوٹ{aa} س{aa} {T} ہے! اکیل{aa}!", "surprised")],
                 who=["dudi", "damdam"], props=[baby(0.5, start=3.0)], fx=[[3.0, "sparkles", 0.5, 0.55]], sfx=[[2.5, "twinkle"]])
        self.add([self.alt(("damdam", "बेचार{aa}! ये अपनी मम्मा से बिछड़ {gaya} है!", "بیچار{aa}! یہ اپنی ماما سے بچھڑ {gaya} ہے!", "sad"),
                           ("damdam", "देखो, कैसे काँप रह{aa} है... ये अपनी मम्मा को ढूँढ रह{aa} है!", "دیکھو، کیسے کانپ رہ{aa} ہے... یہ اپنی ماما کو ڈھونڈ رہ{aa} ہے!", "sad")),
                  ("dudi", "डरो मत, छोटू! हम तुम्हारी मम्मा को ढूँढेंगे! पक्का!", "ڈرو مت، چھوٹو! ہم تمہاری ماما کو ڈھونڈیں گے! پکا!", "nod")],
                 who=["damdam", "dudi"], props=[baby(0.5)], fx=[[3.0, "hearts", 0.5, 0.5]], cam={"zoom": [1.1, 1.25], "focus": [0.5, 0.65]})
        # 2. ask the grown-ups (Abbu's joke)
        self.add([("dudi", "अब्बू! हमें इसकी मम्मा ढूँढनी है!", "ابو! ہمیں اس کی ماما ڈھونڈنی ہے!", "jump"),
                  self.alt(("abbu", "मुझे जानवरों से बिल्कुल डर नहीं लगता! लाओ, दिखाओ!", "مجھے جانوروں سے بالکل ڈر نہیں لگتا! لاؤ، دکھاؤ!", "nod"),
                           ("abbu", "मैं तो शेर से भी नहीं डरता! ये छोटू क्या चीज़ है!", "میں تو شیر سے بھی نہیں ڈرتا! یہ چھوٹو کیا چیز ہے!", "nod")),
                  self.N("और फिर {nanha} {T} आगे बढ़{aa}... और अब्बू... दो क़दम पीछे!", "اور پھر {nanha} {T} آگے بڑھ{aa}... اور ابو... دو قدم پیچھے!"),
                  ("damdam", "अब्बू! ये तो बच्चा है!", "ابو! یہ تو بچہ ہے!", "laugh")],
                 who=["dudi", "abbu", "damdam"], props=[baby([[0, 0.4], [6.5, 0.5]])], acts={"abbu": [[6.5, "surprised"], [7.0, "walk"]]},
                 pos=[0.2, [[0, 0.62], [6.8, 0.62], [8.0, 0.82]], 0.35])
        self.used.append("abbu")
        self.add([("abbu", "ठीक है! पर पार्क से बाहर, सड़क के पास, मेरा हाथ पकड़ के चलना!", "ٹھیک ہے! پر پارک سے باہر، سڑک کے پاس، میرا ہاتھ پکڑ کے چلنا!", "nod"),
                  ("dudi", "जी अब्बू!", "جی ابو!", "nod"), ("damdam", "पक्का!", "پکا!", "nod")], who=["abbu", "dudi", "damdam"])
        self.interlude()
        # 3. search 1: wrong mama (a different animal) -- funny
        other = r.choice([x for x in ("cow", "duck", "frog", "elephant", "chick", "dog") if x != k])
        on = VOCAB[other]
        self.s.set("O", on["hi"], on["ur"])
        self.s.set("Otha", "थी" if on["g_hi"] == "f" else "था", "تھی" if on["g_ur"] == "f" else "تھا")
        self.add([("dudi", "वो देखो! शायद वो इसकी मम्मा है!", "وہ دیکھو! شاید وہ اس کی ماما ہے!", "jump"),
                  self.N("पर वो तो एक {O} {Otha}! {O} ने {nanhe} {T} को देखा... और मुँह फेर लिया!", "پر وہ تو ایک {O} {Otha}! {O} نے {nanhe} {T} کو دیکھا... اور منہ پھیر لیا!"),
                  ("damdam", "बंटी! {O} की मम्मा, {T} की मम्मा कैसे हो सकती है?", "بنٹی! {O} کی ماما، {T} کی ماما کیسے ہو سکتی ہے؟", "laugh")],
                 who=["dudi", "damdam"], props=[baby(0.45), self.st.P(other, 0.75, size=0.15)], sfx=[[3.0, {"cow": "moo", "duck": "quack", "frog": "ribbit", "dog": "woof", "elephant": "trumpet"}.get(other, "boing"), 0.7]])
        # 4. search 2: rain / Mano
        if r.random() < 0.5:
            self.add([self.N("तभी... टप टप टप... बारिश शुरू हो गई!", "تبھی... ٹپ ٹپ ٹپ... بارش شروع ہو گئی!"),
                      ("damdam", "{nanha} {T} भीग जाएग{aa}! जल्दी, छाते के नीचे!", "{nanha} {T} بھیگ جائے گ{aa}! جلدی، چھتری کے نیچے!", "jump"),
                      self.N("और तीनों एक ही छाते के नीचे सिकुड़ कर बैठ गए।", "اور تینوں ایک ہی چھتری کے نیچے سکڑ کر بیٹھ گئے۔")],
                     who=["dudi", "damdam"], bg="rain", props=[self.st.P("umbrella", 0.5, size=0.2, color="yellow"), baby(0.5)], acts={"dudi": [[0, "shiver"]], "damdam": [[0, "shiver"]]})
        else:
            self.add([("mano", "meow!"), self.N("घर पहुँचते ही... मानो की नज़र {nanhe} {T} पे पड़ी!", "گھر پہنچتے ہی... مانو کی نظر {nanhe} {T} پہ پڑی!"),
                      ("damdam", "मानो! नहीं! ये हमारा मेहमान है!", "مانو! نہیں! یہ ہمارا مہمان ہے!", "shake"), ("mano", "meow..."),
                      self.N("और मानो ने... उसे प्यार से चाट लिया!", "اور مانو نے... اسے پیار سے چاٹ لیا!")],
                     who=["damdam", "mano", "dudi"], bg="room", props=[baby(0.5)], acts={"mano": [[0, "hop"], [7.5, "laugh"]]}, fx=[[8.0, "hearts", 0.5, 0.5]])
        self.interlude()
        # 5. the sad moment
        self.add([self.N("शाम हो गई... पर मम्मा कहीं नहीं मिली।", "شام ہو گئی... پر ماما کہیں نہیں ملی۔"),
                  ("damdam", "बंटी... अगर इसकी मम्मा कभी नहीं मिली तो?", "بنٹی... اگر اس کی ماما کبھی نہیں ملی تو؟", "sad"),
                  ("dudi", "सोचो, अगर हम अम्मी से बिछड़ जाएँ... कितना डर लगेगा ना?", "سوچو، اگر ہم امی سے بچھڑ جائیں... کتنا ڈر لگے گا نا؟", "sad")],
                 who=["dudi", "damdam"], bg="night", props=[baby(0.5)], cam={"zoom": [1.05, 1.2], "focus": [0.5, 0.62]})
        self.add([("dadi", "बच्चो, हर माँ अपने बच्चे की आवाज़ पहचानती है। उसे वहीं ले चलो जहाँ वो मिल{aa} थ{aa}... और उसे पुकारने दो।", "بچو، ہر ماں اپنے بچے کی آواز پہچانتی ہے۔ اسے وہیں لے چلو جہاں وہ مل{aa} تھ{aa}... اور اسے پکارنے دو۔", "nod"),
                  ("damdam", "दादी, आप सच में जीनियस हो!", "دادی، آپ سچ میں جینیس ہو!", "jump")], who=["dadi", "damdam", "dudi"], bg="night", fx=[[8.0, "stars", 0.5, 0.35]])
        # 6. the reunion
        self.add([self.N("अगली सुबह, उसी जगह... {nanhe} {T} ने पुकारा...", "اگلی صبح، اسی جگہ... {nanhe} {T} نے پکارا..."),
                  self.N("और दूर से... जवाब आया!", "اور دور سے... جواب آیا!"),
                  ("damdam", "देखो! वो रही! वो रही उसकी मम्मा!", "دیکھو! وہ رہی! وہ رہی اس کی ماما!", "jump")],
                 who=["dudi", "damdam"], props=[baby([[0, 0.4], [8, 0.62]]), mama([[0, 1.25], [5.5, 1.25], [7.5, 0.72]])],
                 sfx=[[5.0, "twinkle"]], fx=[[7.5, "hearts", 0.68, 0.5]])
        self.add([self.N("माँ और बच्चा... फिर से साथ!", "ماں اور بچہ... پھر سے ساتھ!"),
                  self.alt(("dudi", "बाय बाय छोटू! अपनी मम्मा का हाथ... मतलब पंजा... कभी मत छोड़ना!", "بائے بائے چھوٹو! اپنی ماما کا ہاتھ... مطلب پنجہ... کبھی مت چھوڑنا!", "wave"),
                           ("dudi", "बाय बाय छोटू! अब मम्मा की हर बात मानना... हमारी तरह!", "بائے بائے چھوٹو! اب ماما کی ہر بات ماننا... ہماری طرح!", "wave")),
                  ("damdam", "हाहा! बंटी!", "ہاہا! بنٹی!", "laugh")],
                 who=["dudi", "damdam"], props=[baby(0.6), mama(0.72)], fx=[[0.3, "hearts", 0.66, 0.45], [1.5, "sparkles", 0.66, 0.45]], boost=True)
        # 7. twist: the whole family comes to say thank you
        self.add([self.N("और अगले दिन... घर के दरवाज़े पे कौन आया?", "اور اگلے دن... گھر کے دروازے پہ کون آیا؟"),
                  ("dudi", "अरे! {nanha} {T}, उसकी मम्मा... और पूरा परिवार!", "ارے! {nanha} {T}، اس کی ماما... اور پورا خاندان!", "jump"),
                  ("abbu", "इतने सारे? अब मैं किसके पीछे छुपूँ?", "اتنے سارے؟ اب میں کس کے پیچھے چھپوں؟", "surprised")],
                 who=["dudi", "abbu", "damdam"], props=[baby(0.4), self.tp(0.52, 0.4 if fly else None, 0.12), self.tp(0.64, 0.35 if fly else None, 0.1)],
                 fx=[[4.0, "confetti", 0.5, 0.35]], acts={"damdam": [[7.0, "laugh"]]})
        self.ending("damdam", r.choice([("हर बच्चे को अपनी मम्मा चाहिए... जानवरों की भी मदद करो!", "ہر بچے کو اپنی ماما چاہیے... جانوروں کی بھی مدد کرو!"),
                                         ("अगर कोई खो जाए, तो डरो मत... बड़ों के साथ मिलकर मदद करो!", "اگر کوئی کھو جائے، تو ڈرو مت... بڑوں کے ساتھ مل کر مدد کرو!")]),
                    ("आपने कभी किसी जानवर की मदद की है? कमेंट में बताओ!", "آپ نے کبھی کسی جانور کی مدد کی ہے؟ کمنٹ میں بتاؤ!"))
        self.meta = dict(other=other)

    # ======================================================================== SHORTS (under 1 minute, one joke each)
    def short_end(self):
        self.add([self.N("ऐसी और मज़ेदार कहानियों के लिए, चैनल को सब्सक्राइब करो!", "ایسی اور مزے دار کہانیوں کے لیے، چینل کو سبسکرائب کرو!")],
                 who=["dudi", "damdam"], acts={"dudi": [[0, "wave"]], "damdam": [[0.2, "wave"]]}, fx=[[0.2, "hearts", 0.5, 0.4]], trans="none")

    def s_chashma(self):
        self.title = dict(roman="Dadi Ka Chashma", hi="दादी का चश्मा", ur="دادی کا چشمہ", thumb="CHASHMA?")
        self.add([("dadi", "मेरा चश्मा! किसी ने मेरा चश्मा देखा?", "میرا چشمہ! کسی نے میرا چشمہ دیکھا؟", "shake")], who=["dadi", "dudi"], trans="none",
                 cam={"zoom": [1.3, 1.1], "focus": [0.4, 0.5]})
        self.add([("dudi", "सोफ़े के नीचे नहीं है!", "صوفے کے نیچے نہیں ہے!", "roll"), ("damdam", "फ़्रिज में भी नहीं!", "فریج میں بھی نہیں!", "shake"),
                  ("abbu", "मेरे जूते में भी नहीं!", "میرے جوتے میں بھی نہیں!", "shake")], who=["dudi", "damdam", "abbu"], trans="none")
        self.add([("mano", "meow!"), ("damdam", "दादी... चश्मा तो आपकी नाक पे है!", "دادی... چشمہ تو آپ کی ناک پہ ہے!", "laugh"),
                  ("dadi", "अरे! तभी तो तुम सब इतने साफ़ दिख रहे थे!", "ارے! تبھی تو تم سب اتنے صاف دکھ رہے تھے!", "laugh")],
                 who=["damdam", "dadi", "mano"], trans="none", fx=[[1.0, "stars", 0.5, 0.3]])
        self.add([("dadi", "अच्छा... अब मेरा फ़ोन कहाँ है?", "اچھا... اب میرا فون کہاں ہے؟", "shake"),
                  ("abbu", "अम्मी... आप उसी पे तो बात कर रही हो!", "امی... آپ اسی پہ تو بات کر رہی ہو!", "laugh")], who=["dadi", "abbu"], trans="none")
        self.moral = ("चीज़ें ढूँढने से पहले, ख़ुद को भी देख लो!", "چیزیں ڈھونڈنے سے پہلے، خود کو بھی دیکھ لو!")
        self.short_end()

    def s_ekdo(self):
        self.title = dict(roman="Ammi Ki Ginti: Ek... Do...", hi="अम्मी की गिनती", ur="امی کی گنتی", thumb="EK... DO...")
        self.add([("ammi", "ये कमरा है या कबाड़ख़ाना? अभी साफ़ करो!", "یہ کمرہ ہے یا کباڑ خانہ؟ ابھی صاف کرو!", "shake"),
                  ("dudi", "बाद में अम्मी...", "بعد میں امی...", "sleep")], who=["ammi", "dudi", "damdam"], trans="none",
                 props=[self.st.P("ball", 0.4, size=0.07, color="red"), self.st.P("block", 0.6, size=0.07, color="blue"), self.st.P("yoyo", 0.5, size=0.06, color="purple")])
        self.add([("ammi", "अच्छा? मैं गिनती गिन रही हूँ... एक...", "اچھا؟ میں گنتی گن رہی ہوں... ایک...", "nod")], who=["ammi", "dudi", "damdam"], trans="none",
                 cam={"zoom": [1.0, 1.3], "focus": [0.25, 0.5]}, sfx=[[2.0, "twinkle"]])
        self.add([self.N("ज़ूऊऊम!", "زوووم!"), ("abbu", "मैं भी! मैं भी! मेरे मोज़े भी!", "میں بھی! میں بھی! میرے موزے بھی!", "walk")],
                 who=["dudi", "damdam", "abbu"], trans="none", pos=[[[0, 0.1], [1, 0.9], [2, 0.2]], [[0, 0.9], [1, 0.1], [2, 0.8]], [[0, -0.2], [3.0, 1.2]]],
                 acts={"dudi": [[0, "spin"]], "damdam": [[0, "spin"]]}, sfx=[[0.1, "whoosh"], [0.6, "whoosh"], [1.1, "whoosh"], [1.6, "pop"]])
        self.add([("ammi", "दो... अरे! सब साफ़? ढाई तक भी नहीं पहुँची!", "دو... ارے! سب صاف؟ ڈھائی تک بھی نہیں پہنچی!", "surprised"),
                  self.N("अम्मी की गिनती... दुनिया का सबसे तेज़ जादू!", "امی کی گنتی... دنیا کا سب سے تیز جادو!")],
                 who=["ammi", "dudi", "damdam"], trans="none", fx=[[0.5, "sparkles", 0.5, 0.5]], acts={"dudi": [[0, "nod"]], "damdam": [[0, "nod"]]})
        self.moral = ("अम्मी का कहना फ़ौरन मानो!", "امی کا کہنا فوراً مانو!")
        self.short_end()

    def s_paanch(self):
        self.title = dict(roman="Abbu Ke Paanch Minute", hi="अब्बू के पाँच मिनट", ur="ابو کے پانچ منٹ", thumb="5 MINUTE?")
        self.add([("abbu", "बस पाँच मिनट आँख बंद कर रहा हूँ... बस पाँच!", "بس پانچ منٹ آنکھ بند کر رہا ہوں... بس پانچ!", "sleep")], who=["abbu", "dudi"],
                 bg="meadow", trans="none", sfx=[[2.5, "snore"]])
        self.add([self.N("पाँच मिनट... दस मिनट... एक घंटा...", "پانچ منٹ... دس منٹ... ایک گھنٹہ..."), ("mano", "purr...")],
                 who=["abbu", "mano"], bg="meadow", trans="none", acts={"abbu": [[0, "sleep"]], "mano": [[1.5, "sleep"]]}, sfx=[[1.0, "snore"], [3.0, "snore"]])
        self.add([self.N("तीन घंटे बाद...", "تین گھنٹے بعد..."), ("abbu", "हम्म? पाँच मिनट हो गए?", "ہمم؟ پانچ منٹ ہو گئے؟", "surprised"),
                  ("damdam", "अब्बू! अब तो रात के खाने का टाइम है!", "ابو! اب تو رات کے کھانے کا ٹائم ہے!", "laugh"),
                  ("abbu", "अरे वाह! मतलब मैं सीधा खाने पे पहुँच गया!", "ارے واہ! مطلب میں سیدھا کھانے پہ پہنچ گیا!", "dance")],
                 who=["abbu", "damdam", "mano"], bg="night", trans="iris", acts={"mano": [[0, "sleep"]]})
        self.moral = ("दिन में ज़्यादा सोओगे, तो रात को उल्लू बनोगे!", "دن میں زیادہ سوؤ گے، تو رات کو الو بنو گے!")
        self.short_end()

    def s_shelf(self):
        Tr = self.V["roman"]
        self.title = dict(roman=f"Bunty Aur Upar Wala {Tr}", hi=self.s.fmt("बंटी और ऊपर वाल{aa} {T}", 0), ur=self.s.fmt("بنٹی اور اوپر وال{aa} {T}", 1), thumb=f"{Tr.upper()}!")
        self.add([("dudi", "मुझे वो {T} चाहिए! पर वो तो बहुत ऊपर है!", "مجھے وہ {T} چاہیے! پر وہ تو بہت اوپر ہے!", "jump")], who=["dudi"],
                 props=[self.tp(0.7, 0.25, 0.1)], trans="none", cam={"zoom": [1.0, 1.15], "focus": [0.6, 0.4]})
        self.add([self.N("कूदो... और ऊँचा... एक तकिया, दो तकिये, एक कुर्सी...", "کودو... اور اونچا... ایک تکیہ، دو تکیے، ایک کرسی..."),
                  self.N("और... धड़ाम!", "اور... دھڑام!"), ("dudi", "ऊफ़्फ़!", "اُف!", "sad")],
                 who=["dudi"], props=[self.tp(0.7, 0.25, 0.1)], acts={"dudi": [[0, "jump"], [1.0, "jump"], [2.0, "jump"], [4.2, "roll"]]},
                 sfx=[[4.2, "drop"]], fx=[[4.3, "stars", 0.5, 0.5]], trans="none")
        self.add([("damdam", "अम्मी, प्लीज़ वो {T} दे दोगी?", "امی، پلیز وہ {T} دے دیں گی؟", "nod"), ("ammi", "हाँ बेटा, ये लो!", "ہاں بیٹا، یہ لو!", "wave"),
                  ("dudi", "बस... इतना ही करना था?", "بس... اتنا ہی کرنا تھا؟", "surprised")],
                 who=["damdam", "ammi", "dudi"], props=[self.tp(0.45, size=0.1, start=3.0)], trans="none")
        self.moral = ("कभी कभी सबसे आसान रास्ता... प्यार से माँगना है!", "کبھی کبھی سب سے آسان راستہ... پیار سے مانگنا ہے!")
        self.add([self.N(*self.moral)], who=["dudi", "damdam"], trans="none", fx=[[0.3, "hearts", 0.5, 0.4]])
        self.short_end()

    def s_whoate(self):
        food = self.V["group"] == "food"
        self.title = dict(roman=f"{self.V['roman']} Kisne {'Khaya' if food else 'Liya'}?", hi=self.s.fmt("{T} किसने " + ("खाय{aa}?" if food else "{liya}?"), 0),
                          ur=self.s.fmt("{T} کس نے " + ("کھای{aa}؟" if food else "{liya}؟"), 1), thumb="KAUN?")
        if food:  # Urdu کھایا/کھائی
            self.title["ur"] = self.s.fmt("{T} کس نے " + ("کھایا؟" if self.V["g_ur"] == "m" else "کھائی؟"), 1)
        self.add([("damdam", "मेर{aa} {T}! किसने {liya}?", "میر{aa} {T}! کس نے {liya}؟", "surprised"), ("dudi", "मैंने नहीं! मानो ने!", "میں نے نہیں! مانو نے!", "shake")],
                 who=["damdam", "dudi", "mano"], trans="none", cam={"zoom": [1.2, 1.0], "focus": [0.4, 0.55], "shake": True})
        self.add([("mano", "meow! meow!"), self.N("मानो ने इशारा किया... अब्बू की तरफ़!", "مانو نے اشارہ کیا... ابو کی طرف!")], who=["mano", "abbu"], trans="none",
                 acts={"mano": [[0, "jump"]]})
        if food:
            self.add([("damdam", "अब्बू! आपकी मूँछों पे {T} लग{aa} है!", "ابو! آپ کی مونچھوں پہ {T} لگ{aa} ہے!", "laugh"),
                      ("abbu", "मैं तो... क्वालिटी चेक कर रहा था!", "میں تو... کوالٹی چیک کر رہا تھا!", "shake"), ("ammi", "पूरा खा कर?", "پورا کھا کر؟", "laugh")],
                     who=["damdam", "abbu", "ammi"], trans="none")
            self.moral = ("बिना पूछे किसी का खाना मत खाओ... अब्बू भी नहीं!", "بغیر پوچھے کسی کا کھانا مت کھاؤ... ابو بھی نہیں!")
        else:
            self.add([("abbu", "मैं तो बस... इसके साथ खेल रहा था! बचपन याद आ गया!", "میں تو بس... اس کے ساتھ کھیل رہا تھا! بچپن یاد آ گیا!", "dance"),
                      ("damdam", "अब्बू! आप तो सबसे बड़े बच्चे हो!", "ابو! آپ تو سب سے بڑے بچے ہو!", "laugh")],
                     who=["abbu", "damdam"], props=[self.tp(0.4, size=0.1)], trans="none")
            self.moral = ("किसी की चीज़ लो, तो पहले पूछ लो!", "کسی کی چیز لو، تو پہلے پوچھ لو!")
        self.add([("dudi", "और मानो बेक़सूर! सॉरी मानो!", "اور مانو بے قصور! سوری مانو!", "nod"), ("mano", "meow!")], who=["dudi", "mano"], trans="none",
                 fx=[[1.5, "hearts", 0.6, 0.45]])
        self.short_end()

    def s_copy(self):
        self.title = dict(roman="Bunty Copycat", hi="नक़लची बंटी", ur="نقلچی بنٹی", thumb="COPY!")
        self.add([self.N("आज बंटी ने ठान लिया... वो सब कुछ अब्बू जैसा करेगा!", "آج بنٹی نے ٹھان لیا... وہ سب کچھ ابو جیسا کرے گا!")], who=["abbu", "dudi"], trans="none")
        self.add([("abbu", "आह! अँगड़ाई!", "آہ! انگڑائی!", "jump"), ("dudi", "आह! अँगड़ाई!", "آہ! انگڑائی!", "jump"),
                  ("abbu", "मैं तीन पराठे खाऊँगा!", "میں تین پراٹھے کھاؤں گا!", "eat"), ("dudi", "मैं भी तीन!", "میں بھی تین!", "eat")], who=["abbu", "dudi"], trans="none")
        self.add([self.N("और फिर...", "اور پھر..."), ("abbu", "zzz... khrr..."), ("dudi", "zzz... khrr...")], who=["abbu", "dudi"], trans="none",
                 acts={"abbu": [[1.0, "sleep"]], "dudi": [[1.4, "sleep"]]}, sfx=[[1.2, "snore"], [2.2, "snore"]])
        self.add([("ammi", "वाह! तो अब दोनों मिलकर बर्तन भी धोएँगे!", "واہ! تو اب دونوں مل کر برتن بھی دھوئیں گے!", "laugh"),
                  ("dudi", "उम्म... अब मैं परी की नक़ल करूँगा!", "امم... اب میں پری کی نقل کروں گا!", "walk")],
                 who=["ammi", "abbu", "dudi"], trans="none", pos=[0.25, 0.5, [[0, 0.75], [5.0, 0.75], [6.5, 1.25]]])
        self.moral = ("बड़ों की अच्छी बातें कॉपी करो... ख़र्राटे नहीं!", "بڑوں کی اچھی باتیں کاپی کرو... خراٹے نہیں!")
        self.short_end()

    def s_zamana(self):
        Tr = self.V["roman"]
        self.title = dict(roman=f"Dadi Ka Zamana | {Tr}", hi="दादी का ज़माना", ur="دادی کا زمانہ", thumb="DADI POWER!")
        self.add([("dudi", "देखो दादी, मेरा {T}! आपके ज़माने में ऐसा कुछ था?", "دیکھو دادی، میرا {T}! آپ کے زمانے میں ایسا کچھ تھا؟", "jump"),
                  ("dadi", "हमारे ज़माने में...", "ہمارے زمانے میں...", "nod"), ("damdam", "ओह नो, फिर से ज़माना!", "اوہ نو، پھر سے زمانہ!", "shake")],
                 who=["dudi", "dadi", "damdam"], props=[self.tp(0.3, size=0.1)], trans="none", bg="park")
        self.add([("dadi", "लाओ, ज़रा मुझे दो!", "لاؤ، ذرا مجھے دو!", "wave"), self.N("और दादी ने ऐसा कमाल दिखाया कि...", "اور دادی نے ایسا کمال دکھایا کہ...")],
                 who=["dadi", "dudi", "damdam"], props=[self.tp([[0, 0.45], [4.0, 0.5]], [[0, 0.7], [4.0, 0.15]], 0.11, motion="spin")],
                 fx=[[3.5, "confetti", 0.5, 0.2]], sfx=[[3.5, "tada"]], trans="none", bg="park", acts={"dudi": [[3.5, "surprised"]], "damdam": [[3.6, "surprised"]]})
        self.add([("dudi", "वाह दादी! आप तो चैंपियन हो!", "واہ دادی! آپ تو چیمپئن ہو!", "clap"),
                  ("dadi", "दादी को कभी कम मत समझना, बच्चो!", "دادی کو کبھی کم مت سمجھنا، بچو!", "dance")], who=["dudi", "dadi", "damdam"], trans="none", bg="park")
        self.moral = ("बड़ों के पास बहुत सारे हुनर होते हैं... उनसे सीखो!", "بڑوں کے پاس بہت سارے ہنر ہوتے ہیں... ان سے سیکھو!")
        self.short_end()

    # ======================================================================== output
    def build(self, kind="main"):
        self.st.narrow = kind != "main"
        getattr(self, ("g_" if kind == "main" else "s_") + self.genre)()
        music = {"chor": "adventure", "surprise": "party", "shart": "adventure", "sach": "playful", "bhoot": "sleepy", "madad": "happy"}.get(self.genre, "playful")
        looks = {k: dict(v) for k, v in LOOKS.items()}
        looks["pet"] = dict(GUESTS[self.guest]["look"])
        topic = topic_key(self.genre, self.thing, kind)
        return {"title": self.title["roman"], "music": music, "seed": self.seed, "music_seed": 2024, "scenes": self.scenes,
                "topic": topic, "format": "story", "episode": kind == "main", "narrated": True, "cast": looks,
                "cast_names": ["Bunty", "Pari"], "intro": kind == "main", "outro": kind == "main",
                "saga": dict(genre=self.genre, thing=self.thing, guest=self.guest, kind=kind, title=self.title, moral=list(self.moral),
                             **getattr(self, "meta", {}))}


MAIN_GENRES = ("chor", "surprise", "shart", "sach", "bhoot", "madad")
SHORT_GENRES = ("chashma", "ekdo", "paanch", "shelf", "whoate", "copy", "zamana")
THINGS = {
    "chor": ["ball", "balloon", "kite", "yoyo", "xylophone", "crown", "gift", "block", "car", "train", "truck", "plane", "boat", "cake",
             "ice_cream", "juice", "apple", "banana", "watermelon", "orange_fruit", "umbrella", "cup"],
    "surprise": ["cake", "gift", "balloon", "ice_cream", "crown", "juice", "watermelon"],
    "shart": ["kite", "ball", "balloon", "block", "car", "boat", "plane", "yoyo", "truck", "train"],
    "sach": ["cake", "ice_cream", "juice", "watermelon", "cup", "xylophone", "car", "train", "crown", "gift"],
    "bhoot": ["ball", "xylophone", "yoyo", "balloon", "car", "train", "block"],
    "madad": ["chick", "duck", "bird", "frog", "butterfly", "cow", "dog", "cat", "elephant", "lion", "zebra"],
    # shorts: the ones that use the thing of the day
    "shelf": ["ball", "kite", "yoyo", "xylophone", "crown", "gift", "car", "train", "cake", "ice_cream", "juice", "apple", "banana", "watermelon"],
    "whoate": ["cake", "ice_cream", "juice", "apple", "banana", "watermelon", "orange_fruit", "ball", "yoyo", "car"],
    "zamana": ["kite", "yoyo", "ball", "balloon"],
}
PLACES = {"chor": ["living"], "surprise": ["living", "party"], "shart": ["park", "meadow", "beach"], "sach": ["living"], "bhoot": ["night"],
          "madad": ["park", "jungle"], "chashma": ["living"], "ekdo": ["bedroom"], "paanch": ["meadow"], "shelf": ["kitchen"], "whoate": ["kitchen"],
          "copy": ["living"], "zamana": ["park"]}
# Dec 2026: a story moves around: after a few scenes the family goes to the next place on its genre's route
# (the owner asked for characters that go from place to place instead of standing in one field).
ROUTES = {"chor": ["living", "kitchen", "garden", "street"], "surprise": ["living", "kitchen", "street", "garden"],
          "shart": ["park", "garden", "street", "meadow"], "sach": ["living", "kitchen", "school", "garden"],
          "bhoot": ["night", "bedroom", "living"], "madad": ["park", "jungle", "street", "garden"],
          "chashma": ["living", "garden"], "ekdo": ["bedroom", "living"], "paanch": ["meadow", "garden"], "shelf": ["kitchen", "living"],
          "whoate": ["kitchen", "living"], "copy": ["living", "school"], "zamana": ["park", "garden"]}
WATER = ("duck", "frog", "fish", "boat")


def topic_key(genre, thing, kind="main"):
    return f"sg_{genre}_{thing}" if kind == "main" or genre in ("shelf", "whoate", "zamana") else f"sg_{genre}"


# ------------------------------------------------------------------ choosing today's stories from the trends
def thing_heat(research=None):
    """{thing: 0..1} from the most-viewed recent Hindi/Urdu kids videos (docs/research.json, bot/viral.py)."""
    research = research if research is not None else _load(os.path.join(ROOT, "docs", "research.json"), {})
    h = vocab_heat(research.get("top_videos") or [], min_videos=1)
    own = research.get("own_topics") or {}  # our own hits (birthday -> cake, gift ...)
    for topic, v in own.items():
        for th in {"birthday": ["cake", "gift", "balloon"], "snow": ["ball"], "icecream": ["ice_cream"], "kite": ["kite"], "cars": ["car"],
                   "train": ["train"], "zoo": ["lion", "elephant"], "farm": ["cow", "chick"], "fruits": ["apple", "banana"]}.get(topic, []):
            h[th] = max(h.get(th, 0), min(1.0, 0.3 + 0.2 * v))
    return h


def genre_scores(stats=None):
    """How each genre does on our channel so far (views per day of its videos; docs/stats.json)."""
    stats = stats if stats is not None else _load(os.path.join(ROOT, "docs", "stats.json"), {})
    cats = stats.get("categories", {}) if isinstance(stats, dict) else {}
    out = {}
    for k, c in cats.items():
        if k.startswith("sg_") and c.get("score") is not None:
            g = k.split("_")[1]
            out.setdefault(g, []).append(c["score"])
    if not out:
        return {}
    avg = {g: sum(v) / len(v) for g, v in out.items()}
    top = max(avg.values()) or 1
    return {g: v / top for g, v in avg.items()}


def recent(history, days=8):
    rows = [h.get("saga") or {} for h in (history or [])[-days:]]
    return [r.get("genre") for r in rows], [r.get("thing") for r in rows], [s for r in rows for s in r.get("shorts", [])]


def plan_day(history, seed, research=None, stats=None, force=None):
    """-> dict(main=(genre, thing, guest, bg), shorts=[(genre, thing), (genre, thing)], why=str)"""
    r = random.Random(seed)
    heat = thing_heat(research)
    gs = genre_scores(stats)
    rg, rt, rs = recent(history)
    best, why = None, ""
    for g in MAIN_GENRES:
        if g in rg[-2:]:
            continue
        for t in THINGS[g]:
            if t in rt[-6:]:
                continue
            sc = 0.25 + heat.get(t, 0) + 0.5 * gs.get(g, 0.5) + r.random() * 0.35
            if force and (force == t or force == g):
                sc += 10
            if best is None or sc > best[0]:
                best = (sc, g, t)
    _, g, t = best
    why = f"{VOCAB[t]['en'] if t in VOCAB else t} is trending" if heat.get(t, 0) >= 0.3 else "fresh story"
    bg = r.choice(PLACES[g])
    if g == "madad" and t in WATER:
        bg = "beach"
    guest = r.choice(sorted(GUESTS))
    shorts = []
    pool = [s for s in SHORT_GENRES if s not in rs[-6:]] or list(SHORT_GENRES)
    r.shuffle(pool)
    for sg in pool[:2]:
        st = None
        if sg in THINGS:
            cands = sorted(THINGS[sg], key=lambda x: -(heat.get(x, 0) + r.random() * 0.3))
            st = t if t in THINGS[sg] else cands[0]
        shorts.append((sg, st or "ball"))
    return dict(main=(g, t, guest, bg), shorts=shorts, why=why)


def make_main(voice, seed, genre, thing, guest, bg):
    return Saga(voice, seed, thing, genre, guest, bg).build("main")


def make_short(voice, seed, genre, thing):
    s = Saga(voice, seed, thing, genre, None, PLACES.get(genre, ["room"])[0])
    return s.build("short")


# ------------------------------------------------------------------ posting text
def _fit(options, n=100):
    for t in options:
        if len(t) <= n:
            return t
    return options[-1][:n]


def title(story, brand, kind):
    S = story["saga"]
    t = S["title"]
    V = thing_info(S["thing"])
    if kind == "main":
        return _fit([f"{t['roman']} | {V['en']} Cartoon | {t['ur']} | {t['hi']} | Bunty Pari Cartoon",
                     f"{t['roman']} | {t['ur']} | {t['hi']} | Hindi Urdu Cartoon",
                     f"{t['roman']} | {t['ur']} | {t['hi']}"])
    return _fit([f"{t['roman']} | {t['ur']} | {t['hi']} #shorts #cartoon", f"{t['roman']} | {t['ur']} #shorts #cartoon"])


def description(story, brand, kind, chapters_text=""):
    S = story["saga"]
    t, m = S["title"], S.get("moral") or ["", ""]
    tag = "#hindicartoon #urducartoon #kidscartoon #moralstories #familycartoon #" + brand.replace(" ", "").lower()
    head = (f"😂 {t['hi']} | {t['ur']}\n"
            f"बंटी, परी, दादी, अम्मी, अब्बू और मानो बिल्ली की मज़ेदार कहानी, आसान हिंदी में।\n"
            f"بنٹی، پری، دادی، امی، ابو اور مانو بلی کی مزے دار کہانی، آسان اردو میں۔\n\n")
    if m[0]:
        head += f"✨ सीख: {m[0]}\n✨ سبق: {m[1]}\n"
    if kind != "main":
        return f"{head}\n#shorts {tag}"
    body = head + "\n"
    if chapters_text:
        body += chapters_text + "\n\n"
    body += (f"{t['roman']}: a family cartoon story in Hindi & Urdu with Bunty, Pari, Dadi, Ammi, Abbu and Mano the cat. "
             "Funny for kids, funnier for parents. Watch it together!\n\n"
             f"💬 कहानी कैसी लगी? कमेंट में बताओ! | کہانی کیسی لگی؟ کمنٹ میں بتاؤ!\n"
             f"🔔 {brand} को सब्सक्राइब करें | سبسکرائب کریں — नई कहानी रोज़ | نئی کہانی روز!\n\n{tag}")
    return body


GENRE_TAGS = {"chor": ["chor police cartoon", "detective cartoon", "mystery story for kids"], "surprise": ["birthday surprise cartoon", "dadi ki kahani", "family cartoon"],
              "shart": ["challenge cartoon", "abbu cartoon", "funny family cartoon"], "sach": ["sach aur jhooth", "moral story in urdu", "honesty story for kids"],
              "bhoot": ["bhoot wala cartoon", "funny ghost cartoon", "ghost story for kids"], "madad": ["animal cartoon", "baby animal cartoon", "lost baby story"],
              "chashma": ["dadi cartoon", "funny dadi"], "ekdo": ["ammi cartoon", "funny mom cartoon"], "paanch": ["abbu cartoon", "funny papa cartoon"],
              "shelf": ["funny kids cartoon"], "whoate": ["who ate it", "funny family cartoon"], "copy": ["copycat cartoon", "papa beta cartoon"],
              "zamana": ["dadi cartoon", "funny dadi"]}


def tags(story, brand, kind):
    S = story["saga"]
    V = thing_info(S["thing"])
    uses_thing = S["kind"] == "main" or S["genre"] in THINGS
    out = (["shorts"] if kind != "main" else []) + ([f"{V['roman'].lower()} cartoon", f"{V['en'].lower()} cartoon"] if uses_thing else []) + GENRE_TAGS.get(S["genre"], [])
    out += ["hindi cartoon", "urdu cartoon", "hindi kahaniya", "urdu kahani", "bachon ki kahani", "moral stories for kids", "family cartoon",
            "bunty pari cartoon", "cartoon story", "funny cartoon", "kids cartoon hindi", "dadi ki kahani", brand]
    seen, res = set(), []
    for x in out:
        if x.lower() not in seen:
            seen.add(x.lower()); res.append(x)
    return res


def thumb(story, out_jpg, three_d=False):
    """Bunty and Pari big, the thing of the day in the middle, 1-2 big words."""
    import subprocess
    import engine
    S = story["saga"]
    V = thing_info(S["thing"])
    p = {"type": V["kind"], "color": (V.get("colors") or [None])[0], "x": 0.5, "size": 0.17, "pop_in": False, "motion": "none"}
    if V["kind"] in FLOAT:
        p["y"], p["size"] = 0.45, 0.18
    face = {"chor": "surprised", "bhoot": "surprised", "sach": "sad", "madad": "surprised"}.get(S["genre"], "laugh")
    # close-up: big faces with big feelings, a bright burst behind them (what makes kids click)
    sc = {"duration": 3, "background": PLACES.get(S["genre"], ["room"])[0], "camera": {"zoom": [1.3, 1.3], "focus": [0.5, 0.66]},
          "burst": True,
          "characters": {"dudi": {"x": 0.25, "size": 1.12, "actions": [[0, "surprised"]], "mood": [[0, face]], "look": [0.8, 0]},
                         "damdam": {"x": 0.75, "size": 1.12, "facing": -1, "actions": [[0, "jump" if face != "sad" else "idle"]], "mood": [[0, "happy" if face != "sad" else "sad"]]}},
          "props": [p], "effects": [], "transition": "none"}
    if S["genre"] in ("surprise", "sach", "chashma", "zamana"):
        who = "dadi" if S["genre"] != "sach" else "ammi"
        sc["characters"][who] = {"x": 0.5, "size": 1.0, "facing": -1, "actions": [[0, "wave"]], "mood": [[0, "happy"]], "depth": -1}
        sc["characters"]["dudi"]["x"], sc["characters"]["damdam"]["x"] = 0.2, 0.8
        p["x"] = 0.64
    png = out_jpg[:-4] + ".png"
    st = {"title": "", "music": "happy", "seed": story.get("seed", 1), "scenes": [sc], "cast": story.get("cast"), "intro": False, "outro": False}
    if three_d:
        sc["camera"] = {"zoom": [1.12, 1.12], "focus": [0.5, 0.62]}  # 3D: a little wider so nobody is cut off
        try:
            import render3d
            render3d.still(st, 1.2, png, "long", size=(1920, 1080), title=S["title"]["thumb"])  # Dec 8: Full HD 3D thumbnail
        except Exception as e:  # never lose a thumbnail
            print("3D thumbnail failed, 2D used:", repr(e))
            engine.still(st, 1.2, png, "long", size=(1280, 720), title=S["title"]["thumb"])
    else:
        engine.still(st, 1.2, png, "long", size=(1280, 720), title=S["title"]["thumb"])
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", png, "-vf", "eq=saturation=1.3:contrast=1.08:brightness=0.02,unsharp=5:5:0.6",
                    "-q:v", "3", out_jpg], check=True)
    return out_jpg


# ------------------------------------------------------------------ registry (so the rest of the studio knows these topics)
def _load(p, default):
    try:
        return json.load(open(p))
    except Exception:
        return default


def register(story):
    """Save the topic so the dashboard, stats and growth bots can name it (merged into writer/narrate on import)."""
    S = story["saga"]
    key = story["topic"]
    V = thing_info(S["thing"])
    reg = _load(REGISTRY, {})
    reg[key] = {"bg": PLACES.get(S["genre"], ["room"])[0], "music": story["music"], "hero": [V["kind"], (V.get("colors") or [None])[0]], "items": [],
                "problem": "lost", "ending": "hearts", "keywords": [f"{V['roman'].lower()} cartoon"] + GENRE_TAGS.get(S["genre"], [])[:2],
                "en": S["title"]["roman"], "tr": {"hi": S["title"]["hi"], "ur": S["title"]["ur"]}, "moral": S.get("moral") or ["", ""],
                "search": S["title"]["roman"], "thumb": S["title"]["thumb"], "genre": S["genre"], "thing": S["thing"]}
    os.makedirs(os.path.dirname(REGISTRY), exist_ok=True)
    json.dump(reg, open(REGISTRY, "w"), indent=1, ensure_ascii=False)
    _merge({key: reg[key]})


def _merge(reg=None):
    from . import writer
    for k, A in (reg if reg is not None else _load(REGISTRY, {})).items():
        tr = dict(A["tr"])
        for lang in ("ar", "es", "pt", "id"):
            tr.setdefault(lang, A["en"])
        writer.TOPICS.setdefault(k, {"bg": A["bg"], "music": A["music"], "hero": tuple(A["hero"]), "items": [], "problem": A["problem"],
                                     "ending": A["ending"], "keywords": A["keywords"], "en": A["en"], "tr": tr})
        writer.THUMB_WORDS.setdefault(k, A["thumb"])
        narrate.MORAL.setdefault(k, tuple(A["moral"]))
        narrate.SEARCH.setdefault(k, A["search"])


try:
    _merge()
except Exception as e:  # never break the studio over the registry
    print("saga registry skipped:", e)


# ------------------------------------------------------------------ how many different stories?
def variety():
    """An honest count of different MAIN stories the parts can make. Not counted: camera moves, timing,
    music and which way characters stand (those change every scene too)."""
    own = {  # the genre's own choices
        "chor": len(THINGS["chor"]) * 5 * math.perm(3, 2) * 2,       # thing x thief x 2 suspects (ordered) x who gives the gift
        "surprise": len(THINGS["surprise"]) * 2 * 2 * 2 * 2,         # thing x Dadi/Ammi x cat/guest mess x twist x moral
        "shart": len(THINGS["shart"]) * 2,                           # thing x moral
        "sach": len(THINGS["sach"]) * 2,                             # thing x moral
        "bhoot": len(THINGS["bhoot"]) * 4,                           # thing x ghost
        "madad": len(THINGS["madad"]) * 5 * 2 * 2,                   # baby animal x wrong mama x rain/cat x moral
    }
    n_jokes = len(DADI_SAYINGS) + len(ABBU_JOKES) + len(AMMI_JOKES)
    family = n_jokes * (n_jokes - 1)                                 # two different family joke moments per story
    total = sum(own[g] * len(PLACES[g]) * 2 ** 3 for g in own)       # x 3 moments written in two versions
    return total * family * len(GUESTS) * len(CLIFFS) * len(BYE) * len(REWIND)


if __name__ == "__main__":
    print(f"different main stories: {variety():,} (plus {len(SHORT_GENRES)} kinds of Shorts)")


# ------------------------------------------------------------------ dashboard page (docs/saga.json -> "Kahani tool" in docs/index.html)
DASH_CAST = [("🧒", "Bunty", "6 saal ka shararti bhai, khud ko jasoos samajhta hai"), ("👧", "Pari", "8 saal ki samajhdar badi behan, har plan usi ka"),
             ("👵", "Dadi", "chashma naak par, phir bhi dhoond rahi hain; har mushkil ka nuskha: adrak wali chai"),
             ("👨", "Abbu", "\"bas paanch minute\", samose ke diwane, expert plan jo kabhi nahi chalta"),
             ("👩", "Ammi", "\"ek... do...\" aur dhai se pehle sab line mein"), ("🐱", "Mano", "ghar ki billi, har gadbad mein shamil"),
             ("🐵", "Mohalle ke dost", "Golu bandar, Tommy kutta, Moti haathi, Chuchu, Pinku, Bholu, Cheeku, Dino, Tappu")]
DASH_GENRES = [("🕵️", "Chor kaun?", "cheez gayab, jasoos Bunty, mazedaar shak, suraagh, twist"),
               ("🎂", "Surprise party", "Dadi ya Ammi ki salgirah ka secret plan, Abbu sab bata deta hai"),
               ("🏆", "Abbu ka challenge", "Abbu bamuqabla bachay: jo haarega woh bartan dhoyega"),
               ("🤥", "Sach ya jhoot", "Bunty se kuch toot gaya, jhoot barhta gaya, phir sach"),
               ("👻", "Ghar mein bhoot", "aadhi raat ki awaaz, darpok Abbu, aur bhoot nikla... Dadi?"),
               ("🐣", "Mama kahan?", "gumshuda janwar ke bachay ko us ki ma se milana")]
DASH_SHORTS = [("👓", "Dadi ka chashma", "naak par hai!"), ("✋", "Ammi ki ginti", "ek... do... sab saaf"), ("😴", "Abbu ke paanch minute", "teen ghante"),
               ("📦", "Upar wali cheez", "maang lo, aasaan hai"), ("🍰", "Kisne khaya?", "Abbu ki moonchhon par saboot"),
               ("🪞", "Naqalchi Bunty", "Abbu ki naqal, kharrate bhi"), ("💪", "Dadi ka zamana", "Dadi champion")]


def write_dashboard(path=None, plan=None, main=None):
    path = path or os.path.join(ROOT, "docs", "saga.json")
    d = _load(os.path.join(ROOT, "docs", "batches.json"), {})
    recent = []
    for b in d.get("batches", []):
        if any(str(t).startswith("sg_") for t in (b.get("topic_keys") or {}).values()):
            recent.append({"date": b.get("date"), "status": b.get("status"), "titles": [it.get("title", "").split(" | ")[0] for it in b.get("items", [])]})
    out = {"variety": variety(), "variety_crore": variety() // 10 ** 7,
           "cast": [dict(emoji=e, name=n, about=a) for e, n, a in DASH_CAST],
           "genres": [dict(emoji=e, name=n, about=a) for e, n, a in DASH_GENRES],
           "shorts": [dict(emoji=e, name=n, about=a) for e, n, a in DASH_SHORTS],
           "recent": recent[:14], "updated": dt.datetime.now(dt.timezone.utc).isoformat(timespec="minutes")}
    if main:
        out["today"] = {"title": main["saga"]["title"]["roman"], "why": (plan or {}).get("why", "")}
    else:
        old = _load(path, {})
        if old.get("today"):
            out["today"] = old["today"]
    json.dump(out, open(path, "w"), indent=1, ensure_ascii=False)
    return out
