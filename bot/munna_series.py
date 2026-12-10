"""Series Shorts (owner, 9 Dec 2026): a funny story told in parts, one scene = one Short ("Part 1", "Part 2" ...).

"Aisi stories bnao, har scene ka alag part": every story has 4 parts; each part is its own Short (15-20 s) that opens
with "Part N", tells one scene and ends on a cliffhanger ("Aage kya hua? Part N+1 dekho!"). The last part has the funny
ending and the moral. The narrator tells everything (config.json "narrator_only"); the children act it on screen.
The day's two Short slots take the next two parts of the running series (bot/munna.py plan_day), so a story runs over
two days: Parts 1-2, then Parts 3-4.

Written with the names Munna (the girl) and Mama (the boy); bot/munna.py renames them (Churail and Kharoos).
"""

M = lambda hi, ur, act=None: ("munna", hi, ur, act) if act else ("munna", hi, ur)
K = lambda hi, ur, act=None: ("mama", hi, ur, act) if act else ("mama", hi, ur)


def N(hi, ur, who=None, act=None):
    return ("N", hi, ur, act, who) if who else ("N", hi, ur)


def cliff(n):
    """The last line of Parts 1-3."""
    return N(f"आगे क्या हुआ? पार्ट {n + 1} देखो!", f"آگے کیا ہوا؟ پارٹ {n + 1} دیکھو!")


def ghost(s, x=0.8, y=None, size=0.19, uncle=False, **k):
    k.setdefault("motion", "float")
    return s.P("ghost_uncle" if uncle else "ghost", x, y=y, size=size, color="white", **k)  # on the floor, kid-sized


# ============================================================ 1. Raat Ko School Mein Bhoot (the owner's own story)
def school_1(s):
    """Owner's Scene 1 (Raat Ka School): passing an old school at night; "Bachaoooo!" from inside."""
    s.add([N("रात को मुन्ना और मामा एक पुराने स्कूल के पास से गुज़र रहे थे।", "رات کو منا اور ماما ایک پرانے اسکول کے پاس سے گزر رہے تھے۔"),
           M("मामा! क्या तुम्हें डर नहीं लगता?", "ماما! کیا تمہیں ڈر نہیں لگتا؟", "surprised"),
           K("मैं किसी से नहीं डरता!", "میں کسی سے نہیں ڈرتا!", "laugh")],
          bg="night", trans="none", pos=[[[0, 0.15], [2.2, 0.42]], [[0, 0.05], [2.2, 0.58]]],
          acts={"munna": [[0, "walk"], [2.2, "idle"]], "mama": [[0, "walk"], [2.2, "idle"]]})
    s.add([N("अचानक अंदर से आवाज़ आई... बचाओओओ!", "اچانک اندر سے آواز آئی... بچاؤووو!", who="mama", act="shiver"), cliff(1)],
          bg="night", sfx=[[0.6, "shock", 0.8]], acts={"munna": [[0.6, "surprised"]]})


def school_2(s):
    s.add([N("दोनों स्कूल के अंदर गए। तभी, एक सफ़ेद साया नज़र आया!", "دونوں اسکول کے اندر گئے۔ تبھی، ایک سفید سایہ نظر آیا!", who="munna", act="surprised"),
           M("अम्मी! ये क्या है?", "امی! یہ کیا ہے؟", "surprised")], bg="school", shot="two", trans="none", props=[ghost(s, 0.66)])
    s.add([K("तुम रुको, मैं चेक करता हूँ!", "تم رکو، میں چیک کرتا ہوں!", "nod"),
           N("मामा आगे बढ़ा... और ख़ुद मुन्ना के पीछे छुप गया!", "ماما آگے بڑھا... اور خود منا کے پیچھے چھپ گیا!", who="mama", act="laugh")],
          bg="school", shot="two", props=[ghost(s, 0.66)], pos=[[[0, 0.45]], [[0, 0.6], [2.2, 0.62], [3.4, 0.3]]],
          acts={"mama": [[2.2, "walk"], [3.4, "shiver"]]}, sfx=[[3.4, "boing"]])
    s.add([N("और साया पास आने लगा!", "اور سایہ پاس آنے لگا!", who="munna", act="shiver"), cliff(2)],
          bg="school", shot="two", props=[ghost(s, [[0, 0.7], [3, 0.58]])])


