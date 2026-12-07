"""Living objects: a cute face (blinking eyes, smile) on balls, fruit, clouds, gifts ... plus two new
cartoon objects, a tree and a cup, that sway and smile. Used by draw.draw_prop and the backgrounds."""
import math

import cairo

from draw import TAU, ellipse, fill_stroke, hexc, rounded_rect

EYE = (0.12, 0.10, 0.18, 1)
# kind -> (dx, dy, size) of the face, in prop size units from the prop's anchor (bottom-centre on the ground, centre in the air)
ANCHOR = {
    "ball": (0, -0.5, 0.42), "apple": (0, -0.38, 0.4), "balloon": (0, -0.45, 0.32), "cloud": (0, -0.02, 0.38),
    "gift": (0, -0.32, 0.34), "cake": (0, -0.3, 0.32), "orange_fruit": (0, -0.42, 0.38), "watermelon": (0, -0.72, 0.28),
    "carrot": (0, -0.62, 0.2), "bubble": (0, 0, 0.3), "ice_cream": (0, -0.35, 0.22), "juice": (0, -0.38, 0.24),
    "snowman": (0, -0.8, 0.22), "heart": (0, 0.02, 0.3), "toybox": (0, -0.3, 0.34), "soap": (0, -0.12, 0.2),
}


def face(ctx, x, y, s, t, seed=0.0, mood="happy"):
    """A face of size s centred at (x, y)."""
    ph = (t * 0.9 + seed) % 3.1
    blink = 1 - abs(math.sin(ph / 0.14 * math.pi)) if ph < 0.14 else 0.0
    look = math.sin(t * 0.7 + seed) * 0.25
    for side in (-1, 1):
        ex, ey = x + side * s * 0.28, y - s * 0.08
        if mood == "laugh" or blink > 0.8:
            ctx.set_source_rgba(*EYE); ctx.set_line_width(s * 0.06); ctx.set_line_cap(cairo.LINE_CAP_ROUND)
            ctx.arc(ex, ey + s * 0.04, s * 0.1, 1.15 * math.pi, 1.85 * math.pi); ctx.stroke()
            continue
        ry = s * 0.17 * (1 - blink)
        ellipse(ctx, ex, ey, s * 0.14, max(ry, 0.5)); fill_stroke(ctx, (1, 1, 1, 1), EYE, s * 0.03)
        ellipse(ctx, ex + look * s * 0.05, ey + s * 0.02, s * 0.085, s * 0.095 * (1 - blink)); ctx.set_source_rgba(*EYE); ctx.fill()
        ctx.arc(ex + look * s * 0.05 - s * 0.03, ey - s * 0.03, s * 0.03, 0, TAU); ctx.set_source_rgba(1, 1, 1, 1); ctx.fill()
        ellipse(ctx, x + side * s * 0.48, y + s * 0.14, s * 0.1, s * 0.06); ctx.set_source_rgba(1, 0.45, 0.6, 0.45); ctx.fill()
    ctx.set_source_rgba(*EYE); ctx.set_line_width(s * 0.055); ctx.set_line_cap(cairo.LINE_CAP_ROUND)
    if mood == "surprised":
        ellipse(ctx, x, y + s * 0.2, s * 0.07, s * 0.09); ctx.fill()
    else:
        ctx.arc(x, y + s * 0.06, s * 0.16, 0.2 * math.pi, 0.8 * math.pi); ctx.stroke()


def on_prop(ctx, kind, x, y, s, t, extra):
    a = ANCHOR.get(kind)
    if not a or not (extra or {}).get("face"):  # Dec 2026: objects look like real objects (no faces) unless asked
        return
    if kind == "balloon":
        x += math.sin(t * 2 + x * 0.01) * s * 0.05  # follow the balloon's sway
    face(ctx, x + a[0] * s, y + a[1] * s, a[2] * s, t, seed=(x * 0.013) % 3)


def draw_tree(ctx, x, y, s, t, color=None, extra=None):
    """A friendly tree: (x, y) bottom-centre, s = height."""
    sway = math.sin(t * 1.3 + x * 0.01) * 0.04
    ctx.save(); ctx.translate(x, y); ctx.rotate(sway * 0.3)
    rounded_rect(ctx, -s * 0.07, -s * 0.45, s * 0.14, s * 0.45, s * 0.05); fill_stroke(ctx, hexc("#9A6234"), hexc("#6B3F1D"), s * 0.012)
    leaf = hexc(color if color and color.startswith("#") else "#4FC46A")
    blobs = ((-0.2, -0.55, 0.2), (0.2, -0.55, 0.2), (0, -0.72, 0.27), (-0.12, -0.5, 0.18), (0.13, -0.48, 0.17))
    for grow, c in ((s * 0.012, (0.15, 0.5, 0.2, 1)), (0, leaf)):  # outline layer, then the leaves on top
        for dx, dy, r in blobs:
            ctx.new_sub_path(); ctx.arc(dx * s + sway * s * (1 + dy), dy * s, r * s + grow, 0, TAU)
        ctx.set_source_rgba(*c); ctx.fill()
    for dx, dy in ((-0.18, -0.75), (0.17, -0.82), (0.05, -0.47)):
        ctx.arc(dx * s, dy * s, s * 0.025, 0, TAU); ctx.set_source_rgba(1, 0.35, 0.35, 1); ctx.fill()  # little fruits
    ctx.restore()
    if (extra or {}).get("face"):
        face(ctx, x + sway * s * 0.4, y - s * 0.6, s * 0.27, t, seed=(x * 0.01) % 3)


def draw_cup(ctx, x, y, s, t, color=None, extra=None):
    """A happy cup (milk / chai) with steam: (x, y) bottom-centre."""
    body = hexc(color if color and color.startswith("#") else {"red": "#FF6B6B", "blue": "#5AA9FF", "yellow": "#FFD43B",
                                                               "green": "#4FD18B", "pink": "#FF8FC8"}.get(color or "", "#FF8FC8"))
    ctx.set_source_rgba(0.35, 0.2, 0.3, 1); ctx.set_line_width(s * 0.08)
    ctx.arc(x + s * 0.33, y - s * 0.4, s * 0.15, -0.5 * math.pi, 0.5 * math.pi); ctx.stroke()
    ctx.move_to(x - s * 0.33, y - s * 0.72); ctx.line_to(x + s * 0.33, y - s * 0.72); ctx.line_to(x + s * 0.27, y); ctx.line_to(x - s * 0.27, y); ctx.close_path()
    fill_stroke(ctx, body, (0.35, 0.2, 0.3, 1), s * 0.035)
    ellipse(ctx, x, y - s * 0.72, s * 0.33, s * 0.07); fill_stroke(ctx, hexc("#C98A55"), (0.35, 0.2, 0.3, 1), s * 0.03)
    for k in range(3):  # steam
        ph = (t * 0.6 + k / 3) % 1
        ctx.set_source_rgba(1, 1, 1, 0.8 * (1 - ph)); ctx.set_line_width(s * 0.04); ctx.set_line_cap(cairo.LINE_CAP_ROUND)
        bx = x + (k - 1) * s * 0.14
        ctx.move_to(bx, y - s * 0.8 - ph * s * 0.4)
        ctx.curve_to(bx + s * 0.06, y - s * 0.9 - ph * s * 0.4, bx - s * 0.06, y - s * 1.0 - ph * s * 0.4, bx, y - s * 1.1 - ph * s * 0.4); ctx.stroke()
    if (extra or {}).get("face"):
        face(ctx, x, y - s * 0.38, s * 0.32, t, seed=1.3)


NEW = {"tree": draw_tree, "cup": draw_cup}
