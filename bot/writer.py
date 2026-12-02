"""Director + Lyricist: writes original Dudi & Dam Dam stories (story JSON) and the posting text.

Fully offline and free: stories are built from a library of story "beats" and topics,
randomised by a seed so every day is different."""
import random

# ------------------------------------------------------------------ topic library
# Each topic: background, music, hero prop, items to show, a mild problem + its fix, an ending,
# and short phrases (EN + 6 languages) for titles/descriptions.
TOPICS = {
    "balloons": dict(bg="meadow", music="happy", hero=("balloon", "red"), items=[("balloon", c) for c in ["yellow", "blue", "green", "purple", "orange"]],
                     problem="pop", ending="rainbow", keywords=["balloon", "colors", "colours", "rainbow"],
                     en="Pop Pop Balloons", tr=dict(ur="غبارے ہی غبارے", hi="गुब्बारे ही गुब्बारे", ar="بالونات ملونة", es="¡Globos de colores!", pt="Balões coloridos!", id="Balon Warna-warni")),
    "snow": dict(bg="snow", music="playful", hero=("star", "white"), items=[("ball", "blue"), ("ball", "white"), ("snowman", None)],
                 problem="cold", ending="snowman", keywords=["snow", "winter", "snowman", "christmas", "cold"],
                 en="First Snow Day", tr=dict(ur="پہلا برفانی دن", hi="पहला बर्फ़ीला दिन", ar="أول يوم ثلج", es="Primer día de nieve", pt="Primeiro dia de neve", id="Hari Salju Pertama")),
    "fruits": dict(bg="room", music="happy", hero=("apple", "red"), items=[("banana", None), ("watermelon", None), ("carrot", None), ("apple", "green")],
                   problem="share", ending="hearts", keywords=["fruit", "food", "eat", "yummy", "vegetables", "healthy"],
                   en="Yummy Fruits", tr=dict(ur="مزے دار پھل", hi="स्वादिष्ट फल", ar="فواكه لذيذة", es="¡Frutas deliciosas!", pt="Frutas gostosas!", id="Buah Lezat")),
    "bedtime": dict(bg="night", music="sleepy", hero=("star", "yellow"), items=[("star", "yellow"), ("star", "white"), ("heart", "pink")],
                    problem="awake", ending="sleep", keywords=["bedtime", "sleep", "lullaby", "night", "goodnight", "moon"],
                    en="Goodnight Stars", tr=dict(ur="شب بخیر ستارے", hi="शुभ रात्रि तारे", ar="تصبحون على خير يا نجوم", es="Buenas noches, estrellas", pt="Boa noite, estrelas", id="Selamat Malam Bintang")),
    "bath": dict(bg="bathroom", music="playful", hero=("duck", None), items=[("bubble", None), ("bubble", None), ("bubble", None)],
                 problem="splash", ending="bubbles", keywords=["bath", "bubbles", "wash", "clean", "duck"],
                 en="Bubble Bath Time", tr=dict(ur="نہانے کا وقت", hi="नहाने का समय", ar="وقت الاستحمام", es="¡Hora del baño!", pt="Hora do banho!", id="Waktunya Mandi")),
    "rain": dict(bg="rain", music="adventure", hero=("umbrella", "yellow"), items=[("umbrella", "red"), ("duck", None)],
                 problem="wet", ending="rainbow", keywords=["rain", "umbrella", "puddle", "weather", "rainbow"],
                 en="Rainy Day Fun", tr=dict(ur="بارش کا مزہ", hi="बारिश का मज़ा", ar="متعة يوم ممطر", es="Diversión bajo la lluvia", pt="Diversão na chuva", id="Main Hujan")),
    "beach": dict(bg="beach", music="happy", hero=("ball", "orange"), items=[("star", "orange"), ("duck", None), ("ball", "blue")],
                  problem="lost", ending="dance", keywords=["beach", "sea", "summer", "sand", "ocean"],
                  en="Beach Day", tr=dict(ur="سمندر کا دن", hi="समुद्र तट का दिन", ar="يوم على الشاطئ", es="Día de playa", pt="Dia de praia", id="Hari di Pantai")),
    "birthday": dict(bg="party", music="party", hero=("gift", "red"), items=[("cake", None), ("balloon", "yellow"), ("balloon", "blue"), ("gift", "blue")],
                     problem="surprise", ending="confetti", keywords=["birthday", "party", "cake", "happy birthday", "gift"],
                     en="Surprise Birthday Party", tr=dict(ur="سالگرہ کی سرپرائز پارٹی", hi="जन्मदिन की सरप्राइज़ पार्टी", ar="حفلة عيد ميلاد مفاجئة", es="¡Fiesta sorpresa de cumpleaños!", pt="Festa surpresa de aniversário!", id="Pesta Ulang Tahun Kejutan")),
    "cars": dict(bg="park", music="adventure", hero=("car", "red"), items=[("car", "blue"), ("car", "yellow"), ("car", "green")],
                 problem="stuck", ending="confetti", keywords=["car", "cars", "vehicles", "truck", "race", "vroom"],
                 en="Vroom Vroom Cars", tr=dict(ur="گاڑیاں چلیں", hi="वूम वूम गाड़ियाँ", ar="سيارات فروم فروم", es="¡Coches brum brum!", pt="Carrinhos vrum vrum!", id="Mobil Brum Brum")),
    "butterflies": dict(bg="meadow", music="happy", hero=("butterfly", "purple"), items=[("butterfly", "pink"), ("butterfly", "blue"), ("flower", "pink"), ("flower", "yellow")],
                        problem="chase", ending="hearts", keywords=["butterfly", "flowers", "garden", "spring", "bugs", "nature"],
                        en="Butterfly Friends", tr=dict(ur="تتلی دوست", hi="तितली दोस्त", ar="أصدقاء الفراشات", es="Amigas mariposas", pt="Amigas borboletas", id="Teman Kupu-kupu")),
    "abc": dict(bg="room", music="playful", hero=("block", "red"), items=[("block", "blue"), ("block", "green"), ("block", "yellow")],
                problem="fall", ending="confetti", keywords=["abc", "alphabet", "letters", "learn", "phonics", "blocks"],
                en="ABC Blocks", tr=dict(ur="اے بی سی بلاکس", hi="एबीसी ब्लॉक्स", ar="مكعبات الحروف", es="Bloques ABC", pt="Blocos ABC", id="Balok ABC")),
    "numbers": dict(bg="night", music="playful", hero=("star", "yellow"), items=[("star", "yellow")] * 4,
                    problem="count", ending="sleep", keywords=["numbers", "counting", "count", "123", "math"],
                    en="Count the Stars 1 to 5", tr=dict(ur="ستارے گنو ۱ سے ۵", hi="तारे गिनो 1 से 5", ar="عدّ النجوم من ١ إلى ٥", es="Cuenta las estrellas del 1 al 5", pt="Conte as estrelas de 1 a 5", id="Hitung Bintang 1 sampai 5")),
    "music": dict(bg="party", music="party", hero=("music_note", "purple"), items=[("music_note", "pink"), ("music_note", "blue"), ("music_note", "orange")],
                  problem="shy", ending="dance", keywords=["dance", "music", "song", "party", "nursery rhymes", "sing"],
                  en="Dance Party", tr=dict(ur="ڈانس پارٹی", hi="डांस पार्टी", ar="حفلة رقص", es="¡Fiesta de baile!", pt="Festa de dança!", id="Pesta Dansa")),
    "bubbles": dict(bg="park", music="happy", hero=("bubble", None), items=[("bubble", None)] * 5,
                    problem="pop", ending="hearts", keywords=["bubbles", "bubble", "pop", "play", "outdoor"],
                    en="Bubble Pop", tr=dict(ur="بلبلے پھوڑو", hi="बुलबुले फोड़ो", ar="فقاعات بوب", es="¡Burbujas pop!", pt="Bolhas pop!", id="Gelembung Pop")),
    "sharing": dict(bg="meadow", music="happy", hero=("ball", "red"), items=[("ball", "blue"), ("apple", "red")],
                    problem="share", ending="hearts", keywords=["sharing", "share", "kindness", "friends", "good manners", "friendship"],
                    en="Sharing is Caring", tr=dict(ur="مل کر کھیلو", hi="मिलकर खेलो", ar="المشاركة محبة", es="Compartir es querer", pt="Compartilhar é amar", id="Berbagi Itu Peduli")),
}