def school_3(s):
    s.add([N("अचानक भूत बिल्कुल सामने आ गया!", "اچانک بھوت بالکل سامنے آ گیا!"),
           N("दोनों ज़ोर से चीख़े! आआआ!", "دونوں زور سے چیخے! آآآ!", who="mama", act="jump")],
          bg="school", shot="two", trans="none", props=[ghost(s, 0.5, size=0.2)], sfx=[[0.1, "shock", 0.8]],
          acts={"munna": [[1.5, "jump"]]})
    s.add([N("पर रुको! भूत के नीचे से ख़र्राटे आ रहे थे... ख़र्र... ख़र्र...", "پر رکو! بھوت کے نیچے سے خراٹے آ رہے تھے... خرر... خرر...", who="munna", act="surprised")],
          bg="school", shot="two", props=[ghost(s, 0.5, size=0.2)])
    s.add([N("वो भूत नहीं, स्कूल का चौकीदार था! सफ़ेद चादर ओढ़ कर सो रहा था!", "وہ بھوت نہیں، اسکول کا چوکیدار تھا! سفید چادر اوڑھ کر سو رہا تھا!", who="munna", act="laugh"),
           cliff(3)], bg="school", shot="two", props=[ghost(s, 0.5, size=0.2, uncle=True, motion=None)], sfx=[[0.4, "tada"]], fx=[[0.4, "stars", 0.5, 0.45]])


def school_4(s):
    s.add([N("चौकीदार जागा और बोला, तुम दोनों यहाँ क्या कर रहे हो?", "چوکیدار جاگا اور بولا، تم دونوں یہاں کیا کر رہے ہو؟"),
           K("अंकल, हम भूत पकड़ने आए थे!", "انکل، ہم بھوت پکڑنے آئے تھے!", "nod"),
           M("और अब हम भागने आए हैं!", "اور اب ہم بھاگنے آئے ہیں!", "laugh")],
          bg="school", shot="two", trans="none", props=[ghost(s, 0.6, size=0.2, uncle=True, motion=None)])
    s.add([N("दोनों भाग गए, और चौकीदार हँसने लगा!", "دونوں بھاگ گئے، اور چوکیدار ہنسنے لگا!")],
          bg="school", shot="two", props=[ghost(s, 0.6, size=0.2, uncle=True, motion="bounce")], pos=[[[0, 0.4], [2.2, -0.2]], [[0, 0.3], [2.0, -0.3]]],
          acts={"munna": [[0, "walk"]], "mama": [[0, "walk"]]}, sfx=[[0.2, "whoosh"]])
    s.add([N(*s.moral, who="munna", act="nod")], bg="night", fx=[[0.3, "hearts", 0.5, 0.4]])


# ============================================================ 2. Cake Kisne Khaya?
def cake_1(s):
    s.add([N("अम्मी ने कल की पार्टी के लिए बड़ा सा केक बनाया।", "امی نے کل کی پارٹی کے لیے بڑا سا کیک بنایا۔", who="munna", act="jump")],
          bg="kitchen", trans="none", props=[s.P("cake", 0.5, size=0.12, color="pink")], fx=[[0.4, "sparkles", 0.5, 0.5]])
    s.add([N("पर सुबह... केक आधा ग़ायब था!", "پر صبح... کیک آدھا غائب تھا!", who="munna", act="surprised")],
          bg="kitchen", props=[s.P("cake", 0.5, size=0.07, color="pink")], sfx=[[0.6, "shock", 0.7]])
    s.add([K("घबराओ मत! जासूस मामा आ गया!", "گھبراؤ مت! جاسوس ماما آ گیا!", "jump"), cliff(1)], bg="kitchen")


