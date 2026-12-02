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


if __name__ == "__main__":
    update()
