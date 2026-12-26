"""What the voice is given to read, so that it says each word the way people in Pakistan say it.

Every spelling here was measured: the word was spoken by the studio's voice and a phoneme recogniser wrote down what it
heard ("company" came out as "kamtni", انیس as "anees"). Only words that sounded clearly better in the new spelling are
listed. Scripts, subtitles and titles keep the normal spelling; only the voice sees this one.
"""
from __future__ import annotations

import re

ENGLISH = dict(x.split("=") for x in """company=کم پنی;companies=کمپنیز;market=مارکیٹ;interested=انٹریسٹڈ;research=ریسرچ;researchers=ریسرچرز;share=شیئر;shares=شیئرز;shareholders=شیئر ہولڈرز
radar=ریڈار;gravity=گریویٹی;telescope=ٹیلی اسکوپ;bath=باتھ;universe=یونیورس;light-years=لائٹ ایئرز;captain=کیپٹین;satellite=سیٹلائٹ;scientists=سائنٹسٹس;island=آئی لینڈ;islands=آئی لینڈز
tsunami=سونامی;murder=مرڈر;profit=پرافٹ;order=آرڈر;indonesia=انڈونیشیا;underwater=انڈر واٹر;fuel=فیول;business=بزنس;kitchen=کچن;competition=کمپٹیشن;data=ڈیٹا;covered=کورڈ;plan=پلان;gratia=گریشیا
russia=رشیا;entry=انٹری;brigade=بریگیڈ;short=شارٹ;orbit=آربٹ;york=یارک;normal=نارمل;georgia=جارجیا;europe=یورپ;record=ریکارڈ;camera=کیمرا;history=ہسٹری;officer=آفیسر;voc=وی او سی;nasa=ناسا;planet=پلینٹ
size=سائز;final=فائنل;central=سینٹرل;indian=انڈین;corruption=کرپشن;president=پریزیڈنٹ;pyramid=پیرامڈ;pyramids=پیرامڈز;airport=ایئرپورٹ;explorer=ایکسپلورر;export=ایکسپورٹ;transport=ٹرانسپورٹ;internet=انٹرنیٹ
earthquake=ارتھ کوئیک;desert=ڈیزرٹ;virus=وائرس;london=لندن;products=پروڈکٹس;trillion=ٹریلین;empire=ایمپائر;kilometer=کلومیٹر;airplane=ایئرپلین;north=نارتھ;storm=اسٹارم;report=رپورٹ;important=امپورٹنٹ;mohenjo-daro=موہنجو دڑو""".replace("\n", ";").split(";"))
WORD = re.compile(r"[A-Za-z]+(?:-[A-Za-z]+)*")
EIGHTY = re.compile(r"(?<=سو )اسی(?![\u0600-\u06ff])|(?<![\u0600-\u06ff])اسی(?= (?:ہزار|لاکھ|کروڑ|ارب|فیصد|کلومیٹر|میٹر|فٹ|سال|دن|لوگ|کلو|ٹن|ملین|بلین|ڈالر|million|billion|percent|سے زیادہ))")   # otherwise the word is "isi", this very one
URDU = ((re.compile(r"(?<![\u0600-\u06ff])انیس(?![\u0600-\u06ff])"), "اُن نِیس"), (EIGHTY, "assi"), (re.compile(r"(?<![\u0600-\u06ff])چون(?![\u0600-\u06ff])"), "چوون"))


def for_voice(text: str) -> str:
    t = WORD.sub(lambda m: ENGLISH.get(m[0].lower(), m[0]), text)
    for pattern, spelling in URDU: t = pattern.sub(spelling, t)
    return t
