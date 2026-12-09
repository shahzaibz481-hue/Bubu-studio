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
def sp_lost(s):
    """Lost thing: two wrong places, then a funny place. Lesson: keep things in their place."""
    s.category = "lost-and-found"
    V = info(s.thing)
    s.title = dict(roman=f"{V['roman']} Kahan {roman_g(s.thing, 'Gaya', 'Gayi')}?", hi=f"{V['hi']} कहाँ गया?", ur=f"{V['ur']} کہاں؟",
                   thumb=f"{V['roman'].upper()} KAHAN?")
    room = s.r.choice(IN)
    s.add([M("मामा! {mera} {T} कहीं खो {gaya}!", "ماما! {mera} {T} کہیں کھو {gaya}!", "sad"), K("फ़िक्र मत करो, मिल के ढूँढते हैं!", "فکر مت کرو، مل کے ڈھونڈتے ہیں!", "nod")],
          bg=room, trans="none", cam={"zoom": [1.12, 1.0], "focus": [0.5, 0.6]})
    s.add([K("बिस्तर के नीचे? नहीं!", "بستر کے نیچے؟ نہیں!", "shake"), M("अलमारी में? यहाँ भी नहीं!", "الماری میں؟ یہاں بھی نہیں!", "shake")], bg="bedroom")
    spot = s.r.choice([("फ़्रिज", "فریج", "kitchen"), ("खिलौनों के डिब्बे", "کھلونوں کے ڈبے", "living"), ("गमले", "گملے", "garden")])
    s.add([K(f"अरे! वो रहा, {spot[0]} के पास!", f"ارے! وہ رہا، {spot[1]} کے پاس!", "surprised"), M("मिल {gaya}! हाहाहा!", "مل {gaya}! ہاہاہا!", "jump")],
          bg=spot[2], props=[tp(s, 0.5, size=0.11, motion="bounce")], sfx=[[0.4, "ding"]], fx=[[0.5, "stars", 0.5, 0.5]], boost=True)
    s.moral = ("हर चीज़ अपनी जगह पे रखो, तो कुछ नहीं खोता!", "ہر چیز اپنی جگہ پہ رکھو، تو کچھ نہیں کھوتا!")
    s.add([K(*s.moral, "nod")], bg=spot[2], props=[tp(s, 0.5, size=0.11)])


def sp_share(s):
    """Taking turns with one thing."""
    s.category = "sharing"
    V = info(s.thing)
    s.title = dict(roman=f"Pehle Main! {V['roman']} Ki Baari", hi=f"पहले मैं! {V['hi']} की बारी", ur=f"پہلے میں! {V['ur']} کی باری", thumb="PEHLE MAIN!")
    bg = s.r.choice(OUT)
    s.add([M("ये {T} पहले मैं लूँगी!", "یہ {T} پہلے میں لوں گی!", "jump"), K("नहीं, पहले मैं!", "نہیں، پہلے میں!", "shake")],
          bg=bg, props=[tp(s, 0.5, size=0.12)], trans="none", cam={"zoom": [1.12, 1.0], "focus": [0.5, 0.6]})
    s.add([N("दोनों खींचते रहे, खींचते रहे...", "دونوں کھینچتے رہے، کھینچتے رہے"), M("ऐसे तो कोई नहीं खेल पाएगा!", "ایسے تو کوئی نہیں کھیل پائے گا!", "sad")],
          bg=bg, props=[tp(s, 0.5, size=0.12, motion="spin")], sfx=[[0.6, "slide"]])
    s.add([K("चलो, बारी बारी खेलते हैं! पहले तुम!", "چلو، باری باری کھیلتے ہیں! پہلے تم!", "nod"), M("और फिर तुम! ये तो और भी मज़ेदार है!", "اور پھر تم! یہ تو اور بھی مزے دار ہے!", "dance")],
          bg=bg, props=[tp(s, 0.5, size=0.12, motion="bounce")], fx=[[0.6, "hearts", 0.5, 0.4]], boost=True)
    s.moral = ("बारी बारी खेलो, सब ख़ुश रहेंगे!", "باری باری کھیلو، سب خوش رہیں گے!")
    s.add([M(*s.moral, "clap")], bg=bg)


def sp_count(s):
    """Counting 1 to 5 with the thing."""
    s.category = "counting"
    V = info(s.thing)
    s.title = dict(roman=f"Chalo Ginein {V['roman']}", hi=f"चलो गिनें: {V['hi']}", ur=f"چلو گنیں: {V['ur']}", thumb="1 2 3 4 5")
    bg = s.r.choice(OUT + IN)
    xs = (0.22, 0.36, 0.5, 0.64, 0.78)
    s.add([K("मुन्ना, गिनती आती है?", "منا، گنتی آتی ہے؟", "nod"), M("हाँ! चलो {T} गिनते हैं!", "ہاں! چلو {T} گنتے ہیں!", "jump")], bg=bg, trans="none")
    nums = [("एक", "ایک"), ("दो", "دو"), ("तीन", "تین"), ("चार", "چار"), ("पाँच", "پانچ")]
    lines = [(("munna" if i % 2 == 0 else "mama"), hi + "!", ur + "!", "wave") for i, (hi, ur) in enumerate(nums)]
    s.add(lines, bg=bg, props=[tp(s, x, y=0.55, size=0.08, start=0.35 + i * 0.95, motion="bounce") for i, x in enumerate(xs)],
          sfx=[[0.35 + i * 0.95, "ding"] for i in range(5)], text=[{"value": "5", "start": 4.3, "end": 9, "color": "#FF4D8B", "y": 0.2, "size": 0.14}])
    s.moral = ("पाँच {T}! शाबाश मुन्ना!", "پانچ {T}! شاباش منا!")
    s.add([K(*s.moral, "clap"), M("याय!", "یے!", "dance")], bg=bg, props=[tp(s, x, y=0.55, size=0.08) for x in xs],
          fx=[[0.3, "confetti", 0.5, 0.3]], boost=True)


