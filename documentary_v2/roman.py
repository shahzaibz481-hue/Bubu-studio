"""Everyday Urdu in English letters ("Is barf ke neeche ek raaz hai"), the way people write it on their phones.

It is made by rules from the Devanagari line that the voice reads, so that a hook can be read by everybody who understands
the narration, whichever script they know. English words come from the Urdu line, where they already stand in English letters.
"""
from __future__ import annotations

import re
from difflib import SequenceMatcher

C = {"क": "k", "ख": "kh", "ग": "g", "घ": "gh", "ङ": "n", "च": "ch", "छ": "chh", "ज": "j", "झ": "jh", "ञ": "n", "ट": "t", "ठ": "th", "ड": "d", "ढ": "dh", "ण": "n", "त": "t", "थ": "th", "द": "d", "ध": "dh", "न": "n", "प": "p", "फ": "ph", "ब": "b", "भ": "bh", "म": "m", "य": "y", "र": "r", "ल": "l", "व": "w", "श": "sh", "ष": "sh", "स": "s", "ह": "h"}
NUKTA = {"क": "q", "ख": "kh", "ग": "gh", "ज": "z", "ड": "r", "ढ": "rh", "फ": "f"}
SIGN = {"ा": "aa", "ि": "i", "ी": "ee", "ु": "u", "ू": "oo", "े": "e", "ै": "ai", "ो": "o", "ौ": "au", "ॉ": "o", "ृ": "ri", "ॅ": "e"}
FREE = {"अ": "a", "आ": "aa", "इ": "i", "ई": "ee", "उ": "u", "ऊ": "oo", "ए": "e", "ऐ": "ai", "ओ": "o", "औ": "au", "ऑ": "o", "ऋ": "ri"}
# Words whose everyday spelling does not follow the letters.
KNOWN = dict(x.split("=") for x in """ऑक्सीजन=oxygen टीवी=TV थर्टीन=Thirteen शो=show फ़्रिज=fridge कप=cup पैराशूट=parachute लवेल=Lovell हेज़=Haise यूनेस्को=UNESCO नासा=NASA पाकिस्तान=Pakistan सिंध=Sindh इलाक़े=ilaqe इलाके=ilaqe है=hai हैं=hain हूँ=hun हूं=hun में=mein मैं=main नहीं=nahi नही=nahi ये=yeh यह=yeh वो=woh वह=woh और=aur का=ka की=ki के=ke को=ko से=se ने=ne पर=par भी=bhi ही=hi तो=to जो=jo कि=ke था=tha थी=thi थे=the थीं=thin क्या=kya कोई=koi कुछ=kuch एक=ek दो=do तीन=teen चार=chaar पाँच=paanch छह=chhay सात=saat आठ=aath नौ=nau दस=das सौ=sau हज़ार=hazaar लाख=laakh करोड़=crore साल=saal पहले=pehle बाद=baad अब=ab तब=tab जब=jab कब=kab यहाँ=yahan वहाँ=wahan कहाँ=kahan जहाँ=jahan हाँ=haan यहीं=yahin वहीं=wahin आप=aap आपका=aapka आपके=aapke आपकी=aapki आपको=aapko अपना=apna अपनी=apni अपने=apne हम=hum तुम=tum मेरा=mera इस=is उस=us इसे=ise उसे=use इसके=iske उसके=uske इसकी=iski उसकी=uski इसका=iska उसका=uska इसमें=ismein उसमें=usmein इसने=isne उसने=usne किसी=kisi किस=kis कौन=kaun क्यों=kyun कैसे=kaise कितना=kitna कितनी=kitni कितने=kitne लेकिन=lekin मगर=magar फिर=phir सिर्फ़=sirf बहुत=bohat सब=sab हर=har गया=gaya गई=gayi गए=gaye गयी=gayi हुआ=hua हुई=hui हुए=hue आया=aaya आई=aayi आए=aaye आएगा=aayega आएगी=aayegi जाए=jaye जाएगी=jayegi जाएगा=jayega होगा=hoga होगी=hogi रहा=raha रही=rahi रहे=rahe कहते=kehte कहता=kehta कहें=kahen पहला=pehla पहली=pehli शहर=shehar ज़हर=zehar वक़्त=waqt ज़मीन=zameen आदमी=aadmi आसमान=aasman समंदर=samandar दुनिया=duniya ज़िंदगी=zindagi नीचे=neeche ऊपर=upar पीछे=peechhe पानी=paani बर्फ़=barf राज़=raaz कहानी=kahani आवाज़=awaz सूरज=sooraj इंसान=insaan इंसानों=insaanon लोग=log लोगों=logon ज़्यादा=zyada क़ीमत=qeemat तक़रीबन=taqreeban ख़त्म=khatam बनाया=banaya बनाए=banaye बनाई=banayi दिया=diya दी=di लिया=liya ली=li ले=le दे=de किया=kiya कर=kar करें=karen साढ़े=saadhe ढाई=dhaai डेढ़=dedh रास्ता=raasta वापसी=wapsi पूरी=poori पूरा=poora पूरे=poore सच=sach घर=ghar घरों=gharon जगह=jagah चाहिए=chahiye देखी=dekhi देखा=dekha हो=ho होना=hona शायद=shayad ज़रा=zara सोचिए=sochiye सोचें=sochen ख़ून=khoon ख़ून=khoon जैसा=jaisa जैसे=jaise जैसी=jaisi तरफ़=taraf दूर=door छुपा=chhupa छुपी=chhupi बीच=beech अंदर=andar बाहर=bahar सुबह=subah शाम=shaam रात=raat अँधेरा=andhera ख़ामोशी=khamoshi मौजूद=maujood हमेशा=hamesha लिए=liye गिर=gir महीने=mahine मील=meel किलोमीटर=kilometer मीटर=meter मिनट=minute मिनटों=minutes म्यूज़ियम=museum मशीन=machine शेयर=share बैंक=bank कोट=coat डाइवर=diver अगस्त=August दिसंबर=December जनवरी=January फ़रवरी=February मार्च=March अप्रैल=April मई=May जून=June जुलाई=July सितंबर=September अक्टूबर=October नवंबर=November आसल=asal तोप=tope आ=aa शुरू=shuru सत्ताईस=sattais अठारह=atharah गहरी=gehri गहरा=gehra ग़ायब=ghayab अचानक=achanak जहाज़=jahaz दरवाज़ा=darwaza बाज़ार=bazaar काग़ज़=kaghaz जवाब=jawab बराबर=barabar ख़राब=kharab पुराना=purana पुरानी=purani पुराने=purane डरा=dara ग़ार=ghaar कायनात=kainaat बादल=baadal मिला=mila क़ब्र=qabr कैमरा=camera कंपनी=company कम्पनी=company डायरी=diary स्पेस=space हैलो=hello होती=hoti मौजूद=maujood अठारह=atharah पहिए=pahiye कूदा=kooda दो=do लाश=laash लाशें=laashen निजी=niji पच्चीस=pachees""".split()) | {"सबसे": "sab se", "सबको": "sab ko"}
FULL = re.compile(r"[\u0900-\u0963\u0966-\u097f]+")


