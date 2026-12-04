"""Facebook Page numbers for the dashboard (docs/facebook.json): followers and views of every video / Reel.

Free Graph API, runs with the channel counter every 30 minutes. Any number Facebook refuses
(missing permission, a video still scheduled) is left out instead of stopping the run."""
import datetime as dt
import json
import os

import requests

from .publish import _fb_page_token

G = "https://graph.facebook.com/v21.0"
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "docs", "facebook.json")


def get(path, token, **params):
    r = requests.get(f"{G}/{path}", params={"access_token": token, **params}, timeout=60)
    j = r.json()
    if "error" in j:
        raise RuntimeError(j["error"].get("message", "error"))
    return j


def video_views(vid, token):
    try:
        data = get(f"{vid}/video_insights", token, metric="total_video_views,blue_reels_play_count,fb_reels_total_plays").get("data", [])
        best = 0
        for m in data:
            v = (m.get("values") or [{}])[0].get("value")
            if isinstance(v, (int, float)):
                best = max(best, int(v))
        return best
    except Exception:
        return None


def run():
    page = os.environ.get("FB_PAGE_ID")
    tok = os.environ.get("FB_PAGE_TOKEN")
    if not page or not tok:
        print("FB secrets missing: skipping Facebook stats")
        return
    token = _fb_page_token(page, tok)
    old = {}
    try:
        old = json.load(open(OUT))
    except Exception:
        pass
    out = {"updated": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"), "videos": [], "error": None}
    try:
        p = get(page, token, fields="name,link,followers_count,fan_count")
        out.update(name=p.get("name"), link=p.get("link"), followers=p.get("followers_count"), likes=p.get("fan_count"))
    except Exception as e:
        out["error"] = f"page: {e}"[:300]
    # every video we posted (dashboard links) + whatever is on the Page
    ids = {}
    try:
        for b in json.load(open(os.path.join(ROOT, "docs", "batches.json"))).get("batches", []):
            for k, u in (b.get("fb_links") or {}).items():
                ids[u.rstrip("/").split("/")[-1]] = {"batch": b["id"], "key": k}
    except Exception:
        pass
    for edge in ("videos", "video_reels"):
        try:
            for v in get(f"{page}/{edge}", token, fields="id", limit=50).get("data", []):
                ids.setdefault(v["id"], {})
        except Exception:
            pass
    for vid, extra in ids.items():
        row = {"id": vid, **extra}
        try:
            v = get(vid, token, fields="title,description,permalink_url,created_time,scheduled_publish_time,published,length,"
                                       "likes.summary(true).limit(0),comments.summary(true).limit(0)")
            row.update(title=v.get("title") or (v.get("description") or "")[:90], url="https://www.facebook.com" + v["permalink_url"]
                       if str(v.get("permalink_url", "")).startswith("/") else v.get("permalink_url"),
                       created=v.get("created_time"), published=v.get("published", True),
                       scheduled=v.get("scheduled_publish_time"), length=v.get("length"),
                       likes=(v.get("likes") or {}).get("summary", {}).get("total_count"),
                       comments=(v.get("comments") or {}).get("summary", {}).get("total_count"))
        except Exception as e:
            row["error"] = str(e)[:160]
        row["views"] = video_views(vid, token)
        out["videos"].append(row)
    out["videos"].sort(key=lambda r: r.get("created") or "", reverse=True)
    out["total_views"] = sum(r.get("views") or 0 for r in out["videos"] if r.get("batch"))
    hist = old.get("history", [])
    hour = out["updated"][:13] + ":00Z"
    if out.get("followers") is not None and (not hist or hist[-1]["t"] != hour):
        hist.append({"t": hour, "followers": out["followers"], "views": out["total_views"]})
    out["history"] = hist[-24 * 14:]
    json.dump(out, open(OUT, "w"), indent=1, ensure_ascii=False)
    print("facebook:", out.get("followers"), "followers,", out["total_views"], "views,", len(out["videos"]), "videos", out["error"] or "")


if __name__ == "__main__":
    run()