def sp_broken(s):
    """Mama breaks the thing by mistake, says sorry, they fix it together."""
    s.category = "manners"
    V = info(s.thing)
    s.title = dict(roman=f"Sorry Munna! {V['roman']} {roman_g(s.thing, 'Toot Gaya', 'Toot Gayi')}", hi=f"सॉरी मुन्ना!", ur="سوری منا!", thumb="SORRY!")
    bg = s.r.choice(IN)
    s.add([K("मुन्ना, ज़रा {apna} {T} दिखाओ!", "منا، ذرا {apna} {T} دکھاؤ!", "walk"), M("ध्यान से मामा!", "دھیان سے ماما!", "surprised")],
          bg=bg, props=[tp(s, 0.45, size=0.12, end=2.8)], trans="none")
    s.add([N("धड़ाम! {T} गिर के टूट {gaya}!", "دھڑام! {T} گر کے ٹوٹ {gaya}!"), M("नहीं! {mera} {T}!", "نہیں! {mera} {T}!", "sad")],
          bg=bg, sfx=[[0.3, "drop"]], fx=[[0.3, "pop", 0.45, 0.6]])
    s.add([K("सॉरी मुन्ना, मेरी ग़लती है। चलो, मैं ठीक करता हूँ!", "سوری منا، میری غلطی ہے۔ چلو، میں ٹھیک کرتا ہوں!", "nod"),
           N("और दोनों ने मिल के {T} जोड़ दिया!", "اور دونوں نے مل کے {T} جوڑ دیا!")], bg=bg, props=[tp(s, 0.5, size=0.12, start=2.5)],
          fx=[[2.6, "sparkles", 0.5, 0.5]], sfx=[[2.5, "twinkle"]])
    s.moral = ("ग़लती हो जाए तो सॉरी बोलो, और ठीक करने में मदद करो!", "غلطی ہو جائے تو سوری بولو، اور ٹھیک کرنے میں مدد کرو!")
    s.add([M("थैंक यू मामा!", "تھینک یو ماما!", "jump"), K(*s.moral, "laugh")], bg=bg, props=[tp(s, 0.5, size=0.12)], fx=[[0.3, "hearts", 0.5, 0.4]], boost=True)


def sp_magic(s):
    """The thing starts to glow: a magic wish, a funny result, a kind wish."""
    s.category = "magic"
    V = info(s.thing)
    s.title = dict(roman=f"Jadui {V['roman']}", hi=f"जादुई {V['hi']}", ur=f"جادوئی {V['ur']}", thumb="JADU!")
    bg = s.r.choice(OUT)
    s.add([M("मामा, देखो! {mera} {T} चमक {raha} है!", "ماما، دیکھو! {mera} {T} چمک {raha} ہے!", "surprised"), K("ये तो {jadui} {T} है!", "یہ تو {jadui} {T} ہے!", "surprised")],
          bg=bg, props=[tp(s, 0.5, y=0.5, size=0.12, motion="float")], fx=[[0.3, "sparkles", 0.5, 0.45]], sfx=[[0.3, "twinkle"]], trans="none")
    s.add([K("मेरी विश: मुझे बहुत सारी आइसक्रीम चाहिए!", "میری خواہش: مجھے بہت ساری آئس کریم چاہیے!", "jump"),
           N("और आसमान से आइसक्रीम बरसने लगी!", "اور آسمان سے آئس کریم برسنے لگی!")], bg=bg,
          props=[s.P("ice_cream", x, y=[[0, 0.05], [2.5, 0.7]], size=0.07) for x in (0.3, 0.5, 0.7)], sfx=[[1.0, "boing"]])
    s.add([M("हाहाहा! मामा, तुम्हारे सर पे आइसक्रीम!", "ہاہاہا! ماما، تمہارے سر پہ آئس کریم!", "laugh"), K("अब तुम्हारी बारी मुन्ना!", "اب تمہاری باری منا!", "laugh")], bg=bg)
    s.moral = ("मेरी विश: हम हमेशा दोस्त रहें!", "میری خواہش: ہم ہمیشہ دوست رہیں!")
    s.add([M(*s.moral, "nod"), K("ये सबसे अच्छी विश है!", "یہ سب سے اچھی خواہش ہے!", "dance")], bg=bg, fx=[[0.4, "hearts", 0.5, 0.4]], boost=True)


