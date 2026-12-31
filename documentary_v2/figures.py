"""Moving numbers and small charts over the finished picture, at the moment the narrator says them.

Everything shown is read from the film's own checked English lines: nothing is looked up, guessed or rounded. A number counts
up, a share fills a bar, two figures of the same kind stand side by side, and a year walks along the film's own time line.
They are drawn by the subtitle filter, so no 3D is rendered again and no model is needed.
"""
from __future__ import annotations

import re
from typing import Any

SMALL = {w: i for i, w in enumerate("zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen".split())}
SMALL.update({w: 20 + 10 * i for i, w in enumerate("twenty thirty forty fifty sixty seventy eighty ninety".split())})
BIG = {"thousand": 10 ** 3, "million": 10 ** 6, "billion": 10 ** 9, "trillion": 10 ** 12}
WORD = "|".join(sorted([*SMALL, "hundred", *BIG], key=len, reverse=True))
SPELLED = rf"(?:(?:{WORD})(?:(?:[ -]| and )(?:{WORD}))*|(?:a|an) (?:hundred|thousand|million|billion)(?: (?:thousand|million|billion))?)"
FIGURE = re.compile(rf"(?:\b|(?=[$€£]))(?P<how>more than|less than|up to|as much as|almost|nearly|about|around|roughly|over|at least)?\s*(?P<minus>minus )?(?P<money>[$€£])?(?P<n>\d[\d,]*(?:\.\d+)?|{SPELLED})(?P<s>s\b)?(?:[ -](?P<big>hundred|thousand|million|billion|trillion)\b)?\s*(?P<rest>%|[^.?!;:]*)", re.I)
UNITS = [(r"kilomet(?:re|er)s? (?:per|an) hour|km/h", " KM/H", "speed"), (r"kilomet(?:re|er)s?|km\b", " KM", "length"), (r"met(?:re|er)s?\b", " M", "length"), (r"miles?\b", " MILES", "miles"), (r"degrees?(?! of)(?: celsius)?", "°C", "heat"), (r"%|percent|per cent", "%", "share"),
         (r"kilograms?|kg\b", " KG", "weight"), (r"tonn?es?\b", " TONNES", "weight t"), (r"dollars?", " DOLLARS", "money"), (r"light[- ]years?\b", " LIGHT YEARS", "light"), (r"years?\b", " YEARS", "years"), (r"days?\b", " DAYS", "days"), (r"hours?\b", " HOURS", "hours"), (r"minutes?\b", " MINUTES", "minutes")]
SHAPE = r"(long|deep|high|tall|wide|thick|away|old|ago|below|down)"
NOT_A_THING = {"others", "times", "ones", "is", "was", "its", "this", "has", "as", "us", "hours", "parts", "s", "thus", "perhaps", "always", "yes"}
BEFORE_YEAR = re.compile(r"(^|\b(in|since|by|until|till|from|of|to|and|after|before|during|early|late|around|" + r"january|february|march|april|may|june|july|august|september|october|november|december)|,)\s*$", re.I)
MONTH = r"(january|february|march|april|may|june|july|august|september|october|november|december)\b"
COLOURS = ("&H00D6FF&", "&HF5D13B&", "&H7A7AFF&", "&H9BE34F&", "&HFF8CC8&", "&H4DA3FF&")          # yellow, cyan, coral, green, violet, orange (libass writes blue first)
WHITE, GLASS = "&HFFFFFF&", "&H2A1608&"


def value_of(text: str) -> float:
    """"two hundred and fifty" -> 250, "1,995.5" -> 1995.5."""
    if m := re.match(r"\d[\d,]*(?:\.\d+)?", text): return float(m[0].replace(",", ""))
    total = part = 0
    for w in re.findall(r"[a-z]+", text.lower()):
        if w in ("a", "an"): part = 1
        elif w in SMALL: part += SMALL[w]
        elif w == "hundred": part = max(1, part) * 100
        elif w in BIG: total += max(1, part) * BIG[w]; part = 0
    return float(total + part)


