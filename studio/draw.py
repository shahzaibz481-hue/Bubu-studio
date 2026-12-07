"""Drawing library for Dudi Dam Dam: characters, backgrounds and props (pycairo vector art)."""
import math
import random
import cairo

TAU = 2 * math.pi


def hexc(h, a=1.0):
    h = h.lstrip("#")
    return (int(h[0:2], 16) / 255, int(h[2:4], 16) / 255, int(h[4:6], 16) / 255, a)


COLORS = {
    "red": "#FF4D4D", "orange": "#FF9F2E", "yellow": "#FFD93B", "green": "#4CD964", "blue": "#3FA9F5",
    "purple": "#A66CFF", "pink": "#FF7EB6", "white": "#FFFFFF", "brown": "#A9744F", "black": "#333333",
    "mint": "#7FE0C0", "lavender": "#C9A7EB", "teal": "#2EC4B6", "sky": "#8FD3FF",
}


def col(name, a=1.0):
    if name and name.startswith("#"):
        return hexc(name, a)
    return hexc(COLORS.get(name, "#FF4D4D"), a)


def ellipse(ctx, x, y, rx, ry):
    ctx.save(); ctx.translate(x, y); ctx.scale(max(rx, 0.01), max(ry, 0.01)); ctx.arc(0, 0, 1, 0, TAU); ctx.restore()


SHADE3D = True  # Dec 2026: soft 3D-style volume on every filled shape (light from the top left)


def shade_path(ctx, strength=1.0):
    """Paints the current path (kept) with a soft light-and-shadow gradient so a flat shape looks round."""
    x0, y0, x1, y1 = ctx.fill_extents()
    w, h = x1 - x0, y1 - y0
    if w <= 0 or h <= 0:
        return
    g = cairo.RadialGradient(x0 + w * 0.36, y0 + h * 0.28, 0, x0 + w * 0.45, y0 + h * 0.4, max(w, h) * 0.85)
    g.add_color_stop_rgba(0.0, 1, 1, 1, 0.34 * strength)
    g.add_color_stop_rgba(0.32, 1, 1, 1, 0.0)
    g.add_color_stop_rgba(0.68, 0, 0, 0, 0.0)
    g.add_color_stop_rgba(1.0, 0.05, 0.0, 0.1, 0.3 * strength)
    ctx.set_source(g); ctx.fill_preserve()


def fill_stroke(ctx, fill, stroke=None, lw=0):
    ctx.set_source_rgba(*fill)
    ctx.fill_preserve()
    if SHADE3D and (len(fill) < 4 or fill[3] > 0.85):
        shade_path(ctx)
    if stroke and lw > 0:
        # a softer outline: thinner and part-transparent, as in 3D cartoons
        sc = stroke if len(stroke) > 3 else tuple(stroke) + (1.0,)
        ctx.set_source_rgba(sc[0], sc[1], sc[2], sc[3] * (0.75 if SHADE3D else 1.0))
        ctx.set_line_width(lw * (0.75 if SHADE3D else 1.0)); ctx.stroke()
    else:
        ctx.new_path()


def rounded_rect(ctx, x, y, w, h, r):
    ctx.new_sub_path()
    ctx.arc(x + w - r, y + r, r, -math.pi / 2, 0)
    ctx.arc(x + w - r, y + h - r, r, 0, math.pi / 2)
    ctx.arc(x + r, y + h - r, r, math.pi / 2, math.pi)
    ctx.arc(x + r, y + r, r, math.pi, 1.5 * math.pi)
    ctx.close_path()


def star_path(ctx, x, y, r, points=5, inner=0.45, rot=-math.pi / 2):
    for i in range(points * 2):
        rr = r if i % 2 == 0 else r * inner
        a = rot + i * math.pi / points
        (ctx.move_to if i == 0 else ctx.line_to)(x + rr * math.cos(a), y + rr * math.sin(a))
    ctx.close_path()


def heart_path(ctx, x, y, s):
    ctx.move_to(x, y + s * 0.35)
    ctx.curve_to(x - s * 1.0, y - s * 0.3, x - s * 0.45, y - s * 0.95, x, y - s * 0.45)
    ctx.curve_to(x + s * 0.45, y - s * 0.95, x + s * 1.0, y - s * 0.3, x, y + s * 0.35)
    ctx.close_path()


# =================================================================== characters
OUTLINE_D = hexc("#2E9C7E")
BODY_D = hexc("#7FE0C0")
BELLY_D = hexc("#C8F5E6")
OUTLINE_H = hexc("#7D58AE")
BODY_H = hexc("#C9A7EB")
SNOUT_H = hexc("#E6D3F8")
CHEEK = hexc("#FF8FB1", 0.55)
EYE_DARK = hexc("#1E1A2E")
MOUTH = hexc("#B8325A")
TONGUE = hexc("#FF8FA3")


def _eye(ctx, x, y, rx, ry, s, st):
    """st: blink(0..1), look(dx,dy), mood"""
    mood = st.get("mood", "happy")
    blink = st.get("blink", 0.0)
    if mood in ("sleep",) or blink > 0.85:
        ctx.set_source_rgba(*EYE_DARK); ctx.set_line_width(s * 0.022); ctx.set_line_cap(cairo.LINE_CAP_ROUND)
        ctx.arc(x, y - ry * 0.1, rx * 0.8, 0.15 * math.pi, 0.85 * math.pi); ctx.stroke()
        return
    if mood == "laugh":
        ctx.set_source_rgba(*EYE_DARK); ctx.set_line_width(s * 0.024); ctx.set_line_cap(cairo.LINE_CAP_ROUND)
        ctx.arc(x, y + ry * 0.3, rx * 0.75, 1.15 * math.pi, 1.85 * math.pi); ctx.stroke()
        return
    big = 1.18 if mood == "surprised" else 1.0
    ry2 = ry * big * (1 - blink)
    ellipse(ctx, x, y, rx * big, max(ry2, 0.5)); fill_stroke(ctx, hexc("#FFFFFF"), EYE_DARK, s * 0.012)
    if ry2 < ry * 0.25:
        return
    lx, ly = st.get("look", (0, 0))
    pr = rx * (0.5 if mood == "surprised" else 0.62)
    px, py = x + lx * rx * 0.3, y + ly * ry * 0.25 + ry * 0.08
    ctx.save(); ellipse(ctx, x, y, rx * big, ry2); ctx.clip()
    # glossy 3D eye: brown iris with depth, dark pupil, two catch-lights
    g = cairo.RadialGradient(px, py - pr * 0.2, pr * 0.1, px, py, pr * 1.05)
    g.add_color_stop_rgba(0, *hexc("#B07A45")); g.add_color_stop_rgba(0.7, *hexc("#6B3E1E")); g.add_color_stop_rgba(1, *hexc("#2B160A"))
    ellipse(ctx, px, py, pr, pr * 1.08); ctx.set_source(g); ctx.fill()
    ellipse(ctx, px, py + pr * 0.05, pr * 0.52, pr * 0.56); ctx.set_source_rgba(*EYE_DARK); ctx.fill()
    ellipse(ctx, px - pr * 0.35, py - pr * 0.4, pr * 0.32, pr * 0.32); ctx.set_source_rgba(1, 1, 1, 1); ctx.fill()
    ellipse(ctx, px + pr * 0.3, py + pr * 0.35, pr * 0.15, pr * 0.15); ctx.set_source_rgba(1, 1, 1, 0.9); ctx.fill()
    ctx.restore()
    if mood == "sad":
        ctx.set_source_rgba(*EYE_DARK); ctx.set_line_width(s * 0.016); ctx.set_line_cap(cairo.LINE_CAP_ROUND)
        side = 1 if x > 0 else -1
        ctx.move_to(x - rx * 0.8 * side * -1, y - ry * 1.25); ctx.line_to(x + rx * 0.7 * side * -1, y - ry * 1.5); ctx.stroke()


