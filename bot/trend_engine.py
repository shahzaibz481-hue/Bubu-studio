"""Trend engine: the studio grows its own topics from what is trending, with no AI and no paid service.

Every day the viral research (bot/viral.py) reads the most-viewed recent Hindi/Urdu kids videos.
This module looks for the things in those titles that our studio can draw (a lion, a kite, a
train ...). A hot thing that has no story of its own yet becomes a brand-new story topic, built
from parts: a place, a problem, a fix, an ending, a lesson, friends, music and a 4-line song, each
picked by a seed, in Hindi + Urdu + Roman. New topics are saved in data/auto_topics.json and merged
into the normal tables (writer / narrate / songs / episode / viral) through bot/autodata.py, so the
rest of the pipeline treats them like the hand-written ones. When nothing is trending, one new
evergreen topic is still added now and then, so the channel never runs out of fresh stories.

Nothing is posted from here: every video still waits for the owner's Approve."""
import datetime as dt
import json
import math
import os
import random
import re

from . import autodata

# ------------------------------------------------------------------ what the studio can draw
# key: (prop kind, colours or None, English, Roman, Hindi, Urdu, gender hi, gender ur, group, extra search words)
_V = [
    ("apple", ["red", "green"], "Apple", "Seb", "सेब", "سیب", "m", "m", "food", ["apple", "apples", "seb", "सेब", "سیب"]),
    ("banana", None, "Banana", "Kela", "केला", "کیلا", "m", "m", "food", ["banana", "kela", "केला", "کیلا"]),
    ("carrot", None, "Carrot", "Gajar", "गाजर", "گاجر", "f", "f", "food", ["carrot", "gajar", "गाजर", "گاجر"]),
    ("watermelon", None, "Watermelon", "Tarbooz", "तरबूज़", "تربوز", "m", "m", "food", ["watermelon", "tarbooz", "तरबूज", "تربوز"]),
    ("orange_fruit", None, "Orange", "Malta", "संतरा", "مالٹا", "m", "m", "food", ["orange fruit", "santra", "malta", "संतरा", "مالٹا", "کینو", "kinnow"]),
    ("ice_cream", None, "Ice Cream", "Ice Cream", "आइसक्रीम", "آئس کریم", "f", "f", "food", ["ice cream", "icecream", "kulfi", "आइसक्रीम", "آئس کریم"]),
    ("juice", ["orange", "red"], "Juice", "Juice", "जूस", "جوس", "m", "m", "food", ["juice", "जूस", "جوس"]),
    ("cake", None, "Cake", "Cake", "केक", "کیک", "m", "m", "food", ["cake", "केक", "کیک"]),
    ("cow", None, "Cow", "Gaaye", "गाय", "گائے", "f", "f", "animal", ["cow", "gaye", "gaay", "गाय", "گائے"]),
    ("dog", None, "Puppy", "Kutta", "कुत्ता", "کتا", "m", "m", "animal", ["dog", "puppy", "kutta", "कुत्ता", "کتا"]),
    ("cat", None, "Kitty", "Billi", "बिल्ली", "بلی", "f", "f", "animal", ["cat", "kitten", "kitty", "billi", "बिल्ली", "بلی", "meow"]),
    ("duck", None, "Duck", "Batakh", "बतख", "بطخ", "f", "f", "animal", ["duck", "ducks", "batakh", "बतख", "بطخ"]),
    ("lion", None, "Lion", "Sher", "शेर", "شیر", "m", "m", "animal", ["lion", "sher", "शेर", "شیر"]),
    ("elephant", None, "Elephant", "Haathi", "हाथी", "ہاتھی", "m", "m", "animal", ["elephant", "haathi", "hathi", "हाथी", "ہاتھی"]),
    ("frog", None, "Frog", "Mendak", "मेंढक", "مینڈک", "m", "m", "animal", ["frog", "mendak", "मेंढक", "مینڈک"]),
    ("bird", None, "Little Bird", "Chidiya", "चिड़िया", "چڑیا", "f", "f", "animal", ["bird", "birds", "chidiya", "chiriya", "चिड़िया", "چڑیا", "parrot", "tota", "तोता", "طوطا"]),
    ("chick", None, "Chick", "Chooza", "चूज़ा", "چوزہ", "m", "m", "animal", ["chick", "chicks", "chooza", "चूज़ा", "چوزہ", "murgi", "hen"]),
    ("fish", None, "Fish", "Machli", "मछली", "مچھلی", "f", "f", "animal", ["fish", "machli", "machhli", "मछली", "مچھلی"]),
    ("zebra", None, "Zebra", "Zebra", "ज़ेबरा", "زیبرا", "m", "m", "animal", ["zebra", "ज़ेबरा", "زیبرا"]),
    ("butterfly", ["purple", "pink", "blue", "orange"], "Butterfly", "Titli", "तितली", "تتلی", "f", "f", "animal", ["butterfly", "titli", "तितली", "تتلی"]),
    ("car", ["red", "blue", "yellow", "green"], "Car", "Gaari", "गाड़ी", "گاڑی", "f", "f", "vehicle", ["car", "cars", "gaari", "gadi", "कार", "کار"]),
    ("bus", None, "Bus", "Bus", "बस", "بس", "f", "f", "vehicle", ["school bus", "bus song", "bus"]),
    ("train", None, "Train", "Rail Gaari", "रेलगाड़ी", "ریل گاڑی", "f", "f", "vehicle", ["train", "rail gaadi", "rail gaari", "chuk chuk", "रेलगाड़ी", "ریل گاڑی"]),
    ("truck", None, "Truck", "Truck", "ट्रक", "ٹرک", "m", "m", "vehicle", ["truck", "trucks", "ट्रक", "ٹرک", "jcb", "tractor"]),
    ("plane", ["white", "blue"], "Airplane", "Hawai Jahaz", "हवाई जहाज़", "ہوائی جہاز", "m", "m", "vehicle", ["airplane", "aeroplane", "plane", "jahaz", "हवाई जहाज", "جہاز"]),
    ("boat", None, "Boat", "Kashti", "नाव", "کشتی", "f", "f", "vehicle", ["boat", "kashti", "naav", "नाव", "کشتی", "ship"]),
    ("van", None, "Van", "Van", "वैन", "وین", "f", "f", "vehicle", ["ice cream van", "van"]),
    ("ball", ["red", "blue", "orange", "green"], "Ball", "Gend", "गेंद", "گیند", "f", "f", "toy", ["ball", "gend", "गेंद", "گیند", "football", "cricket"]),
    ("balloon", ["red", "yellow", "blue", "pink"], "Balloon", "Gubbara", "गुब्बारा", "غبارہ", "m", "m", "toy", ["balloon", "balloons", "gubbara", "गुब्बारा", "غبارہ"]),
    ("block", ["red", "blue", "green"], "Blocks", "Block", "ब्लॉक", "بلاک", "m", "m", "toy", ["blocks", "building blocks", "lego"]),
    ("kite", ["red", "blue", "yellow"], "Kite", "Patang", "पतंग", "پتنگ", "f", "f", "toy", ["kite", "patang", "पतंग", "پتنگ"]),
    ("yoyo", ["purple", "red"], "Yo-Yo", "Yo-Yo", "यो-यो", "یویو", "m", "m", "toy", ["yoyo", "yo-yo", "yo yo"]),
    ("xylophone", None, "Xylophone", "Xylophone", "ज़ाइलोफ़ोन", "زائلوفون", "m", "m", "toy", ["xylophone", "piano", "music toy"]),
    ("gift", ["red", "blue", "green"], "Gift", "Tohfa", "तोहफ़ा", "تحفہ", "m", "m", "toy", ["gift", "present", "surprise egg", "tohfa", "तोहफ़ा", "تحفہ"]),
    ("crown", None, "Crown", "Taaj", "ताज", "تاج", "m", "m", "toy", ["crown", "taaj", "ताज", "تاج"]),
    ("star", ["yellow", "white"], "Star", "Taara", "तारा", "تارا", "m", "m", "sky", ["star", "stars", "twinkle", "taara", "tara", "तारा", "ستارہ", "تارا"]),
    ("moon", None, "Moon", "Chaand", "चाँद", "چاند", "m", "m", "sky", ["moon", "chaand", "chand", "चाँद", "چاند"]),
    ("cloud", None, "Cloud", "Baadal", "बादल", "بادل", "m", "m", "sky", ["cloud", "clouds", "baadal", "badal", "बादल", "بادل"]),
    ("sun_face", None, "Sun", "Sooraj", "सूरज", "سورج", "m", "m", "sky", ["sun", "sunshine", "sooraj", "suraj", "सूरज", "سورج"]),
    ("rainbow", None, "Rainbow", "Dhanak", "इंद्रधनुष", "دھنک", "m", "f", "sky", ["rainbow", "dhanak", "इंद्रधनुष", "دھنک", "قوس قزح"]),
    ("bubble", None, "Bubbles", "Bulbula", "बुलबुला", "بلبلہ", "m", "m", "sky", ["bubbles", "bubble", "bulbula", "बुलबुला", "بلبلہ"]),
    ("flower", ["pink", "yellow", "red", "purple"], "Flower", "Phool", "फूल", "پھول", "m", "m", "sky", ["flower", "flowers", "phool", "फूल", "پھول"]),
    ("nest", None, "Bird Nest", "Ghonsla", "घोंसला", "گھونسلا", "m", "m", "sky", ["nest", "ghonsla", "घोंसला", "گھونسلا"]),
    ("snowman", None, "Snowman", "Barf ka Putla", "बर्फ़ का पुतला", "برف کا پتلا", "m", "m", "sky", ["snowman", "barf", "बर्फ", "برف"]),
    ("toothbrush", None, "Toothbrush", "Toothbrush", "टूथब्रश", "ٹوتھ برش", "m", "m", "habit", ["toothbrush", "brush teeth", "brushing", "daant", "दाँत", "دانت"]),
    ("soap", None, "Soap", "Sabun", "साबुन", "صابن", "m", "m", "habit", ["soap", "hand wash", "wash hands", "sabun", "साबुन", "صابن"]),
    ("toybox", None, "Toy Box", "Khilonon ka Dabba", "खिलौनों का डिब्बा", "کھلونوں کا ڈبہ", "m", "m", "habit", ["toys", "toy box", "khilone", "खिलौने", "کھلونے"]),
]
VOCAB = {v[0]: dict(kind=v[0], colors=v[1], en=v[2], roman=v[3], hi=v[4], ur=v[5], g_hi=v[6], g_ur=v[7], group=v[8],
                    words=v[9]) for v in _V}

