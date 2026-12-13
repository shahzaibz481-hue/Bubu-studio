"""TikTok posting straight from GitHub Actions with TikTok's own free Content Posting API (no vidIQ, no Claude).

Videos go up as "Only me" (SELF_ONLY) with the caption and SEO hashtags; the owner makes them public in the
TikTok app whenever he likes. (An app TikTok has not audited may only post private videos anyway.)

Secrets: TIKTOK_CLIENT_KEY and TIKTOK_CLIENT_SECRET (from developers.tiktok.com).
The account's token is kept encrypted in data/tiktok_token.enc, locked with the client secret, so it renews
itself every run without any extra GitHub token. Connect once from docs/tiktok.html (SETUP_URDU.md, Step 4b).
"""
import base64
import hashlib
import json
import os
import re
import subprocess
import time
import unicodedata

import requests

API = "https://open.tiktokapis.com/v2"
TOKEN_FILE = os.path.join(os.path.dirname(__file__), "..", "data", "tiktok_token.enc")
CHUNK = 10 * 1024 * 1024  # TikTok wants chunks of 5-64 MB; the last one may be bigger


def enabled():
    return bool(os.environ.get("TIKTOK_CLIENT_KEY") and os.environ.get("TIKTOK_CLIENT_SECRET"))


def connected():
    return enabled() and os.path.exists(TOKEN_FILE)


# ------------------------------------------------------------------ token, kept encrypted in the repo
def _fernet():
    from cryptography.fernet import Fernet
    key = base64.urlsafe_b64encode(hashlib.sha256(("bubu-tiktok:" + os.environ["TIKTOK_CLIENT_SECRET"]).encode()).digest())
    return Fernet(key)


def _save(tok):
    os.makedirs(os.path.dirname(TOKEN_FILE), exist_ok=True)
    keep = {k: tok.get(k) for k in ("open_id", "refresh_token", "refresh_expires_in", "scope")}
    keep["saved"] = int(time.time())
    open(TOKEN_FILE, "wb").write(_fernet().encrypt(json.dumps(keep).encode()))


def _load():
    return json.loads(_fernet().decrypt(open(TOKEN_FILE, "rb").read()))


def _token_call(data):
    data = {"client_key": os.environ["TIKTOK_CLIENT_KEY"], "client_secret": os.environ["TIKTOK_CLIENT_SECRET"], **data}
    r = requests.post(f"{API}/oauth/token/", data=data, timeout=60,
                      headers={"Content-Type": "application/x-www-form-urlencoded", "Cache-Control": "no-cache"})
    j = r.json()
    if not j.get("access_token"):
        raise RuntimeError(f"TikTok token error: {j.get('error')} {j.get('error_description')}")
    return j


def connect(code, redirect_uri):
    """One time: turn the code from docs/tiktok.html into a saved (encrypted) token."""
    tok = _token_call({"code": code.strip(), "grant_type": "authorization_code", "redirect_uri": redirect_uri})
    _save(tok)
    return creator_info(tok["access_token"])


def access_token():
    """A fresh access token (they last 24 h). TikTok may hand back a new refresh token: it is saved again."""
    old = _load()
    tok = _token_call({"grant_type": "refresh_token", "refresh_token": old["refresh_token"]})
    if tok.get("refresh_token") and tok["refresh_token"] != old["refresh_token"] or \
            time.time() - old.get("saved", 0) > 7 * 86400:
        _save(tok)
    return tok["access_token"]


# ------------------------------------------------------------------ posting
def _api(path, token, body):
    r = requests.post(f"{API}{path}", json=body, timeout=120,
                      headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json; charset=UTF-8"})
    j = r.json()
    err = j.get("error", {})
    if err.get("code") not in (None, "ok"):
        raise RuntimeError(f"TikTok {path}: {err.get('code')} {err.get('message')}")
    return j.get("data", {})


def creator_info(token):
    return _api("/post/publish/creator_info/query/", token, {})


def hashtags(tags, extra=(), limit=12):
    out = []
    for t in list(extra) + (tags.split(",") if isinstance(tags, str) else list(tags)):
        h = "".join(c for c in str(t).strip() if unicodedata.category(c)[0] in "LMN")  # keeps Hindi/Urdu vowel signs
        if h and not h.isdigit() and h.lower() not in [x.lower() for x in out]:
            out.append(h)
    return " ".join("#" + h for h in out[:limit])


def caption(title, description, tags, short=True):
    """Title, the description's first lines, then SEO hashtags; TikTok allows 2200 characters."""
    title = re.sub(r"\s*#\w+", "", title).strip()
    desc = [l.strip() for l in str(description).splitlines() if l.strip() and not l.strip().startswith("#")][:4]
    tags_line = hashtags(tags, ["BubuToons", "UrduCartoon", "HindiCartoon", "KidsStories"] + (["fyp", "shorts"] if short else ["fyp"]))
    text = "\n".join([title, "", *desc, "", tags_line])
    return text[:2150]


def _duration(path):
    try:
        out = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", path],
                             capture_output=True, text=True, timeout=60).stdout
        return float(out.strip())
    except Exception:
        return 0


