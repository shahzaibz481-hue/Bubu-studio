"""The sounds of what is done in a picture: an engine that runs down, a warning chime, a page that turns. Made by numbers, softly under the
narrator, and only where the picture shows the thing. The owner, 30 December 2026: surroundings light, and only when needed."""
from __future__ import annotations

from typing import Any

import numpy as np

from documentary_v2.sound_mix import SR, _band

LEVEL = {"bong": -19.0, "paper": -24.0, "engine": -24.0, "rundown": -18.0, "hit": -18.0}          # against the narrator, in dB


def _bong(rng: Any) -> np.ndarray:
    s = np.arange(int(1.6 * SR), dtype=np.float32) / SR; return sum(a * np.sin(2 * np.pi * 523 * m * s) * np.exp(-s * d) for m, a, d in ((1, 1, 3), (2.0, .45, 5), (2.99, .22, 8), (.5, .35, 3))) * np.minimum(1, s * 400)


def _paper(rng: Any, sec: float = .75) -> np.ndarray:
    n = int(sec * SR); return _band(n, 1400, 7500, rng) * (.25 + np.interp(np.arange(n), np.linspace(0, n, 26), rng.random(26) ** 2)) * np.sin(np.pi * np.linspace(0, 1, n)) ** .6


def _hit(rng: Any) -> np.ndarray:
    s = np.arange(int(2.2 * SR), dtype=np.float32) / SR; return np.sin(2 * np.pi * (38 * s + 6.0 * (1 - np.exp(-s * 9)))) * np.exp(-s * 2.2) * np.minimum(1, s * 300)


def _engine(rng: Any, sec: float, stops: float | None = None) -> np.ndarray:
    n = int(sec * SR); t = np.arange(n, dtype=np.float32) / SR; x = _band(n, 60, 900, rng); fade = np.clip(np.minimum(t, sec - t) / .25, 0, 1)
    if stops is None: return x * fade
    run = np.where(t < stops, 1, np.exp(-(t - stops) / .7)); hz = np.where(t < stops, 1, .12 + .88 * np.exp(-(t - stops) / .6)); ph = 2 * np.pi * np.cumsum(hz) / SR
    return (x * run + .11 * run ** 1.3 * (np.sin(ph * 1850) + .5 * np.sin(ph * 2770)) + .22 * _band(n, 120, 1500, rng)) * fade


def doings(shots: list[dict[str, Any]], fps: int) -> list[tuple[float, str, float, float | None]]:
    """(when, what, how long, when it stops) for every moment; a moment shown by two cameras sounds once."""
    out, at = [], 0
    for s in shots:
        a = at / fps; sec = s["frames"] / fps; at += s["frames"]; p = s.get("params") or {}; begin, whole = s.get("of") or (0, s["frames"]); T = whole / fps; first = not begin
        if s["scene"] == "above_clouds" and first: out.append((a, "rundown" if p.get("stop") else "engine", T, min(.8, T * .2) if p.get("stop") else None))
        if s["scene"] == "cockpit" and first:
            if p.get("alarm"): out += [(a + .05, "bong", 1.6, None), *([(a + 2.4, "bong", 1.6, None)] if T > 4.5 else [])]
            if p.get("black"): out.append((a + T * .6, "hit", 2.2, None))
        turn = T * .43
        if s["scene"] == "reading" and p.get("kind", "book") != "letter" and T > 2.4 and begin / fps <= turn < (begin + s["frames"]) / fps: out.append((a + turn - begin / fps, "paper", .75, None))
    return out


def track(seconds: float, shots: list[dict[str, Any]], fps: int) -> np.ndarray:
    """All of them as one stereo track; loudness 1 is the narrator's (see sound_mix.air)."""
    n = int(seconds * SR); out = np.zeros((n, 2), np.float32); rng = np.random.default_rng(5); make = {"bong": _bong, "paper": _paper, "hit": _hit}
    for a, what, sec, stops in doings(shots, fps):
        x = _engine(rng, sec, stops) if what in ("engine", "rundown") else make[what](rng); loud = np.sqrt((x[:SR] ** 2).mean()) + 1e-9; x = (x / loud * 10 ** (LEVEL[what] / 20)).astype(np.float32); k = int(a * SR); x = x[:max(0, n - k)]; out[k:k + len(x)] += x[:, None]
    return out
