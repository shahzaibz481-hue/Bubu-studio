"""Channel counter: subscribers, views and videos of the owner's channel for the dashboard.

Runs every 30 minutes (workflow channel.yml) and writes docs/channel.json, keeping one point
per hour for the last 7 days so the dashboard can show growth."""
import datetime as dt
import json
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "docs", "channel.json")


def update():
    from .publish import _yt
    r = _yt().channels().list(part="statistics,snippet", mine=True).execute()
    items = r.get("items", [])
    if not items:
        print("channel: no channel found for this login")
        return None
    ch = items[0]
    st = ch.get("statistics", {})
    now = dt.datetime.now(dt.timezone.utc).replace(microsecond=0)
    old = json.load(open(OUT)) if os.path.exists(OUT) else {}
    subs = int(st.get("subscriberCount", 0))
    views = int(st.get("viewCount", 0))
    vids = int(st.get("videoCount", 0))
    hist = old.get("history", [])
    hour = now.strftime("%Y-%m-%dT%H:00Z")
    hist = [h for h in hist if h["t"] != hour] + [{"t": hour, "subs": subs, "views": views}]
    cutoff = (now - dt.timedelta(days=7)).strftime("%Y-%m-%dT%H:00Z")
    hist = [h for h in hist if h["t"] >= cutoff]
    out = {"title": ch["snippet"].get("title"), "subs": subs, "views": views, "videos": vids,
           "hidden": bool(st.get("hiddenSubscriberCount")), "updated": now.isoformat().replace("+00:00", "Z"), "history": hist}
    changed = (old.get("subs"), old.get("views"), old.get("videos")) != (subs, views, vids) or old.get("history", [])[-1:] != hist[-1:]
    json.dump(out, open(OUT, "w"), indent=1)
    print("channel:", subs, "subs", views, "views", "changed" if changed else "same")
    return out


AUDIT = os.path.join(ROOT, "docs", "channel_audit.json")


def audit():
    """Full snapshot of the channel (settings + every upload) for a review."""
    from .publish import _yt
    yt = _yt()
    ch = yt.channels().list(part="snippet,statistics,brandingSettings,status,contentDetails", mine=True).execute()["items"][0]
    up = ch["contentDetails"]["relatedPlaylists"]["uploads"]
    ids, tok = [], None
    while True:
        r = yt.playlistItems().list(part="contentDetails", playlistId=up, maxResults=50, pageToken=tok).execute()
        ids += [i["contentDetails"]["videoId"] for i in r.get("items", [])]
        tok = r.get("nextPageToken")
        if not tok or len(ids) >= 200:
            break
    vids = []
    for k in range(0, len(ids), 50):
        r = yt.videos().list(part="snippet,statistics,status,contentDetails", id=",".join(ids[k:k + 50])).execute()
        for v in r.get("items", []):
            sn, st, ss = v["snippet"], v.get("statistics", {}), v["status"]
            vids.append({"id": v["id"], "title": sn.get("title"), "published": sn.get("publishedAt"),
                         "duration": v["contentDetails"].get("duration"), "privacy": ss.get("privacyStatus"),
                         "upload": ss.get("uploadStatus"), "reject": ss.get("rejectionReason") or ss.get("failureReason"),
                         "publishAt": ss.get("publishAt"), "kids": ss.get("madeForKids"),
                         "views": int(st.get("viewCount", 0)), "likes": int(st.get("likeCount", 0)),
                         "comments": int(st.get("commentCount", 0)), "tags": len(sn.get("tags", [])),
                         "desc_len": len(sn.get("description", ""))})
    b = ch.get("brandingSettings", {})
    out = {"title": ch["snippet"].get("title"), "handle": ch["snippet"].get("customUrl"),
           "description": ch["snippet"].get("description"), "country": ch["snippet"].get("country"),
           "created": ch["snippet"].get("publishedAt"), "stats": ch.get("statistics"),
           "status": ch.get("status"), "keywords": b.get("channel", {}).get("keywords"),
           "banner": bool(b.get("image", {}).get("bannerExternalUrl")), "videos": vids,
           "checked": dt.datetime.now(dt.timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")}
    json.dump(out, open(AUDIT, "w"), indent=1)
    print("audit:", len(vids), "videos")


if __name__ == "__main__":
    update()
    if os.environ.get("AUDIT"):
        audit()