def plain(text: str) -> str:
    """Halves written as figures: "four and a half thousand" -> "4,500", "half a million" -> "500,000"."""
    def half(m: re.Match) -> str:
        n = value_of(m[1]) + .5; size = (m[2] or "").lower(); return f"{n:g} {size}" if size in ("million", "billion", "trillion") else f"{n * BIG.get(size, 100 if size else 1):,.10g}"
    text = re.sub(rf"\b(\d+|(?:{WORD})(?:-(?:{WORD}))?) and a half(?: (hundred|thousand|million|billion|trillion)\b)?", half, text, flags=re.I)
    return re.sub(r"\bhalf an? (thousand|million|billion)\b", lambda m: {"thousand": "500", "million": "500,000", "billion": "500 million"}[m[1].lower()], text, flags=re.I)


# "several hundred", "nine or ten", "a quarter of a million": not one certain figure, so nothing is shown
UNSURE = re.compile(rf"(\b(several|few|many|some|every|per|quarters?|thirds?|half|halves|dozens?|tens|hundreds|thousands)( of)?|(\d|\b({WORD}))\s*(or|to|and|-|–)|\bbetween)\s*$", re.I)


def read(sentence: str) -> list[dict[str, Any]]:
    """The figures of one sentence that are worth showing, each with the words that belong to it."""
    sentence = plain(sentence); out, at = [], 0
    while m := FIGURE.search(sentence, at):
        at = m.end("big") if m["big"] else m.end("s") if m["s"] else m.end("n"); rest, n = m["rest"], value_of(m["n"])
        if sentence[m.start("n") - 1:m.start("n")] in ("-", "/", ".") and m.start("n") or UNSURE.search(sentence[:m.start("n")].removesuffix("$")): continue          # part of a name, such as F-35, or no certain figure
        if re.fullmatch(r"1[0-9]\d\d|20\d\d", m["n"]) and not (m["money"] or m["big"] or m["minus"]) and (m["s"] or not (u := _unit(rest)) or (u[1] == u[0].strip().lower() and BEFORE_YEAR.search(sentence[:m.start("n")]))): out.append({"kind": "year", "value": n, "text": m["n"] + (m["s"] or "") + (f" {era[1].upper()}" if (era := re.match(r"(bce|bc|ce|ad)\b", rest, re.I)) else ""), "at": m.start("n")}); continue
        if m["s"] or re.match(MONTH, rest, re.I) or re.search(MONTH + r"\s*$", sentence[:m.start("n")], re.I): continue
        big = (m["big"] or "").lower(); unit = _unit(rest); scale = BIG.get(big, 100 if big == "hundred" else 1); spelled = not m["n"][0].isdigit()
        if spelled and n >= 10 ** 6:          # "fifteen million" stays readable as 15 MILLION
            size = next(k for k in ("trillion", "billion", "million") if n >= BIG[k]); n, scale, big = n / BIG[size], BIG[size], size
        elif big in ("hundred", "thousand"): n, scale, big = n * scale, 1, ""
        if unit and unit[1] == "heat":          # degrees are also angles and places on the globe
            if re.match(r"degrees? fahrenheit", rest, re.I): unit = ("°F", "fahrenheit")
            elif not (m["minus"] or re.search(r"celsius|temperature|cold|hot\b|heat|freez|frozen|warm|boil|melt|burn", sentence, re.I)): unit = ("°", "angle")
        if m["money"]: unit = ("", "money")
        if not unit or (n * scale < 10 and unit[1] not in ("length", "speed", "heat", "weight", "weight t", "money", "miles", "years", "light")) or n * scale < 2: continue
        end = f" {big.upper()}" if big else ""; tail = unit[0]
        out.append({"kind": unit[1], "value": -n if m["minus"] else n, "scale": scale, "places": len(m["n"].partition(".")[2]) if not spelled else 0, "before": m["money"] or "", "after": end + tail, "how": (m["how"] or "").upper(), "at": m.start("n")})
    return out


