"""Lip-sync for Hindi / Urdu dialogue (Phase 22): the mouth says the actual words.

No outside program and no AI: Devanagari is written the way it is spoken, so every syllable of the line gives its
mouth shape (viseme) directly:
  vowels   अ आ (a, aa) -> open;  इ ई ए ऐ (i, ii, e, ai) -> wide;  उ ऊ ओ औ (u, uu, o, au) -> round
  consonants  प फ ब भ म (p, ph, b, bh, m) -> lips closed before the vowel;  फ़ व (f, v/w) -> lip on teeth
              the rest are carried by the vowel that follows (as in all cartoon lip-sync)
and the recorded voice gives the timing: the loudness envelope is measured every 10 ms, the syllable nuclei are its
peaks, and the syllables of the text are laid onto the voiced stretches in order (time-warped when the peak count
differs). Silence closes the mouth; louder syllables open it wider. The result is one set of mouth values per video
frame (open / wide / round / closed), used by studio/movie/acting.py only for the character who is speaking.
"""
import json
import math
import subprocess

# Devanagari
VOWEL_SIGNS = {"ा": "aa", "ि": "i", "ी": "ii", "ु": "u", "ू": "uu", "ृ": "ri", "े": "e", "ै": "ai", "ो": "o", "ौ": "au", "ॉ": "o", "ॅ": "e"}
VOWELS = {"अ": "a", "आ": "aa", "इ": "i", "ई": "ii", "उ": "u", "ऊ": "uu", "ऋ": "ri", "ए": "e", "ऐ": "ai", "ओ": "o", "औ": "au", "ऑ": "o"}
LABIAL = set("पफबभम")
LABIODENTAL = {"व", "फ़"}
HALANT, NUKTA, ANUSVARA, CHANDRA, VISARGA = "्", "़", "ं", "ँ", "ः"

# viseme -> mouth values (open, wide, round)
VISEME = {"a": (0.55, 0.15, 0.0), "aa": (0.8, 0.2, 0.0), "i": (0.28, 0.7, 0.0), "ii": (0.3, 0.8, 0.0), "e": (0.42, 0.6, 0.0),
          "ai": (0.6, 0.45, 0.0), "u": (0.25, 0.0, 0.85), "uu": (0.28, 0.0, 1.0), "o": (0.5, 0.0, 0.8), "au": (0.6, 0.0, 0.7),
          "ri": (0.35, 0.3, 0.2)}


def is_consonant(ch):
    return "क" <= ch <= "ह" or ch in "क़ख़ग़ज़ड़ढ़फ़य़"


def syllables(text):
    """-> [(vowel, onset)] for each spoken syllable; onset is 'closed' (p b m), 'teeth' (f v) or None.
    Word-final inherent 'a' is silent in Hindi/Urdu speech (schwa deletion) and is dropped."""
    out = []
    words = [w for w in text.replace("‍", "").split() if w]
    for w in words:
        i, syl = 0, []
        while i < len(w):
            ch = w[i]
            if ch in VOWELS:
                syl.append([VOWELS[ch], None, False])
                i += 1
                continue
            if is_consonant(ch):
                onset = "closed" if ch in LABIAL else None
                j = i + 1
                if j < len(w) and w[j] == NUKTA:
                    if ch == "फ":
                        onset = "teeth"
                    j += 1
                if ch == "व":
                    onset = "teeth"
                if j < len(w) and w[j] == HALANT:  # a cluster: no vowel of its own
                    if onset and syl:
                        pass
                    i = j + 1
                    pending = onset
                    if pending and i < len(w):
                        syl.append(["", pending, True])  # remembered for the next vowel
                    continue
                if j < len(w) and w[j] in VOWEL_SIGNS:
                    syl.append([VOWEL_SIGNS[w[j]], onset, False])
                    j += 1
                else:
                    syl.append(["a", onset, True])  # inherent vowel
                i = j
                continue
            i += 1  # anusvara, chandrabindu, punctuation...
        # merge the remembered onsets of clusters into the next syllable
        merged = []
        for v, on, inh in syl:
            if v == "" and merged is not None:
                merged.append(["", on, True])
                continue
            if merged and merged[-1][0] == "":
                on = on or merged.pop()[1]
            merged.append([v, on, inh])
        merged = [m for m in merged if m[0]]
        if len(merged) > 1 and merged[-1][0] == "a" and merged[-1][2]:  # schwa deletion at the word's end
            merged.pop()
        # medial schwa deletion (tum-ne, not tu-ma-ne): an inherent 'a' between a full vowel and another syllable
        k = 1
        while k < len(merged) - 1:
            if merged[k][0] == "a" and merged[k][2] and not merged[k - 1][2]:
                on = merged[k][1]
                merged.pop(k)
                if on and not merged[k][1]:
                    merged[k][1] = on  # the closed lips of म still show before the next vowel
                continue
            k += 1
        out += [(v, on) for v, on, _ in merged]
    return out