def sp_stuck(s):
    """The thing is stuck high in a tree: they work it out together."""
    s.category = "problem-solving"
    V = info(s.thing)
    s.title = dict(roman=f"Ped Pe Atka {V['roman']}", hi=f"पेड़ पे अटका {V['hi']}", ur=f"پیڑ پہ اٹکا {V['ur']}", thumb="UPAR ATKA!")
    bg = s.r.choice(["garden", "park"])
    hi_ = tp(s, 0.62, y=0.3, size=0.1)
    s.add([M("ओह नो! {mera} {T} पेड़ पे अटक {gaya}!", "اوہ نو! {mera} {T} پیڑ پہ اٹک {gaya}!", "surprised"), K("रुको, सोचते हैं!", "رکو، سوچتے ہیں!", "nod")],
          bg=bg, props=[hi_], trans="none", trees=[0.62])
    s.add([K("मैं कूदता हूँ!", "میں کودتا ہوں!", "jump"), M("नहीं पहुँचा! अब?", "نہیں پہنچا! اب؟", "laugh")], bg=bg, props=[hi_], trees=[0.62], sfx=[[0.9, "boing"]])
    s.add([M("आइडिया! हवा में फूँक मारो, ज़ोर से!", "آئیڈیا! ہوا میں پھونک مارو، زور سے!", "jump"), K("एक, दो, तीन, फ़ूऊऊ!", "ایک، دو، تین، پھووو!", "laugh")], bg=bg,
          props=[tp(s, 0.62, y=[[0, 0.3], [1.8, 0.3], [2.4, 0.78]], size=0.1)], trees=[0.62], sfx=[[2.4, "drop"]], fx=[[2.4, "stars", 0.6, 0.6]])
    s.moral = ("हिम्मत और आइडिया, दोनों मिलें तो हर मुश्किल आसान!", "ہمت اور آئیڈیا، دونوں ملیں تو ہر مشکل آسان!")
    s.add([K(*s.moral, "clap")], bg=bg, props=[tp(s, 0.5, size=0.1, motion="bounce")], fx=[[0.3, "confetti", 0.5, 0.3]], boost=True)


def sp_gift(s):
    """Munna makes a surprise for Mama."""
    s.category = "friendship"
    V = info(s.thing)
    s.title = dict(roman=f"Mama Ke Liye Surprise", hi="मामा के लिए सरप्राइज़", ur="ماما کے لیے سرپرائز", thumb="SURPRISE!")
    s.add([M("श्श्श! आज मामा के लिए एक सरप्राइज़ है!", "شش! آج ماما کے لیے ایک سرپرائز ہے!", "nod")], who=["munna"], bg=s.r.choice(IN), trans="none",
          props=[s.P("gift", 0.62, size=0.12, color="red")])
    s.add([K("मुन्ना? क्या छुपा रही हो?", "منا؟ کیا چھپا رہی ہو؟", "surprised"), M("आँखें बंद करो! एक, दो, तीन!", "آنکھیں بند کرو! ایک، دو، تین!", "jump")],
          props=[s.P("gift", 0.5, size=0.12, color="red", end=2.6)], sfx=[[2.6, "tada"]], fx=[[2.6, "confetti", 0.5, 0.35]])
    s.add([K("वाह! एक {T}! {mera} पसंदीदा!", "واہ! ایک {T}! {mera} پسندیدہ!", "dance"), M("क्योंकि तुम {mera} बेस्ट फ्रेंड हो!", "کیونکہ تم میرے بیسٹ فرینڈ ہو!", "laugh")],
          props=[tp(s, 0.5, y=0.45, size=0.12, motion="float")], fx=[[0.5, "hearts", 0.5, 0.4]], boost=True)
    s.moral = ("छोटा सा तोहफ़ा भी बड़ी ख़ुशी देता है!", "چھوٹا سا تحفہ بھی بڑی خوشی دیتا ہے!")
    s.add([K(*s.moral, "nod")])


def sp_animal(s):
    """A hungry baby animal: they share their food."""
    s.category = "animals"
    an = s.animal
    a_hi, a_ur, a_ro = ANIMAL_NAMES[an][:3]
    s.title = dict(roman=f"Bhooka {a_ro}", hi=f"भूखा {a_hi}", ur=f"بھوکا {a_ur}", thumb="BHOOKA?")
    bg = s.r.choice(OUT)
    pet = s.P(an, 0.5, size=0.09, baby=True)
    s.add([M(f"अरे! एक प्यारा सा {a_hi}!", f"ارے! ایک پیارا سا {a_ur}!", "surprised"), (an, ANIMALS[an][0])], bg=bg, props=[pet], trans="none")
    s.add([K("लगता है इसे भूख लगी है।", "لگتا ہے اسے بھوک لگی ہے۔", "sad"), M("मेरे पास {T} है! आधा इसको देते हैं!", "میرے پاس {T} ہے! آدھا اس کو دیتے ہیں!", "nod")],
          bg=bg, props=[pet, tp(s, 0.4, size=0.08, held_by="munna")])
    s.add([N(f"{a_hi} ने ख़ुशी ख़ुशी खाया!", f"{a_ur} نے خوشی خوشی کھایا!"), (an, ANIMALS[an][0])], bg=bg, props=[pet], fx=[[0.6, "hearts", 0.5, 0.5]], boost=True)
    s.moral = ("जानवरों से प्यार करो, उनका ख़्याल रखो!", "جانوروں سے پیار کرو، ان کا خیال رکھو!")
    s.add([M(*s.moral, "nod"), K("बाय बाय छोटू!", "بائے بائے چھوٹو!", "wave")], bg=bg, props=[s.P(an, [[0, 0.5], [3, 1.2]], size=0.09, baby=True)])


