"""Story patterns for Munna & Mama: each pattern x a thing x a place x small choices = a new story.

A pattern is a story shape written once in Hindi + Urdu with slots ({T} = the thing, {gaya}/{mera}/... = words that
change with the thing's gender, from saga.Slots). bot/munna.py picks pattern + thing + place per day from the
calendar (data/munna_calendar.json), so months of stories never repeat the same plot with the same thing.
"""
from . import saga
from .trend_engine import VOCAB

# words that change with the thing's gender: hi m, hi f, ur m, ur f (added to saga.Slots)
saga.FORMS.update({
    "mera": ("मेरा", "मेरी", "میرا", "میری"), "ka": ("का", "की", "کا", "کی"), "bada": ("बड़ा", "बड़ी", "بڑا", "بڑی"),
    "kaunsa": ("कौन सा", "कौन सी", "کون سا", "کون سی"), "pyara": ("प्यारा", "प्यारी", "پیارا", "پیاری"),
    "gira": ("गिरा", "गिरी", "گرا", "گری"), "mila": ("मिला", "मिली", "ملا", "ملی"), "raha": ("रहा", "रही", "رہا", "رہی"),
    "tha": ("था", "थी", "تھا", "تھی"), "tuta": ("टूटा", "टूटी", "ٹوٹا", "ٹوٹی"), "apna": ("अपना", "अपनी", "اپنا", "اپنی"),
    "chamka": ("चमका", "चमकी", "چمکا", "چمکی"), "jadui": ("जादुई", "जादुई", "جادوئی", "جادوئی"),
    "milega": ("मिलेगा", "मिलेगी", "ملے گا", "ملے گی"), "diya": ("दिया", "दी", "دیا", "دی"),
    "ludhakta": ("लुढ़कता", "लुढ़कती", "لڑھکتا", "لڑھکتی"), "chala": ("चला", "चली", "چلا", "چلی"),
})

# the things a story can be about (drawable props, sensible for the pattern)
TOYS = ["ball", "balloon", "kite", "yoyo", "gift", "crown", "block", "car", "xylophone", "boat", "train", "bus", "plane", "truck"]
FOOD = ["apple", "banana", "carrot", "watermelon", "orange_fruit", "ice_cream", "cake", "juice"]
SKY = ["star", "flower", "bubble", "balloon", "kite", "butterfly"]
ANIMALS = {  # 3D animals that walk on four legs in render3d, with their sound
    "dog": ("woof woof!",), "cat": ("meow!",), "cow": ("mooo!",), "goat": ("meh meh!",), "pig": ("oink oink!",),
    "elephant": ("paoo!",), "panda": ("hum hum!",), "bear": ("hoo hoo!",),
}  # no lion: a lost lion cub in a street is not a story for small children
ANIMAL_NAMES = {  # hi, ur, roman, gender (hi, ur)
    "dog": ("पिल्ला", "پلا", "Pilla", "m", "m"), "cat": ("बिल्ली का बच्चा", "بلی کا بچہ", "Billi Ka Bachcha", "m", "m"),
    "cow": ("बछड़ा", "بچھڑا", "Bachhra", "m", "m"), "goat": ("मेमना", "میمنا", "Memna", "m", "m"),
    "pig": ("नन्हा सूअर", "ننھا سور", "Nanha Suar", "m", "m"), "elephant": ("नन्हा हाथी", "ننھا ہاتھی", "Nanha Haathi", "m", "m"),
    "panda": ("पांडा", "پانڈا", "Panda", "m", "m"), "bear": ("भालू का बच्चा", "بھالو کا بچہ", "Bhaalu Ka Bachcha", "m", "m"),
    "lion": ("शेर का बच्चा", "شیر کا بچہ", "Sher Ka Bachcha", "m", "m"),
}
OUT = ["garden", "park", "meadow"]
IN = ["living", "bedroom", "kitchen"]


def info(thing):
    return VOCAB[thing]


def roman_g(thing, m, f):
    return f if info(thing)["g_ur"] == "f" else m


def M(hi, ur, act=None):
    return ("munna", hi, ur, act) if act else ("munna", hi, ur)


def K(hi, ur, act=None):
    return ("mama", hi, ur, act) if act else ("mama", hi, ur)


def N(hi, ur, who=None, act=None):
    """A narrator line. who/act: the child who acts it out on screen while the narrator tells it (the camera goes to
    them and they play the action), e.g. N("चुड़ैल ख़ुशी से उछल पड़ी!", "...", who="munna", act="jump")."""
    return ("N", hi, ur, act, who) if who else ("N", hi, ur)


def tp(s, x, y=None, size=0.11, **k):
    V = info(s.thing)
    k.setdefault("color", s.thing_color)
    return s.P(V["kind"], x, y, size, **k)


# ====================================================================== Shorts (about 20 s)
# Narrator-led (owner, 9 Dec 2026: "stories aisi likho sab narrator explain kare"): the narrator tells the story and
# the child of each moment acts it on screen (N(..., who=, act=)). About 30-40 words per Short (+ the hook = 15-20 s).
def sp_lost(s):
    """Lost thing: two wrong places, then a funny place. Lesson: keep things in their place."""
    s.category = "lost-and-found"
    V = info(s.thing)
    s.title = dict(roman=f"{V['roman']} Kahan {roman_g(s.thing, 'Gaya', 'Gayi')}?", hi=f"{V['hi']} कहाँ गया?", ur=f"{V['ur']} کہاں؟",
                   thumb=f"{V['roman'].upper()} KAHAN?")
    room = s.r.choice(IN)
    s.add([N("ओह! मुन्ना {ka} {T} खो {gaya}!", "اوہ! منا {ka} {T} کھو {gaya}!", who="munna", act="sad")],
          bg=room, trans="none", cam={"zoom": [1.12, 1.0], "focus": [0.5, 0.6]})
    s.add([N("मामा ने बिस्तर के नीचे देखा... नहीं {mila}!", "ماما نے بستر کے نیچے دیکھا... نہیں {mila}!", who="mama", act="shake")],
          bg="bedroom")
    spot = s.r.choice([("फ़्रिज", "فریج", "kitchen"), ("खिलौनों के डिब्बे", "کھلونوں کے ڈبے", "living"), ("गमले", "گملے", "garden")])
    s.add([N(f"तभी मामा ने देखा, वो {{raha}}, {spot[0]} के पास!", f"تبھی ماما نے دیکھا، وہ {{raha}}، {spot[1]} کے پاس!", who="mama", act="surprised"),
           N("मुन्ना उछल पड़ी!", "منا اچھل پڑی!", who="munna", act="jump")],
          bg=spot[2], props=[tp(s, 0.5, size=0.11, motion="bounce")], sfx=[[0.4, "ding"]], fx=[[0.5, "stars", 0.5, 0.5]], boost=True)
    s.moral = ("हर चीज़ अपनी जगह पे रखो!", "ہر چیز اپنی جگہ پہ رکھو!")
    s.add([N(*s.moral, who="mama", act="nod")], bg=spot[2], props=[tp(s, 0.5, size=0.11)])


def sp_share(s):
    """Taking turns with one thing."""
    s.category = "sharing"
    V = info(s.thing)
    s.title = dict(roman=f"Pehle Main! {V['roman']} Ki Baari", hi=f"पहले मैं! {V['hi']} की बारी", ur=f"پہلے میں! {V['ur']} کی باری", thumb="PEHLE MAIN!")
    bg = s.r.choice(OUT)
    s.add([N("मुन्ना और मामा, दोनों को {T} चाहिए {tha}!", "منا اور ماما، دونوں کو {T} چاہیے {tha}!", who="munna", act="jump")],
          bg=bg, props=[tp(s, 0.5, size=0.12)], trans="none", cam={"zoom": [1.12, 1.0], "focus": [0.5, 0.6]})
    s.add([N("दोनों खींचते रहे, खींचते रहे... पर खेल कोई नहीं पाया!", "دونوں کھینچتے رہے، کھینچتے رہے... پر کھیل کوئی نہیں پایا!", who="munna", act="sad")],
          bg=bg, props=[tp(s, 0.5, size=0.12, motion="spin")], sfx=[[0.6, "slide"]])
    s.add([N("तब मामा बोला, चलो बारी बारी खेलें!", "تب ماما بولا، چلو باری باری کھیلیں!", who="mama", act="nod"),
           N("मुन्ना नाच उठी!", "منا ناچ اٹھی!", who="munna", act="dance")],
          bg=bg, props=[tp(s, 0.5, size=0.12, motion="bounce")], fx=[[0.6, "hearts", 0.5, 0.4]], boost=True)
    s.moral = ("बारी बारी खेलो, सब ख़ुश रहेंगे!", "باری باری کھیلو، سب خوش رہیں گے!")
    s.add([N(*s.moral, who="munna", act="clap")], bg=bg)


def sp_count(s):
    """Counting 1 to 5 with the thing."""
    s.category = "counting"
    V = info(s.thing)
    s.title = dict(roman=f"Chalo Ginein {V['roman']}", hi=f"चलो गिनें: {V['hi']}", ur=f"چلو گنیں: {V['ur']}", thumb="1 2 3 4 5")
    bg = s.r.choice(OUT + IN)
    xs = (0.22, 0.36, 0.5, 0.64, 0.78)
    s.add([N("आज मुन्ना और मामा {T} गिनेंगे। आप भी साथ गिनो!", "آج منا اور ماما {T} گنیں گے۔ آپ بھی ساتھ گنو!", who="munna", act="jump")], bg=bg, trans="none")
    nums = [("एक", "ایک"), ("दो", "دو"), ("तीन", "تین"), ("चार", "چار"), ("पाँच", "پانچ")]
    lines = [N(hi + "!", ur + "!", who=("munna" if i % 2 == 0 else "mama"), act="wave") for i, (hi, ur) in enumerate(nums)]
    s.add(lines, bg=bg, props=[tp(s, x, y=0.55, size=0.08, start=0.35 + i * 0.95, motion="bounce") for i, x in enumerate(xs)],
          sfx=[[0.35 + i * 0.95, "ding"] for i in range(5)], text=[{"value": "5", "start": 4.3, "end": 9, "color": "#FF4D8B", "y": 0.2, "size": 0.14}])
    s.moral = ("पाँच {T}! शाबाश बच्चो!", "پانچ {T}! شاباش بچو!")
    s.add([N(*s.moral, who="mama", act="clap"), N("मुन्ना ख़ुशी से नाचने लगी!", "منا خوشی سے ناچنے لگی!", who="munna", act="dance")],
          bg=bg, props=[tp(s, x, y=0.55, size=0.08) for x in xs], fx=[[0.3, "confetti", 0.5, 0.3]], boost=True)


def sp_broken(s):
    """Mama breaks the thing by mistake, says sorry, they fix it together."""
    s.category = "manners"
    V = info(s.thing)
    s.title = dict(roman=f"Sorry Munna! {V['roman']} {roman_g(s.thing, 'Toot Gaya', 'Toot Gayi')}", hi="सॉरी मुन्ना!", ur="سوری منا!", thumb="SORRY!")
    bg = s.r.choice(IN)
    s.add([N("मामा ने मुन्ना {ka} {T} उठा {liya}...", "ماما نے منا {ka} {T} اٹھا {liya}...", who="mama", act="walk")],
          bg=bg, props=[tp(s, 0.45, size=0.12, end=2.8)], trans="none")
    s.add([N("धड़ाम! वो टूट {gaya}! मुन्ना रोने लगी।", "دھڑام! وہ ٹوٹ {gaya}! منا رونے لگی۔", who="munna", act="sad")],
          bg=bg, sfx=[[0.3, "drop"]], fx=[[0.3, "pop", 0.45, 0.6]])
    s.add([K("सॉरी मुन्ना!", "سوری منا!", "sad"),
           N("फिर दोनों ने मिल के उसे जोड़ दिया!", "پھر دونوں نے مل کے اسے جوڑ دیا!", who="mama", act="nod")], bg=bg,
          props=[tp(s, 0.5, size=0.12, start=2.5)], fx=[[2.6, "sparkles", 0.5, 0.5]], sfx=[[2.5, "twinkle"]])
    s.moral = ("सॉरी बोलो, और मदद करो!", "سوری بولو، اور مدد کرو!")
    s.add([N(*s.moral, who="munna", act="jump")], bg=bg, props=[tp(s, 0.5, size=0.12)], fx=[[0.3, "hearts", 0.5, 0.4]], boost=True)


def sp_magic(s):
    """The thing starts to glow: a magic wish, a funny result, a kind wish."""
    s.category = "magic"
    V = info(s.thing)
    s.title = dict(roman=f"Jadui {V['roman']}", hi=f"जादुई {V['hi']}", ur=f"جادوئی {V['ur']}", thumb="JADU!")
    bg = s.r.choice(OUT)
    s.add([N("अचानक मुन्ना {ka} {T} चमकने लग{aa}! जादू!", "اچانک منا {ka} {T} چمکنے لگ{aa}! جادو!", who="munna", act="surprised")],
          bg=bg, props=[tp(s, 0.5, y=0.5, size=0.12, motion="float")], fx=[[0.3, "sparkles", 0.5, 0.45]], sfx=[[0.3, "twinkle"]], trans="none")
    s.add([N("मामा ने आइसक्रीम माँगी, और आइसक्रीम बरसने लगी!", "ماما نے آئس کریم مانگی، اور آئس کریم برسنے لگی!", who="mama", act="jump")], bg=bg,
          props=[s.P("ice_cream", x, y=[[0, 0.05], [2.5, 0.7]], size=0.07) for x in (0.3, 0.5, 0.7)], sfx=[[1.0, "boing"]])
    s.add([N("सीधे मामा के सर पे! हाहाहा!", "سیدھے ماما کے سر پہ! ہاہاہا!", who="munna", act="laugh")], bg=bg)
    s.moral = ("सबसे अच्छा जादू है दोस्ती!", "سب سے اچھا جادو ہے دوستی!")
    s.add([M("मेरी विश: हम हमेशा दोस्त रहें!", "میری خواہش: ہم ہمیشہ دوست رہیں!", "nod"), N(*s.moral, who="mama", act="dance")],
          bg=bg, fx=[[0.4, "hearts", 0.5, 0.4]], boost=True)


def sp_stuck(s):
    """The thing is stuck high in a tree: they work it out together."""
    s.category = "problem-solving"
    V = info(s.thing)
    s.title = dict(roman=f"Ped Pe Atka {V['roman']}", hi=f"पेड़ पे अटका {V['hi']}", ur=f"پیڑ پہ اٹکا {V['ur']}", thumb="UPAR ATKA!")
    bg = s.r.choice(["garden", "park"])
    hi_ = tp(s, 0.62, y=0.3, size=0.1)
    s.add([N("मुन्ना {ka} {T} पेड़ पे अटक {gaya}!", "منا {ka} {T} پیڑ پہ اٹک {gaya}!", who="munna", act="surprised")],
          bg=bg, props=[hi_], trans="none", trees=[0.62])
    s.add([N("मामा कूदा, ऊँचा कूदा... पर नहीं पहुँचा!", "ماما کودا، اونچا کودا... پر نہیں پہنچا!", who="mama", act="jump")],
          bg=bg, props=[hi_], trees=[0.62], sfx=[[0.9, "boing"]])
    s.add([N("तभी मुन्ना बोली, मिल के फूँक मारो!", "تبھی منا بولی، مل کے پھونک مارو!", who="munna", act="jump"),
           N("फ़ूऊऊ! और {T} नीचे आ {gaya}!", "پھووو! اور {T} نیچے آ {gaya}!", who="mama", act="laugh")], bg=bg,
          props=[tp(s, 0.62, y=[[0, 0.3], [1.8, 0.3], [2.4, 0.78]], size=0.1)], trees=[0.62], sfx=[[2.4, "drop"]], fx=[[2.4, "stars", 0.6, 0.6]])
    s.moral = ("मिल के सोचो, तो हर मुश्किल आसान!", "مل کے سوچو، تو ہر مشکل آسان!")
    s.add([N(*s.moral, who="mama", act="clap")], bg=bg, props=[tp(s, 0.5, size=0.1, motion="bounce")], fx=[[0.3, "confetti", 0.5, 0.3]], boost=True)


