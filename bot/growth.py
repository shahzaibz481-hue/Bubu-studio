"""Growth bot: free, honest ways to get more views, subscribers and followers. Runs every morning (growth.yml).

1. Keyword research (free):
   - YouTube search autocomplete: the exact phrases parents type ("machli jal ki rani", "abc song hindi" ...);
   - tags of the top-ranking kids videos for each of our topics (YouTube Data API, ~1,000 of 10,000 free units).
   -> data/keywords.json. New videos put these phrases first in their tags (vidIQ sends only the first 15).
2. YouTube refresh: a posted video that is 3+ days old and below the channel's median views gets its tags
   rewritten once with today's best search phrases (title and privacy are never touched).
3. Facebook: every live video/Reel of ours gets one Page comment pointing to the Page and the YouTube channel
   (cross-promotion), and new posts get Facebook hashtags + a follow line (publish.facebook_post).
4. Only when the owner asks (dashboard: "hide old facebook posts"): old non-kids Page posts are hidden.
Never: fake views, bots, buying, or spamming groups. Those get channels and Pages banned.

python -m bot.growth            (full run)
"""
import datetime as dt
import json
import os
import re
import statistics
import time

import requests

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
KEYWORDS = os.path.join(ROOT, "data", "keywords.json")
STATE = os.path.join(ROOT, "data", "growth_state.json")
REPORT = os.path.join(ROOT, "docs", "growth.json")
BATCHES = os.path.join(ROOT, "docs", "batches.json")
CONFIG = os.path.join(ROOT, "config.json")
G = "https://graph.facebook.com/v21.0"

GENERIC_SEEDS = ["urdu cartoon", "hindi cartoon", "bachon ki kahani", "kids songs hindi", "hindi rhymes", "urdu poems for kids",
                 "nursery rhymes hindi", "baby songs hindi", "cartoon for kids urdu"]
KIDSY = re.compile(r"kid|baby|bach|child|toddler|rhyme|poem|cartoon|kahani|nursery|learn|abc|alphabet|counting|balgeet|preschool|"
                   r"बच्च|कार्टून|गाना|गीत|कविता|कहानी|کارٹون|بچ|گانا|نظم|کہانی", re.I)
BAD = re.compile(r"cocomelon|peppa|chu ?chu|bheem|motu|patlu|doraemon|shinchan|pinkfong|baby shark|masha|tom and jerry|"
                 r"oggy|gulli|infobells|jugnu|kiddiestv|wow kidz|19 ?19|kids tv|zappy|t-series|game|minecraft|roblox|"
                 # other channels' names, films, other languages and non-kids searches: using them would be misleading
                 r"kidstv|kidsone|kids one|super simple|bounce patrol|little angel|chuchu|hooplakidz|appu|bombay|sunny|"
                 r"punjabi|bhojpuri|tamil|telugu|bangla|marathi|arabic|drama|serial|movie|film|episode|part \d|season|status|"
                 r"dj\b|remix|write|islamic|naat|channel|horror|bhoot|ghost|scary|bhejo|wala\b|randhawa|singer|lyrics|\b\d{2,}\b|[a-z]+\d+", re.I)


def load(p, d):
    try:
        return json.load(open(p))
    except Exception:
        return d


def save(p, obj):
    json.dump(obj, open(p, "w"), indent=1, ensure_ascii=False)