THUMB_WORDS = {'balloons': 'POP POP!', 'snow': 'SNOW DAY!', 'fruits': 'YUMMY!', 'bedtime': 'NIGHT NIGHT!', 'bath': 'BUBBLE BATH!', 'rain': 'RAINY DAY!', 'beach': 'BEACH DAY!', 'birthday': 'PARTY!', 'cars': 'VROOM!', 'butterflies': 'BUTTERFLIES!', 'abc': 'A B C!', 'numbers': '1 2 3!', 'music': 'DANCE!', 'bubbles': 'BUBBLES!', 'sharing': 'SHARING!'}

COLOR_WORDS = ["RED", "YELLOW", "BLUE", "GREEN", "PURPLE", "ORANGE", "PINK"]

BABBLE = {
    "wow": ["oooh!", "wooo!", "ooh la la!", "wow wow!"],
    "happy": ["yay!", "yaaay!", "dudi dudi!", "la la la!", "bim bom!"],
    "dam": ["dam dam!", "dam dam?", "bam bam!", "dam dam dam!"],
    "laugh": ["hihihihi", "hahaha!", "hehehe", "hihihi!"],
    "uhoh": ["uh oh!", "oh no!", "oh?", "mmm?"],
    "call": ["dudi?", "dam dam?", "hey hey!", "lalala?"],
    "sing": ["lalala la la!", "dudi dudi dam dam!", "la la dudi!", "bam bam bam!"],
    "yum": ["mmm!", "nyam nyam!", "yum yum!", "mmmm!"],
    "sleepy": ["aaah", "nini", "mmm", "shhh"],
    "count": ["one!", "two!", "three!", "four!", "five!"],  # spoken as babble-sounds, kids love it
}


