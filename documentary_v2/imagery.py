"""Real pictures of a film's own subject, from Wikipedia and Wikimedia Commons, then from museums and NASA. Free, without a key and without AI.

Only pictures that may be used in a video that is posted: public domain, CC0 and CC BY (the maker is named on the picture and
in the description). Maps, flags, logos and drawings of data are left out: maps come only from `geography.py`, which keeps
Pakistan's official borders.
"""
from __future__ import annotations

import html
import io
import json
import re
import time
import urllib.parse
from pathlib import Path
from typing import Any

from documentary_v2 import research

SITES = {"wiki": "https://en.wikipedia.org/w/api.php?", "commons": "https://commons.wikimedia.org/w/api.php?"}
FREE = re.compile(r"^(public domain|pd\b|cc0|cc[- ]by[- ][\d.]+|cc[- ]by$|no restrictions|attribution$)", re.I)
NOT_A_PICTURE = re.compile(r"\b(maps?|mapa|karte|carte|locat(?:ion|or)|flags?|logos?|icons?|coats? of arms|seals?|emblem|symbol|diagram|chart|graph|plot|signature|autograph|stamps?|banknote|qr|screenshot|portal|wiki\w*|commons|question book|crystal|padlock|stub|sheet music|title page|book cover|spectrum|seismogram|timeline|schema\w*|cross[- ]section|text page|manuscript page|djvu|pdf|blank|topograph\w*|comparison|collage|montage|infographic|cutaway|bathymet\w*|territor\w*|border|kashmir|siachen|ladakh|jammu|srinagar|gilgit|aksai|census|enumeration district|sheet no|insolation|\d*curves?|evolution of|wallpapers?)\b", re.I)
OTHER_KIND = re.compile(r"\b(nudibranch\w*|enumeration district|census|species|genus|slugs?|beetles?|moths?|butterfl\w+|insects?|fungi|herbarium|holotype|inaturalist|asteroid belt|album|football\w*|cosplay|locomotives?|video game)\b", re.I)      # things that only share the name
NOT_FOR_US = re.compile(r"\b(nudes?|naked|nudity|erotic\w*|breasts?|corpses?|cadavers?|dead bod\w+|bodies|beheading|decapitat\w+|execution|hanged|hanging of|massacre|mutilat\w+|torture\w*|gore|swastika|nazi|hitler|muhammad|mohammed|prophets?|dancing girl|alcohol|beer|wine|goddess|gods?|deity|deities|lingam|linga|lajja|yoni|shiva)\b", re.I)
COMMON = set("about above after again against almost along already also although always among another around because been before began being below between both came century could down during each early even every first from great have here himself into itself just know known large last later like little long made make many more most much must near never next north nothing only other over part people place same several should since small some south still such than that their them then there these they thing this those three through time today under until upon very water were west what when where which while whole will with within without world would year years your east file image picture photo photograph view wikipedia commons called found left right seen shows showing people's".split())


SPARING = ((re.compile(r"\b(landsat|sentinel|copernicus|noaa|viirs|modis|dnb|satellites?|world ?wind|suomi|nasa|from space|esa\d*|himawari)\b", re.I), 4), (re.compile(r"\b(pumice|rock|specimen|mineral|sample|coins?|fragment|sherds?|ash|aske|bottle|jar|vial|plaque|memorial|grave\w*|newspaper|herald|gazette|tribune)\b", re.I), 2))      # kinds that look alike: only a few of each in a film


BUSY = [0]          # questions that got no answer since the last look: a low number of pictures then says nothing


def _ask(site: str, **q: Any) -> dict[str, Any]:
    """An answer of the site; when its search is busy (an "error" with status 200), the question is asked again."""
    for attempt in range(4):
        got = json.loads(research.fetch(SITES[site] + urllib.parse.urlencode({"format": "json", "formatversion": 2, "action": "query", **q})))
        if "error" not in got: return got
        if attempt < 3: time.sleep(20 * (attempt + 1))
    BUSY[0] += 1; print(f"[look] {site}: {got['error'].get('code')} {str(got['error'].get('info'))[:120]}"); raise OSError("no answer")