def log(state, text):
    if any(l["text"] == text for l in state.get("log", [])[:6]):  # same message again: don't repeat it
        print("growth:", text)
        return
    state.setdefault("log", []).insert(0,{"t": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%MZ"), "text": text})
    state["log"] = state["log"][:60]
    print("growth:", text)


# ------------------------------------------------------------------ 1. keyword research
def suggest(q, hl="en"):
    """YouTube's own search autocomplete (no key, no cost)."""
    try:
        r = requests.get("https://suggestqueries.google.com/complete/search",
                         params={"client": "firefox", "ds": "yt", "hl": hl, "gl": "PK", "q": q}, timeout=20)
        return [s.strip().lower() for s in r.json()[1] if isinstance(s, str)]
    except Exception as e:
        print("suggest failed:", q, e)
        return []


def topic_seeds(key):
    from . import viral
    from .daily import topic_name
    try:
        en = topic_name(key).lower()
    except Exception:
        en = key
    words = [w for w in viral.EXTRA.get(key, []) if re.match(r"^[a-z0-9 ]+$", w)][:2]
    main = en.replace("learn ", "").replace(" song", "")
    return list(dict.fromkeys([f"{main} song for kids", f"{main} hindi", f"{main} urdu"] + [f"{w} song" for w in words]))


def clean_phrases(rows, need_kid=False):
    out = []
    for p in rows:
        p = re.sub(r"\s+", " ", p.replace("ı", "i")).strip(" -|")
        if 3 <= len(p) <= 45 and len(p.split()) <= 6 and (KIDSY.search(p) or (not need_kid and len(p.split()) <= 2)) and not BAD.search(p) and p not in out:
            out.append(p)
    return out


def competitor_tags(yt, q):
    try:
        ids = [i["id"]["videoId"] for i in yt.search().list(part="id", q=q, type="video", maxResults=10, safeSearch="strict",
                                                            regionCode="PK", relevanceLanguage="hi").execute().get("items", [])
               if i.get("id", {}).get("videoId")]
        if not ids:
            return []
        tags = []
        for v in yt.videos().list(part="snippet", id=",".join(ids)).execute().get("items", []):
            tags += [t.lower().strip() for t in v["snippet"].get("tags", [])]
        count = {}
        for t in tags:
            count[t] = count.get(t, 0) + 1
        return [t for t, n in sorted(count.items(), key=lambda x: -x[1]) if n >= 2]
    except Exception as e:
        print("competitor tags failed:", q, e)
        return []


def research(yt=None):
    from . import writer
    from . import songs
    topics = list(dict.fromkeys(list(writer.LEARN) + list(writer.TOPICS) + list(songs.SPECIAL_SONGS)))
    try:  # the hot topics first: they get competitor tags too (search.list costs quota)
        rank = load(os.path.join(ROOT, "docs", "research.json"), {}).get("ranking", {})
        topics.sort(key=lambda k: -rank.get(k, 0))
    except Exception:
        pass
    out = {"updated": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%MZ"), "generic": [], "topics": {}}
    gen = []
    for s in GENERIC_SEEDS:
        gen += suggest(s) + suggest(s, "hi")
        time.sleep(0.3)
    out["generic"] = clean_phrases(gen, need_kid=True)[:40]
    for i, k in enumerate(topics):
        phrases = []
        for s in topic_seeds(k):
            phrases += suggest(s)
            time.sleep(0.3)
        ph = clean_phrases(phrases)
        if yt is not None and i < 8 and ph:
            ph += [t for t in clean_phrases(competitor_tags(yt, ph[0]), need_kid=True) if t not in ph]
        out["topics"][k] = ph[:25]
    if sum(len(v) for v in out["topics"].values()):  # a failed day never wipes yesterday's research
        old = load(KEYWORDS, {}).get("topics", {})
        out["topics"] = {k: v or old.get(k, []) for k, v in out["topics"].items()}
        save(KEYWORDS, out)
    return out


def top_for(topic, n=8):
    """Best search phrases for a topic (used by narrate.tags / song.tags)."""
    kw = load(KEYWORDS, {})
    return (kw.get("topics", {}).get(topic) or [])[:n]


# ------------------------------------------------------------------ 2. YouTube refresh of weak videos
def refresh_youtube(state):
    from . import publish
    if not publish.enabled("youtube"):
        return
    audit = load(os.path.join(ROOT, "docs", "channel_audit.json"), {})
    views = {v["id"]: v for v in audit.get("videos", [])}
    now = dt.datetime.now(dt.timezone.utc)
    done = state.setdefault("yt_refreshed", {})
    ours = []
    for b in load(BATCHES, {}).get("batches", []):
        for key, url in (b.get("links") or {}).items():
            m = re.search(r"v=([\w-]{11})", url or "")
            if m and m.group(1) in views:
                ours.append((m.group(1), (b.get("topic_keys") or {}).get(key), key))
    if not ours:
        return
    med = statistics.median([views[v]["views"] for v, _, _ in ours])
    for vid, topic, key in ours:
        v = views[vid]
        try:
            age = (now - dt.datetime.fromisoformat(v["published"].replace("Z", "+00:00"))).days
        except Exception:
            continue
        if vid in done or age < 3 or v["views"] > med or v.get("privacy") != "public" or not topic:
            continue
        phrases = top_for(topic, 10)
        if not phrases:
            continue
        try:
            yt = publish._yt()
            cur = yt.videos().list(part="snippet", id=vid).execute()["items"][0]["snippet"].get("tags", [])
            new = list(dict.fromkeys((["shorts"] if key != "main" else []) + phrases + cur))
            total, keep = 0, []
            for t in new:
                if total + len(t) + 3 > 480:
                    break
                keep.append(t)
                total += len(t) + 3
            publish.youtube_update(f"https://youtu.be/{vid}", tags=keep)
            done[vid] = now.strftime("%Y-%m-%d")
            log(state, f"YouTube: new search tags on a weak video ({v['views']} views): {', '.join(phrases[:4])}")
        except Exception as e:
            log(state, f"YouTube tag refresh failed for {vid}: {str(e)[:120]}")


# ------------------------------------------------------------------ 3. Facebook cross-promotion
def fb_token():
    page, tok = os.environ.get("FB_PAGE_ID"), os.environ.get("FB_PAGE_TOKEN")
    if not page or not tok:
        return None, None
    from .publish import _fb_page_token
    return page, _fb_page_token(page, tok)


def promo_text():
    yt = load(CONFIG, {}).get("links", {}).get("youtube", "https://www.youtube.com/@bubutouns")
    return ("👶 A new Bubu Toons cartoon every day! Follow the Page so you don't miss one 💚\n"
            f"▶️ More cartoons and songs on YouTube: {yt}?sub_confirmation=1")


def fb_promote(state):
    page, token = fb_token()
    if not page:
        return
    fbj = load(os.path.join(ROOT, "docs", "facebook.json"), {})
    done = state.setdefault("fb_commented", {})
    for v in fbj.get("videos", []):
        if not v.get("batch") or v.get("published") is False or v["id"] in done:
            continue
        try:
            r = requests.post(f"{G}/{v['id']}/comments", data={"message": promo_text(), "access_token": token}, timeout=60)
            j = r.json()
            if "error" in j:
                raise RuntimeError(j["error"].get("message"))
            done[v["id"]] = j.get("id", "ok")
            log(state, f"Facebook: follow + YouTube comment added on “{(v.get('title') or '')[:50]}”")
        except Exception as e:
            msg = str(e)
            log(state, "Facebook comment not posted: the Page token needs the permissions pages_manage_engagement and "
                       "pages_read_user_content" if "permission" in msg else f"Facebook comment failed: {msg[:140]}")
            break


# ------------------------------------------------------------------ 4. hide old non-kids posts (owner's command only)
def fb_hide_old(before="2026-12-01"):
    page, token = fb_token()
    if not page:
        return "Facebook secrets missing"
    hidden, failed, url = 0, 0, f"{G}/{page}/posts"
    params = {"fields": "id,created_time", "limit": 100, "access_token": token}
    while url:
        j = requests.get(url, params=params, timeout=60).json()
        if "error" in j:
            return f"Facebook refused: {j['error'].get('message')}"
        for p in j.get("data", []):
            if p.get("created_time", "9") < before:
                r = requests.post(f"{G}/{p['id']}", data={"is_hidden": "true", "access_token": token}, timeout=60).json()
                if r.get("success"):
                    hidden += 1
                else:
                    failed += 1
        url, params = (j.get("paging") or {}).get("next"), None
    state = load(STATE, {})
    log(state, f"Facebook: hid {hidden} old non-kids posts" + (f" ({failed} could not be hidden)" if failed else ""))
    save(STATE, state)
    report(state)
    return f"Hid {hidden} old Facebook posts from before {before}" + (f", {failed} could not be hidden" if failed else "") + "."


# ------------------------------------------------------------------ report for the dashboard
def report(state):
    kw = load(KEYWORDS, {})
    d = load(BATCHES, {})
    today = (d.get("batches") or [{}])[0].get("topic_keys", {}) if d.get("batches") else {}
    save(REPORT, {"updated": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%MZ"),
                  "generic": kw.get("generic", [])[:20],
                  "today": {k: (kw.get("topics", {}).get(t) or [])[:8] for k, t in today.items()},
                  "log": state.get("log", [])[:25]})


def run():
    state = load(STATE, {})
    yt = None
    try:
        from . import publish
        if publish.enabled("youtube"):
            yt = publish._yt()
    except Exception as e:
        print("no YouTube login for competitor tags:", e)
    kw = research(yt)
    n = sum(len(v) for v in kw["topics"].values())
    if n:
        log(state, f"Research: {n} search phrases found for {len(kw['topics'])} topics (top now: {', '.join(kw['generic'][:3])})")
    else:
        log(state, "Research: YouTube autocomplete gave nothing today, keeping yesterday's keywords")
    refresh_youtube(state)
    fb_promote(state)
    save(STATE, state)
    report(state)


if __name__ == "__main__":
    run()
