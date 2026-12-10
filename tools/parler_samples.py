"""Voice samples from Indic Parler-TTS (AI4Bharat, Apache 2.0, free, runs on CPU) for Munna and Mama, next to
today's Edge voices, so the owner can compare (run by .github/workflows/parler-samples.yml; owner said "add kro", 9 Dec 2026).

The voice is described in words (a young girl / a young boy, cheerful, clear). Same lines as tools/voice_samples.py.
Output: out/parler/*.mp3 + notes.md. Nothing in the daily videos changes until the owner picks a sample.
"""
import os
import subprocess
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

MODEL = "ai4bharat/indic-parler-tts"
LINES = {  # (Hindi, Urdu)
    "munna": [("मामा! देखो, मेरी गेंद पेड़ पे अटक गई!", "ماما! دیکھو، میری گیند پیڑ پہ اٹک گئی!"),
              ("सच्ची? थैंक यू मामा! तुम मेरे बेस्ट फ्रेंड हो!", "سچی؟ تھینک یو ماما! تم میرے بیسٹ فرینڈ ہو!")],
    "mama": [("फ़िक्र मत करो मुन्ना, मैं हूँ ना!", "فکر مت کرو منا، میں ہوں نا!"),
             ("चलो, मिल के पेड़ हिलाते हैं! एक, दो, तीन!", "چلو، مل کے پیڑ ہلاتے ہیں! ایک، دو، تین!")],
}
CLEAR = "The recording is very clear, close-up, with no background noise."
OPTIONS = {  # letter: (note for the owner, script, description)
    "munna": {
        "P1": ("Parler, Hindi, little girl, cheerful", "hi",
               f"A little girl speaks in a cheerful, sweet, high-pitched and expressive voice at a moderate pace. {CLEAR}"),
        "P2": ("Parler, Hindi, Divya (female) voice, very high and playful", "hi",
               f"Divya speaks in a very high-pitched, playful, childlike and animated voice at a slightly fast pace. {CLEAR}"),
        "P3": ("Parler, Urdu text, little girl", "ur",
               f"A little girl speaks in a cheerful, sweet, high-pitched and expressive voice at a moderate pace. {CLEAR}"),
    },
    "mama": {
        "P1": ("Parler, Hindi, young boy, friendly", "hi",
               f"A young boy speaks in a friendly, energetic and expressive voice with a slightly high pitch at a moderate pace. {CLEAR}"),
        "P2": ("Parler, Hindi, Rohit (male) voice, young and lively", "hi",
               f"Rohit speaks in a young, lively, slightly high-pitched and expressive voice at a moderate pace. {CLEAR}"),
        "P3": ("Parler, Urdu text, young boy", "ur",
               f"A young boy speaks in a friendly, energetic and expressive voice with a slightly high pitch at a moderate pace. {CLEAR}"),
    },
}


def to_mp3(wavs, out_mp3, tmp):
    gap = os.path.join(tmp, "gap.wav")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "lavfi", "-i", "anullsrc=r=44100:cl=mono", "-t", "0.5", gap], check=True)
    lst = out_mp3 + ".txt"
    open(lst, "w").write("".join(f"file '{w}'\nfile '{gap}'\n" for w in wavs))
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", lst, "-af", "loudnorm=I=-17:TP=-2",
                    "-ar", "44100", "-ac", "1", "-b:a", "128k", out_mp3], check=True)
    os.remove(lst)


def edge_now(out, notes):
    """Today's voices (bot/munna.py) for comparison."""
    from bot import munna, narrate, saga  # noqa: F401  (munna sets saga.VOICES)
    from bot.narrate import L
    v = narrate.Voice({"voice": "hi-IN-SwaraNeural", "script": "hi"}, os.path.join(out, "cache"))
    notes.append("## aaj wali awaaz (NOW)")
    for who in LINES:
        wavs = [v.make(L(hi, ur), saga.VOICES[who])[0] for hi, ur in LINES[who]]
        to_mp3(wavs, os.path.join(out, f"{who}_NOW.mp3"), out)
        notes.append(f"- **{who} NOW**: aaj wali awaaz (Edge {saga.VOICES[who]['voice']})")


