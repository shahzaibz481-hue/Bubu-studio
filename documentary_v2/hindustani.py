"""From a checked English script to the narration: the free model says each line the way people talk here, code writes both spellings.

The model gives one text per line: everyday Hindustani in Devanagari with the common English words in Latin letters and every number in digits.
Urdu letters come from `letters.urdu`, numbers from `urdu_numbers`, English words in Devanagari from the hand-written scripts or from one small
table asked once for a film. So the two spellings can never say different things.
"""
from __future__ import annotations

import functools
import json
import re
from typing import Any

from documentary_v2 import everyday, letters, packs, research as R, urdu_numbers as N

HINDI = ("शून्य एक दो तीन चार पाँच छह सात आठ नौ दस ग्यारह बारह तेरह चौदह पंद्रह सोलह सत्रह अठारह उन्नीस बीस इक्कीस बाईस तेईस चौबीस पच्चीस छब्बीस सत्ताईस अट्ठाईस उनतीस तीस इकतीस बत्तीस तैंतीस चौंतीस पैंतीस छत्तीस सैंतीस अड़तीस उनतालीस "
         "चालीस इकतालीस बयालीस तैंतालीस चवालीस पैंतालीस छियालीस सैंतालीस अड़तालीस उनचास पचास इक्यावन बावन तिरपन चौवन पचपन छप्पन सत्तावन अट्ठावन उनसठ साठ इकसठ बासठ तिरसठ चौंसठ पैंसठ छियासठ सड़सठ अड़सठ उनहत्तर सत्तर इकहत्तर बहत्तर तिहत्तर चौहत्तर पचहत्तर छिहत्तर सतहत्तर अठहत्तर उन्नासी "
         "अस्सी इक्यासी बयासी तिरासी चौरासी पचासी छियासी सत्तासी अट्ठासी नवासी नब्बे इक्यानवे बानवे तिरानवे चौरानवे पचानवे छियानवे सत्तानवे अट्ठानवे निन्यानवे").split()
