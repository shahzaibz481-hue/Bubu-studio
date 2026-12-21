#!/usr/bin/env python3
"""Attach free platform-specific SEO metadata to finished documentary queue items."""
from __future__ import annotations
import json
from pathlib import Path
from bot.documentary_seo import build

ROOT=Path(__file__).resolve().parents[1]
QUEUE=ROOT/"docs/documentary-queue.json"

def main():
    data=json.loads(QUEUE.read_text(encoding="utf-8"))
    changed=False
    for item in data.get("items",[]):
        if item.get("seo"):
            continue
        script=(ROOT/item["script"]).resolve()
        if not script.is_relative_to(ROOT) or not script.is_file():
            raise SystemExit("Missing or unsafe script path for queue item "+str(item.get("id")))
        spec=json.loads(script.read_text(encoding="utf-8"))
        item["seo"]=build(spec)
        changed=True
    if changed:
        QUEUE.write_text(json.dumps(data,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
        print("SEO metadata attached to finished documentary items.")
    else:
        print("No documentary queue items need SEO enrichment.")

if __name__=="__main__": main()
