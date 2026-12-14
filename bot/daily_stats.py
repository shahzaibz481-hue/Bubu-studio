"""Daily views, followers and posting status for YouTube, TikTok and Instagram (owner, 13 Dec 2026). Free only.

    python -m bot.daily_stats        (workflow daily-stats.yml, several times a day; the last run of a day is its total)

Every run saves today's counters (Pakistan date) in data/stats/history.json, then writes docs/daily_stats.json for the
dashboard: yesterday vs the day before, the last 7 and 30 days vs the 7 / 30 before, the best video of yesterday,
today's posting status per platform, and failed or pending uploads.

Where the numbers come from (all free, none invented):
  * YouTube: the channel's own counters through the YouTube Data API with the channel's login (bot/channel.py keeps
    docs/channel.json and docs/channel_audit.json fresh every 30 min). Daily views = today's lifetime views minus
    yesterday's, per video and for the channel; Shorts are videos of 3 minutes or less.
  * TikTok: TikTok's free Display API (user.info.stats + video.list) once the account is connected with those
    permissions from docs/tiktok.html. Otherwise "unavailable" with the reason.
  * Instagram: the Instagram API with Instagram Login (followers, likes, comments; views, reach, shares from insights)
    once connected from docs/instagram.html. Otherwise "unavailable" with the reason.
A day without a snapshot is left out (never counted as zero); a platform that cannot be read keeps its last data and
shows when it was last updated.
"""
import datetime as dt
import json
import os
import re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HIST = os.path.join(ROOT, "data", "stats", "history.json")
OUT = os.path.join(ROOT, "docs", "daily_stats.json")
PKT = dt.timezone(dt.timedelta(hours=5))
KEEP_DAYS = 400


def _load(p, d):
    try:
        return json.load(open(p))
    except Exception:
        return d


def _secs(iso):
    m = re.match(r"PT(?:(\d+)H)?(?:(\d+)M)?(?:(\d+)S)?", iso or "")
    return (int(m.group(1) or 0) * 3600 + int(m.group(2) or 0) * 60 + int(m.group(3) or 0)) if m else 0


# ------------------------------------------------------------------ snapshots
def youtube_snapshot():
    ch = _load(os.path.join(ROOT, "docs", "channel.json"), {})
    aud = _load(os.path.join(ROOT, "docs", "channel_audit.json"), {})
    if not ch.get("updated"):
        return {"available": False, "reason": "the channel counter has not run yet"}
    vids = {v["id"]: {"title": v.get("title", ""), "views": v.get("views") or 0, "likes": v.get("likes") or 0,
                      "comments": v.get("comments") or 0, "short": _secs(v.get("duration")) <= 180}
            for v in aud.get("videos", []) if v.get("privacy") == "public"}
    return {"available": True, "updated": ch["updated"], "followers": None if ch.get("hidden") else ch.get("subs"),
            "views_total": ch.get("views"), "videos": vids}


def tiktok_snapshot(prev=None):
    from . import tiktok
    if not tiktok.connected():
        return {"available": False, "reason": "TikTok is posted through vidIQ; for free stats connect TikTok once from docs/tiktok.html (read permissions user.info.stats + video.list)"}
    if not tiktok.has_stats():
        return {"available": False, "reason": "TikTok is connected without the read permissions: connect again from docs/tiktok.html"}
    try:
        s = tiktok.stats()
    except Exception as e:
        return {"available": False, "reason": f"TikTok did not answer: {str(e)[:120]}"}
    return {"available": True, "updated": dt.datetime.now(dt.timezone.utc).isoformat(timespec="minutes"), "followers": s["followers"],
            "likes_total": s["likes"], "views_total": s["video_views"],
            "videos": {v["id"]: {k: v[k] for k in ("title", "views", "likes", "comments", "shares")} for v in s["items"]}}


def instagram_snapshot():
    from . import instagram
    if not instagram.connected():
        return {"available": False, "reason": "Instagram is posted through vidIQ; for free stats connect it once from docs/instagram.html (with the insights permission)"}
    try:
        s = instagram.stats()
    except Exception as e:
        return {"available": False, "reason": f"Instagram did not answer: {str(e)[:120]}"}
    return {"available": True, "updated": dt.datetime.now(dt.timezone.utc).isoformat(timespec="minutes"), "followers": s["followers"],
            "views_total": s["video_views"],
            "videos": {v["id"]: {k: v[k] for k in ("title", "views", "reach", "likes", "comments", "shares")} for v in s["items"]}}