def plain(t: str) -> str:
    t = re.sub(r"(?is)<(style|script)\b.*?</\1>", " ", t or ""); return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", t))).strip()


def unwiki(t: str) -> str:
    t = re.sub(r"(?s)<ref\b[^>]*?/>|<ref\b.*?</ref>|\{\{.*?\}\}", " ", t); t = re.sub(r"\[\[(?:[^|\]]*\|)?([^\]]*)\]\]", r"\1", t); return re.sub(r"\s+", " ", re.sub(r"<[^>]+>|'{2,}|\[\w+:\S+ ?|\]", " ", t)).strip()


def stems(t: str) -> set[str]:
    return {w[:6] for w in re.findall(r"[a-z]{4,}", t.lower()) if w not in COMMON}


# Words that say what kind of story it is, not what it is about. "Unsolved mystery" once brought a telescope in Chile and the ground of Mars into the lists of two films.
GENRE = re.compile(r"\b(myster\w*|unsolved|true|crime|case|cases|history|historic\w*|story|stories|lost|ancient|secret|hidden|missing|vanished|money|disaster|survival|documentary|facts?|explained|world|biggest|greatest|famous|science|space|discovery|discoveries|adventure|exploration)\b", re.I)
GIVEN = stems("mary john james william george david robert thomas charles henry peter paul anna elizabeth sarah michael richard joseph")


KINDS = stems("lighthouse isles island islands ship ships expedition cave lake army company river mountain building temple mechanism bridge tower castle palace museum airport factory")


def key_of(subject: str) -> set[str]:
    """The words that make a picture one of this subject: "Mary" alone is not the Mary Celeste, and not every lighthouse is that of the Flannan Isles."""
    whole = stems(subject); return (whole - GIVEN - KINDS) or (whole - GIVEN) or whole


def belongs(q: str, said: set[str], key: set[str]) -> bool:
    """Does a picture found with one of the film's other search words belong to the film? A name or a year is enough; words for a kind of story need the subject itself."""
    if q.startswith("="): return stems(q) <= said          # chosen by hand for this film (`pictures_of` in its script)
    named = bool(re.search(r"\b[A-Z][a-z]{3,}|\b1\d{3}\b", q)) and not GENRE.search(q); return bool(stems(q)) and stems(q) <= said and (bool(key & said) or named and len(stems(q)) > 1)


WORSHIP = re.compile(r"\b(temple|church|cathedral|chapel|mosque|masjid|shrine|synagogue|gurdwara|monastery|abbey|pagoda)s?\b", re.I)


def out_of_place(title: str, story: str) -> bool:
    """A place of worship in a film that never speaks of one: a temple by the river came into the story of a hijacker because the river was named."""
    return bool(WORSHIP.search(re.sub(r"[_\-]", " ", title))) and not WORSHIP.search(story)


def named_after(subject: str, title: str) -> bool:
    """Something that only carries the name: an animal such as "Hypselodoris krakatoa", a painting of the "Google Art Project"."""
    if re.search(r"google", subject, re.I) and re.search(r"google (art project|earth|maps|street view)|art project", title, re.I): return True      # a painting scanned by Google says nothing about Google
    return any(w[:1].isupper() and re.search(rf"\b[A-Z][a-z]+ {re.escape(w.lower())}\b", title) for w in subject.split())


def coordinates(page: str) -> tuple[float, float] | None:
    try: c = _ask("wiki", prop="coordinates", titles=page, redirects=1)["query"]["pages"][0].get("coordinates") or []; return (c[0]["lat"], c[0]["lon"]) if c else None
    except (OSError, ValueError, KeyError, IndexError): return None