MORE = dict(zip("کھرب ارب کروڑ لاکھ ہزار سو ڈالر یورو پاؤنڈ فیصد پوائنٹ سے ویں صدی".split(), "खरब अरब करोड़ लाख हज़ार सौ डॉलर यूरो पाउंड फ़ीसद पॉइंट से वीं सदी".split())) | dict(zip("جنوری فروری مارچ اپریل مئی جون جولائی اگست ستمبر اکتوبر نومبر دسمبر".split(), "जनवरी फ़रवरी मार्च अप्रैल मई जून जुलाई अगस्त सितंबर अक्टूबर नवंबर दिसंबर".split()))
TO_HINDI = dict(zip(N.WORDS, HINDI)) | MORE
LATIN = re.compile(r"[A-Za-zÀ-ÿ]+(?:'s)?")
# Written Hindi that nobody says in Karachi or Lahore, with what they do say. Only pairs of one gender, so the sentence around them stays right.
PLAIN = dict(x.split("=") for x in "पत्नी=बीवी पति=शौहर अंदाज़न=तक़रीबन अंदाजन=तक़रीबन पुष्टि=तसदीक़ नरक=जहन्नुम मांस=गोश्त माँस=गोश्त शोक=ग़म शुरुआती=पहली दक्षिण=south दक्षिणी=south पश्चिम=west पश्चिमी=west प्रदर्शन=protest सिहरन=ख़ौफ़ हस्तक्षेप=दख़ल संगीत=music दोषी=मुजरिम दुर्घटना=हादसा दुर्घटनाग्रस्त=तबाह विमानों=जहाज़ों किंतु=लेकिन परंतु=लेकिन किन्तु=लेकिन परन्तु=लेकिन यद्यपि=हालाँकि तथा=और एवं=और समय=वक़्त विश्व=दुनिया मृत्यु=मौत वैज्ञानिक=scientist वैज्ञानिकों=scientists पश्चात=बाद केवल=सिर्फ़ अत्यंत=बहुत अत्यधिक=बहुत विशाल=बहुत-बड़ा प्रथम=पहला अंतिम=आख़िरी आरंभ=शुरू प्रारंभ=शुरू प्राचीन=पुराना प्रयास=कोशिश वर्ष=साल वर्षों=सालों शीघ्र=जल्दी कारण=वजह संसार=दुनिया पृथ्वी=ज़मीन जल=पानी अधिक=ज़्यादा शब्द=लफ़्ज़ किताबें=किताबें चित्र=picture चित्रों=pictures यात्री=passenger यात्रियों=passengers दूरबीन=telescope विमान=जहाज़ द्वारा=के-हाथों सहायता=मदद संभव=मुमकिन असंभव=नामुमकिन कठिन=मुश्किल प्रसिद्ध=मशहूर आश्चर्य=हैरत शक्तिशाली=ताक़तवर शक्ति=ताक़त रक्त=ख़ून हृदय=दिल मार्ग=रास्ता निर्माण=तामीर देश=मुल्क देशों=मुल्कों रहस्य=राज़ रहस्यमयी=पुरअसरार ख़ोज=खोज स्थान=जगह सुरक्षित=महफ़ूज़ उपयोग=इस्तेमाल प्रयोग=इस्तेमाल".split())
PLAIN = {k: v.replace("-", " ") for k, v in PLAIN.items() if k != v and k not in ("कारण", "प्राचीन", "जल")}
WRITTEN = re.compile(r"(?<![\u0900-\u097f])(जीवन|इतिहासकार|प्राचीन|वातावरण|अनुसंधान|पर्वत|महाद्वीप|अस्तित्व|परिवर्तन|प्राप्त|उत्पन्न|स्थित|निरंतर|तत्पश्चात|उपलब्ध|अनुसार|घटना|सम्राट|साम्राज्य|नागरिक|भयानक|भयावह|प्रमाण|कल्पना|यात्रा|सैनिक|युद्ध|जहाँ तक|विफल|सफल|सफलता|निर्णय|आवश्यक|विचित्र|अद्भुत|प्रकृति|पर्यटक|विशेषज्ञ|नेतृत्व|अभियान)(?![\u0900-\u097f])")
SAY = {"जीवन": "ज़िंदगी", "इतिहासकार": "historian", "वातावरण": "माहौल", "अनुसंधान": "research", "पर्वत": "पहाड़", "महाद्वीप": "continent", "घटना": "वाक़िया", "सम्राट": "बादशाह", "साम्राज्य": "सल्तनत", "यात्रा": "सफ़र", "सैनिक": "फ़ौजी", "युद्ध": "जंग", "सफल": "कामयाब", "सफलता": "कामयाबी", "विफल": "नाकाम", "निर्णय": "फ़ैसला", "आवश्यक": "ज़रूरी", "विशेषज्ञ": "expert", "अभियान": "mission", "प्रमाण": "सबूत", "पर्यटक": "tourist", "प्राचीन": "पुराना / पुराने", "भयानक": "ख़ौफ़नाक", "विचित्र": "अजीब", "अद्भुत": "कमाल का"}
# English words that people here do not use for these things, however English the talk is: the free model reaches for them too often.
HOME = dict(x.split("=") for x in "airplane=जहाज़ airplanes=जहाज़ aircraft=जहाज़ book=किताब books=किताबें weight=वज़न blank=ख़ाली fly=उड़ना truth=सच mistake=ग़लती ground=ज़मीन metal=लोहा bones=हड्डियाँ bone=हड्डी rings=अँगूठियाँ ring=अँगूठी shoes=जूते slippers=चप्पलें soldiers=फ़ौजी soldier=फ़ौजी iron=लोहा gold=सोना silver=चाँदी stone=पत्थर stones=पत्थर water=पानी fire=आग war=जंग king=बादशाह queen=मलिका mountain=पहाड़ mountains=पहाड़ river=दरिया sea=समंदर ocean=समंदर sky=आसमान night=रात morning=सुबह house=घर houses=घर village=गाँव wind=हवा rain=बारिश ice=बर्फ़ snow=बर्फ़ death=मौत life=ज़िंदगी story=कहानी world=दुनिया people=लोग man=आदमी men=आदमी woman=औरत women=औरतें child=बच्चा children=बच्चे boy=लड़का boys=लड़के girl=लड़की father=बाप mother=माँ brother=भाई friend=दोस्त friends=दोस्त hand=हाथ hands=हाथ eyes=आँखें face=चेहरा faces=चेहरे head=सर blood=ख़ून heart=दिल money=पैसे price=क़ीमत year=साल years=साल day=दिन days=दिन month=महीना months=महीने road=रास्ता wall=दीवार walls=दीवारें door=दरवाज़ा light=रोशनी dark=अँधेरा sound=आवाज़ voice=आवाज़ silence=ख़ामोशी fear=डर hope=उम्मीद secret=राज़ truth=सच question=सवाल answer=जवाब tree=पेड़ trees=पेड़ animal=जानवर animals=जानवर bird=परिंदा birds=परिंदे horse=घोड़ा horses=घोड़े sand=रेत salt=नमक food=खाना clothes=कपड़े leather=चमड़ा wood=लकड़ी spearheads=नेज़े sword=तलवार swords=तलवारें sun=सूरज moon=चाँद earth=ज़मीन ground=ज़मीन danger=ख़तरा dream=ख़्वाब empire=सल्तनत".split())
STYLE = ("You turn English narration into the Hindustani that an educated young person in Karachi or Lahore really speaks when telling friends a story. Write it in Devanagari; common English words that everybody uses in such talk (camera, company, team, experts, passengers, paper, record, temperature, engine) and all names stay in English, in Latin letters. Things of nature, the body, the family, clothes, war and feelings are said in Urdu (हड्डियाँ, जूते, अँगूठी, फ़ौजी, लोहा, समंदर, अंग्रेज़), at most two or three English words in a line besides names. "
         "Do not translate word by word: say the same thing the natural way, with the order, the particles (ही, भी, तो, ना) and the short forms of speech. Correct gender, number and tense. Urdu words, never Sanskrit ones: दुनिया, वक़्त, ज़िंदगी, सफ़र, जंग, मुल्क, मशहूर, सिर्फ़, कोशिश, लेकिन. Write the dots (ज़ ख़ ग़ फ़ क़). Every number in digits exactly as in the English line, with the same size word (million, billion). Nothing added, nothing left out. End with । ? or !")


