"""Digits to spoken Urdu: 1995 -> انیس سو پچانوے. The writer often leaves digits; turning them into words needs no model."""
from __future__ import annotations

import re
from decimal import Decimal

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


MONTHS = dict(zip("january february march april may june july august september october november december".split(), "جنوری فروری مارچ اپریل مئی جون جولائی اگست ستمبر اکتوبر نومبر دسمبر".split()))
BIG = {"million": 10 ** 6, "ملین": 10 ** 6, "billion": 10 ** 9, "بلین": 10 ** 9, "ارب": 10 ** 9, "trillion": 10 ** 12, "ٹریلین": 10 ** 12}


def _counted(m: re.Match) -> str:
    """22.7 billion -> بائیس ارب ستر کروڑ, as people in Pakistan count."""
    n = round(Decimal(m[1].replace(",", "")) * BIG[m[2].lower()]); return whole(n) if n % 1000 == 0 and n < 10 ** 13 else m[0]


def spoken(text: str) -> str:
    """The sentence with every number in words, currency and percent after the number as people say them."""
    t = text.translate(ASCII)
    t = re.sub(r"(\d+)\s*(?:st|nd|rd|th)\s+century", r"\1ویں صدی", t, flags=re.I)
    t = re.sub(r"\b(" + "|".join(MONTHS) + r")\b", lambda m: m[0] if m[0] == "may" else MONTHS[m[0].lower()], t, flags=re.I)
    t = re.sub(rf"([$€£])\s*({NUMBER}{SIZE})", lambda m: f"{m[2]} {MONEY[m[1]]}", t)
    t = re.sub(rf"({NUMBER})\s*%", r"\1 فیصد", t)
    t = re.sub(rf"({NUMBER})\s*[-–]\s*(?={NUMBER})", r"\1 سے ", t)
    t = re.sub(rf"({NUMBER})\s*({'|'.join(BIG)})\b", _counted, t, flags=re.I)
    t = re.sub(r"(?<=[A-Za-z])-?(?=\d)", " ", t)
    t = re.sub(NUMBER, lambda m: say(m[0]), t)
    return re.sub(r"(?<=[\u0600-\u06ff])(?=[A-Za-z])", " ", t)


# Number words that cannot be anything else; "ایک", "دو" or "ستر" have other meanings and are left alone.
_WRITTEN = re.compile(r"(?<!\w)(?:" + "|".join(w for w in WORDS[11:] if w not in ("ستر", "نوے", "سولہ", "اسی", "تیس")) + r"|پوائنٹ|point|hundred|thousand|thirteen|fourteen|fifteen|sixteen|seventeen|eighteen|nineteen|twenty|thirty|forty|fifty|sixty|seventy|eighty|ninety)(?!\w)", re.I)
_SAME = ((r"\bbillion", r"(?<![^\W\d_])(?:ارب|بلین|billion)"), (r"\bmillion", r"ملین|million"), (r"\btrillion", r"ٹریلین|trillion"))


def differs(ur: str, en: str) -> str:
    """Why the numbers of the Urdu line are not those of the English one, or nothing. The writer gives digits; `spoken` turns them into words."""
    found = lambda t: sorted(n.replace(",", "") for n in re.findall(NUMBER, t.translate(ASCII)))
    if m := _WRITTEN.search(ur): return f"ur has the number word '{m[0]}'; write that number in digits, as in en"
    if set(found(ur)) != set(found(en)): return f"the numbers differ: ur has {found(ur) or 'none'}, en has {found(en) or 'none'}; use the same digits in both"
    for size, words in _SAME:
        if bool(re.search(size, en, re.I)) != bool(re.search(words, ur, re.I)): return "ur and en must use the same size word (billion = ارب, million = million)"
    return "use the same size word as en, not لاکھ or کروڑ" if re.search(r"\d\s*(?:لاکھ|کروڑ|کھرب)", ur.translate(ASCII)) else ""