def _unit(rest: str) -> tuple[str, str] | None:
    for pattern, shown, kind in UNITS:
        if u := re.match(rf"(?:{pattern})(?:\s+{SHAPE}\b)?", rest, re.I): return shown + (f" {u[1].upper()}" if u.lastindex and u[1] else ""), kind
    words = re.findall(r"[A-Za-z']+|[^A-Za-z' ]", rest)[:3]          # any other thing that is counted: "two hundred such lakes"
    for w in words:
        if not w.isalpha() or w.lower() in ("of", "in", "and", "the", "to", "for", "at", "on", "from", "with", "by", "or", "a"): return None
        if (len(w) > 3 and w.endswith("s") and w.lower() not in NOT_A_THING) or w.lower() in ("people", "men", "women", "children"): return f" {w.upper()}", w.lower()
    return None


def moments(plan: dict[str, Any]) -> list[dict[str, Any]]:
    """What is shown when: one group of figures at a time, from the subtitle that names the figure until the sentence is over."""
    out: list[dict[str, Any]] = []
    for x in plan["lines"]:
        cues = [c for c in plan["cues"] if x["start"] - .05 <= c["start"] < x["end"]]; said = " ".join(c["text"] for c in cues)
        for f in read(said):
            at, seen = x["start"], 0
            for c in cues:
                if f["at"] < seen + len(c["text"]) + 1: at = c["start"] + (c["end"] - c["start"]) * max(0, f["at"] - seen) / max(1, len(c["text"])) * .8; break
                seen += len(c["text"]) + 1
            out.append({**f, "start": max(.15, at - .1), "end": max(at + 2.6, min(x["end"] + .5, at + 4.2))})
    shown: list[dict[str, Any]] = []
    for f in sorted(out, key=lambda f: f["start"]):
        last = shown[-1] if shown else None
        if last and last["kind"] == f["kind"] != "year" and f["start"] - last["start"] < 6.5 and not last.get("other") and last["value"] * last["scale"] != f["value"] * f["scale"] and last["value"] * f["value"] > 0: last["other"] = f; last["end"] = f["end"]; continue
        if last and f["start"] < last["end"] + .1:
            if f["start"] - last["start"] < 1.5: continue          # too much at once: the first one stays
            last["end"] = f["start"] - .1
        shown.append(f)
    long = plan["duration"] - (3.0 if plan["mode"] != "main" else 1.5)
    return [{**f, "end": min(f["end"], long)} for f in shown if min(f["end"], long) - f["start"] > 1.2]


def shown(f: dict[str, Any], part: float = 1.0) -> str:
    n = f["value"] * part if part < 1 else f["value"]; return f"{'−' if f['value'] < 0 else ''}{f['before']}{abs(n):,.{f['places']}f}{f['after']}"


def _clock(x: float) -> str: x = max(0, x); return f"{int(x // 3600)}:{int(x // 60 % 60):02d}:{x % 60:05.2f}"


def _box(w: float, h: float, r: float = 0) -> str:
    """A bar as an ASS drawing, with round ends when `r` is given."""
    w, h, r = round(w), round(h), round(min(r, w / 2, h / 2)); k = round(r * .45)
    if not r: return f"m 0 0 l {w} 0 l {w} {h} l 0 {h}"
    return f"m {r} 0 l {w - r} 0 b {w - k} 0 {w} {k} {w} {r} l {w} {h - r} b {w} {h - k} {w - k} {h} {w - r} {h} l {r} {h} b {k} {h} 0 {h - k} 0 {h - r} l 0 {r} b 0 {k} {k} 0 {r} 0"


def charts(shots: list[dict[str, Any]], fps: float, first: int = 0, last: int | None = None) -> list[tuple[float, float]]:
    """When the 3D film itself shows a chart, a map or a place name: nothing is written over those."""
    out, at = [], 0
    for s in shots:
        a, b = at, at + s["frames"]; at = b
        if (s["scene"] in ("bars", "timeline", "map3d") or (s.get("params") or {}).get("label") or s["scene"] == "globe" and (s.get("params") or {}).get("markers")) and b > first and (last is None or a < last): out.append(((a - first) / fps, (b - first) / fps))
    return out


