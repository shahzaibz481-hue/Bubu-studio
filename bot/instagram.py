"""Instagram Reels straight from GitHub Actions with Meta's free Instagram API with Instagram Login (owner,
13 Dec 2026: "Instagram also added in chain", connected with one link like TikTok). Nothing is posted without
the owner's Approve:

1. Connect once: docs/instagram.html -> Instagram asks the owner "allow?" -> an issue "INSTAGRAM CONNECT" -> the
   Instagram workflow keeps the account's token here, encrypted with the app secret (data/instagram_token.enc).
   The token lasts 60 days and is renewed by every run.
2. When the owner approves a batch, approvals.extras() puts its videos in the batch's Instagram queue
   (docs/batches.json "ig_queue": key -> the same clock time as YouTube / Facebook).
3. .github/workflows/instagram.yml runs every hour and posts the queued videos whose time has come
   (the API cannot schedule a post), keeping the links in "ig_links".

Secrets: IG_APP_ID and IG_APP_SECRET (the Instagram app ID / secret of a free Meta developer app with
"Instagram API with Instagram Login"). The Instagram account must be a Professional account (Creator/Business).

Reels rules (Meta): MP4/H.264, AAC 48 kHz, at most 1920 pixels wide, 3 s to 15 min, at most 300 MB. Every video is
re-encoded to fit (Shorts 1080x1920, the main video 1920x1080) and put next to the batch on GitHub so Instagram
can fetch it (Instagram Login only takes a public video_url). The 30-40 min weekly video is too long.
"""
import base64
import datetime as dt
import hashlib
import json
import os
import re
import subprocess
import tempfile
import time

import requests

G = "https://graph.instagram.com/v21.0"
MAX_S = 15 * 60
KEYS = ("main", "short1", "short2", "short3")  # never the TikTok-only Shorts, never the weekly (too long)
SCOPES = "instagram_business_basic,instagram_business_content_publish,instagram_business_manage_insights"
TOKEN_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "data", "instagram_token.enc")


def enabled():
    return bool(os.environ.get("IG_APP_ID") and os.environ.get("IG_APP_SECRET"))


def connected():
    return enabled() and os.path.exists(TOKEN_FILE)


def _check(r, what):
    try:
        j = r.json()
    except ValueError:
        j = {}
    if not r.ok or "error" in j or "error_type" in j:
        e = j.get("error", {}) if isinstance(j.get("error"), dict) else {"message": j.get("error_message") or j.get("error")}
        raise RuntimeError(f"Instagram {what}: {e.get('message') or r.text[:200]}")
    return j


# ------------------------------------------------------------------ token, kept encrypted in the repo
def _fernet():
    from cryptography.fernet import Fernet
    k = base64.urlsafe_b64encode(hashlib.sha256(("bubu-instagram:" + os.environ["IG_APP_SECRET"]).encode()).digest())
    return Fernet(k)


def _save(tok, user_id):
    os.makedirs(os.path.dirname(TOKEN_FILE), exist_ok=True)
    keep = {"access_token": tok, "user_id": str(user_id), "saved": int(time.time())}
    open(TOKEN_FILE, "wb").write(_fernet().encrypt(json.dumps(keep).encode()))


def _load():
    return json.loads(_fernet().decrypt(open(TOKEN_FILE, "rb").read()))


def connect(code, redirect_uri):
    """One time: the code from docs/instagram.html -> a 60-day token, saved encrypted. -> (id, username)"""
    code = code.strip().split("#")[0]  # Instagram adds "#_" to the code
    j = _check(requests.post("https://api.instagram.com/oauth/access_token", data={
        "client_id": os.environ["IG_APP_ID"], "client_secret": os.environ["IG_APP_SECRET"], "grant_type": "authorization_code",
        "redirect_uri": redirect_uri, "code": code}, timeout=60), "connect")
    short = j.get("access_token") or (j.get("data") or [{}])[0].get("access_token")
    uid = j.get("user_id") or (j.get("data") or [{}])[0].get("user_id")
    lj = _check(requests.get("https://graph.instagram.com/access_token", params={
        "grant_type": "ig_exchange_token", "client_secret": os.environ["IG_APP_SECRET"], "access_token": short}, timeout=60), "long token")
    _save(lj["access_token"], uid)
    return account(lj["access_token"])


def _token():
    """The saved token, renewed (another 60 days) once it is a day old."""
    t = _load()
    if time.time() - t.get("saved", 0) > 86400:
        try:
            j = _check(requests.get("https://graph.instagram.com/refresh_access_token",
                                    params={"grant_type": "ig_refresh_token", "access_token": t["access_token"]}, timeout=60), "refresh")
            _save(j["access_token"], t.get("user_id", ""))
            return j["access_token"]
        except Exception as e:
            print("instagram token refresh:", repr(e)[:160])
    return t["access_token"]