def cake_2(s):
    s.add([N("जासूस मामा ने फ़र्श पे केक के टुकड़े देखे।", "جاسوس ماما نے فرش پہ کیک کے ٹکڑے دیکھے۔", who="mama", act="surprised"),
           K("चोर तुम हो, मुन्ना!", "چور تم ہو، منا!", "nod")], bg="kitchen", trans="none")
    s.add([M("मेरे हाथ देखो, बिल्कुल साफ़!", "میرے ہاتھ دیکھو، بالکل صاف!", "shake"),
           N("तो फिर चोर कौन? टुकड़े तो बेडरूम तक जा रहे थे!", "تو پھر چور کون؟ ٹکڑے تو بیڈروم تک جا رہے تھے!", who="mama", act="surprised"), cliff(2)],
          bg="living", sfx=[[0.2, "whoosh"]])


def cake_3(s):
    s.add([N("टुकड़े सीधे... मामा के बिस्तर तक गए!", "ٹکڑے سیدھے... ماما کے بستر تک گئے!", who="munna", act="surprised")],
          bg="bedroom", trans="none", sfx=[[0.8, "shock", 0.7]])
    s.add([N("और मामा के मुँह पे क्रीम लगी थी!", "اور ماما کے منہ پہ کریم لگی تھی!", who="mama", act="surprised"),
           M("जासूस जी, आपके मुँह पे क्या है?", "جاسوس جی، آپ کے منہ پہ کیا ہے؟", "laugh"), cliff(3)], bg="bedroom")


def cake_4(s):
    s.add([K("मुझे याद आया! मैं रात को नींद में चलता हूँ!", "مجھے یاد آیا! میں رات کو نیند میں چلتا ہوں!", "sad"),
           N("और नींद में ही आधा केक खा गया!", "اور نیند میں ہی آدھا کیک کھا گیا!", who="mama", act="shiver"),
           M("सोता हुआ चोर!", "سوتا ہوا چور!", "laugh")], bg="bedroom", trans="none")
    s.add([N("दोनों ने अम्मी को सच बताया, और सॉरी कहा। अम्मी हँस पड़ीं!", "دونوں نے امی کو سچ بتایا، اور سوری کہا۔ امی ہنس پڑیں!", who="mama", act="nod"),
           N("और सबने मिल के नया केक बनाया!", "اور سب نے مل کے نیا کیک بنایا!", who="munna", act="dance")],
          bg="kitchen", props=[s.P("cake", 0.5, size=0.12, color="pink", motion="bounce")], fx=[[0.6, "confetti", 0.5, 0.3]], sfx=[[0.5, "tada"]], boost=True)
    s.add([N(*s.moral, who="munna", act="nod")], bg="kitchen", fx=[[0.3, "hearts", 0.5, 0.4]])


# ============================================================ 3. Park Mein Bhaalu?!
def park_1(s):
    s.add([N("मुन्ना और मामा पार्क में पिकनिक कर रहे थे।", "منا اور ماما پارک میں پکنک کر رہے تھے۔", who="munna", act="laugh"),
           K("मैं जंगल का राजा हूँ! मुझसे सब डरते हैं!", "میں جنگل کا راجا ہوں! مجھ سے سب ڈرتے ہیں!", "jump")],
          bg="park", trans="none", props=[s.P("banana", 0.5, size=0.07)], trees=[0.74])
    s.add([N("तभी झाड़ी हिली... सर्र सर्र!", "تبھی جھاڑی ہلی... سرر سرر!", who="mama", act="surprised"), cliff(1)],
          bg="park", props=[s.P("banana", 0.5, size=0.07)], trees=[0.74], sfx=[[0.4, "whoosh"], [1.2, "shock", 0.6]])


def park_2(s):
    s.add([N("झाड़ी के पीछे से एक काला सा साया हिला!", "جھاڑی کے پیچھے سے ایک کالا سا سایہ ہلا!", who="munna", act="surprised")],
          bg="park", trans="none", trees=[0.74], sfx=[[0.5, "shock", 0.6]])
    s.add([N("और जंगल का राजा... उछल के मुन्ना के पीछे छुप गया!", "اور جنگل کا راجا... اچھل کے منا کے پیچھے چھپ گیا!", who="mama", act="jump"),
           M("राजा जी! कहाँ गए?", "راجا جی! کہاں گئے؟", "laugh"), cliff(2)],
          bg="park", trees=[0.74], pos=[[[0, 0.45]], [[0, 0.6], [1.0, 0.3]]], acts={"mama": [[0, "jump"], [1.2, "shiver"]]}, sfx=[[0.6, "boing"]])


