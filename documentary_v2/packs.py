"""Script packs: loading, strict validation and duplicate prevention."""
from __future__ import annotations

import json
import re
from datetime import datetime, timedelta
from difflib import SequenceMatcher
from pathlib import Path
from typing import Any

from documentary_v2 import research, standards as S
from documentary_v2.categories import WEEKLY_CATEGORIES
from documentary_v2.topic_engine import normalize_title

DATA_SCENES = {"bars", "timeline", "map3d"}
FILM_SCENES = {"above_clouds", "cockpit", "reading", "face"}      # film_scenes.py: put into a film by cutaways.py, where the words ask for them
OWN_SCENES = {"pic_depth", "pic_wall", "pic_table", "pic_hall", "pic_tiles", "terrain"}   # made from the subject itself, see looks.py
STORY_SCENES = {"story_set", "workshop", "spy_plane", "secret_base", "salt_horses", "pink_salt", "drying_sea", "salt_mine", "lahore_fort", "diamond", "bone_lake", "moon_ship", "mission_control", "diving_ball", "ice_ship", "ice_camp", "lifeboat", "ship_deck", "under_ice", "deep_sea", "lighthouse", "cave", "cave_jungle", "tulip_field", "canal_town", "auction_room", "coins", "rocket", "spacecraft", "train", "airplane", "laboratory", "jungle_temple", "clay_army", "gears", "old_well", "river_city", "signs", "castle", "night_village", "hourglass"}      # scenes_story.py
SCENE_NAMES = OWN_SCENES | STORY_SCENES | FILM_SCENES | {"desert_drive", "ancient_city", "drain", "great_bath", "excavation", "desert_pyramid", "map3d", "bars", "timeline", "black_hole", "infall", "star_orbits", "spacetime", "merger", "radio_dishes", "globe", "ocean_ship", "mountains", "modern_city", "factory", "archive", "planet"}
MAX_SIMILARITY = 0.55
SUBJECT_REST_DAYS = 180   # the same subject may return only after this, and only as a different film
URDU, HINDI, LATIN = re.compile(r"[\u0600-\u06ff]"), re.compile(r"[\u0900-\u097f]"), re.compile(r"[A-Za-z]{3,}")


def spoken_urdu(text: str) -> bool:
    """Everyday Urdu in Urdu script. English words may stay in Latin letters, so the voice says them in English."""
    ws = [w for w in text.split() if re.search(r"\w", w)]
    return bool(ws) and not HINDI.search(text) and sum(bool(URDU.search(w)) for w in ws) >= .4 * len(ws)


def words(lines: list[dict[str, str]], lang: str = "ur") -> int:
    return sum(len(x[lang].split()) for x in lines)


def text_of(pack: dict[str, Any]) -> str:
    return " ".join(x["ur"] for c in pack.get("chapters", []) for x in c["lines"])


SMALL = set("about after again also because been being between came does down each even every from have here into it's just like made many more most much only other over said same should some still such than that their them then there these they this those through very want were what when where which while whole will with would year years them became become company film".split())


def retold(a: str, b: str) -> bool:
    """Do two statements tell the same thing in other words? A question may share its words with the answer."""
    if a.strip().endswith("?") != b.strip().endswith("?"): return False
    x, y = ({w[:6] for w in re.findall(r"[a-z]{4,}|\d+", t.lower()) if w not in SMALL} for t in (a, b)); small = min(len(x), len(y))
    return small >= 3 and len(x & y) >= .7 * small


VAGUE = re.compile(r"something (strange|new|big|happened)|new things|\b(the|this|its) (answer|story|journey|calculation)\b|answer to (this|that)|look at this|a big (decision|market|business)|\bis (now )?very (high|big|large|low|dangerous|different)|\bvery (high|dangerous|different|big)\.|what (is|comes) next|is there anyone|moves? forward|is not (that|so) easy|no easy task|things changed|changed everything|all this|all that\b|these (areas|things)|that is why the (cost|expenses)|this place (is|had)|huge disasters", re.I)
MOST = 630          # Urdu words of a film; with more a slow voice passes four minutes, and the evening ends without a film
LEAST = {"film": 470, "short": 84}      # Urdu words; with fewer a fast voice misses three minutes, or thirty seconds