def sp_gift(s):
    """Munna makes a surprise for Mama."""
    s.category = "friendship"
    s.title = dict(roman="Mama Ke Liye Surprise", hi="मामा के लिए सरप्राइज़", ur="ماما کے لیے سرپرائز", thumb="SURPRISE!")
    s.add([N("श्श्श! मुन्ना ने मामा के लिए सरप्राइज़ छुपाया है।", "شش! منا نے ماما کے لیے سرپرائز چھپایا ہے۔", who="munna", act="nod")],
          who=["munna"], bg=s.r.choice(IN), trans="none", props=[s.P("gift", 0.62, size=0.12, color="red")])
    s.add([N("मामा आया, तो मुन्ना बोली: आँखें बंद! एक, दो, तीन!", "ماما آیا، تو منا بولی: آنکھیں بند! ایک، دو، تین!", who="munna", act="jump")],
          props=[s.P("gift", 0.5, size=0.12, color="red", end=2.6)], sfx=[[2.6, "tada"]], fx=[[2.6, "confetti", 0.5, 0.35]])
    s.add([N("वाह! एक {pyara} {T}! मामा ख़ुशी से नाचने लगा!", "واہ! ایک {pyara} {T}! ماما خوشی سے ناچنے لگا!", who="mama", act="dance")],
          props=[tp(s, 0.5, y=0.45, size=0.12, motion="float")], fx=[[0.5, "hearts", 0.5, 0.4]], boost=True)
    s.moral = ("छोटा सा तोहफ़ा भी बड़ी ख़ुशी देता है!", "چھوٹا سا تحفہ بھی بڑی خوشی دیتا ہے!")
    s.add([N(*s.moral, who="munna", act="nod")])


def sp_animal(s):
    """A hungry baby animal: they share their food."""
    s.category = "animals"
    an = s.animal
    a_hi, a_ur, a_ro = ANIMAL_NAMES[an][:3]
    s.title = dict(roman=f"Bhooka {a_ro}", hi=f"भूखा {a_hi}", ur=f"بھوکا {a_ur}", thumb="BHOOKA?")
    bg = s.r.choice(OUT)
    pet = s.P(an, 0.5, size=0.09, baby=True)
    s.add([N(f"मुन्ना को एक प्यारा सा {a_hi} मिला!", f"منا کو ایک پیارا سا {a_ur} ملا!", who="munna", act="surprised"), (an, ANIMALS[an][0])],
          bg=bg, props=[pet], trans="none")
    s.add([N("वो भूखा था! मुन्ना ने {T} उसके साथ बाँट {liya}।", "وہ بھوکا تھا! منا نے {T} اس کے ساتھ بانٹ {liya}۔", who="munna", act="nod")],
          bg=bg, props=[pet, tp(s, 0.4, size=0.08, held_by="munna")])
    s.add([N("उसने मज़े से खाया!", "اس نے مزے سے کھایا!", who="mama", act="clap")],
          bg=bg, props=[pet], fx=[[0.6, "hearts", 0.5, 0.5]], boost=True)
    s.moral = ("जानवरों से प्यार करो, उनका ख़्याल रखो!", "جانوروں سے پیار کرو، ان کا خیال رکھو!")
    s.add([N(*s.moral, who="munna", act="nod"), N("बाय बाय छोटू!", "بائے بائے چھوٹو!", who="mama", act="wave")],
          bg=bg, props=[s.P(an, [[0, 0.5], [3, 1.2]], size=0.09, baby=True)])


def sp_plant(s):
    """Dec 9: planting a seed, watering it every day, waiting: patience."""
    s.category = "patience"
    V = info(s.thing)
    s.title = dict(roman=f"Chhota Sa Beej: {V['roman']}", hi=f"छोटा सा बीज: {V['hi']}", ur=f"چھوٹا سا بیج: {V['ur']}", thumb="SABR!")
    bg = "garden"
    s.add([N("मुन्ना को {T} का एक छोटा सा बीज मिला।", "منا کو {T} کا ایک چھوٹا سا بیج ملا۔", who="munna", act="surprised")],
          bg=bg, trans="none", cam={"zoom": [1.12, 1.0], "focus": [0.5, 0.6]})
    s.add([N("दोनों ने मिट्टी खोदी, बीज डाला, और पानी दिया।", "دونوں نے مٹی کھودی، بیج ڈالا، اور پانی دیا۔", who="mama", act="nod"),
           M("अब कितनी देर लगेगी?", "اب کتنی دیر لگے گی؟", "sad")],
          bg=bg, fx=[[1.2, "sparkles", 0.5, 0.7]], sfx=[[1.2, "twinkle"]])
    days = [("पहला दिन", "پہلا دن"), ("दूसरा दिन", "دوسرا دن"), ("तीसरा दिन", "تیسرا دن")]
    s.add([N(hi + ", पानी!", ur + "، پانی!", who=("munna" if i % 2 == 0 else "mama"), act="nod") for i, (hi, ur) in enumerate(days)], bg=bg,
          props=[s.P("flower", 0.5, size=0.05 + i * 0.025, color="green", start=0.4 + i * 1.3, end=1.7 + i * 1.3) for i in range(3)],
          sfx=[[0.4 + i * 1.3, "ding"] for i in range(3)])
    s.add([N("और फिर एक सुबह... {T} उग {gaya}!", "اور پھر ایک صبح... {T} اگ {gaya}!", who="munna", act="jump")],
          bg=bg, props=[tp(s, 0.5, size=0.11, motion="bounce")], sfx=[[0.3, "tada"]], fx=[[0.4, "stars", 0.5, 0.5]], boost=True)
    s.moral = ("सब्र का फल मीठा होता है!", "صبر کا پھل میٹھا ہوتا ہے!")
    s.add([N(*s.moral, who="mama", act="clap")], bg=bg, props=[tp(s, 0.5, size=0.11)], fx=[[0.3, "hearts", 0.5, 0.4]])


def sp_tidy(s):
    """Dec 9: toys everywhere; a tidy-up race turns cleaning into a game."""
    s.category = "good-habits"
    s.title = dict(roman="Safai Ki Race!", hi="सफ़ाई की रेस!", ur="صفائی کی ریس!", thumb="SAFAI RACE!")
    bg = s.r.choice(["living", "bedroom"])
    mess = [tp(s, 0.25, size=0.08), s.P("block", 0.4, size=0.07, color="blue"), s.P("ball", 0.62, size=0.07, color="red"), s.P("yoyo", 0.78, size=0.06, color="purple")]
    box_ = lambda: s.P("toybox", 0.5, size=0.13, color="orange")
    s.add([N("उफ़! कमरे में खिलौने ही खिलौने बिखरे थे!", "اف! کمرے میں کھلونے ہی کھلونے بکھرے تھے!", who="munna", act="surprised")],
          bg=bg, props=mess, trans="none", cam={"zoom": [1.12, 1.0], "focus": [0.5, 0.6]})
    s.add([K("चलो, सफ़ाई की रेस! एक, दो, तीन!", "چلو، صفائی کی ریس! ایک، دو، تین!", "jump")],
          bg=bg, props=mess + [box_()], sfx=[[2.2, "whoosh"]])
    s.add([N("{T} डिब्बे में! ब्लॉक डिब्बे में! गेंद डिब्बे में! और यो-यो भी!", "{T} ڈبے میں! بلاک ڈبے میں! گیند ڈبے میں! اور یو یو بھی!")],
          bg=bg, props=[box_()] + [dict(p, end=0.6 + i * 0.7) for i, p in enumerate(mess)], sfx=[[0.6 + i * 0.7, "ding"] for i in range(4)],
          acts={"munna": [[0, "walk"]], "mama": [[0, "walk"]]})
    s.add([N("देखो, कमरा कितना साफ़ हो गया! दोनों जीत गए!", "دیکھو، کمرہ کتنا صاف ہو گیا! دونوں جیت گئے!", who="munna", act="dance")],
          bg=bg, props=[box_()], fx=[[0.3, "sparkles", 0.5, 0.5]], sfx=[[0.2, "tada"]], boost=True)
    s.moral = ("अपनी चीज़ें ख़ुद समेटो, कमरा रहे साफ़ सुथरा!", "اپنی چیزیں خود سمیٹو، کمرہ رہے صاف ستھرا!")
    s.add([N(*s.moral, who="mama", act="nod")], bg=bg, props=[box_()], fx=[[0.3, "hearts", 0.5, 0.4]])


def sp_thanks(s):
    """Dec 13: Munna cannot carry the thing alone, Mama helps, she says thank you (and he says it back)."""
    s.category = "helping"
    s.title = dict(roman="Shukriya Mama!", hi="शुक्रिया मामा!", ur="شکریہ ماما!", thumb="SHUKRIYA!")
    bg = s.r.choice(OUT)
    s.add([N("मुन्ना {T} ले जा रही थी, पर वो बहुत भारी {tha}!", "منا {T} لے جا رہی تھی، پر وہ بہت بھاری {tha}!", who="munna", act="walk")],
          bg=bg, props=[tp(s, 0.4, size=0.12, held_by="munna")], trans="none", cam={"zoom": [1.12, 1.0], "focus": [0.5, 0.6]})
    s.add([N("धप! {T} नीचे {gira}। मुन्ना थक के बैठ गई।", "دھپ! {T} نیچے {gira}۔ منا تھک کے بیٹھ گئی۔", who="munna", act="sad")],
          bg=bg, props=[tp(s, 0.45, size=0.12)], sfx=[[0.3, "drop"]])
    s.add([N("तभी मामा भागा आया, चलो मिल के उठाते हैं!", "تبھی ماما بھاگا آیا، چلو مل کے اٹھاتے ہیں!", who="mama", act="jump"),
           M("शुक्रिया मामा!", "شکریہ ماما!", "clap")],
          bg=bg, props=[tp(s, 0.5, size=0.12, motion="bounce")], fx=[[0.6, "hearts", 0.5, 0.4]], sfx=[[0.5, "twinkle"]], boost=True)
    s.moral = ("कोई मदद करे, तो शुक्रिया ज़रूर बोलो!", "کوئی مدد کرے، تو شکریہ ضرور بولو!")
    s.add([N(*s.moral, who="mama", act="nod")], bg=bg, props=[tp(s, 0.5, size=0.12)])


def sp_healthy(s):
    """Dec 13: Mama only wants sweets and is tired; Munna's fruit gives him energy to play again."""
    s.category = "healthy-food"
    V = info(s.thing)
    fem = V["g_ur"] == "f"
    s.title = dict(roman=f"Taqat {roman_g(s.thing, 'Wala', 'Wali')} {V['roman']}", hi=f"ताक़त {'वाली' if fem else 'वाला'} {V['hi']}",
                   ur=f"طاقت {'والی' if fem else 'والا'} {V['ur']}", thumb="TAQAT!")
    bg = s.r.choice(OUT)
    s.add([N("मामा ने बहुत सारी टॉफ़ियाँ खाईं, और अब वो थक के लेट गया!", "ماما نے بہت ساری ٹافیاں کھائیں، اور اب وہ تھک کے لیٹ گیا!", who="mama", act="sad")],
          bg=bg, trans="none", cam={"zoom": [1.12, 1.0], "focus": [0.5, 0.6]})
    s.add([N("मुन्ना ने उसे {T} {diya}। खाओ, इसमें ताक़त है!", "منا نے اسے {T} {diya}۔ کھاؤ، اس میں طاقت ہے!", who="munna", act="nod")],
          bg=bg, props=[tp(s, 0.45, size=0.1, held_by="munna")], sfx=[[0.4, "ding"]])
    s.add([N("कुरकुर, कुरकुर! और मामा फिर से उछलने लगा!", "کرکر، کرکر! اور ماما پھر سے اچھلنے لگا!", who="mama", act="jump")],
          bg=bg, fx=[[0.5, "stars", 0.5, 0.45]], sfx=[[0.6, "boing"]], boost=True)
    s.moral = ("फल और सब्ज़ी खाओ, मज़बूत बन जाओ!", "پھل اور سبزی کھاؤ، مضبوط بن جاؤ!")
    s.add([N(*s.moral, who="munna", act="clap")], bg=bg, props=[tp(s, 0.5, size=0.1, motion="bounce")], fx=[[0.3, "confetti", 0.5, 0.3]])


# Dec 13 (trend research with vidIQ, Instagram/TikTok breakouts in Hindi/Urdu animation, last 30 days): the animated
# Reels that broke out were two-kid comedy with a twist (sibling banter, 464K views at 131x the creator's median) and
# a small dilemma that ends by asking viewers what they would do (2.2M views at 913x). Two original patterns in
# that shape, for small children: a funny fairness trick, and an honest choice with a comment question.
def sp_fair(s):
    """Bobo cuts the treat and keeps the bigger piece; Mishi's rule: the one who cuts chooses last. Fairness."""
    s.category = "funny-fair"
    V = info(s.thing)
    s.title = dict(roman=f"Bada Tukda Kiska? {V['roman']}", hi=f"बड़ा टुकड़ा किसका? {V['hi']}", ur=f"بڑا ٹکڑا کس کا؟ {V['ur']}", thumb="BADA TUKDA?")
    bg = s.r.choice(IN)
    s.add([N("मामा ने {T} काटा, और बड़ा टुकड़ा झट से अपना! हीहीही!", "ماما نے {T} کاٹا، اور بڑا ٹکڑا جھٹ سے اپنا! ہی ہی ہی!", who="mama", act="laugh")],
          bg=bg, props=[tp(s, 0.5, size=0.12)], trans="none", sfx=[[0.6, "pop"]])
    s.add([N("मुन्ना ने आँखें छोटी कीं... एक मिनट!", "منا نے آنکھیں چھوٹی کیں... ایک منٹ!", who="munna", act="shake")],
          bg=bg, props=[tp(s, 0.62, size=0.12)])
    s.add([N("नया नियम! जो काटेगा, वो बाद में चुनेगा!", "نیا اصول! جو کاٹے گا، وہ بعد میں چنے گا!", who="munna", act="nod"),
           N("अब मामा ने बिल्कुल बराबर काटा! हाहाहा!", "اب ماما نے بالکل برابر کاٹا! ہاہاہا!", who="mama", act="surprised")],
          bg=bg, props=[tp(s, 0.4, size=0.1), tp(s, 0.6, size=0.1)], sfx=[[0.4, "ding"]], fx=[[0.6, "stars", 0.5, 0.45]], boost=True)
    s.moral = ("बराबर बाँटो, तो सब ख़ुश! आप क्या करते? कमेंट में बताओ!", "برابر بانٹو، تو سب خوش! آپ کیا کرتے؟ کمنٹ میں بتاؤ!")
    s.add([N(*s.moral, who="munna", act="clap")], bg=bg, props=[tp(s, 0.4, size=0.1), tp(s, 0.6, size=0.1)])


def sp_choice(s):
    """Mishi finds Bobo's lost thing when nobody is looking: keep it or give it back? She gives it back."""
    s.category = "honesty"
    s.title = dict(roman="Aap Kya Karte?", hi="आप क्या करते?", ur="آپ کیا کرتے؟", thumb="AAP KYA KARTE?")
    bg = s.r.choice(OUT)
    s.add([N("मुन्ना को घास में एक {pyara} {T} {mila}... मामा {ka}!", "منا کو گھاس میں ایک {pyara} {T} {mila}... ماما {ka}!", who="munna", act="surprised")],
          bg=bg, props=[tp(s, 0.45, size=0.11, motion="bounce")], trans="none")
    s.add([N("रख लूँ? या वापस करूँ?", "رکھ لوں؟ یا واپس کروں؟", who="munna", act="shake")],
          bg=bg, props=[tp(s, 0.45, size=0.11, held_by="munna")], sfx=[[0.5, "boing"]])
    s.add([N("उधर मामा रो रहा था, {mera} {T} कहाँ {gaya}?", "ادھر ماما رو رہا تھا، {mera} {T} کہاں {gaya}؟", who="mama", act="sad"),
           N("मुन्ना भागी, ये लो! मामा ख़ुशी से उछल पड़ा!", "منا بھاگی، یہ لو! ماما خوشی سے اچھل پڑا!", who="mama", act="jump")],
          bg=bg, props=[tp(s, 0.55, size=0.11)], fx=[[1.6, "hearts", 0.5, 0.45]], sfx=[[1.5, "tada"]], boost=True)
    s.moral = ("सच्चाई सबसे अच्छी! आप क्या करते? कमेंट में बताओ!", "سچائی سب سے اچھی! آپ کیا کرتے؟ کمنٹ میں بتاؤ!")
    s.add([N(*s.moral, who="munna", act="nod")], bg=bg)


