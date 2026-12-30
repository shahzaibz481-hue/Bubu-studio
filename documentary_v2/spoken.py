"""The narration as it is given to a voice that reads Devanagari.

Urdu script leaves out the short vowels, so a voice has to guess them (پر is "par" or "pur"). Devanagari writes every vowel.
The words stay the same everyday Urdu; only the letters differ. `same_words` proves that, by comparing the consonants of both.
"""
from __future__ import annotations

import re
from difflib import SequenceMatcher

# One Latin letter for every consonant, the same for letters that sound alike in everyday speech.
UR = dict(zip("بپتٹثجچحخدڈذرڑزژسشصضطظغفقکگلمنںہھةآ", "bptTsjchKdDzrRzzsSszTzGfkkglmnnhhh"))
UR.update({"ط": "t", "ٹ": "t", "ڈ": "d", "ڑ": "r", "خ": "k", "غ": "g", "ش": "s", "و": "v", "آ": "", "چ": "c", "ح": "h", "ۃ": "", "ہ": "h"})
HI = {"क": "k", "ख": "kh", "ग": "g", "घ": "gh", "ङ": "n", "च": "c", "छ": "ch", "ज": "j", "झ": "jh", "ञ": "n", "ट": "t", "ठ": "th", "ड": "d", "ढ": "dh", "ण": "n", "त": "t", "थ": "th", "द": "d", "ध": "dh", "न": "n", "प": "p", "फ": "ph", "ब": "b", "भ": "bh", "म": "m", "य": "", "र": "r", "ल": "l", "व": "v", "श": "s", "ष": "s", "स": "s", "ह": "h", "ं": "n", "ँ": "n"}
NUKTA = {"क": "k", "ख": "k", "ग": "g", "ज": "z", "फ": "f", "ड": "r", "ढ": "rh"}
ONES = "ज़ीरो एक दो तीन चार पाँच छह सात आठ नौ दस ग्यारह बारह तेरह चौदह पंद्रह सोलह सत्रह अठारह उन्नीस बीस इक्कीस बाईस तेईस चौबीस पच्चीस छब्बीस सत्ताईस अट्ठाईस उनतीस तीस इकतीस बत्तीस तैंतीस चौंतीस पैंतीस छत्तीस सैंतीस अड़तीस उनतालीस चालीस इकतालीस बयालीस तैंतालीस चवालीस पैंतालीस छियालीस सैंतालीस अड़तालीस उनचास पचास इक्यावन बावन तिरेपन चौवन पचपन छप्पन सत्तावन अट्ठावन उनसठ साठ इकसठ बासठ तिरेसठ चौंसठ पैंसठ छियासठ सड़सठ अड़सठ उनहत्तर सत्तर इकहत्तर बहत्तर तिहत्तर चौहत्तर पचहत्तर छिहत्तर सतहत्तर अठहत्तर उनासी अस्सी इक्यासी बयासी तिरासी चौरासी पचासी छियासी सत्तासी अट्ठासी नवासी नब्बे इक्यानवे बानवे तिरानवे चौरानवे पचानवे छियानवे सत्तानवे अट्ठानवे निन्यानवे".split()


def number(n: int, year: bool = False) -> str:
    if year and 1100 <= n <= 1999: return f"{ONES[n // 100]} सौ" + (f" {ONES[n % 100]}" if n % 100 else "")
    out = []
    for size, name in ((10**7, "करोड़"), (10**5, "लाख"), (1000, "हज़ार"), (100, "सौ")):
        if n >= size: out.append(f"{number(n // size)} {name}"); n %= size
    return " ".join(out + ([ONES[n]] if n or not out else []))


def words(text: str) -> str:
    """Figures as the words people say: 1883 as a year, 3,110 as three thousand one hundred and ten, 1.65 with "point"."""
    def say(m: re.Match[str]) -> str:
        t = m[0].replace(",", ""); whole, _, part = t.partition(".")
        return number(int(whole), "," not in m[0] and not part and len(whole) == 4) + (" पॉइंट " + " ".join(ONES[int(d)] for d in part) if part else "")
    return re.sub(r"\d[\d,]*(?:\.\d+)?(?<!,)", say, text)


# Words this voice says rightly only in another spelling; each one heard with two recognisers in whole sentences on 30 December 2026.
SAID = {re.compile(rf"(?<![\u0900-\u0963]){a}(?![\u0900-\u0963])"): b for a, b in (("ख\u093cत्म", "ختم"), ("डेढ\u093c", "डेड\u093c"), ("एक ज\u093cोर", "एक زور"))}


def real_z(text: str) -> str:
    """For the English multilingual voices: they read ज़ as j ("jara" for "zara"), but say the Urdu letter ز inside the same Devanagari
    word rightly. Before a letter without a vowel sign the short a is written too. Heard with a phoneme recogniser on 28 December 2026."""
    text = re.sub("[\u0958-\u095e]", lambda m: "कखगजडढफ"[ord(m[0]) - 0x958] + "\u093c", text)
    for word, better in SAID.items(): text = word.sub(better, text)
    text = text.replace("\u095b", "ज\u093c"); return re.sub("ज\u093c(?=[\u0915-\u0939])", "\u0632\u064e", text).replace("ज\u093c", "\u0632")


def _ur(text: str) -> str:
    from documentary_v2.pronounce import for_voice
    # A figure in the Urdu line is compared as the words people say for it, just as in the Devanagari line.
    return "".join(_hi(t) if "\u0900" <= t[0] <= "\u097f" else "".join(UR.get(c, "") for c in t) for t in re.findall(r"[\u0900-\u097f]+|[^\u0900-\u097f]+", words(re.sub(r"[A-Za-z][\w-]*", "", for_voice(text)))))


def _hi(text: str) -> str:
    out = ""; text = re.sub(r"ं(?=[पफबभम])", "म", text).replace("क़", "क़").replace("ख़", "ख़").replace("ग़", "ग़").replace("ज़", "ज़").replace("ड़", "ड़").replace("ढ़", "ढ़").replace("फ़", "फ़")
    for i, c in enumerate(text): out += NUKTA.get(c, "") if text[i + 1:i + 2] == "़" else HI.get(c, "")
    return out


def same_words(ur: str, hi: str) -> float:
    """How alike the two lines sound, 0 to 1. Above .75 they are the same words; a Hindi translation stays below."""
    squeeze = lambda t: re.sub(r"(.)\1+", r"\1", t.replace("v", "").replace("h", "").replace("z", "j").replace("f", "p"))
    return SequenceMatcher(None, squeeze(_ur(ur)), squeeze(_hi(words(hi))), autojunk=False).ratio()


def foreign(ur: str, hi: str) -> list[str]:
    """Words of the Devanagari line that the Urdu line does not have: a translation, or a name that Urdu writes in English letters."""
    squeeze = lambda t: re.sub(r"(.)\1+", r"\1", t.replace("v", "").replace("h", "").replace("z", "j").replace("f", "p"))
    names = len(re.findall(r"[A-Za-z]+", ur))
    whole = [squeeze(_ur(w)) for w in words(ur).split()]; whole += [a + b for a, b in zip(whole, whole[1:])]
    out = [w for w in re.findall(r"[\u0900-\u0963]+", words(hi)) if len(k := squeeze(_hi(w))) > 1 and not any(k == x or (len(k) > 2 and SequenceMatcher(None, k, x).ratio() >= .75) for x in whole)]
    return out if len(out) > names else []