# ------------------------------------------------------------------ how each kind of thing becomes a story
GROUPS = {
    "animal": dict(bgs=["park", "meadow", "park", "rain", "snow"], music=["happy", "playful", "adventure"],
                   problems=["lost", "chase", "stuck", "shy"], endings=["hearts", "dance", "confetti", "rainbow"], corner=["animals", "numbers"],
                   titles=["{en} Friend", "Where is the {en}?", "Hello Little {en}", "Baby {en} Day", "{en} and Friends"]),
    "food": dict(bgs=["room", "park", "party", "meadow"], music=["happy", "party", "playful"],
                 problems=["share", "fall", "lost"], endings=["hearts", "confetti", "dance"], corner=["fruits", "colors", "numbers"],
                 titles=["Yummy {en}", "{en} Party", "Who Ate the {en}?", "{en} for Everyone"]),
    "vehicle": dict(bgs=["park", "meadow", "rain", "snow"], music=["adventure", "happy"],
                    problems=["stuck", "lost", "chase"], endings=["confetti", "rainbow", "dance"], corner=["vehicles", "colors"],
                    titles=["Little {en} Ride", "{en} Race Day", "Go Go {en}", "The Lost {en}"]),
    "toy": dict(bgs=["room", "park", "party", "meadow", "rain"], music=["playful", "happy", "party"],
                problems=["share", "fall", "lost", "stuck"], endings=["hearts", "confetti", "dance"], corner=["colors", "numbers", "shapes"],
                titles=["My New {en}", "{en} Play Day", "Where is my {en}?", "{en} Surprise"]),
    "sky": dict(bgs=["meadow", "night", "park", "night", "snow"], music=["happy", "sleepy", "playful"],
                problems=["lost", "chase", "awake"], endings=["rainbow", "hearts", "sleep", "confetti"], corner=["numbers", "colors"],
                titles=["Hello {en}", "{en} Magic Day", "Catch the {en}", "Our {en}"]),
    "habit": dict(bgs=["bathroom", "room"], music=["playful", "happy"],
                  problems=["splash", "fall"], endings=["bubbles", "hearts", "confetti"], corner=["habits"],
                  titles=["{en} Time", "Clean and Happy", "{en} Song Day"]),
}
OUTDOOR = {"park", "meadow", "beach", "rain", "snow", "night"}