# Dec 14 (owner: "aisi videos bna k upload kro", from his research of Hindi Shorts breaking out this week: funny twist
# stories, a funny animal, a harmless mystery, a childhood kite story, learning games). Our own original stories.
def sp_twist(s):
    """Funny twist (micro comedy): Mishi gives Bobo an 'invisible' treat, he chews the air... then the real one."""
    s.category = "funny-twist"
    V = info(s.thing)
    s.title = dict(roman=f"Ghayab {V['roman']}!", hi=f"ग़ायब {V['hi']}!", ur=f"غائب {V['ur']}!", thumb="GHAYAB?!")
    bg = s.r.choice(IN + OUT)
    s.add([N("मुन्ना बोली, ये लो, एक जादुई {T}! पर ये दिखता नहीं!", "منا بولی، یہ لو، ایک جادوئی {T}! پر یہ دکھتا نہیں!", who="munna", act="laugh")],
          bg=bg, trans="none")
    s.add([N("मामा ने हवा पकड़ी, और चप चप खाने लगा! वाह, बहुत मज़ेदार!", "ماما نے ہوا پکڑی، اور چپ چپ کھانے لگا! واہ، بہت مزیدار!", who="mama", act="laugh"),
           N("मुन्ना हँसते हँसते गिर पड़ी! हाहाहा!", "منا ہنستے ہنستے گر پڑی! ہاہاہا!", who="munna", act="laugh")], bg=bg, sfx=[[0.6, "pop"]])
    s.add([N("फिर उसने पीछे से असली {T} निकाला। ये रहा असली वाला!", "پھر اس نے پیچھے سے اصلی {T} نکالا۔ یہ رہا اصلی والا!", who="munna", act="jump"),
           N("मामा बोला, अरे! तो मैं अब तक क्या खा रहा था?", "ماما بولا، ارے! تو میں اب تک کیا کھا رہا تھا؟", who="mama", act="surprised")],
          bg=bg, props=[tp(s, 0.5, size=0.11, motion="bounce")], sfx=[[0.4, "twinkle"]], fx=[[0.4, "stars", 0.5, 0.45]], boost=True)
    s.moral = ("मज़ाक भी करो, और बाँट के खाओ भी! कल मुन्ना क्या शरारत करेगी?", "مذاق بھی کرو، اور بانٹ کے کھاؤ بھی! کل منا کیا شرارت کرے گی؟")
    s.add([N(*s.moral, who="mama", act="clap")], bg=bg, props=[tp(s, 0.5, size=0.11)])


def sp_hiccup(s):
    """Funny animal: a baby animal has the hiccups; every trick fails; Bobo's sneeze scares them away."""
    s.category = "funny-animals"
    an = s.animal
    a_hi, a_ur, a_ro = ANIMAL_NAMES[an][:3]
    s.title = dict(roman=f"Hichki Wala {a_ro}!", hi=f"हिचकी वाला {a_hi}!", ur=f"ہچکی والا {a_ur}!", thumb="HICHKI!")
    bg = s.r.choice(OUT)
    pet = s.P(an, 0.55, size=0.09, baby=True, motion="bounce")
    s.add([N(f"हिच! हिच! ये {a_hi} तो हिचकी पे हिचकी ले रहा था!", f"ہچ! ہچ! یہ {a_ur} تو ہچکی پہ ہچکی لے رہا تھا!", who="munna", act="surprised"), (an, ANIMALS[an][0])],
          bg=bg, props=[pet], trans="none", sfx=[[0.2, "boing"], [0.9, "boing"]])
    s.add([N("मुन्ना ने पानी दिया... हिच! मामा ने गाना गाया... हिच!", "منا نے پانی دیا... ہچ! ماما نے گانا گایا... ہچ!", who="mama", act="dance")],
          bg=bg, props=[pet], sfx=[[1.2, "boing"], [2.6, "boing"]])
    s.add([N("तभी मामा को ज़ोर की छींक आई... आ... आ... छीं!", "تبھی ماما کو زور کی چھینک آئی... آ... آ... چھیں!", who="mama", act="surprised"),
           N("और हिचकी डर के भाग गई! हाहाहा!", "اور ہچکی ڈر کے بھاگ گئی! ہاہاہا!", who="munna", act="laugh")],
          bg=bg, props=[s.P(an, 0.55, size=0.09, baby=True)], sfx=[[1.4, "whoosh"]], fx=[[1.6, "stars", 0.5, 0.45]], boost=True)
    s.moral = ("दोस्त की मदद करो, चाहे वो छोटा सा क्यों न हो! आपको हिचकी आए तो क्या करते हो?",
               "دوست کی مدد کرو، چاہے وہ چھوٹا سا کیوں نہ ہو! آپ کو ہچکی آئے تو کیا کرتے ہو؟")
    s.add([N(*s.moral, who="munna", act="nod")], bg=bg, props=[s.P(an, 0.55, size=0.09, baby=True)])


def sp_box(s):
    """Harmless mystery (mini story, 40-70 s): a box that hops by itself; three clues; a baby animal inside."""
    s.category = "mystery"
    an = s.animal
    a_hi, a_ur, a_ro = ANIMAL_NAMES[an][:3]
    s.title = dict(roman="Uchalta Hua Dabba!", hi="उछलता हुआ डिब्बा!", ur="اچھلتا ہوا ڈبہ!", thumb="ANDAR KYA HAI?")
    bg = s.r.choice(IN)
    box = lambda m="bounce": s.P("toybox", 0.5, size=0.13, color="orange", motion=m)
    s.add([N("ठक! ठक! कमरे में एक डिब्बा अपने आप उछल रहा था!", "ٹھک! ٹھک! کمرے میں ایک ڈبہ اپنے آپ اچھل رہا تھا!", who="munna", act="surprised")],
          bg=bg, props=[box()], trans="none", sfx=[[0.3, "boing"], [1.0, "boing"]])
    s.add([N("मामा बोला, ज़रूर अंदर कोई भूत है!", "ماما بولا، ضرور اندر کوئی بھوت ہے!", who="mama", act="shake"),
           N("मुन्ना हँसी, भूत? डिब्बे में? चलो, सुराग़ ढूँढते हैं!", "منا ہنسی، بھوت؟ ڈبے میں؟ چلو، سراغ ڈھونڈتے ہیں!", who="munna", act="laugh")],
          bg=bg, props=[box(None)])
    s.add([N("पहला सुराग़: डिब्बे के पास छोटे छोटे पैरों के निशान!", "پہلا سراغ: ڈبے کے پاس چھوٹے چھوٹے پیروں کے نشان!", who="munna", act="nod"),
           N("दूसरा सुराग़: अंदर से आवाज़ आई...", "دوسرا سراغ: اندر سے آواز آئی...", who="mama", act="surprised"), (an, ANIMALS[an][0])],
          bg=bg, props=[box()], sfx=[[0.4, "pop"]])
    s.add([N("तीसरा सुराग़: खाने की प्लेट ख़ाली! किसने खाया?", "تیسرا سراغ: کھانے کی پلیٹ خالی! کس نے کھایا؟", who="mama", act="laugh")], bg=bg, props=[box(None)])
    s.add([N("दोनों ने मिल के ढक्कन खोला... एक, दो, तीन!", "دونوں نے مل کے ڈھکن کھولا... ایک، دو، تین!", who="munna", act="jump"),
           N(f"अंदर था, एक प्यारा सा {a_hi}! खाना खा के वो उछल रहा था!", f"اندر تھا، ایک پیارا سا {a_ur}! کھانا کھا کے وہ اچھل رہا تھا!", who="mama", act="laugh")],
          bg=bg, props=[s.P(an, 0.5, size=0.09, baby=True, motion="bounce")], sfx=[[0.2, "tada"]], fx=[[0.4, "confetti", 0.5, 0.35]], boost=True)
    s.moral = ("डरने से पहले, सुराग़ देखो! अगली बार डिब्बे में क्या होगा? कमेंट में बताओ!", "ڈرنے سے پہلے، سراغ دیکھو! اگلی بار ڈبے میں کیا ہوگا؟ کمنٹ میں بتاؤ!")
    s.add([N(*s.moral, who="munna", act="clap")], bg=bg, props=[s.P(an, 0.5, size=0.09, baby=True)])


def sp_kite(s):
    """Childhood + friendship (mini story): two kites tangle in the sky; instead of fighting they fly one big kite together."""
    s.category = "friendship"
    s.title = dict(roman="Patang Ki Ladai!", hi="पतंग की लड़ाई!", ur="پتنگ کی لڑائی!", thumb="PATANG!")
    bg = s.r.choice(["park", "meadow"])
    k1 = lambda y=0.3: s.P("kite", 0.35, y=y, size=0.08, color="red", motion="float")
    k2 = lambda y=0.3: s.P("kite", 0.65, y=y, size=0.08, color="blue", motion="float")
    s.add([N("आज बड़ी पतंग रेस! मुन्ना की लाल, मामा की नीली!", "آج بڑی پتنگ ریس! منا کی لال، ماما کی نیلی!", who="munna", act="jump")],
          bg=bg, props=[k1(), k2()], trans="none", sfx=[[0.3, "whoosh"]])
    s.add([N("ऊपर, और ऊपर! पर हवा ने दोनों पतंगें उलझा दीं!", "اوپر، اور اوپر! پر ہوا نے دونوں پتنگیں الجھا دیں!", who="mama", act="surprised")],
          bg=bg, props=[s.P("kite", [[0, 0.35], [2.5, 0.48]], y=0.25, size=0.08, color="red"), s.P("kite", [[0, 0.65], [2.5, 0.52]], y=0.25, size=0.08, color="blue")],
          sfx=[[2.4, "pop"]])
    s.add([K("मेरी पतंग छोड़ो!", "میری پتنگ چھوڑو!", "shake"), M("नहीं, तुम छोड़ो!", "نہیں، تم چھوڑو!", "shake")], bg=bg,
          props=[s.P("kite", 0.48, y=0.25, size=0.08, color="red"), s.P("kite", 0.52, y=0.25, size=0.08, color="blue")])
    s.add([N("तभी मुन्ना को आइडिया आया। चलो, दोनों मिल के उड़ाते हैं!", "تبھی منا کو آئیڈیا آیا۔ چلو، دونوں مل کے اڑاتے ہیں!", who="munna", act="nod"),
           N("और दोनों पतंगें मिल के सबसे ऊँची उड़ीं! वाह!", "اور دونوں پتنگیں مل کے سب سے اونچی اڑیں! واہ!", who="mama", act="jump")],
          bg=bg, props=[s.P("kite", 0.48, y=[[0, 0.25], [3, 0.12]], size=0.09, color="red"), s.P("kite", 0.53, y=[[0, 0.26], [3, 0.13]], size=0.09, color="blue")],
          sfx=[[1.6, "tada"]], fx=[[1.8, "stars", 0.5, 0.25]], boost=True)
    s.moral = ("लड़ाई से नहीं, दोस्ती से ऊँचा उड़ते हैं! आपकी पतंग किस रंग की है?", "لڑائی سے نہیں، دوستی سے اونچا اڑتے ہیں! آپ کی پتنگ کس رنگ کی ہے؟")
    s.add([N(*s.moral, who="munna", act="clap")], bg=bg, props=[k1(0.15), k2(0.15)])


def sp_guess(s):
    """Learning game: whose sound is it? Three animal sounds, the viewer guesses before the reveal."""
    s.category = "learning-game"
    s.title = dict(roman="Kaun Bola? Pehchano!", hi="कौन बोला? पहचानो!", ur="کون بولا؟ پہچانو!", thumb="KAUN BOLA?")
    bg = s.r.choice(OUT)
    pool = [a for a in ("dog", "cat", "cow", "goat", "elephant", "pig") if a in ANIMALS]
    picks = s.r.sample(pool, 3)
    s.add([N("खेल शुरू! आवाज़ सुनो, और बताओ कौन बोला!", "کھیل شروع! آواز سنو، اور بتاؤ کون بولا!", who="munna", act="jump")], bg=bg, trans="none",
          sfx=[[0.2, "ding"]])
    for i, an in enumerate(picks):
        a_hi, a_ur = ANIMAL_NAMES[an][:2]
        s.add([(an, ANIMALS[an][0]), N("एक, दो, तीन... बताओ!", "ایک، دو، تین... بتاؤ!", who=("mama" if i % 2 else "munna"), act="nod"),
               N(f"हाँ! ये था {a_hi}! शाबाश!", f"ہاں! یہ تھا {a_ur}! شاباش!", who=("munna" if i % 2 else "mama"), act="clap")],
              bg=bg, props=[s.P(an, 0.5, size=0.09, baby=True, start=2.2, motion="bounce")], sfx=[[2.2, "tada"]], fx=[[2.3, "stars", 0.5, 0.45]])
    s.moral = ("आपने कितने पहचाने? कमेंट में अपना स्कोर लिखो!", "آپ نے کتنے پہچانے؟ کمنٹ میں اپنا سکور لکھو!")
    s.add([N(*s.moral, who="mama", act="clap")], bg=bg, fx=[[0.3, "confetti", 0.5, 0.3]], boost=True)


# 17 Dec 2026: the new places of the 3D studio (a seaside, a playground in the park) get their own stories
def sp_castle(s):
    """Seaside: a wave washes the sand castle away; crying does not bring it back, building together does."""
    s.category = "never-give-up"
    s.title = dict(roman="Ret Ka Mahal!", hi="रेत का महल!", ur="ریت کا محل!", thumb="RET KA MAHAL!")
    castle = lambda c="pink", **k: s.P("sandcastle", 0.5, size=0.15, color=c, **k)
    s.add([N("मुन्ना ने समंदर किनारे रेत का महल बनाया! कितना प्यारा!", "منا نے سمندر کنارے ریت کا محل بنایا! کتنا پیارا!", who="munna", act="clap")],
          bg="beach", shot="insert", props=[castle()], trans="none", sfx=[[0.4, "twinkle"]])
    s.add([N("अरे! एक बड़ी लहर आई, और महल बह गया!", "ارے! ایک بڑی لہر آئی، اور محل بہہ گیا!", who="munna", act="sad")],
          bg="beach", shot="insert", props=[s.P("sandpile", 0.5, size=0.15, color="pink")], sfx=[[0.3, "whoosh"], [1.2, "splash"]])
    s.add([N("मामा बोला, रोना नहीं! इस बार थोड़ा दूर बनाते हैं!", "ماما بولا، رونا نہیں! اس بار تھوڑا دور بناتے ہیں!", who="mama", act="nod"),
           N("दोनों ने मिल के बनाया... और भी बड़ा महल!", "دونوں نے مل کے بنایا... اور بھی بڑا محل!", who="munna", act="jump")],
          bg="beach", shot="two", props=[s.P("sandcastle", 0.5, size=0.19, color="yellow", start=2.6)], fx=[[2.7, "stars", 0.5, 0.5]], sfx=[[2.6, "tada"]], boost=True)
    s.moral = ("गिर जाए तो फिर से बनाओ! आप रेत में क्या बनाते हो?", "گر جائے تو پھر سے بناؤ! آپ ریت میں کیا بناتے ہو؟")
    s.add([N(*s.moral, who="mama", act="clap")], bg="beach", props=[s.P("sandcastle", 0.5, size=0.19, color="yellow")])


def sp_slide(s):
    """Playground: both want to be first on the slide and nobody slides; one turn each, and everybody plays."""
    s.category = "taking-turns"
    s.title = dict(roman="Pehle Kaun? Jhoola Time!", hi="पहले कौन? झूला टाइम!", ur="پہلے کون؟ جھولا ٹائم!", thumb="PEHLE KAUN?")
    s.add([N("पार्क में नया झूला! मुन्ना बोली, पहले मैं!", "پارک میں نیا جھولا! منا بولی، پہلے میں!", who="munna", act="jump")], bg="park", trans="none", sfx=[[0.3, "boing"]])
    s.add([N("मामा बोला, नहीं! पहले मैं! और दोनों वहीं खड़े रह गए।", "ماما بولا، نہیں! پہلے میں! اور دونوں وہیں کھڑے رہ گئے۔", who="mama", act="shake")], bg="park")
    s.add([N("तभी मुन्ना को आइडिया आया! एक बार तुम, एक बार मैं!", "تبھی منا کو آئیڈیا آیا! ایک بار تم، ایک بار میں!", who="munna", act="nod"),
           N("फिर तो ख़ूब मज़ा आया! वीईई!", "پھر تو خوب مزہ آیا! ویییی!", who="mama", act="dance")], bg="park", sfx=[[1.0, "ding"], [3.6, "whoosh"]],
          fx=[[3.4, "confetti", 0.5, 0.3]], boost=True)
    s.moral = ("बारी बारी खेलो, तो सब जीतते हैं! आपको कौन सा झूला पसंद है?", "باری باری کھیلو، تو سب جیتتے ہیں! آپ کو کون سا جھولا پسند ہے؟")
    s.add([N(*s.moral, who="munna", act="clap")], bg="park")


