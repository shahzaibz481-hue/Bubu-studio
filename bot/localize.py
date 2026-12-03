"""Translated titles and descriptions (YouTube "localizations") for every posted video.

Viewers whose YouTube is in English or Arabic see the title in their language, and the video can show up in
their searches too. Runs with the channel counter (channel.yml) and only touches videos it has not done yet.
State: data/localized.json."""
import json
import os
import re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
STATE = os.path.join(ROOT, "data", "localized.json")


def texts(topic, short):
    from .narrate import SEARCH
    from .writer import info
    i = info(topic)
    en_lead = SEARCH.get(topic) or i["en"]
    ar = i.get("tr", {}).get("ar") or i["en"]
    if short:
        en_t = f"{en_lead.split(' | ')[0]} | Urdu Hindi Kids Cartoon #shorts"
        ar_t = f"{ar} | كرتون أطفال #shorts"
    else:
        en_t = f"{en_lead} | Urdu Hindi Kids Cartoon | Bubu Toons"
        ar_t = f"{ar} | كرتون تعليمي للأطفال | Bubu Toons"
    en_d = (f"{i['en']}: a happy cartoon for babies, toddlers and kids in Urdu and Hindi, with songs, games and a good lesson. "
            "New videos every day on Bubu Toons.")
    ar_d = f"{ar}: كرتون سعيد للأطفال الصغار مع أغاني وألعاب ودرس جميل. فيديوهات جديدة كل يوم على Bubu Toons."
    return {"en": {"title": en_t[:100], "description": en_d}, "ar": {"title": ar_t[:100], "description": ar_d}}


def wanted():
    from .playlists import _topic_key, BATCHES
    d = json.load(open(BATCHES)) if os.path.exists(BATCHES) else {}
    out = []
    for b in d.get("batches", []):
        keys, names = b.get("topic_keys", {}), b.get("topics", {})
        for item, url in (b.get("links") or {}).items():
            m = re.search(r"v=([\w-]{11})", url or "")
            t = _topic_key(keys.get(item) or names.get(item, ""))
            if (b.get("formats") or {}).get(item) == "song":  # song videos keep their own song titles
                continue
            if m and t:
                out.append((m.group(1), t, item.startswith("short")))
    return out


def run():
    done = json.load(open(STATE)) if os.path.exists(STATE) else []
    todo = [w for w in wanted() if w[0] not in done]
    if not todo:
        print("localize: nothing new")
        return
    from .publish import _yt
    yt = _yt()
    for vid, topic, short in todo:
        try:
            items = yt.videos().list(part="snippet,localizations", id=vid).execute().get("items", [])
            if not items:
                done.append(vid); continue
            sn = items[0]["snippet"]
            loc = items[0].get("localizations", {})
            loc.update(texts(topic, short))
            body = {"id": vid, "snippet": {"title": sn["title"], "description": sn.get("description", ""), "tags": sn.get("tags", []),
                                           "categoryId": sn.get("categoryId", "1"), "defaultLanguage": sn.get("defaultLanguage") or "ur"},
                    "localizations": loc}
            yt.videos().update(part="snippet,localizations", body=body).execute()
            done.append(vid)
            print("localized", vid, topic)
        except Exception as e:
            print("localize error", vid, str(e)[:200])
        json.dump(done, open(STATE, "w"), indent=1)


if __name__ == "__main__":
    run()