def _mouth(ctx, x, y, w, s, st):
    mood = st.get("mood", "happy")
    op = st.get("mouth", 0.0)
    if mood == "surprised":
        op = max(op, 0.6)
        ellipse(ctx, x, y + w * 0.1, w * 0.28, w * 0.36 * (0.6 + 0.5 * op)); fill_stroke(ctx, MOUTH, EYE_DARK, s * 0.012)
        return
    if mood == "sleep" and op < 0.1:
        ellipse(ctx, x, y, w * 0.12, w * 0.08); fill_stroke(ctx, MOUTH); return
    if mood == "laugh":
        op = max(op, 0.7)
    if op > 0.08:
        h = w * 0.55 * op
        ctx.move_to(x - w * 0.5, y)
        ctx.curve_to(x - w * 0.4, y + h * 1.4, x + w * 0.4, y + h * 1.4, x + w * 0.5, y)
        ctx.curve_to(x + w * 0.2, y + h * 0.15, x - w * 0.2, y + h * 0.15, x - w * 0.5, y)
        ctx.close_path(); fill_stroke(ctx, MOUTH, EYE_DARK, s * 0.012)
        ctx.save(); ctx.move_to(x - w * 0.5, y)
        ctx.curve_to(x - w * 0.4, y + h * 1.4, x + w * 0.4, y + h * 1.4, x + w * 0.5, y); ctx.close_path(); ctx.clip()
        ellipse(ctx, x, y + h * 1.05, w * 0.3, h * 0.45); ctx.set_source_rgba(*TONGUE); ctx.fill(); ctx.restore()
    else:
        ctx.set_source_rgba(*EYE_DARK); ctx.set_line_width(s * 0.02); ctx.set_line_cap(cairo.LINE_CAP_ROUND)
        if mood == "sad":
            ctx.arc_negative(x, y + w * 0.45, w * 0.35, -0.2 * math.pi, -0.8 * math.pi)
        else:
            ctx.arc(x, y - w * 0.12, w * 0.38, 0.2 * math.pi, 0.8 * math.pi)
        ctx.stroke()


def _shadow(ctx, x, ground, s, lift):
    k = max(0.35, 1 - lift / (s * 1.2))
    ellipse(ctx, x, ground, s * 0.42 * k, s * 0.07 * k)
    ctx.set_source_rgba(0, 0, 0, 0.16 * k); ctx.fill()


def draw_dudi(ctx, x, ground, s, st):
    """Dudi: small round mint-green baby creature, antenna with pink pom-pom, orange shoes."""
    lift = st.get("lift", 0.0)
    _shadow(ctx, x, ground, s, lift)
    ctx.save()
    ctx.translate(x, ground - lift)
    ctx.rotate(st.get("tilt", 0.0))
    sx, sy = st.get("squash", (1.0, 1.0))
    ctx.scale(sx * st.get("facing", 1), sy)
    lw = s * 0.022
    # shoes
    step = st.get("step", 0.0)
    for side in (-1, 1):
        fy = -s * 0.055 - max(0, math.sin(step + (0 if side < 0 else math.pi))) * s * 0.06
        ellipse(ctx, side * s * 0.17 + s * 0.03, fy, s * 0.14, s * 0.075)
        fill_stroke(ctx, hexc("#FF8A2B"), hexc("#C45C10"), lw * 0.8)
        ellipse(ctx, side * s * 0.17 + s * 0.06, fy - s * 0.02, s * 0.04, s * 0.02); ctx.set_source_rgba(1, 1, 1, 0.6); ctx.fill()
    # arms
    for side in (-1, 1):
        ang = st.get("arm_r" if side > 0 else "arm_l", 0.35)
        ax, ay = side * s * 0.38, -s * 0.5
        ex, ey = ax + side * s * 0.2 * math.cos(ang), ay - s * 0.2 * math.sin(ang)
        ctx.set_line_cap(cairo.LINE_CAP_ROUND)
        ctx.set_source_rgba(*OUTLINE_D); ctx.set_line_width(s * 0.11); ctx.move_to(ax, ay); ctx.line_to(ex, ey); ctx.stroke()
        ctx.set_source_rgba(*BODY_D); ctx.set_line_width(s * 0.075); ctx.move_to(ax, ay); ctx.line_to(ex, ey); ctx.stroke()
    # antenna
    wob = st.get("antenna", 0.0)
    tipx, tipy = math.sin(wob) * s * 0.16, -s * 1.2 + abs(math.sin(wob)) * s * 0.04
    ctx.set_source_rgba(*OUTLINE_D); ctx.set_line_width(s * 0.03); ctx.set_line_cap(cairo.LINE_CAP_ROUND)
    ctx.move_to(0, -s * 0.9); ctx.curve_to(0, -s * 1.02, tipx * 0.4, -s * 1.1, tipx, tipy); ctx.stroke()
    ctx.arc(tipx, tipy, s * 0.085, 0, TAU); fill_stroke(ctx, hexc("#FF6FAE"), hexc("#D13C80"), lw * 0.8)
    ctx.arc(tipx - s * 0.03, tipy - s * 0.03, s * 0.025, 0, TAU); ctx.set_source_rgba(1, 1, 1, 0.8); ctx.fill()
    # body
    ellipse(ctx, 0, -s * 0.5, s * 0.42, s * 0.44); fill_stroke(ctx, BODY_D, OUTLINE_D, lw)
    ellipse(ctx, 0, -s * 0.36, s * 0.26, s * 0.22); ctx.set_source_rgba(*BELLY_D); ctx.fill()
    ellipse(ctx, -s * 0.18, -s * 0.78, s * 0.08, s * 0.05); ctx.set_source_rgba(1, 1, 1, 0.45); ctx.fill()
    # face
    for side in (-1, 1):
        _eye(ctx, side * s * 0.15, -s * 0.62, s * 0.11, s * 0.13, s, st)
        ellipse(ctx, side * s * 0.29, -s * 0.46, s * 0.07, s * 0.045); ctx.set_source_rgba(*CHEEK); ctx.fill()
    _mouth(ctx, 0, -s * 0.44, s * 0.2, s, st)
    ctx.restore()