def _obj(**p: Any) -> dict[str, Any]: return {"type": "object", "properties": p, "required": list(p), "additionalProperties": False}


@functools.lru_cache(maxsize=1)
def examples(many: int = 14) -> str:
    """Lines written by hand, as the model has to give them."""
    out = []
    for f in sorted(letters.PACKS.glob("*.json")):
        p = json.loads(f.read_text(encoding="utf-8"))
        if p.get("origin") != "curated" or p.get("long"): continue
        good = []
        for x in (x for c in p["chapters"] for x in c["lines"]):
            q = letters.pairs(x["ur"], x["hi"])
            if not q or not 8 <= len(x["en"].split()) <= 20 or R.numbers(x["en"]) or re.search(r"twenty|hundred|thousand", x["en"]): continue
            text = x["hi"]
            for h, u in q:
                if re.fullmatch(r"[A-Za-z]+", u): text = re.sub(rf"(?<![\u0900-\u097f]){re.escape(h)}(?![\u0900-\u097f])", u, text)
            if re.search("[A-Za-z]", text): good.append(f"{x['en']} = {text}")
        out += good[1:2]
    return "\n".join(out[:many] + ["In 1912 it cost 7.5 million dollars. = 1912 में इसकी क़ीमत 7.5 million डॉलर थी।", "It is 330 metres tall and weighs 10,000 tonnes. = ये 330 मीटर ऊँचा है, और इसका वज़न 10,000 टन है।"])


def clock(m: re.Match[str]) -> str:
    """15:00 is said as three in the afternoon."""
    h, rest = int(m[2]), int(m[3]); part = m[1] or ("" if h <= 12 else "दोपहर " if h < 17 else "शाम " if h < 20 else "रात "); return f"{part}{h - 12 if h > 12 else h or 12}" + (f" बजकर {rest} मिनट पर" if rest else " बजे")


def simple(text: str) -> str:
    """Written words out, spoken ones in; the dots back; numbers left as digits."""
    text = re.sub(r"((?:दोपहर|शाम|सुबह|रात)(?: के| को)? )?(?<![\d:])([01]?\d|2[0-3]):([0-5]\d)(?![\d:])(?: बजे)?(?: पर(?![\u0900-\u097f]))?", clock, text)
    text = letters.WORD.sub(lambda m: PLAIN.get(m[0], m[0]), text.strip()); text = re.sub(r"(?<=[\u0900-\u097f])\.(?=\s|$)", "।", text)
    text = letters.dotted(text); return re.sub(r"(?<![\u0900-\u097f])यह(?![\u0900-\u097f])", "ये", re.sub(r"(?<![\u0900-\u097f])वह(?![\u0900-\u097f])", "वो", text))


