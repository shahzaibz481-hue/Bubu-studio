"""Everyday words for the narration, and the rule for a strong first line. Zaib: the narrator has to talk like people talk every day."""
from __future__ import annotations

import re

# Written or stiff words, and what people say instead.
STIFF = dict(x.split("=") for x in """آغاز=شروع;سلطنت=empire یا حکومت;عظیم=بہت بڑا;منتخب=چنا;طویل=لمبا;درجہ حرارت=temperature;ماہرین=experts;انتہائی=بہت;بحرِ ہند=Indian Ocean;بحر ہند=Indian Ocean;دو تہائی=آدھے سے زیادہ (صرف اگر facts میں دونوں ہوں) یا تین میں سے دو حصے;ساحل=سمندر کا کنارہ;مقام=جگہ;نیز=اور;چنانچہ=اس لیے;تاہم=لیکن;مزید=اور;دریافت=ڈھونڈا;وسیع=بڑا;آمدنی=کمائی;ہلاک=مارے گئے;محض=صرف;مصنوعات=products;صارفین=customers;بعد ازاں=پھر;زیرِ آب=پانی کے نیچے;اختتام=آخر;حکمتِ عملی=plan;حکمت عملی=plan;سرمایہ کاری=پیسہ لگایا;قبل مسیح=سال پہلے کا حساب (صرف facts سے);متعدد=کئی;بالآخر=آخر کار;رہائشی=رہنے والے;تعمیر=بنایا;قیام=شروع;ایجاد کردہ=بنایا ہوا;موجودہ=آج کا;بنیادی طور پر=اصل میں;نتیجتاً=اس لیے;علاوہ ازیں=اور;سطح=اوپر کا حصہ یا level;دورانیہ=وقت;قیمتی=مہنگا""".split(";"))
STIFF_WORD = re.compile(r"(?<![\u0600-\u06ff])(" + "|".join(sorted(map(re.escape, STIFF), key=len, reverse=True)) + r")(?![\u0600-\u06ff])")
WEAK_START = re.compile(r"^\W*((it (was|is) (an? )?(early |late |quiet |normal |ordinary |cold |warm )*(evening|morning|night|noon|afternoon|day|summer|winter))\b|(on |in |by |it was |it is )?(the )?(\d|january|february|march|april|may \d|june|july|august|september|october|november|december|(monday|tuesday|wednesday|thursday|friday|saturday|sunday)\b)|(this|the|our|today'?s) (story|film|video|documentary)|do you know (about|how|that)\b|have you (ever )?heard|welcome|hello|let'?s|today we)", re.I)


def stiff(ur: str) -> str:
    """What to say instead of the first stiff word of the line, or nothing."""
    m = STIFF_WORD.search(ur); return f"{m[1]} is a written word; say {STIFF[m[1]]}" if m else ""


def weak_hook(line: dict[str, str]) -> str:
    """The first sentence of a film or Short has to stop the thumb: the surprise first, the date later."""
    if WEAK_START.match(line["en"]): return "a weak beginning; open with the most surprising thing itself, the date and the place come later"
    first = re.split(r"[۔؟!]", line["ur"])[0].split(); return "too long for a beginning; at most 16 words in the first sentence" if len(first) > 18 else ""