def lit(row: str) -> str:
    """A subtitle row with its numbers in yellow."""
    return re.sub(rf"\d[\d,]*(?:\.\d+)?s?%?|\b{SPELLED}\b", lambda m: rf"{{\c{COLOURS[0]}}}{m[0]}{{\c{WHITE}}}" if value_of(m[0]) >= 2 else m[0], row, flags=re.I)


def events(plan: dict[str, Any]) -> list[str]:
    """ASS lines for every figure."""
    W, H, mode = plan["width"], plan["height"], plan["mode"]; wide = W > H; k = 1.0 if wide else .86; out: list[str] = []
    cx, top = (W * .25, H * .34) if wide else (W / 2, 690 if mode == "clip" else 600); avoid = plan["charts"] if "charts" in plan else charts(plan.get("shots", []), plan["fps"]); found = [f for f in moments(plan) if not any(a < f["end"] and f["start"] < b for a, b in avoid)]
    years = list(dict.fromkeys(f["text"] for f in moments(plan) if f["kind"] == "year")); line = sorted(years, key=lambda y: int(y[:4]) * (-1 if " BC" in y else 1))
    put = lambda layer, a, b, tags, text: out.append(f"Dialogue: {layer},{_clock(a)},{_clock(b)},Fig,,0,0,0,,{{{tags}}}{text}") if b - a > .02 else None
    def drawing(layer: int, a: float, b: float, x: float, y: float, w: float, h: float, colour: str, alpha: str = "&H00&", r: float = 0, more: str = "") -> None:
        put(layer, a, b, rf"\an7\pos({x:.0f},{y:.0f})\p1\bord0\shad0\1c{colour}\1a{alpha}{more}", _box(w, h, r))
    def count(f: dict[str, Any], a: float, b: float, x: float, y: float, size: float, colour: str, an: int = 5) -> None:
        steps, t = 16, .8; still = abs(f["value"]) < 5 and not f["places"]
        for i in range(0 if still else steps):
            p = 1 - (1 - (i + 1) / (steps + 1)) ** 3; put(12, a + t * i / steps, a + t * (i + 1) / steps, rf"\an{an}\pos({x:.0f},{y:.0f})\fs{size:.0f}\1c{colour}", shown(f, p))
        put(12, a + (0 if still else t), b, rf"\an{an}\pos({x:.0f},{y:.0f})\fs{size:.0f}\1c{colour}\fscx118\fscy118\t(0,180,\fscx100\fscy100)\fad(0,220)", shown(f))
    for i, f in enumerate(found):
        a, b, colour = f["start"], f["end"], COLOURS[i % len(COLOURS)]; fade = r"\fad(120,220)"
        if f["kind"] == "year":
            put(12, a, b, rf"\an5\move({cx:.0f},{top + 60 * k:.0f},{cx:.0f},{top:.0f},0,260)\fs{180 * k:.0f}\1c{colour}{fade}", f["text"])
            if len(line) > 2:          # the film's own years, evenly spaced, with the present one lit
                w = min(W * .36 if wide else W * .7, 210 * len(line)); y = top + 112 * k; x0 = cx - w / 2; gap = w / (len(line) - 1); at = line.index(f["text"]); drawing(10, a, b, x0, y, w, 6, WHITE, "&H80&", 3, fade)
                if at: drawing(11, a, b, x0, y, gap * at, 6, colour, more=rf"\fscx0\t(100,700,\fscx100){fade}", r=3)
                for j, _ in enumerate(line): s = 26 if j == at else 16; drawing(12, a, b, x0 + gap * j - s / 2, y + 3 - s / 2, s, s, colour if j <= at else WHITE, r=s / 2, more=fade)
            continue
        if o := f.get("other"):          # two of a kind: two bars in their true proportion
            full = W * .36 if wide else W * .62; most = max(abs(f["value"] * f["scale"]), abs(o["value"] * o["scale"])); x = cx - (full + 40) / 2; h = 58 * k
            put(9, a, b, rf"\an7\pos({x - 45:.0f},{top - 75 * k:.0f})\p1\bord0\shad0\1c{GLASS}\1a&H48&{fade}", _box(full + 130, 330 * k, 34))
            for j, (z, c, s) in enumerate(((f, colour, a), (o, COLOURS[(i + 1) % len(COLOURS)], max(a + .3, o["start"])))):
                y = top - 52 * k + j * 150 * k; long = max(h, full * abs(z["value"] * z["scale"]) / most); count(z, s, b, x, y, 76 * k, c, 7); drawing(11, s, b, x, y + 84 * k, long, h * .62, c, r=h * .31, more=rf"\fscx0\t(0,800,.5,\fscx100){fade}")
            continue
        size = 185 * k * min(1, (9 if wide else 11) / max(1, len(shown(f)))); count(f, a, b, cx, top, size, colour)
        if f["how"]: put(12, a, b, rf"\an5\pos({cx:.0f},{top - size * .72:.0f})\fs{46 * k:.0f}\1c{WHITE}{fade}", f["how"])
        w = W * .26 if wide else W * .5; y = top + size * .58
        if f["kind"] == "share" and 0 < f["value"] <= 100: drawing(10, a, b, cx - w / 2, y, w, 30 * k, WHITE, "&HA0&", 15 * k, fade); drawing(11, a, b, cx - w / 2, y, max(30 * k, w * f["value"] / 100), 30 * k, colour, r=15 * k, more=rf"\fscx0\t(0,800,.5,\fscx100){fade}")
        elif f["kind"] == "heat":          # a thermometer: blue below zero, orange above, and a marker that walks from zero to the figure
            v = f["value"] * f["scale"]; high = next(n for n in (100, 500, 1000, 2000, 5000, 10000, 20000, 10 ** 5, 10 ** 6, 10 ** 8, 10 ** 10) if abs(v) <= n); cold = v < 0; zero = cx if cold else cx - w / 2; x = zero + (w / 2 if cold else w) * v / high; h = 26 * k
            if cold: drawing(10, a, b, cx - w / 2, y, w / 2, h, COLOURS[1], more=fade)
            drawing(10, a, b, zero, y, w / 2 if cold else w, h, COLOURS[5], more=fade); s = 46 * k
            put(12, a, b, rf"\an7\move({zero - s / 2:.0f},{y + h / 2 - s / 2:.0f},{x - s / 2:.0f},{y + h / 2 - s / 2:.0f},0,800)\p1\bord5\shad0\1c{WHITE}{fade}", _box(s, s, s / 2))
            for label, at in ((f"−{high:,}°", cx - w / 2), ("0°", zero), (f"{high:,}°", cx + w / 2)):
                if cold or at != zero or label == "0°": put(12, a, b, rf"\an8\pos({at:.0f},{y + h + 16 * k:.0f})\fs{38 * k:.0f}\bord4\1c{WHITE}{fade}", label)
        else:          # the line is the edge of a mirror: the finished number stands in it upside down
            put(9, a + .8, b, rf"\an5\pos({cx:.0f},{2 * y + 10 * k - top:.0f})\frx180\fs{size:.0f}\1c{colour}\1a&H98&\3a&HD0&\4a&HFF&\blur4{fade}", shown(f))
            drawing(11, a, b, cx - w / 2, y, w, 10 * k, colour, r=5 * k, more=rf"\fscx0\t(0,700,.5,\fscx100){fade}")
    return out


STYLE = "Style: Fig,Poppins,120,&H00FFFFFF,&H00FFFFFF,&H00160C06,&H78000000,-1,0,0,0,100,100,0,0,1,7,11,5,20,20,20,1"