def sp_echo(s):
    """20 Dec: the hills answer: shout something cross and something cross comes back, say something kind and it is kind too."""
    s.category = "kind-words"
    s.title = dict(roman="Pahad Bolta Hai!", hi="पहाड़ बोलता है!", ur="پہاڑ بولتا ہے!", thumb="KAUN BOLA?!")
    s.add([N("मामा ने ज़ोर से पुकारा... कौन है वहाँ? और पहाड़ से आवाज़ आई... कौन है वहाँ!", "ماما نے زور سے پکارا... کون ہے وہاں؟ اور پہاڑ سے آواز آئی... کون ہے وہاں!", who="mama", act="surprised")],
          bg="meadow", trans="none", sfx=[[0.3, "whoosh"]])
    s.add([N("मामा चिढ़ गया। मेरी नक़ल मत करो! पहाड़ भी बोला... मत करो, मत करो!", "ماما چڑ گیا۔ میری نقل مت کرو! پہاڑ بھی بولا... مت کرو، مت کرو!", who="mama", act="shake")],
          bg="meadow", sfx=[[1.6, "boing"]])
    s.add([N("मुन्ना हँसी, अरे, ये तो तुम्हारी अपनी आवाज़ है! कुछ प्यारा बोल के देखो!", "منا ہنسی، ارے، یہ تو تمہاری اپنی آواز ہے! کچھ پیارا بول کے دیکھو!", who="munna", act="laugh"),
           N("मामा बोला, तुम मेरे दोस्त हो! और पहाड़ भी बोला... दोस्त हो, दोस्त हो!", "ماما بولا، تم میرے دوست ہو! اور پہاڑ بھی بولا... دوست ہو، دوست ہو!", who="mama", act="jump")],
          bg="meadow", sfx=[[4.4, "twinkle"]], fx=[[4.6, "hearts", 0.5, 0.35]], boost=True)
    s.moral = ("जैसा बोलोगे, वैसा सुनोगे! आप पहाड़ से क्या कहोगे?", "جیسا بولو گے، ویسا سنو گے! آپ پہاڑ سے کیا کہو گے؟")
    s.add([N(*s.moral, who="munna", act="clap")], bg="meadow", fx=[[0.4, "stars", 0.5, 0.3]])


def sp_hide(s):
    """20 Dec: hide and seek: Bobo shuts his eyes and is sure that nobody can see him; then they count properly and play."""
    s.category = "funny-game"
    s.title = dict(roman="Chhupan Chhupai!", hi="छुपन छुपाई!", ur="چھپن چھپائی!", thumb="KAHAN CHHUPA?")
    bg = s.r.choice(["garden", "park", "living", "bedroom"])
    s.add([N("छुपन छुपाई! मुन्ना ने गिना... एक, दो, तीन, चार, पाँच!", "چھپن چھپائی! منا نے گنا... ایک، دو، تین، چار، پانچ!", who="munna", act="nod")], bg=bg, trans="none", sfx=[[0.3, "ding"]])
    s.add([N("और मामा कहाँ छुपा? बीच में खड़ा, बस आँखें बंद!", "اور ماما کہاں چھپا؟ بیچ میں کھڑا، بس آنکھیں بند!", who="mama", act="sleep"),
           N("मैं कुछ नहीं देख रहा, तो तुम भी मुझे नहीं देख सकती!", "میں کچھ نہیں دیکھ رہا، تو تم بھی مجھے نہیں دیکھ سکتی!", who="mama", act="nod")], bg=bg, sfx=[[0.8, "boing"]])
    s.add([N("मुन्ना हँसते हँसते लोट पोट! मामा, तुम तो सामने खड़े हो!", "منا ہنستے ہنستے لوٹ پوٹ! ماما، تم تو سامنے کھڑے ہو!", who="munna", act="laugh"),
           N("मामा बोला, अरे! अब समझा! इस बार सच में छुपूँगा!", "ماما بولا، ارے! اب سمجھا! اس بار سچ میں چھپوں گا!", who="mama", act="jump")], bg=bg, sfx=[[0.3, "giggle"], [4.0, "tada"]],
          fx=[[4.2, "confetti", 0.5, 0.3]], boost=True)
    s.moral = ("ग़लती पे हँसो, फिर से खेलो! आपकी छुपने की पसंदीदा जगह कौन सी है?", "غلطی پہ ہنسو، پھر سے کھیلو! آپ کی چھپنے کی پسندیدہ جگہ کون سی ہے؟")
    s.add([N(*s.moral, who="munna", act="clap")], bg=bg)


def sp_brush(s):
    """21 Dec: bedtime: Bobo wants to skip brushing; the 'sugar bugs' story, two minutes of brushing to a song, a sparkling smile."""
    s.category = "good-habits"
    s.title = dict(roman="Daant Chamkao!", hi="दाँत चमकाओ!", ur="دانت چمکاؤ!", thumb="DAANT CHAMKAO!")
    s.add([N("रात हो गई! मुन्ना बोली, चलो मामा, दाँत साफ़ करें!", "رات ہو گئی! منا بولی، چلو ماما، دانت صاف کریں!", who="munna", act="wave")],
          bg="bathroom", trans="none", sfx=[[0.3, "ding"]])
    s.add([N("मामा बोला, आज नहीं! मुझे नींद आ रही है!", "ماما بولا، آج نہیں! مجھے نیند آ رہی ہے!", who="mama", act="shake"),
           N("मुन्ना बोली, ब्रश नहीं किया तो दाँतों में छोटे छोटे कीड़े आ जाएँगे!", "منا بولی، برش نہیں کیا تو دانتوں میں چھوٹے چھوٹے کیڑے آ جائیں گے!", who="munna", act="surprised")],
          bg="bathroom", sfx=[[2.6, "boing"]])
    s.add([N("मामा ने झट से ब्रश उठाया! ऊपर नीचे, गोल गोल, आगे पीछे!", "ماما نے جھٹ سے برش اٹھایا! اوپر نیچے، گول گول، آگے پیچھے!", who="mama", act="nod"),
           N("और देखो! दोनों के दाँत चमक उठे!", "اور دیکھو! دونوں کے دانت چمک اٹھے!", who="munna", act="laugh")],
          bg="bathroom", shot="two", sfx=[[0.4, "whoosh"], [3.4, "twinkle"]], fx=[[3.5, "stars", 0.5, 0.4]], boost=True)
    s.moral = ("सुबह और रात, दोनों बार ब्रश! आपका ब्रश किस रंग का है?", "صبح اور رات، دونوں بار برش! آپ کا برش کس رنگ کا ہے؟")
    s.add([N(*s.moral, who="mama", act="clap")], bg="bathroom", fx=[[0.3, "confetti", 0.5, 0.3]])


SHAPES = (("ball", "red", ("गोल", "گول"), "O"), ("block", "blue", ("चौकोर", "چوکور"), "[ ]"), ("star", "yellow", ("तारे जैसा", "تارے جیسا"), "*"))


def sp_shapes(s):
    """21 Dec: learning game: round, square, star: the viewer names the shape before the children do."""
    s.category = "learning-game"
    s.title = dict(roman="Shape Pehchano!", hi="शेप पहचानो!", ur="شیپ پہچانو!", thumb="KAUN SI SHAPE?")
    bg = s.r.choice(OUT + IN)
    s.add([N("शेप का खेल! देखो और बताओ, ये कैसा है?", "شیپ کا کھیل! دیکھو اور بتاؤ، یہ کیسا ہے؟", who="munna", act="jump")], bg=bg, trans="none", sfx=[[0.2, "ding"]])
    for i, (kind, col, (hi, ur), _) in enumerate(SHAPES):
        a, b = ("munna", "mama") if i % 2 == 0 else ("mama", "munna")
        s.add([N("एक, दो, तीन... बताओ!", "ایک، دو، تین... بتاؤ!", who=a, act="nod"),
               N(f"{hi}! शाबाश!", f"{ur}! شاباش!", who=b, act="clap")],
              bg=bg, props=[s.P(kind, 0.5, y=0.5, size=0.1, color=col, start=0.2, motion="bounce")], sfx=[[2.0, "tada"]], fx=[[2.1, "stars", 0.5, 0.45]])
    s.moral = ("आपके कमरे में गोल चीज़ कौन सी है? कमेंट में बताओ!", "آپ کے کمرے میں گول چیز کون سی ہے؟ کمنٹ میں بتاؤ!")
    s.add([N(*s.moral, who="mama", act="clap")], bg=bg, props=[s.P(k, x, y=0.55, size=0.08, color=c) for (k, c, _, _), x in zip(SHAPES, (0.3, 0.5, 0.7))],
          fx=[[0.3, "confetti", 0.5, 0.3]], boost=True)


def sp_brave(s):
    """22 Dec: Munna is scared of the big slide; Mama holds her hand and they count to three; she slides, and folds her arms
    proudly (the official picture's pose): I did it! Courage, one small try."""
    s.category = "courage"
    s.title = dict(roman="Bahadur Munna!", hi="बहादुर मुन्ना!", ur="بہادر منا!", thumb="DAR GAYI?!")
    s.add([N("पार्क की सबसे बड़ी स्लाइड! मुन्ना ऊपर तो चढ़ गई... पर नीचे देख के काँपने लगी!", "پارک کی سب سے بڑی سلائیڈ! منا اوپر تو چڑھ گئی... پر نیچے دیکھ کے کانپنے لگی!", who="munna", act="shiver")],
          bg="park", trans="none", cam={"zoom": [1.12, 1.0], "focus": [0.5, 0.6]}, sfx=[[0.4, "boing"]])
    s.add([N("मामा बोला, डरो मत! मैं नीचे खड़ा हूँ। चलो, एक, दो...", "ماما بولا، ڈرو مت! میں نیچے کھڑا ہوں۔ چلو، ایک، دو...", who="mama", act="wave"),
           N("तीन! वीईईई!", "تین! ویییی!", who="munna", act="jump")],
          bg="park", sfx=[[3.0, "whoosh"]], fx=[[3.2, "stars", 0.5, 0.4]])
    s.add([N("मुन्ना ने हाथ बाँधे और मुस्कुराई, देखा? मैंने कर दिखाया!", "منا نے ہاتھ باندھے اور مسکرائی، دیکھا؟ میں نے کر دکھایا!", who="munna", act="proud"),
           N("मामा ने ताली बजाई, शाबाश बहादुर मुन्ना!", "ماما نے تالی بجائی، شاباش بہادر منا!", who="mama", act="clap")],
          bg="park", shot="two", sfx=[[0.3, "tada"]], fx=[[0.4, "confetti", 0.5, 0.3]], boost=True)
    s.moral = ("डर लगे, तो भी एक छोटी सी कोशिश करो! आपने पहली बार क्या किया था?", "ڈر لگے، تو بھی ایک چھوٹی سی کوشش کرو! آپ نے پہلی بار کیا کیا تھا؟")
    s.add([N(*s.moral, who="munna", act="proud")], bg="park", fx=[[0.3, "hearts", 0.5, 0.4]])


def sp_please(s):
    """22 Dec: Mama wants Munna's toy and just says 'give it!'; she folds her arms: first the magic word! Please and thank you."""
    s.category = "manners"
    V = info(s.thing)
    s.title = dict(roman="Jadoo Ka Lafz!", hi="जादू का शब्द!", ur="جادو کا لفظ!", thumb="JADOO KA LAFZ?")
    bg = s.r.choice(OUT + IN)
    s.add([N("मुन्ना {T} से खेल रही थी। मामा बोला, मुझे दो! अभी दो!", "منا {T} سے کھیل رہی تھی۔ ماما بولا، مجھے دو! ابھی دو!", who="mama", act="jump")],
          bg=bg, props=[tp(s, 0.4, size=0.11, held_by="munna")], trans="none", sfx=[[0.3, "boing"]])
    s.add([N("मुन्ना ने हाथ बाँध लिए। पहले जादू का शब्द बोलो!", "منا نے ہاتھ باندھ لیے۔ پہلے جادو کا لفظ بولو!", who="munna", act="proud"),
           N("मामा सोच में पड़ गया... अबरा का डबरा?", "ماما سوچ میں پڑ گیا... ابرا کا ڈبرا؟", who="mama", act="nod")],
          bg=bg, props=[tp(s, 0.4, size=0.11)], sfx=[[3.6, "giggle"]])
    s.add([N("मुन्ना हँसी, नहीं! प्लीज़! मामा मुस्कुराया, प्लीज़ मुन्ना!", "منا ہنسی، نہیں! پلیز! ماما مسکرایا، پلیز منا!", who="munna", act="laugh"),
           N("और मुन्ना ने ख़ुशी से दे दिया। मामा बोला, शुक्रिया!", "اور منا نے خوشی سے دے دیا۔ ماما بولا، شکریہ!", who="mama", act="clap")],
          bg=bg, props=[tp(s, 0.6, size=0.11, start=2.8, motion="bounce")], sfx=[[2.8, "twinkle"]], fx=[[3.0, "sparkles", 0.5, 0.4]], boost=True)
    s.moral = ("जादू के दो शब्द: प्लीज़ और शुक्रिया! आप आज किसे बोलोगे?", "جادو کے دو لفظ: پلیز اور شکریہ! آپ آج کسے بولو گے؟")
    s.add([N(*s.moral, who="mama", act="proud")], bg=bg, props=[tp(s, 0.5, size=0.11)], fx=[[0.3, "hearts", 0.5, 0.4]])


def sp_jhappi(s):
    """23 Dec: Mama's balloon / kite flies away and he is sad; Munna doesn't laugh: she gives him a big hug (jhappi) and they
    play together. Friendship: when a friend is sad, a hug and kind words."""
    s.category = "friendship"
    s.title = dict(roman="Pyari Si Jhappi!", hi="प्यारी सी झप्पी!", ur="پیاری سی جھپی!", thumb="DOST UDAAS?")
    bg = s.r.choice(["park", "meadow", "garden"])
    s.add([N("मामा {ka} {T} हवा में ऊपर, ऊपर, और ऊपर उड़ {gaya}!", "ماما {ka} {T} ہوا میں اوپر، اوپر، اور اوپر اڑ {gaya}!", who="mama", act="surprised")],
          bg=bg, props=[tp(s, 0.64, y=[[0, 0.55], [1.0, 0.52], [4.2, 0.06]], size=0.12)], shot="two", trans="none", sfx=[[1.0, "whoosh"]])
    s.add([N("मामा का मुँह उतर गया। वो चुपचाप नीचे देखने लगा।", "ماما کا منہ اتر گیا۔ وہ چپ چاپ نیچے دیکھنے لگا۔", who="mama", act="sad"),
           N("मुन्ना हँसी नहीं। वो दौड़ के आई और बोली, आओ, एक प्यारी सी झप्पी!", "منا ہنسی نہیں۔ وہ دوڑ کے آئی اور بولی، آؤ، ایک پیاری سی جھپی!", who="munna", act="hug")],
          bg=bg, sfx=[[4.2, "twinkle"]], fx=[[4.4, "hearts", 0.5, 0.4]])
    s.add([N("मामा मुस्कुरा दिया! मुन्ना बोली, चलो, अब हम दोनों मिल के खेलेंगे!", "ماما مسکرا دیا! منا بولی، چلو، اب ہم دونوں مل کے کھیلیں گے!", who="mama", act="laugh"),
           N("और दोनों ख़ुशी से नाचने लगे!", "اور دونوں خوشی سے ناچنے لگے!", who="munna", act="dance")],
          bg=bg, shot="two", sfx=[[0.3, "tada"]], fx=[[0.4, "confetti", 0.5, 0.3]], boost=True)
    s.moral = ("दोस्त उदास हो, तो एक प्यारी सी झप्पी दो! आज आप किसे झप्पी दोगे?", "دوست اداس ہو، تو ایک پیاری سی جھپی دو! آج آپ کسے جھپی دو گے؟")
    s.add([N(*s.moral, who="munna", act="hug")], bg=bg, fx=[[0.3, "hearts", 0.5, 0.4]])


