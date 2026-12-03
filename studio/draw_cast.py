"""A whole family of Bubu Toons friends from one drawer: body shape, ears, face, top, pattern and
accessory come from a 'look' dict, so every video can have a different pair of characters.
All designs are our own simple baby-animal shapes (no other show's characters)."""
import math

import cairo

from draw import CHEEK, EYE_DARK, TAU, _eye, _mouth, _shadow, ellipse, fill_stroke, hexc, rounded_rect

SHAPES = {"round": (0.42, 0.44, -0.50), "tall": (0.36, 0.50, -0.56), "chubby": (0.48, 0.41, -0.46)}


def _arm(ctx, ax, ay, side, ang, s, body, outline, ln=0.2):
    ex, ey = ax + side * s * ln * math.cos(ang), ay - s * ln * math.sin(ang)
    ctx.set_line_cap(cairo.LINE_CAP_ROUND)
    ctx.set_source_rgba(*outline); ctx.set_line_width(s * 0.12); ctx.move_to(ax, ay); ctx.line_to(ex, ey); ctx.stroke()
    ctx.set_source_rgba(*body); ctx.set_line_width(s * 0.085); ctx.move_to(ax, ay); ctx.line_to(ex, ey); ctx.stroke()


def draw_buddy(ctx, x, ground, s, st, look):
    rx, ry, cy = SHAPES.get(look.get("shape", "round"), SHAPES["round"])
    rx, ry, cy = rx * s, ry * s, cy * s
    top = cy - ry
    body, outline = hexc(look["body"]), hexc(look["outline"])
    inner = hexc(look.get("ear_in", "#FF9CC2"))
    lw = s * 0.022
    wob = st.get("antenna", 0.0)
    lift = st.get("lift", 0.0)
    _shadow(ctx, x, ground, s * (rx / (0.42 * s)), lift)
    ctx.save()
    ctx.translate(x, ground - lift)
    ctx.rotate(st.get("tilt", 0.0))
    sx, sy = st.get("squash", (1.0, 1.0))
    ctx.scale(sx * st.get("facing", 1), sy)

    # feet
    step = st.get("step", 0.0)
    feet = hexc(look.get("feet", look["outline"]))
    for side in (-1, 1):
        fy = -s * 0.06 - max(0, math.sin(step + (0 if side < 0 else math.pi))) * s * 0.06
        if look.get("ears") == "frog":
            ellipse(ctx, side * s * 0.2, fy, s * 0.16, s * 0.06)
        else:
            rounded_rect(ctx, side * s * 0.18 - s * 0.1, fy - s * 0.07, s * 0.2, s * 0.13, s * 0.06)
        fill_stroke(ctx, feet, outline, lw * 0.8)

    # tail (behind)
    if look.get("tail") == "puff":
        ellipse(ctx, -rx * 0.95, cy + ry * 0.45, s * 0.09, s * 0.09); fill_stroke(ctx, hexc("#FFFFFF"), outline, lw * 0.7)
    elif look.get("tail") == "curl":
        ctx.set_source_rgba(*outline); ctx.set_line_width(s * 0.05); ctx.set_line_cap(cairo.LINE_CAP_ROUND)
        ctx.arc(-rx - s * 0.08, cy + ry * 0.3, s * 0.1, -0.2 * math.pi + wob * 0.3, 1.3 * math.pi + wob * 0.3); ctx.stroke()

    # arms
    for side in (-1, 1):
        _arm(ctx, side * rx * 0.9, cy + ry * 0.1, side, st.get("arm_r" if side > 0 else "arm_l", 0.35), s, body, outline)

    # ears behind the head
    ears = look.get("ears", "none")
    if ears == "bunny":
        for side in (-1, 1):
            ctx.save(); ctx.translate(side * s * 0.15, top + s * 0.06); ctx.rotate(side * 0.15 + wob * 0.25 * side)
            ellipse(ctx, 0, -s * 0.24, s * 0.085, s * 0.25); fill_stroke(ctx, body, outline, lw)
            ellipse(ctx, 0, -s * 0.24, s * 0.045, s * 0.18); ctx.set_source_rgba(*inner); ctx.fill(); ctx.restore()
    elif ears == "cat":
        for side in (-1, 1):
            bx = side * s * 0.2
            ctx.move_to(bx - side * s * 0.12, top + s * 0.1); ctx.line_to(bx + side * s * 0.05, top - s * 0.17 + wob * 0.02)
            ctx.line_to(bx + side * s * 0.14, top + s * 0.12); ctx.close_path(); fill_stroke(ctx, body, outline, lw)
            ctx.move_to(bx - side * s * 0.06, top + s * 0.08); ctx.line_to(bx + side * s * 0.04, top - s * 0.08)
            ctx.line_to(bx + side * s * 0.09, top + s * 0.09); ctx.close_path(); ctx.set_source_rgba(*inner); ctx.fill()
    elif ears in ("bear", "panda", "monkey"):
        dark = hexc(look.get("ear_color", look["outline"])) if ears == "panda" else body
        for side in (-1, 1):
            ex, ey = (side * (rx + s * 0.02), cy - ry * 0.2) if ears == "monkey" else (side * s * 0.26, top + s * 0.06)
            r = s * (0.11 if ears == "monkey" else 0.095)
            ellipse(ctx, ex, ey, r, r); fill_stroke(ctx, dark, outline, lw)
            ellipse(ctx, ex, ey, r * 0.55, r * 0.55); ctx.set_source_rgba(*inner); ctx.fill()
    elif ears == "elephant":
        for side in (-1, 1):
            ctx.save(); ctx.translate(side * rx * 0.85, cy - ry * 0.25); ctx.rotate(side * (0.15 + wob * 0.15))
            ellipse(ctx, side * s * 0.1, 0, s * 0.2, s * 0.24); fill_stroke(ctx, body, outline, lw)
            ellipse(ctx, side * s * 0.11, 0, s * 0.12, s * 0.16); ctx.set_source_rgba(*inner); ctx.fill(); ctx.restore()
    elif ears == "frog":
        for side in (-1, 1):
            ellipse(ctx, side * s * 0.17, top + s * 0.04, s * 0.13, s * 0.12); fill_stroke(ctx, body, outline, lw)

    # top: spikes / tuft / antenna
    tp = look.get("top")
    if tp == "spikes":
        for k in range(4):
            a = -0.55 + k * 0.37
            px, py = math.sin(a) * rx * 0.95, cy - math.cos(a) * ry * 0.98
            ctx.save(); ctx.translate(px, py); ctx.rotate(a)
            ctx.move_to(-s * 0.07, s * 0.02); ctx.line_to(0, -s * 0.13); ctx.line_to(s * 0.07, s * 0.02); ctx.close_path()
            fill_stroke(ctx, hexc(look.get("top_color", "#FFB347")), outline, lw * 0.8); ctx.restore()
    elif tp == "tuft":
        for k in (-1, 0, 1):
            ctx.save(); ctx.translate(k * s * 0.05, top + s * 0.02); ctx.rotate(k * 0.4 + wob * 0.2)
            ellipse(ctx, 0, -s * 0.07, s * 0.035, s * 0.08); fill_stroke(ctx, body, outline, lw * 0.7); ctx.restore()
    elif tp == "antenna":
        tipx, tipy = math.sin(wob) * s * 0.16, top - s * 0.3
        ctx.set_source_rgba(*outline); ctx.set_line_width(s * 0.03); ctx.set_line_cap(cairo.LINE_CAP_ROUND)
        ctx.move_to(0, top + s * 0.02); ctx.curve_to(0, top - s * 0.12, tipx * 0.4, top - s * 0.2, tipx, tipy); ctx.stroke()
        ctx.arc(tipx, tipy, s * 0.085, 0, TAU); fill_stroke(ctx, hexc(look.get("top_color", "#FF6FAE")), outline, lw * 0.8)

    # body
    ellipse(ctx, 0, cy, rx, ry); fill_stroke(ctx, body, outline, lw)
    pat = look.get("pattern")
    if pat:
        ctx.save(); ellipse(ctx, 0, cy, rx, ry); ctx.clip()
        ctx.set_source_rgba(*hexc(look.get("pattern_color", look["outline"]), 0.45))
        if pat == "spots":
            for px, py, pr in ((-0.25, 0.25, 0.09), (0.28, 0.05, 0.07), (0.18, 0.55, 0.06), (-0.3, -0.35, 0.06)):
                ellipse(ctx, px * rx / 0.42, cy + py * ry, pr * s, pr * s * 0.85); ctx.fill()
        elif pat == "stripes":
            for k in (-1, 0, 1):
                ctx.move_to(k * s * 0.16 - s * 0.04, top); ctx.line_to(k * s * 0.16, top + s * 0.16); ctx.line_to(k * s * 0.16 + s * 0.04, top)
                ctx.close_path(); ctx.fill()
            for side in (-1, 1):
                ctx.rectangle(side * rx - s * 0.06, cy + ry * 0.2, s * 0.12, s * 0.04); ctx.fill()
                ctx.rectangle(side * rx - s * 0.06, cy + ry * 0.45, s * 0.12, s * 0.04); ctx.fill()
        ctx.restore()
    if look.get("belly"):
        ellipse(ctx, 0, cy + ry * 0.32, rx * 0.6, ry * 0.5); ctx.set_source_rgba(*hexc(look["belly"])); ctx.fill()
    ellipse(ctx, -rx * 0.43, cy - ry * 0.64, s * 0.08, s * 0.05); ctx.set_source_rgba(1, 1, 1, 0.42); ctx.fill()

    if ears == "floppy":  # puppy ears hang in front of the head
        for side in (-1, 1):
            ctx.save(); ctx.translate(side * rx * 0.9, top + s * 0.12); ctx.rotate(side * (0.45 + wob * 0.2))
            ellipse(ctx, 0, s * 0.14, s * 0.1, s * 0.19); fill_stroke(ctx, hexc(look.get("ear_color", look["outline"])), outline, lw); ctx.restore()

    face = look.get("face")
    ey = cy - ry * 0.27
    if ears == "frog":
        ey = top + s * 0.04  # frog eyes sit on top
    if face == "panda":
        for side in (-1, 1):
            ctx.save(); ctx.translate(side * s * 0.15, ey + s * 0.01); ctx.rotate(side * -0.4)
            ellipse(ctx, 0, 0, s * 0.14, s * 0.17); ctx.set_source_rgba(*hexc(look.get("patch_color", "#6A6A82"))); ctx.fill(); ctx.restore()
    if face == "monkey":
        ellipse(ctx, 0, cy - ry * 0.05, rx * 0.7, ry * 0.58); ctx.set_source_rgba(*hexc(look.get("belly", "#F7D9B5"))); ctx.fill()
    for side in (-1, 1):
        _eye(ctx, side * s * 0.15, ey, s * 0.1, s * 0.12, s, st)
        ellipse(ctx, side * rx * 0.68, cy + ry * 0.05, s * 0.07, s * 0.045); ctx.set_source_rgba(*CHEEK); ctx.fill()
    my = cy + ry * 0.14
    if face == "beak":
        ctx.move_to(-s * 0.09, my - s * 0.04); ctx.line_to(s * 0.09, my - s * 0.04); ctx.line_to(0, my + s * 0.06 + st.get("mouth", 0) * s * 0.05)
        ctx.close_path(); fill_stroke(ctx, hexc("#FF9F1C"), hexc("#C46A00"), lw * 0.8)
    elif face == "trunk":
        ctx.set_line_cap(cairo.LINE_CAP_ROUND)
        tx = math.sin(wob) * s * 0.05
        for w, c in ((s * 0.13, outline), (s * 0.095, body)):
            ctx.set_source_rgba(*c); ctx.set_line_width(w)
            ctx.move_to(0, cy - ry * 0.05); ctx.curve_to(0, my + s * 0.12, tx + s * 0.05, my + s * 0.2, tx + s * 0.13, my + s * 0.1); ctx.stroke()
        _mouth(ctx, -s * 0.1, my + s * 0.06, s * 0.12, s, st)
    elif face in ("snout", "muzzle"):
        snc = hexc(look.get("snout_color", look.get("belly") or "#FFFFFF"))
        ellipse(ctx, 0, my - s * 0.02, s * 0.2, s * 0.13); fill_stroke(ctx, snc, outline, lw * 0.7)
        ellipse(ctx, 0, my - s * 0.08, s * 0.06, s * 0.04); ctx.set_source_rgba(*EYE_DARK); ctx.fill()
        _mouth(ctx, 0, my + s * 0.02, s * 0.14, s, st)
    else:
        _mouth(ctx, 0, my, s * 0.2, s, st)

    # accessories
    acc, ac = look.get("acc"), hexc(look.get("acc_color", "#FFD43B"))
    acd = hexc(look.get("acc_color", "#FFD43B"), 1.0)
    if acc == "bow":
        ctx.save(); ctx.translate(s * 0.14, top + s * 0.05); ctx.rotate(0.25 + wob * 0.15)
        for side in (-1, 1):
            ctx.move_to(0, 0); ctx.line_to(side * s * 0.13, -s * 0.08); ctx.line_to(side * s * 0.13, s * 0.08); ctx.close_path()
            fill_stroke(ctx, ac, outline, lw * 0.6)
        ctx.arc(0, 0, s * 0.04, 0, TAU); fill_stroke(ctx, acd, outline, lw * 0.6); ctx.restore()
    elif acc == "cap":
        ctx.save(); ctx.translate(0, top + s * 0.07)
        ctx.arc(0, 0, s * 0.2, math.pi, TAU); ctx.close_path(); fill_stroke(ctx, ac, outline, lw * 0.8)
        ellipse(ctx, s * 0.17, 0, s * 0.14, s * 0.035); fill_stroke(ctx, ac, outline, lw * 0.7)
        ctx.arc(0, -s * 0.2, s * 0.035, 0, TAU); ctx.set_source_rgba(1, 1, 1, 1); ctx.fill(); ctx.restore()
    elif acc == "scarf":
        ctx.save(); ellipse(ctx, 0, cy, rx * 1.02, ry * 1.02); ctx.clip()
        ctx.rectangle(-rx * 1.1, cy + ry * 0.28, rx * 2.2, s * 0.08); ctx.set_source_rgba(*ac); ctx.fill(); ctx.restore()
        rounded_rect(ctx, rx * 0.35, cy + ry * 0.3, s * 0.07, s * 0.2, s * 0.03); fill_stroke(ctx, ac, outline, lw * 0.6)
    elif acc == "flower":
        fx, fy = -s * 0.2, top + s * 0.08
        for k in range(5):
            a = k * TAU / 5 + wob * 0.2
            ellipse(ctx, fx + math.cos(a) * s * 0.05, fy + math.sin(a) * s * 0.05, s * 0.04, s * 0.04); ctx.set_source_rgba(*ac); ctx.fill()
        ctx.arc(fx, fy, s * 0.03, 0, TAU); ctx.set_source_rgba(*hexc("#FFD43B")); ctx.fill()
    elif acc == "glasses":
        ctx.set_source_rgba(*ac); ctx.set_line_width(s * 0.022)
        for side in (-1, 1):
            ctx.arc(side * s * 0.15, ey, s * 0.13, 0, TAU); ctx.stroke()
        ctx.move_to(-s * 0.03, ey); ctx.line_to(s * 0.03, ey); ctx.stroke()
    elif acc == "bandana":
        ctx.move_to(-rx * 0.7, cy + ry * 0.35); ctx.line_to(rx * 0.7, cy + ry * 0.35); ctx.line_to(0, cy + ry * 0.75); ctx.close_path()
        fill_stroke(ctx, ac, outline, lw * 0.6)
    ctx.restore()