def thin_story(pack: dict[str, Any]) -> list[str]:
    """What made viewers leave: lines that say nothing in particular, rows of questions, and texts too short for their length rule.
    The limits come from the hand-written films (at most 3 vague lines and 24% questions); the refused ones had 12 and 28%."""
    film = [x for c in pack.get("chapters", []) for x in c["lines"]]; shorts = [s["lines"] for s in pack.get("shorts", [])]; bad = []; every = [x["en"] for x in film] + [x["en"] for s in shorts for x in s]
    vague = [t for t in every if VAGUE.search(t)]; asked = sum(x["en"].strip().endswith("?") for x in film) / max(1, len(film))
    if len(vague) > 4: bad.append(f"{len(vague)} lines that say nothing in particular, such as: {vague[0]}")
    if asked > .26: bad.append(f"{asked:.0%} of the lines are questions")
    if words(film) > MOST: bad.append(f"{words(film)} words, too many for four minutes")
    if words(film) < LEAST["film"]: bad.append(f"only {words(film)} words in the film")
    for k, s in enumerate(shorts, 1):
        if words(s) < LEAST["short"]: bad.append(f"Short {k} has only {words(s)} words")
    return bad


def validate(pack: dict[str, Any]) -> list[str]:
    """Return every problem that makes a pack unfit for production."""
    bad: list[str] = []
    for key in ("id", "subject", "title_en", "category_slug", "summary_en", "keywords"):
        if not pack.get(key): bad.append(f"missing {key}")
    if pack.get("category_slug") and pack["category_slug"] not in {c.slug for c in WEEKLY_CATEGORIES.values()}: bad.append(f"unknown category {pack['category_slug']}")      # it would never get its day
    if pack.get("title_hi") and not (HINDI.search(pack["title_hi"]) and len(pack["title_hi"]) <= 70): bad.append("the Hindi title is not in Hindi letters or too long")
    ids = {s.get("id") for s in pack.get("sources", []) if str(s.get("url", "")).startswith("https://")}
    if len(ids) < 2: bad.append("fewer than two sources")
    if not any(research.trusted(str(s.get("url", ""))) for s in pack.get("sources", [])): bad.append("no source from a trusted house: the finished film would be refused")          # asked before a night of drawing, not after it
    if len(pack.get("facts", [])) < 5: bad.append("fewer than five sourced facts")
    for f in pack.get("facts", []):
        if not set(f.get("sources", [])) <= ids or not f.get("sources"): bad.append(f"fact without a listed source: {f.get('claim')}")
        if f.get("status") not in {"established", "estimate", "disputed"}: bad.append(f"fact without a certainty label: {f.get('claim')}")
    ch = pack.get("chapters", [])
    if pack.get("origin") == "local_model":
        told = [x.get("en", "") for c in ch for x in c.get("lines", [])]; bad += [f"told twice: {b}" for i, b in enumerate(told) if any(retold(a, b) for a in told[:i])] + thin_story(pack)
    if len(pack.get("shorts", [])) != S.SHORTS_PER_MAIN: bad.append(f"{len(pack.get('shorts', []))} Shorts, expected {S.SHORTS_PER_MAIN}")
    if pack.get("long"):
        if not 20 <= len(ch) <= 32: bad.append(f"{len(ch)} chapters, a long film has 20 to 32")
    elif len(ch) != 7: bad.append(f"{len(ch)} chapters, expected 7")
    if not DATA_SCENES & {s["scene"] for c in ch for s in c["shots"]}: bad.append("no map, chart or timeline")
    if len({s["scene"] for c in ch for s in c["shots"]}) < 4: bad.append("fewer than four different 3D scenes")
    for c in ch + pack.get("shorts", []):
        name = c.get("key") or c.get("slug")
        if not str(c.get("title_en", "")).strip() or URDU.search(c["title_en"]): bad.append(f"{name}: English title missing")
        if not c["lines"] or not c["shots"]: bad.append(f"{name}: empty")
        if not c.get("sources") or not set(c["sources"]) <= ids: bad.append(f"{name}: no source")
        for s in c["shots"]:
            if s["scene"] not in SCENE_NAMES: bad.append(f"{name}: unknown scene {s['scene']}")
        if len({x.get("en", "").strip().lower() for x in c["lines"]}) < len(c["lines"]): bad.append(f"{name}: the same line twice")
        for x in c["lines"]:
            if not spoken_urdu(x.get("ur", "")): bad.append(f"{name}: narration is not everyday Urdu: {x.get('ur')}")
            if not HINDI.search(x.get("hi", "")): bad.append(f"{name}: Hindi subtitle missing")
            if not LATIN.search(x.get("en", "")) or URDU.search(x["en"]): bad.append(f"{name}: English subtitle missing")
    return bad