def draw_damdam(ctx, x, ground, s, st):
    """Dam Dam: tiny lavender baby hippo with rosy cheeks and a yellow bow."""
    lift = st.get("lift", 0.0)
    _shadow(ctx, x, ground, s * 1.1, lift)
    ctx.save()
    ctx.translate(x, ground - lift)
    ctx.rotate(st.get("tilt", 0.0))
    sx, sy = st.get("squash", (1.0, 1.0))
    ctx.scale(sx * st.get("facing", 1), sy)
    lw = s * 0.022
    step = st.get("step", 0.0)
    for side in (-1, 1):
        fy = -s * 0.07 - max(0, math.sin(step + (0 if side < 0 else math.pi))) * s * 0.06
        rounded_rect(ctx, side * s * 0.2 - s * 0.1, fy - s * 0.08, s * 0.2, s * 0.15, s * 0.06)
        fill_stroke(ctx, hexc("#B48ADF"), OUTLINE_H, lw * 0.8)
    for side in (-1, 1):
        ang = st.get("arm_r" if side > 0 else "arm_l", 0.3)
        ax, ay = side * s * 0.42, -s * 0.38
        ex, ey = ax + side * s * 0.18 * math.cos(ang), ay - s * 0.18 * math.sin(ang)
        ctx.set_line_cap(cairo.LINE_CAP_ROUND)
        ctx.set_source_rgba(*OUTLINE_H); ctx.set_line_width(s * 0.13); ctx.move_to(ax, ay); ctx.line_to(ex, ey); ctx.stroke()
        ctx.set_source_rgba(*BODY_H); ctx.set_line_width(s * 0.09); ctx.move_to(ax, ay); ctx.line_to(ex, ey); ctx.stroke()
    # ears
    for side in (-1, 1):
        ellipse(ctx, side * s * 0.27, -s * 0.9, s * 0.08, s * 0.07); fill_stroke(ctx, BODY_H, OUTLINE_H, lw)
        ellipse(ctx, side * s * 0.27, -s * 0.9, s * 0.04, s * 0.035); ctx.set_source_rgba(*hexc("#FF9CC2")); ctx.fill()
    # body / head
    ellipse(ctx, 0, -s * 0.48, s * 0.46, s * 0.44); fill_stroke(ctx, BODY_H, OUTLINE_H, lw)
    ellipse(ctx, -s * 0.2, -s * 0.75, s * 0.09, s * 0.05); ctx.set_source_rgba(1, 1, 1, 0.4); ctx.fill()
    # eyes
    for side in (-1, 1):
        _eye(ctx, side * s * 0.15, -s * 0.68, s * 0.09, s * 0.105, s, st)
    # snout
    ellipse(ctx, 0, -s * 0.43, s * 0.3, s * 0.17); fill_stroke(ctx, SNOUT_H, OUTLINE_H, lw * 0.8)
    for side in (-1, 1):
        ellipse(ctx, side * s * 0.09, -s * 0.47, s * 0.03, s * 0.042); ctx.set_source_rgba(*hexc("#7D58AE")); ctx.fill()
        ellipse(ctx, side * s * 0.34, -s * 0.52, s * 0.07, s * 0.045); ctx.set_source_rgba(*CHEEK); ctx.fill()
    _mouth(ctx, 0, -s * 0.36, s * 0.18, s, st)
    # yellow bow
    bx, by = s * 0.12, -s * 0.93
    ctx.save(); ctx.translate(bx, by); ctx.rotate(0.25 + st.get("antenna", 0) * 0.15)
    for side in (-1, 1):
        ctx.move_to(0, 0); ctx.line_to(side * s * 0.14, -s * 0.08); ctx.line_to(side * s * 0.14, s * 0.08); ctx.close_path()
        fill_stroke(ctx, hexc("#FFD43B"), hexc("#D9A400"), lw * 0.7)
    ctx.arc(0, 0, s * 0.04, 0, TAU); fill_stroke(ctx, hexc("#FFE680"), hexc("#D9A400"), lw * 0.7)
    ctx.restore()
    ctx.restore()


CHAR_DRAW = {"dudi": draw_dudi, "damdam": draw_damdam}


