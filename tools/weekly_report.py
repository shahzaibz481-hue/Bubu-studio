"""Weekly trend & performance report (owner, 13 Dec 2026: "create a weekly trend report and use it to select the next
seven videos"; "keep historical performance data so the system learns").

    python tools/weekly_report.py            -> docs/weekly_report.json (dashboard) + data/reports/<date>.json (history)

Free data only, nothing invented:
  * our own YouTube videos (docs/channel_audit.json, refreshed every 30 min by the channel workflow): views a day
    for every story kind, for long videos vs Shorts, and for each posting hour (PKT);
  * Instagram / TikTok links we posted (docs/batches.json), counted;
  * the market: the daily research file of bot/munna_research.py (most-viewed Hindi/Urdu kids cartoons of the week,
    free YouTube Data API) and the search phrases of bot/growth.py (data/keywords.json, YouTube's free suggestions).
Phase 21 (owner, 14 Dec 2026): vidIQ is a free PUBLISHING connection only. Nothing here reads vidIQ research;
the 13 Dec vidIQ notes are archived for history only and are not used.
A story kind needs at least 3 videos that are 2+ days old before the report calls it better or worse than another
(no decisions from one upload). The report's "next_week" picks are read by tools/make_munna_calendar.py.
"""
import datetime as dt
import glob
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MIN_N = 3  # videos per group before a conclusion is drawn


def _load(p, d):
    try:
        return json.load(open(os.path.join(ROOT, p)))
    except Exception:
        return d


def _pattern(topic):
    """munna-lost_animal-ball-cat-590 -> lost_animal; munna-series-cake_chor-3-643 -> series"""
    parts = (topic or "").split("-")
    return parts[1] if len(parts) > 2 and parts[0] == "munna" else None


def build(now=None):
    now = now or dt.datetime.now(dt.timezone.utc)
    pkt = dt.timezone(dt.timedelta(hours=5))
    aud = {v["id"]: v for v in _load("docs/channel_audit.json", {}).get("videos", [])}
    rows = []
    for b in _load("docs/batches.json", {}).get("batches", []):
        for key, url in (b.get("links") or {}).items():
            m = re.search(r"v=([\w-]{11})|youtu\.be/([\w-]{11})|shorts/([\w-]{11})", url or "")
            v = aud.get(next((g for g in (m.groups() if m else ()) if g), ""))
            if not v or not v.get("published"):
                continue
            pub = dt.datetime.fromisoformat(v["published"].replace("Z", "+00:00"))
            days = (now - pub).total_seconds() / 86400
            if days < 2:
                continue
            rows.append({"batch": b["id"], "key": key, "kind": "long" if key in ("main", "weekly") else "short",
                         "pattern": _pattern((b.get("topic_keys") or {}).get(key)), "title": v.get("title", ""),
                         "views": v.get("views") or 0, "likes": v.get("likes") or 0, "comments": v.get("comments") or 0,
                         "views_per_day": round((v.get("views") or 0) / days, 2), "hour_pkt": pub.astimezone(pkt).hour})

    def group(field):
        g = {}
        for r in rows:
            if r[field] is not None:
                g.setdefault(str(r[field]), []).append(r["views_per_day"])
        return {k: {"videos": len(v), "views_per_day": round(sum(v) / len(v), 2), "enough_data": len(v) >= MIN_N}
                for k, v in sorted(g.items(), key=lambda kv: -sum(kv[1]) / len(kv[1]))}

    by_pattern, by_kind, by_hour = group("pattern"), group("kind"), group("hour_pkt")
    sure = [k for k, v in by_pattern.items() if v["enough_data"]]
    research = _load("data/munna_research.json", {})
    kw = _load("data/keywords.json", {})
    notes = [{"source": "bot/munna_research.py (YouTube Data API, free)", "date": research.get("market_date") or research.get("date"),
              "cached": bool(research.get("market_stale")), "videos": research.get("market_n", 0)},
             {"source": "bot/growth.py (YouTube search suggestions, free)", "date": str(kw.get("updated", ""))[:10],
              "phrases": (kw.get("generic") or [])[:10]}]
    batches = _load("docs/batches.json", {}).get("batches", [])
    week_ago = (now - dt.timedelta(days=7)).date().isoformat()
    posted = {"youtube": 0, "tiktok": 0, "instagram": 0}
    for b in batches:
        if (b.get("date") or "") >= week_ago:
            posted["youtube"] += len(b.get("links") or {})
            posted["tiktok"] += len(b.get("tt_links") or {})
            posted["instagram"] += len(b.get("ig_links") or {})
    rep = {
        "made": now.astimezone(pkt).strftime("%Y-%m-%d %H:%M PKT"),
        "videos_measured": len(rows),
        "own_performance": {"by_story_kind": by_pattern, "long_vs_short": by_kind, "by_posting_hour_pkt": by_hour},
        "posted_last_7_days": posted,
        "market": {"top_titles": [v.get("title") for v in (research.get("market") or research.get("top") or [])[:10] if isinstance(v, dict)],
                   "scores": research.get("scores") or {}},
        "research_notes": notes,
        "next_week": {
            "favour": sure[:2] if len(sure) >= 2 else [],
            "avoid": sure[-1:] if len(sure) >= 4 and by_pattern[sure[-1]]["views_per_day"] < 0.5 * by_pattern[sure[0]]["views_per_day"] else [],
            "why": ("enough of our own videos to compare story kinds" if len(sure) >= 2 else
                    f"not enough data yet: a story kind needs {MIN_N}+ videos that are 2+ days old; the calendar stays as planned"),
        },
        "limits": ["TikTok/Instagram views: only through their own free APIs once connected (docs/tiktok.html, docs/instagram.html); vidIQ analytics are never used (they cost credits).",
                   "YouTube retention and traffic sources need the YouTube Analytics API (owner's own Google login); not collected yet."],
    }
    return rep


def main():
    rep = build()
    json.dump(rep, open(os.path.join(ROOT, "docs", "weekly_report.json"), "w"), indent=1, ensure_ascii=False)
    os.makedirs(os.path.join(ROOT, "data", "reports"), exist_ok=True)
    day = rep["made"][:10]
    json.dump(rep, open(os.path.join(ROOT, "data", "reports", f"{day}.json"), "w"), indent=1, ensure_ascii=False)
    print(json.dumps({k: rep[k] for k in ("made", "videos_measured", "next_week")}, ensure_ascii=False))


if __name__ == "__main__":
    sys.exit(main())