def main():
    out = os.path.join(ROOT, "out", "parler")
    os.makedirs(out, exist_ok=True)
    notes = ["# Indic Parler-TTS awaaz samples (Munna & Mama)", "",
             "Har character ke liye NOW (aaj wali) aur P1/P2/P3 (nayi, free AI) sun kar batayein kaunsi pasand hai.",
             f"Model: {MODEL} (Apache 2.0, free, GitHub machine par CPU se bani).", ""]
    import numpy as np
    import soundfile as sf
    import torch
    from parler_tts import ParlerTTSForConditionalGeneration
    from transformers import AutoTokenizer
    t0 = time.time()
    if not os.environ.get("HF_TOKEN"):
        sys.exit("HF_TOKEN missing: the Indic Parler-TTS page is gated (free Hugging Face account + accept its terms + read token "
                 "saved as the GitHub secret HF_TOKEN).")
    os.environ["HF_TOKEN"] = os.environ["HF_TOKEN"].strip()  # a space or new line pasted with the token breaks it
    from huggingface_hub import HfApi
    try:  # say plainly what is wrong (never prints the token)
        me = HfApi().whoami()
        print("Hugging Face login OK:", me.get("name"), "| token type:", (me.get("auth") or {}).get("accessToken", {}).get("role"), flush=True)
    except Exception as e:
        t_ = os.environ["HF_TOKEN"]  # shape only, never the token itself
        print(f"token shape: length {len(t_)}, starts with hf_: {t_.startswith('hf_')}, only letters/digits/_: {t_.replace('_', '').isalnum()}", flush=True)
        sys.exit(f"HF_TOKEN not accepted by Hugging Face (wrong or incomplete token?): {str(e)[:200]}")
    try:
        HfApi().hf_hub_download(MODEL, "config.json")
    except Exception as e:
        sys.exit(f"Logged in, but no access to {MODEL} yet (accept its terms on the model page / approval pending?): {str(e)[:300]}")
    model = ParlerTTSForConditionalGeneration.from_pretrained(MODEL).to("cpu")
    tok = AutoTokenizer.from_pretrained(MODEL)
    dtok = AutoTokenizer.from_pretrained(model.config.text_encoder._name_or_path)
    sr = model.config.sampling_rate
    print(f"model loaded in {time.time() - t0:.0f}s", flush=True)
    for who, opts in OPTIONS.items():
        notes.append(f"## {who}")
        for letter, (desc_note, script, desc) in opts.items():
            wavs = []
            for i, (hi, ur) in enumerate(LINES[who]):
                torch.manual_seed(7 + i)
                t1 = time.time()
                d = dtok(desc, return_tensors="pt")
                p = tok(hi if script == "hi" else ur, return_tensors="pt")
                with torch.no_grad():
                    gen = model.generate(input_ids=d.input_ids, attention_mask=d.attention_mask,
                                         prompt_input_ids=p.input_ids, prompt_attention_mask=p.attention_mask)
                audio = gen.cpu().numpy().squeeze().astype(np.float32)
                w = os.path.join(out, f"{who}_{letter}_{i}.wav")
                sf.write(w, audio, sr)
                wavs.append(w)
                print(f"{who} {letter} line {i}: {len(audio) / sr:.1f}s audio in {time.time() - t1:.0f}s", flush=True)
            to_mp3(wavs, os.path.join(out, f"{who}_{letter}.mp3"), out)
            notes.append(f"- **{who} {letter}**: {desc_note}")
        notes.append("")
    try:
        edge_now(out, notes)
    except Exception as e:  # the comparison is a bonus; the Parler samples are the point
        notes.append(f"(aaj wali awaaz ka sample nahi bana: {e})")
    open(os.path.join(out, "notes.md"), "w").write("\n".join(notes))
    print("\n".join(notes))


if __name__ == "__main__":
    main()