def sp_plant(s):
    """Dec 9: planting a seed, watering it every day, waiting: patience."""
    s.category = "patience"
    V = info(s.thing)
    s.title = dict(roman=f"Chhota Sa Beej: {V['roman']}", hi=f"छोटा सा बीज: {V['hi']}", ur=f"چھوٹا سا بیج: {V['ur']}", thumb="SABR!")
    bg = "garden"
    s.add([M("मामा, ये देखो! {T} का बीज!", "ماما، یہ دیکھو! {T} کا بیج!", "surprised"), K("चलो, इसे मिट्टी में लगाते हैं!", "چلو، اسے مٹی میں لگاتے ہیں!", "nod")],
          bg=bg, trans="none", cam={"zoom": [1.12, 1.0], "focus": [0.5, 0.6]})
    s.add([N("दोनों ने मिट्टी खोदी, बीज डाला, और पानी दिया।", "دونوں نے مٹی کھودی، بیج ڈالا، اور پانی دیا۔"),
           M("अब कितनी देर लगेगी?", "اب کتنی دیر لگے گی؟", "sad"), K("सब्र करो मुन्ना! रोज़ पानी देना होगा।", "صبر کرو منا! روز پانی دینا ہوگا۔", "nod")],
          bg=bg, fx=[[1.2, "sparkles", 0.5, 0.7]], sfx=[[1.2, "twinkle"]])
    days = [("पहला दिन", "پہلا دن"), ("दूसरा दिन", "دوسرا دن"), ("तीसरा दिन", "تیسرا دن")]
    s.add([(("munna" if i % 2 == 0 else "mama"), hi + ", पानी!", ur + "، پانی!", "nod") for i, (hi, ur) in enumerate(days)], bg=bg,
          props=[s.P("flower", 0.5, size=0.05 + i * 0.025, color="green", start=0.4 + i * 1.3, end=1.7 + i * 1.3) for i in range(3)],
          sfx=[[0.4 + i * 1.3, "ding"] for i in range(3)])
    s.add([M("मामा! देखो! {T} उग {gaya}!", "ماما! دیکھو! {T} اگ {gaya}!", "jump"), K("वाह! हमारा सब्र काम आया!", "واہ! ہمارا صبر کام آیا!", "dance")],
          bg=bg, props=[tp(s, 0.5, size=0.11, motion="bounce")], sfx=[[0.3, "tada"]], fx=[[0.4, "stars", 0.5, 0.5]], boost=True)
    s.moral = ("सब्र का फल मीठा होता है!", "صبر کا پھل میٹھا ہوتا ہے!")
    s.add([K(*s.moral, "clap"), M("कल और बीज लगाएँगे!", "کل اور بیج لگائیں گے!", "laugh")], bg=bg, props=[tp(s, 0.5, size=0.11)], fx=[[0.3, "hearts", 0.5, 0.4]])


def sp_tidy(s):
    """Dec 9: toys everywhere; a tidy-up race turns cleaning into a game."""
    s.category = "good-habits"
    s.title = dict(roman="Safai Ki Race!", hi="सफ़ाई की रेस!", ur="صفائی کی ریس!", thumb="SAFAI RACE!")
    bg = s.r.choice(["living", "bedroom"])
    mess = [tp(s, 0.25, size=0.08), s.P("block", 0.4, size=0.07, color="blue"), s.P("ball", 0.62, size=0.07, color="red"), s.P("yoyo", 0.78, size=0.06, color="purple")]
    box_ = lambda: s.P("toybox", 0.5, size=0.13, color="orange")
    s.add([M("उफ़! कितने सारे खिलौने बिखरे हैं!", "اف! کتنے سارے کھلونے بکھرے ہیں!", "surprised"), K("चलो, खेल खेल में साफ़ करते हैं!", "چلو، کھیل کھیل میں صاف کرتے ہیں!", "nod")],
          bg=bg, props=mess, trans="none", cam={"zoom": [1.12, 1.0], "focus": [0.5, 0.6]})
    s.add([K("जो ज़्यादा खिलौने डिब्बे में रखेगा, वो जीतेगा!", "جو زیادہ کھلونے ڈبے میں رکھے گا، وہ جیتے گا!", "jump"), M("तैयार! एक, दो, तीन!", "تیار! ایک، دو، تین!", "jump")],
          bg=bg, props=mess + [box_()], sfx=[[2.2, "whoosh"]])
    s.add([N("{T} डिब्बे में! ब्लॉक डिब्बे में! गेंद डिब्बे में!", "{T} ڈبے میں! بلاک ڈبے میں! گیند ڈبے میں!"), M("और यो-यो भी!", "اور یو یو بھی!", "laugh")],
          bg=bg, props=[box_()] + [dict(p, end=0.6 + i * 0.7) for i, p in enumerate(mess)], sfx=[[0.6 + i * 0.7, "ding"] for i in range(4)],
          acts={"munna": [[0, "walk"]], "mama": [[0, "walk"]]})
    s.add([M("देखो! कमरा कितना साफ़ हो गया!", "دیکھو! کمرہ کتنا صاف ہو گیا!", "dance"), K("हम दोनों जीत गए!", "ہم دونوں جیت گئے!", "clap")],
          bg=bg, props=[box_()], fx=[[0.3, "sparkles", 0.5, 0.5]], sfx=[[0.2, "tada"]], boost=True)
    s.moral = ("अपनी चीज़ें ख़ुद समेटो, कमरा रहे साफ़ सुथरा!", "اپنی چیزیں خود سمیٹو، کمرہ رہے صاف ستھرا!")
    s.add([K(*s.moral, "nod")], bg=bg, props=[box_()], fx=[[0.3, "hearts", 0.5, 0.4]])