def sp_wash(s):
    """23 Dec: Mama is about to eat with dirty hands from the garden; Munna: first wash! Soap, bubbles, count to twenty.
    Learning (good habit and counting)."""
    s.category = "good-habits"
    s.title = dict(roman="Pehle Haath Dho!", hi="पहले हाथ धो!", ur="پہلے ہاتھ دھو!", thumb="RUKO MAMA!")
    s.add([N("मिट्टी में खेल के मामा आया, और झट से {T} हाथ में ले {liya}!", "مٹی میں کھیل کے ماما آیا، اور جھٹ سے {T} ہاتھ میں لے {liya}!", who="mama", act="eat")],
          bg="kitchen", props=[tp(s, 0.4, size=0.08, held_by="mama")], trans="none", sfx=[[0.3, "boing"]])
    s.add([N("मुन्ना बोली, रुको मामा! पहले हाथ धोओ! हाथों पे छोटे छोटे जर्म्स होते हैं!", "منا بولی، رکو ماما! پہلے ہاتھ دھوؤ! ہاتھوں پہ چھوٹے چھوٹے جراثیم ہوتے ہیں!", who="munna", act="surprised")],
          bg="kitchen", props=[tp(s, 0.4, size=0.1)], sfx=[[0.4, "ding"]])
    s.add([N("साबुन लगाओ, झाग बनाओ, और गिनो! एक, दो, तीन... बीस!", "صابن لگاؤ، جھاگ بناؤ، اور گنو! ایک، دو، تین... بیس!", who="mama", act="clap"),
           N("पानी से धोया, और हाथ चमक उठे!", "پانی سے دھویا، اور ہاتھ چمک اٹھے!", who="munna", act="laugh")],
          bg="bathroom", props=[s.P("bubble", x, y=[[0, 0.6], [3.4, 0.2]], size=0.075, start=0.3 + 0.35 * i) for i, x in enumerate((0.3, 0.42, 0.56, 0.7))],
          sfx=[[0.6, "pop"], [1.4, "pop"], [4.3, "splash"], [5.2, "twinkle"]], fx=[[5.3, "sparkles", 0.5, 0.4]], boost=True)
    s.add([N("अब साफ़ हाथों से {T}! मामा बोला, उम्म्म, मज़ेदार!", "اب صاف ہاتھوں سے {T}! ماما بولا، امم، مزے دار!", who="mama", act="eat")],
          bg="kitchen", props=[tp(s, 0.4, size=0.08, held_by="mama")], sfx=[[0.4, "tada"]])
    s.moral = ("खाने से पहले, हाथ धोना मत भूलो! आप बीस तक गिन सकते हो?", "کھانے سے پہلے، ہاتھ دھونا مت بھولو! آپ بیس تک گن سکتے ہو؟")
    s.add([N(*s.moral, who="munna", act="clap")], bg="kitchen", fx=[[0.3, "confetti", 0.5, 0.3]])


def sp_colours(s):
    """25 Dec: a colour game with five balloons (stars, flowers): red, yellow, green, blue, pink, then the colours of their own
    clothes (her pink dress, his blue hoodie). Learning (colours)."""
    s.category = "learning-colours"
    s.title = dict(roman="Rang Birange!", hi="रंग बिरंगे!", ur="رنگ برنگے!", thumb="KAUNSA RANG?")
    bg = s.r.choice(["garden", "park", "meadow", "living"])
    cols = [("red", "लाल", "لال"), ("yellow", "पीला", "پیلا"), ("green", "हरा", "ہرا"), ("blue", "नीला", "نیلا"), ("pink", "गुलाबी", "گلابی")]
    xs = (0.32, 0.41, 0.5, 0.59, 0.68)  # (all five inside the narrow Short picture)
    s.add([N("देखो, कितने सारे रंग! चलो, रंग पहचानें! आप भी साथ बोलो!", "دیکھو، کتنے سارے رنگ! چلو، رنگ پہچانیں! آپ بھی ساتھ بولو!", who="mama", act="jump")],
          bg=bg, trans="none", sfx=[[0.3, "boing"]])
    s.add([N(hi + "!", ur + "!", who=("munna" if i % 2 == 0 else "mama"), act=("wave" if i % 2 == 0 else "clap")) for i, (_, hi, ur) in enumerate(cols)],
          bg=bg, props=[tp(s, x, y=0.5, size=0.085, color=c, start=0.35 + i * 0.95, motion="bounce") for i, (x, (c, _, _)) in enumerate(zip(xs, cols))],
          sfx=[[0.35 + i * 0.95, "ding"] for i in range(5)])
    s.add([N("मुन्ना हँसी, और मेरी ड्रेस? गुलाबी! और मामा की हुडी? नीली!", "منا ہنسی، اور میری ڈریس؟ گلابی! اور ماما کی ہڈی؟ نیلی!", who="munna", act="laugh"),
           N("सारे रंग मिल गए, तो बन गई इंद्रधनुष जैसी दुनिया!", "سارے رنگ مل گئے، تو بن گئی قوس قزح جیسی دنیا!", who="mama", act="dance")],
          bg=bg, shot="two", props=[tp(s, x, y=0.5, size=0.085, color=c, motion="bounce") for x, (c, _, _) in zip(xs, cols)],
          sfx=[[0.3, "twinkle"]], fx=[[3.4, "confetti", 0.5, 0.3]], boost=True)
    s.moral = ("हर रंग प्यारा है! आपका पसंदीदा रंग कौन सा है?", "ہر رنگ پیارا ہے! آپ کا پسندیدہ رنگ کون سا ہے؟")
    s.add([N(*s.moral, who="munna", act="clap")], bg=bg, fx=[[0.3, "hearts", 0.5, 0.4]])


def sp_shadow(s):
    """25 Dec: in the sunny garden Munna feels someone following her: she runs, it runs; she jumps, it jumps! Mama laughs: it is
    her own shadow. They make shadow shapes together. Funny / a little mystery."""
    s.category = "mystery-funny"
    s.title = dict(roman="Kaun Hai Peeche?", hi="कौन है पीछे?", ur="کون ہے پیچھے؟", thumb="KAUN HAI?!")
    bg = s.r.choice(["garden", "park", "meadow"])
    s.add([N("धूप में मुन्ना चल रही थी, कि उसे लगा, कोई उसके पीछे पीछे आ रहा है!", "دھوپ میں منا چل رہی تھی، کہ اسے لگا، کوئی اس کے پیچھے پیچھے آ رہا ہے!", who="munna", act="surprised")],
          bg=bg, trans="none", sfx=[[0.5, "boing"]], cam={"zoom": [1.1, 1.0], "focus": [0.5, 0.6]})
    s.add([N("मुन्ना भागी, वो भी भागा! मुन्ना कूदी, वो भी कूदा!", "منا بھاگی، وہ بھی بھاگا! منا کودی، وہ بھی کودا!", who="munna", act="jump"),
           N("मुन्ना चिल्लाई, मामा! बचाओ! कोई मेरी नक़ल कर रहा है!", "منا چلائی، ماما! بچاؤ! کوئی میری نقل کر رہا ہے!", who="munna", act="shake")],
          bg=bg, sfx=[[0.3, "whoosh"], [1.6, "boing"]])
    s.add([N("मामा हँसते हँसते लोटपोट! वो तो तुम्हारी अपनी परछाई है, मुन्ना!", "ماما ہنستے ہنستے لوٹ پوٹ! وہ تو تمہاری اپنی پرچھائیں ہے، منا!", who="mama", act="laugh"),
           N("फिर दोनों ने परछाई से चिड़िया और खरगोश बनाए!", "پھر دونوں نے پرچھائیں سے چڑیا اور خرگوش بنائے!", who="munna", act="dance")],
          bg=bg, shot="two", sfx=[[0.3, "giggle"], [4.0, "twinkle"]], fx=[[4.2, "sparkles", 0.5, 0.4]], boost=True)
    s.moral = ("धूप में परछाई हमेशा साथ चलती है! आप अपनी परछाई से क्या बनाओगे?", "دھوپ میں پرچھائیں ہمیشہ ساتھ چلتی ہے! آپ اپنی پرچھائیں سے کیا بناؤ گے؟")
    s.add([N(*s.moral, who="mama", act="clap")], bg=bg, fx=[[0.3, "stars", 0.5, 0.4]])


def sp_road(s):
    """26 Dec: Mama's ball rolls towards the street and he runs after it; Munna: stop! A car goes by (vroom). They look left,
    right, left, call Ammi, and cross holding her hand. Learning (road safety: stop, look, and never alone)."""
    s.category = "good-habits"
    s.title = dict(roman="Ruko, Dekho, Chalo!", hi="रुको, देखो, चलो!", ur="رکو، دیکھو، چلو!", thumb="RUKO MAMA!")
    s.add([N("मामा {ka} {T} {ludhakta} {ludhakta} सड़क की तरफ़ {chala} {gaya}! मामा पीछे भागा!", "ماما {ka} {T} {ludhakta} {ludhakta} سڑک کی طرف {chala} {gaya}! ماما پیچھے بھاگا!", who="mama", act="walk")],
          bg="street", props=[tp(s, [[0, 0.42], [3.0, 0.86]], size=0.08, motion="spin")], trans="none", sfx=[[0.3, "boing"]])
    s.add([N("मुन्ना चिल्लाई, रुको मामा! सड़क पे ऐसे नहीं भागते!", "منا چلائی، رکو ماما! سڑک پہ ایسے نہیں بھاگتے!", who="munna", act="surprised"),
           N("तभी, व्रूम! एक गाड़ी तेज़ी से निकल गई!", "تبھی، وروم! ایک گاڑی تیزی سے نکل گئی!", who="mama", act="shake")],
          bg="street", shot="two", props=[s.P("car", [[0, -0.3], [2.7, -0.3], [4.3, 1.3]], size=0.2, color="#FF4D4D")],
          sfx=[[0.4, "shock"], [2.9, "vroom"]])
    s.add([N("मामा ने सिर हिलाया। रुको, फिर देखो: बाएँ, दाएँ, फिर बाएँ!", "ماما نے سر ہلایا۔ رکو، پھر دیکھو: بائیں، دائیں، پھر بائیں!", who="mama", act="nod"),
           N("और सड़क अकेले नहीं, अम्मी का हाथ पकड़ के पार करते हैं!", "اور سڑک اکیلے نہیں، امی کا ہاتھ پکڑ کے پار کرتے ہیں!", who="munna", act="clap")],
          bg="street", shot="two", sfx=[[0.6, "ding"], [1.6, "ding"], [2.6, "ding"]])
    s.add([N("अम्मी आईं, और सबने हाथ पकड़ के आराम से सड़क पार की। {T} भी मिल {gaya}!", "امی آئیں، اور سب نے ہاتھ پکڑ کے آرام سے سڑک پار کی۔ {T} بھی مل {gaya}!", who="mama", act="jump")],
          bg="street", props=[tp(s, 0.6, size=0.08, start=2.2, motion="bounce")], sfx=[[2.3, "tada"]], fx=[[2.4, "stars", 0.5, 0.4]], boost=True)
    s.moral = ("रुको, देखो, फिर चलो, और हमेशा किसी बड़े के साथ! आप सड़क किसके साथ पार करते हो?", "رکو، دیکھو، پھر چلو، اور ہمیشہ کسی بڑے کے ساتھ! آپ سڑک کس کے ساتھ پار کرتے ہو؟")
    s.add([N(*s.moral, who="munna", act="proud")], bg="street", fx=[[0.3, "hearts", 0.5, 0.4]])


def sp_tap(s):
    """27 Dec: Mama brushes his teeth with the tap running and running; Munna: close the tap, water is precious! Tap shut
    while brushing, open only to rinse; every drop saved earns a shiny star. Learning (save water)."""
    s.category = "good-habits"
    s.title = dict(roman="Nalka Band Karo!", hi="नल बंद करो!", ur="نلکا بند کرو!", thumb="PAANI BACHAO!")
    s.add([N("मामा ब्रश कर रहा था, और नल खुला छोड़ दिया! पानी बहता रहा, बहता रहा!", "ماما برش کر رہا تھا، اور نلکا کھلا چھوڑ دیا! پانی بہتا رہا، بہتا رہا!", who="mama", act="nod")],
          bg="bathroom", trans="none", sfx=[[0.3, "splash"], [2.6, "splash"]])
    s.add([N("मुन्ना बोली, रुको मामा! नल बंद करो! पानी बहुत क़ीमती है!", "منا بولی، رکو ماما! نلکا بند کرو! پانی بہت قیمتی ہے!", who="munna", act="surprised")],
          bg="bathroom", sfx=[[0.4, "ding"]])
    s.add([N("मामा ने झट से नल बंद किया। ब्रश करते वक़्त नल बंद, और कुल्ला करते वक़्त खोलो!", "ماما نے جھٹ سے نلکا بند کیا۔ برش کرتے وقت نلکا بند، اور کلی کرتے وقت کھولو!", who="mama", act="nod"),
           N("एक बूँद, दो बूँद, तीन बूँद! हर बूँद बच गई!", "ایک بوند، دو بوند، تین بوند! ہر بوند بچ گئی!", who="munna", act="clap")],
          bg="bathroom", shot="two", props=[s.P("star", 0.5, y=0.45, size=0.08, color="yellow", start=4.5, motion="float")],
          sfx=[[4.4, "twinkle"]], fx=[[4.6, "sparkles", 0.5, 0.35]], boost=True)
    s.moral = ("पानी बचाओ, नल बंद करो! आप पानी कैसे बचाते हो?", "پانی بچاؤ، نلکا بند کرو! آپ پانی کیسے بچاتے ہو؟")
    s.add([N(*s.moral, who="munna", act="proud")], bg="bathroom", fx=[[0.3, "stars", 0.5, 0.4]])


SHORT_PATTERNS = {"lost": (sp_lost, TOYS + ["star"]), "share": (sp_share, TOYS), "count": (sp_count, FOOD + ["star", "flower", "balloon", "ball", "car"]),
                  "broken": (sp_broken, ["car", "train", "boat", "plane", "xylophone", "crown", "truck", "bus"]), "magic": (sp_magic, TOYS + SKY),
                  "stuck": (sp_stuck, ["ball", "kite", "balloon", "yoyo", "crown", "plane"]), "gift": (sp_gift, TOYS + FOOD),
                  "animal": (sp_animal, ["apple", "banana", "carrot", "watermelon", "cake"]),
                  "plant": (sp_plant, ["flower", "carrot", "apple", "watermelon"]), "tidy": (sp_tidy, ["car", "train", "kite", "crown", "boat", "plane"]),
                  "thanks": (sp_thanks, ["gift", "watermelon", "xylophone", "boat", "train", "truck", "cake"]),
                  "healthy": (sp_healthy, ["apple", "banana", "carrot", "watermelon", "orange_fruit"]),
                  "fair": (sp_fair, ["cake", "watermelon", "orange_fruit", "banana"]),
                  "choice": (sp_choice, ["ball", "kite", "yoyo", "car", "crown", "boat", "train"]),
                  "twist": (sp_twist, ["cake", "ice_cream", "apple", "banana", "watermelon"]),
                  "hiccup": (sp_hiccup, ["apple"]), "box": (sp_box, ["gift"]), "kite": (sp_kite, ["kite"]),
                  "guess": (sp_guess, ["ball", "star", "flower"]),
                  "castle": (sp_castle, ["crown"]), "slide": (sp_slide, ["ball"]),
                  "echo": (sp_echo, ["star"]), "hide": (sp_hide, ["ball"]),
                  "brush": (sp_brush, ["star"]), "shapes": (sp_shapes, ["ball"]),
                  "brave": (sp_brave, ["ball"]), "please": (sp_please, ["ball", "car", "crown", "train", "yoyo", "kite"]),
                  "jhappi": (sp_jhappi, ["balloon", "kite"]), "wash": (sp_wash, ["apple", "banana", "orange_fruit"]),
                  "colours": (sp_colours, ["balloon", "star", "flower"]), "shadow": (sp_shadow, ["ball"]),
                  "road": (sp_road, ["ball"]), "tap": (sp_tap, ["star"])}
ANIMAL_SHORTS = {"animal", "hiccup", "box"}  # Shorts whose key carries an animal: gen:<pattern>:<thing>:<animal>
MINI_SHORTS = {"box", "kite", "guess"}  # Dec 14: 40-70 s mini stories / games (the others are 20-35 s micro stories)


