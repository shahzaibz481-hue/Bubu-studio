"""Checks Telegram for the owner's answer, then publishes (or remakes / cancels) the batch.

Runs every 15 minutes from GitHub Actions. Nothing is ever posted without the owner's ✅."""
import datetime as dt
import json
import os
import subprocess
import tempfile

from . import gh_approval, instagram, publish, tiktok
from .daily import CONFIG, HISTORY, PKT, STATE, load, make_batch, save


def next_slot(hhmm, after):
    h, m = map(int, hhmm.split(":"))
    cand = after.replace(hour=h, minute=m, second=0, microsecond=0)
    while cand < after + dt.timedelta(minutes=15):
        cand += dt.timedelta(days=1)
    return cand


def schedule(times, keys):
    """Each video at its own clock time today (a time before 06:00 means tonight, i.e. tomorrow's date),
    moved a day later while it is less than 15 minutes away: the same rule the vidIQ publisher uses."""
    now = dt.datetime.now(PKT)
    out = {}
    for k in ["main", "short1", "short2", "short3", "weekly"]:
        if k in keys:
            h, m = map(int, times.get(k, "19:00").split(":"))
            t = now.replace(hour=h, minute=m, second=0, microsecond=0)
            if h < 6:
                t += dt.timedelta(days=1)
            while t < now + dt.timedelta(minutes=15):
                t += dt.timedelta(days=1)
            out[k] = t
    return out


def publish_batch(batch):
    cfg = load(CONFIG, {})
    d = tempfile.mkdtemp()
    subprocess.run(["gh", "release", "download", f"batch-{batch}", "--dir", d], check=True)
    meta = json.load(open(os.path.join(d, "meta.json")))
    when = schedule(cfg.get("times", {}), meta["items"].keys())
    platforms = cfg.get("platforms", ["youtube", "facebook"])
    report, links = [], {}
    for key, item in meta["items"].items():
        if key.startswith("tiktok"):  # TikTok-only Shorts (owner, 13 Dec 2026): never on YouTube / Facebook
            continue
        path = os.path.join(d, item["file"])
        at = when[key]
        line = f"• {key} → {at.strftime('%d %b %I:%M %p')} PKT"
        if "youtube" in platforms and publish.enabled("youtube") and cfg.get("youtube_upload", "api") == "api":
            try:
                url = publish.youtube_upload(path, item["title"], item["description"], item["tags"], at,
                                             os.path.join(d, "thumb.jpg") if key == "main" else None)
                line += f"\n   YouTube: {url}"
                links[key] = url
            except Exception as e:
                line += f"\n   YouTube ❌ {str(e)[:200]}"
        if "facebook" in platforms and publish.enabled("facebook"):
            try:
                url = publish.facebook_post(path, item["title"], item["description"], at, "main" if key == "main" else "short")
                line += f"\n   Facebook: {url}"
            except Exception as e:
                line += f"\n   Facebook ❌ {str(e)[:200]}"
        report.append(line)
    ok = bool(links) and len(links) == len([k for k in meta["items"] if not k.startswith("tiktok")])
    dashboard_status(batch, "published" if ok else "waiting", links)
    return "\n".join(report), ok


