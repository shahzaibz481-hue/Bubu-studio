"""Hindi/Urdu narrator: adds a friendly storyteller voice to every scene, plus SRT subtitles in
Hindi (Devanagari) and Urdu (Nastaliq) and Hindi/Urdu titles, descriptions and tags.

Hindi and Urdu are spoken the same, so there is ONE voice track in simple everyday words, and the
same lines are written in both scripts for subtitles and posting text.

Voice: Microsoft Edge neural TTS (free, pip edge-tts). If it can't be reached, espeak-ng is used
as a fallback and the batch is flagged so the owner knows before approving.
"""
import asyncio
import hashlib
import re
import time
import os
import shutil
import subprocess

from . import writer

# ------------------------------------------------------------------ names and words
NAMES = {"dudi": ("दूदी", "دودی", "Dudi"), "damdam": ("डम डम", "ڈم ڈم", "Dam Dam")}

HERO = {  # what the hook scene shows
    "balloons": ("लाल गुब्बारा", "لال غبارہ"), "snow": ("बर्फ़ का तारा", "برف کا تارا"),
    "fruits": ("लाल सेब", "لال سیب"), "bedtime": ("पीला तारा", "پیلا تارا"),
    "bath": ("छोटी बतख", "چھوٹی بطخ"), "rain": ("पीला छाता", "پیلی چھتری"),
    "beach": ("नारंगी गेंद", "نارنجی گیند"), "birthday": ("लाल तोहफ़ा", "لال تحفہ"),
    "cars": ("लाल गाड़ी", "لال گاڑی"), "butterflies": ("बैंगनी तितली", "جامنی تتلی"),
    "abc": ("A का ब्लॉक", "A کا بلاک"), "numbers": ("पीला तारा", "پیلا تارا"),
    "music": ("संगीत के सुर", "موسیقی کے سُر"), "bubbles": ("बुलबुला", "بلبلہ"),
    "sharing": ("लाल गेंद", "لال گیند"),
    "zoo": ("शेर", "شیر"), "kite": ("लाल पतंग", "لال پتنگ"), "icecream": ("आइसक्रीम", "آئس کریم"),
    "train": ("लाल रेलगाड़ी", "لال ریل گاڑی"), "moon": ("चंदा मामा", "چندا ماموں"), "farm": ("गाय", "گائے"),
    "tidy": ("खिलौनों का डिब्बा", "کھلونوں کا ڈبہ"), "brushing": ("टूथब्रश", "ٹوتھ برش"), "boat": ("छोटी नाव", "چھوٹی کشتی"),
    "garden": ("गुलाबी फूल", "گلابی پھول"),
}

