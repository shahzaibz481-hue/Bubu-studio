"""Channel art: docs/brand/banner.png (2560x1440, YouTube safe area in the middle) and docs/brand/logo.png (800x800)."""
import math
import sys

import cairo
from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, "studio"); sys.path.insert(0, ".")
import draw, draw_cast  # noqa: E402
from bot import cast  # noqa: E402

FONT = "fonts/ArchivoBlack-Regular.ttf"
ST = dict(lift=0, squash=(1, 1), tilt=0, step=0, arm_l=1.1, arm_r=1.1, facing=1, blink=0, look=(0, 0), mouth=0.5, antenna=0.3)


def friend(ctx, f, x, g, s, mood="laugh", facing=1):
    st = dict(ST, mood=mood, facing=facing)
    lk = f["look"]
    if lk.get("classic"):
        draw.CHAR_DRAW[lk["classic"]](ctx, x, g, s, st)
    else:
        draw_cast.draw_buddy(ctx, x, g, s, st, lk)


def sky(ctx, W, H):
    g = cairo.LinearGradient(0, 0, 0, H); g.add_color_stop_rgb(0, .55, .80, 1); g.add_color_stop_rgb(1, .86, .94, 1)
    ctx.set_source(g); ctx.paint()
    for cx, cy, r in ((0.18, 0.2, 0.05), (0.8, 0.16, 0.06), (0.55, 0.12, 0.04)):
        ctx.set_source_rgba(1, 1, 1, .95)
        for dx, dr in ((-1, .8), (0, 1.1), (1, .85)):
            ctx.arc(W * cx + dx * W * r * .9, H * cy, W * r * dr * .7, 0, 2 * math.pi); ctx.fill()


def hills(ctx, W, H, top):
    for k, (c, a) in enumerate((("#8BD96B", 0.0), ("#6CC655", 1.3))):
        y0 = H * (top + 0.05 * k)
        ctx.move_to(0, H)
        for i in range(0, W + 20, 20):
            ctx.line_to(i, y0 + math.sin(i / W * 6 + a) * H * 0.03)
        ctx.line_to(W, H); ctx.close_path(); ctx.set_source_rgba(*draw.hexc(c)); ctx.fill()


def text(path, items):
    im = Image.open(path).convert("RGB"); d = ImageDraw.Draw(im)
    for (x, y), t, size, fill in items:
        f = ImageFont.truetype(FONT, size)
        w = d.textlength(t, font=f)
        d.text((x - w / 2, y), t, font=f, fill=fill, stroke_width=max(4, size // 10), stroke_fill="white")
    im.save(path)


def banner(path="docs/brand/banner.png"):
    W, H = 2560, 1440
    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H); ctx = cairo.Context(surf)
    sky(ctx, W, H); hills(ctx, W, H, 0.62)
    row = [cast.BY_KEY[k] for k in ("pinku", "bholu", "dudi", "cheeku", "damdam", "dino", "moti", "chuchu")]
    for i, f in enumerate(row):  # inside the safe area (1546 x 423 in the middle)
        x = 507 + 90 + i * 195
        friend(ctx, f, x, 1000, 150, "laugh" if i % 2 else "happy", 1 if i < 4 else -1)
    surf.write_to_png(path)
    text(path, [((1280, 535), "BUBU TOONS", 150, "#7A3FD1"),
                ((1280, 1030), "New Urdu & Hindi cartoons every day  •  7 PM", 46, "#E0457B")])


def logo(path="docs/brand/logo.png"):
    W = 800
    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, W); ctx = cairo.Context(surf)
    g = cairo.RadialGradient(W / 2, W / 2, 50, W / 2, W / 2, W / 1.4)
    g.add_color_stop_rgb(0, 1, .95, .6); g.add_color_stop_rgb(1, .55, .80, 1)
    ctx.set_source(g); ctx.paint()
    friend(ctx, cast.BY_KEY["dudi"], 300, 610, 300, "laugh")
    friend(ctx, cast.BY_KEY["damdam"], 510, 620, 290, "happy", -1)
    surf.write_to_png(path)
    text(path, [((400, 75), "BUBU", 100, "#7A3FD1"), ((400, 615), "TOONS", 92, "#E0457B")])


if __name__ == "__main__":
    banner(); logo(); print("ok")
