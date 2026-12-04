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


def facebook_upload(path, title, description, publish_at):
    page = os.environ["FB_PAGE_ID"]
    token = os.environ["FB_PAGE_TOKEN"]
    data = {"access_token": token, "title": title[:250], "description": description[:5000]}
    ts = int(publish_at.timestamp())
    if ts - time.time() > 11 * 60:  # Facebook needs >10 min in the future to schedule
        data.update(published="false", scheduled_publish_time=str(ts))
    with open(path, "rb") as f:
        r = requests.post(f"{GRAPH}/{page}/videos", data=data, files={"source": f}, timeout=900)
    if not r.ok:  # show Facebook's own reason (permission, token type ...)
        try:
            err = r.json().get("error", {})
            raise RuntimeError(f"{r.status_code} {err.get('code')}/{err.get('error_subcode')}: {err.get('message')}")
        except ValueError:
            r.raise_for_status()
    return f"https://facebook.com/{r.json().get('id')}"


def enabled(platform):
    if platform == "youtube":
        return all(os.environ.get(k) for k in ("YT_CLIENT_ID", "YT_CLIENT_SECRET", "YT_REFRESH_TOKEN"))
    if platform == "facebook":
        return all(os.environ.get(k) for k in ("FB_PAGE_ID", "FB_PAGE_TOKEN"))
    return False
