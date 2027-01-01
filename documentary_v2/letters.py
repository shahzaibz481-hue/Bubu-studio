"""The same spoken words in Urdu letters, made from their Devanagari spelling by rule: no guessing model, so both always say the same.

Devanagari writes every vowel, Urdu does not, so this way round nothing has to be invented. How a word is really spelt (which z, which s) is learnt
from the scripts written by hand (`learn`); a word that none of them has is spelt by its sounds.
"""
from __future__ import annotations

import collections
import functools
import json
import re
import unicodedata
from pathlib import Path

FIRM = {"ख़ौफ़नाक": "خوفناک", "खौफनाक": "خوفناک", "ख़ौफनाक": "خوفناک", "सबसे": "سب سے", "सबको": "سب کو", "सबका": "سب کا", "सबकी": "سب کی", "सबके": "سب کے", "सबने": "سب نے", "ज़्यादातर": "زیادہ تر", "छानबीन": "چھان بین", "ज़िम्मेदार": "ذمہ دار", "ज़िम्मेदारी": "ذمہ داری", "तादाद": "تعداد", "वादा": "وعدہ", "वादे": "وعدے", "ख़ुदकुशी": "خودکشی", "लापता": "لاپتہ", "इस्तीफ़ा": "استعفیٰ", "इस्तीफ़े": "استعفے", "झूठा": "جھوٹا", "झूठे": "جھوٹے", "झूठी": "جھوٹی", "चाहिए": "چاہیے", "शाहजहां": "شاہجہاں", "शाहजहाँ": "شاہجہاں", "हैरानी": "حیرانی", "जमा": "جمع", "इल्म": "علم", "शुरुआती": "شروعاتی", "हवाई": "ہوائی", "एकदम": "ایک دم", "जिन्होंने": "جنہوں نے", "जिन्होनें": "جنہوں نے", "किन्होंने": "کنہوں نے"}      # one script says Hawaii, the islands, which the writer spells in Latin letters
SPELT = {"उन्होंने": "انہوں نے", "इन्होंने": "انہوں نے", "नज़रअंदाज़": "نظر انداز"} | dict(x.split("=") for x in """इस्तेमाल=استعمال फ़ेल=فیل फ़सल=فصل फ़सलें=فصلیں फ़सलों=فصلوں ख़ौफ़=خوف शेख़ी=شیخی अफ़रा=افرا तफ़री=تفری बेरुख़ी=بے‌رخی असलियत=اصلیت सुझाव=سجھاؤ मसला=مسئلہ मसले=مسئلے बजाय=بجائے एकदम=ایکدم लिक्विड=لیکوئڈ ख़रीद=خرید समुद्र=سمندر समंदर=سمندر गड्ढा=گڑھا गड्ढे=گڑھے भूख=بھوک भूखे=بھوکے झूठ=جھوٹ सरहद=سرحد मज़हब=مذہب मज़हबी=مذہبی लफ़्ज़=لفظ औरत=عورت औरतें=عورتیں औरतों=عورتوں इबादत=عبادت क़ाफ़िला=قافلہ इज़्ज़त=عزت आदत=عادت साहब=صاحب अक्सर=اکثر
सादा=سادہ हाल=حال हैरत=حیرت इनाम=انعام तोहफ़ा=تحفہ सदर=صدر दिल्ली=دہلی साया=سایہ मज़ा=مزہ अंदाज़ा=اندازہ हिस्सा=حصہ हमला=حملہ हफ़्ता=ہفتہ हिसाब=حساب हिफ़ाज़त=حفاظت हक़ीक़त=حقیقت हुक्म=حکم हाथ=ہاتھ हालत=حالت हादसा=حادثہ हल=حل मौसम=موسم मौत=موت वक़्त=وقت वाक़ई=واقعی वाक़िया=واقعہ वजह=وجہ
इलाज=علاج इलाक़ा=علاقہ इलाक़े=علاقے इमारत=عمارت इमारतें=عمارتیں उम्र=عمر आम=عام आलम=عالم अरब=عرب अजीब=عجیب अक़्ल=عقل अलावा=علاوہ अमल=عمل अज़ाब=عذاب मालूम=معلوم मुताबिक़=مطابق मतलब=مطلب ख़तरा=خطرہ ख़तरनाक=خطرناک ख़त=خط तूफ़ान=طوفان ताक़त=طاقت ताक़तवर=طاقتور तरफ़=طرف तरह=طرح तरीक़ा=طریقہ तबीयत=طبیعت
नज़र=نظر नज़ारा=نظارہ ज़ाहिर=ظاہر ज़ुल्म=ظلم ज़हर=زہر ज़रूरत=ضرورت ज़रूरी=ضروری ज़रूर=ضرور मज़बूत=مضبوط ज़िद=ضد ज़ख़्म=زخم ज़ख़्मी=زخمی गोश्त=گوشت सफ़र=سفر साफ़=صاف सिर्फ़=صرف सुबह=صبح सदी=صدی सदियों=صدیوں सदियाँ=صدیاں असल=اصل असली=اصلی क़िस्सा=قصہ नुक़सान=نقصان मुसीबत=مصیبت सब्र=صبر सही=صحیح सहीह=صحیح
मुश्किल=مشکل क़ब्र=قبر क़ब्ज़ा=قبضہ क़त्ल=قتل क़ैदी=قیدی क़ानून=قانون मौक़ा=موقع मौक़े=موقعے दफ़ा=دفعہ शुरू=شروع जमा=جمع इत्तिला=اطلاع इरादा=ارادہ फ़ैसला=فیصلہ फ़ासला=فاصلہ रास्ता=راستہ ज़्यादा=زیادہ पैसा=پیسہ जगह=جگہ चेहरा=چہرہ पत्ता=پتہ शोला=شعلہ दुआ=دعا बाद=بعد रोशनी=روشنی सत्तर=ستر गहराई=گہرائی""".split())
PACKS = Path(__file__).resolve().parents[1] / "data" / "doc_v2" / "packs"
C = dict(zip("क ख ग घ ङ च छ ज झ ञ ट ठ ड ढ ण त थ द ध न प फ ब भ म य र ल व श ष स ह".split(), "ک کھ گ گھ ن چ چھ ج جھ ن ٹ ٹھ ڈ ڈھ ن ت تھ د دھ ن پ پھ ب بھ م ی ر ل و ش ش س ہ".split()))
DOT = {"क": "ق", "ख": "خ", "ग": "غ", "ज": "ز", "झ": "ژ", "ड": "ڑ", "ढ": "ڑھ", "फ": "ف"}
SIGN = {"ा": "ا", "ि": "", "ी": "ی", "ु": "", "ू": "و", "े": "ی", "ै": "ی", "ो": "و", "ौ": "و", "ॉ": "ا", "ृ": "ر", "ॅ": "ی"}
FREE = {"अ": "ا", "आ": "آ", "इ": "ا", "ई": "ای", "उ": "ا", "ऊ": "او", "ए": "ای", "ऐ": "ای", "ओ": "او", "औ": "او", "ऑ": "آ", "ऋ": "ر"}
WORD = re.compile(r"[\u0900-\u0963\u0970-\u097f]+")
MARKS = str.maketrans({"।": "۔", ",": "،", "?": "؟", ";": "؛"})