MORALS = {
    "animal": [("जानवरों से प्यार करो, उन्हें तंग मत करो!", "جانوروں سے پیار کرو، انہیں تنگ مت کرو!"),
               ("छोटे जानवरों का ख़याल रखो!", "چھوٹے جانوروں کا خیال رکھو!"),
               ("दोस्त खो जाए तो मिलकर ढूँढो!", "دوست کھو جائے تو مل کر ڈھونڈو!")],
    "food": [("मिल बाँट कर खाओ, सबको ख़ुशी मिलेगी!", "مل بانٹ کر کھاؤ، سب کو خوشی ملے گی!"),
             ("खाने से पहले हाथ धोओ!", "کھانے سے پہلے ہاتھ دھوؤ!"),
             ("खाना ज़ाया मत करो!", "کھانا ضائع مت کرو!")],
    "vehicle": [("सड़क पर हमेशा बड़ों का हाथ पकड़ो!", "سڑک پر ہمیشہ بڑوں کا ہاتھ پکڑو!"),
                ("मिलकर काम करो, हर मुश्किल आसान!", "مل کر کام کرو، ہر مشکل آسان!"),
                ("अपनी बारी का इंतज़ार करो!", "اپنی باری کا انتظار کرو!")],
    "toy": [("खिलौने मिलकर खेलो!", "کھلونے مل کر کھیلو!"),
            ("खेलने के बाद खिलौने वापस रखो!", "کھیلنے کے بعد کھلونے واپس رکھو!"),
            ("गिर जाओ तो फिर से कोशिश करो!", "گر جاؤ تو پھر سے کوشش کرو!")],
    "sky": [("हर दिन नई ख़ुशी लाता है!", "ہر دن نئی خوشی لاتا ہے!"),
            ("दोस्तों के साथ हर पल ख़ास है!", "دوستوں کے ساتھ ہر پل خاص ہے!"),
            ("कुदरत से प्यार करो!", "قدرت سے پیار کرو!")],
    "habit": [("साफ़ रहो, सेहतमंद रहो!", "صاف رہو، صحت مند رہو!"),
              ("रोज़ अच्छी आदतें अपनाओ!", "روز اچھی عادتیں اپناؤ!")],
    "wet": [("बारिश में छाता लेकर निकलो!", "بارش میں چھتری لے کر نکلو!")],
    "cold": [("जब दोस्त को ठंड लगे, तो उसकी मदद करो!", "جب دوست کو ٹھنڈ لگے، تو اس کی مدد کرو!")],
    "awake": [("रात को जल्दी सो जाओ, सुबह जल्दी उठो!", "رات کو جلدی سو جاؤ، صبح جلدی اٹھو!")],
}