MORAL = {  # the lesson of each story, said in the last scene and put in the description
    "balloons": ("दोस्तों के साथ हर खेल और भी मज़ेदार होता है!", "دوستوں کے ساتھ ہر کھیل اور بھی مزے دار ہوتا ہے!"),
    "snow": ("जब दोस्त को ठंड लगे, तो उसकी मदद करो!", "جب دوست کو ٹھنڈ لگے، تو اس کی مدد کرو!"),
    "fruits": ("फल खाओ, सेहतमंद रहो!", "پھل کھاؤ، صحت مند رہو!"),
    "bedtime": ("जल्दी सोना अच्छी आदत है। शुभ रात्रि!", "جلدی سونا اچھی عادت ہے۔ شب بخیر!"),
    "bath": ("रोज़ नहाओ, साफ़ रहो!", "روز نہاؤ، صاف رہو!"),
    "rain": ("बारिश में छाता लेकर निकलो!", "بارش میں چھتری لے کر نکلو!"),
    "beach": ("दोस्त की खोई चीज़ ढूँढने में मदद करो!", "دوست کی کھوئی چیز ڈھونڈنے میں مدد کرو!"),
    "birthday": ("दोस्तों को ख़ुश करना सबसे अच्छा तोहफ़ा है!", "دوستوں کو خوش کرنا سب سے اچھا تحفہ ہے!"),
    "cars": ("मिलकर काम करो, हर मुश्किल आसान!", "مل کر کام کرو، ہر مشکل آسان!"),
    "butterflies": ("फूलों और तितलियों को प्यार से देखो, तोड़ो मत!", "پھولوں اور تتلیوں کو پیار سے دیکھو، توڑو مت!"),
    "abc": ("गिर जाओ तो फिर से कोशिश करो!", "گر جاؤ تو پھر سے کوشش کرو!"),
    "numbers": ("गिनती सीखना बहुत मज़ेदार है!", "گنتی سیکھنا بہت مزے دار ہے!"),
    "music": ("शर्माओ मत, सबके साथ खेलो!", "شرماؤ مت، سب کے ساتھ کھیلو!"),
    "bubbles": ("छोटी छोटी चीज़ों में भी ख़ुशी है!", "چھوٹی چھوٹی چیزوں میں بھی خوشی ہے!"),
    "sharing": ("बाँटना अच्छी बात है!", "بانٹنا اچھی بات ہے!"),
    "zoo": ("जानवरों से प्यार करो, उन्हें तंग मत करो!", "جانوروں سے پیار کرو، انہیں تنگ مت کرو!"),
    "kite": ("खुली जगह में खेलो, सड़क से दूर रहो!", "کھلی جگہ میں کھیلو، سڑک سے دور رہو!"),
    "icecream": ("मिल बाँट कर खाओ, सबको ख़ुशी मिलेगी!", "مل بانٹ کر کھاؤ، سب کو خوشی ملے گی!"),
    "train": ("लाइन में रहो, बारी का इंतज़ार करो!", "لائن میں رہو، باری کا انتظار کرو!"),
    "moon": ("रात को जल्दी सो जाओ, सुबह जल्दी उठो!", "رات کو جلدی سو جاؤ، صبح جلدی اٹھو!"),
    "farm": ("जानवर हमारे दोस्त हैं, उनका ख़याल रखो!", "جانور ہمارے دوست ہیں، ان کا خیال رکھو!"),
    "tidy": ("खेलने के बाद खिलौने वापस रखो!", "کھیلنے کے بعد کھلونے واپس رکھو!"),
    "brushing": ("सुबह और रात दाँत साफ़ करो!", "صبح اور رات دانت صاف کرو!"),
    "boat": ("पानी के पास हमेशा बड़ों के साथ रहो!", "پانی کے پاس ہمیشہ بڑوں کے ساتھ رہو!"),
    "garden": ("पौधों को पानी दो, फूल मत तोड़ो!", "پودوں کو پانی دو، پھول مت توڑو!"),
}

COUNT = [("एक", "ایک"), ("दो", "دو"), ("तीन", "تین"), ("चार", "چار"), ("पाँच", "پانچ"),
         ("छह", "چھ"), ("सात", "سات"), ("आठ", "آٹھ"), ("नौ", "نو"), ("दस", "دس")]

WORDS = {  # learning items: English word on screen -> Hindi, Urdu
    "RED": ("लाल", "لال"), "ORANGE": ("नारंगी", "نارنجی"), "YELLOW": ("पीला", "پیلا"), "GREEN": ("हरा", "ہرا"),
    "BLUE": ("नीला", "نیلا"), "PURPLE": ("बैंगनी", "جامنی"), "PINK": ("गुलाबी", "گلابی"), "BROWN": ("भूरा", "بھورا"),
    "CIRCLE": ("गोला", "دائرہ"), "SQUARE": ("चौकोर", "چوکور"), "TRIANGLE": ("तिकोन", "تکون"), "RECTANGLE": ("आयत", "مستطیل"),
    "STAR": ("तारा", "تارا"), "HEART": ("दिल", "دل"), "OVAL": ("अंडाकार", "بیضوی"), "DIAMOND": ("हीरा", "ہیرا"),
    "COW": ("गाय", "گائے"), "DOG": ("कुत्ता", "کتا"), "CAT": ("बिल्ली", "بلی"), "DUCK": ("बतख", "بطخ"),
    "PIG": ("सूअर", "سور"), "LION": ("शेर", "شیر"), "ELEPHANT": ("हाथी", "ہاتھی"), "FROG": ("मेंढक", "مینڈک"),
    "BIRD": ("चिड़िया", "چڑیا"), "CHICK": ("चूज़ा", "چوزہ"),
    "CAR": ("गाड़ी", "گاڑی"), "BUS": ("बस", "بس"), "TRAIN": ("रेलगाड़ी", "ریل گاڑی"), "TRUCK": ("ट्रक", "ٹرک"),
    "PLANE": ("हवाई जहाज़", "ہوائی جہاز"), "BOAT": ("नाव", "کشتی"),
    "APPLE": ("सेब", "سیب"), "BANANA": ("केला", "کیلا"), "WATERMELON": ("तरबूज़", "تربوز"), "CARROT": ("गाजर", "گاجر"),
    "GREEN APPLE": ("हरा सेब", "ہرا سیب"), "BALL": ("गेंद", "گیند"), "FISH": ("मछली", "مچھلی"), "GIFT": ("तोहफ़ा", "تحفہ"),
}