class Writer:
    def __init__(self, seed):
        self.r = random.Random(seed)
        self.seed = seed

    def say(self, kind):
        return self.r.choice(BABBLE[kind])

    # ---------------------------------------------------------- beats
    # Each beat returns one scene dict. lead = character who drives the scene.
    def beat_hook(self, T, lead):
        kind, color = T["hero"]
        y_end = 0.42 if kind in ("balloon", "star", "butterfly", "bubble", "music_note") else None
        prop = {"type": kind, "color": color, "x": [[0, 1.15], [1.4, 0.68]], "size": 0.17, "end": 4.5}
        if y_end is not None:
            prop["y"] = [[0, 0.15], [1.4, y_end]]
            prop["motion"] = "float"; prop["size"] = 0.13
        if kind == "block":
            prop["label"] = "A"
        if kind == "car":
            prop["size"] = 0.2
        return {"duration": 4.5, "background": T["bg"], "camera": {"zoom": [1.3, 1.0], "focus": [0.45, 0.62]},
                "characters": {lead: {"x": 0.38, "actions": [[0, "idle"], [1.4, "surprised"], [2.8, "hop"]]}},
                "props": [prop], "effects": [[1.4, "sparkles", 0.68, 0.45]],
                "say": [[1.5, lead, self.say("wow")], [3.0, lead, self.say("happy")]], "sfx": [[0.3, "slide"]]}

    def beat_friend(self, T, lead, friend):
        kind, color = T["hero"]
        hero = {"type": kind, "color": color, "x": 0.68, "size": 0.17, "pop_in": False}
        if kind in ("balloon", "star", "butterfly", "bubble", "music_note"):
            hero["y"] = 0.42; hero["motion"] = "float"; hero["size"] = 0.13
        if kind == "block":
            hero["label"] = "A"
        if kind == "car":
            hero["size"] = 0.2
        return {"duration": 5.0, "background": T["bg"],
                "characters": {lead: {"x": 0.4, "actions": [[0, "dance"]]},
                               friend: {"x": [[0, -0.25], [2.4, 0.2]], "actions": [[0, "walk"], [2.4, "wave"]]}},
                "props": [hero],
                "say": [[0.5, lead, self.say("sing")], [2.6, friend, self.say("dam" if friend == "damdam" else "call")], [3.8, lead, self.say("happy")]]}

    def beat_parade(self, T, a, b):
        items = list(T["items"])
        self.r.shuffle(items)
        items = items[:4]
        props, effects, say, text = [], [], [], []
        xs = [0.15, 0.85, 0.3, 0.7]
        for i, (kind, color) in enumerate(items):
            t0 = 0.5 + i * 1.1
            p = {"type": kind, "color": color, "x": xs[i], "size": 0.16, "start": t0}
            if kind in ("balloon", "star", "butterfly", "bubble", "music_note", "heart"):
                p["y"] = 0.3 + 0.06 * (i % 2); p["motion"] = "float"; p["size"] = 0.12
            if kind == "block":
                p["label"] = "BCDE"[i]
            if kind == "car":
                p["size"] = 0.16; p["x"] = [[t0, 1.2], [t0 + 1.2, xs[i]]]
            if kind == "snowman":
                p["size"] = 0.3; p["x"] = 0.5
            props.append(p)
            effects.append([t0, "sparkles", xs[i], 0.3 if "y" in p else 0.65])
            who = a if i % 2 == 0 else b
            if T is TOPICS.get("numbers"):
                say.append([t0 + 0.1, who, ["bim!", "bom!", "bam!", "bum!"][i]])
                text.append({"value": str(i + 2), "start": t0, "end": t0 + 1.0, "color": "orange", "y": 0.3})
            else:
                say.append([t0 + 0.1, who, self.r.choice(["bim!", "bam!", "bom!", "pop!", "ding!"])])
                if kind == "balloon" and color and color.upper() in COLOR_WORDS:
                    text.append({"value": color.upper(), "start": t0, "end": t0 + 1.0, "color": color, "y": 0.3})
        dur = 0.5 + len(items) * 1.1 + 1.5
        return {"duration": round(dur, 1), "background": T["bg"],
                "characters": {a: {"x": 0.38, "actions": [[0, "clap"], [dur - 1.5, "dance"]]},
                               b: {"x": 0.62, "facing": -1, "actions": [[0, "hop"], [dur - 1.5, "dance"]]}},
                "props": props, "effects": effects, "say": say, "text": text}

    def beat_problem(self, T, a, b):
        p = T["problem"]
        kind, color = T["hero"]
        sc = {"duration": 5.0, "background": T["bg"], "camera": {"zoom": [1.0, 1.15], "focus": [0.5, 0.6]}}
        chars = {a: {"x": 0.38, "actions": [[0, "idle"], [1.2, "surprised"], [2.4, "sad"]]},
                 b: {"x": 0.62, "facing": -1, "actions": [[0, "idle"], [1.4, "surprised"]]}}
        props, say, sfx, eff = [], [[1.3, a, self.say("uhoh")], [2.6, b, self.say("call")]], [], []
        if p in ("pop", "surprise"):
            props.append({"type": kind if kind in ("balloon", "bubble") else "balloon", "color": color or "red", "held_by": a, "size": 0.13, "pop_at": 1.1, "pop_in": False})
        elif p == "cold":
            chars[a]["actions"] = [[0, "shiver"]]; chars[a]["mood"] = [[0, "sad"]]
            say = [[0.8, a, "bububu"], [2.6, b, self.say("uhoh")]]
        elif p == "wet":
            chars[a]["actions"] = [[0, "shiver"]]; sfx.append([0.5, "splash"]); eff.append([0.5, "splash", 0.38, 0.75])
        elif p == "awake":
            chars[a]["actions"] = [[0, "idle"], [1.2, "sad"]]; chars[b]["actions"] = [[0, "sleep"]]
            say = [[1.0, a, "mmm?"], [2.6, a, self.say("call")]]
        elif p == "share":
            props.append({"type": kind, "color": color, "x": [[0, 0.45], [1.5, 0.55], [3, 0.45]], "size": 0.1})
            chars[a]["actions"] = [[0, "shake"], [2.4, "sad"]]; chars[b]["actions"] = [[0, "shake"], [2.4, "sad"]]
            say = [[0.5, a, "mine!"], [1.2, b, "mine!"], [2.6, a, "mmm..."]]
        elif p in ("fall", "stuck", "lost", "chase", "splash", "count", "shy"):
            props.append({"type": kind, "color": color, "x": [[0, 0.5], [2.0, 1.25]], "size": 0.12, "label": "A" if kind == "block" else ""})
            sfx.append([0.4, "whoosh"])
            chars[a]["actions"] = [[0, "hop"], [1.6, "surprised"], [2.6, "sad"]]
        sc.update(characters=chars, props=props, say=say, sfx=sfx, effects=eff)
        return sc

    def beat_help(self, T, a, b):
        p = T["problem"]
        kind, color = T["hero"]
        gift = {"cold": ("gift", "red"), "wet": ("umbrella", "yellow"), "awake": ("star", "yellow"), "share": (kind, color)}.get(p, (kind, color or "blue"))
        return {"duration": 5.5, "background": T["bg"],
                "characters": {b: {"x": [[0, 0.62], [0.8, 1.25], [2.0, 1.25], [3.4, 0.58]], "facing": [[0, 1], [2.0, -1]], "actions": [[0, "hop"], [3.4, "idle"]]},
                               a: {"x": 0.36, "actions": [[0, "sad"], [3.6, "surprised"], [4.4, "laugh"]], "mood": [[0, "sad"], [3.6, "surprised"], [4.4, "laugh"]]}},
                "props": [{"type": gift[0], "color": gift[1], "held_by": b, "hand": -1, "size": 0.13, "start": 2.0, "pop_in": False,
                           "label": "A" if gift[0] == "block" else ""}],
                "effects": [[3.6, "hearts", 0.47, 0.55]],
                "say": [[2.6, b, self.say("happy")], [3.7, a, self.say("wow")], [4.5, a, self.say("laugh")]],
                "sfx": [[0.8, "whoosh"], [2.0, "whoosh"]]}

    def beat_silly(self, T, a, b):
        return {"duration": 5.0, "background": T["bg"],
                "characters": {a: {"x": [[0, 0.75], [3.4, 0.4]], "actions": [[0, "roll"], [3.4, "laugh"]], "mood": [[0, "laugh"]]},
                               b: {"x": 0.22, "actions": [[0, "laugh"]]}},
                "say": [[0.3, a, "wooo!"], [1.5, b, self.say("laugh")], [3.6, a, self.say("laugh")]],
                "sfx": [[0.2, "slide"], [3.4, "boing"]]}

    def beat_game(self, T, a, b):
        color = self.r.choice(["blue", "red", "orange", "purple"])
        return {"duration": 6.0, "background": T["bg"],
                "characters": {a: {"x": 0.3, "actions": [[0, "hop"]]}, b: {"x": 0.7, "facing": -1, "actions": [[0, "hop"]]}},
                "props": [{"type": "ball", "color": color, "x": [[0, 0.36], [1.5, 0.64], [3, 0.36], [4.5, 0.64], [6, 0.36]], "size": 0.07, "motion": "bounce", "pop_in": False}],
                "say": [[0.7, a, "bim!"], [2.2, b, "bam!"], [3.7, a, "bim!"], [5.2, b, "bam!"]],
                "sfx": [[1.5, "pop"], [3.0, "pop"], [4.5, "pop"]]}

    def beat_celebrate(self, T, a, b):
        e = T["ending"]
        props, eff = [], [[0.3, "confetti", 0.5, 0.3]]
        acts_a, acts_b = [[0, "jump"], [1.3, "dance"]], [[0.2, "jump"], [1.5, "dance"]]
        if e == "rainbow":
            props.append({"type": "rainbow", "x": 0.5, "y": 0.86, "size": 0.55, "behind": True, "reveal_time": 1.6})
        elif e == "snowman":
            props.append({"type": "snowman", "x": 0.5, "size": 0.38})
        elif e == "bubbles":
            props += [{"type": "bubble", "x": [0.2 + 0.15 * i, 0.25 + 0.15 * i], "y": [0.7, 0.1], "size": 0.06, "start": 0.3 * i} for i in range(5)]
        elif e == "hearts":
            eff = [[0.3, "hearts", 0.5, 0.5], [1.5, "hearts", 0.5, 0.45]]
        elif e == "sleep":
            eff = [[0.4, "stars", 0.5, 0.3]]
            acts_a, acts_b = [[0, "wave"], [2.5, "sleep"]], [[0, "wave"], [2.2, "sleep"]]
        hk, hc = T["hero"]
        if hk in ("gift", "cake", "car", "block", "duck", "ball", "apple", "umbrella"):
            props.append({"type": hk, "color": hc, "x": 0.15, "size": 0.17, "label": "A" if hk == "block" else ""})
        for j, (ik, ic) in enumerate(T["items"][:2]):
            if ik in ("balloon", "star", "butterfly", "bubble", "music_note", "heart"):
                props.append({"type": ik, "color": ic, "x": 0.2 + 0.6 * j, "y": 0.3, "size": 0.12, "motion": "float"})
            elif ik not in ("snowman",):
                props.append({"type": ik, "color": ic, "x": 0.85, "size": 0.17, "label": "B" if ik == "block" else ""})
        if T["bg"] == "snow" and e != "snowman":
            props.append({"type": "snowman", "x": 0.85, "size": 0.3, "behind": True})
        say = [[0.3, a, self.say("happy")], [0.6, b, self.say("happy")], [2.4, a, self.say("sing")], [3.6, b, self.say("dam")]]
        if e == "sleep":
            say = [[0.3, a, self.say("sleepy")], [1.0, b, self.say("sleepy")]]
        return {"duration": 6.0, "background": T["bg"],
                "characters": {a: {"x": 0.62, "facing": -1, "actions": acts_a}, b: {"x": 0.38, "actions": acts_b}},
                "props": props, "effects": eff, "say": say}

    def beat_eat(self, T, a, b):
        kind, color = T["items"][0]
        return {"duration": 5.0, "background": T["bg"],
                "characters": {a: {"x": 0.4, "actions": [[0, "eat"], [2.5, "laugh"]]}, b: {"x": 0.6, "facing": -1, "actions": [[0, "eat"], [2.7, "laugh"]]}},
                "props": [{"type": kind, "color": color, "held_by": a, "size": 0.09, "end": 2.4}, {"type": "apple", "color": "red", "held_by": b, "hand": -1, "size": 0.09, "end": 2.6}],
                "say": [[0.3, a, self.say("yum")], [1.2, b, self.say("yum")], [2.6, a, self.say("laugh")]],
                "effects": [[2.4, "hearts", 0.5, 0.5]]}

    def beat_dance(self, T, a, b):
        notes = [{"type": "music_note", "color": c, "x": [x, x + 0.04], "y": [0.5, 0.18], "size": 0.08, "start": st}
                 for c, x, st in (("purple", 0.28, 0.4), ("pink", 0.7, 1.4), ("blue", 0.45, 2.6), ("orange", 0.6, 3.6))]
        return {"duration": 6.0, "background": T["bg"], "camera": {"zoom": [1.0, 1.1], "focus": [0.5, 0.6]},
                "characters": {a: {"x": 0.36, "actions": [[0, "dance"], [3.0, "spin"], [3.8, "dance"]]},
                               b: {"x": 0.64, "facing": -1, "actions": [[0, "dance"], [3.2, "spin"], [4.0, "dance"]]}},
                "props": notes, "effects": [[3.0, "stars", 0.5, 0.35]],
                "say": [[0.4, a, self.say("sing")], [1.8, b, self.say("sing")], [3.9, a, self.say("happy")], [4.9, b, self.say("dam")]]}

    # ---------------------------------------------------------- full stories
    def main_story(self, topic_key, title):
        T = TOPICS[topic_key]
        a, b = ("dudi", "damdam") if self.r.random() < 0.6 else ("damdam", "dudi")
        scenes = [self.beat_hook(T, a), self.beat_friend(T, a, b), self.beat_parade(T, a, b)]
        mid = [self.beat_game(T, a, b), self.beat_silly(T, b, a)]
        if topic_key == "fruits":
            mid.append(self.beat_eat(T, a, b))
        self.r.shuffle(mid)
        scenes += [mid[0], self.beat_problem(T, a, b), self.beat_help(T, a, b)] + mid[1:]
        scenes += [self.beat_parade(T, b, a), self.beat_dance(T, a, b), self.beat_celebrate(T, a, b)]
        return {"title": title, "music": T["music"], "seed": self.seed, "scenes": scenes}

    def short_story(self, topic_key, title):
        T = TOPICS[topic_key]
        a, b = ("dudi", "damdam") if self.r.random() < 0.5 else ("damdam", "dudi")
        scenes = [self.beat_hook(T, a)]
        scenes += self.r.choice([[self.beat_problem(T, a, b), self.beat_help(T, a, b)],
                                 [self.beat_friend(T, a, b), self.beat_game(T, a, b)],
                                 [self.beat_parade(T, a, b), self.beat_silly(T, b, a)]])
        scenes.append(self.beat_celebrate(T, a, b))
        return {"title": title, "music": T["music"], "seed": self.seed + 7, "scenes": scenes}