def account(token=None):
    """(id, username) of the connected Instagram account."""
    token = token or _token()
    j = _check(requests.get(f"{G}/me", params={"fields": "user_id,username", "access_token": token}, timeout=60), "account")
    return str(j.get("user_id") or j.get("id")), j.get("username", "")


def _seconds(path):
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", path], capture_output=True, text=True)
    return float(r.stdout.strip() or 0)


def prepare(path, out_dir):
    """A copy that Instagram accepts: at most 1920 px wide, H.264 + AAC 48 kHz, 30 fps, moov at the front."""
    w, h = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height", "-of", "csv=p=0", path],
                          capture_output=True, text=True, check=True).stdout.strip().split(",")[:2]
    W, H = (1080, 1920) if int(h) > int(w) else (1920, 1080)
    dst = os.path.join(out_dir, "ig_" + os.path.basename(path))
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", path, "-vf", f"scale={W}:{H}:flags=lanczos,setsar=1,fps=30",
                    "-c:v", "libx264", "-profile:v", "high", "-pix_fmt", "yuv420p", "-preset", "veryfast", "-crf", "21",
                    "-maxrate", "12M", "-bufsize", "24M", "-g", "60", "-c:a", "aac", "-ar", "48000", "-ac", "2", "-b:a", "128k",
                    "-movflags", "+faststart", dst], check=True, timeout=3600)
    return dst


def caption(title, description, limit=2200):
    """Title, the story text, and at most 5 hashtags (Instagram's limit per Reel since Dec 2025)."""
    tags = re.findall(r"#\w+", description)
    body = re.sub(r"#\w+", "", description).strip()
    body = re.sub(r"\n{3,}", "\n\n", body)
    keep = []
    for t in tags + ["#kidscartoon", "#cartoonforkids"]:
        if t.lower() not in (k.lower() for k in keep):
            keep.append(t)
    tag = " ".join(keep[:5])
    text = f"{title}\n\n{body}"
    return (text[: max(0, limit - len(tag) - 2)].rstrip() + "\n\n" + tag).strip()


def public_url(path, batch):
    """Instagram fetches the video itself: the prepared file goes next to the batch on GitHub (release asset);
    the link handed over is the file's direct download address."""
    repo = os.environ.get("GITHUB_REPOSITORY", "shahzaibz481-hue/Bubu-studio")
    subprocess.run(["gh", "release", "upload", f"batch-{batch}", path, "--clobber"], check=True, capture_output=True)
    url = f"https://github.com/{repo}/releases/download/batch-{batch}/{os.path.basename(path)}"
    r = requests.head(url, allow_redirects=False, timeout=60)
    return r.headers.get("Location") or url


def post(video_url, text, token=None, ig=None, wait=900):
    """One Reel from a public video link: container, wait until Instagram has fetched and processed it, publish.
    -> the post's link."""
    token = token or _token()
    ig = ig or account(token)[0]
    j = _check(requests.post(f"{G}/{ig}/media", data={"media_type": "REELS", "video_url": video_url, "caption": text,
                                                     "share_to_feed": "true", "access_token": token}, timeout=120), "container")
    cid = j["id"]
    t0 = time.time()
    while True:
        time.sleep(20)
        s = _check(requests.get(f"{G}/{cid}", params={"fields": "status_code,status", "access_token": token}, timeout=60), "status")
        if s.get("status_code") == "FINISHED":
            break
        if s.get("status_code") in ("ERROR", "EXPIRED"):
            raise RuntimeError(f"Instagram processing failed: {s.get('status')}")
        if time.time() - t0 > wait:
            raise RuntimeError("Instagram: still processing after 15 minutes")
    m = _check(requests.post(f"{G}/{ig}/media_publish", data={"creation_id": cid, "access_token": token}, timeout=120), "publish")
    try:
        p = _check(requests.get(f"{G}/{m['id']}", params={"fields": "permalink", "access_token": token}, timeout=60), "link")
        return p.get("permalink") or f"instagram:{m['id']}"
    except Exception:
        return f"instagram:{m['id']}"


# ------------------------------------------------------------------ the queue in docs/batches.json
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BATCHES = os.path.join(ROOT, "docs", "batches.json")


def queue(batch, when):
    """On the owner's Approve: the batch's videos wait for their clock time. when: key -> aware datetime."""
    d = json.load(open(BATCHES))
    for b in d.get("batches", []):
        if b["id"] == batch:
            q = b.setdefault("ig_queue", {})
            for k, t in when.items():
                if k in KEYS and k not in b.get("ig_links", {}):
                    q[k] = t.isoformat(timespec="minutes")
    json.dump(d, open(BATCHES, "w"), indent=1, ensure_ascii=False)
    return [k for k in when if k in KEYS]