SMALL = {w: i for i, w in enumerate("zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen".split())} | {w: 10 * i for i, w in enumerate("twenty thirty forty fifty sixty seventy eighty ninety".split(), 2)}


def spelt(en: str) -> set[str]:
    """Numbers that the English line has in words ("two hundred and twenty"): they may be said in digits."""
    out: set[int] = set(); total = part = 0; open_ = False
    for w in [*re.findall(r"[a-z]+", en.lower()), "."]:
        if w in SMALL: part += SMALL[w]; open_ = True; out |= {SMALL[w], part}
        elif w in ("hundred", "thousand"):
            size = 100 if w == "hundred" else 1000; out.add(size); part = (part or 1) * size; open_ = True; out |= {part, total + part}
            if size == 1000: total += part; part = 0
        elif w == "and" and open_: continue
        else:
            if open_: out.add(total + part)
            total = part = 0; open_ = False
        if w in ("couple", "both", "pair", "twice"): out.add(2)
        if w == "half": out.add(50)
    return {str(n) for n in out}


def fault(text: str, en: str) -> str:
    if not packs.HINDI.search(text) or packs.URDU.search(text): return "write it in Devanagari, English words in Latin letters"
    found = lambda t: {n.replace(",", "") for n in re.findall(rf"(?<![A-Za-z]){N.NUMBER}", t)}
    if not found(en) <= found(text) or not found(text) <= found(en) | spelt(en): return f"the numbers must be {', '.join(sorted(found(en))) or 'none, in digits'}, as in the English line"
    for size in ("million", "billion", "trillion"):
        if bool(re.search(size, en, re.I)) != bool(re.search(size, text, re.I)): return f"keep the size word as in the English line ({size})"
    if m := WRITTEN.search(text): return f"{m[0]} is written Hindi" + (f"; say {SAY[m[0]]}" if m[0] in SAY else "; say it with an Urdu or English word")
    if home := [m for m in re.findall(r"(?<![A-Za-z] )\b[a-z]+\b(?! [A-Z])", text) if m in HOME]: return "say " + ", ".join(f"{HOME[m]}, not {m}" for m in home)
    if said := re.findall(rf"(?<![A-Za-z])(?:{'|'.join([*SMALL, 'hundred', 'thousand'])})(?![A-Za-z])", text): return f"write numbers in digits, not {said[0]}"
    words = [x for x in text.split() if re.search(r"\w", x)]; latin = sum(bool(re.match(r"[a-z]", x)) for x in words)          # names have capitals and may stay
    if latin > max(2, .34 * len(words)): return "too much English; only names and words everybody uses in talk"
    if len(words) > 2.1 * len(en.split()) + 5: return "too long; say only what the English line says"
    if not packs.spoken_urdu(letters.urdu(text)): return "mostly English; say the sentence in Urdu, only the names stay"
    return everyday.stiff(letters.urdu(text))


def in_words(text: str) -> str:
    """Numbers as they are said, in Devanagari."""
    return re.sub(r"[\u0620-\u06ff]+", lambda m: TO_HINDI.get(m[0]) or (TO_HINDI.get(m[0][:-3], m[0][:-3]) + "वीं" if m[0].endswith("ویں") else m[0]), N.spoken(text)).replace(" वीं", "वीं")


def spell(text: str, table: dict[str, str]) -> dict[str, str]:
    """One said line in both spellings."""
    text = in_words(text); hi = LATIN.sub(lambda m: table.get(m[0].lower(), m[0]), text)
    known = {**letters.learn(), **{letters.plain(h): u for u, h in zip(N.WORDS, HINDI)}, **{letters.plain(h): u for u, h in MORE.items()}}
    return {"ur": letters.urdu(text, known), "hi": hi}