def facebook_batch(batch, retry_only=False):
    """Facebook only (YouTube is done by vidIQ): schedule every item on the Page, keep the links in fb_links."""
    cfg = load(CONFIG, {})
    d = tempfile.mkdtemp()
    subprocess.run(["gh", "release", "download", f"batch-{batch}", "--dir", d], check=True)
    meta = json.load(open(os.path.join(d, "meta.json")))
    edited = dashboard_items(batch)  # titles / text / times the owner changed on the dashboard win
    times = dict(cfg.get("times", {}))
    times.update({k: v["time"] for k, v in edited.items() if v.get("time")})
    when = schedule(times, meta["items"].keys())
    report, fb, errs = ["**Facebook Page:**"], {}, {}
    p = os.path.join(os.path.dirname(STATE), "..", "docs", "batches.json")
    bb = next((b for b in (json.load(open(p)).get("batches", []) if os.path.exists(p) else []) if b["id"] == batch), {})
    done, prev_err = bb.get("fb_links", {}), bb.get("fb_errors", {})
    for key, item in meta["items"].items():
        if key.startswith("tiktok"):  # TikTok-only Shorts never go to the Facebook Page
            continue
        if key in done:  # Phase 21: already on the Page: never posted twice (a retry only sends what is missing)
            report.append(f"• {key}: pehle hi Facebook par hai")
            continue
        pe = prev_err.get(key) if isinstance(prev_err.get(key), dict) else None
        if retry_only and (not pe or not pe.get("retry") or pe.get("tries", 0) >= 3):
            continue  # the scheduled retry only sends refused videos it is sure Facebook did not keep
        line = f"• {key} → {when[key].strftime('%d %b %I:%M %p')} PKT"
        title = edited.get(key, {}).get("title") or item["title"]
        text = edited.get(key, {}).get("description") or item["description"]
        try:
            fb[key] = publish.facebook_post(os.path.join(d, item["file"]), title, text, when[key], "main" if key == "main" else "short")
            line += f": {fb[key]}"
        except Exception as e:
            line += f" ❌ {str(e)[:200]}"
            errs[key] = str(e)[:200]
        report.append(line)
    if (fb or errs) and os.path.exists(p):  # Phase 21: links are added (never replaced); failures kept for the retry
        dd = json.load(open(p))
        for b in dd.get("batches", []):
            if b["id"] == batch:
                b["fb_links"] = {**b.get("fb_links", {}), **fb}
                fe = b.setdefault("fb_errors", {})
                for k in fb:
                    fe.pop(k, None)
                for k, e in errs.items():
                    fe[k] = {"error": e, "tries": fe.get(k, {}).get("tries", 0) + 1,
                             "retry": fb_retry_safe(e)}
                if not fe:
                    b.pop("fb_errors", None)
        json.dump(dd, open(p, "w"), indent=1, ensure_ascii=False)
    return "\n".join(report)


def fb_retry_safe(err):
    """A failure the Page certainly did not keep (Facebook said no before the video was taken: 4xx, no connection)
    may be retried by itself. A time-out or server error might have gone through: never retried automatically
    (the owner checks the Page), so a video is never posted twice."""
    e = str(err).lower()
    if any(w in e for w in ("timed out", "timeout", "500", "502", "503", "504", "reset", "aborted")):
        return False
    return True



def tiktok_batch(batch):
    """TikTok (private / Only me) straight from GitHub with TikTok's free API; links kept in tt_links."""
    d = tempfile.mkdtemp()
    subprocess.run(["gh", "release", "download", f"batch-{batch}", "--dir", d], check=True)
    meta = json.load(open(os.path.join(d, "meta.json")))
    edited = dashboard_items(batch)
    p = os.path.join(os.path.dirname(STATE), "..", "docs", "batches.json")
    done = {}
    if os.path.exists(p):
        done = next((b.get("tt_links", {}) for b in json.load(open(p)).get("batches", []) if b["id"] == batch), {})
    items = [{"key": k, "file": it["file"], "tags": it.get("tags", []),
              "title": edited.get(k, {}).get("title") or it["title"],
              "description": edited.get(k, {}).get("description") or it["description"]}
             for k, it in meta["items"].items() if k not in done]
    if not items:
        return f"**TikTok:** {batch} pehle hi TikTok par hai."
    try:
        links, report = tiktok.post_batch(items, d)
    except Exception as e:
        return f"**TikTok** ❌ {str(e)[:300]}"
    if links and os.path.exists(p):
        dd = json.load(open(p))
        for b in dd.get("batches", []):
            if b["id"] == batch:
                b["tt_links"] = {**b.get("tt_links", {}), **links}
        json.dump(dd, open(p, "w"), indent=1, ensure_ascii=False)
    return "\n".join(report)


def extras(batch):
    """Facebook + TikTok, whichever is set up: posted from GitHub itself."""
    msg, plats = "", load(CONFIG, {}).get("platforms", [])
    if "facebook" in plats and publish.enabled("facebook"):
        msg += "\n\n" + facebook_batch(batch)
    if "tiktok" in plats and tiktok.connected() and load(CONFIG, {}).get("tiktok_post_from_github", False):
        msg += "\n\n" + tiktok_batch(batch)  # Dec 13: off by default: vidIQ posts TikTok; the GitHub token is for stats
    if "instagram" in plats and instagram.connected():
        msg += "\n\n" + instagram_batch(batch)
    return msg


