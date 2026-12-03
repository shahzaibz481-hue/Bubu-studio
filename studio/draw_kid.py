"""Human toddler characters (chibi style: big head, small body) for Bubu Toons.
Look keys: skin, hair, hair_color, shirt, pants, shoes, acc (bow/cap/clip/none), dress (bool), eyes ('big'), freckles."""
import math

import cairo

from draw import CHEEK, EYE_DARK, TAU, _eye, _mouth, _shadow, ellipse, fill_stroke, hexc, rounded_rect


def _limb(ctx, x0, y0, x1, y1, w, color, outline):
    ctx.set_line_cap(cairo.LINE_CAP_ROUND)
    ctx.set_source_rgba(*outline); ctx.set_line_width(w * 1.35); ctx.move_to(x0, y0); ctx.line_to(x1, y1); ctx.stroke()
    ctx.set_source_rgba(*color); ctx.set_line_width(w); ctx.move_to(x0, y0); ctx.line_to(x1, y1); ctx.stroke()


def _hair_back(ctx, look, hx, hy, hr, s, wob, hc, out, lw):
    h = look.get("hair")
    if h in ("ponytail", "pigtails", "long"):
        if h == "long":
            rounded_rect(ctx, hx - hr * 1.02, hy - hr * 0.2, hr * 2.04, hr * 1.35, hr * 0.5); fill_stroke(ctx, hc, out, lw)
        elif h == "ponytail":
            ctx.save(); ctx.translate(hx - hr * 0.95, hy - hr * 0.2); ctx.rotate(0.5 + wob * 0.3)
            ellipse(ctx, 0, hr * 0.45, hr * 0.28, hr * 0.55); fill_stroke(ctx, hc, out, lw); ctx.restore()
        else:
            for side in (-1, 1):
                ctx.save(); ctx.translate(hx + side * hr * 0.98, hy - hr * 0.05); ctx.rotate(side * (0.3 + wob * 0.25))
                ellipse(ctx, side * hr * 0.1, hr * 0.35, hr * 0.24, hr * 0.42); fill_stroke(ctx, hc, out, lw); ctx.restore()
    if h == "hijab":
        ellipse(ctx, hx, hy + hr * 0.15, hr * 1.18, hr * 1.22); fill_stroke(ctx, hexc(look.get("hijab", "#7CC8FF")), out, lw)
        ctx.move_to(hx - hr * 1.05, hy + hr * 0.6); ctx.curve_to(hx - hr * 0.6, hy + hr * 1.55, hx + hr * 0.6, hy + hr * 1.55, hx + hr * 1.05, hy + hr * 0.6)
        ctx.close_path(); fill_stroke(ctx, hexc(look.get("hijab", "#7CC8FF")), out, lw)


def _hair_front(ctx, look, hx, hy, hr, s, wob, hc, out, lw):
    h = look.get("hair")
    if h == "hijab":
        return
    # cap of hair on top of the head
    ctx.save(); ellipse(ctx, hx, hy, hr * 1.04, hr * 1.04); ctx.clip()
    ctx.new_path()
    if h in ("short", "spiky", "curly", "buzz"):
        ctx.arc(hx, hy + hr * 0.05, hr * 1.1, math.pi * 1.0, math.pi * 2.0)
        ctx.line_to(hx + hr * 1.1, hy - hr * 0.2)
        ctx.curve_to(hx + hr * 0.5, hy - hr * 0.42, hx - hr * 0.2, hy - hr * 0.2, hx - hr * 1.1, hy - hr * 0.15)
    else:  # girls' fringe / bob
        ctx.arc(hx, hy + hr * 0.05, hr * 1.1, math.pi * 1.0, math.pi * 2.0)
        ctx.line_to(hx + hr * 1.1, hy + (hr * 0.25 if h == "bob" else -hr * 0.05))
        ctx.curve_to(hx + hr * 0.4, hy - hr * 0.35, hx - hr * 0.4, hy - hr * 0.35, hx - hr * 1.1, hy + (hr * 0.25 if h == "bob" else -hr * 0.05))
    ctx.close_path(); ctx.set_source_rgba(*hc); ctx.fill(); ctx.restore()
    ctx.new_path()
    if h == "spiky":
        for k in range(-2, 3):
            ctx.move_to(hx + k * hr * 0.3 - hr * 0.16, hy - hr * 0.88); ctx.line_to(hx + k * hr * 0.32 + wob * hr * 0.05, hy - hr * 1.22)
            ctx.line_to(hx + k * hr * 0.3 + hr * 0.16, hy - hr * 0.88); ctx.close_path()
        ctx.set_source_rgba(*hc); ctx.fill()
    elif h == "curly":
        for k in range(7):
            a = math.pi * (1.05 + k * 0.15)
            ctx.arc(hx + math.cos(a) * hr * 0.98, hy + math.sin(a) * hr * 0.98, hr * 0.22, 0, TAU); ctx.set_source_rgba(*hc); ctx.fill()
    elif h == "bun":
        ctx.arc(hx, hy - hr * 1.05, hr * 0.32, 0, TAU); fill_stroke(ctx, hc, out, lw)
    elif h == "short":  # little curl on top
        ctx.set_source_rgba(*hc); ctx.set_line_width(hr * 0.1); ctx.set_line_cap(cairo.LINE_CAP_ROUND)
        ctx.arc(hx + hr * 0.08, hy - hr * 1.08, hr * 0.13, math.pi * 0.2 + wob, math.pi * 1.6 + wob); ctx.stroke()
    # outline of the head over the hair edge
    ellipse(ctx, hx, hy, hr, hr); ctx.set_source_rgba(*out); ctx.set_line_width(lw); ctx.stroke()


