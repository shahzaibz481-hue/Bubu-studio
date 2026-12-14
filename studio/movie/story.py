"""Dialogue mini-movies (Phase 22): a story is a list of beats; each beat is one line of dialogue (or a silent action)
with what BOTH characters do while it plays. Times inside a beat are seconds from the beat's start; the planner
(studio/movie/film.py) turns them into one timeline once the voices are made (a beat lasts as long as its line).

Beat keys:
  who / hi / ur / emo       the line: speaker, Hindi (Devanagari: lip-sync + subtitles), Urdu (voice + subtitles), emotion
  voice_emo                 how it is said when that differs from the face (e.g. "whisper", "full_mouth")
  dur                       a silent beat's length (seconds); a line beat lasts its voice + pad
  pad                       pause after the line (default 0.25 s)
  do: {who: [actions]}      acting for the beat ({"a": "walk", "t": 0.0, "dur": 1.2, "to": [x, y]}; t may be "end")
  face: {who: emo}          the face of each character during the beat (the speaker's emo by default)
  look: {who: target}       who / what each one looks at ("mishi", "bobo", a prop id, or [x, y, z])
  shot                      camera hint: wide, two, cu, ots, react, insert:<prop>, track:<who>, low:<who>
  sfx                       [[t, name]] sound effects (studio/audio.py names) at seconds into the beat
  props                     prop events: [{"t": 0.3, "prop": "laddoo", "to": "bobo.hand.R" | "hide" | "show" | [x,y,z]}]
"""

