"""Finds out by itself when Google has passed the YouTube API audit, then switches uploads from vidIQ (Claude) to GitHub.

Twice a week it uploads a 2-second blank test video as "unlisted" with our own API key and reads it back:
- still "private"  -> the project is not audited yet (Google locks such uploads), nothing changes;
- "unlisted"       -> audit passed: config.json "youtube_upload" becomes "api", the owner gets a GitHub issue.
The test video is deleted right away in both cases. Any error: nothing is changed."""
import json
import os
import subprocess
import sys

from . import publish

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CONFIG = os.path.join(ROOT, "config.json")
BATCHES = os.path.join(ROOT, "docs", "batches.json")


def test_upload():
    from googleapiclient.http import MediaFileUpload
    path = "/tmp/audit_test.mp4"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "color=c=white:s=320x240:d=2",
                    "-f", "lavfi", "-i", "anullsrc=r=44100:cl=mono", "-t", "2", "-shortest", path], check=True)
    yt = publish._yt()
    body = {"snippet": {"title": "audit check (deleted automatically)", "categoryId": "1"},
            "status": {"privacyStatus": "unlisted", "selfDeclaredMadeForKids": True}}
    vid = yt.videos().insert(part="snippet,status", body=body, media_body=MediaFileUpload(path)).execute()["id"]
    try:
        items = yt.videos().list(part="status", id=vid).execute().get("items", [])
        return items[0]["status"].get("privacyStatus") if items else None
    finally:
        try:
            yt.videos().delete(id=vid).execute()
        except Exception as e:
            print("could not delete the test video", vid, e)


def main():
    cfg = json.load(open(CONFIG))
    if cfg.get("youtube_upload") == "api":
        print("already on the YouTube API: nothing to check")
        return
    if not publish.enabled("youtube"):
        sys.exit("YouTube secrets missing")
    privacy = test_upload()
    print("test upload came back as:", privacy)
    if privacy != "unlisted":
        print("not audited yet: uploads stay with vidIQ")
        return
    cfg["youtube_upload"] = "api"
    json.dump(cfg, open(CONFIG, "w"), indent=1, ensure_ascii=False)
    try:
        d = json.load(open(BATCHES))
        d["youtube_upload"] = "api"
        json.dump(d, open(BATCHES, "w"), indent=1, ensure_ascii=False)
    except Exception:
        pass
    msg = ("🎉 **Google ne YouTube API audit pass kar diya!**\n\n"
           "Ab dashboard par Approve dabate hi GitHub khud videos YouTube par schedule karega. Claude / vidIQ ki zaroorat nahi rahi.\n\n"
           "**Aap ka ek kaam:** Claude app mein scheduled task \"Bubu Toons – post approved videos to YouTube\" band (pause) kar dein, "
           "taake Claude ke credits bilkul kharch na hon.\n\n_Yeh check khud chala tha (bot/audit_check.py)._")
    subprocess.run(["gh", "issue", "create", "--title", "✅ YouTube audit pass: ab sab free aur automatic", "--body", msg], check=False)
    print("switched to the YouTube API")


if __name__ == "__main__":
    main()
