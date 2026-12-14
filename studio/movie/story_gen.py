"""Trend-led dialogue stories (Phase 22). Original comedy shapes for Mishi and Bobo, written once in natural Urdu
and Hindi, with slots; today's Pakistan + India research (bot/trends_pk_in.py, data/trends_pk_in.json) decides which
shape is made and fills its slots. Nothing here copies another creator: the research only says which KIND of video
people are looking for (animal comedy, suspense, food / desi comedy ...), never whose video to imitate.

Shapes (each: hook in the first second, a build-up, a twist, a clear funny ending, 25-35 s):
  khana_chor   who ate the <food>?  (desi comedy / food)       - the denial with a full mouth, the clue, the twist
  rassi_saanp  a "snake" in the grass (animal comedy)         - fear, the brave one, it is a rope... then a real hiss
  bhoot_chadar the ghost on the washing line (suspense)       - whispers, the sheet moves, the fake ghost's feet
"""
import json
import os
import random

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

FOODS = {  # slot: (Hindi, Urdu, prop look)
    "laddoo": ("लड्डू", "لڈو", "laddoo"), "samosa": ("समोसे", "سموسے", "samosa"), "jalebi": ("जलेबियाँ", "جلیبیاں", "jalebi"),
    "gulab_jamun": ("गुलाब जामुन", "گلاب جامن", "gulabjamun"), "mango": ("आम", "آم", "mango"),
}
FORMAT_TO_SHAPE = {"desi_comedy": "khana_chor", "food": "khana_chor", "animal_comedy": "rassi_saanp", "suspense": "bhoot_chadar",
                   "school_friends": "khana_chor", "family_drama": "khana_chor", "kids_cartoon": "khana_chor"}


def khana_chor(food="laddoo", seed=1):
    hi, ur, look = FOODS[food]
    one_hi = {"laddoo": "लड्डू", "samosa": "समोसा", "jalebi": "जलेबी", "gulab_jamun": "गुलाब जामुन", "mango": "आम"}[food]
    one_ur = {"laddoo": "لڈو", "samosa": "سموسہ", "jalebi": "جلیبی", "gulab_jamun": "گلاب جامن", "mango": "آم"}[food]
    from .story import LADDOO
    st = json.loads(json.dumps(LADDOO))
    st["id"] = f"khana-chor-{food}"
    st["title"] = {"roman": f"{food.replace('_', ' ').title()} Kis Ne Khaya? 😂", "hi": f"{hi} किसने खाए?", "ur": f"{ur} کس نے کھائے؟"}
    for b in st["beats"]:
        for k, a, bb in (("hi", "लड्डू", hi), ("ur", "لڈو", ur)):
            if b.get(k):
                b[k] = b[k].replace(a, bb)
        if b.get("hi"):
            b["hi"] = b["hi"].replace("आख़िरी वाला", f"आख़िरी {one_hi}")
            b["ur"] = b["ur"].replace("آخری والا", f"آخری {one_ur}")
    for p in st["props"]:
        if p["id"] == "laddoo":
            p["look"] = look
    st["shape"] = "khana_chor"
    return st