# ====================================================================== main stories (2-3 min)
def mp_lost_animal(s):
    """A lost baby animal is taken home (the puppy story, for any animal)."""
    an = s.animal
    a_hi, a_ur, a_ro = ANIMAL_NAMES[an][:3]
    s.category = "animal-adventure"
    s.title = dict(roman=f"Bhoola Hua {a_ro}", hi=f"भूला हुआ {a_hi}", ur=f"بھولا ہوا {a_ur}", thumb=f"{a_ro.upper()} KAHAN?")
    door_c = s.r.choice([("नीला", "نیلا", "blue"), ("पीला", "پیلا", "yellow"), ("हरा", "ہرا", "green")])
    pet = lambda x=0.5: s.P(an, x, size=0.09, baby=True)
    s.cold([N("मुन्ना और मामा ने सुना, कोई रो रहा था!", "منا اور ماما نے سنا، کوئی رو رہا تھا!", who="munna", act="surprised"),
            N("आवाज़ झाड़ी के पीछे से आ रही थी!", "آواز جھاڑی کے پیچھے سے آ رہی تھی!", who="mama", act="surprised")], bg="park")
    s.title_card()
    s.add([N("एक धूप वाले दिन, मुन्ना और मामा पार्क में खेल रहे थे।", "ایک دھوپ والے دن، منا اور ماما پارک میں کھیل رہے تھے۔"),
           N("मामा ने {T} फेंक{aa}...", "ماما نے {T} پھینک{aa}...", who="mama", act="jump"),
           N("और मुन्ना ने झट से पकड़ {liya}!", "اور منا نے جھٹ سے پکڑ {liya}!", who="munna", act="jump")],
          bg="park", props=[tp(s, [[0, 0.65], [1.5, 0.35]], y=[[0, 0.6], [0.8, 0.4], [1.5, 0.6]], size=0.08)])
    s.add([N("तभी मुन्ना ने कुछ सुना। कोई रो रहा था!", "تبھی منا نے کچھ سنا۔ کوئی رو رہا تھا!", who="munna", act="surprised"),
           N("दोनों धीरे धीरे झाड़ी की तरफ़ गए।", "دونوں آہستہ آہستہ جھاڑی کی طرف گئے۔", who="mama", act="walk")], bg="park")
    s.add([N(f"झाड़ी के पीछे, एक छोटा सा {a_hi} बैठा था।", f"جھاڑی کے پیچھے، ایک چھوٹا سا {a_ur} بیٹھا تھا۔"), (an, ANIMALS[an][0]),
           N("बेचारा रो रहा था। मुन्ना भी उदास हो गई।", "بےچارہ رو رہا تھا۔ منا بھی اداس ہو گئی۔", who="munna", act="sad"),
           K("लगता है ये अपना घर भूल गया है।", "لگتا ہے یہ اپنا گھر بھول گیا ہے۔", "sad")],
          bg="park", props=[pet()])
    s.add([M("डरो मत छोटू! हम तुम्हारा घर ढूँढेंगे!", "ڈرو مت چھوٹو! ہم تمہارا گھر ڈھونڈیں گے!", "nod"),
           N("फिर मामा ने उसे थोड़ा पानी पिलाया।", "پھر ماما نے اسے تھوڑا پانی پلایا۔", who="mama", act="nod")], bg="park", props=[pet()])
    s.add([N("उसने पानी पिया, और ख़ुश हो गया!", "اس نے پانی پیا، اور خوش ہو گیا!", who="munna", act="laugh"),
           N("देखो बच्चो, अब वो मुस्कुरा रहा है!", "دیکھو بچو، اب وہ مسکرا رہا ہے!")],
          bg="park", props=[pet()], fx=[[1.5, "hearts", 0.5, 0.5]])
    s.add([N("तभी मामा ने देखा, उसके गले में एक पट्टा था।", "تبھی ماما نے دیکھا، اس کے گلے میں ایک پٹہ تھا۔", who="mama", act="surprised"),
           N(f"उस पे लिखा था: {door_c[0]} दरवाज़ा!", f"اس پہ لکھا تھا: {door_c[1]} دروازہ!"),
           N(f"यानी उसके घर का दरवाज़ा {door_c[0]} है!", f"یعنی اس کے گھر کا دروازہ {door_c[1]} ہے!", who="munna", act="jump")], bg="park", props=[pet()])
    s.add([N("तो तीनों चल पड़े, गली की तरफ़!", "تو تینوں چل پڑے، گلی کی طرف!", who="mama", act="walk")],
          bg="park", props=[s.P(an, [[0, 0.5], [2.5, 1.2]], size=0.09, baby=True)])
    s.interlude("street")
    s.add([N("गली में बहुत सारे दरवाज़े थे।", "گلی میں بہت سارے دروازے تھے۔"),
           N("ये लाल है। नहीं!", "یہ لال ہے۔ نہیں!", who="munna", act="shake"),
           N("ये भूरा है। ये भी नहीं!", "یہ بھورا ہے۔ یہ بھی نہیں!", who="mama", act="shake")],
          bg="street", props=[pet()])
    s.add([N("चलते चलते मामा थक गया, और उदास हो गया।", "چلتے چلتے ماما تھک گیا، اور اداس ہو گیا۔", who="mama", act="sad"),
           M("हार नहीं मानते मामा! एक बार और!", "ہار نہیں مانتے ماما! ایک بار اور!", "nod")],
          bg="street", props=[pet()])
    s.add([N("तभी वो ज़ोर से बोला, और भागने लगा!", "تبھی وہ زور سے بولا، اور بھاگنے لگا!"), (an, ANIMALS[an][0]),
           N("मुन्ना उसके पीछे भागी। रुको छोटू!", "منا اس کے پیچھے بھاگی۔ رکو چھوٹو!", who="munna", act="walk")],
          bg="street", props=[s.P(an, [[0, 0.5], [2.0, 1.2]], size=0.09, baby=True)], sfx=[[0.6, "boing"]])
    s.add([N(f"और वो देखो! {door_c[0]} दरवाज़ा!", f"اور وہ دیکھو! {door_c[1]} دروازہ!", who="mama", act="surprised"),
           N("उसने ख़ुद अपना घर ढूँढ लिया था!", "اس نے خود اپنا گھر ڈھونڈ لیا تھا!", who="munna", act="jump")],
          bg="garden", props=[pet()], fx=[[0.4, "stars", 0.5, 0.4]], sfx=[[0.3, "tada"]])
    s.add([N("घरवाले बहुत ख़ुश हुए, और दोनों को शुक्रिया कहा।", "گھر والے بہت خوش ہوئے، اور دونوں کو شکریہ کہا۔"),
           N("मुन्ना और मामा को भी बहुत ख़ुशी हुई!", "منا اور ماما کو بھی بہت خوشی ہوئی!", who="mama", act="laugh")],
          bg="garden", props=[pet()], fx=[[0.5, "hearts", 0.5, 0.45]], boost=True)
    s.add([N("मुन्ना ने हाथ हिलाया, बाय बाय छोटू!", "منا نے ہاتھ ہلایا، بائے بائے چھوٹو!", who="munna", act="wave"),
           K("अब कभी खोना मत!", "اب کبھی کھونا مت!", "wave")], bg="garden", props=[pet()])
    s.moral = ("जानवरों की मदद करो, और कभी हार मत मानो!", "جانوروں کی مدد کرو، اور کبھی ہار مت مانو!")
    s.ending("munna", "आपके पास कोई पालतू जानवर है? कमेंट में बताओ!", "آپ کے پاس کوئی پالتو جانور ہے؟ کمنٹ میں بتاؤ!")


def mp_treasure(s):
    """A clue hunt through three places; the treasure is the thing of the day, and friendship."""
    V = info(s.thing)
    s.category = "treasure-hunt"
    s.title = dict(roman=f"{V['roman']} Ka Khazana", hi=f"{V['hi']} का ख़ज़ाना", ur=f"{V['ur']} کا خزانہ", thumb="KHAZANA!")
    route = s.r.sample([("सोफ़े के नीचे", "صوفے کے نیچے", "living"), ("तकिए के नीचे", "تکیے کے نیچے", "bedroom"), ("फ़्रिज के पीछे", "فریج کے پیچھے", "kitchen"),
                        ("पेड़ के पास", "پیڑ کے پاس", "garden"), ("बेंच के नीचे", "بینچ کے نیچے", "park")], 3)
    clue = lambda n: s.P("block", 0.5, size=0.09, color="yellow", label=str(n), motion="bounce")
    s.cold([N("मुन्ना और मामा को मिला, एक बड़ा सा तोहफ़ा!", "منا اور ماما کو ملا، ایک بڑا سا تحفہ!", who="munna", act="surprised"),
            N("पर ये आया कहाँ से?", "پر یہ آیا کہاں سے؟", who="mama", act="surprised")],
           bg="park", props=[s.P("gift", 0.5, size=0.14, color="red", motion="bounce")])
    s.title_card()
    s.add([N(f"सुबह सुबह, मुन्ना को {route[0][0]} एक पीला डिब्बा मिला।", f"صبح صبح، منا کو {route[0][1]} ایک پیلا ڈبہ ملا۔", who="munna", act="surprised"),
           N("उस पे लिखा था, नंबर एक!", "اس پہ لکھا تھا، نمبر ایک!"),
           N("और अंदर थी एक चिट्ठी। अगला डिब्बा ढूँढो!", "اور اندر تھی ایک چٹھی۔ اگلا ڈبہ ڈھونڈو!", who="mama", act="nod")],
          bg=route[0][2], props=[clue(1)])
    s.add([M("ये ख़ज़ाने का नक़्शा है क्या?", "یہ خزانے کا نقشہ ہے کیا؟", "laugh"),
           N("मामा नाचने लगा। अब वो असली जासूस थे!", "ماما ناچنے لگا۔ اب وہ اصلی جاسوس تھے!", who="mama", act="dance")], bg=route[0][2])
    s.add([N("अगले डिब्बे तक कितने क़दम? चलो, साथ गिनें!", "اگلے ڈبے تک کتنے قدم؟ چلو، ساتھ گنیں!"),
           N("एक, दो, तीन, चार, पाँच!", "ایک، دو، تین، چار، پانچ!", who="munna", act="walk")],
          bg=route[1][2], text=[{"value": "5", "start": 2.5, "end": 9, "color": "#FF4D8B", "y": 0.2, "size": 0.12}])
    s.add([N(f"और {route[1][0]}, मिला डिब्बा नंबर दो!", f"اور {route[1][1]}، ملا ڈبہ نمبر دو!", who="mama", act="jump"),
           N("एक डिब्बा, दो डिब्बे! अब तीसरा कहाँ होगा?", "ایک ڈبہ، دو ڈبے! اب تیسرا کہاں ہوگا؟", who="munna", act="clap")],
          bg=route[1][2], props=[clue(2)], sfx=[[0.3, "ding"]])
    s.interlude(route[1][2])
    s.add([N("चलते चलते मुन्ना थक गई।", "چلتے چلتے منا تھک گئی۔", who="munna", act="sad"),
           K("बस थोड़ा सा और! हम साथ हैं ना!", "بس تھوڑا سا اور! ہم ساتھ ہیں نا!", "nod")], bg=route[1][2])
    s.interlude(route[2][2])
    s.add([N(f"और फिर, {route[2][0]}...", f"اور پھر، {route[2][1]}..."),
           N("वो रहा, डिब्बा नंबर तीन!", "وہ رہا، ڈبہ نمبر تین!", who="munna", act="surprised"),
           N("इसमें लिखा था: पार्क में, बड़े तोहफ़े के अंदर!", "اس میں لکھا تھا: پارک میں، بڑے تحفے کے اندر!", who="mama", act="jump")],
          bg=route[2][2], props=[clue(3)])
    s.interlude("park")
    s.add([N("पार्क में, उन्हें वही बड़ा तोहफ़ा मिला।", "پارک میں، انہیں وہی بڑا تحفہ ملا۔"),
           N("मुन्ना बोली, तुम खोलो मामा!", "منا بولی، تم کھولو ماما!", who="munna", act="clap"),
           K("नहीं, साथ में खोलते हैं!", "نہیں، ساتھ میں کھولتے ہیں!", "nod")],
          bg="park", props=[s.P("gift", 0.5, size=0.14, color="red", end=3.0)], fx=[[3.0, "confetti", 0.5, 0.3]], sfx=[[2.9, "tada"]])
    s.add([N("अंदर {tha} एक {pyara} {T}!", "اندر {tha} ایک {pyara} {T}!", who="munna", act="surprised"),
           N("और एक चिट्ठी: सबसे बड़ा ख़ज़ाना, सच्चा दोस्त!", "اور ایک چٹھی: سب سے بڑا خزانہ، سچا دوست!", who="mama", act="laugh")],
          bg="park", props=[tp(s, 0.5, y=0.45, size=0.12, motion="float")], fx=[[0.6, "hearts", 0.5, 0.4]], boost=True)
    s.moral = ("सच्चा दोस्त सबसे बड़ा ख़ज़ाना होता है!", "سچا دوست سب سے بڑا خزانہ ہوتا ہے!")
    s.ending("munna", "आपका सबसे अच्छा दोस्त कौन है? कमेंट में बताओ!", "آپ کا سب سے اچھا دوست کون ہے؟ کمنٹ میں بتاؤ!")


def mp_wishes(s):
    """A magic thing grants three wishes; each goes funny; the last wish is a kind one."""
    V = info(s.thing)
    s.category = "magic-adventure"
    s.title = dict(roman=f"Jadui {V['roman']} Ki Teen Khwahishein", hi=f"जादुई {V['hi']} की तीन ख़्वाहिशें", ur=f"جادوئی {V['ur']} کی تین خواہشیں", thumb="3 WISHES!")
    bg = s.r.choice(OUT)
    glow = lambda: tp(s, 0.5, y=0.5, size=0.12, motion="float")
    s.cold([N("मुन्ना और मामा हवा में उड़ रहे थे!", "منا اور ماما ہوا میں اڑ رہے تھے!", who="mama", act="surprised"),
            N("ये सब {T} का जादू था!", "یہ سب {T} کا جادو تھا!", who="munna", act="laugh")], bg="meadow", props=[glow()])
    s.title_card()
    s.add([N("एक दिन, मुन्ना को घास में एक चमकत{aa} {hua} {T} {mila}।", "ایک دن، منا کو گھاس میں ایک چمکت{aa} {hua} {T} {mila}۔", who="munna", act="surprised")],
          bg=bg, props=[glow()], fx=[[0.5, "sparkles", 0.5, 0.45]], sfx=[[0.5, "twinkle"]])
    s.add([N("तभी {T} बोल{aa}: तुम्हारी तीन ख़्वाहिशें पूरी होंगी!", "تبھی {T} بول{aa}: تمہاری تین خواہشیں پوری ہوں گی!"),
           N("मामा ख़ुशी से उछल पड़ा! तीन ख़्वाहिशें!", "ماما خوشی سے اچھل پڑا! تین خواہشیں!", who="mama", act="jump")],
          bg=bg, props=[glow()], fx=[[0.3, "stars", 0.5, 0.4]])
    s.add([K("पहली ख़्वाहिश: हम आसमान में उड़ें!", "پہلی خواہش: ہم آسمان میں اڑیں!", "jump"), N("और दोनों हवा में उड़ने लगे!", "اور دونوں ہوا میں اڑنے لگے!")],
          bg="meadow", props=[glow()], sfx=[[1.0, "whoosh"]], acts={"munna": [[1.5, "float"]], "mama": [[1.5, "float"]]})
    s.add([N("पर अब नीचे कैसे उतरें? ये तो सोचा ही नहीं!", "پر اب نیچے کیسے اتریں؟ یہ تو سوچا ہی نہیں!", who="munna", act="surprised"),
           N("मामा हँस पड़ा!", "ماما ہنس پڑا!", who="mama", act="laugh")], bg="meadow")
    s.add([N("तो मुन्ना ने दूसरी ख़्वाहिश माँगी: आराम से नीचे!", "تو منا نے دوسری خواہش مانگی: آرام سے نیچے!", who="munna", act="nod"),
           N("और धप्प! दोनों घास पे!", "اور دھپ! دونوں گھاس پہ!")],
          bg=bg, sfx=[[2.0, "boing"]], fx=[[2.0, "stars", 0.5, 0.6]])
    s.interlude(bg)
    s.add([N("दोनों ख़ूब हँसे! अब बची बस आख़िरी ख़्वाहिश।", "دونوں خوب ہنسے! اب بچی بس آخری خواہش۔", who="mama", act="laugh"),
           N("आप होते, तो क्या माँगते?", "آپ ہوتے، تو کیا مانگتے؟", who="munna", act="nod")], bg=bg)
    s.interlude(bg)
    s.add([N("मामा बोला, मुझे बड़ा सा केक!", "ماما بولا، مجھے بڑا سا کیک!", who="mama", act="jump"),
           M("नहीं मामा! किसी और के लिए माँगते हैं!", "نہیں ماما! کسی اور کے لیے مانگتے ہیں!", "shake")], bg=bg)
    s.add([N("मुन्ना ने माँगा: पार्क में फूल खिलें, सबके लिए!", "منا نے مانگا: پارک میں پھول کھلیں، سب کے لیے!", who="munna", act="nod"),
           N("और पूरा पार्क फूलों से खिल उठा!", "اور پورا پارک پھولوں سے کھل اٹھا!")], bg="park",
          props=[s.P("flower", x, size=0.06, color=c, start=1.5 + i * 0.2) for i, (x, c) in enumerate(((0.2, "pink"), (0.35, "yellow"), (0.65, "purple"), (0.8, "red")))],
          fx=[[1.6, "sparkles", 0.5, 0.5]], sfx=[[1.5, "tada"]], boost=True)
    s.add([N("मामा ने ताली बजाई। मुन्ना की ख़्वाहिश सबसे अच्छी थी!", "ماما نے تالی بجائی۔ منا کی خواہش سب سے اچھی تھی!", who="mama", act="clap")], bg="park")
    s.interlude("park")
    s.moral = ("जो ख़ुशी सबके साथ बाँटो, वो सबसे बड़ी ख़ुशी!", "جو خوشی سب کے ساتھ بانٹو، وہ سب سے بڑی خوشی!")
    s.ending("mama", "आप तीन ख़्वाहिशों में क्या माँगते? कमेंट में बताओ!", "آپ تین خواہشوں میں کیا مانگتے؟ کمنٹ میں بتائیں!")


