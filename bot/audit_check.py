"""Finds out by itself when Google has passed the YouTube API audit, then switches uploads from vidIQ (Claude) to GitHub.

Google does not lock an unaudited upload at once: right after upload it still reads "unlisted", and it is
locked to "private" later. So the check runs in two steps, a few days apart:
  1. upload a 2-second blank test video as "unlisted" and remember its id (data/audit_test.json);
  2. next run (3-4 days later): if the test video is STILL "unlisted" and fully processed, the audit passed:
     config.json "youtube_upload" becomes "api" and the owner gets a GitHub issue. If it became "private",
     it is not audited yet. Either way the test video is deleted and a new one is uploaded.
Any error: nothing is changed."""
import datetime as dt
import json
import os
import subprocess
import sys

from . import publish

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CONFIG = os.path.join(ROOT, "config.json")
BATCHES = os.path.join(ROOT, "docs", "batches.json")
STATE = os.path.join(ROOT, "data", "audit_test.json")
MIN_AGE_H = 48  # the test video must stay unlisted this long before we believe it


def upload_test(yt):
    from googleapiclient.http import MediaFileUpload
    path = "/tmp/audit_test.mp4"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "color=c=white:s=320x240:d=2",
                    "-f", "lavfi", "-i", "anullsrc=r=44100:cl=mono", "-t", "2", "-shortest", path], check=True)
    body = {"snippet": {"title": "audit check (deleted automatically)", "categoryId": "1"},
            "status": {"privacyStatus": "unlisted", "selfDeclaredMadeForKids": True}}
    vid = yt.videos().insert(part="snippet,status", body=body, media_body=MediaFileUpload(path)).execute()["id"]
    json.dump({"id": vid, "uploaded": dt.datetime.now(dt.timezone.utc).isoformat()}, open(STATE, "w"), indent=1)
    print("test video uploaded:", vid)


def switch_to_api():
    cfg = json.load(open(CONFIG))
    cfg["youtube_upload"] = "api"
    json.dump(cfg, open(CONFIG, "w"), indent=1, ensure_ascii=False)
    try:
        d = json.load(open(BATCHES))
        d["youtube_upload"] = "api"
        json.dump(d, open(BATCHES, "w"), indent=1, ensure_ascii=False)
    except Exception:
        pass
    msg = ("🎉 **Google ne YouTube API audit pass kar diya!**\n\n"
           "Test video 2 din se zyada baad bhi unlisted rahi, yani ab GitHub ki uploads lock nahi hotin. "
           "Ab dashboard par Approve dabate hi GitHub khud videos YouTube par schedule karega. Claude / vidIQ ki zaroorat nahi rahi.\n\n"
           "**Aap ka ek kaam:** Claude app mein scheduled task \"Bubu Toons – post approved videos to YouTube\" band (pause) kar dein, "
           "taake Claude ke credits bilkul kharch na hon.\n\n"
           "Agar pehli GitHub upload ke baad YouTube Studio mein video \"private (locked)\" dikhe, to dashboard Settings mein "
           "YouTube upload wapas \"vidIQ\" kar dein aur bataiye.")
    subprocess.run(["gh", "issue", "create", "--title", "✅ YouTube audit pass: ab sab free aur automatic", "--body", msg], check=False)
    print("switched to the YouTube API")


def main():
    cfg = json.load(open(CONFIG))
    if cfg.get("youtube_upload") == "api":
        print("already on the YouTube API: nothing to check")
        return
    if not publish.enabled("youtube"):
        sys.exit("YouTube secrets missing")
    yt = publish._yt()
    st = None
    try:
        st = json.load(open(STATE))
    except Exception:
        pass
    if not st:
        upload_test(yt)
        return
    age_h = (dt.datetime.now(dt.timezone.utc) - dt.datetime.fromisoformat(st["uploaded"])).total_seconds() / 3600
    items = yt.videos().list(part="status", id=st["id"]).execute().get("items", [])
    s = items[0]["status"] if items else {}
    print(f"test video {st['id']}, {age_h:.0f} h old:", s)
    if items and age_h < MIN_AGE_H:
        print("too early to judge, checking again next run")
        return
    passed = bool(items) and s.get("privacyStatus") == "unlisted" and s.get("uploadStatus") == "processed"
    if items:
        try:
            yt.videos().delete(id=st["id"]).execute()
        except Exception as e:
            print("could not delete the test video:", e)
    os.remove(STATE)
    if passed:
        switch_to_api()
    else:
        print("not audited yet (or the test video vanished): uploads stay with vidIQ; new test video")
        upload_test(yt)


if __name__ == "__main__":
    main()