# ------------------------------------------------------------------ posting text
def titles(topic_key, brand, kind):
    T = TOPICS[topic_key]
    en = T["en"]
    if kind == "main":
        return f"Dudi & Dam Dam: {en}! 💚💜 Funny Cartoon for Kids | {brand}"[:100]
    return f"{en}! Dudi & Dam Dam #shorts #kidscartoon"[:100]


def description(topic_key, brand, kind):
    T = TOPICS[topic_key]
    tr = T["tr"]
    flags = [("🇵🇰", "ur"), ("🇮🇳", "hi"), ("🇸🇦", "ar"), ("🇪🇸", "es"), ("🇧🇷", "pt"), ("🇮🇩", "id")]
    langs = "\n".join(f"{f} {tr[k]}" for f, k in flags)
    tags_line = " ".join("#" + k.replace(" ", "") for k in T["keywords"][:3])
    if kind == "main":
        return (f"🌈 {T['en']}! Join Dudi and Dam Dam for a happy, giggly adventure.\n\n"
                "A cartoon for babies, toddlers and kids with no words, so every child in every country can enjoy it. "
                "Only cute baby sounds: \"dudi dudi, dam dam!\"\n\n"
                "💚 Dudi: a little mint-green baby with a pink pom-pom antenna\n💜 Dam Dam: a tiny lavender baby hippo with a yellow bow\n\n"
                f"🌍 {T['en']}!\n{langs}\n\n🔔 Subscribe to {brand} for new cartoons every day!\n\n"
                f"#kidscartoon #cartoonsforkids #babycartoon {tags_line} #{brand.replace(' ', '').lower()}")
    return (f"{T['en']}! 💚💜 A no-words cartoon for babies and toddlers everywhere 🌍\n\n{langs}\n\n"
            f"#shorts #kidscartoon #cartoonsforkids {tags_line} #{brand.replace(' ', '').lower()}")


def tags(topic_key, brand, kind):
    T = TOPICS[topic_key]
    base = ["kids cartoon", "cartoons for kids", "cartoon for kids", "kids videos", "funny cartoons", "baby cartoon",
            "toddler cartoon", "cartoon without words", "Dudi Dam Dam", brand]
    t = T["keywords"] + base
    if kind != "main":
        t = ["shorts"] + t
    out, total = [], 0
    for x in t:
        if total + len(x) + 2 > 380:
            break
        out.append(x); total += len(x) + 2
    return out[:30]