def snapshot(today=None):
    """Today's counters, merged into the history (a platform that fails keeps its earlier snapshot of today)."""
    today = today or dt.datetime.now(PKT).date().isoformat()
    hist = _load(HIST, {"days": {}})
    day = hist["days"].get(today, {})
    for name, fn in (("youtube", youtube_snapshot), ("tiktok", tiktok_snapshot), ("instagram", instagram_snapshot)):
        try:
            s = fn()
        except Exception as e:  # never lose the other platforms over one
            s = {"available": False, "reason": f"error: {str(e)[:120]}"}
        if s.get("available") or not (day.get(name) or {}).get("available"):
            day[name] = s
    hist["days"][today] = day
    # backfill: the channel counter keeps hourly totals for 7 days: earlier days get the YouTube totals at their end
    for p in _load(os.path.join(ROOT, "docs", "channel.json"), {}).get("history", []):
        d = dt.datetime.fromisoformat(p["t"].replace("Z", "+00:00")).astimezone(PKT).date().isoformat()
        if d == today:
            continue
        slot = hist["days"].setdefault(d, {})
        y = slot.get("youtube") or {}
        if not y.get("available") or y.get("backfilled"):
            slot["youtube"] = {"available": True, "backfilled": True, "updated": p["t"], "followers": p.get("subs"),
                               "views_total": p.get("views"), "videos": {}}
    keep = sorted(hist["days"])[-KEEP_DAYS:]
    hist["days"] = {k: hist["days"][k] for k in keep}
    os.makedirs(os.path.dirname(HIST), exist_ok=True)
    json.dump(hist, open(HIST, "w"), indent=0, ensure_ascii=False)
    return hist


# ------------------------------------------------------------------ calculations
def _days_with(hist, plat):
    return [d for d in sorted(hist["days"]) if (hist["days"][d].get(plat) or {}).get("available")]


def _diff(a, b, key):
    if a is None or b is None or a.get(key) is None or b.get(key) is None:
        return None
    return a[key] - b[key]


def _video_gains(cur, prev):
    """Views each video gained between two snapshots (new videos count from 0)."""
    out = {}
    for vid, v in (cur.get("videos") or {}).items():
        if v.get("views") is None:
            continue
        before = ((prev or {}).get("videos") or {}).get(vid, {}).get("views") or 0
        out[vid] = dict(v, gain=v["views"] - before)
    return out


def _pct(new, old):
    if new is None or old in (None, 0):
        return None
    return round((new - old) / old * 100, 1)


def platform_summary(hist, plat, today):
    days = [d for d in _days_with(hist, plat) if d < today]  # complete days only (today is still running)
    latest = hist["days"].get(today, {}).get(plat) or {}
    if not latest:  # the newest saved snapshot of this platform, available or not (it carries the reason)
        latest = next((hist["days"][d][plat] for d in sorted(hist["days"], reverse=True) if hist["days"][d].get(plat)), {})
    if not latest.get("available") and days:  # unreachable today: show the last good numbers with their date
        latest = dict(hist["days"][days[-1]][plat], available=False, reason=latest.get("reason"))
    out = {"available": bool(latest.get("available")), "reason": latest.get("reason"), "updated": latest.get("updated"),
           "followers": latest.get("followers")}
    if not days:
        out["note"] = "no complete day saved yet"
        return out
    by = {d: hist["days"][d][plat] for d in days}

    def gain(d, prev_d, key):
        return _diff(by.get(d), by.get(prev_d), key) if prev_d in by else None

    def date_minus(d, n):
        return (dt.date.fromisoformat(d) - dt.timedelta(days=n)).isoformat()

    y = days[-1]
    out["yesterday"] = {"date": y, "views": gain(y, date_minus(y, 1), "views_total"), "new_followers": gain(y, date_minus(y, 1), "followers"),
                        "followers": by[y].get("followers")}
    d2 = date_minus(y, 1)
    out["day_before"] = {"date": d2, "views": gain(d2, date_minus(d2, 1), "views_total"), "new_followers": gain(d2, date_minus(d2, 1), "followers")}
    out["views_change_pct"] = _pct(out["yesterday"]["views"], out["day_before"]["views"])
    if plat == "youtube" and date_minus(y, 1) in by and by[y].get("videos") and by[date_minus(y, 1)].get("videos"):
        g = _video_gains(by[y], by[date_minus(y, 1)])
        out["yesterday"]["shorts_views"] = sum(v["gain"] for v in g.values() if v.get("short"))
        out["yesterday"]["long_views"] = sum(v["gain"] for v in g.values() if not v.get("short"))
    if date_minus(y, 1) in by and by[y].get("videos") and by[date_minus(y, 1)].get("videos"):  # per video only from full snapshots
        g = _video_gains(by[y], by[date_minus(y, 1)])
        if g:
            best_id, best = max(g.items(), key=lambda kv: kv[1]["gain"])
            out["best_video_yesterday"] = {"id": best_id, "title": best.get("title"), "views": best["gain"]}
        for k in ("likes", "comments", "shares"):
            vals = [v.get(k) for v in (by[y].get("videos") or {}).values()]
            pv = [v.get(k) for v in (by[date_minus(y, 1)].get("videos") or {}).values()]
            if vals and all(x is not None for x in vals) and all(x is not None for x in pv):
                out["yesterday"][k] = sum(vals) - sum(pv)

    def period(n):
        end, mid, start = y, date_minus(y, n), date_minus(y, 2 * n)
        if end not in by or mid not in by:
            return None
        res = {"views": _diff(by[end], by[mid], "views_total"), "new_followers": _diff(by[end], by[mid], "followers")}
        if start in by:
            prev_views = _diff(by[mid], by[start], "views_total")
            res["views_growth_pct"] = _pct(res["views"], prev_views)
            res["followers_growth_pct"] = _pct(by[end].get("followers"), by[mid].get("followers"))
        else:
            res["note"] = f"no data from {start} to compare with yet"
        return res

    out["last_7_days"], out["last_30_days"] = period(7), period(30)
    return out