def instagram_batch(batch):
    """Instagram (owner, 13 Dec 2026): the approved videos wait in the batch's queue and the hourly Instagram
    workflow posts each one at its clock time (the same times as YouTube / Facebook, or the owner's edited ones)."""
    try:
        instagram.account()  # still allowed? (otherwise nothing is queued)
    except Exception as e:
        return f"**Instagram:** abhi connect nahi ({str(e)[:160]})"
    try:
        cfg = load(CONFIG, {})
        edited = dashboard_items(batch)
        times = dict(cfg.get("times", {}))
        times.update({k: v["time"] for k, v in edited.items() if v.get("time")})
        keys = [k for k in edited if k in instagram.KEYS] or ["main", "short1", "short2"]
        when = schedule(times, keys)
        q = instagram.queue(batch, when)
        return "**Instagram:** " + ", ".join(f"{k} → {when[k].strftime('%d %b %I:%M %p')} PKT" for k in q)
    except Exception as e:
        return f"**Instagram** ❌ {str(e)[:200]}"


def dashboard_items(batch):
    p = os.path.join(os.path.dirname(STATE), "..", "docs", "batches.json")
    try:
        for b in json.load(open(p)).get("batches", []):
            if b["id"] == batch:
                return {it["key"]: it for it in b.get("items", [])}
    except Exception:
        pass
    return {}


def dashboard_status(batch, status, links=None):
    p = os.path.join(os.path.dirname(STATE), "..", "docs", "batches.json")
    if not os.path.exists(p):
        return
    d = json.load(open(p))
    for b in d.get("batches", []):
        if b["id"] == batch:
            b["status"] = status
            if links:
                b["links"] = links
    json.dump(d, open(p, "w"), indent=1, ensure_ascii=False)


def set_status(batch, status):
    dashboard_status(batch, status)
    state = load(STATE, {"offset": 0, "batches": {}})
    state["batches"].setdefault(batch, {})["status"] = status
    save(STATE, state)
    hist = load(HISTORY, [])
    for h in hist:
        if h.get("batch") == batch:
            h["status"] = status
    save(HISTORY, hist)


def latest_waiting(state):
    w = [b for b, v in state["batches"].items() if v.get("status") == "waiting"]
    return sorted(w)[-1] if w else None


def run_github():
    from . import edits
    if edits.handle():  # EDIT <batch> <key> / SETTINGS issues from the dashboard
        return
    ev = gh_approval.read_event()
    if not ev:
        print("no owner command in this event")
        return
    number, batch, cmd = ev
    state = load(STATE, {"offset": 0, "batches": {}})
    st = state["batches"].get(batch, {}).get("status", "waiting")
    if st != "waiting":
        gh_approval.comment(number, f"Yeh set pehle hi '{st}' hai.")
        return
    if cmd == "ok" and load(CONFIG, {}).get("youtube_upload") == "manual":
        set_status(batch, "manual")  # no AI, no paid tool: YouTube by hand from the dashboard
        msg = ("👍 **Approve ho gaya!** YouTube: dashboard par har video ke neeche ⬇ Download aur Copy buttons hain, "
               "YouTube app mein upload karein (Made for Kids = Yes).")
        msg += extras(batch)
        gh_approval.comment(number, msg)
        gh_approval.close(number)
        gh_approval.close_batch_issues(batch, number)
    elif cmd == "ok" and load(CONFIG, {}).get("youtube_upload") == "vidiq":
        set_status(batch, "approved")
        msg = "👍 **Approve ho gaya!** Ek se do ghante ke andar videos vidIQ ke zariye YouTube par schedule ho jayengi, aur links dashboard par aa jayenge."
        msg += extras(batch)  # YouTube goes via vidIQ, Facebook + TikTok straight from here
        gh_approval.comment(number, msg)
        gh_approval.close(number)
        gh_approval.close_batch_issues(batch, number)
    elif cmd == "ok":
        set_status(batch, "publishing")
        gh_approval.comment(number, "⏳ Upload ho raha hai...")
        report, ok = publish_batch(batch)
        if "tiktok" in load(CONFIG, {}).get("platforms", []) and tiktok.connected() and load(CONFIG, {}).get("tiktok_post_from_github", False):
            report += "\n\n" + tiktok_batch(batch)
        state2 = load(STATE, {"offset": 0, "batches": {}})
        state2["batches"].setdefault(batch, {})["status"] = "published" if ok else "waiting"
        save(STATE, state2)
        gh_approval.comment(number, ("✅ **Schedule ho gaya!**\n\n" if ok else
                                     "⚠️ **Kuch videos upload nahi huin.** Dashboard par dobara ✅ Approve dabayen.\n\n") + report)
        gh_approval.close(number)
        gh_approval.close_batch_issues(batch, number)
    elif cmd == "redo":
        set_status(batch, "redone")
        gh_approval.comment(number, "🔁 Naya set 3D mein ban raha hai, naya Issue takreeban 1.5 ghante mein aayega.")
        gh_approval.close(number)
        new_3d_batch(int(dt.datetime.now().timestamp()) % 997 + 1)
    elif cmd == "no":
        set_status(batch, "cancelled")
        gh_approval.comment(number, "❌ Cancel. Kal nayi videos aayengi.")
        gh_approval.close(number)
        gh_approval.close_batch_issues(batch, number)