def plain(word: str) -> str: return unicodedata.normalize("NFD", word).replace("\u200d", "").replace("\u200c", "").replace("ँ", "ं")


TWICE = re.compile(r"([क-ह]़?)्(?=\1)|क्(?=ख)|ग्(?=घ)|च्(?=छ)|ज्(?=झ)|ट्(?=ठ)|ड्(?=ढ)|त्(?=थ)|द्(?=ध)|प्(?=फ[^़])|ब्(?=भ)")          # a letter said twice is written once
WHO = set("उस इस किस जिस उन इन जिन किन हम तुम मैं आप मुझ".split())
NOT_DONE = set("चक्कर शक्कर नौकर शंकर टक्कर अकसर ठोकर जोकर लॉकर बंकर टैंकर हैकर".split())
ENDS = ("ने", "को", "का", "की", "के", "से", "में", "पर")


def by_sound(word: str) -> str:
    """Spelt as it is heard."""
    w = TWICE.sub("", plain(word)); out = ""; i = 0
    while i < len(w):
        ch = w[i]; nxt = w[i + 1:i + 2]
        if ch in C:
            if nxt == "़": out += DOT.get(ch, C[ch]); i += 1
            else: out += C[ch]
        elif ch in FREE: out += (FREE[ch] if not out else {"आ": "ا", "अ": "", "ई": "ئی", "इ": "ئ", "ए": "ئے", "ओ": "ؤ", "ऊ": "ؤ", "उ": "ؤ", "औ": "ؤ", "ऐ": "ئے", "ऑ": "ا", "ऋ": "ر"}[ch])
        elif ch == "ु" and nxt and nxt in "आईएओ": out += "و"          # रुई is روئی, धुआँ is دھواں
        elif ch in SIGN: out += SIGN[ch]
        elif ch == "ं": out += "ں" if i == len(w) - 1 else "م" if nxt and nxt in "पफबभ" else "ن"
        elif ch == "ः": out += "ہ"
        i += 1
    if len(w) > 3 and w.endswith("कि"): return out[:-1] + "کہ"          # ताकि, क्योंकि
    if re.search(r"[ेै]$", w): out = out[:-1] + "ے"
    return out.replace("ئےں", "ئیں")


ALIKE = str.maketrans({"ص": "س", "ث": "س", "ذ": "ز", "ض": "ز", "ظ": "ز", "ط": "ت", "ح": "ہ", "ع": None, "ق": "ک", "غ": "گ", "ئ": "ی", "ء": None, "آ": "ا", "ۃ": "ہ", "ۓ": "ے", "أ": "ا", "ؤ": "و", "\u200c": None})


def sound(ur: str) -> str:
    """What a word sounds like, so that the same word in two spellings can be found."""
    s = re.sub("^ع", "ا", ur).translate(ALIKE).replace("خ", "کھ"); s = re.sub("([ای])\\1", r"\1", s); return s[:-1] + "ا" if len(s) > 2 and s.endswith("ہ") else s