def word(w: str) -> str:
    """One Devanagari word by its letters; the silent "a" at the end and before a last syllable is left out."""
    parts: list[list[str]] = []; i = 0          # [consonants, vowel]; "*" is the vowel that is not written
    while i < len(w):
        c = w[i]; dot = w[i + 1:i + 2] == "़"
        if c in C: parts.append([NUKTA.get(c, C[c]) if dot else C[c], "*"]); i += dot
        elif c in SIGN and parts: parts[-1][1] = SIGN[c]
        elif c == "्" and parts: parts[-1][1] = ""
        elif c in FREE: parts.append(["", FREE[c]])
        elif c in "ंँ" and parts:
            nasal = "m" if i + 1 < len(w) and w[i + 1] in "पफबभम" else "n"; parts[-1][1] = ("a" if parts[-1][1] == "*" else parts[-1][1]) + nasal
        i += 1
    n = len(parts)
    if n > 1 and parts[-1][1] == "*": parts[-1][1] = ""
    for k in range(n - 2, 0, -1):          # samandar, not samanadar
        if parts[k][1] == "*" and parts[k + 1][1] not in ("", "*") and parts[k + 1][0] and parts[k - 1][1] != "" and parts[k][0]: parts[k][1] = ""
    out = "".join(c + ("a" if v == "*" else v) for c, v in parts)
    out = re.sub(r"aa$", "a", out); out = re.sub(r"ee$", "i", out); out = re.sub(r"een$", "in", out) if len(out) > 5 else out; out = re.sub(r"aan$", "an", out) if len(out) > 6 else out
    out = re.sub(r"aai$", "ayi", out)
    return re.sub(r"(?<=[aeiou])w(?=$)", "o", out) if n > 1 else out


