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
    "fruits": dict(bg="room", music="happy", hero=("apple", "red"), items=[("banana", None), ("watermelon", None), ("carrot", None), ("apple", "green"), ("cup", "pink")],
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

# ---- more stories (added Dec 2026): same beats, new places, heroes and lessons
TOPICS.update({
    "zoo": dict(bg="park", music="adventure", hero=("lion", None), items=[("elephant", None), ("zebra", None), ("frog", None), ("bird", None)],
                problem="lost", ending="dance", keywords=["zoo", "animals", "lion", "elephant", "zebra", "animal sounds"],
                en="Zoo Trip", tr=dict(ur="چڑیا گھر کی سیر", hi="चिड़ियाघर की सैर", ar="رحلة إلى حديقة الحيوان", es="Paseo al zoológico", pt="Passeio no zoológico", id="Jalan-jalan ke Kebun Binatang")),
    "kite": dict(bg="park", music="adventure", hero=("kite", "red"), items=[("kite", "blue"), ("kite", "yellow"), ("cloud", None)],
                 problem="stuck", ending="confetti", keywords=["kite", "flying kite", "wind", "outdoor", "basant"],
                 en="Kite Flying Day", tr=dict(ur="پتنگ بازی", hi="पतंग उड़ाओ", ar="يوم الطائرة الورقية", es="Día de cometas", pt="Dia de pipa", id="Main Layang-layang")),
    "icecream": dict(bg="park", music="happy", hero=("ice_cream", None), items=[("ice_cream", None), ("juice", "orange"), ("apple", "red"), ("cup", "blue")],
                     problem="share", ending="hearts", keywords=["ice cream", "yummy", "summer", "sharing", "dessert"],
                     en="Ice Cream Party", tr=dict(ur="آئس کریم پارٹی", hi="आइसक्रीम पार्टी", ar="حفلة الآيس كريم", es="Fiesta de helado", pt="Festa do sorvete", id="Pesta Es Krim")),
    "train": dict(bg="meadow", music="adventure", hero=("train", "red"), items=[("bus", None), ("car", "blue"), ("plane", "white")],
                  problem="stuck", ending="confetti", keywords=["train", "choo choo", "vehicles", "rail", "trains for kids"],
                  en="Choo Choo Train", tr=dict(ur="چھک چھک ریل گاڑی", hi="छुक छुक रेलगाड़ी", ar="قطار تشو تشو", es="Tren chu chu", pt="Trem piuí", id="Kereta Tut Tut")),
    "moon": dict(bg="night", music="sleepy", hero=("moon", None), items=[("star", "yellow"), ("star", "white"), ("cloud", None)],
                 problem="awake", ending="sleep", keywords=["moon", "chanda mama", "night", "lullaby", "stars"],
                 en="Hello Moon", tr=dict(ur="چندا ماموں", hi="चंदा मामा", ar="مرحبا يا قمر", es="Hola, luna", pt="Olá, lua", id="Halo Bulan")),
    "farm": dict(bg="meadow", music="playful", hero=("cow", None), items=[("duck", None), ("chick", None), ("dog", None), ("cat", None)],
                 problem="chase", ending="dance", keywords=["farm", "farm animals", "cow", "animal sounds", "village"],
                 en="Farm Friends", tr=dict(ur="فارم کے دوست", hi="खेत के दोस्त", ar="أصدقاء المزرعة", es="Amigos de la granja", pt="Amigos da fazenda", id="Teman di Peternakan")),
    "tidy": dict(bg="room", music="playful", hero=("toybox", None), items=[("ball", "red"), ("block", "blue"), ("yoyo", "purple"), ("cup", "yellow")],
                 problem="fall", ending="hearts", keywords=["tidy up", "clean up", "good habits", "toys", "clean up song"],
                 en="Tidy Up Time", tr=dict(ur="صفائی کا وقت", hi="सफ़ाई का समय", ar="وقت الترتيب", es="Hora de ordenar", pt="Hora de arrumar", id="Waktunya Beres-beres")),
    "brushing": dict(bg="bathroom", music="playful", hero=("toothbrush", None), items=[("soap", None), ("bubble", None), ("duck", None)],
                     problem="splash", ending="bubbles", keywords=["brush teeth", "brushing", "good habits", "teeth", "toothbrush"],
                     en="Brush Brush Teeth", tr=dict(ur="دانت صاف کرو", hi="दाँत साफ़ करो", ar="نظف أسنانك", es="Cepilla tus dientes", pt="Escove os dentes", id="Sikat Gigi")),
    "boat": dict(bg="beach", music="happy", hero=("boat", None), items=[("fish", None), ("duck", None), ("star", "orange")],
                 problem="lost", ending="rainbow", keywords=["boat", "sea", "fish", "row row", "water"],
                 en="Little Boat Ride", tr=dict(ur="کشتی کی سیر", hi="नाव की सैर", ar="رحلة القارب الصغير", es="Paseo en barquito", pt="Passeio de barquinho", id="Naik Perahu Kecil")),
    "garden": dict(bg="meadow", music="happy", hero=("flower", "pink"), items=[("flower", "yellow"), ("carrot", None), ("bird", None), ("nest", None)],
                   problem="count", ending="hearts", keywords=["garden", "flowers", "plants", "nature", "spring"],
                   en="Garden Day", tr=dict(ur="باغ کا دن", hi="बगीचे का दिन", ar="يوم الحديقة", es="Día de jardín", pt="Dia de jardim", id="Hari Berkebun")),
})
THUMB_WORDS.update({"zoo": "ZOO!", "kite": "KITES!", "icecream": "ICE CREAM!", "train": "CHOO CHOO!", "moon": "HELLO MOON!",
                    "farm": "FARM!", "tidy": "TIDY UP!", "brushing": "BRUSH!", "boat": "BOAT RIDE!", "garden": "GARDEN!"})

SKY = ("balloon", "star", "butterfly", "bubble", "music_note", "kite", "cloud", "moon", "bird", "plane")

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
        y_end = 0.42 if kind in SKY else None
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
        if kind in SKY:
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
            if kind in SKY + ("heart",):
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
            if ik in SKY + ("heart",):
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
        return {"title": title, "music": T["music"], "seed": self.seed, "scenes": scenes, "topic": topic_key}

    def short_story(self, topic_key, title):
        T = TOPICS[topic_key]
        a, b = ("dudi", "damdam") if self.r.random() < 0.5 else ("damdam", "dudi")
        scenes = [self.beat_hook(T, a)]
        scenes += self.r.choice([[self.beat_problem(T, a, b), self.beat_help(T, a, b)],
                                 [self.beat_friend(T, a, b), self.beat_game(T, a, b)],
                                 [self.beat_parade(T, a, b), self.beat_silly(T, b, a)]])
        scenes.append(self.beat_dance(T, a, b))  # ~30s Shorts
        scenes.append(self.beat_celebrate(T, a, b))
        return {"title": title, "music": T["music"], "seed": self.seed + 7, "scenes": scenes, "topic": topic_key}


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


# ================================================================== learning videos (all kinds of kids content)
COLORS7 = [("red", "RED"), ("orange", "ORANGE"), ("yellow", "YELLOW"), ("green", "GREEN"), ("blue", "BLUE"),
           ("purple", "PURPLE"), ("pink", "PINK"), ("brown", "BROWN")]
NUM_WORDS = ["ONE", "TWO", "THREE", "FOUR", "FIVE", "SIX", "SEVEN", "EIGHT", "NINE", "TEN"]
ABC = [("A", "apple", "red", "APPLE"), ("B", "ball", "blue", "BALL"), ("C", "car", "red", "CAR"), ("D", "duck", None, "DUCK"),
       ("E", "elephant", None, "ELEPHANT"), ("F", "fish", None, "FISH"), ("G", "gift", "green", "GIFT"), ("H", "heart", "pink", "HEART"),
       ("L", "lion", None, "LION"), ("P", "plane", "white", "PLANE"), ("S", "shape_star", "yellow", "STAR"), ("T", "train", None, "TRAIN")]

LEARN = {
    "colors": dict(bg="meadow", music="happy", en="Learn Colors", sub="with Balloons", emoji="🎈🌈",
                   keywords=["learn colors", "colors for kids", "colours for kids", "learning colors", "colors for toddlers"],
                   tr=dict(ur="رنگ سیکھیں", hi="रंग सीखें", ar="تعلم الألوان", es="Aprende los colores", pt="Aprenda as cores", id="Belajar Warna")),
    "numbers": dict(bg="night", music="playful", en="Counting 1 to 10", sub="Learn Numbers", emoji="🔢⭐",
                    keywords=["counting 1 to 10", "learn numbers", "numbers for kids", "123 for kids", "counting for toddlers"],
                    tr=dict(ur="ایک سے دس تک گنتی", hi="1 से 10 तक गिनती", ar="العد من ١ إلى ١٠", es="Contar del 1 al 10", pt="Contar de 1 a 10", id="Berhitung 1 sampai 10")),
    "shapes": dict(bg="room", music="playful", en="Learn Shapes", sub="Circle, Square, Triangle", emoji="🔺⭐",
                   keywords=["learn shapes", "shapes for kids", "shapes for toddlers", "shapes song", "2d shapes"],
                   tr=dict(ur="شکلیں سیکھیں", hi="आकार सीखें", ar="تعلم الأشكال", es="Aprende las formas", pt="Aprenda as formas", id="Belajar Bentuk")),
    "animals": dict(bg="park", music="happy", en="Animal Sounds", sub="Farm and Zoo Animals", emoji="🐮🐶",
                    keywords=["animal sounds", "animal sounds for kids", "farm animals", "animals for kids", "zoo animals"],
                    tr=dict(ur="جانوروں کی آوازیں", hi="जानवरों की आवाज़ें", ar="أصوات الحيوانات", es="Sonidos de animales", pt="Sons dos animais", id="Suara Hewan")),
    "vehicles": dict(bg="park", music="adventure", en="Learn Vehicles", sub="Car, Bus, Train, Plane", emoji="🚌🚂",
                     keywords=["vehicles for kids", "vehicle names", "vehicle sounds", "cars for kids", "trains for kids"],
                     tr=dict(ur="گاڑیوں کے نام", hi="वाहनों के नाम", ar="أسماء المركبات", es="Vehículos para niños", pt="Veículos para crianças", id="Nama Kendaraan")),
    "fruits": dict(bg="room", music="happy", en="Learn Fruits and Veggies", sub="Healthy Food", emoji="🍎🍌",
                   keywords=["fruits for kids", "learn fruits", "fruit names", "vegetables for kids", "healthy food for kids"],
                   tr=dict(ur="پھل اور سبزیاں", hi="फल और सब्ज़ियाँ", ar="الفواكه والخضروات", es="Frutas y verduras", pt="Frutas e legumes", id="Buah dan Sayur")),
    "phonics": dict(bg="room", music="playful", en="ABC Phonics", sub="A is for Apple", emoji="🔤📚",
                keywords=["abc phonics", "abc for kids", "learn alphabet", "phonics for kids", "a for apple"],
                tr=dict(ur="اے بی سی فونکس", hi="एबीसी फोनिक्स", ar="الحروف الإنجليزية", es="ABC fonética", pt="ABC fonético", id="Fonik ABC")),
    "habits": dict(bg="bathroom", music="playful", en="Good Habits", sub="Brush Teeth, Wash Hands", emoji="🪥🧼",
                   keywords=["good habits for kids", "brush your teeth", "wash your hands", "healthy habits", "kids routine"],
                   tr=dict(ur="اچھی عادتیں", hi="अच्छी आदतें", ar="عادات جيدة", es="Buenos hábitos", pt="Bons hábitos", id="Kebiasaan Baik")),
}

FLOATING = ("balloon", "star", "butterfly", "bubble", "music_note", "heart", "fish", "bird", "plane")


def learn_items(cat, r):
    if cat == "colors":
        it = list(COLORS7); return [dict(kind=r.choice(["balloon", "ball"]), color=c, word=w, say=w.title() + "!") for c, w in it]
    if cat == "numbers":
        obj = r.choice([("star", "yellow"), ("apple", "red"), ("balloon", "blue"), ("duck", None)])
        return [dict(kind=obj[0], color=obj[1], count=i + 1, word=f"{i + 1}", sub=NUM_WORDS[i], say=NUM_WORDS[i].title() + "!") for i in range(10)]
    if cat == "shapes":
        cols = ["red", "blue", "yellow", "green", "purple", "orange", "pink", "teal"]
        import draw_more
        return [dict(kind="shape_" + k, color=cols[i], word=k.upper(), say=k.title() + "!") for i, k in enumerate(draw_more.SHAPES)]
    if cat == "animals":
        a = ["cow", "dog", "cat", "duck", "lion", "elephant", "frog", "bird", "chick", "fish"]  # no pig (Pakistani audience)
        r.shuffle(a)
        import audio
        return [dict(kind=k, color=None, word=k.upper(), say=f"{k.title()}!", sound=audio.CREATURE_SOUNDS.get(k)) for k in a[:8]]
    if cat == "vehicles":
        import audio
        return [dict(kind=k, color=c, word=k.upper(), say=f"{k.title()}!", sound=audio.CREATURE_SOUNDS.get(k))
                for k, c in [("car", "red"), ("bus", "yellow"), ("train", "red"), ("truck", "green"), ("plane", "white"), ("boat", "red")]]
    if cat == "fruits":
        return [dict(kind=k, color=c, word=w, say=w.title() + "!") for k, c, w in
                [("apple", "red", "APPLE"), ("banana", None, "BANANA"), ("watermelon", None, "WATERMELON"), ("carrot", None, "CARROT"), ("apple", "green", "GREEN APPLE")]]
    if cat == "phonics":
        start = r.choice([0, 4])
        return [dict(kind=k, color=c, letter=L, word=f"{L} is for {w.title()}", say=f"{L}. {w.title()}!") for L, k, c, w in ABC[start:start + 8]]
    if cat == "habits":
        return [dict(kind="toothbrush", color="blue", word="BRUSH TEETH", say="Brush your teeth!", sound="brush", act="clap"),
                dict(kind="soap", color="pink", word="WASH HANDS", say="Wash your hands!", sound="splash"),
                dict(kind="apple", color="red", word="EAT HEALTHY", say="Eat healthy food!", sound="pop"),
                dict(kind="toybox", color="orange", word="TIDY UP", say="Tidy up your toys!", sound="tada"),
                dict(kind="bed", color="sky", word="GO TO SLEEP", say="Time to sleep!", sound="snore")]
    return []


class Teacher(Writer):
    """Learning videos: one item at a time, big word on screen, a friendly narrator word, a sound."""

    def item_scene(self, L, it, i, a, b, short=False):
        dur = 4.6 if "count" not in it else 2.8 + 0.35 * it["count"]
        props, effects, say, sfx, text = [], [], [], [], []
        kind = it["kind"]
        floating = kind in FLOATING
        if "count" in it:
            n = it["count"]
            cols = min(n, 5)
            for k in range(n):
                row, cpos = divmod(k, 5)
                x = 0.5 + (cpos - (cols - 1) / 2) * 0.12
                y = 0.42 + row * 0.16
                t0 = 0.4 + k * 0.3
                p = {"type": kind, "color": it["color"], "x": x, "size": 0.09, "start": t0}
                if kind in FLOATING:
                    p["y"] = y; p["motion"] = "float"
                else:
                    p["y"] = None; p["x"] = 0.22 + k * (0.56 / max(n - 1, 1)) if n > 1 else 0.5
                    p.pop("y")
                props.append(p)
                sfx.append([t0, "pop", 0.6])
            text.append({"value": it["word"], "start": 0.3, "end": dur, "color": "orange", "y": 0.16, "size": 0.2})
            text.append({"value": it["sub"], "start": 0.4 + n * 0.3, "end": dur, "color": "purple", "y": 0.28, "size": 0.09})
            say.append([0.45 + n * 0.3, "narrator", it["say"]])
        else:
            size = 0.3 if not floating else 0.2
            if short:
                size = 0.2 if kind in ("bus", "train", "truck", "plane", "boat", "car", "rectangle") else 0.24
            p = {"type": kind, "color": it["color"], "x": [[0, 0.5], [0.6, 0.5]], "size": size, "motion": "float" if floating else None}
            if floating:
                p["y"] = [[0, 1.1], [0.7, 0.45 if short else 0.5]]
            elif short:
                p["ground_offset"] = -0.55  # hover above the two friends in the tall frame
            if "letter" in it:
                blk = {"type": "block", "color": ["red", "blue", "green", "orange", "purple"][i % 5], "label": it["letter"], "x": 0.34, "size": 0.2}
                if short:
                    blk.update(size=0.18, ground_offset=-0.55)
                props.append(blk)
                p["x"] = 0.64; p["size"] = 0.22
                if floating:
                    p["y"] = 0.5
            props.append(p)
            effects.append([0.6, "sparkles", 0.5, 0.5])
            text.append({"value": it["word"], "start": 0.7, "end": dur, "color": it["color"] or "orange", "y": 0.17, "size": 0.15})
            say.append([0.8, "narrator", it["say"]])
            if it.get("sound"):
                sfx.append([1.9, it["sound"], 1.0])
            say.append([3.2, "narrator", it["say"]])
        react = self.r.choice(["clap", "hop", "dance", "surprised"])
        xa, xb, cs = (0.3, 0.7, 0.75) if short else (0.13, 0.87, 0.7)
        return {"duration": round(dur, 1), "background": L["bg"],
                "characters": {a: {"x": xa, "size": cs, "actions": [[0, "idle"], [1.0, react]]},
                               b: {"x": xb, "size": cs, "facing": -1, "actions": [[0, "idle"], [1.2, it.get("act", "clap")]]}},
                "props": props, "effects": effects, "say": say + [[2.0, a, self.say("wow")]], "sfx": sfx, "text": text,
                "transition": "iris" if i == 0 else "none"}

    def intro(self, L, cat, a, b):
        return {"duration": 4.0, "background": L["bg"], "camera": {"zoom": [1.2, 1.0], "focus": [0.5, 0.6]},
                "characters": {a: {"x": 0.35, "actions": [[0, "wave"], [2.2, "jump"]]}, b: {"x": 0.65, "facing": -1, "actions": [[0, "wave"], [2.4, "jump"]]}},
                "text": [{"value": L["en"].upper() + "!", "start": 0.5, "end": 4.0, "color": "#FF4D4D", "y": 0.2, "size": 0.12}],
                "say": [[0.6, "narrator", f"Let's {L['en'].lower().replace('learn ', 'learn ')}!" if L["en"].lower().startswith("learn") else f"{L['en']}!"],
                        [2.4, a, "yay!"], [2.7, b, "yay!"]],
                "effects": [[2.2, "confetti", 0.5, 0.3]]}

    def recap(self, L, items, a, b):
        shown = items[:6]
        props = []
        for k, it in enumerate(shown):
            x = 0.12 + k * (0.76 / max(len(shown) - 1, 1))
            p = {"type": it["kind"], "color": it["color"], "x": x, "size": 0.14, "start": 0.3 + k * 0.35, "motion": "bounce", "ground_offset": -0.42}
            if it["kind"] in FLOATING:
                p["y"] = 0.4; p["motion"] = "float"
            props.append(p)
        return {"duration": 5.5, "background": L["bg"],
                "characters": {a: {"x": 0.38, "actions": [[0, "dance"]]}, b: {"x": 0.62, "facing": -1, "actions": [[0, "dance"]]}},
                "props": props, "effects": [[3.0, "stars", 0.5, 0.3]],
                "say": [[0.4, "narrator", "Great job!"], [2.5, a, "yay!"], [3.2, b, "dam dam!"]]}

    def learning_story(self, cat, title, short=False):
        L = LEARN[cat]
        a, b = ("dudi", "damdam") if self.r.random() < 0.5 else ("damdam", "dudi")
        items = learn_items(cat, self.r)
        if short:
            if cat == "numbers":
                start = self.r.choice([0, 2, 4]); items = items[start:start + 4]
            else:
                items = items[:5]  # ~30s Shorts
        scenes = [] if short else [self.intro(L, cat, a, b)]
        scenes += [self.item_scene(L, it, i, a, b, short) for i, it in enumerate(items)]
        scenes.append(self.recap(L, items, a, b))
        if not short:
            T = dict(bg=L["bg"], ending="hearts", hero=("star", "yellow"), items=[])
            scenes.append(self.beat_celebrate(T, a, b))
        return {"title": title, "music": L["music"], "seed": self.seed, "scenes": scenes, "topic": cat, "format": "learning"}


def info(key):
    return LEARN.get(key) or TOPICS[key]


THUMB_WORDS.update({"colors": "COLORS!", "numbers": "1 2 3!", "shapes": "SHAPES!", "animals": "MOO! WOOF!",
                    "vehicles": "VROOM!", "fruits": "YUMMY!", "phonics": "A B C!", "habits": "GOOD HABITS!"})

_story_titles, _story_description, _story_tags = titles, description, tags

BASE_TAGS = ["kids learning videos", "toddler learning video", "educational videos for kids", "preschool learning",
             "baby learning", "kids cartoon", "cartoons for kids", "kids videos", "learning for toddlers"]


def titles(topic_key, brand, kind):
    if topic_key not in LEARN:
        return _story_titles(topic_key, brand, kind)
    L = LEARN[topic_key]
    if kind == "main":
        return f"{L['en']} for Kids {L['emoji']} | {L['sub']} | Toddler Learning Video | {brand}"[:100]
    return f"{L['en']} for Kids {L['emoji']} #shorts #learning #toddlers"[:100]


def description(topic_key, brand, kind):
    if topic_key not in LEARN:
        return _story_description(topic_key, brand, kind)
    L = LEARN[topic_key]
    tr = L["tr"]
    flags = [("🇵🇰", "ur"), ("🇮🇳", "hi"), ("🇸🇦", "ar"), ("🇪🇸", "es"), ("🇧🇷", "pt"), ("🇮🇩", "id")]
    langs = "\n".join(f"{f} {tr[k]}" for f, k in flags)
    kw = ", ".join(L["keywords"][:4])
    tagline = " ".join("#" + k.replace(" ", "") for k in L["keywords"][:3])
    if kind == "main":
        return (f"{L['emoji']} {L['en']} for kids! {L['sub']}. A fun, colorful toddler learning video with Dudi and Dam Dam: "
                f"big clear words, cute sounds and happy music for babies, toddlers and preschool kids.\n\n"
                f"In this video: {kw}.\n\n🌍 {L['en']}\n{langs}\n\n"
                f"🔔 Subscribe to {brand} for new learning videos and cartoons every day!\n\n"
                f"#kidslearning #toddlerlearning #educationalvideos {tagline} #{brand.replace(' ', '').lower()}")
    return (f"{L['en']} for kids {L['emoji']} Quick toddler learning with Dudi and Dam Dam!\n\n{langs}\n\n"
            f"#shorts #kidslearning #toddlers {tagline} #{brand.replace(' ', '').lower()}")


def tags(topic_key, brand, kind):
    if topic_key not in LEARN:
        return _story_tags(topic_key, brand, kind)
    t = LEARN[topic_key]["keywords"] + BASE_TAGS + ["Dudi Dam Dam", brand]
    if kind != "main":
        t = ["shorts"] + t
    out, total = [], 0
    for x in t:
        if total + len(x) + 2 > 380:
            break
        out.append(x); total += len(x) + 2
    return out[:30]


# ------------------------------------------------------------------ scene tags for the narrator
def _tag(cls, name, beat, who_from):
    fn = getattr(cls, name)

    def wrapped(self, *args, **kw):
        sc = fn(self, *args, **kw)
        sc["_beat"] = beat
        sc["_who"] = [x for x in who_from(args) if isinstance(x, str)]
        if beat == "item":
            sc["_item"] = args[1]
        return sc
    wrapped.__name__ = name
    setattr(cls, name, wrapped)


for _n in [m for m in dir(Writer) if m.startswith("beat_")]:
    _tag(Writer, _n, _n[5:], lambda a: a[1:3])
_tag(Teacher, "item_scene", "item", lambda a: a[3:5])
_tag(Teacher, "intro", "intro", lambda a: a[2:4])
_tag(Teacher, "recap", "recap", lambda a: a[2:4])


# ------------------------------------------------------------------ topics the trend engine made (bot/trend_engine.py)
def _merge_auto_topics():
    import sys
    from . import autodata
    from .trend_engine import merge_one
    for _k, _A in autodata.topics().items():
        try:
            merge_one(_k, _A, writer=sys.modules[__name__])
        except Exception as e:  # one broken entry must never stop the studio
            print("auto topic skipped:", _k, e)


_merge_auto_topics()
