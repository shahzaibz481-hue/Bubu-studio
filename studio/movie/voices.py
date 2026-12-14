"""Character voices (Phase 22): Mishi and Bobo each sound like themselves in every episode, and the emotion of a line
changes how it is said. Zero cost: Microsoft Edge's free neural voices (pip edge-tts; no account, no key, no credits)
made childlike by our own pitch + formant shift (bot/narrate.py voice_filter), and offline engines as fallbacks.

Voice identity (config.json "movie" -> "voices" can override):
  Mishi  girl, 6-7, bright and quick:  ur-PK-UzmaNeural (Pakistani Urdu), +28 Hz, kid shift 1.24
  Bobo   boy, about 9, cheeky:          ur-PK-AsadNeural  (Pakistani Urdu), +14 Hz, kid shift 1.16
Emotion changes rate / pitch / volume (excited faster and higher, a whisper soft, angry louder, sad slower...).
A line made by a fallback engine (Piper / eSpeak: one shared, flatter voice) is marked, and the quality gate puts the
video on NEEDS REWORK instead of passing a robotic voice as finished.
"""
import asyncio
import hashlib
import math
import os
import re
import shutil
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

PROFILES = {
    "mishi": dict(voice="ur-PK-UzmaNeural", script="ur", rate=6, pitch=28, volume=0, kid=1.24, alt="hi-IN-SwaraNeural"),
    "bobo": dict(voice="ur-PK-AsadNeural", script="ur", rate=4, pitch=14, volume=0, kid=1.16, alt="hi-IN-MadhurNeural"),
}
# emotion -> (rate %, pitch Hz, volume %)
EMOTION = {"neutral": (0, 0, 0), "happy": (4, 6, 4), "laugh": (6, 10, 8), "excited": (10, 16, 10), "surprised": (6, 18, 8),
           "shock": (8, 22, 14), "scared": (10, 12, -6), "angry": (6, 4, 18), "sad": (-12, -10, -10), "confused": (-4, 6, 0),
           "suspicious": (-8, -6, -8), "sheepish": (-2, 4, -10), "smug": (-4, 0, 0), "whisper": (-8, 0, -40), "shout": (6, 10, 22),
           "full_mouth": (-6, -4, -6)}


def _edge(text, voice, rate, pitch, volume, mp3):
    import edge_tts

    async def go():
        await edge_tts.Communicate(text, voice, rate=f"{rate:+d}%", pitch=f"{pitch:+d}Hz", volume=f"{volume:+d}%").save(mp3)
    asyncio.run(go())
    return os.path.exists(mp3) and os.path.getsize(mp3) > 1500


def _post(src, wav, kid, emo):
    """Child voice (pitch + formants up), clean-up and loudness; a full mouth sounds muffled."""
    sys.path.insert(0, ROOT)
    from bot.narrate import voice_filter
    af = voice_filter(kid)
    if emo == "full_mouth":
        af += ",lowpass=f=1500,highpass=f=180"
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", src, "-af", af, "-ac", "1", "-ar", "44100", wav], check=True)


def _seconds(wav):
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", wav], capture_output=True, text=True)
    try:
        return float(r.stdout.strip())
    except ValueError:
        return 0.0


def _dev_voice(text_hi, wav):
    """ONLY for building the engine without internet (BUBU_DEV_VOICE=1): a hum with one pulse per syllable, so lip-sync
    and timing can be tested. Never a production voice: the gate fails any video that contains it."""
    from .lipsync import syllables
    import numpy as np
    from scipy.io import wavfile
    n = max(1, len(syllables(text_hi)))
    sr = 44100
    d = 0.19 * n + 0.25
    t = np.arange(int(d * sr)) / sr
    act = d - 0.2
    env = np.where(t < act, np.sin(np.pi * t * n / act) ** 2, 0.0)
    wavfile.write(wav, sr, (0.5 * np.sin(2 * np.pi * 220 * t) * env).astype(np.float32))


def say(who, line, out_dir, cfg=None):
    """One line in the character's voice. line: {"hi", "ur", "emo"}. -> {"wav", "dur", "engine", "voice"}."""
    prof = dict(PROFILES[who], **((cfg or {}).get("voices", {}).get(who, {})))
    emo = line.get("voice_emo") or line.get("emo", "neutral")
    dr, dp, dv = EMOTION.get(emo, (0, 0, 0))
    text = line.get(prof["script"]) or line["hi"]
    text = re.sub(r"\s*(\.\.\.|…)+\s*", ", ", text).strip(" ,")
    key = hashlib.md5(f"m1|{who}|{prof}|{emo}|{text}".encode()).hexdigest()[:16]
    os.makedirs(out_dir, exist_ok=True)
    wav = os.path.join(out_dir, f"{who}_{key}.wav")
    meta = wav + ".json"
    if os.path.exists(wav) and os.path.exists(meta):
        import json
        return json.load(open(meta))
    engine = None
    if os.environ.get("BUBU_DEV_VOICE") == "1":
        _dev_voice(line["hi"], wav)
        engine = "dev-hum (not a voice)"
    else:
        mp3 = wav[:-4] + ".mp3"
        for v in (prof["voice"], prof.get("alt")):
            if not v:
                continue
            t = text if v == prof["voice"] or v.startswith(prof["script"]) else line.get("hi", text)
            for attempt in range(4):
                try:
                    if _edge(t, v, prof["rate"] + dr, prof["pitch"] + dp, prof["volume"] + dv, mp3):
                        _post(mp3, wav, prof["kid"], emo)
                        engine = f"edge:{v}"
                        break
                except Exception as e:
                    print("voice retry:", who, str(e)[:120])
                import time
                time.sleep(1.5 * (attempt + 1))
            if engine:
                break
        if not engine:  # offline: one shared fallback voice, marked so the gate sends the video back
            sys.path.insert(0, ROOT)
            from bot import narrate
            vv = narrate.Voice({"script": "hi", "kid_shift": prof["kid"]}, out_dir)
            vv.edge_down = True
            w2, _ = vv.make({"hi": line["hi"], "ur": line.get("ur", line["hi"])})
            shutil.copy(w2, wav)
            engine = "fallback:" + ",".join(vv.used) + " (robotic, NEEDS REWORK)"
    res = {"wav": wav, "dur": round(_seconds(wav), 3), "engine": engine, "voice": prof["voice"], "who": who, "emo": emo}
    import json
    json.dump(res, open(meta, "w"))
    return res
