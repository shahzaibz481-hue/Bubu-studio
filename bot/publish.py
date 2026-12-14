"""Publisher: uploads approved videos to YouTube (scheduled, Made for Kids) and the Facebook Page."""
import datetime as dt
import os
import time

import requests

PKT = dt.timezone(dt.timedelta(hours=5))


# ------------------------------------------------------------------ YouTube (free YouTube Data API)
def _yt():
    from google.oauth2.credentials import Credentials
    from googleapiclient.discovery import build
    creds = Credentials(None, refresh_token=os.environ["YT_REFRESH_TOKEN"], token_uri="https://oauth2.googleapis.com/token",
                        client_id=os.environ["YT_CLIENT_ID"], client_secret=os.environ["YT_CLIENT_SECRET"],
                        scopes=["https://www.googleapis.com/auth/youtube.upload", "https://www.googleapis.com/auth/youtube"])
    return build("youtube", "v3", credentials=creds, cache_discovery=False)


def clean(text):
    """YouTube refuses < and > in titles, descriptions and tags."""
    return str(text).replace("<", "").replace(">", "").strip()


def youtube_upload(path, title, description, tags, publish_at, thumbnail=None):
    from googleapiclient.http import MediaFileUpload
    yt = _yt()
    body = {
        "snippet": {"title": clean(title)[:100], "description": clean(description)[:4900],
                    "tags": [clean(t) for t in tags if clean(t)][:25], "categoryId": "1"},
        "status": {"privacyStatus": "private", "publishAt": publish_at.astimezone(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.000Z"),
                   "selfDeclaredMadeForKids": True},
    }
    req = yt.videos().insert(part="snippet,status", body=body, media_body=MediaFileUpload(path, chunksize=8 * 1024 * 1024, resumable=True))
    resp = None
    while resp is None:
        _, resp = req.next_chunk()
    vid = resp["id"]
    if thumbnail:
        try:
            yt.thumbnails().set(videoId=vid, media_body=MediaFileUpload(thumbnail)).execute()
        except Exception as e:  # needs a verified channel
            print("thumbnail not set:", e)
    return f"https://youtu.be/{vid}"


# ------------------------------------------------------------------ Facebook Page (free Graph API)
GRAPH = "https://graph-video.facebook.com/v21.0"


_PAGE_TOKEN = {}


def _fb_page_token(page, token):
    """FB_PAGE_TOKEN may hold a page token or the owner's user token: turn a user token into the page token."""
    if page not in _PAGE_TOKEN:
        try:
            r = requests.get(f"https://graph.facebook.com/v21.0/{page}", params={"fields": "access_token", "access_token": token}, timeout=60)
            _PAGE_TOKEN[page] = r.json().get("access_token") or token
        except Exception:
            _PAGE_TOKEN[page] = token
    return _PAGE_TOKEN[page]


FB_SINGLE_MAX = 90 * 1024 * 1024  # bigger files go up in pieces (14 Dec 2026: a 190 MB main video got "413 Request Entity Too Large")
FB_CHUNK = 32 * 1024 * 1024


def _fb_error(r):
    try:
        err = r.json().get("error", {})
        return RuntimeError(f"{r.status_code} {err.get('code')}/{err.get('error_subcode')}: {err.get('message')}")
    except ValueError:
        return RuntimeError(f"{r.status_code}: {r.text[:200]}")


def facebook_upload_resumable(path, data, page, token):
    """Facebook's resumable upload for a Page video (upload_phase start / transfer / finish), for files too big for
    one request. Same page, token, title, description and schedule as the one-request upload."""
    size = os.path.getsize(path)
    r = requests.post(f"{GRAPH}/{page}/videos", data={"access_token": token, "upload_phase": "start", "file_size": str(size)}, timeout=120)
    if not r.ok:
        raise _fb_error(r)
    j = r.json()
    session, vid = j["upload_session_id"], j.get("video_id")
    start, end = int(j["start_offset"]), int(j["end_offset"])
    with open(path, "rb") as f:
        while start < end:
            f.seek(start)
            chunk = f.read(end - start)
            for attempt in range(3):  # the same piece again is safe: Facebook keys it by its offset
                t = requests.post(f"{GRAPH}/{page}/videos", timeout=900, data={
                    "access_token": token, "upload_phase": "transfer", "upload_session_id": session, "start_offset": str(start)},
                    files={"video_file_chunk": ("chunk", chunk, "application/octet-stream")})
                if t.ok:
                    break
                time.sleep(5 * (attempt + 1))
            else:
                raise _fb_error(t)
            start, end = int(t.json()["start_offset"]), int(t.json()["end_offset"])
    fin = dict(data, upload_phase="finish", upload_session_id=session)
    r = requests.post(f"{GRAPH}/{page}/videos", data=fin, timeout=300)
    if not r.ok or not r.json().get("success", True):
        raise _fb_error(r)
    return f"https://facebook.com/{vid}"


def facebook_upload(path, title, description, publish_at):
    page = os.environ["FB_PAGE_ID"]
    token = _fb_page_token(page, os.environ["FB_PAGE_TOKEN"])
    data = {"access_token": token, "title": title[:250], "description": description[:5000]}
    ts = int(publish_at.timestamp())
    if ts - time.time() > 11 * 60:  # Facebook needs >10 min in the future to schedule
        data.update(published="false", scheduled_publish_time=str(ts))
    if os.path.getsize(path) > FB_SINGLE_MAX:  # Phase 21 fix; smaller files keep the one-request upload below
        return facebook_upload_resumable(path, data, page, token)
    with open(path, "rb") as f:
        r = requests.post(f"{GRAPH}/{page}/videos", data=data, files={"source": f}, timeout=900)
    if not r.ok:  # show Facebook's own reason (permission, token type ...)
        try:
            err = r.json().get("error", {})
            raise RuntimeError(f"{r.status_code} {err.get('code')}/{err.get('error_subcode')}: {err.get('message')}")
        except ValueError:
            r.raise_for_status()
    return f"https://facebook.com/{r.json().get('id')}"


def facebook_reel_upload(path, description, publish_at, title=""):
    """Shorts go to Facebook as Reels: Reels are shown to people who don't follow the Page yet, page videos mostly aren't."""
    page = os.environ["FB_PAGE_ID"]
    token = _fb_page_token(page, os.environ["FB_PAGE_TOKEN"])
    g = "https://graph.facebook.com/v21.0"
    r = requests.post(f"{g}/{page}/video_reels", data={"upload_phase": "start", "access_token": token}, timeout=60)
    r.raise_for_status()
    vid = r.json()["video_id"]
    size = os.path.getsize(path)
    with open(path, "rb") as f:
        u = requests.post(f"https://rupload.facebook.com/video-upload/v21.0/{vid}", data=f, timeout=900,
                          headers={"Authorization": f"OAuth {token}", "offset": "0", "file_size": str(size)})
    u.raise_for_status()
    data = {"upload_phase": "finish", "video_id": vid, "access_token": token, "description": description[:2200]}
    if title:
        data["title"] = title[:250]
    ts = int(publish_at.timestamp())
    if ts - time.time() > 11 * 60:
        data.update(video_state="SCHEDULED", scheduled_publish_time=str(ts))
    else:
        data["video_state"] = "PUBLISHED"
    f = requests.post(f"{g}/{page}/video_reels", data=data, timeout=120)
    if not f.ok or not f.json().get("success", True):
        raise RuntimeError(f"reel finish {f.status_code}: {f.text[:200]}")
    return f"https://facebook.com/{vid}"


def facebook_post(path, title, description, publish_at, kind="main"):
    """Main video as a Page video, Shorts as Reels (falls back to a Page video if Reels are refused)."""
    if "Follow" not in description:  # Facebook finds Reels by hashtags; ask viewers to follow
        description = (description.rstrip() + "\n\n👶 Follow Bubu Toons for a new cartoon every day!\n"
                       "#kidscartoon #cartoonforkids #urducartoon #hindicartoon #kidssongs #nurseryrhymes #bubutoons"
                       + (" #reels #kidsreels" if kind != "main" else ""))
    if kind != "main":
        try:
            return facebook_reel_upload(path, f"{title}\n\n{description}", publish_at, title)
        except Exception as e:
            print("reel upload failed, posting as a page video:", e)
    return facebook_upload(path, title, description, publish_at)


def facebook_update(url, title=None, description=None):
    """Change the title / description of a video already on the Page (scheduled or live)."""
    vid = str(url).rstrip("/").split("/")[-1]
    page = os.environ["FB_PAGE_ID"]
    token = _fb_page_token(page, os.environ["FB_PAGE_TOKEN"])
    data = {"access_token": token}
    if title is not None:
        data["name"] = title[:250]
    if description is not None:
        data["description"] = description[:5000]
    r = requests.post(f"https://graph.facebook.com/v21.0/{vid}", data=data, timeout=60)
    if not r.ok:
        raise RuntimeError(f"{r.status_code}: {r.text[:200]}")


def youtube_update(url, title=None, description=None, tags=None):
    """Change title / description / tags of a video already on YouTube (snippet only, privacy is never touched)."""
    import re
    m = re.search(r"(?:v=|youtu\.be/|shorts/)([\w-]{11})", str(url))
    if not m:
        raise ValueError(f"no video id in {url}")
    yt = _yt()
    cur = yt.videos().list(part="snippet", id=m.group(1)).execute().get("items", [])
    if not cur:
        raise RuntimeError("video not found on the channel")
    sn = cur[0]["snippet"]
    body = {"id": m.group(1), "snippet": {"title": sn["title"], "description": sn.get("description", ""),
                                         "tags": sn.get("tags", []), "categoryId": sn.get("categoryId", "1")}}
    if title is not None:
        body["snippet"]["title"] = clean(title)[:100]
    if description is not None:
        body["snippet"]["description"] = clean(description)[:4900]
    if tags is not None:
        body["snippet"]["tags"] = [clean(t) for t in tags if clean(t)][:30]
    if sn.get("defaultLanguage"):
        body["snippet"]["defaultLanguage"] = sn["defaultLanguage"]
    yt.videos().update(part="snippet", body=body).execute()


def enabled(platform):
    if platform == "youtube":
        return all(os.environ.get(k) for k in ("YT_CLIENT_ID", "YT_CLIENT_SECRET", "YT_REFRESH_TOKEN"))
    if platform == "facebook":
        return all(os.environ.get(k) for k in ("FB_PAGE_ID", "FB_PAGE_TOKEN"))
    return False