COLOR_WORD = {  # colour adjective by gender: (hi m, hi f, ur m, ur f)
    "red": ("लाल", "लाल", "لال", "لال"), "blue": ("नीला", "नीली", "نیلا", "نیلی"), "yellow": ("पीला", "पीली", "پیلا", "پیلی"),
    "green": ("हरा", "हरी", "ہرا", "ہری"), "pink": ("गुलाबी", "गुलाबी", "گلابی", "گلابی"), "orange": ("नारंगी", "नारंगी", "نارنجی", "نارنجی"),
    "purple": ("बैंगनी", "बैंगनी", "جامنی", "جامنی"), "white": ("सफ़ेद", "सफ़ेद", "سفید", "سفید"),
}
CUTE = ("प्यारा", "प्यारी", "پیارا", "پیاری")
NAME_FORMS = [("{hi} की कहानी", "{ur} کی کہانی"), ("{hi} वाला दिन", "{ur} والا دن"), ("{cute_hi} {hi}", "{cute_ur} {ur}"),
              ("{hi} और दोस्त", "{ur} اور دوست")]

# 4-line songs: two opening lines with the thing's name, two closing lines by group (Hindi, Urdu, Roman)
SONG_OPEN = [
    {"m": [("{X} आया, {X} आया, देखो कितना प्यारा,", None, "{R} aaya, {R} aaya, dekho kitna pyaara,"),
           ("{a} {b} बोले, सबसे न्यारा न्यारा!", None, "{a} {b} bole, sabse nyaara nyaara!")],
     "f": [("{X} आई, {X} आई, देखो कितनी प्यारी,", None, "{R} aayi, {R} aayi, dekho kitni pyaari,"),
           ("{a} {b} बोले, सबसे न्यारी न्यारी!", None, "{a} {b} bole, sabse nyaari nyaari!")],
     "ur_m": ["{X} آیا، {X} آیا، دیکھو کتنا پیارا،", "{ua} {ub} بولے، سب سے نیارا نیارا!"],
     "ur_f": ["{X} آئی، {X} آئی، دیکھو کتنی پیاری،", "{ua} {ub} بولے، سب سے نیاری نیاری!"]},
    {"n": [("ताली ताली बजाओ, {X} है आज ख़ास,", "تالی تالی بجاؤ، {X} ہے آج خاص،", "Taali taali bajao, {R} hai aaj khaas,"),
           ("{a} {b} के साथ, खेलें आस पास!", "{ua} {ub} کے ساتھ، کھیلیں آس پاس!", "{a} {b} ke saath, khelen aas paas!")]},
    {"n": [("ला ला ला, {X} {X}, आओ खेलें संग,", "لا لا لا، {X} {X}، آؤ کھیلیں سنگ،", "La la la, {R} {R}, aao khelen sang,"),
           ("झूमो नाचो गाओ, भर लो ख़ुशी के रंग!", "جھومو ناچو گاؤ، بھر لو خوشی کے رنگ!", "Jhoomo naacho gaao, bhar lo khushi ke rang!")]},
]
SONG_CLOSE = {
    "animal": [("प्यार से इसे सहलाओ, धीरे धीरे हाथ,", "پیار سے اسے سہلاؤ، دھیرے دھیرے ہاتھ،", "Pyaar se ise sehlaao, dheere dheere haath,"),
               ("जानवर हैं दोस्त हमारे, रहें हम सब साथ!", "جانور ہیں دوست ہمارے، رہیں ہم سب ساتھ!", "Jaanwar hain dost hamaare, rahen hum sab saath!")],
    "food": [("मिलकर बैठो, बाँट के खाओ,", "مل کر بیٹھو، بانٹ کے کھاؤ،", "Milkar baitho, baant ke khaao,"),
             ("सेहत बनाओ, ख़ुशियाँ पाओ!", "صحت بناؤ، خوشیاں پاؤ!", "Sehat banao, khushiyaan paao!")],
    "vehicle": [("पीं पीं पों पों, आगे बढ़ते जाओ,", "پیں پیں پوں پوں، آگے بڑھتے جاؤ،", "Peen peen pon pon, aage badhte jaao,"),
                ("सड़क पे बड़ों का, हाथ पकड़ के आओ!", "سڑک پہ بڑوں کا، ہاتھ پکڑ کے آؤ!", "Sadak pe badon ka, haath pakad ke aao!")],
    "toy": [("खेलो खेलो मिलकर, बारी बारी सब,", "کھیلو کھیلو مل کر، باری باری سب،", "Khelo khelo milkar, baari baari sab,"),
            ("खेल ख़त्म तो रख दो, खिलौने अपने अब!", "کھیل ختم تو رکھ دو، کھلونے اپنے اب!", "Khel khatam to rakh do, khilone apne ab!")],
    "sky": [("ऊपर देखो ऊपर, आसमान है नीला,", "اوپر دیکھو اوپر، آسمان ہے نیلا،", "Upar dekho upar, aasmaan hai neela,"),
            ("दोस्तों के संग हर दिन, लगता है रंगीला!", "دوستوں کے سنگ ہر دن، لگتا ہے رنگیلا!", "Doston ke sang har din, lagta hai rangeela!")],
    "night": [("चमके चमके रात, सो जाओ अब प्यारे,", "چمکے چمکے رات، سو جاؤ اب پیارے،", "Chamke chamke raat, so jaao ab pyaare,"),
              ("मीठे मीठे सपने, देखो सारे सारे!", "میٹھے میٹھے سپنے، دیکھو سارے سارے!", "Meethe meethe sapne, dekho saare saare!")],
    "habit": [("सुबह शाम रोज़, अच्छी आदत डालो,", "صبح شام روز، اچھی عادت ڈالو،", "Subah shaam roz, achhi aadat daalo,"),
              ("साफ़ सुथरे रहकर, सेहत को संभालो!", "صاف ستھرے رہ کر، صحت کو سنبھالو!", "Saaf suthre rehkar, sehat ko sambhaalo!")],
}

