"""Changes the owner makes on the dashboard.

The dashboard's Edit / Settings buttons open a GitHub issue (only the owner's issues are acted on):
  EDIT <batch> <key>   body: {"title": ..., "description": ..., "tags": "a, b, c", "time": "19:00"}
  SETTINGS             body: {"times": {"main": "19:00", ...}, "next_topic": "colors", "fixed_cast": ["arham", "anaya"]}
An edit updates docs/batches.json (the vidIQ publisher and Facebook read it from there). If the video is
already on YouTube / Facebook, its title, description and tags are changed there too."""
import json
import os
import re

from . import gh_approval, publish
from .daily import CONFIG, ROOT, load, save

BATCHES = os.path.join(ROOT, "docs", "batches.json")
KEYS = ("main", "short1", "short2", "short3", "weekly")
HHMM = re.compile(r"^([01]\d|2[0-3]):[0-5]\d$")


def _body_json(body):
    body = body or ""
    m = re.search(r"\{.*\}", body, re.S)
    if not m:
        raise ValueError("issue mein JSON nahi mila")
    return json.loads(m.group(0))


def _tags(v):
    if isinstance(v, list):
        parts = v
    else:
        parts = str(v).split(",")
    return [p.strip().replace("<", "").replace(">", "") for p in parts if p.strip()][:40]


def edit_item(batch_id, key, change):
    d = load(BATCHES, {"batches": []})
    b = next((x for x in d.get("batches", []) if x["id"] == batch_id), None)
    if not b:
        return f"❌ Set {batch_id} nahi mila."
    it = next((x for x in b.get("items", []) if x["key"] == key), None)
    if not it:
        return f"❌ {batch_id} mein '{key}' video nahi mili."
    done, notes = [], []
    if "title" in change:
        t = str(change["title"]).replace("<", "").replace(">", "").strip()
        if not t or len(t) > 100:
            return "❌ Title 1 se 100 characters ka hona chahiye."
        it["title"] = t
        done.append("title")
    if "description" in change:
        it["description"] = str(change["description"]).replace("<", "").replace(">", "")[:4900]
        done.append("description")
    if "tags" in change:
        it["tags"] = ", ".join(_tags(change["tags"]))
        done.append("tags")
    if "time" in change:
        t = str(change["time"]).strip()
        if not HHMM.match(t):
            return "❌ Time is tarah likhein: 19:00"
        it["time"] = t
        done.append("time")
        if change.get("remember"):  # "main ka time 8 baje": today's set and every next set
            cfg = load(CONFIG, {})
            cfg.setdefault("times", {})[key] = t
            save(CONFIG, cfg)
            d.setdefault("settings", {})["times"] = cfg["times"]
            notes.append(f"Aage ke sets ke liye bhi {key} ka time {t} kar diya.")
    if not done:
        return "Koi tabdeeli nahi thi."
    save(BATCHES, d)

    yt = (b.get("links") or {}).get(key)
    if yt and any(k in done for k in ("title", "description", "tags")):
        if publish.enabled("youtube"):
            try:
                publish.youtube_update(yt, it["title"] if "title" in done else None,
                                       it["description"] if "description" in done else None,
                                       _tags(it["tags"]) if "tags" in done else None)
                notes.append("YouTube par bhi badal diya ✅")
            except Exception as e:
                notes.append(f"YouTube par nahi badla ❌ ({str(e)[:160]}). YouTube Studio mein khud badal dein.")
        else:
            notes.append("YouTube video pehle se upload hai: wahan YouTube Studio mein badalna hoga.")
    if yt and "time" in done:
        notes.append("Video pehle hi YouTube par schedule hai: naya time YouTube Studio mein lagayen.")
    fb = (b.get("fb_links") or {}).get(key)
    if fb and ("title" in done or "description" in done) and publish.enabled("facebook"):
        try:
            publish.facebook_update(fb, it["title"] if "title" in done else None,
                                    it["description"] if "description" in done else None)
            notes.append("Facebook par bhi badal diya ✅")
        except Exception as e:
            notes.append(f"Facebook par nahi badla ❌ ({str(e)[:160]})")
    return f"✏️ **{batch_id} / {key}**: {', '.join(done)} badal diya." + ("\n\n" + "\n".join("- " + n for n in notes) if notes else "")


def settings(change):
    cfg = load(CONFIG, {})
    done = []
    times = change.get("times") or {}
    for k, v in times.items():
        if k in KEYS and HHMM.match(str(v)):
            cfg.setdefault("times", {})[k] = str(v)
            done.append(f"{k} {v}")
    if "next_topic" in change:
        t = re.sub(r"[^a-z0-9_]", "", str(change["next_topic"]).lower())[:40]
        cfg["next_topic"] = t
        done.append(f"agla topic: {t or 'auto'}")
    if "fixed_cast" in change:
        from . import cast
        fc = [k for k in (change["fixed_cast"] or []) if k in cast.BY_KEY][:2]
        cfg["fixed_cast"] = fc if len(fc) == 2 else []
        done.append("characters: " + (" + ".join(cfg["fixed_cast"]) if cfg["fixed_cast"] else "har video naye"))
    if change.get("youtube_upload") in ("vidiq", "manual", "api"):
        cfg["youtube_upload"] = change["youtube_upload"]
        done.append({"vidiq": "YouTube: vidIQ (Claude)", "manual": "YouTube: khud upload (koi AI nahi)",
                     "api": "YouTube: GitHub khud (audit ke baad)"}[cfg["youtube_upload"]])
    if change.get("fb_hide_old"):
        from . import growth
        done.append(growth.fb_hide_old())
    if not done:
        return "Koi tabdeeli nahi thi."
    save(CONFIG, cfg)
    d = load(BATCHES, None)
    if d is not None:
        d["settings"] = {k: cfg.get(k) for k in ("times", "next_topic", "fixed_cast")}
        d["youtube_upload"] = cfg.get("youtube_upload", "api")
        save(BATCHES, d)
    return "⚙️ Settings save: " + "; ".join(done) + "\n\nYeh agle set se lagu hongi."


def handle():
    path = os.environ.get("GITHUB_EVENT_PATH")
    if not path or not os.path.exists(path):
        return False
    ev = json.load(open(path))
    issue = ev.get("issue") or {}
    if ev.get("comment") or ev.get("action") != "opened":
        return False
    parts = (issue.get("title") or "").split()
    if not parts or parts[0].upper() not in ("EDIT", "SETTINGS"):
        return False
    if issue.get("author_association") not in ("OWNER", "MEMBER", "COLLABORATOR"):
        return True  # someone else: ignore silently
    try:
        change = _body_json(issue.get("body"))
        if parts[0].upper() == "SETTINGS":
            msg = settings(change)
        elif len(parts) >= 3:
            msg = edit_item(parts[1], parts[2], change)
        else:
            msg = "❌ Title is tarah hona chahiye: EDIT <set> <video>"
    except Exception as e:
        msg = f"❌ Tabdeeli nahi ho saki: {str(e)[:200]}"
    print(msg)
    gh_approval.comment(issue["number"], msg)
    gh_approval.close(issue["number"])
    return True
