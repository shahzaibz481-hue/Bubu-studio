#!/usr/bin/env python3
"""Create timed English and Hindi subtitle tracks from the Urdu master SRT."""
import re, time, sys
from pathlib import Path
from deep_translator import GoogleTranslator

src=Path("docs/rendered/great-pyramid-new-ur.srt")
text=src.read_text(encoding="utf-8").strip()
blocks=re.split(r"\n\s*\n",text)
for target,filename in [("en","great-pyramid-new-en.vtt"),("hi","great-pyramid-new-hi.vtt")]:
    translator=GoogleTranslator(source="ur",target=target)
    out=["WEBVTT",""]
    for block in blocks:
        lines=block.splitlines()
        if len(lines)<3 or "-->" not in lines[1]: continue
        cue=lines[1].replace(",",".")
        original=" ".join(lines[2:])
        translated=None
        for attempt in range(4):
            try:
                translated=translator.translate(original)
                if translated: break
            except Exception as e:
                if attempt==3: raise RuntimeError(f"Subtitle translation failed ({target}): {e}")
                time.sleep(3*(attempt+1))
        out.extend([cue,translated,""])
        time.sleep(.35)
    Path("docs/rendered",filename).write_text("\n".join(out),encoding="utf-8")
    print("SUBTITLE_TRANSLATION_READY",target,filename)
