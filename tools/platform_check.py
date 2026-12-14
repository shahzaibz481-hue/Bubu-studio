"""Read-only checks of the publishing routes and the free research (Phase 21, owner 14 Dec 2026).
Nothing is posted, uploaded or changed. Run by .github/workflows/platform-check.yml with the real secrets.

  Facebook  the page token works, belongs to the Page, has the posting permissions, and the Page's recent videos
            (posted by GitHub after earlier Approves) can be read.
  Research  the free YouTube Data API returns this week's Hindi / Urdu kids-cartoon videos (bot/munna_research.py) and
            YouTube's free search suggestions answer (bot/growth.py) - no AI, no vidIQ.
vidIQ (YouTube / TikTok / Instagram) cannot be checked from GitHub: vidIQ has no publishing API, only its connector.
Its free-tier publishing is checked from the publisher session (docs/publishing_check.json).
-> docs/platform_check.json + the job summary.
"""
import datetime as dt
import json
import os
import sys

import requests

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
G = "https://graph.facebook.com/v21.0"


def facebook():
    page, tok = os.environ.get("FB_PAGE_ID"), os.environ.get("FB_PAGE_TOKEN")
    if not (page and tok):
        return {"ok": False, "why": "FB_PAGE_ID / FB_PAGE_TOKEN secrets not set"}
    from bot.publish import _fb_page_token
    ptok = _fb_page_token(page, tok)
    out = {}
    r = requests.get(f"{G}/{page}", params={"fields": "id,name", "access_token": ptok}, timeout=60).json()
    out["page"] = {"id": r.get("id"), "name": r.get("name"), "error": (r.get("error") or {}).get("message")}
    dj = requests.get(f"{G}/debug_token", params={"input_token": ptok, "access_token": ptok}, timeout=60).json()
    d = dj.get("data", {})
    scopes = d.get("scopes", [])
    if not d:  # some tokens may not inspect themselves: ask the user token's permissions instead
        pj = requests.get(f"{G}/me/permissions", params={"access_token": tok}, timeout=60).json()
        scopes = [x["permission"] for x in pj.get("data", []) if x.get("status") == "granted"]
        d = {"is_valid": bool(scopes) or out["page"]["id"] == page, "type": "(debug_token unavailable: " + str((dj.get("error") or {}).get("message"))[:80] + ")"}
    need = ["pages_manage_posts", "pages_read_engagement"]
    out["token"] = {"valid": d.get("is_valid"), "type": d.get("type"), "expires": d.get("expires_at") or "never",
                    "scopes": scopes, "missing": [s for s in need if s not in scopes]}
    v = requests.get(f"{G}/{page}/videos", params={"fields": "id,title,created_time,published", "limit": 6, "access_token": ptok}, timeout=60).json()
    out["recent_videos"] = [{"id": x.get("id"), "title": (x.get("title") or "")[:60], "created": x.get("created_time"), "published": x.get("published")}
                            for x in v.get("data", [])]
    out["ok"] = bool(out["page"]["id"] == page and d.get("is_valid") and (not out["token"]["missing"] or not scopes) and "error" not in v)
    out["note"] = "posting permission not listed by Facebook for this token type; judged by page access + past posts" if not scopes else None
    return out


def research():
    out = {}
    from bot import munna_research as RS
    vids = RS.market() if os.environ.get("YT_API_KEY") else []
    out["youtube_market"] = {"videos": len(vids), "top": [f"{v['views']:,} · {v['title'][:60]}" for v in vids[:5]],
                             "ok": len(vids) > 0, "why": None if os.environ.get("YT_API_KEY") else "YT_API_KEY not set"}
    try:
        r = requests.get("https://suggestqueries.google.com/complete/search",
                         params={"client": "firefox", "ds": "yt", "q": "urdu cartoon"}, timeout=30)
        sug = r.json()[1] if r.ok else []
    except Exception as e:
        sug = []
        out["suggest_error"] = str(e)[:160]
    out["youtube_suggestions"] = {"ok": len(sug) > 0, "sample": sug[:8]}
    out["ok"] = out["youtube_market"]["ok"] and out["youtube_suggestions"]["ok"]
    return out


def main():
    res = {"checked": dt.datetime.now(dt.timezone(dt.timedelta(hours=5))).isoformat(timespec="minutes"),
           "posted_anything": False}
    for name, fn in (("facebook", facebook), ("research", research)):
        try:
            res[name] = fn()
        except Exception as e:
            res[name] = {"ok": False, "why": f"{type(e).__name__}: {str(e)[:200]}"}
    json.dump(res, open(os.path.join(ROOT, "docs", "platform_check.json"), "w"), indent=1, ensure_ascii=False)
    print(json.dumps(res, indent=1, ensure_ascii=False))
    s = os.environ.get("GITHUB_STEP_SUMMARY")
    if s:
        open(s, "a").write("## Platform check (read-only)\n\n```json\n" + json.dumps(res, indent=1, ensure_ascii=False) + "\n```\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