MAX_TOPICS = 80        # oldest unused auto topics are dropped beyond this
NEW_PER_DAY = 2        # at most this many new trend topics a day
EVERGREEN_EVERY = 3    # with no trend, still one new topic every few days


def _hit(word, text):
    if word.isascii():
        return re.search(r"(?<![a-z])" + re.escape(word.lower()) + r"(?:s|es)?(?![a-z])", text) is not None
    return word in text


def heat(rows, min_videos=2):
    """{vocab key: 0..1} from market rows (title + views_per_day): which drawable things are hot.
    A thing needs at least `min_videos` different hit videos, so one lucky title can't make a topic."""
    h, n = {}, {}
    for r in rows or []:
        t = " " + (r.get("title") or "").lower() + " "
        w = math.log10(1 + max(r.get("views_per_day") or 0, 0))
        for k, v in VOCAB.items():
            if any(_hit(x, t) for x in v["words"]):
                h[k] = h.get(k, 0.0) + w
                n[k] = n.get(k, 0) + 1
    h = {k: x for k, x in h.items() if n[k] >= min_videos}
    top = max(h.values()) if h else 1.0
    return {k: round(x / top, 3) for k, x in sorted(h.items(), key=lambda kv: -kv[1])}


def _hand_written_heroes():
    from . import writer
    return {T["hero"][0] for k, T in writer.TOPICS.items() if not k.startswith("t_")}