def similarity(a: str, b: str) -> float:
    """Shared five-word phrases (0-1), robust to reordering."""
    grams = lambda t: {tuple(w[i:i + 5]) for w in [t.split()] for i in range(len(w) - 4)}
    x, y = grams(a), grams(b)
    return len(x & y) / max(1, min(len(x), len(y)))


def made_on(h: dict[str, Any]) -> datetime | None:
    m = re.search(r"-(\d{8})-", str(h.get("production_id", ""))); return datetime.strptime(m.group(1), "%Y%m%d") if m else None


def resting(h: dict[str, Any], now: datetime | None = None) -> bool:
    """Was this subject filmed too recently to return? A subject rests half a year, twice the owner's three months."""
    made = made_on(h); return made is None or (now or datetime.now()).replace(tzinfo=None) - made < timedelta(days=SUBJECT_REST_DAYS)


def same_subject(a: str, b: str) -> bool:
    x, y = normalize_title(a), normalize_title(b); return bool(x and y) and (x == y or f" {x} " in f" {y} " or f" {y} " in f" {x} ")


def articles(pack: dict[str, Any]) -> set[str]:
    """The encyclopedia pages a script is built on: another name for the same event still leads to the same page."""
    return {str(s.get("url", "")).split("#")[0].lower() for s in pack.get("sources", []) if "wikipedia.org/wiki/" in str(s.get("url", ""))}


def duplicate_reason(pack: dict[str, Any], others: list[dict[str, Any]], history: list[dict[str, Any]], now: datetime | None = None) -> str | None:
    """No film is ever made twice, and a subject rests for months before a different film about it."""
    t = normalize_title(pack["title_en"]); by_id = {o["id"]: o for o in others}; pages = articles(pack)
    for h in history:
        if h.get("status") in {"failed_qc", "superseded"} or h.get("pack_id") == pack["id"]: continue
        if SequenceMatcher(None, t, normalize_title(str(h.get("topic", "")))).ratio() > .85: return f"title already produced: {h.get('topic')}"
        recent = resting(h, now); series = pack.get("series_topic_id") and pack.get("series_topic_id") == h.get("series_topic_id")
        if recent and not series and same_subject(pack.get("subject", ""), str(h.get("subject", ""))): return f"subject used less than {SUBJECT_REST_DAYS} days ago: {h.get('subject')}"
        if recent and not series and h.get("pack_id") != pack.get("remake_of") and pages & articles(by_id.get(h.get("pack_id"), {})): return f"built on the same article as a film made less than {SUBJECT_REST_DAYS} days ago: {h.get('topic')}"
    mine = text_of(pack)
    for o in others:
        if o["id"] in (pack["id"], pack.get("remake_of")) or o.get("remake_of") == pack["id"]: continue      # the owner rejected the pictures, not the script
        if normalize_title(o["title_en"]) == t: return f"same title as {o['id']}"
        if similarity(mine, text_of(o)) > MAX_SIMILARITY: return f"script too similar to {o['id']}"
    return None


def load_all(folder: Path) -> list[dict[str, Any]]:
    return [json.loads(p.read_text(encoding="utf-8")) for p in sorted(folder.glob("*.json"))]