def envelope(wav, fps=100):
    """Loudness (0..1) every 10 ms, from the voice file."""
    import numpy as np
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", wav, "-ac", "1", "-ar", "16000", "-f", "s16le", "-"],
                         capture_output=True, check=True).stdout
    x = np.frombuffer(raw, dtype=np.int16).astype("float32") / 32768.0
    hop = 16000 // fps
    n = max(1, len(x) // hop)
    rms = np.array([math.sqrt(float((x[i * hop:(i + 1) * hop] ** 2).mean()) + 1e-12) for i in range(n)])
    k = np.ones(5) / 5
    rms = np.convolve(rms, k, mode="same")
    top = float(np.percentile(rms, 97)) or 1e-6
    return np.clip(rms / top, 0, 1.2)


def track(text, wav, fps_video=30, lead=0.04):
    """-> {"fps", "frames": [{"open","wide","round","closed"}...], "syllables", "peaks", "voiced_s"} for one line.
    lead: the mouth moves a hair before the sound (it reads more natural)."""
    import numpy as np
    env = envelope(wav)
    sy = syllables(text) or [("a", None)]
    voiced = env > 0.12
    vt = np.cumsum(voiced) / 100.0  # voiced seconds so far
    total_v = float(vt[-1]) if len(vt) else 0.0
    # syllable centres: spread over the VOICED time (pauses are skipped), then snapped to the nearest loudness peak
    peaks = [i for i in range(1, len(env) - 1) if env[i] >= env[i - 1] and env[i] >= env[i + 1] and env[i] > 0.25]
    centres = []
    for k in range(len(sy)):
        target = (k + 0.5) / len(sy) * total_v
        idx = int(np.searchsorted(vt, target))
        idx = min(max(idx, 0), len(env) - 1)
        if peaks:
            near = min(peaks, key=lambda p: abs(p - idx))
            if abs(near - idx) <= 8:
                idx = near
        centres.append(idx / 100.0)
    dur = len(env) / 100.0
    nf = int(math.ceil(dur * fps_video))
    frames = []
    for f in range(nf):
        t = f / fps_video + lead
        e = float(env[min(int(t * 100), len(env) - 1)])
        # the syllable whose centre is nearest decides the shape; blend with the next one
        j = min(range(len(centres)), key=lambda k: abs(centres[k] - t))
        v, onset = sy[j]
        o, w, r = VISEME.get(v, VISEME["a"])
        closed = False
        if onset and centres[j] - 0.07 <= t <= centres[j] - 0.015:
            closed = onset == "closed"
            if onset == "teeth":
                o, w, r = 0.12, 0.35, 0.0
        loud = min(1.0, e / 0.6)
        if e < 0.1:  # silence: mouth rests
            o, w, r = 0.0, w * 0.3, r * 0.3
        frames.append({"open": round(o * (0.45 + 0.65 * loud), 3), "wide": round(w * (0.6 + 0.4 * loud), 3),
                       "round": round(r * (0.6 + 0.4 * loud), 3), "closed": closed})
    return {"fps": fps_video, "frames": frames, "syllables": [f"{v}{'/' + o if o else ''}" for v, o in sy],
            "centres": [round(c, 3) for c in centres], "voiced_s": round(total_v, 2), "dur": round(dur, 3)}


def at(trk, t_local):
    """Mouth values of a line's track at seconds into the line (None outside it)."""
    if not trk or t_local < 0:
        return None
    i = int(t_local * trk["fps"])
    if i >= len(trk["frames"]):
        return None
    return trk["frames"][i]


def correlation(trk, wav):
    """Lip-sync check: how well the mouth opening follows the loudness of the voice (Pearson r, frame by frame)."""
    import numpy as np
    env = envelope(wav)
    fps = trk["fps"]
    mo = np.array([0.0 if f.get("closed") else f["open"] + 0.6 * f["round"] + 0.3 * f["wide"] for f in trk["frames"]])  # how far the lips part
    ev = np.array([float(env[min(int(i / fps * 100), len(env) - 1)]) for i in range(len(mo))])
    if mo.std() < 1e-6 or ev.std() < 1e-6:
        return 0.0
    return float(np.corrcoef(mo, ev)[0, 1])


if __name__ == "__main__":
    import sys
    for line in sys.argv[1:]:
        print(line, json.dumps(syllables(line), ensure_ascii=False))
