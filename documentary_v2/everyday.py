"""Everyday words for the narration, and the rule for a strong first line. Zaib: the narrator has to talk like people talk every day."""
from __future__ import annotations

import re
from typing import Any

# Written or stiff words, and what people say instead.
STIFF = dict(x.split("=") for x in """آغاز=شروع;سلطنت=empire یا حکومت;عظیم=بہت بڑا;منتخب=چنا;طویل=لمبا;درجہ حرارت=temperature;ماہرین=experts;انتہائی=بہت;بحرِ ہند=Indian Ocean;بحر ہند=Indian Ocean;دو تہائی=آدھے سے زیادہ (صرف اگر facts میں دونوں ہوں) یا تین میں سے دو حصے;ساحل=سمندر کا کنارہ;مقام=جگہ;نیز=اور;چنانچہ=اس لیے;تاہم=لیکن;مزید=اور;دریافت=ڈھونڈا;وسیع=بڑا;آمدنی=کمائی;ہلاک=مارے گئے;محض=صرف;مصنوعات=products;صارفین=customers;بعد ازاں=پھر;زیرِ آب=پانی کے نیچے;اختتام=آخر;حکمتِ عملی=plan;حکمت عملی=plan;سرمایہ کاری=پیسہ لگایا;قبل مسیح=سال پہلے کا حساب (صرف facts سے);متعدد=کئی;بالآخر=آخر کار;رہائشی=رہنے والے;تعمیر=بنایا;قیام=شروع;ایجاد کردہ=بنایا ہوا;موجودہ=آج کا;بنیادی طور پر=اصل میں;نتیجتاً=اس لیے;علاوہ ازیں=اور;سطح=اوپر کا حصہ یا level;دورانیہ=وقت;قیمتی=مہنگا""".split(";"))
STIFF_WORD = re.compile(r"(?<![\u0600-\u06ff])(" + "|".join(sorted(map(re.escape, STIFF), key=len, reverse=True)) + r")(?![\u0600-\u06ff])")
WEAK_START = re.compile(r"^\W*((it (was|is) (an? )?(early |late |quiet |normal |ordinary |cold |warm )*(evening|morning|night|noon|afternoon|day|summer|winter))\b|(on |in |by |it was |it is )?(the )?(\d|january|february|march|april|may \d|june|july|august|september|october|november|december|(monday|tuesday|wednesday|thursday|friday|saturday|sunday)\b)|(this|the|our|today'?s) (story|film|video|documentary)|do you know (about|how|that)\b|have you (ever )?heard|welcome|hello|let'?s|today we)", re.I)


def stiff(ur: str) -> str:
    """What to say instead of the first stiff word of the line, or nothing."""
    m = STIFF_WORD.search(ur); return f"{m[1]} is a written word; say {STIFF[m[1]]}" if m else ""


# Zaib, 31 December 2026: the hook starts inside the event and never tells that all went well ("tape and cardboard saved three men" did).
ENDING_TOLD = re.compile(r"\b(saved|survived|rescued|alive|unhurt|came (back )?home|got home|reached home|got out|landed (?!on the moon)|made it (back|down|home))\b", re.I)


def weak_hook(line: dict[str, str]) -> str:
    """The first sentence of a film or Short has to stop the thumb: the surprise first, the date later."""
    if WEAK_START.match(line["en"]): return "a weak beginning; open with the most surprising thing itself, the date and the place come later"
    if "?" not in line["en"] and ENDING_TOLD.search(line["en"]): return "it gives the ending away; show the danger and leave open how it ends"
    if len(line["en"].split()) < 4: return "too short to create a clear story hook; use at least 4 plain words"          # the whole line: "He vanished. Nobody saw it." is a strong beginning
    first = re.split(r"[۔؟!]", line["ur"])[0].split()
    return "too long for a beginning; at most 16 words in the first sentence" if len(first) > 18 else ""