def mp_race(s):
    """A race to the thing: Munna falls, Mama stops to help; they finish together."""
    V = info(s.thing)
    s.category = "friendship-race"
    s.title = dict(roman=f"Bari Daud: {V['roman']} Tak", hi=f"बड़ी दौड़: {V['hi']} तक", ur=f"بڑی دوڑ: {V['ur']} تک", thumb="RACE!")
    goal = lambda: tp(s, 0.85, size=0.11, motion="bounce")
    s.cold([N("मामा जीतने वाला था, पर वो रुक गया! क्यों?", "ماما جیتنے والا تھا، پر وہ رک گیا! کیوں؟", who="mama", act="surprised")], bg="park")
    s.title_card()
    s.add([N("एक दिन पार्क में, मुन्ना बोली, चलो रेस लगाएँ!", "ایک دن پارک میں، منا بولی، چلو ریس لگائیں!", who="munna", act="jump"),
           N("जो पहले {T} तक पहुँचेगा, वो जीतेगा!", "جو پہلے {T} تک پہنچے گا، وہ جیتے گا!"),
           K("पक्का! मैं सबसे तेज़ हूँ!", "پکا! میں سب سے تیز ہوں!", "laugh")],
          bg="park", props=[goal()])
    s.interlude("park")
    s.add([N("पर पहले, वार्म अप! हाथ ऊपर, हाथ नीचे!", "پر پہلے، وارم اپ! ہاتھ اوپر، ہاتھ نیچے!", who="munna", act="jump"),
           N("एक, दो! एक, दो! आप भी करो!", "ایک، دو! ایک، دو! آپ بھی کرو!", who="mama", act="jump")], bg="park", props=[goal()])
    s.interlude("park")
    s.add([N("तैयार? एक, दो, तीन, भागो!", "تیار؟ ایک، دو، تین، بھاگو!")], bg="park", props=[goal()], pos=[[[0, 0.10], [3, 0.46]], [[0, 0.26], [3, 0.63]]],
          acts={"munna": [[0, "walk"]], "mama": [[0, "walk"]]}, sfx=[[1.6, "whoosh"]])
    s.add([N("धप्प! मुन्ना गिर गई! उसके घुटने में चोट लगी।", "دھپ! منا گر گئی! اس کے گھٹنے میں چوٹ لگی۔", who="munna", act="sad")],
          bg="park", props=[goal()], sfx=[[0.3, "drop"]])
    s.add([N("मामा रुका, और भाग के वापस आया।", "ماما رکا، اور بھاگ کے واپس آیا۔", who="mama", act="surprised"),
           M("तुम जाओ, तुम जीत जाओगे!", "تم جاؤ، تم جیت جاؤ گے!", "sad"),
           K("नहीं! दोस्त को छोड़ के जीतना, कोई जीत नहीं!", "نہیں! دوست کو چھوڑ کے جیتنا، کوئی جیت نہیں!", "shake")], bg="park", props=[goal()])
    s.add([N("मामा ने उसका हाथ पकड़ा। दोनों धीरे धीरे चले।", "ماما نے اس کا ہاتھ پکڑا۔ دونوں آہستہ آہستہ چلے۔", who="mama", act="nod"),
           N("मुन्ना मुस्कुराई, थैंक यू मामा!", "منا مسکرائی، تھینک یو ماما!", who="munna", act="laugh")],
          bg="park", props=[goal()], pos=[[[0, 0.42], [4, 0.66]], [[0, 0.59], [4, 0.83]]], acts={"munna": [[0, "walk"]], "mama": [[0, "walk"]]})
    s.add([N("और दोनों एक साथ {T} तक पहुँचे!", "اور دونوں ایک ساتھ {T} تک پہنچے!"),
           N("दोनों जीत गए! याय!", "دونوں جیت گئے! یے!", who="munna", act="jump")],
          bg="park", props=[goal()], fx=[[0.6, "confetti", 0.6, 0.3]], sfx=[[0.5, "tada"]], boost=True)
    s.add([N("मुन्ना बोली, तुम सबसे अच्छे दोस्त हो!", "منا بولی، تم سب سے اچھے دوست ہو!", who="munna", act="nod"),
           N("मामा हँसा, और तुम सबसे बहादुर!", "ماما ہنسا، اور تم سب سے بہادر!", who="mama", act="laugh")], bg="park")
    s.interlude("park")
    s.interlude("park")
    s.moral = ("जीत से ज़्यादा ज़रूरी है दोस्त का साथ!", "جیت سے زیادہ ضروری ہے دوست کا ساتھ!")
    s.ending("mama", "आप अपने दोस्त की मदद कब करते हो? कमेंट में बताओ!", "آپ اپنے دوست کی مدد کب کرتے ہو؟ کمنٹ میں بتاؤ!")


def mp_seaside(s):
    """A day by the sea: the thing floats away on a wave; nobody runs after it into the water; the next waves bring it back."""
    V = info(s.thing)
    s.category = "seaside-adventure"
    s.title = dict(roman=f"Samandar Aur {V['roman']}", hi=f"समंदर और {V['hi']}", ur=f"سمندر اور {V['ur']}", thumb="SAMANDAR!")
    here = lambda x=0.5, **k: tp(s, x, size=0.11, **k)
    castle = lambda x=0.5, **k: s.P("sandcastle", x, size=0.16, color="pink", **k)
    s.cold([N("समंदर की लहर ले गई, मुन्ना {ka} {T}!", "سمندر کی لہر لے گئی، منا {ka} {T}!", who="munna", act="surprised"),
            N("क्या वो वापस {milega}?", "کیا وہ واپس {milega}؟", who="mama", act="surprised")], bg="beach", props=[here(0.5, y=0.6, motion="float")])
    s.title_card()
    s.add([N("एक सुहानी सुबह, मुन्ना और मामा समंदर किनारे पहुँचे।", "ایک سہانی صبح، منا اور ماما سمندر کنارے پہنچے۔", who="munna", act="jump"),
           N("नीला पानी, गरम रेत, और ठंडी ठंडी हवा!", "نیلا پانی، گرم ریت، اور ٹھنڈی ٹھنڈی ہوا!", who="mama", act="dance")], bg="beach", props=[here(0.5, motion="bounce")])
    s.add([N("मामा बोला, याद है ना? पानी के पास अकेले नहीं जाते!", "ماما بولا، یاد ہے نا؟ پانی کے پاس اکیلے نہیں جاتے!", who="mama", act="nod"),
           N("मुन्ना बोली, हाँ! हमेशा बड़ों के साथ!", "منا بولی، ہاں! ہمیشہ بڑوں کے ساتھ!", who="munna", act="nod"),
           N("अम्मी अब्बू पास ही छतरी के नीचे बैठे थे।", "امی ابو پاس ہی چھتری کے نیچے بیٹھے تھے۔")], bg="beach")
    s.add([N("चलो, रेत का महल बनाते हैं! एक बाल्टी, दो बाल्टी, तीन बाल्टी!", "چلو، ریت کا محل بناتے ہیں! ایک بالٹی، دو بالٹی، تین بالٹی!", who="munna", act="clap"),
           N("और बन गया, सबसे प्यारा महल!", "اور بن گیا، سب سے پیارا محل!", who="mama", act="jump")],
          bg="beach", shot="two", props=[castle(start=3.2)], sfx=[[3.2, "tada"]], fx=[[3.3, "stars", 0.5, 0.5]])
    s.interlude("beach")
    s.add([N("तभी एक बड़ी लहर आई... शशश!", "تبھی ایک بڑی لہر آئی... ششش!", who="mama", act="surprised"),
           N("और {T} पानी में बह {gaya}!", "اور {T} پانی میں بہہ {gaya}!", who="munna", act="sad")],
          bg="beach", props=[here([[0, 0.5], [2, 0.55], [5, 0.9]]), castle(0.3)], sfx=[[0.8, "whoosh"], [1.6, "splash"]])
    s.add([N("मुन्ना दौड़ने लगी, पर मामा ने उसका हाथ पकड़ लिया।", "منا دوڑنے لگی، پر ماما نے اس کا ہاتھ پکڑ لیا۔", who="mama", act="shake"),
           K("रुको! चीज़ फिर मिल जाएगी, पर तुम सबसे क़ीमती हो!", "رکو! چیز پھر مل جائے گی، پر تم سب سے قیمتی ہو!", "nod")], bg="beach", boost=True)
    s.add([N("मुन्ना रुक गई। आँखों में आँसू थे, पर बात सही थी।", "منا رک گئی۔ آنکھوں میں آنسو تھے، پر بات صحیح تھی۔", who="munna", act="sad"),
           N("मामा ने उसे गले लगाया।", "ماما نے اسے گلے لگایا۔", who="mama", act="hug")], bg="beach", fx=[[2.4, "hearts", 0.5, 0.4]])
    s.interlude("beach")
    s.add([N("फिर दोनों बैठ के लहरें गिनने लगे। आप भी गिनो!", "پھر دونوں بیٹھ کے لہریں گننے لگے۔ آپ بھی گنو!", who="mama", act="sit"),
           N("एक लहर, दो लहर, तीन लहर, चार लहर...", "ایک لہر، دو لہر، تین لہر، چار لہر...", who="munna", act="sit")], bg="beach")
    s.add([N("और पाँचवीं लहर के साथ... वो देखो!", "اور پانچویں لہر کے ساتھ... وہ دیکھو!", who="munna", act="surprised"),
           N("{T} वापस आ {gaya}! बिल्कुल उनके पास!", "{T} واپس آ {gaya}! بالکل ان کے پاس!", who="mama", act="jump")],
          bg="beach", props=[here([[0, 0.9], [3.5, 0.5]])], sfx=[[0.6, "splash"], [3.2, "tada"]], fx=[[3.4, "confetti", 0.5, 0.3]], boost=True)
    s.add([N("मुन्ना बोली, अच्छा हुआ मैं पानी में नहीं भागी! शुक्रिया मामा!", "منا بولی، اچھا ہوا میں پانی میں نہیں بھاگی! شکریہ ماما!", who="munna", act="laugh"),
           N("मामा बोला, दोस्त इसी लिए तो होते हैं!", "ماما بولا، دوست اسی لیے تو ہوتے ہیں!", who="mama", act="laugh")], bg="beach", props=[here(0.5), castle(0.72)])
    s.interlude("beach")
    s.moral = ("पानी के पास हमेशा बड़ों के साथ जाओ! आप सबसे क़ीमती हो!", "پانی کے پاس ہمیشہ بڑوں کے ساتھ جاؤ! آپ سب سے قیمتی ہو!")
    s.ending("munna", "आपको समंदर में क्या सबसे अच्छा लगता है? कमेंट में बताओ!", "آپ کو سمندر میں کیا سب سے اچھا لگتا ہے؟ کمنٹ میں بتاؤ!")


def mp_birthday(s):
    """24 Dec 2026: Mama's birthday. Munna seems to have forgotten, but she is secretly making him a gift with her own hands;
    count the colours and the nine candles; a surprise party; a gift made with love is the most precious one."""
    s.category = "birthday-surprise"
    s.title = dict(roman="Mama Ki Salgirah", hi="मामा का जन्मदिन", ur="ماما کی سالگرہ", thumb="SURPRISE!")
    gift = lambda x=0.5, **k: tp(s, x, size=0.11, **k)
    cake = lambda x=0.5, **k: s.P("cake", x, size=0.13, color="pink", **k)
    balloons = lambda: [s.P("balloon", x, y=0.3, size=0.07, color=c, motion="float") for x, c in ((0.12, "red"), (0.88, "yellow"))]
    # (the party room has its own cake on the table: no second cake on the floor there)
    s.cold([N("आज मामा का जन्मदिन था, पर क्या सब भूल गए थे?", "آج ماما کی سالگرہ تھی، پر کیا سب بھول گئے تھے؟", who="mama", act="sad"),
            N("या फिर... कोई सरप्राइज़ था!", "یا پھر... کوئی سرپرائز تھا!", who="munna", act="laugh")], bg="party", props=balloons())
    s.title_card()
    s.add([N("आज मामा का जन्मदिन था! वो सुबह से बहुत ख़ुश था।", "آج ماما کی سالگرہ تھی! وہ صبح سے بہت خوش تھا۔", who="mama", act="jump"),
           K("मुन्ना! पता है आज क्या है?", "منا! پتا ہے آج کیا ہے؟", "laugh"),
           M("आज? पता नहीं! मैं अभी बिज़ी हूँ!", "آج؟ پتا نہیں! میں ابھی بزی ہوں!", "shake")], bg="garden")
    s.add([N("और मुन्ना भाग गई। मामा उदास हो गया।", "اور منا بھاگ گئی۔ ماما اداس ہو گیا۔", who="mama", act="sad"),
           K("क्या मुन्ना मेरा जन्मदिन भूल गई?", "کیا منا میری سالگرہ بھول گئی؟", "sad")], bg="garden", who=["mama"])
    s.add([N("पर मुन्ना कुछ नहीं भूली थी! वो छुप के एक तोहफ़ा बना रही थी।", "پر منا کچھ نہیں بھولی تھی! وہ چھپ کے ایک تحفہ بنا رہی تھی۔", who="munna", act="laugh"),
           M("एक {pyara} {T}, अपने हाथों से!", "ایک {pyara} {T}، اپنے ہاتھوں سے!", "clap")], bg="bedroom", who=["munna"], props=[gift(0.62, y=0.6, start=1.5)])
    s.add([N("लाल रंग, पीला रंग, और नीला रंग! आप भी बोलो!", "لال رنگ، پیلا رنگ، اور نیلا رنگ! آپ بھی بولو!", who="munna", act="nod"),
           N("और बन {gaya}, सबसे {pyara} {T}!", "اور بن {gaya}، سب سے {pyara} {T}!", who="munna", act="jump")],
          bg="bedroom", who=["munna"], props=[gift(0.62, y=0.5, motion="float")], fx=[[3.0, "sparkles", 0.6, 0.45]], sfx=[[2.9, "tada"]])
    s.add([N("फिर मुन्ना ने अम्मी के साथ मिल के एक केक सजाया।", "پھر منا نے امی کے ساتھ مل کے ایک کیک سجایا۔", who="munna", act="clap"),
           N("मामा नौ साल का हो रहा था। चलो, मोमबत्तियाँ गिनें!", "ماما نو سال کا ہو رہا تھا۔ چلو، موم بتیاں گنیں!"),
           N("एक, दो, तीन, चार, पाँच, छह, सात, आठ, नौ!", "ایک، دو، تین، چار، پانچ، چھ، سات، آٹھ، نو!", who="munna", act="nod")],
          bg="kitchen", who=["munna"], props=[cake(0.62)], text=[{"value": "9", "start": 5.0, "end": 30, "color": "#FF4D8B", "y": 0.2, "size": 0.13}])
    s.add([N("उधर मामा अकेला बैठा था। तभी मुन्ना आई।", "ادھر ماما اکیلا بیٹھا تھا۔ تبھی منا آئی۔", who="mama", act="sit"),
           M("मामा, मेरे साथ चलो! जल्दी जल्दी!", "ماما، میرے ساتھ چلو! جلدی جلدی!", "jump")], bg="garden")
    s.add([N("दरवाज़ा खुला, और... सरप्राइज़!", "دروازہ کھلا، اور... سرپرائز!", who="munna", act="jump"),
           N("हैप्पी बर्थडे मामा!", "ہیپی برتھ ڈے ماما!", who="munna", act="clap")],
          bg="party", props=balloons(), fx=[[1.2, "confetti", 0.5, 0.3]], sfx=[[1.1, "tada"]], boost=True)
    s.add([N("मामा की आँखें चमक उठीं! तो तुम भूली नहीं थी?", "ماما کی آنکھیں چمک اٹھیں! تو تم بھولی نہیں تھیں؟", who="mama", act="surprised"),
           M("कभी नहीं! और ये रहा तुम्हारा तोहफ़ा!", "کبھی نہیں! اور یہ رہا تمہارا تحفہ!", "laugh")], bg="party", props=[gift(0.5, y=0.5, start=2.0, motion="bounce")])
    s.add([K("ये तुमने ख़ुद बनाया? ये सबसे अच्छा तोहफ़ा है!", "یہ تم نے خود بنایا؟ یہ سب سے اچھا تحفہ ہے!", "laugh"),
           N("मामा ने मुन्ना को गले लगाया।", "ماما نے منا کو گلے لگایا۔", who="mama", act="hug")], bg="party", fx=[[2.6, "hearts", 0.5, 0.4]])
    s.add([N("फिर फूँक! सारी मोमबत्तियाँ बुझ गईं!", "پھر پھونک! ساری موم بتیاں بجھ گئیں!", who="mama", act="jump"),
           N("और केक का पहला टुकड़ा, मामा ने मुन्ना को दिया!", "اور کیک کا پہلا ٹکڑا، ماما نے منا کو دیا!", who="mama", act="nod")],
          bg="party", sfx=[[0.4, "whoosh"]], fx=[[0.8, "stars", 0.5, 0.4]])
    s.interlude("party")
    s.moral = ("प्यार से बना तोहफ़ा, सबसे क़ीमती होता है!", "پیار سے بنا تحفہ، سب سے قیمتی ہوتا ہے!")
    s.ending("mama", "आपका जन्मदिन कब आता है? कमेंट में बताओ!", "آپ کی سالگرہ کب آتی ہے؟ کمنٹ میں بتاؤ!")


