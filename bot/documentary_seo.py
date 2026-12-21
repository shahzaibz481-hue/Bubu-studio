#!/usr/bin/env python3
"""Free, deterministic platform metadata for reviewed documentary assets.

This does not call a paid keyword or AI service. It only formats the verified
script title, description, source URLs and creator-supplied keywords.
"""
from __future__ import annotations
import re

def clean(value: str) -> str:
    return re.sub(r"\s+", " ", str(value or "")).strip()

def build(spec: dict) -> dict:
    title = clean(spec.get("title"))[:100]
    description = clean(spec.get("description"))
    sources = [clean(x) for x in spec.get("sources", []) if str(x).startswith("https://")]
    keywords = []
    for word in spec.get("keywords", []):
        word = clean(word).lstrip("#")
        if word and word.lower() not in {x.lower() for x in keywords}:
            keywords.append(word)
    tags = ["documentary", "history", "urdu documentary", "hindi documentary"] + keywords
    tags = list(dict.fromkeys(x[:30] for x in tags if x))[:15]
    hashtags = ["#Documentary", "#UrduDocumentary", "#HindiDocumentary"]
    for word in keywords[:5]:
        slug = re.sub(r"[^\w]", "", word, flags=re.UNICODE)
        if slug:
            hashtags.append("#" + slug[:28])
    hashtags = list(dict.fromkeys(hashtags))
    source_block = "\n".join("- " + x for x in sources)
    yt_description = description
    if source_block:
        yt_description += "\n\nSources and further reading:\n" + source_block
    yt_description += "\n\nEducational documentary. Claims are based on the sources listed above."
    hook = clean(spec.get("hook")) or title
    short_caption = hook + (" " + description if description else "")
    short_caption = short_caption[:900]
    return {
        "YOUTUBE": {"title": title, "description": yt_description[:5000], "tags": tags},
        "TIKTOK": {"caption": (short_caption + "\n\n" + " ".join(hashtags[:6]))[:2200]},
        "INSTAGRAM": {"caption": (short_caption + "\n\n" + " ".join(hashtags[:8]))[:2200]},
        "FACEBOOK_PAGES": {"caption": (short_caption + ("\n\nSources: " + " ".join(sources[:3]) if sources else ""))[:5000]},
    }

if __name__ == "__main__":
    import json, sys
    with open(sys.argv[1], encoding="utf-8") as f:
        print(json.dumps(build(json.load(f)), ensure_ascii=False, indent=2))