def park_3(s):
    pet = lambda **k: s.P("panda", 0.68, size=0.09, baby=True, **k)
    s.add([N("और झाड़ी से निकला... एक नन्हा सा पांडा!", "اور جھاڑی سے نکلا... ایک ننھا سا پانڈا!", who="munna", act="surprised"), ("panda", "hum hum!")],
          bg="park", trans="none", trees=[0.74], props=[pet()], sfx=[[0.3, "tada"]], fx=[[0.4, "stars", 0.68, 0.6]])
    s.add([N("वो भूखा था, और उसकी नज़र केले पे थी!", "وہ بھوکا تھا، اور اس کی نظر کیلے پہ تھی!", who="munna", act="laugh"), cliff(3)],
          bg="park", trees=[0.74], props=[pet(), s.P("banana", 0.55, size=0.07)])


def park_4(s):
    pet = lambda **k: s.P("panda", 0.66, size=0.09, baby=True, **k)
    s.add([K("म... मैं तो बस इसका टेस्ट ले रहा था!", "م... میں تو بس اس کا ٹیسٹ لے رہا تھا!", "shiver"),
           M("हाँ हाँ, राजा जी!", "ہاں ہاں، راجا جی!", "laugh")], bg="park", trans="none", trees=[0.74], props=[pet()])
    s.add([N("मुन्ना ने पांडा को केला दिया। पांडा ने मज़े से खाया!", "منا نے پانڈا کو کیلا دیا۔ پانڈا نے مزے سے کھایا!", who="munna", act="nod"),
           N("फिर सबने मिल के पिकनिक की!", "پھر سب نے مل کے پکنک کی!", who="mama", act="dance")],
          bg="park", trees=[0.74], props=[pet(), s.P("banana", 0.65, size=0.06, end=2.5)], fx=[[0.8, "hearts", 0.7, 0.5]], boost=True)
    s.add([N(*s.moral, who="munna", act="nod")], bg="park", trees=[0.74], props=[pet()], fx=[[0.3, "hearts", 0.5, 0.4]])


# ============================================================ 4. Jadui Pencil (trend: magic-drawing Shorts)
def pencil_1(s):
    s.add([N("मामा को सोफ़े के नीचे एक चमकती हुई पेंसिल मिली!", "ماما کو صوفے کے نیچے ایک چمکتی ہوئی پینسل ملی!", who="mama", act="surprised")],
          bg="living", trans="none", fx=[[0.5, "sparkles", 0.5, 0.5]], sfx=[[0.5, "twinkle"]])
    s.add([N("उसने हवा में आइसक्रीम बनाई... और आइसक्रीम सच में आ गई!", "اس نے ہوا میں آئس کریم بنائی... اور آئس کریم سچ میں آ گئی!", who="mama", act="jump"),
           M("वाह! जादुई पेंसिल!", "واہ! جادوئی پینسل!", "jump"), cliff(1)],
          bg="living", props=[s.P("ice_cream", 0.5, y=0.45, size=0.1, start=2.2, motion="float")], sfx=[[2.2, "tada"]], fx=[[2.2, "stars", 0.5, 0.45]])


def pencil_2(s):
    s.add([K("अब मैं बनाऊँगा... पहाड़ जितना बड़ा केक!", "اب میں بناؤں گا... پہاڑ جتنا بڑا کیک!", "laugh")], bg="living", trans="none")
    s.add([N("केक बड़ा होता गया... बड़ा... और बड़ा!", "کیک بڑا ہوتا گیا... بڑا... اور بڑا!", who="munna", act="surprised"),
           M("इतना बड़ा? ये तो गिरने वाला है!", "اتنا بڑا؟ یہ تو گرنے والا ہے!", "shake"), cliff(2)],
          bg="living", props=[s.P("cake", 0.5, size=0.06 + 0.06 * i, color="pink", start=0.3 + i * 0.9, end=1.2 + i * 0.9 if i < 3 else None) for i in range(4)],
          sfx=[[0.3 + i * 0.9, "boing"] for i in range(4)])