def english_words(w: Any, texts: list[str]) -> dict[str, str]:
    """How every English word and name of this film is written in Devanagari."""
    known = letters.names(); new = sorted({m.lower() for t in texts for m in LATIN.findall(t)} - set(known)); shape = {m.lower(): m for t in texts for m in LATIN.findall(t)}
    for i in range(0, len(new), 40):
        part = new[i:i + 40]
        for _ in range(3):
            got = w.json("Write each word or name in Devanagari exactly as it is pronounced in English talk in Pakistan (camera = कैमरा, engineer = इंजीनियर, Steven = स्टीवन, Kodak = कोडैक).\n" + "\n".join(f"{k}. {shape[x]}" for k, x in enumerate(part, 1)), _obj(words={"type": "array", "items": _obj(word={"type": "string"}, hi={"type": "string"}), "minItems": len(part), "maxItems": len(part)}), temperature=.1, max_tokens=1600)["words"]
            for x in got:
                if re.fullmatch(r"[\u0900-\u097f][\u0900-\u097f \-]*", h := str(x["hi"]).strip()) and str(x["word"]).strip().lower() in part: known[str(x["word"]).strip().lower()] = h
            part = [x for x in part if x not in known]
            if not part: break
        if part: raise ValueError(f"no Devanagari spelling for {', '.join(part)}")
    return known


def _form(lines: list[str]) -> dict[str, Any]:
    """An answer in which the model has to repeat every English line before it says it: with a free list it copied the examples instead."""
    return _obj(**{f"line{i}": _obj(en={"const": x}, say={"type": "string", "pattern": "^[^(){}_*A-Za-z]?[^(){}_*]{3,240}[।?!]$"}) for i, x in enumerate(lines, 1)})


def say(w: Any, lines: list[dict[str, Any]], film: str) -> list[str]:
    """What the narrator says for each English line of one chapter."""
    en = [x["en"].strip() for x in lines]; ask = f"{STYLE}\n\nHow other films were said (only to learn the manner, never to repeat):\n{examples()}\n\nNow the film '{film}'. This is one chapter of it, the lines follow each other:\n{' '.join(en)}\n\n"
    got = w.json(ask + "Say every line of this chapter.", _form(en), temperature=.3, max_tokens=1900); said = [simple(got[f"line{i}"]["say"]) for i in range(1, len(en) + 1)]
    for attempt in range(3):
        bad = {i: why for i, (t, x) in enumerate(zip(said, en)) if (why := fault(t, x))}
        if not bad: break
        print("[writer] say again:", "; ".join(f"{said[i]} ({y})" for i, y in bad.items())[:500], flush=True)
        got = w.json(ask + "It was said so far:\n" + "\n".join(said) + "\n\nSay only these again, better:\n" + "\n".join(f"{en[i]} (wrong before: {y})" for i, y in bad.items()), _form([en[i] for i in bad]), temperature=.4 + .15 * attempt, max_tokens=1100)
        for k, i in enumerate(bad, 1):
            if not fault(new := simple(got[f"line{k}"]["say"]), en[i]) or attempt < 2: said[i] = new
    return said


def speak(w: Any, parts: list[dict[str, Any]], title: str, subject: str) -> str:
    """Give every line of every part its `ur` and `hi`; returns the Hindi title. A line that cannot be said right is left out."""
    texts = [say(w, p["lines"], title) for p in parts]; ready = [(p["title_en"], p["title_hi"]) for p in packs.load_all(letters.PACKS) if p.get("title_hi") and p.get("origin") == "curated"][:8]
    head = ""
    for attempt in range(3):
        head = simple(w.json(f"{STYLE}\n\nWrite a YouTube title in Devanagari for the film '{title}' about {subject}: the most surprising true thing of the film, 5 to 10 words, at most 60 letters, no Latin letters.\nWhat it tells: " + " ".join(x["en"] for x in parts[0]["lines"]) + "\nTitles of other films:\n" + "\n".join(f"{a} = {b}" for a, b in ready), _obj(title={"type": "string"}), temperature=.4 + .2 * attempt, max_tokens=120)["title"]).rstrip("।")
        if packs.HINDI.search(head) and not re.search("[A-Za-z]", head) and len(head) <= 70 and not WRITTEN.search(head) and R.numbers(head) <= set().union(*(R.numbers(x["en"]) for x in parts[0]["lines"])): break
        head = ""
    table = english_words(w, [t for ts in texts for t in ts])
    for p, ts in zip(parts, texts):
        good = [(x, t) for i, (x, t) in enumerate(zip(p["lines"], ts)) if not (why := fault(t, x["en"])) or not why.startswith(("keep",) if i == 0 else ("too long", "keep")) and "numbers" not in why and "Devanagari" not in why and packs.spoken_urdu(letters.urdu(t))]
        p["lines"] = [{**spell(t, table), "en": x["en"].strip()} for x, t in good]
        print("[writer] said:", " ".join(x["ur"] for x in p["lines"]), flush=True)
    return head