def mp_rainy(s):
    """24 Dec 2026: rain spoils the game outside; Mama folds paper boats (count the folds), Munna's comes out crooked but
    floats too; the rain slows, the boats sail in a puddle, a rainbow; any weather can be fun with a little idea."""
    s.category = "rainy-day"
    s.title = dict(roman="Kaghaz Ki Kashti", hi="काग़ज़ की नाव", ur="کاغذ کی کشتی", thumb="BARISH!")
    boat = lambda x, c="yellow", **k: s.P("boat", x, size=0.07, color=c, **k)
    s.cold([N("बारिश के पानी में तैर रही थीं, दो नावें!", "بارش کے پانی میں تیر رہی تھیں، دو کشتیاں!", who="munna", act="jump"),
            N("पर ये नावें आईं कहाँ से?", "پر یہ کشتیاں آئیں کہاں سے؟", who="mama", act="surprised")],
           bg="rain", props=[boat([[0, 0.40], [6, 0.46]]), boat([[0, 0.55], [6, 0.62]], "red")])
    s.title_card()
    s.add([N("मुन्ना और मामा बाहर खेलने वाले थे।", "منا اور ماما باہر کھیلنے والے تھے۔", who="munna", act="jump"),
           N("तभी, टप टप टप! बारिश शुरू हो गई!", "تبھی، ٹپ ٹپ ٹپ! بارش شروع ہو گئی!", who="mama", act="surprised")], bg="rain", sfx=[[2.2, "splash"]])
    s.add([N("दोनों अंदर भागे। अब क्या करें?", "دونوں اندر بھاگے۔ اب کیا کریں؟", who="mama", act="sad"),
           M("उफ़्फ़! बारिश ने सारा खेल ख़राब कर दिया!", "اف! بارش نے سارا کھیل خراب کر دیا!", "sad")], bg="living")
    s.add([K("रुको! मेरे पास एक आइडिया है!", "رکو! میرے پاس ایک آئیڈیا ہے!", "jump"),
           N("मामा एक काग़ज़ ले आया।", "ماما ایک کاغذ لے آیا۔", who="mama", act="nod")], bg="living", fx=[[0.5, "stars", 0.5, 0.4]])
    s.add([N("एक बार मोड़ो, दो बार मोड़ो, तीन बार मोड़ो! आप भी गिनो!", "ایک بار موڑو، دو بار موڑو، تین بار موڑو! آپ بھی گنو!", who="mama", act="nod"),
           N("और बन गई, एक काग़ज़ की नाव!", "اور بن گئی، ایک کاغذ کی کشتی!", who="munna", act="clap")],
          bg="living", props=[boat(0.6, start=4.0, motion="bounce")], sfx=[[4.0, "tada"]], fx=[[4.1, "sparkles", 0.6, 0.5]])
    s.add([M("मैं भी बनाऊँगी! पर मेरी नाव टेढ़ी बन गई!", "میں بھی بناؤں گی! پر میری کشتی ٹیڑھی بن گئی!", "laugh"),
           K("कोई बात नहीं! टेढ़ी नाव भी तैरती है!", "کوئی بات نہیں! ٹیڑھی کشتی بھی تیرتی ہے!", "laugh")], bg="living", props=[boat(0.4, "red"), boat(0.6)])
    s.interlude("living")
    s.add([N("दोनों ने खिड़की से देखा। बारिश धीमी हो रही थी।", "دونوں نے کھڑکی سے دیکھا۔ بارش ہلکی ہو رہی تھی۔", who="munna", act="nod"),
           N("और बाहर, पानी का एक छोटा सा तालाब बन गया था!", "اور باہر، پانی کا ایک چھوٹا سا تالاب بن گیا تھا!", who="mama", act="surprised")], bg="living")
    s.add([N("दोनों ने अपनी नावें पानी में छोड़ीं। चलो नाव, चलो!", "دونوں نے اپنی کشتیاں پانی میں چھوڑیں۔ چلو کشتی، چلو!", who="munna", act="clap"),
           N("देखो! दोनों नावें तैर रही हैं!", "دیکھو! دونوں کشتیاں تیر رہی ہیں!", who="mama", act="jump")],
          bg="rain", props=[boat([[0, 0.40], [7, 0.47]], "red"), boat([[0, 0.55], [7, 0.63]])], sfx=[[0.5, "splash"]])
    s.add([N("तभी आसमान में निकला, सतरंगी इंद्रधनुष!", "تبھی آسمان میں نکلی، سترنگی قوس قزح!", who="munna", act="surprised"),
           N("लाल, पीला, हरा, नीला! आप कितने रंग गिन सकते हो?", "لال، پیلا، ہرا، نیلا! آپ کتنے رنگ گن سکتے ہو؟", who="mama", act="nod")],
          bg="rain", fx=[[0.6, "sparkles", 0.5, 0.3]], sfx=[[0.5, "twinkle"]])
    s.add([M("बारिश ने खेल ख़राब नहीं किया, नया खेल दे दिया!", "بارش نے کھیل خراب نہیں کیا، نیا کھیل دے دیا!", "laugh"),
           N("दोनों ख़ूब हँसे, और ख़ूब खेले!", "دونوں خوب ہنسے، اور خوب کھیلے!", who="mama", act="dance")],
          bg="rain", props=[boat(0.45, "red"), boat(0.6)], fx=[[0.5, "hearts", 0.5, 0.4]], boost=True)
    s.interlude("rain")
    s.moral = ("हर मौसम में मज़ा है, बस थोड़ा सा सोचो!", "ہر موسم میں مزہ ہے، بس تھوڑا سا سوچو!")
    s.ending("munna", "आपको बारिश में क्या करना अच्छा लगता है? कमेंट में बताओ!", "آپ کو بارش میں کیا کرنا اچھا لگتا ہے؟ کمنٹ میں بتاؤ!")


def mp_picnic(s):
    """27 Dec 2026: a picnic in the meadow. Count the fruit at home, play ball, and a hungry little goat eats from the basket;
    Mama is cross, Munna says it is hungry: one for him, one for us; the peels go in the bin. Share, and keep the park clean."""
    s.category = "picnic"
    s.title = dict(roman="Picnic Ki Tokri", hi="पिकनिक की टोकरी", ur="پکنک کی ٹوکری", thumb="PICNIC!")
    fruit = lambda x, y=None, **k: tp(s, x, y, size=0.07, **k)
    goat = lambda x=0.72, **k: s.P("goat", x, size=0.09, baby=True, **k)
    ball = s.r.choice(["red", "yellow", "blue"])
    s.cold([N("पिकनिक की टोकरी आधी ख़ाली थी!", "پکنک کی ٹوکری آدھی خالی تھی!", who="mama", act="surprised"),
            N("तो सारे {T} कौन खा गया?", "تو سارے {T} کون کھا گیا؟", who="munna", act="surprised")], bg="meadow", props=[fruit(0.5)])
    s.title_card()
    s.add([N("आज इतवार था, और धूप भी बहुत प्यारी थी।", "آج اتوار تھا، اور دھوپ بھی بہت پیاری تھی۔", who="munna", act="jump"),
           M("मामा! चलो आज पिकनिक पे चलें!", "ماما! چلو آج پکنک پہ چلیں!", "clap"),
           K("हाँ! बहुत मज़ा आएगा!", "ہاں! بہت مزہ آئے گا!", "jump")], bg="garden")
    s.add([N("अम्मी ने टोकरी के लिए {T} दिए। चलो, गिनें!", "امی نے ٹوکری کے لیے {T} دیے۔ چلو، گنیں!", who="munna", act="nod"),
           N("एक, दो, तीन, चार, पाँच! आप भी गिनो!", "ایک، دو، تین، چار، پانچ! آپ بھی گنو!")],
          bg="kitchen", props=[fruit(0.5, y=0.55, start=1.0, motion="bounce")],  # (one model per kind: the count is in the numbers)
          text=[{"value": "5", "start": 6.0, "end": 30, "color": "#FF4D8B", "y": 0.2, "size": 0.13}])
    s.add([N("मामा ने खेलने के लिए एक गेंद भी रख ली।", "ماما نے کھیلنے کے لیے ایک گیند بھی رکھ لی۔", who="mama", act="laugh"),
           M("और पानी की बोतल भी! धूप में पानी ज़रूरी है!", "اور پانی کی بوتل بھی! دھوپ میں پانی ضروری ہے!", "nod")],
          bg="kitchen", props=[s.P("ball", 0.62, y=0.6, size=0.06, color=ball, motion="bounce")])
    s.add([N("और दोनों चल पड़े, हरे भरे मैदान की तरफ़!", "اور دونوں چل پڑے، ہرے بھرے میدان کی طرف!", who="munna", act="walk")], bg="park")
    s.interlude("park")
    s.add([N("दोनों ने घास पर चादर बिछाई, और टोकरी रख दी।", "دونوں نے گھاس پر چادر بچھائی، اور ٹوکری رکھ دی۔", who="munna", act="nod"),
           K("पहले खेल, फिर खाना!", "پہلے کھیل، پھر کھانا!", "jump")], bg="meadow", props=[fruit(0.5)])
    s.add([N("मामा ने गेंद फेंकी, और मुन्ना ने पकड़ ली!", "ماما نے گیند پھینکی، اور منا نے پکڑ لی!", who="munna", act="jump"),
           N("फिर मुन्ना ने फेंकी, और मामा ने पकड़ ली!", "پھر منا نے پھینکی، اور ماما نے پکڑ لی!", who="mama", act="jump")],
          bg="meadow", props=[s.P("ball", [[0, 0.65], [1.6, 0.35], [3.4, 0.65]], y=[[0, 0.6], [0.8, 0.38], [1.6, 0.6], [2.5, 0.38], [3.4, 0.6]], size=0.06, color=ball)],
          sfx=[[1.6, "boing"], [3.4, "boing"]])
    s.add([N("उधर टोकरी के पास, कोई चुपके से आया।", "ادھر ٹوکری کے پاس، کوئی چپکے سے آیا۔"), ("goat", ANIMALS["goat"][0]),
           N("एक छोटा सा मेमना! और वो {T} खाने लगा!", "ایک چھوٹا سا میمنا! اور وہ {T} کھانے لگا!", who="munna", act="surprised")],
          bg="meadow", props=[goat([[0, 1.1], [2.0, 0.62]]), fruit(0.5)])
    s.add([N("मामा भाग के आया। अरे! हमारे {T}!", "ماما بھاگ کے آیا۔ ارے! ہمارے {T}!", who="mama", act="shake"),
           K("ये तो सारा खाना खा जाएगा!", "یہ تو سارا کھانا کھا جائے گا!", "shake")], bg="meadow", props=[goat(0.62)])
    s.add([M("रुको मामा! देखो, ये कितना भूखा है।", "رکو ماما! دیکھو، یہ کتنا بھوکا ہے۔", "nod"),
           N("मेमना बहुत छोटा था, और बहुत भूखा।", "میمنا بہت چھوٹا تھا، اور بہت بھوکا۔", who="munna", act="sad")], bg="meadow", props=[goat(0.62)])
    s.add([N("मामा ने थोड़ा सोचा, फिर मुस्कुराया।", "ماما نے تھوڑا سوچا، پھر مسکرایا۔", who="mama", act="nod"),
           K("ठीक है! एक इसका, और एक हमारा!", "ٹھیک ہے! ایک اس کا، اور ایک ہمارا!", "laugh")],
          bg="meadow", props=[goat(0.66), fruit(0.5, motion="bounce")], fx=[[2.4, "hearts", 0.6, 0.45]])
    s.add([N("तीनों ने मिल के खाया। उम्म, कितना मीठा!", "تینوں نے مل کے کھایا۔ امم، کتنا میٹھا!", who="munna", act="eat"),
           N("मेमना ख़ुशी से उछलने लगा!", "میمنا خوشی سے اچھلنے لگا!"), ("goat", ANIMALS["goat"][0])],
          bg="meadow", props=[goat(0.66, motion="bounce"), tp(s, 0.4, size=0.06, held_by="munna")], fx=[[3.0, "stars", 0.6, 0.45]], sfx=[[3.0, "boing"]], boost=True)
    s.add([N("खाने के बाद, छिलके कहाँ जाएँगे?", "کھانے کے بعد، چھلکے کہاں جائیں گے؟", who="mama", act="nod"),
           M("कूड़ेदान में! पार्क हमेशा साफ़ रखो!", "کوڑے دان میں! پارک ہمیشہ صاف رکھو!", "clap")], bg="park", sfx=[[2.0, "ding"]])
    s.add([N("और मेमना? वो अपनी अम्मी के पास भाग गया!", "اور میمنا؟ وہ اپنی امی کے پاس بھاگ گیا!"), ("goat", ANIMALS["goat"][0]),
           N("मुन्ना और मामा ने हाथ हिलाया। बाय बाय!", "منا اور ماما نے ہاتھ ہلایا۔ بائے بائے!", who="munna", act="wave")],
          bg="meadow", props=[goat([[0, 0.62], [2.5, 1.2]])])
    s.interlude("meadow")
    s.moral = ("मिल बाँट के खाओ, और पार्क साफ़ रखो!", "مل بانٹ کے کھاؤ، اور پارک صاف رکھو!")
    s.ending("mama", "आपको पिकनिक में क्या खाना सबसे अच्छा लगता है? कमेंट में बताओ!", "آپ کو پکنک میں کیا کھانا سب سے اچھا لگتا ہے؟ کمنٹ میں بتاؤ!")


MAIN_PATTERNS = {"seaside": (mp_seaside, ["ball", "boat", "crown", "kite", "balloon", "plane"]), "lost_animal": (mp_lost_animal, ["ball", "balloon", "kite"]), "treasure": (mp_treasure, TOYS),
                 "wishes": (mp_wishes, ["star", "flower", "crown", "balloon", "bubble", "kite"]), "race": (mp_race, TOYS + ["cake", "flower"]),
                 "birthday": (mp_birthday, ["kite", "crown", "flower", "star", "car", "boat", "plane"]),
                 "rainy": (mp_rainy, ["boat"]),
                 "picnic": (mp_picnic, ["apple", "banana", "watermelon", "orange_fruit"])}