def pencil_3(s):
    s.add([N("धप्प! केक गिरा, और दोनों क्रीम में लथपथ!", "دھپ! کیک گرا، اور دونوں کریم میں لت پت!", who="mama", act="surprised"),
           M("हाहा! तुम तो क्रीम का भूत लग रहे हो!", "ہاہا! تم تو کریم کے بھوت لگ رہے ہو!", "laugh")],
          bg="living", trans="none", sfx=[[0.1, "drop"]], fx=[[0.2, "stars", 0.5, 0.5]])
    s.add([N("मामा ने धोने के लिए बादल बनाया... और घर में बारिश होने लगी!", "ماما نے دھونے کے لیے بادل بنایا... اور گھر میں بارش ہونے لگی!", who="mama", act="shiver"), cliff(3)],
          bg="rain", props=[s.P("cloud", 0.5, y=0.25, size=0.14, motion="float")], sfx=[[1.6, "shock", 0.6]])


def pencil_4(s):
    s.add([N("मुन्ना ने पेंसिल ली, और बनाया... एक हँसता हुआ सूरज!", "منا نے پینسل لی، اور بنایا... ایک ہنستا ہوا سورج!", who="munna", act="nod"),
           N("बारिश रुकी, और निकला इंद्रधनुष!", "بارش رکی، اور نکلی قوس قزح!", who="munna", act="jump")],
          bg="garden", trans="none", props=[s.P("sun_face", 0.25, y=0.22, size=0.1), s.P("rainbow", 0.6, y=0.3, size=0.18, start=2.4)],
          sfx=[[2.4, "tada"]], fx=[[2.4, "sparkles", 0.6, 0.3]])
    s.add([K("अगली बार... छोटा सा केक बनाऊँगा!", "اگلی بار... چھوٹا سا کیک بناؤں گا!", "laugh"),
           N("दोनों हँस पड़े!", "دونوں ہنس پڑے!", who="munna", act="laugh")], bg="garden", props=[s.P("cake", 0.5, size=0.06, color="pink")])
    s.add([N(*s.moral, who="munna", act="nod")], bg="garden", fx=[[0.3, "hearts", 0.5, 0.4]])


# ============================================================ 5. Chhupan Chhupai (hide and seek)
def hide_1(s):
    s.add([N("आज छुपन छुपाई! मुन्ना ने गिनती शुरू की: एक, दो, तीन...", "آج چھپن چھپائی! منا نے گنتی شروع کی: ایک، دو، تین...", who="munna", act="nod")],
          bg="living", trans="none")
    s.add([K("मैं ऐसी जगह छुपूँगा, कोई ढूँढ ही नहीं पाएगा!", "میں ایسی جگہ چھپوں گا، کوئی ڈھونڈ ہی نہیں پائے گا!", "laugh"),
           N("और मामा भाग गया!", "اور ماما بھاگ گیا!"), cliff(1)],
          bg="living", pos=[[[0, 0.4]], [[0, 0.6], [2.0, 0.62], [3.6, 1.25]]], acts={"mama": [[2.0, "walk"]]}, sfx=[[2.2, "whoosh"]])


def hide_2(s):
    s.add([M("आठ, नौ, दस! आ रही हूँ!", "آٹھ، نو، دس! آ رہی ہوں!", "jump"),
           N("पर्दे के पीछे? नहीं! बिस्तर के नीचे? नहीं!", "پردے کے پیچھے؟ نہیں! بستر کے نیچے؟ نہیں!", who="munna", act="shake")],
          who=["munna"], bg="bedroom", trans="none", props=[s.P("toybox", 0.66, size=0.13, color="orange")])
    s.add([M("मामा कहाँ गया? मामा!", "ماما کہاں گیا؟ ماما!", "sad"), cliff(2)], who=["munna"], bg="bedroom",
          props=[s.P("toybox", 0.66, size=0.13, color="orange")])