def bones(w: str) -> str:
    """The consonants as they sound: "Cooper" and "koopar" are both kpr."""
    w = re.sub(r"ch", "C", w.lower()); w = re.sub(r"ph", "f", re.sub(r"ck|c|q", "k", w)); return re.sub(r"(.)\1+", r"\1", re.sub(r"[^a-zC]|[aeiouhwy]", "", w))


def names(said: str, en: str) -> str:
    """Names as English writes them. "Koi ek bhi koopar nikla?" stood in big letters over a film about D. B. Cooper."""
    known = {m[1] for m in re.finditer(r"(?<![.?!\u201d\"] )(?<!^)\b([A-Z][a-z]{3,})\b", en)}
    known |= {w for w in re.findall(r"(?:^|[.?!] )([A-Z][a-z]{3,})\b", en) if len(bones(w)) > 2}          # the first word of a sentence may be a name as well
    for name in sorted(known):
        said = re.sub(r"(?<![\w])([a-z]{4,})(?![\w])", lambda m: name if len(bones(name)) > 1 and bones(m[1]) == bones(name) and SequenceMatcher(None, re.sub("c", "k", name.lower()), m[1], autojunk=False).ratio() >= (.7 if len(bones(name)) > 2 else .75) and m[1].lower() != name.lower() else m[1], said, flags=re.I)
    return said


def line(hi: str, ur: str = "", en: str = "") -> str:
    """The whole line. `ur` is the same line in Urdu letters; its English words keep their English spelling. `en` gives the spelling of names."""
    from documentary_v2.everyday import SAID
    from documentary_v2.pronounce import for_voice
    text = re.sub(r"([कखगजडढफ])़", r"\1़", hi).replace("क़", "क़").replace("ख़", "ख़").replace("ग़", "ग़").replace("ज़", "ज़").replace("ड़", "ड़").replace("ढ़", "ढ़").replace("फ़", "फ़"); near = lambda a, b: SequenceMatcher(None, a, b, autojunk=False).ratio(); known = {k.replace("क़", "क़"): v for k, v in KNOWN.items()} | {v: en for _, en, _, v in SAID if " " not in v}
    tokens = re.findall(r"[\u0900-\u0963\u0966-\u097f]+|[^\u0900-\u0963\u0966-\u097f]+", text); at = [i for i, t in enumerate(tokens) if FULL.match(t)]; made: dict[int, str] = {}; start = 0
    for name in re.findall(r"[A-Za-z][\w'’-]*", ur):
        want = [x for x in re.findall(r"[\u0900-\u0963]+", for_voice(name))] or [""]; spot = [(max(near(want[0], tokens[i]), near(re.sub(r"[aeiouh]", "", name.lower()), re.sub(r"[aeiouh]", "", word(tokens[i])))), -k, i) for k, i in enumerate(at[start:]) if tokens[i] not in known or near(want[0], tokens[i]) >= .85]
        if spot and (best := max(spot))[0] >= .72:
            made[best[2]] = name; start = at.index(best[2]) + 1
            for extra, i in zip(want[1:], at[start:]):
                if near(extra, tokens[i]) >= .7: made[i] = ""; start += 1
    out = "".join(made[i] if i in made else known.get(t) or word(t) if i in set(at) else t for i, t in enumerate(tokens)); out = re.sub(r"\s+([।,!?.])", r"\1", re.sub(r"\s+", " ", out.replace("।", "."))).strip()
    return re.sub(r"(^|[.!?]\s+)([a-z])", lambda m: m[1] + m[2].upper(), names(out, en) if en else out)
