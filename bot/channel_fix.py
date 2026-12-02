"""One-off channel cleanup approved by the owner on 2026-12-02: kids description,
keywords, country, and the old Excel video set to private (not deleted)."""
from .publish import _yt

DESC = ("Welcome to BUBU TOONS! 💚💜 Funny cartoons, songs and learning videos for babies, "
        "toddlers and kids — colors, numbers, ABC, animals, shapes and good habits with Dudi & Dam Dam. "
        "New videos every day! Safe, happy and made for kids.")
KEYWORDS = ('"kids cartoon" "nursery rhymes" "toddler learning" "baby songs" "colors for kids" '
            '"numbers for kids" "abc for kids" "funny cartoon" "learning videos for kids" "bubu toons"')
HIDE = ["ROCo7M2MRnE"]  # Excel Production Planning Sheet


def run():
    yt = _yt()
    ch = yt.channels().list(part="brandingSettings", mine=True).execute()["items"][0]
    b = ch["brandingSettings"]
    c = b.setdefault("channel", {})
    c["description"], c["keywords"], c["country"] = DESC, KEYWORDS, "PK"
    import time
    tries = [c, {k: c[k] for k in ("title", "description", "keywords", "country") if c.get(k)}]
    for n, body in enumerate(tries * 2):
        try:
            yt.channels().update(part="brandingSettings", body={"id": ch["id"], "brandingSettings": {"channel": body}}).execute()
            print("channel: description, keywords, country updated"); break
        except Exception as e:
            print("channel update try", n + 1, "failed:", str(e)[:160]); time.sleep(8)
    for vid in HIDE:
        items = yt.videos().list(part="status", id=vid).execute().get("items", [])
        if not items:
            print("video not found", vid); continue
        st = items[0]["status"]
        body = {"privacyStatus": "private", "embeddable": st.get("embeddable", True),
                "license": st.get("license", "youtube"), "publicStatsViewable": st.get("publicStatsViewable", True),
                "selfDeclaredMadeForKids": st.get("madeForKids", False)}
        yt.videos().update(part="status", body={"id": vid, "status": body}).execute()
        print("video private:", vid)


if __name__ == "__main__":
    run()