def hide_3(s):
    s.add([N("अब अम्मी और अब्बू भी ढूँढने लगे! पूरा घर छान मारा!", "اب امی اور ابو بھی ڈھونڈنے لگے! پورا گھر چھان مارا!", who="munna", act="surprised")],
          who=["munna"], bg="living", trans="none", sfx=[[0.6, "whoosh"]])
    s.add([N("तभी खिलौनों के डिब्बे से आवाज़ आई... ख़र्र... ख़र्र...", "تبھی کھلونوں کے ڈبے سے آواز آئی... خرر... خرر...", who="munna", act="surprised"), cliff(3)],
          who=["munna"], bg="bedroom", props=[s.P("toybox", 0.62, size=0.13, color="orange", motion="bounce")], sfx=[[0.4, "shock", 0.7]])


def hide_4(s):
    s.add([N("डिब्बा खुला, और अंदर मामा मज़े से सो रहा था!", "ڈبہ کھلا، اور اندر ماما مزے سے سو رہا تھا!", who="mama", act="sleep"),
           K("क्या... मैं जीत गया?", "کیا... میں جیت گیا؟", "surprised"),
           M("हाँ, सोने के चैंपियन!", "ہاں، سونے کے چیمپئن!", "laugh")],
          bg="bedroom", trans="none", props=[s.P("toybox", 0.66, size=0.13, color="orange")], fx=[[0.5, "stars", 0.5, 0.4]])
    s.add([N("सब हँस पड़े!", "سب ہنس پڑے!", who="mama", act="laugh"), N(*s.moral, who="munna", act="nod")], bg="bedroom",
          fx=[[0.3, "hearts", 0.5, 0.4]])


# ============================================================ 6. Billi Ka Badla (the cat gets even, funny)
def cat_1(s):
    cat = s.P("cat", 0.66, size=0.08, baby=True)
    s.add([N("एक नन्ही बिल्ली अपनी गेंद से खेल रही थी।", "ایک ننھی بلی اپنی گیند سے کھیل رہی تھی۔", who="munna", act="laugh"), ("cat", "meow!")],
          bg="garden", trans="none", props=[cat, s.P("ball", 0.55, size=0.05, color="red", motion="bounce")])
    s.add([N("मामा ने शरारत में गेंद छीन ली!", "ماما نے شرارت میں گیند چھین لی!", who="mama", act="laugh"),
           M("मामा! उसे तंग मत करो!", "ماما! اسے تنگ مت کرو!", "shake"), cliff(1)],
          bg="garden", props=[cat, s.P("ball", 0.4, size=0.05, color="red", held_by="mama")], sfx=[[0.6, "whoosh"]])


def cat_2(s):
    s.add([N("थोड़ी देर बाद, मामा की आइसक्रीम ग़ायब!", "تھوڑی دیر بعد، ماما کی آئس کریم غائب!", who="mama", act="surprised")],
          bg="living", trans="none", props=[s.P("ice_cream", 0.6, size=0.08, end=1.2)], sfx=[[1.2, "shock", 0.7]])
    s.add([K("और मेरे जूते भी कहाँ गए?", "اور میرے جوتے بھی کہاں گئے؟", "sad"),
           M("लगता है किसी ने बदला लिया है!", "لگتا ہے کسی نے بدلہ لیا ہے!", "laugh"), cliff(2)], bg="living")


def cat_3(s):
    s.add([N("दोनों ने सोफ़े के पीछे देखा...", "دونوں نے صوفے کے پیچھے دیکھا...", who="munna", act="nod"),
           N("बिल्ली मज़े से आइसक्रीम चाट रही थी!", "بلی مزے سے آئس کریم چاٹ رہی تھی!", who="munna", act="laugh"), ("cat", "meow!")],
          bg="living", trans="none", props=[s.P("cat", 0.64, size=0.08, baby=True), s.P("ice_cream", 0.56, size=0.06)], sfx=[[1.6, "tada"]])
    s.add([K("मेरी आइसक्रीम!", "میری آئس کریم!", "sad"), cliff(3)], bg="living", props=[s.P("cat", 0.64, size=0.08, baby=True)])