# What people in Pakistan really say. Zaib, 30 December 2026: "paper" and not "kaghaz", "passengers" and not "musafir".
# Urdu forms | English as it is written in the Urdu line | Devanagari forms | English as the voice reads it. Only words whose English twin has the same gender, so that the rest of the sentence stays right.
SAID = [tuple(x.split("|")) for x in """ایک مسافر|ایک passenger|एक मुसाफ़िर|एक पैसेंजर
ایک مزدور|ایک worker|एक मज़दूर|एक वर्कर
مسافر جہاز|passenger جہاز|मुसाफ़िर जहाज़|पैसेंजर जहाज़
خفیہ کاغذ|secret papers|ख़ुफ़िया काग़ज़|सीक्रेट पेपर्स
پرانے کاغذ|پرانے papers|पुराने काग़ज़|पुराने पेपर्स
ایجاد کیا|invent کیا|ईजाद किया|इन्वेंट किया
ایجاد|invention|ईजाद|इन्वेंशन
کاغذ|paper|काग़ज़|पेपर
کاغذوں|papers|काग़ज़ों|पेपर्स
کاغذات|papers|काग़ज़ात|पेपर्स
مسافروں|passengers|मुसाफ़िरों|पैसेंजर्स
مسافر|passengers|मुसाफ़िर|पैसेंजर्स
تصویر|picture|तस्वीर|पिक्चर
تصویریں,تصویروں|pictures|तस्वीरें,तस्वीरों|पिक्चर्स
کشتی|boat|कश्ती|बोट
کشتیاں,کشتیوں|boats|कश्तियाँ,कश्तियों|बोट्स
پیغام|message|पैग़ाम|मैसेज
پیغامات|messages|पैग़ामात|मैसेजेज़
خط|letter|ख़त|लेटर
صفحہ,صفحے|page|सफ़हा,सफ़हे|पेज
صفحوں|pages|सफ़हों|पेजेज़
افسر|officer|अफ़सर|ऑफ़िसर
افسروں|officers|अफ़सरों|ऑफ़िसर्स
حکومت|government|हुकूमत|गवर्नमेंट
دوربین|telescope|दूरबीन|टेलीस्कोप
دوربینوں,دوربینیں|telescopes|दूरबीनों,दूरबीनें|टेलीस्कोप्स
زلزلہ,زلزلے|earthquake|ज़लज़ला,ज़लज़ले|अर्थक्वेक
سراغ|clue|सुराग़|क्लू
کپتان|captain|कप्तान|कैप्टन
تاجر|trader|ताजिर|ट्रेडर
تاجروں|traders|ताजिरों|ट्रेडर्स
مزدوروں|workers|मज़दूरों|वर्कर्स
مزدور|workers|मज़दूर|वर्कर्स
درخواست|request|दरख़्वास्त|रिक्वेस्ट
عمارت|building|इमारत|बिल्डिंग
عمارتیں,عمارتوں|buildings|इमारतें,इमारतों|बिल्डिंग्स
نقلی|fake|नक़ली|फ़ेक
نقشہ,نقشے|map|नक़्शा,नक़्शे|मैप
وزن|weight|वज़न|वेट
اونچائی|height|ऊँचाई|हाइट
مشہور|famous|मशहूर|फ़ेमस
محسوس|feel|महसूस|फ़ील
کاروبار|business|कारोबार|बिज़नेस
سوراخ|hole|सुराख़|होल
عملہ,عملے|crew|अमला,अमले|क्रू
بندوق|gun|बंदूक़|गन
لکیر|line|लकीर|लाइन
لکیریں,لکیروں|lines|लकीरें,लकीरों|लाइन्स
استعمال|use|इस्तेमाल|यूज़
اصول|rule|उसूल|रूल
خفیہ|secret|ख़ुफ़िया|सीक्रेट
دائرہ,دائرے|circle|दायरा,दायरे|सर्कल
امتحان|test|इम्तिहान|टेस्ट
غار|cave|ग़ार|केव
غاروں|caves|ग़ारों|केव्ज़
ہسپتال|hospital|अस्पताल|हॉस्पिटल
رفتار|speed|रफ़्तार|स्पीड
دھات|metal|धात|मेटल
قدرتی|natural|क़ुदरती|नेचुरल
سائنسدان,سائنس دان|scientists|साइंसदान|साइंटिस्ट्स
جزیرہ,جزیرے|island|जज़ीरा,जज़ीरे|आइलैंड
ماہرین|experts|माहिरीन|एक्सपर्ट्स
میز|table|मेज़|टेबल
چوکور|square|चौकोर|स्क्वेयर
خواب|dream|ख़्वाब|ड्रीम
تحقیق|research|तहक़ीक़|रिसर्च""".splitlines()]
_one = lambda s: s.replace("क़", "क़").replace("ख़", "ख़").replace("ग़", "ग़").replace("ज़", "ज़").replace("ड़", "ड़").replace("ढ़", "ढ़").replace("फ़", "फ़")
_any = lambda forms, letters: re.compile(rf"(?<![{letters}])(?:" + "|".join(map(re.escape, sorted(forms.split(","), key=len, reverse=True))) + rf")(?![{letters}])")
SAID_RULES = [(_any(u, "\u0620-\u065f\u066e-\u06d3"), en, _any(_one(h), "\u0900-\u0963\u0966-\u097f"), voice) for u, en, h, voice in SAID]


def mixed(line: dict[str, Any]) -> dict[str, Any]:
    """The line the way people talk, with their English words. Both spellings of the line change together or not at all, because the voice reads one and the captions follow the other."""
    ur, hi = line.get("ur", ""), _one(line.get("hi", "")); before = hi
    for u, en, h, voice in SAID_RULES:
        n = len(u.findall(ur))
        if n and (not hi or len(h.findall(hi)) == n): ur, hi = u.sub(en, ur), h.sub(voice, hi)
    return line if ur == line.get("ur", "") else {**line, "ur": ur, **({"hi": hi} if hi != before else {})}


def mixed_pack(pack: dict[str, Any]) -> dict[str, Any]:
    """A whole script with everyday words in every line; facts, titles, English lines and scenes stay as they are."""
    return {**pack, **{k: [{**part, "lines": [mixed(x) for x in part["lines"]]} for part in pack[k]] for k in ("chapters", "shorts") if k in pack}}
