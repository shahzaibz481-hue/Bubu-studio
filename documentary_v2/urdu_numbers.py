"""Digits to spoken Urdu: 1995 -> انیس سو پچانوے. The writer often leaves digits; turning them into words needs no model."""
from __future__ import annotations

import re

WORDS = ("صفر ایک دو تین چار پانچ چھ سات آٹھ نو دس گیارہ بارہ تیرہ چودہ پندرہ سولہ سترہ اٹھارہ انیس "
         "بیس اکیس بائیس تئیس چوبیس پچیس چھبیس ستائیس اٹھائیس انتیس تیس اکتیس بتیس تینتیس چونتیس پینتیس چھتیس سینتیس اڑتیس انتالیس "
         "چالیس اکتالیس بیالیس تینتالیس چوالیس پینتالیس چھیالیس سینتالیس اڑتالیس انچاس پچاس اکاون باون ترپن چون پچپن چھپن ستاون اٹھاون انسٹھ "
         "ساٹھ اکسٹھ باسٹھ تریسٹھ چونسٹھ پینسٹھ چھیاسٹھ سڑسٹھ اڑسٹھ انہتر ستر اکہتر بہتر تہتر چوہتر پچہتر چھہتر ستتر اٹھہتر اناسی "
         "اسی اکیاسی بیاسی تراسی چوراسی پچاسی چھیاسی ستاسی اٹھاسی نواسی نوے اکانوے بانوے ترانوے چورانوے پچانوے چھیانوے ستانوے اٹھانوے ننانوے").split()
SCALES = ((10 ** 11, "کھرب"), (10 ** 9, "ارب"), (10 ** 7, "کروڑ"), (10 ** 5, "لاکھ"), (1000, "ہزار"), (100, "سو"))
NUMBER = r"\d+(?:,\d+)*(?:\.\d+)?"
SIZE = r"(?:\s*(?:hundred|thousand|million|billion|trillion|سو|ہزار|لاکھ|کروڑ|ارب|کھرب|ملین|بلین|ٹریلین)\b)?"
MONEY = {"$": "ڈالر", "€": "یورو", "£": "پاؤنڈ"}
ASCII = str.maketrans("۰۱۲۳۴۵۶۷۸۹٠١٢٣٤٥٦٧٨٩٪", "01234567890123456789%")


def whole(n: int) -> str:
    for size, name in SCALES:
        if n >= size: return f"{whole(n // size)} {name}" + (f" {whole(n % size)}" if n % size else "")
    return WORDS[n]


def say(number: str) -> str:
    """'1,995.5', or a year such as '1995' (four digits without a comma are said in hundreds)."""
    left, _, right = number.replace(",", "").partition("."); n = int(left)
    text = whole(n // 100) + " سو" + (f" {whole(n % 100)}" if n % 100 else "") if re.fullmatch(r"1[1-9]\d\d", number) else whole(n)
    return text + (" پوائنٹ " + " ".join(WORDS[int(d)] for d in right) if right else "")


def spoken(text: str) -> str:
    """The sentence with every number in words, currency and percent after the number as people say them."""
    t = text.translate(ASCII)
    t = re.sub(rf"([$€£])\s*({NUMBER}{SIZE})", lambda m: f"{m[2]} {MONEY[m[1]]}", t)
    t = re.sub(rf"({NUMBER})\s*%", r"\1 فیصد", t)
    t = re.sub(rf"({NUMBER})\s*[-–]\s*(?={NUMBER})", r"\1 سے ", t)
    t = re.sub(r"(?<=[A-Za-z])-?(?=\d)", " ", t)
    t = re.sub(NUMBER, lambda m: say(m[0]), t)
    return re.sub(r"(?<=[\u0600-\u06ff])(?=[A-Za-z])", " ", t)