def in_article(text: str) -> dict[str, str]:
    """Every picture of an article in reading order, with what its caption says."""
    out: dict[str, str] = {}
    for m in re.finditer(r"(?i)(?:\[\[(?:file|image):|^\s*(?:file|image):|\|\s*(?:image\d?|photo|image_name|image_skyline)\s*=\s*(?:\[\[)?(?:file:|image:)?)([^|\]\n<{}]+\.(?:jpe?g|png|tiff?|gif))", text, re.M):
        rest = text[m.end():m.end() + 900]; said = ""
        if m.group(0).startswith("[["):
            depth, end = 1, len(rest)
            for x in re.finditer(r"\[\[|\]\]", rest):
                depth += 1 if x.group() == "[[" else -1
                if not depth: end = x.start(); break
            said = max(re.split(r"\|(?![^\[]*\]\])", rest[:end]), key=len, default="")
        elif "|" not in m.group(0): said = rest.split("\n")[0].lstrip("|")
        elif (c := re.search(r"\|\s*(?:image_)?(?:caption|alt)\d?\s*=\s*([^\n]+)", rest)): said = c.group(1)
        out.setdefault(m.group(1).strip().replace("_", " "), unwiki(said))
    return out


def linked(text: str, told: str) -> list[str]:
    """Pages the article links to that the narration talks about by name."""
    low = " " + re.sub(r"[^a-z0-9]+", " ", told.lower()) + " "; found: dict[str, int] = {}
    for page, shown in re.findall(r"\[\[([^|\]#:]+)(?:\|([^\]]*))?\]\]", text):
        for name in {page.split(" (")[0], shown}:
            key = re.sub(r"[^a-z0-9]+", " ", name.lower()).strip()
            if len(key) > 4 and key not in COMMON and (" " in key or name[:1].isupper()) and f" {key} " in low: found[page[:1].upper() + page[1:]] = max(found.get(page, 0), len(key))
    return sorted(found, key=lambda k: -found[k])[:40]


def usable(row: dict[str, Any]) -> dict[str, Any] | None:
    """What we need to know about one picture, or None when it may not or should not be used."""
    i = (row.get("imageinfo") or [{}])[0]; m = {k: plain(str(v.get("value", ""))) for k, v in (i.get("extmetadata") or {}).items()}; title = re.sub(r"^File:|\.\w+$", "", row.get("title", "")); w, h = i.get("width", 0), i.get("height", 0); about = f"{title} {m.get('ImageDescription', '')[:500]}"; licence = m.get("LicenseShortName", "")
    if i.get("mime") not in ("image/jpeg", "image/png", "image/tiff") or w <= 960 or h < 420 or "/960px-" not in str(i.get("thumburl")) or not .42 <= w / h <= 3.2: return None
    if not FREE.match(licence) or re.search(r"\b(sa|nc|nd)\b", licence, re.I): return None
    if NOT_A_PICTURE.search(re.sub(r"[_\-]", " ", title)) or NOT_A_PICTURE.search(m.get("ImageDescription", "")[:90]) or NOT_FOR_US.search(f"{about} {m.get('Categories', '')}"): return None
    if OTHER_KIND.search(f"{about} {m.get('Categories', '')}"): return None
    if re.search(r"\b(maps? of|maps\b|diagrams?\b|charts?\b|infographics?\b|collages?\b)", m.get("Categories", ""), re.I): return None
    size = max(s for s in SIZES if s < w); thumb = str(i.get("thumburl", "")).replace("/960px-", f"/{size}px-"); maker = re.sub(r"(?i)\b(unknown (author|artist|photographer)|see page|user:)\b.*", "", m.get("Artist", "")).strip(" ,;()"); maker = maker if len(maker) <= 48 else maker[:46].rsplit(" ", 1)[0]; short = "public domain" if re.match(r"(?i)public|pd|no restr", licence) else licence
    return {"title": title, "about": about, "url": thumb, "page": i.get("descriptionurl", ""), "w": w, "h": h, "kind": f"{title} {m.get('ImageDescription', '')} {m.get('Categories', '')}".replace("_", " "), "old": bool(re.search(r"\b(1[0-8]\d\d|19[0-4]\d)\b(?!.*\b20[0-2]\d\b)", f"{title} {m.get('DateTimeOriginal', '')}")), "credit": f"{maker + ', ' if maker else ''}{short}, Wikimedia Commons"}