HABITS = {
    "BRUSH TEETH": ("रोज़ सुबह और रात को दाँत साफ़ करो!", "روز صبح اور رات کو دانت صاف کرو!"),
    "WASH HANDS": ("खाने से पहले हाथ धोओ!", "کھانے سے پہلے ہاتھ دھوؤ!"),
    "EAT HEALTHY": ("अच्छा और सेहतमंद खाना खाओ!", "اچھا اور صحت مند کھانا کھاؤ!"),
    "TIDY UP": ("खेलने के बाद खिलौने समेटो!", "کھیلنے کے بعد کھلونے سمیٹو!"),
    "GO TO SLEEP": ("समय पर सो जाओ!", "وقت پر سو جاؤ!"),
}

LEARN_NAME = {
    "colors": ("रंग", "رنگ"), "numbers": ("एक से दस तक गिनती", "ایک سے دس تک گنتی"), "shapes": ("आकार", "شکلیں"),
    "animals": ("जानवरों के नाम", "جانوروں کے نام"), "vehicles": ("गाड़ियों के नाम", "گاڑیوں کے نام"),
    "fruits": ("फल और सब्ज़ियाँ", "پھل اور سبزیاں"), "phonics": ("A B C", "A B C"), "habits": ("अच्छी आदतें", "اچھی عادتیں"),
}

LEARN_LESSON = {
    "colors": ("हर चीज़ का अपना प्यारा रंग होता है!", "ہر چیز کا اپنا پیارا رنگ ہوتا ہے!"),
    "numbers": ("रोज़ गिनती करो, होशियार बनो!", "روز گنتی کرو، ہوشیار بنو!"),
    "shapes": ("अपने आसपास आकार ढूँढो!", "اپنے آس پاس شکلیں ڈھونڈو!"),
    "animals": ("जानवरों से प्यार करो!", "جانوروں سے پیار کرو!"),
    "vehicles": ("सड़क पर हमेशा बड़ों का हाथ पकड़ो!", "سڑک پر ہمیشہ بڑوں کا ہاتھ پکڑو!"),
    "fruits": ("फल और सब्ज़ियाँ खाओ, ताक़तवर बनो!", "پھل اور سبزیاں کھاؤ، طاقتور بنو!"),
    "phonics": ("रोज़ थोड़ा थोड़ा पढ़ो!", "روز تھوڑا تھوڑا پڑھو!"),
    "habits": ("अच्छी आदतें, सेहतमंद बच्चे!", "اچھی عادتیں، صحت مند بچے!"),
}


def L(hi, ur, en=""):
    return {"hi": hi, "ur": ur, "en": en}


def _n(who):
    return NAMES.get(who, NAMES["dudi"])


def problem_line(p, a, b, topic):
    A, B = _n(a), _n(b)
    if p in ("pop", "surprise"):
        if topic == "bubbles":
            return L("ओह हो! बुलबुला फूट गया!", "اوہو! بلبلہ پھوٹ گیا!", "Oh no! The bubble popped!")
        return L("ओह हो! गुब्बारा फट गया!", "اوہو! غبارہ پھٹ گیا!", "Oh no! The balloon popped!")
    if p == "cold":
        return L(f"ब्र्र! {A[0]} को बहुत ठंड लग रही है!", f"برر! {A[1]} کو بہت ٹھنڈ لگ رہی ہے!", f"Brrr! {A[2]} is so cold!")
    if p == "wet":
        return L(f"अरे! बारिश में {A[0]} भीग गए!", f"ارے! بارش میں {A[1]} بھیگ گئے!", f"Oh! {A[2]} got wet in the rain!")
    if p == "awake":
        return L(f"{B[0]} सो गए, पर {A[0]} को नींद नहीं आ रही।", f"{B[1]} سو گئے، پر {A[1]} کو نیند نہیں آ رہی۔", f"{B[2]} is asleep, but {A[2]} can't sleep.")
    if p == "share":
        return L("दोनों कह रहे हैं, मेरा! मेरा! झगड़ा अच्छी बात नहीं।", "دونوں کہہ رہے ہیں، میرا! میرا! جھگڑا اچھی بات نہیں۔", "Mine! Mine! Fighting is not nice.")
    return L("अरे रे! कहाँ जा रहे हो?", "ارے رے! کہاں جا رہے ہو؟", "Oh oh! Where are you going?")