# =================================================================== props
def _draw_prop_base(ctx, kind, x, y, s, t, color="red", extra=None):
    """(x,y) = bottom-centre for ground props, centre for floating props. s = size in px."""
    extra = extra or {}
    lw = s * 0.035
    dark = (0, 0, 0, 0.35)
    if kind == "ball":
        ellipse(ctx, x, y - s * 0.5, s * 0.5, s * 0.5); fill_stroke(ctx, col(color), (0, 0, 0, 0.25), lw)
        ctx.save(); ellipse(ctx, x, y - s * 0.5, s * 0.5, s * 0.5); ctx.clip()
        ctx.set_source_rgba(1, 1, 1, 0.85); ctx.set_line_width(s * 0.1)
        ctx.arc(x - s * 0.1, y - s * 0.5, s * 0.55, -0.5, 0.9); ctx.stroke(); ctx.restore()
        ellipse(ctx, x - s * 0.18, y - s * 0.7, s * 0.1, s * 0.07); ctx.set_source_rgba(1, 1, 1, 0.6); ctx.fill()
    elif kind == "balloon":
        sway = math.sin(t * 2 + x * 0.01) * s * 0.05
        ctx.set_source_rgba(0.4, 0.4, 0.4, 0.9); ctx.set_line_width(s * 0.02)
        ctx.move_to(x + sway, y); ctx.curve_to(x - s * 0.1, y + s * 0.5, x + s * 0.1, y + s * 0.8, x, y + s * 1.2); ctx.stroke()
        ellipse(ctx, x + sway, y - s * 0.45, s * 0.36, s * 0.45); fill_stroke(ctx, col(color), (0, 0, 0, 0.2), lw)
        ctx.move_to(x + sway - s * 0.06, y + s * 0.02); ctx.line_to(x + sway + s * 0.06, y + s * 0.02); ctx.line_to(x + sway, y - s * 0.04); ctx.close_path()
        ctx.set_source_rgba(*col(color)); ctx.fill()
        ellipse(ctx, x + sway - s * 0.12, y - s * 0.6, s * 0.07, s * 0.12); ctx.set_source_rgba(1, 1, 1, 0.55); ctx.fill()
    elif kind == "star":
        ctx.save(); ctx.translate(x, y); ctx.rotate(math.sin(t * 2) * 0.2)
        star_path(ctx, 0, 0, s * 0.5); fill_stroke(ctx, col(color or "yellow"), (0.85, 0.6, 0, 1), lw)
        ctx.arc(-s * 0.1, -s * 0.05, s * 0.05, 0, TAU); ctx.arc(s * 0.1, -s * 0.05, s * 0.05, 0, TAU); ctx.set_source_rgba(*EYE_DARK); ctx.fill()
        ctx.restore()
    elif kind == "heart":
        pul = 1 + 0.08 * math.sin(t * 8)
        heart_path(ctx, x, y, s * 0.5 * pul); fill_stroke(ctx, col(color or "pink"), (0.7, 0.1, 0.3, 1), lw)
    elif kind == "apple":
        ellipse(ctx, x, y - s * 0.42, s * 0.45, s * 0.42); fill_stroke(ctx, col(color or "red"), (0.5, 0, 0, 0.5), lw)
        ctx.set_source_rgba(*hexc("#6B4226")); ctx.set_line_width(s * 0.06); ctx.move_to(x, y - s * 0.8); ctx.line_to(x + s * 0.04, y - s * 0.98); ctx.stroke()
        ellipse(ctx, x + s * 0.15, y - s * 0.92, s * 0.14, s * 0.06); ctx.set_source_rgba(*hexc("#4CD964")); ctx.fill()
        ellipse(ctx, x - s * 0.18, y - s * 0.6, s * 0.08, s * 0.12); ctx.set_source_rgba(1, 1, 1, 0.5); ctx.fill()
    elif kind == "banana":
        ctx.save(); ctx.translate(x, y - s * 0.3); ctx.rotate(-0.3)
        ctx.move_to(-s * 0.5, -s * 0.2); ctx.curve_to(-s * 0.3, s * 0.35, s * 0.3, s * 0.35, s * 0.5, -s * 0.2)
        ctx.curve_to(s * 0.3, s * 0.12, -s * 0.3, s * 0.12, -s * 0.5, -s * 0.2); ctx.close_path()
        fill_stroke(ctx, hexc("#FFE135"), (0.7, 0.55, 0, 1), lw); ctx.restore()
    elif kind == "carrot":
        ctx.move_to(x - s * 0.18, y - s * 0.9); ctx.line_to(x + s * 0.18, y - s * 0.9); ctx.line_to(x, y); ctx.close_path()
        fill_stroke(ctx, hexc("#FF8C1A"), (0.7, 0.3, 0, 1), lw)
        for dx in (-0.08, 0, 0.08):
            ctx.set_source_rgba(*hexc("#3DBB55")); ctx.set_line_width(s * 0.06); ctx.set_line_cap(cairo.LINE_CAP_ROUND)
            ctx.move_to(x, y - s * 0.9); ctx.line_to(x + dx * s * 2, y - s * 1.15); ctx.stroke()
    elif kind == "watermelon":
        ctx.move_to(x - s * 0.5, y - s * 0.5); ctx.arc_negative(x, y - s * 0.5, s * 0.5, math.pi, 0); ctx.close_path()
        ctx.move_to(x - s * 0.5, y - s * 0.5); ctx.arc_negative(x, y - s * 0.5, s * 0.5, math.pi, 0)
        fill_stroke(ctx, hexc("#3DBB55"))
        ctx.move_to(x - s * 0.42, y - s * 0.5); ctx.arc_negative(x, y - s * 0.5, s * 0.42, math.pi, 0); ctx.close_path(); fill_stroke(ctx, hexc("#FF5A6E"))
        for i in range(5):
            a = math.pi * (0.2 + 0.15 * i)
            ellipse(ctx, x + math.cos(a) * s * 0.25, y - s * 0.5 + math.sin(a) * s * 0.25, s * 0.025, s * 0.04); ctx.set_source_rgba(*EYE_DARK); ctx.fill()
    elif kind == "flower":
        ctx.set_source_rgba(*hexc("#3DBB55")); ctx.set_line_width(s * 0.07); ctx.move_to(x, y); ctx.line_to(x, y - s * 0.6); ctx.stroke()
        for i in range(6):
            a = i * TAU / 6 + t * 0.5
            ellipse(ctx, x + math.cos(a) * s * 0.17, y - s * 0.7 + math.sin(a) * s * 0.17, s * 0.12, s * 0.12); ctx.set_source_rgba(*col(color or "pink")); ctx.fill()
        ellipse(ctx, x, y - s * 0.7, s * 0.11, s * 0.11); ctx.set_source_rgba(*hexc("#FFD93B")); ctx.fill()
    elif kind == "butterfly":
        flap = abs(math.sin(t * 12))
        ctx.save(); ctx.translate(x, y)
        for side in (-1, 1):
            ellipse(ctx, side * s * 0.22 * (0.3 + 0.7 * flap), -s * 0.1, s * 0.22 * (0.3 + 0.7 * flap), s * 0.25); ctx.set_source_rgba(*col(color or "purple", 0.9)); ctx.fill()
            ellipse(ctx, side * s * 0.15 * (0.3 + 0.7 * flap), s * 0.15, s * 0.14 * (0.3 + 0.7 * flap), s * 0.15); ctx.set_source_rgba(*col("pink", 0.9)); ctx.fill()
        ellipse(ctx, 0, 0, s * 0.05, s * 0.25); ctx.set_source_rgba(*EYE_DARK); ctx.fill(); ctx.restore()
    elif kind == "bubble":
        ctx.arc(x, y, s * 0.5, 0, TAU); ctx.set_source_rgba(0.75, 0.9, 1, 0.25); ctx.fill_preserve()
        ctx.set_source_rgba(1, 1, 1, 0.8); ctx.set_line_width(s * 0.04); ctx.stroke()
        ctx.arc(x - s * 0.18, y - s * 0.18, s * 0.1, 0, TAU); ctx.set_source_rgba(1, 1, 1, 0.8); ctx.fill()
    elif kind == "gift":
        rounded_rect(ctx, x - s * 0.45, y - s * 0.8, s * 0.9, s * 0.8, s * 0.06); fill_stroke(ctx, col(color or "red"), (0, 0, 0, 0.25), lw)
        ctx.rectangle(x - s * 0.08, y - s * 0.8, s * 0.16, s * 0.8); ctx.set_source_rgba(*hexc("#FFD93B")); ctx.fill()
        for side in (-1, 1):
            ellipse(ctx, x + side * s * 0.15, y - s * 0.9, s * 0.15, s * 0.1); fill_stroke(ctx, hexc("#FFD93B"), (0.8, 0.6, 0, 1), lw * 0.7)
    elif kind == "cake":
        rounded_rect(ctx, x - s * 0.5, y - s * 0.55, s * 1.0, s * 0.55, s * 0.08); fill_stroke(ctx, hexc("#FFC6D9"), (0.8, 0.4, 0.55, 1), lw)
        ctx.rectangle(x - s * 0.5, y - s * 0.55, s, s * 0.12); ctx.set_source_rgba(1, 1, 1, 0.9); ctx.fill()
        ctx.rectangle(x - s * 0.04, y - s * 0.85, s * 0.08, s * 0.3); ctx.set_source_rgba(*hexc("#3FA9F5")); ctx.fill()
        fl = 1 + 0.15 * math.sin(t * 20)
        ellipse(ctx, x, y - s * 0.92, s * 0.05 * fl, s * 0.09 * fl); ctx.set_source_rgba(*hexc("#FFB020")); ctx.fill()
    elif kind == "umbrella":
        ctx.set_source_rgba(*hexc("#555555")); ctx.set_line_width(s * 0.04)
        ctx.move_to(x, y - s * 0.95); ctx.line_to(x, y - s * 0.1); ctx.arc_negative(x - s * 0.08, y - s * 0.1, s * 0.08, 0, math.pi); ctx.stroke()
        ctx.move_to(x - s * 0.6, y - s * 0.95); ctx.arc(x, y - s * 0.95, s * 0.6, math.pi, 0)
        for i in range(4):
            cx = x + s * 0.6 - (i + 0.5) * s * 0.3
            ctx.arc_negative(cx, y - s * 0.95, s * 0.15, 0, math.pi)
        ctx.close_path(); fill_stroke(ctx, col(color or "yellow"), (0, 0, 0, 0.3), lw)
    elif kind == "snowman":
        for (oy, r) in ((-0.3, 0.3), (-0.75, 0.22)):
            ctx.arc(x, y + oy * s, r * s, 0, TAU); fill_stroke(ctx, hexc("#FFFFFF"), (0.6, 0.7, 0.85, 1), lw)
        for dx in (-0.07, 0.07):
            ctx.arc(x + dx * s, y - 0.8 * s, s * 0.03, 0, TAU); ctx.set_source_rgba(*EYE_DARK); ctx.fill()
        ctx.move_to(x, y - 0.74 * s); ctx.line_to(x + s * 0.2, y - 0.71 * s); ctx.line_to(x, y - 0.69 * s); ctx.close_path(); ctx.set_source_rgba(*hexc("#FF8C1A")); ctx.fill()
        ctx.rectangle(x - s * 0.2, y - 1.0 * s, s * 0.4, s * 0.05); ctx.rectangle(x - s * 0.13, y - 1.22 * s, s * 0.26, s * 0.22); ctx.set_source_rgba(*hexc("#333333")); ctx.fill()
    elif kind == "duck":
        bob = math.sin(t * 3) * s * 0.04
        ellipse(ctx, x, y - s * 0.3 + bob, s * 0.45, s * 0.3); fill_stroke(ctx, hexc("#FFD93B"), (0.8, 0.6, 0, 1), lw)
        ellipse(ctx, x + s * 0.25, y - s * 0.65 + bob, s * 0.22, s * 0.22); fill_stroke(ctx, hexc("#FFD93B"), (0.8, 0.6, 0, 1), lw)
        ellipse(ctx, x + s * 0.5, y - s * 0.6 + bob, s * 0.13, s * 0.06); ctx.set_source_rgba(*hexc("#FF8C1A")); ctx.fill()
        ctx.arc(x + s * 0.3, y - s * 0.7 + bob, s * 0.035, 0, TAU); ctx.set_source_rgba(*EYE_DARK); ctx.fill()
    elif kind == "car":
        bob = abs(math.sin(t * 10)) * s * 0.02
        rounded_rect(ctx, x - s * 0.6, y - s * 0.55 - bob, s * 1.2, s * 0.35, s * 0.12); fill_stroke(ctx, col(color or "blue"), (0, 0, 0, 0.3), lw)
        rounded_rect(ctx, x - s * 0.35, y - s * 0.85 - bob, s * 0.65, s * 0.35, s * 0.12); fill_stroke(ctx, col(color or "blue"), (0, 0, 0, 0.3), lw)
        rounded_rect(ctx, x - s * 0.27, y - s * 0.79 - bob, s * 0.22, s * 0.22, s * 0.05); rounded_rect(ctx, x + s * 0.0, y - s * 0.79 - bob, s * 0.22, s * 0.22, s * 0.05)
        ctx.set_source_rgba(0.8, 0.95, 1, 1); ctx.fill()
        for dx in (-0.35, 0.35):
            ctx.save(); ctx.translate(x + dx * s, y - s * 0.17); ctx.rotate(t * 8)
            ctx.arc(0, 0, s * 0.17, 0, TAU); fill_stroke(ctx, hexc("#333333"))
            ctx.arc(0, 0, s * 0.07, 0, TAU); fill_stroke(ctx, hexc("#CCCCCC")); ctx.rectangle(-s * 0.015, -s * 0.15, s * 0.03, s * 0.08); ctx.set_source_rgba(0.8, 0.8, 0.8, 1); ctx.fill()
            ctx.restore()
    elif kind == "rainbow":
        reveal = extra.get("reveal", 1.0)
        cols = ["red", "orange", "yellow", "green", "blue", "purple"]
        ctx.save(); ctx.set_line_cap(cairo.LINE_CAP_BUTT)
        for i, c in enumerate(cols):
            ctx.set_source_rgba(*col(c, 0.85)); ctx.set_line_width(s * 0.07)
            ctx.arc(x, y, s * (1.0 - i * 0.07), math.pi, math.pi + math.pi * reveal); ctx.stroke()
        ctx.restore()
    elif kind == "cloud":
        for (dx, dy, r) in ((-0.3, 0, 0.28), (0, -0.15, 0.36), (0.32, 0, 0.27), (0, 0.05, 0.3)):
            ctx.arc(x + dx * s, y + dy * s, r * s, 0, TAU)
        ctx.set_source_rgba(*col(color or "white", 0.95)); ctx.fill()
    elif kind == "zzz":
        ctx.select_font_face("Archivo Black", cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD)
        for i in range(3):
            ph = (t * 0.7 + i / 3) % 1
            ctx.set_font_size(s * (0.3 + 0.3 * ph)); ctx.move_to(x + ph * s * 0.6, y - ph * s * 1.2)
            ctx.set_source_rgba(0.35, 0.4, 0.8, 1 - ph); ctx.show_text("z")
    elif kind == "music_note":
        ctx.save(); ctx.translate(x, y); ctx.rotate(math.sin(t * 3) * 0.2)
        ellipse(ctx, 0, 0, s * 0.18, s * 0.13); ctx.set_source_rgba(*col(color or "purple")); ctx.fill()
        ctx.rectangle(s * 0.13, -s * 0.6, s * 0.06, s * 0.6); ctx.fill()
        ctx.move_to(s * 0.19, -s * 0.6); ctx.curve_to(s * 0.4, -s * 0.5, s * 0.45, -s * 0.35, s * 0.3, -s * 0.25); ctx.set_line_width(s * 0.06); ctx.set_source_rgba(*col(color or "purple")); ctx.stroke()
        ctx.restore()
    elif kind == "sun_face":
        draw_sun(ctx, x, y, s * 0.5, t, face=True)
    elif kind == "block":
        rounded_rect(ctx, x - s * 0.4, y - s * 0.8, s * 0.8, s * 0.8, s * 0.1); fill_stroke(ctx, col(color or "blue"), (0, 0, 0, 0.3), lw)
        letter = extra.get("label", "")
        if letter:
            ctx.select_font_face("Archivo Black", cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD); ctx.set_font_size(s * 0.6)
            ext = ctx.text_extents(letter); ctx.move_to(x - ext.width / 2 - ext.x_bearing, y - s * 0.4 + ext.height / 2)
            ctx.set_source_rgba(1, 1, 1, 1); ctx.show_text(letter)
    elif kind == "bed":
        rounded_rect(ctx, x - s * 0.9, y - s * 0.45, s * 1.8, s * 0.3, s * 0.1); fill_stroke(ctx, hexc("#A9744F"), (0, 0, 0, 0.3), lw)
        rounded_rect(ctx, x - s * 0.95, y - s * 0.9, s * 0.2, s * 0.9, s * 0.08); fill_stroke(ctx, hexc("#A9744F"), (0, 0, 0, 0.3), lw)
        rounded_rect(ctx, x - s * 0.85, y - s * 0.6, s * 1.7, s * 0.18, s * 0.08); fill_stroke(ctx, col(color or "sky"))
    elif kind == "tub":
        rounded_rect(ctx, x - s * 0.9, y - s * 0.6, s * 1.8, s * 0.6, s * 0.25); fill_stroke(ctx, hexc("#FFFFFF"), (0.5, 0.6, 0.75, 1), lw)
        for i in range(9):
            bx = x - s * 0.8 + i * s * 0.2
            ctx.arc(bx, y - s * 0.6 + math.sin(t * 3 + i) * s * 0.02, s * 0.12, 0, TAU)
        ctx.set_source_rgba(0.9, 0.97, 1, 1); ctx.fill()