SHORT_PATTERNS = {"lost": (sp_lost, TOYS + ["star"]), "share": (sp_share, TOYS), "count": (sp_count, FOOD + ["star", "flower", "balloon", "ball", "car"]),
                  "broken": (sp_broken, ["car", "train", "boat", "plane", "xylophone", "crown", "truck", "bus"]), "magic": (sp_magic, TOYS + SKY),
                  "stuck": (sp_stuck, ["ball", "kite", "balloon", "yoyo", "crown", "plane"]), "gift": (sp_gift, TOYS + FOOD),
                  "animal": (sp_animal, ["apple", "banana", "carrot", "watermelon", "cake"]),
                  "plant": (sp_plant, ["flower", "carrot", "apple", "watermelon"]), "tidy": (sp_tidy, ["car", "train", "kite", "crown", "boat", "plane"])}


# ====================================================================== main stories (2-3 min)
def mp_lost_animal(s):
    """A lost baby animal is taken home (the puppy story, for any animal)."""
    an = s.animal
    a_hi, a_ur, a_ro = ANIMAL_NAMES[an][:3]
    s.category = "animal-adventure"
    s.title = dict(roman=f"Bhoola Hua {a_ro}", hi=f"भूला हुआ {a_hi}", ur=f"بھولا ہوا {a_ur}", thumb=f"{a_ro.upper()} KAHAN?")
    door_c = s.r.choice([("नीला", "نیلا", "blue"), ("पीला", "پیلا", "yellow"), ("हरा", "ہرا", "green")])
    pet = lambda x=0.5: s.P(an, x, size=0.09, baby=True)
    s.cold([M("मामा! सुनो! कोई रो रहा है!", "ماما! سنو! کوئی رو رہا ہے!", "surprised"), K("ये आवाज़ तो झाड़ी के पीछे से आ रही है!", "یہ آواز تو جھاڑی کے پیچھے سے آ رہی ہے!", "surprised")], bg="park")
    s.title_card()
    s.add([N("आज मुन्ना और मामा पार्क में {T} से खेल रहे थे।", "آج منا اور ماما پارک میں {T} سے کھیل رہے تھے۔"), K("मुन्ना, पकड़ो!", "منا، پکڑو!", "jump"), M("पकड़ लिया!", "پکڑ لیا!", "jump")],
          bg="park", props=[tp(s, [[0, 0.65], [1.5, 0.35]], y=[[0, 0.6], [0.8, 0.4], [1.5, 0.6]], size=0.08)])
    s.add([M("मामा, सुनो! कोई रो रहा है!", "ماما، سنو! کوئی رو رہا ہے!", "surprised"), K("चलो, देखते हैं!", "چلو، دیکھتے ہیں!", "walk")], bg="park")
    s.add([N(f"झाड़ी के पीछे, एक छोटा सा {a_hi} बैठा था।", f"جھاڑی کے پیچھے، ایک چھوٹا سا {a_ur} بیٹھا تھا۔"), (an, ANIMALS[an][0]),
           M(f"कितना प्यारा! पर ये रो क्यों रहा है?", "کتنا پیارا! پر یہ رو کیوں رہا ہے؟", "sad"), K("लगता है ये अपना घर भूल गया है।", "لگتا ہے یہ اپنا گھر بھول گیا ہے۔", "sad")],
          bg="park", props=[pet()])
    s.add([M("डरो मत छोटू! हम तुम्हारा घर ढूँढेंगे!", "ڈرو مت چھوٹو! ہم تمہارا گھر ڈھونڈیں گے!", "nod"), K("पहले इसे थोड़ा पानी पिलाते हैं।", "پہلے اسے تھوڑا پانی پلاتے ہیں۔", "nod")], bg="park", props=[pet()])
    s.add([N("उसने पानी पिया, और ख़ुश हो गया!", "اس نے پانی پیا، اور خوش ہو گیا!"), M("देखो! अब ये मुस्कुरा रहा है!", "دیکھو! اب یہ مسکرا رہا ہے!", "laugh")],
          bg="park", props=[pet()], fx=[[1.5, "hearts", 0.5, 0.5]])
    s.add([K(f"इसके गले में एक पट्टा है! लिखा है: {door_c[0]} दरवाज़ा।", f"اس کے گلے میں ایک پٹہ ہے! لکھا ہے: {door_c[1]} دروازہ۔", "surprised"),
           M(f"यानी इसका घर {door_c[0]} दरवाज़े वाला है!", f"یعنی اس کا گھر {door_c[1]} دروازے والا ہے!", "jump")], bg="park", props=[pet()])
    s.add([K("चलो गली में ढूँढते हैं!", "چلو گلی میں ڈھونڈتے ہیں!", "walk")], bg="park", props=[s.P(an, [[0, 0.5], [2.5, 1.2]], size=0.09, baby=True)])
    s.interlude("street")
    s.add([N("गली में बहुत सारे दरवाज़े थे।", "گلی میں بہت سارے دروازے تھے۔"), M("ये लाल है!", "یہ لال ہے!", "shake"), K("ये भूरा है! ये भी नहीं।", "یہ بھورا ہے! یہ بھی نہیں۔", "shake")],
          bg="street", props=[pet()])
    s.add([K("मुन्ना, हम थक गए। शायद हमें नहीं मिलेगा।", "منا، ہم تھک گئے۔ شاید ہمیں نہیں ملے گا۔", "sad"), M("हार नहीं मानते मामा! एक बार और!", "ہار نہیں مانتے ماما! ایک بار اور!", "nod")],
          bg="street", props=[pet()])
    s.add([N("तभी वो ज़ोर से बोला, और भागने लगा!", "تبھی وہ زور سے بولا، اور بھاگنے لگا!"), (an, ANIMALS[an][0]), M("रुको छोटू! कहाँ जा रहे हो?", "رکو چھوٹو! کہاں جا رہے ہو؟", "walk")],
          bg="street", props=[s.P(an, [[0, 0.5], [2.0, 1.2]], size=0.09, baby=True)], sfx=[[0.6, "boing"]])
    s.add([K(f"वो देखो! {door_c[0]} दरवाज़ा!", f"وہ دیکھو! {door_c[1]} دروازہ!", "surprised"), M("इसने ख़ुद अपना घर ढूँढ लिया!", "اس نے خود اپنا گھر ڈھونڈ لیا!", "jump")],
          bg="garden", props=[pet()], fx=[[0.4, "stars", 0.5, 0.4]], sfx=[[0.3, "tada"]])
    s.add([N("घरवाले बहुत ख़ुश हुए, और उन्होंने मुन्ना और मामा को शुक्रिया कहा।", "گھر والے بہت خوش ہوئے، اور انہوں نے منا اور ماما کو شکریہ کہا۔"),
           K("हमें भी बहुत ख़ुशी हुई!", "ہمیں بھی بہت خوشی ہوئی!", "laugh")], bg="garden", props=[pet()], fx=[[0.5, "hearts", 0.5, 0.45]], boost=True)
    s.add([M("बाय बाय छोटू! फिर मिलेंगे!", "بائے بائے چھوٹو! پھر ملیں گے!", "wave"), K("अब कभी खोना मत!", "اب کبھی کھونا مت!", "wave")], bg="garden", props=[pet()])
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
    s.cold([M("मामा! ये देखो! एक बड़ा सा तोहफ़ा!", "ماما! یہ دیکھو! ایک بڑا سا تحفہ!", "surprised"), K("पर ये आया कहाँ से?", "پر یہ آیا کہاں سے؟", "surprised")],
           bg="park", props=[s.P("gift", 0.5, size=0.14, color="red", motion="bounce")])
    s.title_card()
    s.add([N(f"सुबह सुबह, मुन्ना को {route[0][0]} एक पीला डिब्बा मिला।", f"صبح صبح، منا کو {route[0][1]} ایک پیلا ڈبہ ملا۔"),
           M("मामा! इस पे नंबर एक लिखा है!", "ماما! اس پہ نمبر ایک لکھا ہے!", "surprised"), K("और अंदर एक चिट्ठी है! चलो, अगला डिब्बा ढूँढते हैं!", "اور اندر ایک چٹھی ہے! چلو، اگلا ڈبہ ڈھونڈتے ہیں!", "nod")],
          bg=route[0][2], props=[clue(1)])
    s.add([M("ये ख़ज़ाने का नक़्शा है क्या?", "یہ خزانے کا نقشہ ہے کیا؟", "laugh"), K("हाँ! हम असली जासूस हैं!", "ہاں! ہم اصلی جاسوس ہیں!", "dance")], bg=route[0][2])
    s.add([N("कितने क़दम? चलो गिनते हैं!", "کتنے قدم؟ چلو گنتے ہیں!"), M("एक, दो, तीन, चार, पाँच!", "ایک، دو، تین، چار، پانچ!", "walk")],
          bg=route[1][2], text=[{"value": "5", "start": 2.5, "end": 9, "color": "#FF4D8B", "y": 0.2, "size": 0.12}])
    s.add([K(f"मिल गया! {route[1][0]}, डिब्बा नंबर दो!", f"مل گیا! {route[1][1]}، ڈبہ نمبر دو!", "jump"), M("एक डिब्बा, दो डिब्बे! अब तीसरा!", "ایک ڈبہ، دو ڈبے! اب تیسرا!", "clap")],
          bg=route[1][2], props=[clue(2)], sfx=[[0.3, "ding"]])
    s.interlude(route[1][2])
    s.add([M("मामा, मैं थक गई...", "ماما، میں تھک گئی", "sad"), K("बस थोड़ा सा और! हम साथ हैं ना!", "بس تھوڑا سا اور! ہم ساتھ ہیں نا!", "nod")], bg=route[1][2])
    s.interlude(route[2][2])
    s.add([N(f"और {route[2][0]}...", f"اور {route[2][1]}"), M("वो रहा! नंबर तीन!", "وہ رہا! نمبر تین!", "surprised"),
           K("इसमें लिखा है: पार्क में, बड़े से तोहफ़े के अंदर!", "اس میں لکھا ہے: پارک میں، بڑے سے تحفے کے اندر!", "jump")], bg=route[2][2], props=[clue(3)])
    s.interlude("park")
    s.add([N("और पार्क में, उन्हें वही बड़ा तोहफ़ा मिला।", "اور پارک میں، انہیں وہی بڑا تحفہ ملا۔"), M("तुम खोलो मामा!", "تم کھولو ماما!", "clap"),
           K("नहीं, साथ में खोलते हैं!", "نہیں، ساتھ میں کھولتے ہیں!", "nod")], bg="park", props=[s.P("gift", 0.5, size=0.14, color="red", end=3.0)],
          fx=[[3.0, "confetti", 0.5, 0.3]], sfx=[[2.9, "tada"]])
    s.add([M("अरे! इसमें तो एक {pyara} सा {T} है!", "ارے! اس میں تو ایک {pyara} سا {T} ہے!", "surprised"), K("और एक चिट्ठी: सबसे बड़ा ख़ज़ाना, सच्चा दोस्त!", "اور ایک چٹھی: سب سے بڑا خزانہ، سچا دوست!", "laugh")],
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
    s.cold([K("मुन्ना! हम हवा में उड़ रहे हैं!", "منا! ہم ہوا میں اڑ رہے ہیں!", "surprised"), M("ये सब {T} का जादू है!", "یہ سب {T} کا جادو ہے!", "laugh")], bg="meadow",
           props=[glow()])
    s.title_card()
    s.add([N("एक दिन, मुन्ना को घास में एक चमकता हुआ {T} मिला।", "ایک دن، منا کو گھاس میں ایک چمکتا ہوا {T} ملا۔"),
           M("मामा, ये तो चमक {raha} है!", "ماما، یہ تو چمک {raha} ہے!", "surprised")], bg=bg, props=[glow()], fx=[[0.5, "sparkles", 0.5, 0.45]], sfx=[[0.5, "twinkle"]])
    s.add([N("तभी {T} बोला: तुम्हारी तीन ख़्वाहिशें पूरी होंगी!", "تبھی {T} بولا: تمہاری تین خواہشیں پوری ہوں گی!"), K("तीन ख़्वाहिशें! वाह!", "تین خواہشیں! واہ!", "jump")],
          bg=bg, props=[glow()], fx=[[0.3, "stars", 0.5, 0.4]])
    s.add([K("पहली ख़्वाहिश: हम आसमान में उड़ें!", "پہلی خواہش: ہم آسمان میں اڑیں!", "jump"), N("और दोनों हवा में उड़ने लगे!", "اور دونوں ہوا میں اڑنے لگے!")],
          bg="meadow", props=[glow()], sfx=[[1.0, "whoosh"]], acts={"munna": [[1.5, "float"]], "mama": [[1.5, "float"]]})
    s.add([M("मामा! नीचे कैसे उतरेंगे?", "ماما! نیچے کیسے اتریں گے؟", "surprised"), K("उफ़! ये तो सोचा ही नहीं!", "اف! یہ تو سوچا ہی نہیں!", "laugh")], bg="meadow")
    s.add([M("दूसरी ख़्वाहिश: हम आराम से नीचे आ जाएँ!", "دوسری خواہش: ہم آرام سے نیچے آ جائیں!", "nod"), N("और धप्प! दोनों घास पे!", "اور دھپ! دونوں گھاس پہ!")],
          bg=bg, sfx=[[2.0, "boing"]], fx=[[2.0, "stars", 0.5, 0.6]])
    s.interlude(bg)
    s.add([K("हाहाहा! बहुत मज़ा आया!", "ہاہاہا! بہت مزہ آیا!", "laugh"), M("अब आख़िरी ख़्वाहिश बची है। सोच के माँगना!", "اب آخری خواہش بچی ہے۔ سوچ کے مانگنا!", "nod")], bg=bg)
    s.interlude(bg)
    s.add([K("मुझे बड़ा सा केक!", "مجھے بڑا سا کیک!", "jump"), M("नहीं मामा! किसी और के लिए माँगते हैं!", "نہیں ماما! کسی اور کے لیے مانگتے ہیں!", "shake")], bg=bg)
    s.add([M("आख़िरी ख़्वाहिश: पार्क के सारे पेड़ फूलों से भर जाएँ, सबके लिए!", "آخری خواہش: پارک کے سارے پیڑ پھولوں سے بھر جائیں، سب کے لیے!", "nod"),
           N("और पूरा पार्क फूलों से खिल उठा!", "اور پورا پارک پھولوں سے کھل اٹھا!")], bg="park",
          props=[s.P("flower", x, size=0.06, color=c, start=1.5 + i * 0.2) for i, (x, c) in enumerate(((0.2, "pink"), (0.35, "yellow"), (0.65, "purple"), (0.8, "red")))],
          fx=[[1.6, "sparkles", 0.5, 0.5]], sfx=[[1.5, "tada"]], boost=True)
    s.add([K("मुन्ना, तुम्हारी ख़्वाहिश सबसे अच्छी थी!", "منا، تمہاری خواہش سب سے اچھی تھی!", "clap")], bg="park")
    s.interlude("park")
    s.moral = ("जो ख़ुशी सबके साथ बाँटो, वो सबसे बड़ी ख़ुशी!", "جو خوشی سب کے ساتھ بانٹو، وہ سب سے بڑی خوشی!")
    s.ending("mama", "आप तीन ख़्वाहिशों में क्या माँगते? कमेंट में बताओ!", "آپ تین خواہشوں میں کیا مانگتے؟ کمنٹ میں بتائیں!")


def mp_race(s):
    """A race to the thing: Munna falls, Mama stops to help; they finish together."""
    V = info(s.thing)
    s.category = "friendship-race"
    s.title = dict(roman=f"Bari Daud: {V['roman']} Tak", hi=f"बड़ी दौड़: {V['hi']} तक", ur=f"بڑی دوڑ: {V['ur']} تک", thumb="RACE!")
    goal = lambda: tp(s, 0.85, size=0.11, motion="bounce")
    s.cold([N("मामा जीतने वाला था, पर वो रुक गया! क्यों?", "ماما جیتنے والا تھا، پر وہ رک گیا! کیوں؟")], bg="park")
    s.title_card()
    s.add([M("मामा! रेस लगाएँ? जो पहले {T} तक पहुँचेगा, वो जीतेगा!", "ماما! ریس لگائیں؟ جو پہلے {T} تک پہنچے گا، وہ جیتے گا!", "jump"), K("पक्का! मैं सबसे तेज़ हूँ!", "پکا! میں سب سے تیز ہوں!", "laugh")],
          bg="park", props=[goal()])
    s.interlude("park")
    s.add([M("पर पहले, वार्म अप! हाथ ऊपर, हाथ नीचे!", "پر پہلے، وارم اپ! ہاتھ اوپر، ہاتھ نیچے!", "jump"), K("एक, दो! एक, दो!", "ایک، دو! ایک، دو!", "jump")], bg="park", props=[goal()])
    s.interlude("park")
    s.add([N("तैयार? एक, दो, तीन, भागो!", "تیار؟ ایک، دو، تین، بھاگو!")], bg="park", props=[goal()], pos=[[[0, 0.15], [3, 0.5]], [[0, 0.2], [3, 0.6]]],
          acts={"munna": [[0, "walk"]], "mama": [[0, "walk"]]}, sfx=[[1.6, "whoosh"]])
    s.add([N("धप्प! मुन्ना गिर गई!", "دھپ! منا گر گئی!"), M("आह! मेरा घुटना!", "آہ! میرا گھٹنا!", "sad")], bg="park", props=[goal()], sfx=[[0.3, "drop"]])
    s.add([K("मुन्ना! तुम ठीक हो?", "منا! تم ٹھیک ہو؟", "surprised"), M("तुम जाओ, तुम जीत जाओगे!", "تم جاؤ، تم جیت جاؤ گے!", "sad"),
           K("नहीं! दोस्त को छोड़ के जीतना, कोई जीत नहीं!", "نہیں! دوست کو چھوڑ کے جیتنا، کوئی جیت نہیں!", "shake")], bg="park", props=[goal()])
    s.add([K("चलो, मेरा हाथ पकड़ो। धीरे धीरे चलते हैं।", "چلو، میرا ہاتھ پکڑو۔ آہستہ آہستہ چلتے ہیں۔", "nod"), M("थैंक यू मामा!", "تھینک یو ماما!", "laugh")],
          bg="park", props=[goal()], pos=[[[0, 0.45], [4, 0.7]], [[0, 0.55], [4, 0.8]]], acts={"munna": [[0, "walk"]], "mama": [[0, "walk"]]})
    s.add([N("और दोनों एक साथ {T} तक पहुँचे!", "اور دونوں ایک ساتھ {T} تک پہنچے!"), M("हम दोनों जीत गए!", "ہم دونوں جیت گئے!", "jump"), K("याय!", "یے!", "dance")],
          bg="park", props=[goal()], fx=[[0.6, "confetti", 0.6, 0.3]], sfx=[[0.5, "tada"]], boost=True)
    s.add([M("तुम सच में सबसे अच्छे दोस्त हो!", "تم سچ میں سب سے اچھے دوست ہو!", "nod"), K("और तुम सबसे बहादुर!", "اور تم سب سے بہادر!", "laugh")], bg="park")
    s.interlude("park")
    s.interlude("park")
    s.moral = ("जीत से ज़्यादा ज़रूरी है दोस्त का साथ!", "جیت سے زیادہ ضروری ہے دوست کا ساتھ!")
    s.ending("mama", "आप अपने दोस्त की मदद कब करते हो? कमेंट में बताओ!", "آپ اپنے دوست کی مدد کب کرتے ہو؟ کمنٹ میں بتاؤ!")


MAIN_PATTERNS = {"lost_animal": (mp_lost_animal, ["ball", "balloon", "kite"]), "treasure": (mp_treasure, TOYS),
                 "wishes": (mp_wishes, ["star", "flower", "crown", "balloon", "bubble", "kite"]), "race": (mp_race, TOYS + ["cake", "flower"])}