def build(key, seed):
    """A complete story topic about one drawable thing. Same key + seed -> same topic."""
    V = VOCAB[key]
    G = GROUPS[V["group"]]
    r = random.Random(f"{key}:{seed}")
    bg = r.choice(G["bgs"])
    if key in ("fish", "duck", "boat"):
        bg = r.choice(["beach", "park", "rain"])
    elif key == "snowman":
        bg = "snow"
    elif key in ("moon", "star"):
        bg = "night"
    elif key in ("plane", "kite", "cloud", "rainbow"):
        bg = r.choice(["meadow", "park"])
    weather = {"rain": "wet", "snow": "cold", "night": "awake"}.get(bg)
    problems = list(G["problems"])
    if weather:
        problems = [weather] * 2 + problems
    if key in ("balloon", "bubble"):
        problems.append("pop")
    problems = [p for p in problems if p != "awake" or bg == "night"]
    problem = r.choice(problems)
    endings = [e for e in G["endings"] if e != "sleep" or bg == "night"]
    if bg == "night":
        endings += ["sleep", "sleep"]
    if bg == "snow":
        endings.append("snowman")
    ending = r.choice(endings)
    music = "sleepy" if bg == "night" and ending == "sleep" else r.choice([m for m in G["music"] if m != "sleepy"] or ["happy"])
    color = r.choice(V["colors"]) if V["colors"] else None
    same = [k for k, x in VOCAB.items() if x["group"] == V["group"] and k != key and k not in ("snowman", "rainbow", "nest", "toybox")]
    r.shuffle(same)
    items = []
    for k in same[:r.choice([3, 4])]:
        c = VOCAB[k]["colors"]
        items.append((k, r.choice(c) if c else None))
    if not items:
        items = [("star", "yellow"), ("heart", "pink")]
    gh, gu = V["g_hi"], V["g_ur"]
    if color:
        cw = COLOR_WORD[color]
        hero_hi, hero_ur = f"{cw[0] if gh == 'm' else cw[1]} {V['hi']}", f"{cw[2] if gu == 'm' else cw[3]} {V['ur']}"
    else:
        hero_hi, hero_ur = f"{CUTE[0] if gh == 'm' else CUTE[1]} {V['hi']}", f"{CUTE[2] if gu == 'm' else CUTE[3]} {V['ur']}"
    nf = r.choice(NAME_FORMS)
    fill = dict(hi=V["hi"], ur=V["ur"], cute_hi=CUTE[0] if gh == "m" else CUTE[1], cute_ur=CUTE[2] if gu == "m" else CUTE[3])
    name_hi, name_ur = nf[0].format(**fill), nf[1].format(**fill)
    en = r.choice(G["titles"]).format(en=V["en"])
    moral = r.choice(MORALS.get(problem) or MORALS[V["group"]])
    # the song: opening pair (gender-aware) + closing pair (by group / night)
    op = r.choice(SONG_OPEN)
    if "n" in op:
        opening = [(h.replace("{X}", V["hi"]), u.replace("{X}", V["ur"]), ro.replace("{R}", V["roman"])) for h, u, ro in op["n"]]
    else:
        his = op["m" if gh == "m" else "f"]
        urs = op["ur_m" if gu == "m" else "ur_f"]
        ros = op["m" if gu == "m" else "f"]  # Roman follows the Urdu word
        opening = [(his[i][0].replace("{X}", V["hi"]), urs[i].replace("{X}", V["ur"]), ros[i][2].replace("{R}", V["roman"])) for i in range(2)]
    close = SONG_CLOSE["night" if bg == "night" else V["group"]]
    kw_en = [V["en"].lower(), f"{V['en'].lower()} cartoon", f"{V['en'].lower()} for kids", f"{V['roman'].lower()} cartoon",
             f"{V['roman'].lower()} ki kahani"]
    return {
        "bg": bg, "music": music, "hero": [key, color], "items": [list(i) for i in items], "problem": problem, "ending": ending,
        "keywords": list(dict.fromkeys(kw_en)), "en": en,
        "tr": dict(hi=name_hi, ur=name_ur, ar=en, es=en, pt=en, id=en),
        "hero_line": [hero_hi, hero_ur], "moral": list(moral), "corner": r.choice(G["corner"]),
        "search": f"{en} | {V['roman']} Cartoon for Kids", "thumb": (V["en"].upper() + "!")[:16],
        "song": [list(l) for l in opening + close], "script_words": [w for w in V["words"] if not w.isascii()],
        "word": key, "group": V["group"], "seed": seed,
    }