def help_line(p, a, b):
    A, B = _n(a), _n(b)
    if p == "cold":
        return L(f"{B[0]} गरम तोहफ़ा ले आए! दोस्त हमेशा मदद करते हैं।", f"{B[1]} گرم تحفہ لے آئے! دوست ہمیشہ مدد کرتے ہیں۔", f"{B[2]} brings a warm gift! Friends always help.")
    if p == "wet":
        return L(f"{B[0]} छाता ले आए! अब {A[0]} नहीं भीगेंगे।", f"{B[1]} چھتری لے آئے! اب {A[1]} نہیں بھیگیں گے۔", f"{B[2]} brings an umbrella!")
    if p == "awake":
        return L(f"{B[0]} चमकता तारा ले आए। अब मीठी नींद!", f"{B[1]} چمکتا تارا لے آئے۔ اب میٹھی نیند!", f"{B[2]} brings a shiny star. Sweet dreams!")
    if p == "share":
        return L("मिलकर खेलने में ज़्यादा मज़ा है!", "مل کر کھیلنے میں زیادہ مزہ ہے!", "Playing together is more fun!")
    return L(f"{B[0]} मदद करने आ गए! दोस्त हो तो ऐसा!", f"{B[1]} مدد کرنے آ گئے! دوست ہو تو ایسا!", f"{B[2]} comes to help! What a good friend!")


def story_lines(sc, topic):
    """[(t, line)] for one story scene, by the beat that made it."""
    beat, who = sc.get("_beat"), sc.get("_who") or ["dudi", "damdam"]
    a = who[0]
    b = who[1] if len(who) > 1 else ("damdam" if a == "dudi" else "dudi")
    A, B = _n(a), _n(b)
    T = writer.TOPICS.get(topic, {})
    hero = HERO.get(topic, ("खिलौना", "کھلونا"))
    if beat == "hook":
        return [(0.2, L(f"देखो! ये क्या है? {hero[0]}!", f"دیکھو! یہ کیا ہے؟ {hero[1]}!", "Look! What is this?"))]
    if beat == "friend":
        return [(0.3, L(f"{B[0]} भी खेलने आ गए!", f"{B[1]} بھی کھیلنے آ گئے!", f"{B[2]} comes to play!"))]
    if beat == "parade":  # count the things as they pop in
        out, start = [], 1 if topic == "numbers" else 0
        for i, p in enumerate(sorted(sc.get("props", []), key=lambda p: p.get("start", 0))):
            k = min(i + start, 9)
            out.append((p.get("start", 0.5 + i * 1.1) + 0.1, L(COUNT[k][0] + "!", COUNT[k][1] + "!", "")))
        return out
    if beat == "problem":
        return [(1.3, problem_line(T.get("problem"), a, b, topic))]
    if beat == "help":
        return [(3.3, help_line(T.get("problem"), a, b))]
    if beat == "silly":
        return [(0.4, L("हा हा हा! कितना मज़ा आ रहा है!", "ہا ہا ہا! کتنا مزہ آ رہا ہے!", "Ha ha! So much fun!"))]
    if beat == "game":
        return [(0.3, L(f"{A[0]} और {B[0]} गेंद खेल रहे हैं!", f"{A[1]} اور {B[1]} گیند کھیل رہے ہیں!", "They play ball!"))]
    if beat == "eat":
        return [(0.3, L("म्म्म! फल खाने से हम ताक़तवर बनते हैं!", "ممم! پھل کھانے سے ہم طاقتور بنتے ہیں!", "Yum! Fruit makes us strong!"))]
    if beat == "dance":
        return [(0.3, L("चलो, सब मिलकर नाचो!", "چلو، سب مل کر ناچو!", "Let's all dance!"))]
    if beat == "celebrate":
        m = MORAL.get(topic, ("बहुत अच्छे!", "بہت اچھے!"))
        return [(0.4, L("शाबाश! " + m[0], "شاباش! " + m[1], ""))]
    return []