def cat_4(s):
    s.add([N("मामा ने बिल्ली को गेंद लौटाई, और बोला,", "ماما نے بلی کو گیند لوٹائی، اور بولا،", who="mama", act="nod"),
           K("सॉरी छोटी!", "سوری چھوٹی!", "sad"), ("cat", "meow meow!")],
          bg="living", trans="none", props=[s.P("cat", 0.64, size=0.08, baby=True), s.P("ball", 0.55, size=0.05, color="red", motion="bounce")])
    s.add([N("और बिल्ली ने मामा के जूते लौटा दिए! अब दोनों पक्के दोस्त!", "اور بلی نے ماما کے جوتے لوٹا دیے! اب دونوں پکے دوست!", who="munna", act="clap")],
          bg="living", props=[s.P("cat", 0.64, size=0.08, baby=True)], fx=[[0.6, "hearts", 0.6, 0.5]], boost=True)
    s.add([N(*s.moral, who="munna", act="nod")], bg="living", fx=[[0.3, "hearts", 0.5, 0.4]])


# ============================================================ the series
# id: title (roman, hi, ur), thumb word, category, moral (hi, ur), the prop the tags/description talk about, parts
SERIES = {
    "school_bhoot": dict(
        title=("Raat Ko School Mein Bhoot!", "रात को स्कूल में भूत!", "رات کو اسکول میں بھوت!"), thumb="BHOOT?!", category="funny-ghost",
        moral=("बिना सोचे समझे किसी भी चीज़ से डरना नहीं चाहिए!", "بغیر سوچے سمجھے کسی بھی چیز سے ڈرنا نہیں چاہیے!"),
        hooks=[("रुको! आज रात कुछ डरावना होने वाला है!", "رکو! آج رات کچھ ڈراؤنا ہونے والا ہے!"),
               ("पार्ट 2! भूत पकड़ने चले मुन्ना और मामा!", "پارٹ 2! بھوت پکڑنے چلے منا اور ماما!"),
               ("पार्ट 3! सफ़ेद साया पास आ गया!", "پارٹ 3! سفید سایہ پاس آ گیا!"),
               ("पार्ट 4! भूत जाग गया!", "پارٹ 4! بھوت جاگ گیا!")],
        thing="star", parts=[school_1, school_2, school_3, school_4]),
    "cake_chor": dict(
        title=("Cake Kisne Khaya?", "केक किसने खाया?", "کیک کس نے کھایا؟"), thumb="CHOR KAUN?", category="funny-mystery",
        moral=("ग़लती हो जाए, तो सच बोलो और सॉरी कहो!", "غلطی ہو جائے، تو سچ بولو اور سوری کہو!"),
        hooks=[("रुको! अम्मी का केक ग़ायब हो गया!", "رکو! امی کا کیک غائب ہو گیا!"),
               ("पार्ट 2! जासूस मामा की तलाश!", "پارٹ 2! جاسوس ماما کی تلاش!"),
               ("पार्ट 3! टुकड़े कहाँ ले गए?", "پارٹ 3! ٹکڑے کہاں لے گئے؟"),
               ("पार्ट 4! असली चोर पकड़ा गया!", "پارٹ 4! اصلی چور پکڑا گیا!")],
        thing="cake", parts=[cake_1, cake_2, cake_3, cake_4]),
    "park_bhalu": dict(
        title=("Park Mein Kaun Chhupa Hai?", "पार्क में कौन छुपा है?", "پارک میں کون چھپا ہے؟"), thumb="KAUN HAI?!", category="funny-animals",
        moral=("जानवरों से डरो नहीं, प्यार करो, और अपना खाना बाँटो!", "جانوروں سے ڈرو نہیں، پیار کرو، اور اپنا کھانا بانٹو!"),
        hooks=[("रुको! पार्क में कोई छुपा है!", "رکو! پارک میں کوئی چھپا ہے!"),
               ("पार्ट 2! झाड़ी में कौन है?", "پارٹ 2! جھاڑی میں کون ہے؟"),
               ("पार्ट 3! साया सामने आ गया!", "پارٹ 3! سایہ سامنے آ گیا!"),
               ("पार्ट 4! जंगल का डरपोक राजा!", "پارٹ 4! جنگل کا ڈرپوک راجا!")],
        thing="banana", parts=[park_1, park_2, park_3, park_4]),
    "jadui_pencil": dict(
        title=("Jadui Pencil!", "जादुई पेंसिल!", "جادوئی پینسل!"), thumb="JADU!", category="funny-magic",
        moral=("जादू हो या न हो, हर काम सोच समझ के करो!", "جادو ہو یا نہ ہو، ہر کام سوچ سمجھ کے کرو!"),
        hooks=[("रुको! ये पेंसिल जादुई है!", "رکو! یہ پینسل جادوئی ہے!"),
               ("पार्ट 2! सबसे बड़ा केक!", "پارٹ 2! سب سے بڑا کیک!"),
               ("पार्ट 3! धप्प! केक गिर गया!", "پارٹ 3! دھپ! کیک گر گیا!"),
               ("पार्ट 4! घर में बारिश!", "پارٹ 4! گھر میں بارش!")],
        thing="cake", parts=[pencil_1, pencil_2, pencil_3, pencil_4]),
    "chhupan": dict(
        title=("Mama Kahan Chhupa?", "मामा कहाँ छुपा?", "ماما کہاں چھپا؟"), thumb="KAHAN HAI?", category="funny-game",
        moral=("खेल में ऐसी जगह मत छुपो जहाँ से निकल न सको, और बड़ों को बताओ!", "کھیل میں ایسی جگہ مت چھپو جہاں سے نکل نہ سکو، اور بڑوں کو بتاؤ!"),
        hooks=[("रुको! आज का खेल, छुपन छुपाई!", "رکو! آج کا کھیل، چھپن چھپائی!"),
               ("पार्ट 2! मामा कहाँ गया?", "پارٹ 2! ماما کہاں گیا؟"),
               ("पार्ट 3! डिब्बे से आवाज़!", "پارٹ 3! ڈبے سے آواز!"),
               ("पार्ट 4! मिल गया मामा!", "پارٹ 4! مل گیا ماما!")],
        thing="toybox", parts=[hide_1, hide_2, hide_3, hide_4]),
    "billi_badla": dict(
        title=("Billi Ka Badla!", "बिल्ली का बदला!", "بلی کا بدلہ!"), thumb="BADLA!", category="funny-animals",
        moral=("जानवरों को तंग मत करो, उनसे दोस्ती करो!", "جانوروں کو تنگ مت کرو، ان سے دوستی کرو!"),
        hooks=[("रुको! मामा ने बिल्ली को तंग किया!", "رکو! ماما نے بلی کو تنگ کیا!"),
               ("पार्ट 2! आइसक्रीम ग़ायब!", "پارٹ 2! آئس کریم غائب!"),
               ("पार्ट 3! चोर मिल गया!", "پارٹ 3! چور مل گیا!"),
               ("पार्ट 4! बिल्ली का बदला!", "پارٹ 4! بلی کا بدلہ!")],
        thing="ice_cream", parts=[cat_1, cat_2, cat_3, cat_4]),
}
ORDER = ["school_bhoot", "cake_chor", "jadui_pencil", "park_bhalu", "chhupan", "billi_badla"]


def build(s, sid, n):
    """Fill Story s with Part n (1-based) of series sid."""
    d = SERIES[sid]
    ro, hi, ur = d["title"]
    s.category = d["category"]
    s.moral = d["moral"]
    s.series = dict(id=sid, part=n, parts=len(d["parts"]), title=dict(roman=ro, hi=hi, ur=ur))
    s.title = dict(roman=f"{ro} Part {n}", hi=f"{hi} पार्ट {n}", ur=f"{ur} پارٹ {n}", thumb=f"PART {n}: {d['thumb']}")
    s.hook_say = d["hooks"][n - 1]
    d["parts"][n - 1](s)
