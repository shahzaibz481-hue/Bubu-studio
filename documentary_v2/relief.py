"""Real heights around a place, from the free Terrain Tiles on AWS (SRTM, GMTED, ETOPO1 and others). No key needed."""
from __future__ import annotations

import io
import math
import time
import urllib.request
from pathlib import Path

URL = "https://s3.amazonaws.com/elevation-tiles-prod/terrarium/{z}/{x}/{y}.png"
CREDIT = "Terrain Tiles (Mapzen, SRTM, GMTED2010, ETOPO1)"


def _tile(z: int, x: int, y: int):
    import numpy as np
    from PIL import Image
    for attempt in range(4):
        try:
            with urllib.request.urlopen(URL.format(z=z, x=x % 2 ** z, y=y), timeout=30) as r: a = np.asarray(Image.open(io.BytesIO(r.read())).convert("RGB"), dtype=np.float32); return a[..., 0] * 256 + a[..., 1] + a[..., 2] / 256 - 32768
        except OSError:
            if attempt == 3: raise
            time.sleep(2 * (attempt + 1))


def fetch(lat: float, lon: float, km: float, out: Path, points: int = 420) -> Path:
    """Save a square of `km` kilometres around the place, north up, with the place in the middle."""
    import numpy as np
    if abs(lat) > 84: raise ValueError("no heights this close to a pole")
    across = 40075 * math.cos(math.radians(lat)); z = max(3, min(13, round(math.log2(across / km * points / 256)))); world = 256 * 2 ** z; cx, cy = (lon + 180) / 360 * world, (1 - math.asinh(math.tan(math.radians(lat))) / math.pi) / 2 * world; half = km / across * world / 2; top = max(0.0, cy - half); x0, x1, y0, y1 = (int(v // 256) for v in (cx - half - 2, cx + half + 2, top, min(world - 1, cy + half + 2)))
    if (x1 - x0 + 1) * (y1 - y0 + 1) > 42: raise ValueError("too large an area")
    big = np.concatenate([np.concatenate([_tile(z, x, y) for x in range(x0, x1 + 1)], 1) for y in range(y0, y1 + 1)], 0); ax = np.linspace(-half, half, points); xs = np.clip(cx + ax - x0 * 256, 0, big.shape[1] - 1.001); ys = np.clip(cy - ax - y0 * 256, 0, big.shape[0] - 1.001)
    i, j = xs.astype(int), ys.astype(int); u, v = (xs - i)[None, :], (ys - j)[:, None]; g = lambda a, b: big[np.ix_(j + a, i + b)]; h = g(0, 0) * (1 - u) * (1 - v) + g(0, 1) * u * (1 - v) + g(1, 0) * (1 - u) * v + g(1, 1) * u * v
    np.savez_compressed(out, z=h.astype(np.float32), km=km, x=0.0, y=0.0); return out