def rassi_saanp(seed=1):
    return {
        "id": "rassi-ka-saanp", "shape": "rassi_saanp",
        "title": {"roman": "Saanp Ya Rassi? 🐍😱", "hi": "साँप या रस्सी?", "ur": "سانپ یا رسی؟"},
        "set": "garden", "fmt": "short", "music": "adventure",
        "cast": {"mishi": {"start": [-1.6, -0.6], "facing": 80}, "bobo": {"start": [0.6, -0.4], "facing": -150}},
        "props": [{"id": "rope", "kind": "rope", "at": [0.9, -1.25], "z": 0.04}],
        "beats": [
            {"dur": 0.8, "shot": "insert:rope", "sfx": [[0.0, "shock"]], "look": {"bobo": "rope", "mishi": "bobo"}},
            {"who": "bobo", "hi": "साँप! साँप! मिशी, भागो!", "ur": "سانپ! سانپ! مشی، بھاگو!", "emo": "scared", "voice_emo": "shout", "shot": "cu",
             "do": {"bobo": [{"a": "scared", "t": 0.0, "dur": 1.8}]}, "look": {"bobo": "rope"}},
            {"dur": 1.6, "shot": "two", "do": {"bobo": [{"a": "run", "t": 0.0, "dur": 1.2, "to": [-0.9, -0.2], "face_after": -60}],
                                               "mishi": [{"a": "surprised", "t": 0.1, "dur": 1.2}]},
             "face": {"bobo": "scared", "mishi": "surprised"}, "look": {"mishi": "bobo"}, "sfx": [[0.2, "whoosh"]]},
            {"who": "mishi", "hi": "कहाँ है साँप? मुझे दिखाओ!", "ur": "کہاں ہے سانپ؟ مجھے دکھاؤ!", "emo": "confused", "shot": "ots",
             "do": {"mishi": [{"a": "hips", "t": 0.0, "dur": 2.0}]}, "face": {"bobo": "scared"}, "look": {"mishi": "bobo", "bobo": "rope"}},
            {"who": "bobo", "hi": "वो... वो वहाँ! घास में!", "ur": "وہ... وہ وہاں! گھاس میں!", "emo": "scared", "voice_emo": "whisper", "shot": "cu",
             "do": {"bobo": [{"a": "point", "t": 0.3, "dur": 1.6}]}, "look": {"bobo": "rope", "mishi": "rope"}},
            {"dur": 2.2, "shot": "track:mishi", "do": {"mishi": [{"a": "walk", "t": 0.0, "dur": 2.0, "to": [0.6, -1.0], "face_after": 160}]},
             "face": {"mishi": "suspicious", "bobo": "scared"}, "look": {"mishi": "rope", "bobo": "mishi"}, "sfx": [[0.1, "slide"]]},
            {"who": "mishi", "hi": "हाहाहा! ये तो रस्सी है, डरपोक!", "ur": "ہاہاہا! یہ تو رسی ہے، ڈرپوک!", "emo": "laugh", "shot": "cu",
             "do": {"mishi": [{"a": "laugh", "t": 0.0, "dur": 2.0}]}, "face": {"bobo": "sheepish"}, "look": {"mishi": "bobo", "bobo": "mishi"}},
            {"who": "bobo", "hi": "मैं डरा नहीं था! मैं तो... तुम्हें डरा रहा था!", "ur": "میں ڈرا نہیں تھا! میں تو... تمہیں ڈرا رہا تھا!", "emo": "sheepish",
             "shot": "react", "do": {"bobo": [{"a": "shrug", "t": 0.6, "dur": 1.6}]}, "face": {"mishi": "smug"}, "look": {"bobo": "mishi", "mishi": "bobo"}},
            {"who": "mishi", "hi": "अच्छा? तो पीछे देखो... असली साँप!", "ur": "اچھا؟ تو پیچھے دیکھو... اصلی سانپ!", "emo": "smug", "voice_emo": "whisper",
             "shot": "two", "do": {"mishi": [{"a": "point", "t": 1.0, "dur": 1.4}]}, "face": {"bobo": "confused"}, "look": {"mishi": "bobo", "bobo": "mishi"},
             "sfx": [[1.6, "slide"]]},
            {"who": "bobo", "hi": "आआआ! अम्मी!", "ur": "آآآ! امی!", "emo": "shock", "voice_emo": "shout", "shot": "cu",
             "do": {"bobo": [{"a": "jump", "t": 0.0, "dur": 0.9, "height": 1.3}, {"a": "surprised", "t": 0.0, "dur": 1.4}]}, "face": {"mishi": "laugh"},
             "look": {"bobo": [3, 2, 0.5], "mishi": "bobo"}, "sfx": [[0.05, "boing"]]},
            {"dur": 2.4, "shot": "wide", "sfx": [[0.2, "giggle"]], "do": {"mishi": [{"a": "laugh", "t": 0.0, "dur": 2.4}],
                                                                       "bobo": [{"a": "sad", "t": 0.5, "dur": 1.9}]},
             "face": {"mishi": "laugh", "bobo": "sheepish"}, "look": {"mishi": "bobo", "bobo": "mishi"}},
        ],
    }


