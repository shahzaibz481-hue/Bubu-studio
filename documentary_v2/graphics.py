"""Text images and thumbnails in English or Urdu (Pillow with raqm shaping)."""
from __future__ import annotations

import hashlib
import json
import re
import subprocess
from pathlib import Path
from typing import Any

import numpy as np
from PIL import Image, ImageDraw, ImageEnhance, ImageFilter, ImageFont, features

ASSETS = Path(__file__).resolve().parent / "assets"
NASTALIQ, NASKH = ASSETS / "NotoNastaliqUrdu_700Bold.ttf", ASSETS / "NotoNaskhArabic_700Bold.ttf"
ENGLISH = ASSETS / "Poppins-Bold.ttf"
ARABIC = re.compile(r"[\u0600-\u06ff\u0750-\u077f\ufb50-\ufeff]")


def font(size: int, *, display: bool = False, text: str = "", face: str = "") -> ImageFont.FreeTypeFont:
    if not features.check("raqm"):
        raise RuntimeError("Pillow without raqm cannot shape Urdu text correctly.")
    if text and not ARABIC.search(text): return ImageFont.truetype(str(ASSETS / face if face else ENGLISH), round(size * .8), layout_engine=ImageFont.Layout.RAQM)   # Poppins is drawn larger than Noto Naskh
    return ImageFont.truetype(str(NASTALIQ if display else NASKH), size, layout_engine=ImageFont.Layout.RAQM)


def _dir(text: str) -> str:
    return "rtl" if ARABIC.search(text) else "ltr"


