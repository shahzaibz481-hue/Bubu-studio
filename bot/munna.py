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

CAST = {"munna": {"cast3d": "munna"}, "mama": {"cast3d": "mama"}}
NAMES = {"munna": ("मुन्ना", "منا", "Munna"), "mama": ("मामा", "ماما", "Mama")}
# Edge TTS voices (the tuning the owner already heard for the kids in Dec 2026): Munna a little girl, Mama a boy of 9.
saga.VOICES.update({
    "munna": dict(voice="hi-IN-SwaraNeural", rate="+7%", pitch="+8Hz", kid=1.16),
    "mama": dict(voice="hi-IN-SwaraNeural", rate="+6%", pitch="-6Hz", kid=1.08),
})
KIDS = ("munna", "mama")


def N(hi, ur):
    return ("N", hi, ur)


def M(hi, ur, act=None):
    return ("munna", hi, ur, act) if act else ("munna", hi, ur)


def K(hi, ur, act=None):  # K for "Mama" (M is Munna)
    return ("mama", hi, ur, act) if act else ("mama", hi, ur)


COLORS = {  # colour of the day for the props: (prop colour, hi, ur)
    "red": ("लाल", "لال"), "blue": ("नीली", "نیلی"), "yellow": ("पीली", "پیلی"), "green": ("हरी", "ہری"), "pink": ("गुलाबी", "گلابی"),
}
BYE = [("बाय बाय दोस्तो! मुन्ना और मामा की अगली कहानी देखना मत भूलना!", "بائے بائے دوستو! منا اور ماما کی اگلی کہانی دیکھنا مت بھولنا!"),
       ("कहानी अच्छी लगी? लाइक करो और चैनल को सब्सक्राइब करो!", "کہانی اچھی لگی؟ لائک کرو اور چینل کو سبسکرائب کرو!")]


class Story:
    def __init__(self, voice, seed, kind):
        self.r = random.Random(seed)
        self.seed, self.kind = seed, kind
        self.slots = saga.Slots("cup")
        self.st = saga.Stage(voice, self.r, self.slots, "garden", route=["garden"])
        self.st.narrow = kind == "short"
        self.scenes = []
        self.moral = ("", "")
        self.title = dict(roman="", hi="", ur="", thumb="")
        self.category = ""

    def add(self, lines, trees=None, **k):
        k.setdefault("who", ["munna", "mama"])
        sc = self.st.scene(lines, **k)
        if trees:
            sc["trees"] = trees
        self.scenes.append(sc)
        return sc

    def P(self, *a, **k):
        return self.st.P(*a, **k)

    def color(self):
        c = self.r.choice(sorted(COLORS))
        return c, COLORS[c]

    def bye(self):
        hi, ur = self.r.choice(BYE)
        self.add([N(hi, ur)], acts={"munna": [[0, "wave"]], "mama": [[0.2, "wave"]]}, fx=[[0.2, "sparkles", 0.5, 0.4]],
                 sfx=[[0.1, "twinkle"]])

    def done(self):
        return {"title": self.title["roman"], "music": "playful", "seed": self.seed, "music_seed": 2024 + self.seed % 7,
                "scenes": self.scenes, "cast": CAST, "topic": f"munna-{self.category}-{self.seed % 10000}",
                "munna": dict(category=self.category, title=self.title, moral=list(self.moral), kind=self.kind)}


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


SHORTS = {"ball": s_ball, "apple": s_apple, "rainbow": s_rainbow, "butterfly": s_butterfly}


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
    s.add([M("ठंडी चीज़ें... आइसक्रीम?", "ٹھنڈی چیزیں؟ آئس کریم؟", "laugh"), K("नहीं बुद्धू! फ़्रिज!", "نہیں بدھو! فریج!", "jump"),
           M("चलो किचन में!", "چلو کچن میں!", "walk")], bg="living")
    s.add([K("मिल गया! डिब्बा नंबर दो!", "مل گیا! ڈبہ نمبر دو!", "jump"),
           M("इसमें लिखा है: जहाँ पेड़ पे चिड़िया गाती है!", "اس میں لکھا ہے: جہاں پیڑ پہ چڑیا گاتی ہے!", "nod"),
           K("एक डिब्बा, दो डिब्बे! अब तीसरा कहाँ होगा?", "ایک ڈبہ، دو ڈبے! اب تیسرا کہاں ہوگا؟", "surprised")],
          bg="kitchen", props=[clue(2, 0.5)], sfx=[[0.3, "ding"]])
    s.add([M("बग़ीचे वाला पेड़! चलो जल्दी!", "باغیچے والا پیڑ! چلو جلدی!", "jump")], bg="kitchen")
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


MAINS = {"treasure": m_treasure}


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


def plan_day(seed, n_shorts=2, today=None):
    r = random.Random(seed)
    used = recent(today=today)
    mains = [k for k in MAINS if "main:" + k not in used] or list(MAINS)
    shorts = [k for k in SHORTS if "short:" + k not in used] or list(SHORTS)
    r.shuffle(shorts)
    return {"main": r.choice(mains), "shorts": shorts[:n_shorts]}


def make(voice, seed, key, kind):
    s = Story(voice, seed, kind)
    (MAINS if kind == "main" else SHORTS)[key](s)
    st = s.done()
    st["munna"]["key"] = key
    return st


def register(story, today=None):
    rows = _load(HISTORY, [])
    m = story["munna"]
    rows.append({"date": str(today or dt.date.today()), "story": f"{m['kind']}:{m['key']}", "title": m["title"]["roman"], "seed": story["seed"]})
    os.makedirs(os.path.dirname(HISTORY), exist_ok=True)
    json.dump(rows[-400:], open(HISTORY, "w"), ensure_ascii=False, indent=1)


# ====================================================================== posting text
def title(story, brand, kind):
    t = story["munna"]["title"]
    if kind == "main":
        return saga._fit([f"{t['roman']} | Munna Aur Mama | {t['ur']} | {t['hi']} | {brand}",
                          f"{t['roman']} | Munna Aur Mama | {t['ur']} | {t['hi']}", f"{t['roman']} | Munna Aur Mama"])
    return saga._fit([f"{t['roman']} | Munna Aur Mama | {t['ur']} #shorts #cartoon", f"{t['roman']} | Munna Aur Mama #shorts"])


def description(story, brand, kind):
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
    m = story["munna"]
    base = ["munna aur mama", "munna mama cartoon", "3d cartoon for kids", "hindi cartoon", "urdu cartoon", "kids stories",
            "moral stories for kids", "bachon ki kahani", "cartoon kahani", m["title"]["roman"].lower(), m["category"].replace("-", " "), brand]
    return base + (["shorts", "cartoon shorts"] if kind != "main" else [])
