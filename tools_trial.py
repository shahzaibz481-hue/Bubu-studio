import json,sys,time
from datetime import datetime,timezone
from pathlib import Path
from documentary_v2 import script_writer as W
t=time.time(); slug,topic=sys.argv[1:3]
if slug=="speak":
    from documentary_v2 import hindustani as H, llm
    p=json.loads(Path(f"data/doc_v2/packs/{topic}.json").read_text()); parts=[{"title_en":c["title_en"],"lines":[{"en":x["en"]} for x in c["lines"]]} for c in p["chapters"][:4]]
    with llm.Writer() as w: head=H.speak(w,parts,p["title_en"],p["subject"])
    print("SECONDS",round(time.time()-t),"TITLE",head)
    for a,b in zip(parts,p["chapters"]):
        for x in a["lines"]: print("EN",x["en"],"\nUR",x["ur"],"\nHI",x["hi"])
    raise SystemExit
p=W.write_new_pack(Path("data/doc_v2"),{"category_slug":slug,"use_manual_topic":bool(topic),"manual_topic":topic},datetime.now(timezone.utc)); p.pop("backlog",0)
print("SECONDS",round(time.time()-t)); print("PACK "+json.dumps(p,ensure_ascii=False))