def learning_lines(sc, cat):
    kind = sc.get("_beat")
    nm = LEARN_NAME.get(cat, ("", ""))
    if kind == "intro":
        return [(0.4, L(f"चलो बच्चो, आज सीखते हैं {nm[0]}!", f"چلو بچو، آج سیکھتے ہیں {nm[1]}!", ""))]
    if kind == "recap":
        les = LEARN_LESSON.get(cat, ("", ""))
        return [(0.3, L("शाबाश! बहुत अच्छे! " + les[0], "شاباش! بہت اچھے! " + les[1], "Great job!"))]
    if kind == "item":
        it = sc["_item"]
        if "count" in it:
            n = it["count"]
            c = COUNT[n - 1]
            return [(0.45 + n * 0.3, L(f"{c[0]}! {it['sub'].title()}!", f"{c[1]}! {it['sub'].title()}!", ""))]
        if cat == "habits":
            h = HABITS.get(it["word"], (it["say"], it["say"]))
            return [(0.6, L(h[0], h[1], it["say"]))]
        if "letter" in it:
            w = it["word"].split(" is for ")[-1].upper()
            t = (it["hi"], it["ur"]) if "hi" in it else WORDS.get(w, (w.title(), w.title()))
            return [(0.6, L(f"{it['letter']} for {w.title()}! {t[0]}!", f"{it['letter']} for {w.title()}! {t[1]}!", ""))]
        t = (it["hi"], it["ur"]) if "hi" in it else WORDS.get(it["word"], (it["word"].title(), it["word"].title()))
        return [(0.6, L(f"{t[0]}! {it['word'].title()}!", f"{t[1]}! {it['word'].title()}!", ""))]
    return []


# ------------------------------------------------------------------ voice
_RUBBER = None


def _has_rubberband():
    global _RUBBER
    if _RUBBER is None:
        r = subprocess.run(["ffmpeg", "-hide_banner", "-filters"], capture_output=True, text=True)
        _RUBBER = " rubberband " in r.stdout
    return _RUBBER


def voice_filter(kid, lufs=-17.0):
    """ffmpeg chain for one TTS line.
    - trims the silence Edge adds, but keeps 60 ms before the first sound so the first syllable is never cut,
      then fades in over 12 ms (no click) and adds 80 ms of lead-in silence;
    - kid != 1: a gentle pitch + formant shift (rubberband, good quality) instead of the old sample-rate trick,
      which at 1.2-1.3x made a squeaky 'chipmunk' voice that cracked on the first words;
    - evens out loudness so every character is as loud as the others."""
    af = ("silenceremove=start_periods=1:start_threshold=-50dB:start_silence=0.06,"
          "areverse,silenceremove=start_periods=1:start_threshold=-50dB:start_silence=0.06,areverse")
    if abs(kid - 1.0) > 1e-3:
        if _has_rubberband():
            af += f",aresample=44100,rubberband=pitch={kid:.3f}:formant=shifted:pitchq=quality:transients=smooth"
        else:
            af += f",aresample=24000,asetrate=24000*{kid},aresample=44100,atempo={1 / kid:.4f}"
    # 9 Dec 2026 (owner: smoother storytelling): a gentle compressor evens out loud and soft syllables inside a line
    # before loudness is matched, so a line no longer jumps between shouty words and swallowed ones.
    af += (",aresample=44100,highpass=f=75,acompressor=threshold=-21dB:ratio=2.5:attack=6:release=90:makeup=1,"
           # 16 Dec (owner: realistic, smooth voices): less boxy low middle, clearer words on a phone speaker, a little air
           # above 8 kHz that the free voice service leaves out, sharp "s" sounds held back
           "equalizer=f=290:t=q:w=0.9:g=-2.5,equalizer=f=3300:t=q:w=0.8:g=2.5,deesser=i=0.25:m=0.5:f=0.28,"
           "aexciter=amount=0.6:drive=3:freq=7500:blend=0,"  # (20 Dec: was 1.2: it made every "s" and "ch" 3-5 dB sharper)
           f"afade=t=in:d=0.012,adelay=80,loudnorm=I={lufs:g}:TP=-2:LRA=9,aresample=44100")  # (25 Dec: -17 or a mood's own, saga.MOOD_VOICE)
    return af


