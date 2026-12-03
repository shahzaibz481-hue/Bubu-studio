"""Playlists: every posted video goes into its topic playlist (ABC, Colors, Counting ... Stories, Shorts).

On "made for kids" videos YouTube turns off end screens and cards, so playlists are what keeps a child
watching one Bubu video after another. Runs with the channel counter (channel.yml); it only calls the
YouTube API when a new link appears in docs/batches.json. State: data/playlists.json."""
import json
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
STATE = os.path.join(ROOT, "data", "playlists.json")
BATCHES = os.path.join(ROOT, "docs", "batches.json")

PLAYLISTS = {  # key: (title, description)
    "phonics": ("ABC Phonics Song | A for Apple | Urdu Hindi | Bubu Toons", "ABC, phonics and alphabet songs for kids in Urdu and Hindi. اے بی سی | एबीसी"),
    "colors": ("Learn Colors for Kids | Rang Seekhen | Urdu Hindi | Bubu Toons", "Colors songs and games for toddlers. رنگ سیکھیں | रंग सीखें"),
    "numbers": ("Counting 1 to 10 | Ginti | Urdu Hindi | Bubu Toons", "Numbers and counting songs for kids. گنتی | गिनती"),
    "shapes": ("Learn Shapes for Kids | Urdu Hindi | Bubu Toons", "Circle, square, triangle and more. شکلیں | आकार"),
    "animals": ("Animal Sounds for Kids | Janwar | Urdu Hindi | Bubu Toons", "Animal names and sounds for toddlers. جانور | जानवर"),
    "vehicles": ("Vehicles for Kids | Gaadiyan | Urdu Hindi | Bubu Toons", "Car, bus, train and plane songs. گاڑیاں | गाड़ियाँ"),
    "fruits": ("Fruits and Vegetables for Kids | Urdu Hindi | Bubu Toons", "Healthy food songs for toddlers. پھل اور سبزیاں | फल और सब्ज़ियाँ"),
    "habits": ("Good Habits for Kids | Achhi Aadatein | Urdu Hindi | Bubu Toons", "Brush, wash hands, tidy up, sleep on time. اچھی عادتیں | अच्छी आदतें"),
    "stories": ("Kids Stories Cartoon | Bachon ki Kahani | Urdu Hindi | Bubu Toons", "Short moral stories for kids with our cartoon friends. بچوں کی کہانیاں | बच्चों की कहानियाँ"),
    "songs": ("Kids Songs Urdu Hindi | Bachon ke Gaane | Nursery Rhymes | Bubu Toons", "Our own songs for kids: sing, clap and dance along. بچوں کے گانے | बच्चों के गाने"),
    "shorts": ("Bubu Toons Shorts | Kids Cartoon Shorts Urdu Hindi", "Quick fun cartoon Shorts for kids."),
    "weekly": ("Bubu Toons Long Videos | 30 Min Kids Cartoon Compilation Urdu Hindi", "The whole week in one long video: songs, stories and learning."),
}


def _topic_key(name):
    """Batch entries keep topic keys (newer) or display names (older)."""
    from .writer import LEARN, TOPICS
    if name in LEARN or name in TOPICS:
        return name
    for k, v in LEARN.items():
        if v.get("en") == name:
            return k
    for k, v in TOPICS.items():
        if v.get("en") == name:
            return k
    return None


def wanted():
    """[(playlist_key, video_id)] for every posted link on the dashboard."""
    from .writer import LEARN
    import re
    d = json.load(open(BATCHES)) if os.path.exists(BATCHES) else {}
    out = []
    for b in d.get("batches", []):
        keys, names = b.get("topic_keys", {}), b.get("topics", {})
        for item, url in (b.get("links") or {}).items():
            m = re.search(r"v=([\w-]{11})", url or "")
            if not m:
                continue
            vid = m.group(1)
            t = _topic_key(keys.get(item) or names.get(item, ""))
            if (b.get("formats") or {}).get(item) == "song":
                out.append(("songs", vid))
            if item == "weekly":
                out.append(("weekly", vid)); continue
            if item.startswith("short"):
                out.append(("shorts", vid))
                if t in LEARN:
                    out.append((t, vid))
            elif t in LEARN:
                out.append((t, vid))
            else:
                out.append(("stories", vid))
    return out


def run():
    state = json.load(open(STATE)) if os.path.exists(STATE) else {"ids": {}, "added": []}
    todo = [(p, v) for p, v in wanted() if f"{p}:{v}" not in state["added"]]
    if not todo:
        print("playlists: nothing new")
        return
    from .publish import _yt
    yt = _yt()
    for p, vid in todo:
        try:
            if p not in state["ids"]:
                title, desc = PLAYLISTS[p]
                r = yt.playlists().insert(part="snippet,status", body={
                    "snippet": {"title": title, "description": desc + "\n\nNew videos every day on Bubu Toons.", "defaultLanguage": "ur"},
                    "status": {"privacyStatus": "public"}}).execute()
                state["ids"][p] = r["id"]
                print("playlist created:", p, r["id"])
            yt.playlistItems().insert(part="snippet", body={"snippet": {
                "playlistId": state["ids"][p], "resourceId": {"kind": "youtube#video", "videoId": vid}}}).execute()
            state["added"].append(f"{p}:{vid}")
            print("added", vid, "to", p)
        except Exception as e:  # a deleted video or a quota hiccup must not stop the others
            print("playlist error", p, vid, str(e)[:200])
            if "videoNotFound" in str(e):
                state["added"].append(f"{p}:{vid}")
        json.dump(state, open(STATE, "w"), indent=1)


if __name__ == "__main__":
    run()