SIZES = (960, 1280, 1920)      # the widths Wikimedia asks programs to use; originals are not for programs
INFO = {"prop": "imageinfo", "iiprop": "url|size|mime|extmetadata", "iiurlwidth": 960, "iiextmetadatafilter": "LicenseShortName|Artist|ImageDescription|Categories|DateTimeOriginal"}


def search(subject: str, pages: list[str], told: list[str], also: tuple[str, ...] = (), want: int = 60) -> list[dict[str, Any]]:
    """Candidates, the closest to the subject first. `told` is what each chapter says, `also` other words to search for."""
    found: dict[str, dict[str, Any]] = {}; notes: dict[str, str] = {}; rank: dict[str, float] = {}; whole = " ".join(told); key = key_of(subject)
    def take(rows: list[dict[str, Any]], base: float) -> None:
        for r in rows:
            if (p := usable(r)) and p["title"] not in found and not named_after(subject, p["title"]): p["about"] = f"{notes.get(p['title'], '')} {p['about']}"; p["rank"] = rank.get(p["title"], base); found[p["title"]] = p
    links: list[str] = []; names: list[str] = []
    for page in dict.fromkeys(pages):
        try: rows = _ask("wiki", prop="revisions", rvprop="content", rvslots="main", titles=page, redirects=1)["query"]["pages"]; text = rows[0]["revisions"][0]["slots"]["main"]["content"]
        except (OSError, ValueError, KeyError, IndexError): continue
        for n, (name, said) in enumerate(in_article(text).items()): k = re.sub(r"\.\w+$", "", name); notes[k] = said; rank[k] = 3.0 - .02 * n; names.append("File:" + name)
        links += linked(text, whole)
    for k in range(0, len(names := list(dict.fromkeys(names))), 50):
        try: take(_ask("wiki", titles="|".join(names[k:k + 50]), **INFO)["query"]["pages"], 3.0)
        except (OSError, ValueError, KeyError): pass
    try:       # the first picture of every page the narration names: the people, ships and places of the story
        lead = {f"File:{x['pageimage'].replace('_', ' ')}": x["title"] for x in _ask("wiki", prop="pageimages", piprop="name", pilimit=50, titles="|".join(list(dict.fromkeys(links))[:40]), redirects=1)["query"]["pages"] if x.get("pageimage")} if links else {}
        for f, t in lead.items(): k = re.sub(r"^File:|\.\w+$", "", f); notes.setdefault(k, t); rank.setdefault(k, 2.0)
        if lead: take(_ask("wiki", titles="|".join(list(lead)[:50]), **INFO)["query"]["pages"], 2.0)
    except (OSError, ValueError, KeyError): pass
    own = [subject, *(p.split(" (")[0] for p in pages)]; years = re.findall(r"\b1[0-9]\d\d\b", whole + " " + " ".join(pages)); own += [f"{subject} {max(set(years), key=years.count)}"] if years else []      # the year of the story brings pictures made at the time
    own += [f'deepcat:"{p}"' for p in pages[:2]]
    for q in dict.fromkeys([*own, *(a for a in also if a not in own)]):
        if sum(not SPARING[0][0].search(p["kind"]) for p in found.values()) >= want: break
        try: rows = _ask("commons", generator="search", gsrsearch=f"{q.lstrip('=')} filetype:bitmap", gsrnamespace=6, gsrlimit=50, **INFO)["query"]["pages"]
        except (OSError, ValueError, KeyError): continue
        take([r for r in sorted(rows, key=lambda r: r.get("index", 99)) if key & (said := stems(json.dumps(r.get("title", "")) + plain(str((r.get("imageinfo") or [{}])[0].get("extmetadata", {}).get("ImageDescription", {}).get("value", "")))[:300])) or (q not in own and belongs(q, said, key))], 1.5 if q in own else 1.2)
    value = lambda p: p["rank"] + .35 * min(4, len(stems(p["about"]) & stems(whole))) + .4 * (p["w"] >= p["h"]) + .8 * p["old"] - 1.2 * bool(SPARING[0][0].search(p["kind"]))
    return sorted(found.values(), key=value, reverse=True)[:want]