def bhoot_chadar(seed=1):
    return {
        "id": "bhoot-wali-chadar", "shape": "bhoot_chadar",
        "title": {"roman": "Bhoot Wali Chadar 👻😂", "hi": "भूत वाली चादर", "ur": "بھوت والی چادر"},
        "set": "garden", "fmt": "short", "music": "sleepy", "light": "evening",
        "cast": {"mishi": {"start": [-0.7, -0.6], "facing": 0}, "bobo": {"start": [0.6, -0.6], "facing": 0}},
        "props": [{"id": "sheet", "kind": "sheet", "at": [0.0, 1.8], "z": 0.0}, {"id": "ghost", "kind": "ghostsheet", "on": "bobo", "hide": True}],
        "beats": [
            {"dur": 0.9, "shot": "insert:sheet", "sfx": [[0.0, "whoosh"]], "look": {"mishi": "sheet", "bobo": "sheet"}, "face": {"mishi": "scared", "bobo": "scared"}},
            {"who": "mishi", "hi": "बोबो... वो क्या हिल रहा है?", "ur": "بوبو... وہ کیا ہل رہا ہے؟", "emo": "scared", "voice_emo": "whisper", "shot": "cu",
             "do": {"mishi": [{"a": "scared", "t": 0.0, "dur": 2.0}]}, "look": {"mishi": "sheet"}},
            {"who": "bobo", "hi": "भूत-वूत कुछ नहीं होता! मैं हूँ ना!", "ur": "بھوت ووت کچھ نہیں ہوتا! میں ہوں نا!", "emo": "smug", "shot": "react",
             "do": {"bobo": [{"a": "hips", "t": 0.0, "dur": 2.2}]}, "face": {"mishi": "scared"}, "look": {"bobo": "mishi", "mishi": "bobo"}},
            {"dur": 1.4, "shot": "insert:sheet", "sfx": [[0.1, "whoosh"], [0.6, "shock"]], "face": {"mishi": "shock", "bobo": "shock"}},
            {"who": "bobo", "hi": "अम्मी! भूत!", "ur": "امی! بھوت!", "emo": "shock", "voice_emo": "shout", "shot": "two",
             "do": {"bobo": [{"a": "walk", "t": 0.0, "dur": 0.6, "to": [-0.25, -0.75], "face_after": 0}, {"a": "scared", "t": 0.4, "dur": 2.0}],
                    "mishi": [{"a": "scared", "t": 0.2, "dur": 2.0}]}, "face": {"mishi": "scared"}, "look": {"bobo": "sheet", "mishi": "sheet"}},
            {"who": "mishi", "hi": "रुको... ये तो अम्मी की चादर है!", "ur": "رکو... یہ تو امی کی چادر ہے!", "emo": "confused", "shot": "cu",
             "do": {"mishi": [{"a": "think", "t": 0.2, "dur": 2.0}]}, "face": {"bobo": "scared"}, "look": {"mishi": "sheet", "bobo": "mishi"}},
            {"dur": 2.0, "shot": "wide", "do": {"bobo": [{"a": "walk", "t": 0.0, "dur": 1.4, "to": [0.2, 1.2], "face_after": 180}]},
             "face": {"bobo": "smug", "mishi": "confused"}, "look": {"mishi": "bobo"},
             "props": [{"t": 1.5, "prop": "sheet", "to": "hide"}, {"t": 1.5, "prop": "ghost", "to": "show"}], "sfx": [[1.5, "whoosh"]]},
            {"who": "bobo", "hi": "भूऊऊऊ! मैं भूत हूँ!", "ur": "بھووو! میں بھوت ہوں!", "emo": "excited", "voice_emo": "shout", "shot": "two",
             "do": {"bobo": [{"a": "walk", "t": 0.0, "dur": 1.2, "to": [0.4, -0.5], "face_after": -90}, {"a": "wave", "t": 0.5, "dur": 1.6}]},
             "face": {"mishi": "surprised"}, "look": {"mishi": "bobo"}},
            {"who": "mishi", "hi": "भूत जी, आपके जूते दिख रहे हैं!", "ur": "بھوت جی، آپ کے جوتے دکھ رہے ہیں!", "emo": "laugh", "shot": "cu",
             "do": {"mishi": [{"a": "point", "t": 0.3, "dur": 1.4}, {"a": "laugh", "t": 1.6, "dur": 1.2}]}, "look": {"mishi": "bobo"}},
            {"dur": 2.4, "shot": "wide", "sfx": [[0.2, "giggle"]], "do": {"mishi": [{"a": "laugh", "t": 0.0, "dur": 2.4}],
                                                                       "bobo": [{"a": "dance", "t": 0.2, "dur": 2.2}]},
             "face": {"mishi": "laugh", "bobo": "laugh"}, "look": {"mishi": "bobo", "bobo": "mishi"}},
        ],
    }


SHAPES = {"khana_chor": khana_chor, "rassi_saanp": rassi_saanp, "bhoot_chadar": bhoot_chadar}


def pick(seed=None, research=None):
    """Today's story from today's research: the best-scoring format that one of our shapes can tell, and a food
    slot from the live suggestions when the food shape wins. -> (story, reason)."""
    r = random.Random(seed)
    if research is None:
        try:
            research = json.load(open(os.path.join(ROOT, "data", "trends_pk_in.json")))
        except Exception:
            research = {}
    status = research.get("status", "none")
    fmts = [f for f in research.get("formats", []) if f["format"] in FORMAT_TO_SHAPE]
    if fmts:
        weights = [max(0.05, f["score"]) for f in fmts]
        f = r.choices(fmts, weights=weights)[0]
        shape = FORMAT_TO_SHAPE[f["format"]]
        why = f"research {status} {research.get('fetched', '')}: format '{f['format']}' (score {f['score']}, {f['suggestions_live']} live suggestions)"
    else:
        shape = r.choice(sorted(SHAPES))
        why = "no research available: a story shape chosen at random (evergreen)"
    if shape == "khana_chor":
        words = " ".join(s["text"] for f in research.get("formats", []) for s in f.get("top", [])).lower()
        found = [k for k in FOODS if k.split("_")[0] in words]
        food = found[0] if found else r.choice(sorted(FOODS))
        why += f"; food '{food}'" + (" from the suggestions" if found else " (evergreen)")
        return khana_chor(food, seed), why
    return SHAPES[shape](seed), why