def draw_kid(ctx, x, ground, s, st, look):
    skin = hexc(look.get("skin", "#F2C9A0"))
    out = hexc(look.get("outline", "#5B3A29"))
    hc = hexc(look.get("hair_color", "#3B2A20"))
    shirt, pants, shoes = hexc(look.get("shirt", "#FF6F91")), hexc(look.get("pants", "#4A6FE3")), hexc(look.get("shoes", "#FFFFFF"))
    lw = s * 0.02
    wob = st.get("antenna", 0.0)
    lift = st.get("lift", 0.0)
    _shadow(ctx, x, ground, s * 0.9, lift)
    ctx.save()
    ctx.translate(x, ground - lift)
    ctx.rotate(st.get("tilt", 0.0))
    sx, sy = st.get("squash", (1.0, 1.0))
    ctx.scale(sx * st.get("facing", 1), sy)

    # legs + shoes
    step = st.get("step", 0.0)
    for side in (-1, 1):
        k = max(0, math.sin(step + (0 if side < 0 else math.pi)))
        fx, fy = side * s * 0.1, -s * 0.05 - k * s * 0.07
        _limb(ctx, side * s * 0.09, -s * 0.3, fx, fy - s * 0.03, s * 0.1, skin if look.get("dress") else pants, out)
        ellipse(ctx, fx + side * s * 0.02, fy, s * 0.085, s * 0.05); fill_stroke(ctx, shoes, out, lw * 0.8)

    # body (t-shirt, or a dress / kurta)
    by0, by1 = -s * 0.56, -s * 0.24
    if look.get("dress"):
        ctx.move_to(-s * 0.15, by0); ctx.line_to(s * 0.15, by0); ctx.line_to(s * 0.25, by1 + s * 0.03); ctx.line_to(-s * 0.25, by1 + s * 0.03); ctx.close_path()
    else:
        rounded_rect(ctx, -s * 0.18, by0, s * 0.36, by1 - by0, s * 0.08)
        rounded_rect(ctx, -s * 0.17, by1 - s * 0.06, s * 0.34, s * 0.12, s * 0.05)  # shorts
        fill_stroke(ctx, pants, out, lw)
        rounded_rect(ctx, -s * 0.18, by0, s * 0.36, (by1 - by0) * 0.8, s * 0.08)
    fill_stroke(ctx, shirt, out, lw)
    if look.get("pattern") == "star":
        from draw import star_path
        star_path(ctx, 0, by0 + s * 0.13, s * 0.06); ctx.set_source_rgba(1, 1, 1, 0.9); ctx.fill()
    elif look.get("pattern") == "stripe":
        ctx.save(); rounded_rect(ctx, -s * 0.18, by0, s * 0.36, (by1 - by0) * 0.8, s * 0.08); ctx.clip()
        ctx.set_source_rgba(1, 1, 1, 0.55)
        for yy in (0.08, 0.17):
            ctx.rectangle(-s * 0.2, by0 + s * yy, s * 0.4, s * 0.035); ctx.fill()
        ctx.restore()

    # arms (sleeve + hand)
    for side in (-1, 1):
        ang = st.get("arm_r" if side > 0 else "arm_l", 0.35)
        ax, ay = side * s * 0.16, by0 + s * 0.06
        ex, ey = ax + side * s * 0.2 * math.cos(ang), ay - s * 0.2 * math.sin(ang) + s * 0.08
        _limb(ctx, ax, ay, ex, ey, s * 0.075, skin, out)
        _limb(ctx, ax, ay, ax + (ex - ax) * 0.35, ay + (ey - ay) * 0.35, s * 0.09, shirt, out)
        ctx.arc(ex, ey, s * 0.045, 0, TAU); fill_stroke(ctx, skin, out, lw * 0.7)

    # head
    hx, hy, hr = 0.0, -s * 0.84, s * 0.31
    _hair_back(ctx, look, hx, hy, hr, s, wob, hc, out, lw)
    for side in (-1, 1):  # ears
        if look.get("hair") != "hijab":
            ellipse(ctx, side * hr * 0.98, hy + hr * 0.1, hr * 0.16, hr * 0.2); fill_stroke(ctx, skin, out, lw * 0.8)
    ellipse(ctx, hx, hy, hr, hr); fill_stroke(ctx, skin, out, lw)
    _hair_front(ctx, look, hx, hy, hr, s, wob, hc, out, lw)
    # face
    ey = hy + hr * 0.12
    for side in (-1, 1):
        _eye(ctx, side * hr * 0.36, ey, s * 0.068, s * 0.085, s, st)
        ellipse(ctx, side * hr * 0.62, ey + hr * 0.38, s * 0.05, s * 0.032); ctx.set_source_rgba(*CHEEK); ctx.fill()
        if st.get("mood") not in ("sleep", "laugh"):  # eyebrows
            ctx.set_source_rgba(*hc); ctx.set_line_width(s * 0.014); ctx.set_line_cap(cairo.LINE_CAP_ROUND)
            ctx.arc(side * hr * 0.36, ey - hr * 0.05, s * 0.06, math.pi * 1.25, math.pi * 1.75); ctx.stroke()
    if look.get("freckles"):
        for side in (-1, 1):
            for k in range(3):
                ctx.arc(side * hr * (0.45 + 0.08 * k), ey + hr * (0.3 + 0.05 * (k % 2)), s * 0.006, 0, TAU)
        ctx.set_source_rgba(*hexc("#B9785A")); ctx.fill()
    ellipse(ctx, 0, ey + hr * 0.3, s * 0.018, s * 0.013); ctx.set_source_rgba(*hexc(look.get("outline", "#5B3A29"), 0.5)); ctx.fill()
    _mouth(ctx, 0, ey + hr * 0.5, s * 0.13, s, st)

    # accessories
    acc, ac = look.get("acc"), hexc(look.get("acc_color", "#FFD43B"))
    if acc == "bow":
        ctx.save(); ctx.translate(hr * 0.55, hy - hr * 0.78); ctx.rotate(0.3 + wob * 0.15)
        for side in (-1, 1):
            ctx.move_to(0, 0); ctx.line_to(side * s * 0.09, -s * 0.055); ctx.line_to(side * s * 0.09, s * 0.055); ctx.close_path(); fill_stroke(ctx, ac, out, lw * 0.6)
        ctx.arc(0, 0, s * 0.025, 0, TAU); fill_stroke(ctx, ac, out, lw * 0.6); ctx.restore()
    elif acc == "cap":
        ctx.save()
        ctx.arc(hx, hy - hr * 0.25, hr * 1.02, math.pi, TAU); ctx.close_path(); fill_stroke(ctx, ac, out, lw)
        ellipse(ctx, hx + hr * 0.75, hy - hr * 0.25, hr * 0.55, hr * 0.12); fill_stroke(ctx, ac, out, lw * 0.8)
        ctx.arc(hx, hy - hr * 1.27, hr * 0.1, 0, TAU); ctx.set_source_rgba(1, 1, 1, 1); ctx.fill(); ctx.restore()
    elif acc == "clip":
        ctx.arc(-hr * 0.6, hy - hr * 0.6, s * 0.03, 0, TAU); fill_stroke(ctx, ac, out, lw * 0.6)
        ctx.arc(-hr * 0.45, hy - hr * 0.7, s * 0.03, 0, TAU); fill_stroke(ctx, ac, out, lw * 0.6)
    elif acc == "glasses":
        ctx.set_source_rgba(*ac); ctx.set_line_width(s * 0.016)
        for side in (-1, 1):
            ctx.arc(side * hr * 0.36, ey, s * 0.085, 0, TAU); ctx.stroke()
        ctx.move_to(-hr * 0.12, ey); ctx.line_to(hr * 0.12, ey); ctx.stroke()
    ctx.restore()
