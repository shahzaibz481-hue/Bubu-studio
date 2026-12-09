"""Voice samples for the owner to choose Munna's, Mama's and the narrator's voices (run by .github/workflows/voice-test.yml).

Every option says the same short lines, so the owner can compare on his phone and pick one letter per character.
Output: out/voices/*.mp3 + notes.md (what each letter is).
"""
import os
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from bot import narrate  # noqa: E402
from bot.narrate import L  # noqa: E402

LINES = {
    "munna": [L("मामा! देखो, मेरी गेंद पेड़ पे अटक गई!", "ماما! دیکھو، میری گیند پیڑ پہ اٹک گئی!"),
              L("सच्ची? थैंक यू मामा! तुम मेरे बेस्ट फ्रेंड हो!", "سچی؟ تھینک یو ماما! تم میرے بیسٹ فرینڈ ہو!")],
    "mama": [L("फ़िक्र मत करो मुन्ना, मैं हूँ ना!", "فکر مت کرو منا، میں ہوں نا!"),
             L("चलो, मिल के पेड़ हिलाते हैं! एक, दो, तीन!", "چلو، مل کے پیڑ ہلاتے ہیں! ایک، دو، تین!")],
    "narrator": [L("एक दिन, मुन्ना और मामा पार्क में खेल रहे थे।", "ایک دن، منا اور ماما پارک میں کھیل رہے تھے۔"),
                 L("और फिर दोनों ने मिल के एक बड़ा सा ख़ज़ाना ढूँढ लिया!", "اور پھر دونوں نے مل کے ایک بڑا سا خزانہ ڈھونڈ لیا!")],
}
OPTIONS = {
    "munna": {
        "A": ("now: Hindi Swara, child shift 1.16", dict(voice="hi-IN-SwaraNeural", rate="+7%", pitch="+8Hz", kid=1.16)),
        "B": ("Hindi Swara, light child shift", dict(voice="hi-IN-SwaraNeural", rate="+5%", pitch="+14Hz", kid=1.06)),
        "C": ("Pakistani Urdu Uzma, light child shift", dict(voice="ur-PK-UzmaNeural", rate="+5%", pitch="+12Hz", kid=1.07, script="ur")),
        "D": ("Pakistani Urdu Uzma, no shift, higher pitch", dict(voice="ur-PK-UzmaNeural", rate="+6%", pitch="+22Hz", kid=1.0, script="ur")),
    },
    "mama": {
        "A": ("now: Hindi Swara, lower pitch", dict(voice="hi-IN-SwaraNeural", rate="+6%", pitch="-6Hz", kid=1.08)),
        "B": ("Hindi Madhur (male), boy shift", dict(voice="hi-IN-MadhurNeural", rate="+6%", pitch="+10Hz", kid=1.16)),
        "C": ("Pakistani Urdu Asad (male), boy shift", dict(voice="ur-PK-AsadNeural", rate="+6%", pitch="+10Hz", kid=1.18, script="ur")),
        "D": ("Pakistani Urdu Asad, light shift", dict(voice="ur-PK-AsadNeural", rate="+5%", pitch="+16Hz", kid=1.08, script="ur")),
    },
    "narrator": {
        "A": ("now: Hindi Swara, natural", dict(voice="hi-IN-SwaraNeural", rate="+4%", pitch="+0Hz", kid=1.0)),
        "B": ("Pakistani Urdu Uzma, natural", dict(voice="ur-PK-UzmaNeural", rate="+2%", pitch="+0Hz", kid=1.0, script="ur")),
        "C": ("Hindi Madhur (male), natural", dict(voice="hi-IN-MadhurNeural", rate="+2%", pitch="+0Hz", kid=1.0)),
    },
}


def main():
    out = os.path.join(ROOT, "out", "voices")
    os.makedirs(out, exist_ok=True)
    v = narrate.Voice({"voice": "hi-IN-SwaraNeural", "script": "hi"}, os.path.join(out, "cache"))
    notes = ["# Munna & Mama voice samples", "", "Har character ke liye ek letter chunein (jaise Munna C, Mama B, Narrator A).", ""]
    for who, opts in OPTIONS.items():
        notes.append(f"## {who}")
        for letter, (desc, prof) in opts.items():
            wavs = [v.make(line, prof)[0] for line in LINES[who]]
            lst = os.path.join(out, f"{who}_{letter}.txt")
            gap = os.path.join(out, "gap.wav")
            subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "lavfi", "-i", "anullsrc=r=44100:cl=mono", "-t", "0.5", gap], check=True)
            open(lst, "w").write("".join(f"file '{w}'\nfile '{gap}'\n" for w in wavs))
            subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", lst, "-ar", "44100", "-ac", "1",
                            "-b:a", "128k", os.path.join(out, f"{who}_{letter}.mp3")], check=True)
            notes.append(f"- **{who} {letter}**: {desc}")
        notes.append("")
    if v.fallbacks:
        notes.append(f"Warning: {v.fallbacks} lines used the backup robot voice (Edge TTS not reachable).")
    open(os.path.join(out, "notes.md"), "w").write("\n".join(notes))
    print("\n".join(notes))


if __name__ == "__main__":
    main()