@functools.lru_cache(maxsize=1)
def lexicon() -> tuple[frozenset[str], dict[str, str]]:
    """The 20,000 most used Urdu words as they are really written, and the most used one for each sound."""
    words = [w for w in (PACKS.parent / "urdu_words.txt").read_text(encoding="utf-8").split("\n")[1:] if w]; by: dict[str, str] = {}
    for w in words: by.setdefault(sound(w), w)
    return frozenset(words), by


def written(word: str) -> str:
    """Spelt as it is heard, and then as Urdu really writes it: फ़ायदा is فائدہ, not فایدا."""
    out = by_sound(word); real, by = lexicon()
    if out in real or len(out) < 3: return out
    if found := by.get(sound(out)): return found
    if len(out) > 4 and out.endswith(("وں", "یں")) and (head := by.get(sound(out[:-2]))) and len(head) > 2: return (head[:-1] if head.endswith(("ہ", "ا")) else head) + out[-2:]
    return out


def pairs(ur: str, hi: str) -> list[tuple[str, str]]:
    """Words that stand beside each other in both spellings of one sentence."""
    a, b = (re.findall(r"[\w\u064b-\u065f\u0900-\u0963]+", t) for t in (ur, hi))
    return [(h, u) for u, h in zip(a, b)] if len(a) == len(b) else []


@functools.lru_cache(maxsize=2)
def learn(folder: Path = PACKS, leave: str = "") -> dict[str, str]:
    """How the hand-written scripts spell each word."""
    seen: dict[str, collections.Counter] = collections.defaultdict(collections.Counter)
    for f in sorted(folder.glob("*.json")):
        p = json.loads(f.read_text(encoding="utf-8"))
        if p.get("origin") != "curated" or p["id"] == leave: continue
        for part in p["chapters"] + p["shorts"]:
            for x in part["lines"]:
                for h, u in pairs(x["ur"], x["hi"]):
                    if WORD.fullmatch(h): seen[plain(h)][u] += 1
    return {**{plain(k): v for k, v in SPELT.items()}, **{h: c.most_common(1)[0][0] for h, c in seen.items()}, **{plain(k): v for k, v in FIRM.items()}}


def names(folder: Path = PACKS) -> dict[str, str]:
    """English words and names as the hand-written scripts write them in Devanagari."""
    return dict(_names(folder))


@functools.lru_cache(maxsize=2)
def _names(folder: Path) -> tuple[tuple[str, str], ...]:
    seen: dict[str, collections.Counter] = collections.defaultdict(collections.Counter)
    for f in sorted(folder.glob("*.json")):
        p = json.loads(f.read_text(encoding="utf-8"))
        if p.get("origin") != "curated": continue
        for part in p["chapters"] + p["shorts"]:
            for x in part["lines"]:
                for h, u in pairs(x["ur"], x["hi"]):
                    if WORD.fullmatch(h) and re.fullmatch(r"[A-Za-z]+", u): seen[u.lower()][h] += 1
    return tuple((u, c.most_common(1)[0][0]) for u, c in seen.items())


ENDING = re.compile("ों|ें|ीं|ी|ा|े|ने|ना|नी|ता|ती|ते|कर|ो|या|ियों|ियाँ|ियां|दार")


def dotted(hi: str, known: dict[str, str] | None = None) -> str:
    """The dots that people leave out: ज़मीन, not जमीन. Only where the word without dots does not exist."""
    known = learn() if known is None else known; bare = _bare(tuple(known))
    def one(w: str) -> str:
        if w in known: return w
        if w in bare: return bare[w]
        for n in range(len(w) - 1, 3, -1):          # कीमतों from क़ीमत
            if w[:n] in bare and ENDING.fullmatch(w[n:]): return bare[w[:n]] + w[n:]
        return w
    return WORD.sub(lambda m: unicodedata.normalize("NFC", one(plain(m[0]))), hi)


@functools.lru_cache(maxsize=2)
def _bare(words: tuple[str, ...]) -> dict[str, str]: return {w.replace("़", ""): w for w in words if "़" in w}

def urdu(hi: str, known: dict[str, str] | None = None) -> str:
    """A whole line. English words in Latin letters stay as they are."""
    hi = re.sub(r"([\u0900-\u097f]+(?:े|ें|ू|ूँ|ूं|ए|एँ|एं|ऊँ|ऊं))(गा|गी|गे)(?![\u0900-\u097f])", r"\1 \2", hi)          # ملیں گے, two words in Urdu
    known = learn() if known is None else known
    def one(w: str) -> str:
        for e in ENDS:          # उसने is اس نے
            if w[:-len(e)] in WHO and w.endswith(e) and (head := known.get(w[:-len(e)])): return f"{head} {known.get(e) or by_sound(e)}"
        if len(w) > 3 and w.endswith("कर") and w not in NOT_DONE: head = w[:-2]; return ("لے" if head == "ले" else "دے" if head == "दे" else known.get(head) or written(head)) + " کر"      # पहनकर is پہن کر
        return known.get(w) or written(w)
    return WORD.sub(lambda m: one(plain(m[0])), hi).translate(MARKS)