def due(now=None, batch=None):
    """(batch id, key) pairs whose time has come; batch: post that batch's queue now (a run by hand)."""
    now = now or dt.datetime.now(dt.timezone.utc)
    out = []
    for b in json.load(open(BATCHES)).get("batches", []):
        if b.get("status") not in ("approved", "published", "manual"):
            continue  # only owner-approved batches, ever
        for k, t in (b.get("ig_queue") or {}).items():
            if k in (b.get("ig_links") or {}) or (b.get("ig_tries") or {}).get(k, 0) >= 3:
                continue  # posted, or failed three times (the reason is in ig_errors)
            if (batch and b["id"] == batch) or (not batch and dt.datetime.fromisoformat(t) <= now):
                out.append((b["id"], k))
    return out


def run(batch=None):
    """Posts what is due, records the links. -> report lines."""
    todo = due(batch=batch)
    if not todo:
        return ["Instagram: nothing due"]
    token = _token()
    ig, user = account(token)
    report = [f"Instagram @{user}:"]
    for bid in dict.fromkeys(b for b, _ in todo):
        keys = [k for b, k in todo if b == bid]
        d = tempfile.mkdtemp()
        subprocess.run(["gh", "release", "download", f"batch-{bid}", "--dir", d, "--pattern", "meta.json"]
                       + sum((["--pattern", f"{k}.mp4"] for k in keys), []), check=True)
        meta = json.load(open(os.path.join(d, "meta.json")))
        edited = {}
        for b in json.load(open(BATCHES)).get("batches", []):
            if b["id"] == bid:
                edited = {it["key"]: it for it in b.get("items", [])}
        for k in keys:
            it = meta["items"].get(k)
            if not it:
                continue
            title = edited.get(k, {}).get("title") or it["title"]
            text = edited.get(k, {}).get("description") or it["description"]
            try:
                f = prepare(os.path.join(d, it["file"]), d)
                if _seconds(f) > MAX_S:
                    raise RuntimeError("longer than 15 minutes, not posted")
                url = post(public_url(f, bid), caption(title, text), token, ig)
                report.append(f"• {bid} {k}: {url}")
            except Exception as e:
                url = None
                report.append(f"• {bid} {k} ❌ {str(e)[:200]}")
            dd = json.load(open(BATCHES))  # saved after every video: a later failure never loses a link
            for b in dd.get("batches", []):
                if b["id"] == bid:
                    if url:
                        b.setdefault("ig_links", {})[k] = url
                    else:
                        b.setdefault("ig_errors", {})[k] = report[-1][:220]
                        b.setdefault("ig_tries", {})[k] = b.get("ig_tries", {}).get(k, 0) + 1
            json.dump(dd, open(BATCHES, "w"), indent=1, ensure_ascii=False)
    return report


if __name__ == "__main__":
    import sys
    if len(sys.argv) > 1 and sys.argv[1] == "check":  # is everything set up? (no posting)
        print("Instagram account:", account())
    else:
        print("\n".join(run(sys.argv[1] if len(sys.argv) > 1 else None)))


# ------------------------------------------------------------------ free stats (Instagram API with Instagram Login, Dec 13)
def stats(max_media=40):
    """Followers and every recent Reel's counters (likes, comments from the media; views, reach, shares from insights,
    which need the instagram_business_manage_insights permission). Missing numbers stay None, never 0."""
    token = _token()
    me = _check(requests.get(f"{G}/me", params={"fields": "user_id,username,followers_count,media_count", "access_token": token}, timeout=60), "account")
    media = _check(requests.get(f"{G}/me/media", params={"fields": "id,caption,media_product_type,timestamp,permalink,like_count,comments_count",
                                                          "limit": max_media, "access_token": token}, timeout=60), "media").get("data", [])
    items = []
    for m in media:
        it = {"id": m["id"], "title": (m.get("caption") or "").split("\n")[0][:80], "url": m.get("permalink"), "created": m.get("timestamp"),
              "likes": m.get("like_count"), "comments": m.get("comments_count"), "views": None, "reach": None, "shares": None}
        try:
            ins = requests.get(f"{G}/{m['id']}/insights", params={"metric": "views,reach,shares", "access_token": token}, timeout=60).json()
            for row in ins.get("data", []):
                val = (row.get("values") or [{}])[0].get("value", row.get("total_value", {}).get("value"))
                it[row.get("name")] = val
        except Exception:
            pass
        items.append(it)
    return {"followers": me.get("followers_count"), "posts": me.get("media_count"), "username": me.get("username"),
            "video_views": sum(int(i["views"] or 0) for i in items) if any(i["views"] is not None for i in items) else None, "items": items}