def draw_prop(ctx, kind, x, y, s, t, color="red", extra=None):
    import draw_more
    import faces
    ctx.new_path()  # never connect to a leftover text/path point
    if kind in faces.NEW:
        faces.NEW[kind](ctx, x, y, s, t, color, extra); return
    if not draw_more.draw(ctx, kind, x, y, s, t, color, extra):
        _draw_prop_base(ctx, kind, x, y, s, t, color, extra)
    ctx.new_path()
    faces.on_prop(ctx, kind, x, y, s, t, extra)  # every object is a little cartoon friend


def draw_sun(ctx, x, y, r, t, face=True):
    ctx.save(); ctx.translate(x, y); ctx.rotate(t * 0.3)
    for i in range(12):
        ctx.rotate(TAU / 12)
        ctx.move_to(r * 1.15, -r * 0.12); ctx.line_to(r * 1.55, 0); ctx.line_to(r * 1.15, r * 0.12); ctx.close_path()
        ctx.set_source_rgba(*hexc("#FFC93C")); ctx.fill()
    ctx.restore()
    ctx.arc(x, y, r, 0, TAU); fill_stroke(ctx, hexc("#FFE066"), hexc("#FFB703"), r * 0.06)
    if face:
        for dx in (-0.3, 0.3):
            ctx.arc(x + dx * r, y - 0.1 * r, r * 0.08, 0, TAU); ctx.set_source_rgba(*EYE_DARK); ctx.fill()
            ellipse(ctx, x + dx * r * 1.6, y + 0.15 * r, r * 0.12, r * 0.08); ctx.set_source_rgba(*CHEEK); ctx.fill()
        ctx.set_source_rgba(*EYE_DARK); ctx.set_line_width(r * 0.06); ctx.arc(x, y + 0.05 * r, r * 0.3, 0.2 * math.pi, 0.8 * math.pi); ctx.stroke()