def load_file():
    try:
        return json.load(open(autodata.PATH, encoding="utf-8"))
    except Exception:
        return {"topics": {}, "log": []}


def update(rows, today=None, history=None, save=True):
    """Make new topics from today's trends. Returns the list of new topic keys."""
    today = today or dt.date.today()
    if history is None:
        try:
            history = json.load(open(os.path.join(os.path.dirname(autodata.PATH), "history.json")))
        except Exception:
            history = []
    data = load_file()
    topics = data.setdefault("topics", {})
    hot = heat(rows)
    have = _hand_written_heroes()
    made = []
    for k, v in hot.items():  # 1. trending things with no story of their own yet
        if len(made) >= NEW_PER_DAY or v < 0.15:
            break
        key = "t_" + k
        if key in topics:
            topics[key]["heat"] = v  # still hot: keep its heat fresh so it gets picked
            topics[key]["seen"] = str(today)
            continue
        if k in have:
            continue  # a hand-written story already has this hero
        topics[key] = dict(build(k, today.toordinal()), source="trend", heat=v, created=str(today), seen=str(today))
        made.append(key)
    last_new = max([t.get("created", "") for t in topics.values()] or [""])
    if not made and (not last_new or (today - dt.date.fromisoformat(last_new)).days >= EVERGREEN_EVERY):
        free = [k for k in VOCAB if "t_" + k not in topics and k not in have]  # 2. evergreen growth
        if free:
            k = random.Random(today.toordinal()).choice(free)
            topics["t_" + k] = dict(build(k, today.toordinal()), source="evergreen", heat=0.0, created=str(today), seen=str(today))
            made.append("t_" + k)
    used = {h.get("main") for h in history or []} | {x for h in history or [] for x in h.get("shorts", [])}
    if len(topics) > MAX_TOPICS:  # forget the oldest never-used ones
        drop = sorted([k for k in topics if k not in used], key=lambda k: topics[k].get("seen", ""))
        for k in drop[:len(topics) - MAX_TOPICS]:
            topics.pop(k)
    data.setdefault("log", []).append({"date": str(today), "new": made, "hot": dict(list(hot.items())[:8])})
    data["log"] = data["log"][-60:]
    data["updated"] = str(today)
    if save:
        os.makedirs(os.path.dirname(autodata.PATH), exist_ok=True)
        json.dump(data, open(autodata.PATH, "w", encoding="utf-8"), indent=1, ensure_ascii=False)
    register(topics)
    print("trend engine: new topics", made, "hot", list(hot.items())[:5])
    return made


