import json,sys,time
from datetime import datetime,timezone
from pathlib import Path
from documentary_v2 import script_writer as W
t=time.time(); slug,topic=sys.argv[1:3]
p=W.write_new_pack(Path("data/doc_v2"),{"category_slug":slug,"use_manual_topic":bool(topic),"manual_topic":topic},datetime.now(timezone.utc)); p.pop("backlog",0)
print("SECONDS",round(time.time()-t)); print("PACK "+json.dumps(p,ensure_ascii=False))
