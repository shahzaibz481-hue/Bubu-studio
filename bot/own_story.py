"""The owner's own story, typed on the dashboard (13 Dec 2026), made into a Mishi & Bobo video without any AI.

Plain rules only:
  * the story is split into sentences; the narrator reads them (the same free Edge voice as every day);
  * 1-2 sentences make one scene; words in a sentence choose the place (ghar -> living room, raat -> night, ...),
    who acts it (Mishi / Bobo / both), and bring an animal or a toy on screen when the sentence names one;
  * a long video gets a title card and, if the story is shorter than the minutes asked for, little fun moments
    (dance, joke, counting...) in between; a Short gets the usual 2-second hook in front.
The title, description and tags are made from the owner's title the same way as for every video.
Write the story in Hindi or Urdu letters (the phone's voice typing in Hindi or Urdu does this).
"""
import re

from . import munna as MU
from . import munna_gen as G
from .munna_research import ANIMAL_WORDS, THING_WORDS

PLACES = [("night", ["raat", "रात", "رات", "sapna", "सपना", "خواب"]), ("bedroom", ["sona", "soye", "bistar", "सो", "बिस्तर", "سو", "بستر"]),
          ("kitchen", ["khana", "rasoi", "खाना", "रसोई", "کھانا", "باورچی"]), ("school", ["school", "स्कूल", "اسکول", "class", "क्लास"]),
          ("park", ["park", "पार्क", "پارک", "jhoola", "झूला", "جھولا"]), ("jungle", ["jungle", "जंगल", "جنگل"]),
          ("street", ["gali", "sadak", "गली", "सड़क", "گلی", "سڑک", "bazaar", "बाज़ार", "بازار"]),
          ("garden", ["bagh", "baag", "बाग़", "बाग", "باغ", "phool", "फूल", "پھول"]),
          ("party", ["party", "पार्टी", "پارٹی", "salgirah", "सालगिरह", "سالگرہ", "birthday"]),
          ("living", ["ghar", "घर", "گھر", "kamra", "कमरा", "کمرہ"])]
GIRL = ["mishi", "मिशी", "مشی", "munna", "मुन्ना", "منا"]
BOY = ["bobo", "बोबो", "بوبو", "mama", "मामा", "ماما"]
HAPPY = ["ख़ुश", "खुश", "خوش", "हँस", "ہنس", "नाच", "ناچ", "शाबाश", "شاباش", "!"]


def script_of(text):
    hi = len(re.findall(r"[ऀ-ॿ]", text))
    ur = len(re.findall(r"[؀-ۿ]", text))
    if not hi and not ur:
        return None
    return "hi" if hi >= ur else "ur"


def sentences(text):
    parts = re.split(r"(?<=[.!?।۔؟])\s+|\n+", text.strip())
    return [p.strip() for p in parts if len(p.strip()) > 1]


def _has(s, words):
    t = " " + s.lower() + " "
    return any(w.lower() in t for w in words)


def _first(s, table, default=None):
    for key, words in (table.items() if isinstance(table, dict) else table):
        if _has(s, words):
            return key
    return default


def make(voice, seed, kind, title, text, minutes=None, moral=""):
    """-> a story dict like bot/munna.make() returns (kind 'main' = long video, 'short' = Short)."""
    lines = sentences(text)
    if not lines:
        raise ValueError("the story is empty")
    sc = script_of(text)
    if not sc:
        raise ValueError("write the story in Hindi or Urdu letters (Roman letters cannot be read out by the voice)")
    keep = dict(MU.saga.VOICES["narrator"])
    if sc == "ur":  # an Urdu-letter story is read by the Urdu voice
        MU.saga.VOICES["narrator"] = dict(voice="ur-PK-UzmaNeural", script="ur", rate="+5%", pitch="+0Hz", kid=1.0)
    try:
        return _make(voice, seed, kind, title, lines, minutes, moral)
    finally:
        MU.saga.VOICES["narrator"] = keep


def _make(voice, seed, kind, title, lines, minutes, moral):
    whole = " ".join(lines)
    animal = _first(whole, ANIMAL_WORDS)
    things = {k: v for k, v in THING_WORDS.items() if k in G.VOCAB}
    thing = _first(whole, things) or "ball"
    s = MU.Story(voice, seed, "short" if kind == "short" else "main", thing, animal or "dog")
    s.key = f"own:{seed % 100000}"
    s.category = "animals" if animal else "friendship"
    s.title = dict(roman=title.strip(), hi=title.strip(), ur=title.strip(), thumb=title.strip().upper()[:24])
    if moral.strip():
        s.moral = (moral.strip(), moral.strip())
    if kind != "short":
        s.title_card()
    per = 1 if kind == "short" else 2
    groups = [lines[i:i + per] for i in range(0, len(lines), per)]
    # long video shorter than asked: a fun moment after every few scenes (each about 8-12 s)
    est_s = len(whole.split()) / 2.3 + 6 * len(groups)
    want_s = (float(minutes) * 60) if (minutes and kind != "short") else 0
    beats = max(0, min(len(groups) - 1, int((want_s - est_s) // 11))) if want_s > est_s else 0
    every = max(1, len(groups) // (beats + 1)) if beats else 0
    bg = "garden"
    for gi, g in enumerate(groups):
        said = " ".join(g)
        bg = _first(said, PLACES, bg)
        out = []
        for ln in g:
            who = "munna" if _has(ln, GIRL) and not _has(ln, BOY) else "mama" if _has(ln, BOY) and not _has(ln, GIRL) else None
            out.append(MU.N(ln, ln, who=who) if who else MU.N(ln, ln))
        props = []
        a = _first(said, ANIMAL_WORDS)
        if a:
            props.append(s.P(a, 0.68, size=0.09, baby=True))
        if _first(said, things) == thing:
            props.append(G.tp(s, 0.32 if a else 0.5, size=0.09))
        k = dict(bg=bg, props=props)
        if gi == 0:
            k.update(trans="none", cam={"zoom": [1.12, 1.0], "focus": [0.5, 0.6]})
        if _has(said, HAPPY) and gi == len(groups) - 1:
            k.update(fx=[[0.4, "confetti", 0.5, 0.3]], boost=True)
        s.add(out, **k)
        if beats > 0 and every and (gi + 1) % every == 0 and gi < len(groups) - 1:
            s.interlude(bg)
            beats -= 1
    if s.moral[0]:
        s.add([MU.N(*s.moral, who="mama", act="nod")], bg=bg)
    s.hook()
    st = s.done()
    st["munna"]["key"] = s.key
    st["topic"] = f"munna-own-{seed % 100000}"
    return st