def register(topics=None):
    """Merge auto topics into the live tables (also done by each module on import)."""
    from . import narrate, songs, viral, writer
    for key, A in (topics if topics is not None else autodata.topics()).items():
        merge_one(key, A, writer, narrate, songs, viral)
    try:
        from . import episode
        for key, A in (topics if topics is not None else autodata.topics()).items():
            episode.STORY_CORNER.setdefault(key, A.get("corner", "colors"))
    except Exception as e:  # the renderer may be missing in a light environment
        print("trend engine: episode tables not updated:", e)


def merge_one(key, A, writer=None, narrate=None, songs=None, viral=None):
    if writer is not None:
        writer.TOPICS[key] = {**{k: A[k] for k in ("bg", "music", "problem", "ending", "keywords", "en", "tr")},
                              "hero": tuple(A["hero"]), "items": [tuple(i) for i in A["items"]]}
        writer.THUMB_WORDS[key] = A.get("thumb", A["en"].upper())
    if narrate is not None:
        narrate.HERO[key] = tuple(A["hero_line"])
        narrate.MORAL[key] = tuple(A["moral"])
        narrate.SEARCH[key] = A["search"]
    if songs is not None:
        songs.STORY_SONGS[key] = [tuple(l) for l in A["song"]]
    if viral is not None:
        viral.EXTRA[key] = list(A.get("script_words", []))


def fresh(history, min_heat=0.15):
    """Trend topics that are hot and never posted, hottest first."""
    used = {h.get("main") for h in history or []} | {x for h in history or [] for x in h.get("shorts", [])}
    T = autodata.topics()
    keys = [k for k, A in T.items() if k not in used and A.get("source") == "trend" and A.get("heat", 0) >= min_heat]
    return sorted(keys, key=lambda k: (-T[k].get("heat", 0), T[k].get("created", "")))


def unused(history):
    used = {h.get("main") for h in history or []} | {x for h in history or [] for x in h.get("shorts", [])}
    return [k for k in autodata.topics() if k not in used]


def variety():
    """Rough count of different story videos the parts can make (for the dashboard / owner)."""
    n_topics = len(VOCAB)
    per = 0
    for k, V in VOCAB.items():
        G = GROUPS[V["group"]]
        same = sum(1 for x in VOCAB.values() if x["group"] == V["group"]) - 1
        combos_items = math.comb(max(same, 3), 3) + math.comb(max(same, 4), 4)
        per += (len(set(G["bgs"])) * (len(G["problems"]) + 1) * len(G["endings"]) * len(G["music"]) * max(len(V["colors"] or [1]), 1)
                * combos_items * len(NAME_FORMS) * len(G["titles"]) * len(SONG_OPEN) * 3)
    return n_topics, per


if __name__ == "__main__":
    print("things:", len(VOCAB), "story combinations (before daily scene randomness):", variety()[1])