def soften_s(wav, ceiling_db=-15.0):
    """20 Dec 2026 (owner: realistic, smooth voices): the hiss of "s", "sh" and "ch" came out nearly as loud as the vowels, about
    every two seconds. Only those moments are turned down, and only above 4.2 kHz: there the sound may reach `ceiling_db` under
    the line's own loud syllables (a natural recording has -12 to -15). Everything else stays exactly as it was."""
    import wave

    import numpy as np
    from scipy.ndimage import gaussian_filter1d, minimum_filter1d
    from scipy.signal import butter, sosfiltfilt
    with wave.open(wav, "rb") as f:
        pr = f.getparams()
        if pr.sampwidth != 2 or pr.nchannels != 1 or pr.nframes < 4000:
            return
        x = np.frombuffer(f.readframes(pr.nframes), dtype="<i2").astype(np.float64) / 32768
    sr = pr.framerate
    hi = sosfiltfilt(butter(2, 4200, "hp", fs=sr, output="sos"), x)

    def level(y, ms=8):
        return np.sqrt(np.maximum(0, gaussian_filter1d(y ** 2, sr * ms / 2000)) + 1e-12)
    voice = np.percentile(level(x - hi, 20)[::64], 90)  # the loud syllables without the hiss
    e = level(hi)
    top = voice * 10 ** (ceiling_db / 20)
    g = np.where(e > top, (top / e) ** .9, 1.0)
    g = gaussian_filter1d(minimum_filter1d(g, int(sr * .006) | 1), sr * .003)  # opens and closes in a few milliseconds: no clicks
    y = x - hi * (1 - g)
    with wave.open(wav, "wb") as f:
        f.setparams(pr)
        f.writeframes((np.clip(y, -1, 1) * 32767).astype("<i2").tobytes())


class Voice:
    def __init__(self, cfg, cache_dir):
        self.voice = cfg.get("voice", "hi-IN-SwaraNeural")
        self.script = cfg.get("script", "hi")
        self.rate = cfg.get("rate", "-8%")
        self.pitch = cfg.get("pitch", "+6Hz")
        # child voice: Edge has no Hindi/Urdu kid voice, so the adult voice is made smaller (pitch + formants up,
        # same speed) -- sounds like a little kid. 1.0 turns it off.
        self.kid = float(cfg.get("kid_shift", 1.0))
        self.dir = cache_dir
        os.makedirs(cache_dir, exist_ok=True)
        self.fallbacks = 0

    def _edge(self, text, mp3, voice=None, rate=None, pitch=None):
        import edge_tts

        async def go():
            await edge_tts.Communicate(text, voice or self.voice, rate=rate or self.rate, pitch=pitch or self.pitch).save(mp3)
        asyncio.run(go())
        return os.path.exists(mp3) and os.path.getsize(mp3) > 1000

    def make(self, line, prof=None):
        """-> (wav path, seconds). prof: a character's own voice {voice, rate, pitch, kid} (bot/saga.py)."""
        text = line[(prof or {}).get("script", self.script)] or line[self.script]  # studio-v2: Urdu voices read the Urdu line
        # Dec 8: "..." made Edge stop for a long breath in the middle of a line (owner: it talks haltingly)
        text = re.sub(r"\s*(\.\.\.|…)+\s*", ", ", text).strip(" ,") or text
        text = re.sub(r",\s*([!?।؟])", r"\1", text)
        p = prof or {}
        vo, ra, pi, kid = p.get("voice", self.voice), p.get("rate", self.rate), p.get("pitch", self.pitch), float(p.get("kid", self.kid))
        lufs = float(p.get("lufs", -17.0))
        key = hashlib.md5((f"v4|{vo}|{ra}|{pi}|{kid}|{text}" + (f"|{lufs:g}" if lufs != -17.0 else "")).encode()).hexdigest()[:16]
        wav = os.path.join(self.dir, key + ".wav")
        if not os.path.exists(wav):
            mp3 = wav[:-4] + ".mp3"
            ok = False
            # 9 Dec 2026: the service sometimes drops a line ("closed the connection before sending any audio");
            # wait a little longer each time, then try the same words without odd punctuation, then a sister voice,
            # before the robot backup voice is ever used
            simple = re.sub(r"[^\w\s,.!?।؟،'-]", "", text).strip() or text
            alt = {"hi-IN-MadhurNeural": "hi-IN-SwaraNeural", "hi-IN-SwaraNeural": "hi-IN-MadhurNeural",
                   "ur-PK-UzmaNeural": "ur-IN-GulNeural", "ur-PK-AsadNeural": "ur-IN-SalmanNeural"}.get(vo, vo)
            tries = [(text, vo)] * 4 + [(simple, vo), (simple, vo), (simple, alt), (simple, alt)]
            for i, (tx, vv) in enumerate(tries):
                try:
                    ok = self._edge(tx, mp3, vv, ra, pi)
                except Exception as e:  # network / service hiccup
                    print("tts retry:", str(e)[:120])
                if ok:
                    break
                time.sleep(min(8.0, 1.0 + 1.5 * i))
            if ok:
                af = voice_filter(kid, lufs)
                subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", mp3, "-af", af, "-ac", "1", "-ar", "44100", wav], check=True)
                try:
                    soften_s(wav)
                except Exception as e:  # never lose a line over the polish
                    print("soften_s skipped:", repr(e)[:120])
            else:
                self.fallbacks += 1
                exe = shutil.which("espeak-ng") or shutil.which("espeak")
                subprocess.run([exe, "-v", "hi" if self.script == "hi" else "ur", "-s", "130", "-w", wav, line["hi" if self.script == "hi" else "ur"]],
                               check=True, capture_output=True)
        r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", wav],
                           capture_output=True, text=True)
        return wav, float(r.stdout.strip() or 1.5)