# ------------------------------------------------------------------ the sample: "Laddoo Kis Ne Khaya?"
# Original story (owner's brief, 14 Dec 2026: desi comedy, a hook in the first second, a twist, a natural end).
# Hook: the empty plate + Mishi's shock in the first second. Middle: Bobo's full-mouth denial, the crumbs give him
# away, the cat excuse, Mishi's comeback. Twist: he saved the last one for her... and she gobbles it whole, then
# answers with HIS line ("mmm... nahin to!"). Ends on both laughing.
LADDOO = {
    "id": "laddoo-kis-ne-khaya",
    "title": {"roman": "Laddoo Kis Ne Khaya? 😂", "hi": "लड्डू किसने खाया?", "ur": "لڈو کس نے کھایا؟"},
    "set": "garden",
    "fmt": "short",
    "cast": {"mishi": {"start": [-0.55, -0.35], "facing": 20}, "bobo": {"start": [3.4, -0.9], "facing": -90}},
    "props": [
        {"id": "table", "kind": "table", "at": [0.0, 0.25]},
        {"id": "plate", "kind": "plate", "at": [0.0, 0.25], "z": 0.92},
        {"id": "crumbs", "kind": "crumbs", "at": [0.05, 0.25], "z": 0.94},
        {"id": "laddoo", "kind": "laddoo", "hide": True},
        {"id": "facecrumbs", "kind": "facecrumbs", "on": "bobo", "hide": True},
    ],
    "beats": [
        {"dur": 0.9, "shot": "insert:plate", "sfx": [[0.05, "shock"]], "face": {"mishi": "neutral"},
         "look": {"mishi": "plate"}, "props": [{"t": 0.0, "prop": "facecrumbs", "to": "show"}]},
        {"who": "mishi", "hi": "हाय! मेरे लड्डू कहाँ गए?", "ur": "ہائے! میرے لڈو کہاں گئے؟", "emo": "shock", "shot": "cu",
         "do": {"mishi": [{"a": "surprised", "t": 0.0, "dur": 1.6}]}, "look": {"mishi": "plate"}},
        {"dur": 2.4, "shot": "track:bobo", "sfx": [[0.1, "slide"]],
         "do": {"bobo": [{"a": "walk", "t": 0.0, "dur": 2.2, "to": [1.2, -0.8], "face_after": -70},
                         {"a": "behind", "t": 0.0, "dur": 8.6}],
                "mishi": [{"a": "turn", "t": 0.6, "dur": 0.5, "to_facing": 60}]},
         "face": {"bobo": "full_mouth", "mishi": "suspicious"}, "look": {"mishi": "bobo", "bobo": [6, -6, 2]}},
        {"who": "mishi", "hi": "बोबो... तुमने मेरे लड्डू देखे?", "ur": "بوبو... تم نے میرے لڈو دیکھے؟", "emo": "suspicious",
         "shot": "ots", "do": {"mishi": [{"a": "hips", "t": 0.0, "dur": 2.6}]}, "face": {"bobo": "full_mouth"},
         "look": {"mishi": "bobo", "bobo": "mishi"}},
        {"who": "bobo", "hi": "म्म्म... नहीं तो!", "ur": "ممم... نہیں تو!", "emo": "full_mouth", "voice_emo": "full_mouth",
         "shot": "cu", "do": {"bobo": [{"a": "shake", "t": 0.2, "dur": 1.3}]}, "face": {"mishi": "suspicious"},
         "look": {"bobo": "mishi", "mishi": "bobo"}},
        {"who": "mishi", "hi": "तो ये मुँह पे क्या लगा है?", "ur": "تو یہ منہ پہ کیا لگا ہے؟", "emo": "angry", "shot": "two",
         "do": {"mishi": [{"a": "walk", "t": 0.0, "dur": 0.7, "to": [-0.2, -0.55], "face_after": 75},
                          {"a": "point", "t": 0.6, "dur": 1.6}]},
         "face": {"bobo": "full_mouth"}, "look": {"mishi": "bobo", "bobo": "mishi"}},
        {"who": "bobo", "hi": "अरे! वो... वो तो बिल्ली ने खाए!", "ur": "ارے! وہ... وہ تو بلی نے کھائے!", "emo": "shock", "shot": "cu",
         "do": {"bobo": [{"a": "wipe", "t": 0.1, "dur": 0.9}, {"a": "shrug", "t": 1.1, "dur": 1.4}]},
         "face": {"mishi": "angry"}, "look": {"bobo": "mishi", "mishi": "bobo"},
         "props": [{"t": 0.7, "prop": "facecrumbs", "to": "hide"}], "sfx": [[0.6, "whoosh"]]},
        {"who": "mishi", "hi": "अच्छा? बिल्ली अब हुडी भी पहनती है?", "ur": "اچھا؟ بلی اب ہوڈی بھی پہنتی ہے؟", "emo": "smug",
         "shot": "react", "do": {"mishi": [{"a": "cross", "t": 0.0, "dur": 2.6}]}, "face": {"bobo": "sheepish"},
         "look": {"mishi": "bobo", "bobo": "mishi"}},
        {"who": "bobo", "hi": "अच्छा बाबा, सॉरी! ये लो, आख़िरी वाला तुम्हारे लिए!", "ur": "اچھا بابا، سوری! یہ لو، آخری والا تمہارے لیے!",
         "emo": "sheepish", "shot": "two",
         "do": {"bobo": [{"a": "give", "t": 0.9, "dur": 2.3, "side": "R"}]}, "face": {"mishi": "surprised"},
         "look": {"bobo": "mishi", "mishi": "laddoo"},
         "props": [{"t": 0.0, "prop": "laddoo", "to": "bobo.hand.R"}, {"t": 0.0, "prop": "laddoo", "to": "show"}]},
        {"who": "mishi", "hi": "आहा! शुक्रिया!", "ur": "آہا! شکریہ!", "emo": "happy", "shot": "cu",
         "do": {"mishi": [{"a": "give", "t": 0.0, "dur": 0.8, "side": "R"}, {"a": "eat", "t": 0.9, "dur": 1.1, "side": "R"}],
                "bobo": [{"a": "give", "t": 0.0, "dur": 0.5, "side": "R"}]},
         "look": {"mishi": "laddoo", "bobo": "mishi"},
         "props": [{"t": 0.35, "prop": "laddoo", "to": "mishi.hand.R"}, {"t": 1.55, "prop": "laddoo", "to": "hide"}],
         "sfx": [[1.5, "pop"]], "pad": 0.3},
        {"who": "bobo", "hi": "अरे! आधा मुझे भी!", "ur": "ارے! آدھا مجھے بھی!", "emo": "shock", "shot": "react",
         "do": {"bobo": [{"a": "surprised", "t": 0.0, "dur": 1.4}]}, "face": {"mishi": "full_mouth"},
         "look": {"bobo": "mishi", "mishi": "bobo"}},
        {"who": "mishi", "hi": "म्म्म... नहीं तो!", "ur": "ممم... نہیں تو!", "emo": "full_mouth", "voice_emo": "full_mouth", "shot": "cu",
         "do": {"mishi": [{"a": "shake", "t": 0.2, "dur": 1.2}]}, "face": {"bobo": "shock"},
         "look": {"mishi": "bobo", "bobo": "mishi"}},
        {"dur": 2.2, "shot": "wide", "sfx": [[0.1, "giggle"]],
         "do": {"mishi": [{"a": "laugh", "t": 0.0, "dur": 2.2}], "bobo": [{"a": "laugh", "t": 0.15, "dur": 2.05}]},
         "face": {"mishi": "laugh", "bobo": "laugh"}, "look": {"mishi": "bobo", "bobo": "mishi"}},
    ],
}

STORIES = {"laddoo": LADDOO}