def label_image(text: str, color: tuple[int, int, int], cache: Path, size: int = 110, plate: bool = False) -> tuple[Path, int, int, int]:
    """Transparent label PNG with a soft dark outline, plus its size and line count."""
    lines = text.split("\n")
    out = cache / f"label_{hashlib.sha1(f'{text}{color}{size}{plate}'.encode()).hexdigest()[:14]}.png"
    f = font(size, text=text); probe = ImageDraw.Draw(Image.new("L", (8, 8)))
    boxes = [probe.textbbox((0, 0), ln, font=f, direction=_dir(ln)) for ln in lines]
    lh = int(size * 1.75); w = max(b[2] - b[0] for b in boxes) + size; h = lh * len(lines)
    if not out.exists():
        im = Image.new("RGBA", (w, h), (4, 9, 18, 170) if plate else (*[c // 8 for c in color], 0)); d = ImageDraw.Draw(im)
        for i, (ln, b) in enumerate(zip(lines, boxes)):
            d.text((w / 2, lh * (i + .5)), ln, font=f, fill=(*color, 255), anchor="mm", direction=_dir(ln), stroke_width=5, stroke_fill=(4, 9, 18, 235))
        im.save(out)
    return out, w, h, len(lines)


def wrap(text: str, f, width: int, d: ImageDraw.ImageDraw) -> list[str]:
    lines, cur = [], ""
    for word in text.split():
        trial = f"{cur} {word}".strip()
        if cur and d.textlength(trial, font=f, direction=_dir(trial)) > width:
            lines.append(cur); cur = word
        else:
            cur = trial
    return lines + ([cur] if cur else [])


def even(text: str, f, width: int, d: ImageDraw.ImageDraw) -> list[str]:
    """Like `wrap`, with lines of about the same length, so that a title never ends in one lonely word."""
    rows = wrap(text, f, width, d)
    if not rows: return rows
    for w in range(width - 40, width // 3, -40):
        closer = wrap(text, f, w, d)
        if len(closer) > len(rows) or max(d.textlength(r, font=f, direction=_dir(r)) for r in closer) > w: break
        rows = closer
    return rows


def best_moment(picture: Path, v: dict[str, Any], folder: Path, a: float, b: float, cover: bool = False) -> float:
    """The most striking 3D moment between two times: colour, contrast and detail are measured, not guessed. Maps and charts are not used.
    On a cover one big subject counts, so a built scene goes before a photograph, and a face before both: nearly all of the 20 strongest covers of small Hindi and Urdu channels show a person (31 Dec 2026)."""
    from documentary_v2.packs import DATA_SCENES, OWN_SCENES
    at, times, lead = 0.0, [], v["shots"][0]["scene"]      # the opening scene was chosen because it fits the subject best
    for s in v["shots"]:
        end = at + s["frames"] / v["fps"]; lo, hi = max(at, a), min(end, b)
        if s["scene"] not in DATA_SCENES and hi - lo > 1.2: times += [(lo + (hi - lo) * k, (1.35 if s["scene"] == lead else 1.0) * (.6 if cover and s["scene"] in OWN_SCENES else 1.6 if cover and (s.get("params") or {}).get("person", {}).get("how", "behind") != "behind" else 1.0)) for k in (.35, .65)]
        at = end
    best = (-1.0, a + (b - a) * .4); shot = folder / "try.png"
    for t, fit in times:
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{t:.2f}", "-i", str(picture), "-frames:v", "1", "-vf", "scale=320:-2", str(shot)], check=True); best = max(best, (fit * striking(Image.open(shot).convert("RGB")), t))
    shot.unlink(missing_ok=True); return best[1]


def person_side(v: dict[str, Any], t: float) -> str:
    """On which side of the picture somebody stands at this moment: left, right or, without anybody, nothing."""
    at = 0.0
    for s in v["shots"]:
        at += s["frames"] / v["fps"]
        if t < at: p = (s.get("params") or {}).get("person"); return "" if not p else "left" if p.get("left") else "right"
    return ""


def striking(im: Image.Image) -> float:
    """Colourful, neither dark nor washed out, with strong light and shade."""
    px = np.asarray(im, np.float32); r, g, b = px[..., 0], px[..., 1], px[..., 2]; rg, yb = r - g, (r + g) / 2 - b; light = px.mean(-1)
    colour = float(np.hypot(rg.std(), yb.std()) + .3 * np.hypot(rg.mean(), yb.mean())); return colour + float(light.std()) - .25 * abs(float(light.mean()) - 115)


SMALL_WORDS = {"the", "a", "an", "of", "to", "in", "on", "at", "for", "from", "with", "and", "its", "that", "is", "was", "there", "this", "under", "how", "why", "what", "just"}


def poster_words(title: str, below: str = "") -> str:
    """Two to five words that can be read on a phone in the size of a stamp. The whole title stands next to the picture anyway, so the picture does
    not repeat it. Words written for a title are in posters.json; otherwise a figure with its unit ("4 KM OF ICE") or a short title as it is.
    A title that would lose its sense when shortened stays whole."""
    p = Path("data/doc_v2/posters.json"); ready = json.loads(p.read_text(encoding="utf-8")) if p.exists() else {}; name = title.split(":")[0] if ":" in title else ""
    core = title.split(":")[-1].strip(" ?!."); words = core.split()
    while words and words[0].lower().strip("'") in SMALL_WORDS: words.pop(0)
    m = re.search(r"\$?\d[\d,.]*", core); rest = core[m.end():].split()[:3] if m else []
    while rest and rest[-1].lower() in SMALL_WORDS: rest.pop()
    short = ready.get(title) or (" ".join([m[0], *rest]) if m and rest and len(core[m.end():].split()) <= 3 else " ".join(words) if 1 < len(words) <= 5 else "")
    return f"{short.upper()}\n{below or name}".strip() if short else f"{title}\n{below}".strip()


def _rich(much: float) -> float:
    """How strongly a cover's colours are pushed. The film look keeps natural colours, so its covers get a third of it."""
    from . import filmic
    return 1 + (much - 1) * (.33 if filmic.on() else 1)


def make_thumbnail(frame: Path, title: str, out: Path, *, portrait: bool = False) -> Path:
    """Poster from a genuine rendered frame, a little closer and richer in colour, with a title that can be read on a phone."""
    W, H = (1080, 1920) if portrait else (1280, 720)
    im = Image.open(frame).convert("RGB"); k = max(W / im.width, H / im.height) * 1.12
    im = im.resize((round(im.width * k), round(im.height * k)), Image.LANCZOS); x, y = (im.width - W) // 2, (im.height - H) // 2
    im = ImageEnhance.Contrast(ImageEnhance.Color(im.crop((x, y, x + W, y + H))).enhance(_rich(1.45))).enhance(_rich(1.18))
    shade = Image.linear_gradient("L").resize((W, H)).point(lambda v: int(max(0, v - 70) * 1.25)); im.paste(Image.new("RGB", (W, H), (4, 8, 16)), mask=shade)
    d = ImageDraw.Draw(im); size = 150 if portrait else 140
    if "\n" in title: size = 210 if portrait else 200; title, _, small = title.partition("\n")
    else: small = ""
    while True:
        f = font(size, display=True, text=title); lines = wrap(title, f, int(W * .92), d)
        if (len(lines) <= (4 if portrait else 2) and max(d.textlength(x, font=f, direction=_dir(x)) for x in lines) <= W * .94) or size <= 44: break
        size -= 6
    lh = int(size * (2.05 if ARABIC.search(title) else 1.02)); y = H - lh * len(lines) - (260 if portrait else 34) - (110 if small else 0)
    for i, ln in enumerate(lines):
        d.text((W / 2, y + lh * (i + .5)), ln, font=f, fill=(255, 214, 120) if i == 0 else (255, 255, 255), anchor="mm", direction=_dir(ln), stroke_width=max(6, size // 13), stroke_fill=(5, 8, 14))
    if small:
        f = font(96, text=small); y += lh * len(lines) + 52; wide = d.textlength(small, font=f); d.rounded_rectangle((W / 2 - wide / 2 - 34, y - 56, W / 2 + wide / 2 + 34, y + 56), 26, fill=(214, 32, 32)); d.text((W / 2, y), small, font=f, fill=(255, 255, 255), anchor="mm")
    im.save(out, quality=90); return out


def cover_words(pack: dict[str, Any], title: str) -> tuple[list[str], str]:
    """Three short lines and the subject's name for the cover of a whole film. Written ones are in covers.json; every other script gets them from its title."""
    p = Path("data/doc_v2/covers.json"); ready = (json.loads(p.read_text(encoding="utf-8")) if p.exists() else {}).get(pack.get("id", ""))
    look = Path("data/doc_v2/new_look.json"); hindi = look.exists() and json.loads(look.read_text(encoding="utf-8")).get("cover_hindi") is True
    if ready: return list(ready["hi"] if hindi and ready.get("hi") else ready["lines"]), ready["tag"]
    said = re.sub(r"[^\u0900-\u097f\w\s?,]", " ", re.split(r"[:|!।]", pack.get("title_hi") or "")[0]).split()
    if hindi and 3 <= len(said) <= 7 and re.search(r"[\u0900-\u097f]", " ".join(said)): k = -(-len(said) // 3); rows = [" ".join(said[i:i + k]) for i in range(0, len(said), k)]; tag = str(pack.get("subject") or "").upper(); return rows[:-1] + ["*" + rows[-1]], tag if len(tag) <= 24 else ""
    head, _, small = poster_words(title).partition("\n"); words = head.split(":")[-1].split(); n = min(3, len(words)); lines: list[str] = []
    while words: k = -(-len(words) // n); lines.append(" ".join(words[:k]).upper()); words = words[k:]; n -= 1
    tag = (small or pack.get("subject") or title.split(":")[0]).upper(); lines[-1] = "*" + lines[-1]; return lines, tag if len(tag) <= 24 else ""


def cover_under(pack: dict[str, Any]) -> str:
    """The Roman Urdu of a cover in Hindi letters, so that viewers in Pakistan and in India both can read it (owner, 31 Dec 2026)."""
    p = Path("data/doc_v2/covers.json"); ready = (json.loads(p.read_text(encoding="utf-8")) if p.exists() else {}).get(pack.get("id", ""))
    if ready: return " ".join(x.strip("*") for x in ready["lines"]) if cover_words(pack, "")[0] != ready["lines"] else ""
    lines, _ = cover_words(pack, pack.get("title_en") or "x"); from documentary_v2 import roman
    return "" if not re.search(r"[\u0900-\u097f]", "".join(lines)) else roman.line(" ".join(lines).replace("*", "")).strip().upper()


def make_cover(frame: Path, lines: list[str], tag: str, out: Path, under: str = "", person: str = "") -> Path:
    """The cover of a whole film (approved by the owner on 29 Dec 2026): one subject, a few big words beside it, the last ones on yellow, the name on red.
    The words stand where the picture has less to show, and never under YouTube's own time stamp at the bottom right.
    `under` is the same sentence in other letters, small below the big words, for those who cannot read the first ones. `person`: the side on which somebody stands; the words keep to the other one (on Kodak's first cover they lay on the face)."""
    W, H = 1280, 720; im = Image.open(frame).convert("RGB"); k = max(W / im.width, H / im.height) * 1.06; im = im.resize((round(im.width * k), round(im.height * k)), Image.LANCZOS)
    x, y = (im.width - W) // 2, (im.height - H) // 2; im = im.crop((x, y, x + W, y + H)); px = np.asarray(im.convert("L").resize((64, 36)), np.float32); busy = np.abs(np.diff(px, axis=1)).mean(0)
    left = person == "right" if person else busy[:31].mean() <= busy[32:].mean() * 1.3; im = ImageEnhance.Contrast(ImageEnhance.Color(im).enhance(_rich(1.4))).enhance(_rich(1.2))
    shade = Image.linear_gradient("L").rotate(-90 if left else 90, expand=True).resize((W, H)).point(lambda v: int(max(0, v - 95) * 1.0)); im.paste(Image.new("RGB", (W, H), (5, 7, 14)), mask=shade)
    d = ImageDraw.Draw(im); wide = max(d.textlength(t.strip("*"), font=font(170, display=True, text=t)) for t in lines); size = int(min(150 if under else 178, 170 * 700 / wide)); f = font(size, display=True, text=lines[0]); step = int(size * (1.0 if under else 1.08))
    top = (H - step * len(lines) - (92 if tag else 0) - (84 if under else 0)) // 2 - (0 if left or under else 34)
    at = lambda w: 54 if left else W - 54 - w
    if tag: t = font(50, text=tag); w = d.textlength(tag, font=t) + 44; d.rounded_rectangle((at(w), top, at(w) + w, top + 72), 12, fill=(216, 28, 28)); d.text((at(w) + 22, top + 36), tag, font=t, fill="white", anchor="lm"); top += 92
    deep = any("\u0900" <= ch <= "\u097f" for ch in "".join(lines))          # Hindi letters reach further down
    for i, line in enumerate(lines):
        text = line.strip("*"); w = d.textlength(text, font=f); mid = top + step * (i + .5)
        if line.startswith("*"): d.rounded_rectangle((at(w + 40), mid - step * .47, at(w + 40) + w + 40, mid + step * (.58 if deep else .47)), 16, fill=(255, 205, 20)); d.text((at(w + 40) + 20, mid), text, font=f, fill=(12, 12, 16), anchor="lm")
        else: d.text((at(w), mid), text, font=f, fill="white", anchor="lm", stroke_width=10, stroke_fill=(6, 8, 14))
    if under:
        s = min(54, int(54 * 760 / d.textlength(under, font=font(54, text=under)))); t = font(s, text=under); d.text((at(d.textlength(under, font=t)), top + step * len(lines) + 48), under, font=t, fill="white", anchor="lm", stroke_width=7, stroke_fill=(6, 8, 14))
    im.save(out, quality=92); return out