def apply(story, topic, voice):
    """Add narrator lines to every scene of a story (in place). Babble that would talk over the
    narrator is dropped, old English narrator words are replaced, scenes grow to fit the voice."""
    learning = story.get("format") == "learning"
    for sc in story["scenes"]:
        if sc.get("_narrated"):
            continue
        lines = learning_lines(sc, topic) if learning else story_lines(sc, topic)
        if not lines:
            continue
        says = [e for e in sc.get("say", []) if e[1] != "narrator"]
        busy, events = [], []
        for t, line in lines:
            wav, d = voice.make(line)
            events.append([round(t, 2), "narrator", dict(line, wav=wav, dur=round(d, 2))])
            busy.append((t - 0.15, t + d + 0.15))
        says = [e for e in says if not any(a <= e[0] <= b for a, b in busy)]
        sc["say"] = says + events
        end = max(b for _, b in busy) + 0.6
        if end > sc.get("duration", 5):
            sc["duration"] = round(end, 2)
        sc["_narrated"] = True
    story["narrated"] = True
    return story


# ------------------------------------------------------------------ subtitles
def srt(timed_lines, script):
    """timed_lines: [(start, end, line)] -> SRT text in one script."""
    def ts(x):
        ms = int(round(x * 1000))
        return f"{ms // 3600000:02d}:{ms // 60000 % 60:02d}:{ms // 1000 % 60:02d},{ms % 1000:03d}"
    out = []
    for i, (a, b, line) in enumerate(timed_lines, 1):
        out.append(f"{i}\n{ts(a)} --> {ts(b)}\n{line[script]}\n")
    return "\n".join(out)


def timed_lines(story, fmt, scene_range=None, offset=0.0):
    import engine
    scenes, _ = engine.compile_story(story, fmt, scene_range)
    out = []
    for sc in scenes:
        for e in sc.get("say", []):
            if isinstance(e[2], dict) and e[2].get("hi"):  # narrator and the characters' spoken lines
                a = offset + sc["_t0"] + e[0]
                out.append((a, a + max(e[2].get("dur", 1.5), 1.0), e[2]))
    return sorted(out, key=lambda x: x[0])


# ------------------------------------------------------------------ posting text
def names(topic):
    info = writer.info(topic)
    return info["tr"]["hi"], info["tr"]["ur"], info["en"]


def lesson(topic):
    return MORAL.get(topic) or LEARN_LESSON.get(topic) or ("", "")