# =================================================================== backgrounds
def _grad(ctx, W, H, top, bottom):
    g = cairo.LinearGradient(0, 0, 0, H); g.add_color_stop_rgba(0, *hexc(top)); g.add_color_stop_rgba(1, *hexc(bottom))
    ctx.rectangle(0, 0, W, H); ctx.set_source(g); ctx.fill()


def _hills(ctx, W, H, base_y, color, amp, freq, phase):
    ctx.move_to(0, H)
    for i in range(0, 101):
        x = W * i / 100
        y = base_y - amp * (0.6 + 0.4 * math.sin(freq * i / 100 * TAU + phase))
        ctx.line_to(x, y)
    ctx.line_to(W, H); ctx.close_path(); ctx.set_source_rgba(*hexc(color)); ctx.fill()


class Background:
    """Static layer cached as a surface, animated layer drawn per frame."""

    def __init__(self, kind, W, H, seed=3):
        self.kind, self.W, self.H = kind, W, H
        self.ground = H * (0.74 if H > W else 0.84)
        self.rng = random.Random(seed)
        self.surf = cairo.ImageSurface(cairo.FORMAT_RGB24, W, H)
        ctx = cairo.Context(self.surf)
        u = min(W, H)
        self.u = u
        g = self.ground
        k = kind
        self.flowers = []
        if k in ("meadow", "park", "party_outdoor"):
            _grad(ctx, W, H, "#7EC8FF", "#DFF3FF")
            _hills(ctx, W, H, g - u * 0.22, "#8BDB82", u * 0.12, 1.3, 0.5)
            _hills(ctx, W, H, g - u * 0.08, "#6CCB64", u * 0.08, 2.1, 2.0)
            ctx.rectangle(0, g - u * 0.03, W, H); ctx.set_source_rgba(*hexc("#5DBB56")); ctx.fill()
            for i in range(int(W / u * 14)):
                fx, fy = self.rng.uniform(0, W), self.rng.uniform(g + u * 0.0, H)
                self.flowers.append((fx, fy, self.rng.choice(["pink", "yellow", "white", "purple"])))
            for fx, fy, c in self.flowers:
                for j in range(5):
                    a = j * TAU / 5
                    ctx.arc(fx + math.cos(a) * u * 0.012, fy + math.sin(a) * u * 0.012, u * 0.01, 0, TAU)
                ctx.set_source_rgba(*col(c)); ctx.fill()
                ctx.arc(fx, fy, u * 0.007, 0, TAU); ctx.set_source_rgba(*hexc("#FFB703")); ctx.fill()
        elif k == "night":
            _grad(ctx, W, H, "#1B1F5E", "#5B4BA8")
            self.stars = [(self.rng.uniform(0, W), self.rng.uniform(0, g * 0.7), self.rng.uniform(0.5, 1.2), self.rng.uniform(0, 6)) for _ in range(int(60 * W / u))]
            _hills(ctx, W, H, g - u * 0.18, "#2E3B7A", u * 0.1, 1.2, 1.0)
            _hills(ctx, W, H, g - u * 0.06, "#27406B", u * 0.06, 2.0, 0.3)
            ctx.rectangle(0, g - u * 0.02, W, H); ctx.set_source_rgba(*hexc("#234A5E")); ctx.fill()
            # moon
            mx, my, mr = W * 0.78, H * 0.16, u * 0.08
            ctx.arc(mx, my, mr * 1.6, 0, TAU); ctx.set_source_rgba(1, 1, 0.8, 0.12); ctx.fill()
            ctx.arc(mx, my, mr, 0, TAU); ctx.set_source_rgba(*hexc("#FFF4C2")); ctx.fill()
            ctx.arc(mx + mr * 0.45, my - mr * 0.2, mr * 0.85, 0, TAU); ctx.set_source_rgba(*hexc("#2A2E70")); ctx.fill()
        elif k == "beach":
            _grad(ctx, W, H, "#5EC8FF", "#E8F8FF")
            ctx.rectangle(0, g - u * 0.2, W, u * 0.2); ctx.set_source_rgba(*hexc("#2E9CDB")); ctx.fill()
            ctx.rectangle(0, g - u * 0.02, W, H); ctx.set_source_rgba(*hexc("#F7DC9C")); ctx.fill()
            for i in range(int(W / u * 20)):
                ctx.arc(self.rng.uniform(0, W), self.rng.uniform(g, H), u * 0.004, 0, TAU)
            ctx.set_source_rgba(0.8, 0.65, 0.4, 0.6); ctx.fill()
        elif k == "rain":
            _grad(ctx, W, H, "#7D8FA6", "#C9D3DE")
            _hills(ctx, W, H, g - u * 0.15, "#6FA86A", u * 0.1, 1.4, 0.2)
            ctx.rectangle(0, g - u * 0.02, W, H); ctx.set_source_rgba(*hexc("#5E9E58")); ctx.fill()
            for i in range(3):
                ellipse(ctx, W * (0.2 + 0.3 * i), g + u * 0.07, u * 0.12, u * 0.025); ctx.set_source_rgba(0.6, 0.75, 0.95, 0.8); ctx.fill()
        elif k == "snow":
            _grad(ctx, W, H, "#9FCBFF", "#EAF4FF")
            _hills(ctx, W, H, g - u * 0.2, "#FFFFFF", u * 0.12, 1.2, 0.8)
            for i in range(int(W / u * 4)):
                tx = self.rng.uniform(0, W); ty = g - u * 0.12 + self.rng.uniform(-u * 0.04, u * 0.04); ts = u * self.rng.uniform(0.1, 0.18)
                for lvl in range(3):
                    w = ts * (0.5 - lvl * 0.12); yy = ty - lvl * ts * 0.28
                    ctx.move_to(tx - w, yy); ctx.line_to(tx + w, yy); ctx.line_to(tx, yy - ts * 0.45); ctx.close_path()
                    ctx.set_source_rgba(*hexc("#2F8F5B")); ctx.fill()
                ctx.rectangle(tx - ts * 0.05, ty, ts * 0.1, ts * 0.12); ctx.set_source_rgba(*hexc("#7A4E2D")); ctx.fill()
            ctx.rectangle(0, g - u * 0.03, W, H); ctx.set_source_rgba(*hexc("#F4F9FF")); ctx.fill()
        elif k in ("room", "bedroom", "party", "bathroom"):
            wall = {"room": "#FFE8C7", "bedroom": "#CFE0FF", "party": "#FFD6E8", "bathroom": "#D8F3FF"}[k]
            _grad(ctx, W, H, wall, "#FFFFFF")
            if k == "bathroom":
                ts = u * 0.08
                ctx.set_source_rgba(1, 1, 1, 0.6); ctx.set_line_width(u * 0.004)
                for xx in range(0, W + 1, int(ts)):
                    ctx.move_to(xx, 0); ctx.line_to(xx, g); ctx.stroke()
                for yy in range(0, int(g), int(ts)):
                    ctx.move_to(0, yy); ctx.line_to(W, yy); ctx.stroke()
            else:
                # window
                wx, wy, ww, wh = W * 0.62, H * 0.12, u * 0.32, u * 0.26
                rounded_rect(ctx, wx, wy, ww, wh, u * 0.02); ctx.set_source_rgba(*hexc("#FFFFFF")); ctx.fill()
                sky = "#22265E" if k == "bedroom" else "#8FD3FF"
                ctx.rectangle(wx + u * 0.015, wy + u * 0.015, ww - u * 0.03, wh - u * 0.03); ctx.set_source_rgba(*hexc(sky)); ctx.fill()
                ctx.rectangle(wx + ww / 2 - u * 0.007, wy, u * 0.014, wh); ctx.rectangle(wx, wy + wh / 2 - u * 0.007, ww, u * 0.014)
                ctx.set_source_rgba(1, 1, 1, 1); ctx.fill()
                if k == "bedroom":
                    ctx.arc(wx + ww * 0.7, wy + wh * 0.3, u * 0.03, 0, TAU); ctx.set_source_rgba(*hexc("#FFF4C2")); ctx.fill()
            floor = {"room": "#D9A66B", "bedroom": "#9FB4E0", "party": "#E8A0C0", "bathroom": "#A8D8EA"}[k]
            ctx.rectangle(0, g - u * 0.03, W, H); ctx.set_source_rgba(*hexc(floor)); ctx.fill()
            ctx.set_source_rgba(0, 0, 0, 0.06); ctx.set_line_width(u * 0.004)
            for xx in range(0, W, int(u * 0.12)):
                ctx.move_to(xx, g - u * 0.03); ctx.line_to(xx, H); ctx.stroke()
            if k != "bathroom":
                ellipse(ctx, W * 0.5, g + (H - g) * 0.45, W * 0.32, (H - g) * 0.3); ctx.set_source_rgba(1, 1, 1, 0.35); ctx.fill()
            if k == "party":
                cols = ["red", "yellow", "blue", "green", "purple", "orange"]
                n = int(W / (u * 0.07))
                for i in range(n):
                    x0 = i * W / n
                    sag = math.sin(i / n * math.pi) * u * 0.06
                    ctx.move_to(x0, u * 0.05 + sag); ctx.line_to(x0 + W / n, u * 0.05 + sag); ctx.line_to(x0 + W / n / 2, u * 0.12 + sag); ctx.close_path()
                    ctx.set_source_rgba(*col(cols[i % len(cols)])); ctx.fill()
        elif k in places.PLACES:  # kitchen, living, street, garden, jungle, school (studio/places.py)
            places.draw_place(ctx, k, W, H, g, u, self.rng)
        else:  # fallback plain
            _grad(ctx, W, H, "#BDE6FF", "#FFFFFF")
            ctx.rectangle(0, g - u * 0.03, W, H); ctx.set_source_rgba(*hexc("#7ED67A")); ctx.fill()
        self.clouds = [(self.rng.uniform(0, W), self.rng.uniform(H * 0.06, H * 0.32), self.rng.uniform(0.12, 0.22) * u, self.rng.uniform(0.01, 0.03)) for _ in range(4)]
        self.drops = [(self.rng.uniform(0, W), self.rng.uniform(0, H), self.rng.uniform(0.8, 1.2)) for _ in range(int(120 * W / u))]
        self.flakes = [(self.rng.uniform(0, W), self.rng.uniform(0, H), self.rng.uniform(0.5, 1.2), self.rng.uniform(0, 6)) for _ in range(int(90 * W / u))]
        self.flies = [(self.rng.uniform(0, W), self.rng.uniform(H * 0.3, g), self.rng.uniform(0, 6)) for _ in range(14)]

    def draw(self, ctx, t):
        W, H, u, g = self.W, self.H, self.u, self.ground
        ctx.set_source_surface(self.surf, 0, 0); ctx.paint()
        k = self.kind
        if k in ("meadow", "park", "beach", "snow", "party_outdoor", "rain") + places.OUTDOOR:
            for (cx, cy, cs, sp) in self.clouds:
                x = (cx + t * sp * W) % (W + cs * 2) - cs
                draw_prop(ctx, "cloud", x, cy, cs, t, "#D9DEE6" if k == "rain" else "white")
        if k in ("meadow", "park", "beach", "snow", "party_outdoor") + places.OUTDOOR:
            draw_sun(ctx, W * (0.85 if W > H else 0.8), H * 0.1, u * 0.07, t, face=False)
        if k in ("meadow", "park"):  # two friendly trees that sway, blink and smile
            import faces
            th = u * (0.36 if W > H else 0.26)
            for tx in ((0.035, 0.965) if W > H else (0.02, 0.98)):
                faces.draw_tree(ctx, W * tx, g - u * 0.02, th, t)
        if k == "beach":
            for i in range(3):
                ctx.move_to(0, g - u * 0.2 + i * u * 0.06)
                for j in range(0, 61):
                    x = W * j / 60
                    ctx.line_to(x, g - u * 0.2 + i * u * 0.06 + math.sin(j * 0.6 + t * 2 + i) * u * 0.01)
                ctx.set_source_rgba(1, 1, 1, 0.5); ctx.set_line_width(u * 0.006); ctx.stroke()
        if k == "night":
            for (sx, sy, sz, ph) in self.stars:
                a = 0.5 + 0.5 * math.sin(t * 3 + ph)
                star_path(ctx, sx, sy, u * 0.008 * sz * (0.7 + 0.5 * a)); ctx.set_source_rgba(1, 1, 0.85, 0.4 + 0.6 * a); ctx.fill()
            for (fx, fy, ph) in self.flies:
                x = fx + math.sin(t * 0.7 + ph) * u * 0.05; y = fy + math.cos(t * 0.9 + ph) * u * 0.03
                a = 0.5 + 0.5 * math.sin(t * 4 + ph)
                ctx.arc(x, y, u * 0.008, 0, TAU); ctx.set_source_rgba(1, 1, 0.5, 0.3 + 0.7 * a); ctx.fill()
        if k == "rain":
            ctx.set_line_width(u * 0.003); ctx.set_source_rgba(0.85, 0.92, 1, 0.7)
            for (dx, dy, sp) in self.drops:
                y = (dy + t * H * 1.2 * sp) % H; x = dx - (y / H) * u * 0.03
                ctx.move_to(x, y); ctx.line_to(x - u * 0.006, y + u * 0.03)
            ctx.stroke()
        if k == "snow":
            for (fx, fy, sz, ph) in self.flakes:
                y = (fy + t * H * 0.08 * sz) % H; x = fx + math.sin(t + ph) * u * 0.02
                ctx.arc(x, y, u * 0.006 * sz, 0, TAU); ctx.set_source_rgba(1, 1, 1, 0.9); ctx.fill()


import places  # noqa: E402  (more places; imported last because it uses the helpers above)
