"""Puts docs/brand/banner.png on the channel (once per new banner). The profile picture can't be set
through the YouTube API, so docs/brand/logo.png is for the owner to upload in YouTube Studio."""
import hashlib
import json
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BANNER = os.path.join(ROOT, "docs", "brand", "banner.png")
STATE = os.path.join(ROOT, "data", "branding.json")


def run():
    if not os.path.exists(BANNER):
        return
    h = hashlib.md5(open(BANNER, "rb").read()).hexdigest()
    st = json.load(open(STATE)) if os.path.exists(STATE) else {}
    if st.get("banner") == h:
        print("branding: banner already on the channel")
        return
    from googleapiclient.http import MediaFileUpload
    from .publish import _yt
    yt = _yt()
    url = yt.channelBanners().insert(media_body=MediaFileUpload(BANNER, mimetype="image/png")).execute()["url"]
    ch = yt.channels().list(part="brandingSettings", mine=True).execute()["items"][0]
    b = ch["brandingSettings"]
    b.setdefault("image", {})["bannerExternalUrl"] = url
    yt.channels().update(part="brandingSettings", body={"id": ch["id"], "brandingSettings": {"channel": b.get("channel", {}), "image": b["image"]}}).execute()
    json.dump({"banner": h, "url": url}, open(STATE, "w"), indent=1)
    print("branding: new banner set")


if __name__ == "__main__":
    run()