MUSEUMS = re.compile(r"^(met|rijksmuseum|clevelandmuseum|nypl|nasa|sciencemuseum|wellcome_images|brooklynmuseum|museumsvictoria|digitaltmuseum|europeana|statensmuseum|smithsonian\w*)$")
OPENVERSE = "https://api.openverse.org/v1/images/?"


def museum_picture(row: dict[str, Any]) -> dict[str, Any] | None:
    """The same rules as `usable`, for one picture of a museum or NASA."""
    title = plain(str(row.get("title") or "")); w, h = row.get("width") or 0, row.get("height") or 0; tags = " ".join(str(t.get("name", "")) for t in row.get("tags") or []); licence = str(row.get("license", "")).lower(); about = f"{title} {tags}"[:500]; source = str(row.get("source", ""))
    if licence not in ("cc0", "pdm", "by") or not MUSEUMS.match(source) or not title or w <= 960 or h < 420 or not .42 <= w / h <= 3.2: return None
    if NOT_A_PICTURE.search(re.sub(r"[_\-]", " ", title)) or NOT_FOR_US.search(about) or OTHER_KIND.search(about) or NOT_A_PICTURE.search(tags[:200]): return None
    maker = plain(str(row.get("creator") or "")); maker = "" if re.search(r"(?i)unknown|anonymous", maker) else maker[:46]; short = f"CC BY {row.get('license_version') or ''}".strip() if licence == "by" else "CC0" if licence == "cc0" else "public domain"
    return {"title": title, "about": about, "url": row.get("url", ""), "page": row.get("foreign_landing_url", ""), "w": w, "h": h, "kind": about, "old": bool(re.search(r"\b(1[0-8]\d\d|19[0-4]\d)\b", title)), "rank": 1.0, "credit": f"{maker + ', ' if maker else ''}{short}, {row.get('provider') or source}"}


def museums(subject: str, also: tuple[str, ...] = ()) -> list[dict[str, Any]]:
    """The second place to look when Wikipedia and Wikimedia have too little or do not answer: museums and NASA, found through Openverse (free, no key)."""
    found: dict[str, dict[str, Any]] = {}; key = key_of(subject)
    for q in dict.fromkeys([subject, *also]):
        try: rows = json.loads(research.fetch(OPENVERSE + urllib.parse.urlencode({"q": q.lstrip("="), "license": "cc0,pdm,by", "page_size": 20})))["results"]
        except (OSError, ValueError, KeyError) as exc: print(f"[look] museums: {type(exc).__name__}"); continue
        for r in rows:
            p = museum_picture(r)
            if p and p["title"] not in found and belongs(q, stems(p["about"]), key) and not named_after(subject, p["title"]): found[p["title"]] = p
        time.sleep(1)
    return list(found.values())


def candidates(subject: str, pages: list[str], told: list[str], also: tuple[str, ...] = ()) -> list[dict[str, Any]]:
    try: found = search(subject, pages, told, also)
    except (OSError, ValueError, KeyError) as exc: print(f"[look] Wikimedia: {exc}"); found = []
    if len(found) < PLENTY: names = {p["title"] for p in found}; found += [p for p in museums(subject, also) if p["title"] not in names]
    return found


PLENTY = 24            # candidates; about half of them survive the check for doubles


def dhash(im: Any, n: int = 16) -> int:
    """A fingerprint of a picture: nearly the same pictures have nearly the same bits."""
    import numpy as np
    a = np.asarray(im.convert("L").resize((n + 1, n)), dtype=np.int16); return int("".join("1" if x else "0" for x in (a[:, 1:] > a[:, :-1] + 1).ravel()), 2)


def alike(a: int, b: int) -> int: return bin(a ^ b).count("1")


