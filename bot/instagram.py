"""Instagram Reels straight from GitHub Actions with Meta's free Instagram Graph API (owner, 13 Dec 2026:
"Instagram also added in chain"). Nothing is posted without the owner's Approve:

1. When the owner approves a batch, approvals.extras() puts its videos in the batch's Instagram queue
   (docs/batches.json "ig_queue": key -> the same clock time as YouTube / Facebook).
2. .github/workflows/instagram.yml runs every hour and posts the queued videos whose time has come
   (the API cannot schedule a post, so it is posted at that hour), keeping the links in "ig_links".

Setup (free, once): the Instagram account is a Professional account (Creator or Business) and is linked to the
Facebook Page in FB_PAGE_ID; the token in FB_PAGE_TOKEN (or a separate IG_TOKEN secret) was made with the
permissions instagram_basic, instagram_content_publish and pages_read_engagement.

Reels rules (Meta): MP4/H.264, AAC 48 kHz, at most 1920 pixels wide, 3 s to 15 min, at most 300 MB. Every
video is re-encoded to fit (Shorts 1080x1920, the main video 1920x1080); the 30-40 min weekly video is too long.
"""
import datetime as dt
import json
import os
import re
import subprocess
import tempfile
import time

import requests

V = "v21.0"
G = f"https://graph.facebook.com/{V}"
MAX_S = 15 * 60
KEYS = ("main", "short1", "short2", "short3")  # never the TikTok-only Shorts, never the weekly (too long)


def enabled():
    return bool(os.environ.get("FB_PAGE_ID") and (os.environ.get("IG_TOKEN") or os.environ.get("FB_PAGE_TOKEN")))


def _token():
    from .publish import _fb_page_token
    tok = os.environ.get("IG_TOKEN") or os.environ["FB_PAGE_TOKEN"]
    try:
        return _fb_page_token(os.environ["FB_PAGE_ID"], tok)
    except Exception:
        return tok


def _check(r, what):
    try:
        j = r.json()
    except ValueError:
        j = {}
    if not r.ok or "error" in j:
        e = j.get("error", {})
        raise RuntimeError(f"Instagram {what}: {e.get('message') or r.text[:200]} (code {e.get('code')})")
    return j


def account(token=None):
    """The Instagram account linked to the Facebook Page."""
    token = token or _token()
    j = _check(requests.get(f"{G}/{os.environ['FB_PAGE_ID']}", params={"fields": "instagram_business_account{id,username}",
                                                                      "access_token": token}, timeout=60), "account")
    ig = j.get("instagram_business_account")
    if not ig:
        raise RuntimeError("Instagram: no Professional Instagram account is linked to the Facebook Page yet")
    return ig["id"], ig.get("username", "")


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
    """Title, the story text, and at most 30 hashtags (Instagram's limit)."""
    tags = re.findall(r"#\w+", description)
    body = re.sub(r"#\w+", "", description).strip()
    body = re.sub(r"\n{3,}", "\n\n", body)
    keep = []
    for t in tags + ["#reels", "#kidsreels", "#cartoon"]:
        if t.lower() not in (k.lower() for k in keep):
            keep.append(t)
    tag = " ".join(keep[:30])
    text = f"{title}\n\n{body}"
    return (text[: max(0, limit - len(tag) - 2)].rstrip() + "\n\n" + tag).strip()


def post(path, text, token=None, ig=None, wait=900):
    """One Reel: container (resumable upload of the local file), upload, wait until Instagram has processed it,
    publish. -> the post's link."""
    token = token or _token()
    ig = ig or account(token)[0]
    if _seconds(path) > MAX_S:
        raise RuntimeError("Instagram: longer than 15 minutes, not posted")
    j = _check(requests.post(f"{G}/{ig}/media", data={"media_type": "REELS", "upload_type": "resumable", "caption": text,
                                                     "share_to_feed": "true", "access_token": token}, timeout=60), "container")
    cid = j["id"]
    size = os.path.getsize(path)
    with open(path, "rb") as f:
        r = requests.post(f"https://rupload.facebook.com/ig-api-upload/{V}/{cid}", data=f, timeout=1800,
                          headers={"Authorization": f"OAuth {token}", "offset": "0", "file_size": str(size)})
    _check(r, "upload")
    t0 = time.time()
    while True:
        s = _check(requests.get(f"{G}/{cid}", params={"fields": "status_code,status", "access_token": token}, timeout=60), "status")
        if s.get("status_code") == "FINISHED":
            break
        if s.get("status_code") in ("ERROR", "EXPIRED"):
            raise RuntimeError(f"Instagram processing failed: {s.get('status')}")
        if time.time() - t0 > wait:
            raise RuntimeError("Instagram: still processing after 15 minutes")
        time.sleep(15)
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
                url = post(prepare(os.path.join(d, it["file"]), d), caption(title, text), token, ig)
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