def new_3d_batch(bump):
    """A new set (Redo / New) is made by the daily 3D workflow (plan -> 20 render machines -> finish), never inline:
    this job has no Blender, so a set made here fell back to 2D (9 Dec 2026). Returns True if the run was started."""
    import subprocess
    repo = os.environ.get("GITHUB_REPOSITORY", "shahzaibz481-hue/Bubu-studio")
    r = subprocess.run(["gh", "api", "-X", "POST", f"repos/{repo}/actions/workflows/daily.yml/dispatches",
                        "-f", "ref=main", "-f", f"inputs[bump]={bump}"], capture_output=True, text=True)
    if r.returncode:
        print("3D run could not be started, making the set here (2D):", r.stderr.strip())
        make_batch(bump)
        return False
    return True


def run():
    if os.environ.get("GITHUB_EVENT_NAME") in ("issue_comment", "issues"):
        return run_github()
    from . import telegram as tg
    state = load(STATE, {"offset": 0, "batches": {}})
    updates = tg.get_updates(state.get("offset", 0))
    actions = []
    for u in updates:
        state["offset"] = u["update_id"] + 1
        if "callback_query" in u:
            cb = u["callback_query"]
            if str(cb["message"]["chat"]["id"]) != str(os.environ["TELEGRAM_CHAT_ID"]):
                continue  # only the owner may approve
            act, _, batch = cb.get("data", "").partition(":")
            tg.answer_callback(cb["id"], {"ok": "Post ho raha hai...", "redo": "Naya bana raha hoon...", "no": "Cancel"}.get(act, ""))
            actions.append((act, batch))
        elif "message" in u:
            m = u["message"]
            if str(m["chat"]["id"]) != str(os.environ["TELEGRAM_CHAT_ID"]):
                continue
            txt = (m.get("text") or "").strip().lower()
            b = latest_waiting(state)
            if txt in ("ok", "post", "yes", "haan", "✅") and b:
                actions.append(("ok", b))
            elif txt in ("redo", "naya", "dobara") and b:
                actions.append(("redo", b))
            elif txt in ("no", "cancel", "nahi") and b:
                actions.append(("no", b))
            elif txt in ("/start", "start", "status"):
                tg.send_text(f"👋 Bubu Toons bot chal raha hai. Chat ID: {m['chat']['id']}. Waiting: {b or 'kuch nahi'}")
            elif txt in ("new", "aaj", "/new"):
                actions.append(("new", b or ""))
    save(STATE, state)
    for act, batch in actions:
        st = state["batches"].get(batch, {}).get("status")
        if act == "ok" and st == "waiting":
            set_status(batch, "publishing")
            report, ok = publish_batch(batch)
            set_status(batch, "published" if ok else "waiting")
            tg.send_text(("✅ <b>Schedule ho gaya!</b>\n\n" if ok else "⚠️ Kuch videos upload nahi huin. Dobara OK likhein.\n\n") + report)
        elif act == "redo" and st == "waiting":
            set_status(batch, "redone")
            tg.send_text("🔁 Naya set 3D mein ban raha hai, takreeban 1.5 ghante lagenge...")
            new_3d_batch(int(dt.datetime.now().timestamp()) % 997 + 1)
        elif act == "no" and st == "waiting":
            set_status(batch, "cancelled")
            tg.send_text("❌ Aaj ki videos cancel. Kal phir nayi aayengi.")
        elif act == "new":
            tg.send_text("🎬 Nayi videos 3D mein ban rahi hain, takreeban 1.5 ghante lagenge...")
            new_3d_batch(int(dt.datetime.now().timestamp()) % 997 + 1)


if __name__ == "__main__":
    run()