def post(path, text, token=None, info=None, wait=600):
    """Uploads one MP4 as a private TikTok post. Returns a link (or the publish id while TikTok still works on it)."""
    token = token or access_token()
    info = info or creator_info(token)
    max_s = info.get("max_video_post_duration_sec") or 600
    dur = _duration(path)
    if dur and dur > max_s:
        raise RuntimeError(f"video {dur:.0f}s hai, TikTok is account par {max_s}s tak leta hai")
    privacy = "SELF_ONLY" if "SELF_ONLY" in info.get("privacy_level_options", ["SELF_ONLY"]) else info["privacy_level_options"][0]
    size = os.path.getsize(path)
    chunk = size if size < CHUNK else CHUNK
    count = max(1, size // chunk)
    data = _api("/post/publish/video/init/", token, {
        "post_info": {"title": text, "privacy_level": privacy, "disable_comment": False,
                      "disable_duet": False, "disable_stitch": False, "video_cover_timestamp_ms": 1500},
        "source_info": {"source": "FILE_UPLOAD", "video_size": size, "chunk_size": chunk, "total_chunk_count": count},
    })
    pid, url = data["publish_id"], data["upload_url"]
    with open(path, "rb") as f:
        for i in range(count):
            start = i * chunk
            end = size - 1 if i == count - 1 else start + chunk - 1
            f.seek(start)
            body = f.read(end - start + 1)
            for attempt in range(3):
                r = requests.put(url, data=body, timeout=900, headers={
                    "Content-Type": "video/mp4", "Content-Length": str(len(body)),
                    "Content-Range": f"bytes {start}-{end}/{size}"})
                if r.status_code in (200, 201, 206):
                    break
                time.sleep(5)
            else:
                raise RuntimeError(f"TikTok upload chunk {i + 1}/{count}: HTTP {r.status_code} {r.text[:200]}")
    user = info.get("creator_username", "")
    t0 = time.time()
    while time.time() - t0 < wait:
        time.sleep(10)
        s = _api("/post/publish/status/fetch/", token, {"publish_id": pid})
        st = s.get("status")
        if st == "FAILED":
            raise RuntimeError(f"TikTok: {s.get('fail_reason')}")
        if st == "PUBLISH_COMPLETE":
            ids = s.get("publicaly_available_post_id") or s.get("publicly_available_post_id") or []
            if ids and user:
                return f"https://www.tiktok.com/@{user}/video/{ids[0]}"
            return f"https://www.tiktok.com/@{user}" if user else f"tiktok:{pid}"
    return f"tiktok:{pid} (TikTok abhi process kar raha hai)"


def post_batch(items, files_dir):
    """items: [{key, title, description, tags, file}] -> ({key: link}, report lines). One token for the whole batch."""
    token = access_token()
    info = creator_info(token)
    links, report = {}, [f"**TikTok** (@{info.get('creator_username', '?')}, private / Only me):"]
    for it in items:
        try:
            text = caption(it["title"], it["description"], it.get("tags", ""), it["key"] != "main")
            links[it["key"]] = post(os.path.join(files_dir, it["file"]), text, token, info)
            report.append(f"• {it['key']}: {links[it['key']]}")
        except Exception as e:
            report.append(f"• {it['key']} ❌ {str(e)[:200]}")
    return links, report


# ------------------------------------------------------------------ free stats (Display API, Dec 13)
STATS_SCOPES = ("user.info.stats", "video.list")


def has_stats():
    """Connected with the read scopes (docs/tiktok.html asks for them since 13 Dec 2026)."""
    try:
        sc = _load().get("scope") or ""
        return connected() and all(x in sc for x in STATS_SCOPES)
    except Exception:
        return False


def stats(max_videos=60):
    """Account counters and every recent video's lifetime counters (TikTok's free Display API).
    -> {"followers", "likes", "videos", "video_views", "items": [{id, title, views, likes, comments, shares, created}]}"""
    token = access_token()
    h = {"Authorization": f"Bearer {token}"}
    u = requests.get(f"{API}/user/info/", headers=h, timeout=60,
                     params={"fields": "follower_count,following_count,likes_count,video_count,display_name"}).json()
    user = (u.get("data") or {}).get("user") or {}
    items, cursor = [], None
    while len(items) < max_videos:
        body = {"max_count": 20}
        if cursor:
            body["cursor"] = cursor
        r = requests.post(f"{API}/video/list/", headers=dict(h, **{"Content-Type": "application/json"}), json=body, timeout=60,
                          params={"fields": "id,title,create_time,view_count,like_count,comment_count,share_count"}).json()
        d = r.get("data") or {}
        for v in d.get("videos", []):
            items.append({"id": v.get("id"), "title": v.get("title", ""), "views": v.get("view_count", 0), "likes": v.get("like_count", 0),
                          "comments": v.get("comment_count", 0), "shares": v.get("share_count", 0), "created": v.get("create_time")})
        if not d.get("has_more"):
            break
        cursor = d.get("cursor")
    return {"followers": user.get("follower_count"), "likes": user.get("likes_count"), "videos": user.get("video_count"),
            "video_views": sum(int(v["views"] or 0) for v in items), "items": items}