def clean(raw: bytes, tones: tuple) -> Any:
    """Cut off a plain scan border, bring out the light, and give black-and-white pictures the colours of the film."""
    import numpy as np
    from PIL import Image, ImageOps
    Image.MAX_IMAGE_PIXELS = 200_000_000; im = ImageOps.exif_transpose(Image.open(io.BytesIO(raw))).convert("RGB"); im.thumbnail((2400, 2400)); g = np.asarray(im.convert("L"), dtype=np.float32); keep = []
    for ax in (1, 0):
        dev = g.std(axis=ax); n = len(dev); lo, hi = 0, n
        while lo < n * .12 and dev[lo] < 9: lo += 1
        while hi > n * .88 and dev[hi - 1] < 9: hi -= 1
        keep.append((lo + (3 if lo else 0), hi - (3 if hi < n else 0)))
    (y0, y1), (x0, x1) = keep; im = ImageOps.autocontrast(im.crop((x0, y0, x1, y1)), cutoff=(.6, .4), preserve_tone=True)
    hsv = np.asarray(im.resize((96, 96)).convert("HSV"), dtype=np.float32)
    if hsv[..., 1].mean() < 40 or (hsv[..., 0].std() < 12 and hsv[..., 1].mean() < 105): im = ImageOps.colorize(ImageOps.autocontrast(im.convert("L"), cutoff=.5), *tones)
    k = 1600 / max(im.size); return im if k <= 1 else im.resize((round(im.width * k), round(im.height * k)), Image.LANCZOS)


def detail(im: Any, share: float = .56) -> Any:
    """The part of a picture where most happens, for a second, closer look at it."""
    import numpy as np
    g = np.asarray(im.convert("L").resize((64, 64)), dtype=np.float32); e = np.abs(np.diff(g, axis=0))[:, :-1] + np.abs(np.diff(g, axis=1))[:-1]; n = round(63 * share); c = np.pad(e.cumsum(0).cumsum(1), ((1, 0), (1, 0))); s = c[n:, n:] - c[:-n, n:] - c[n:, :-n] + c[:-n, :-n]; j, i = np.unravel_index(int(s.argmax()), s.shape); W, H = im.size
    out = im.crop((round(i / 63 * W), round(j / 63 * H), round((i + n) / 63 * W), round((j + n) / 63 * H))); k = 1600 / max(out.size); return out.resize((round(out.width * k), round(out.height * k))) if k > 1 else out


def collect(subject: str, pages: list[str], told: list[str], folder: Path, tones: tuple, used: set[str], also: tuple[str, ...] = (), want: int = 34) -> list[dict[str, Any]]:
    """Download the best pictures into `folder`. Pictures of earlier films and near doubles are left out."""
    from documentary_v2.graphics import striking
    folder.mkdir(parents=True, exist_ok=True); out: list[dict[str, Any]] = []; marks: list[int] = []; kinds = [0] * len(SPARING)
    for p in candidates(subject, pages, told, also):
        if len(out) >= want: break
        kind = next((k for k, (rx, _) in enumerate(SPARING) if rx.search(re.sub(r"[_\-]", " ", p["title"] if k else p["kind"]))), None)
        if out_of_place(p["title"], " ".join([subject, *told, *also])): continue
        if p["title"] in used or kind is not None and kinds[kind] >= SPARING[kind][1]: continue
        try: im = clean(research.fetch_bytes(p["url"]), tones)
        except (OSError, ValueError, SyntaxError) as exc: print(f"[look] left out {p['title'][:60]}: {type(exc).__name__}"); continue
        h = dhash(im)
        if any(alike(h, m) < 46 for m in marks) or not .4 <= im.width / im.height <= 3.4: continue
        name = f"p{len(out) + 1:02d}"; im.save(folder / f"{name}.jpg", quality=90); big = p["w"] > 1920 and p["h"] >= 1000 and kind != 1; marks.append(h)
        if kind is not None: kinds[kind] += 1
        if big: detail(im).save(folder / f"{name}d.jpg", quality=90)
        out.append({"file": f"{name}.jpg", "detail": f"{name}d.jpg" if big else "", "ratio": round(im.width / im.height, 3), "strike": 0.0 if kind is not None else round(striking(im.resize((320, 200))), 1), "words": sorted(stems(p["about"])), "thing": kind == 1, **{k: p[k] for k in ("title", "credit", "page")}})
    return out