def posting_status(today):
    """Today's sets (or the newest day's): per platform posted / scheduled / pending / failed / waiting for Approve."""
    bs = [x for x in _load(os.path.join(ROOT, "docs", "batches.json"), {}).get("batches", []) if x.get("status") not in ("cancelled", "redone")]
    day = today if any(x.get("date") == today for x in bs) else (bs[0].get("date") if bs else None)
    todays = [x for x in bs if x.get("date") == day]
    if not todays:
        return {}
    plat = {"youtube": {"want": [], "have": {}, "err": {}}, "tiktok": {"want": [], "have": {}, "err": {}},
            "instagram": {"want": [], "have": {}, "err": {}}}
    waiting = []
    for b in todays:
        approved = b.get("status") in ("approved", "published", "manual")
        keys = [it["key"] for it in b.get("items", [])]
        if not approved:
            waiting.append(b["id"])
            continue
        tag = lambda k: f"{b['id']}:{k}"
        plat["youtube"]["want"] += [tag(k) for k in keys if not k.startswith("tiktok")]
        plat["tiktok"]["want"] += [tag(k) for k in keys if k != "weekly"]
        if (b.get("date") or "") >= "2026-12-13":
            plat["instagram"]["want"] += [tag(k) for k in keys if k in ("main", "short1", "short2")]
        for p, f in (("youtube", "links"), ("tiktok", "tt_links"), ("instagram", "ig_links")):
            plat[p]["have"].update({tag(k): v for k, v in (b.get(f) or {}).items()})
        plat["instagram"]["err"].update({tag(k): v for k, v in (b.get("ig_errors") or {}).items()})
        for k in b.get("vidiq_pending") or []:
            plat["youtube"]["err"].setdefault(tag(k), "")

    def state(d):
        want = d["want"]
        if not want:
            return {"state": "waiting for your Approve" if waiting else "nothing to post", "done": 0, "of": 0}
        posted = [k for k in want if k in d["have"] and not str(d["have"][k]).startswith("scheduled")]
        sched = [k for k in want if k in d["have"] and str(d["have"][k]).startswith("scheduled")]
        failed = [k for k in want if d["err"].get(k)]
        left = [k for k in want if k not in d["have"]]
        st = "posted" if len(posted) == len(want) else ("failed" if failed else ("scheduled" if not left else "pending"))
        return {"state": st, "done": len(posted), "scheduled": len(sched), "of": len(want), "failed": failed, "pending": left,
                "links": {k: v for k, v in d["have"].items() if k in want and not str(v).startswith("scheduled")}}

    return {"date": day, "batches": [b["id"] for b in todays], "waiting_for_approve": waiting,
            **{p: state(d) for p, d in plat.items()}}


def report(hist, today=None):
    today = today or dt.datetime.now(PKT).date().isoformat()
    plats = {p: platform_summary(hist, p, today) for p in ("youtube", "tiktok", "instagram")}
    yv = [plats[p].get("yesterday", {}).get("views") for p in plats if plats[p].get("available")]
    total = sum(v for v in yv if v is not None) if any(v is not None for v in yv) else None
    best = max(((p, plats[p]["best_video_yesterday"]) for p in plats if plats[p].get("best_video_yesterday")),
               key=lambda x: x[1]["views"], default=None)
    return {"made": dt.datetime.now(PKT).strftime("%Y-%m-%d %H:%M PKT"), "today": today, "platforms": plats,
            "total_views_yesterday": total, "total_counts": [p for p in plats if plats[p].get("available")],
            "best_video_yesterday": {"platform": best[0], **best[1]} if best else None, "posting": posting_status(today)}


def run():
    hist = snapshot()
    rep = report(hist)
    json.dump(rep, open(OUT, "w"), indent=1, ensure_ascii=False)
    print(json.dumps({k: rep[k] for k in ("made", "total_views_yesterday", "best_video_yesterday")}, ensure_ascii=False))
    return rep


if __name__ == "__main__":
    run()