SEARCH = {  # what parents type into YouTube, in English / Roman Urdu, first in the title
    "phonics": "ABC Song for Kids | A for Apple", "colors": "Learn Colors for Kids | Colors Song",
    "numbers": "Counting 1 to 10 for Kids | Numbers Song", "shapes": "Learn Shapes for Kids | Shapes Song",
    "animals": "Animal Sounds for Kids | Animals Song", "vehicles": "Vehicles for Kids | Car Bus Train Song",
    "fruits": "Fruits and Vegetables for Kids", "habits": "Good Habits for Kids | Good Manners",
    "bedtime": "Bedtime Song for Kids | Lullaby", "bath": "Bath Song for Kids", "abc": "ABC Blocks | Alphabet for Kids",
    "brushing": "Brush Your Teeth Song for Kids", "tidy": "Clean Up Song for Kids", "train": "Choo Choo Train Song for Kids",
    "moon": "Chanda Mama | Moon Song for Kids", "birthday": "Happy Birthday Party for Kids", "rain": "Rain Song for Kids",
}


def title(topic, brand, kind, minutes=None):
    hi, ur, en = names(topic)
    lead = SEARCH.get(topic) or f"{en} | Kids Cartoon"
    if kind == "main":
        more = f" | {minutes} Min" if minutes else ""
        for t in (f"{lead} | {hi} | {ur}{more} | Urdu Hindi Cartoon | {brand}", f"{lead} | {ur} | {hi}{more} | {brand}",
                  f"{lead.split(' | ')[0]} | {ur} | {hi}{more} | {brand}"):
            if len(t) <= 100:
                return t
        return t[:100]
    for t in (f"{lead.split(' | ')[0]} | {ur} | {hi} #shorts #urducartoon", f"{lead.split(' | ')[0]} | {ur} #shorts #urducartoon"):
        if len(t) <= 100:
            return t
    return t[:100]


def description(topic, brand, kind, chapters_text=""):
    hi, ur, en = names(topic)
    les = lesson(topic)
    learning = topic in writer.LEARN
    A, B = NAMES["dudi"], NAMES["damdam"]  # this video's pair of friends
    if learning:
        l1, l2 = f"{A[0]} और {B[0]} के साथ आओ मिलकर सीखें, आसान हिंदी में।", f"{A[1]} اور {B[1]} کے ساتھ آؤ مل کر سیکھیں، آسان اردو میں۔"
    else:
        l1, l2 = f"{A[0]} और {B[0]} की प्यारी कहानी, आसान हिंदी में।", f"{A[1]} اور {B[1]} کی پیاری کہانی، آسان اردو میں۔"
    head = (f"🌈 {hi}! {l1}\n🌈 {ur}! {l2}\n\n"
            f"✨ सीख: {les[0]}\n✨ سبق: {les[1]}\n")
    tagline = "#hindicartoon #urducartoon #kidscartoon #moralstories #" + brand.replace(" ", "").lower()
    if kind != "main":
        return f"{head}\n#shorts {tagline}"
    body = head + "\n"
    if chapters_text:
        body += chapters_text + "\n\n"
    body += (f"{en}: a cartoon for kids in Hindi & Urdu with {A[2]} and {B[2]}. Simple words, a good lesson in every story, "
             "and learning videos for colors, numbers, ABC, animals and good habits.\n\n"
             f"🔔 {brand} को सब्सक्राइब करें | سبسکرائب کریں — नई कहानियाँ रोज़ | نئی کہانیاں روز!\n\n{tagline}")
    return body


def tags(topic, brand, kind):
    base = ["hindi cartoon", "urdu cartoon", "cartoon in hindi", "cartoon in urdu", "hindi kahaniya", "urdu kahani",
            "moral stories for kids", "bachon ki kahani", "kids cartoon hindi"]
    if kind != "main":
        base = ["shorts"] + base
    kw = list(writer.tags(topic, brand, kind))
    out = []
    # topic words first: vidIQ sends only the first 15 tags to YouTube
    lead = ["shorts"] if kind != "main" else []
    try:  # what parents really type on YouTube today (bot/growth.py research)
        from . import growth
        lead += growth.top_for(topic, 6)
    except Exception:
        pass
    for t in lead + kw + [b for b in base if b != "shorts"] + [f"{NAMES['dudi'][2]} {NAMES['damdam'][2]}", brand]:
        if t not in out and t != "Dudi Dam Dam":
            out.append(t)
    return out


def _merge_auto_topics():  # hero line, lesson and search title of the trend engine's topics
    import sys
    from . import autodata
    from .trend_engine import merge_one
    for _k, _A in autodata.topics().items():
        try:
            merge_one(_k, _A, narrate=sys.modules[__name__])
        except Exception as e:
            print("auto topic skipped:", _k, e)


_merge_auto_topics()
