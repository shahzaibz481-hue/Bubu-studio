"""Human characters for Bubu Toons: children (about 4 heads tall) and grown-ups (about 5.5 heads tall).
Look keys: skin, hair, hair_color, shirt, pants, shoes, acc (bow/cap/clip/none), dress (bool), eyes ('big'), freckles."""
import math

import cairo

from draw import CHEEK, EYE_DARK, TAU, _eye, _mouth, _shadow, ellipse, fill_stroke, hexc, rounded_rect


def _limb(ctx, x0, y0, x1, y1, w, color, outline):
    ctx.set_line_cap(cairo.LINE_CAP_ROUND)
    ctx.set_source_rgba(*outline); ctx.set_line_width(w * 1.35); ctx.move_to(x0, y0); ctx.line_to(x1, y1); ctx.stroke()
    ctx.set_source_rgba(*color); ctx.set_line_width(w); ctx.move_to(x0, y0); ctx.line_to(x1, y1); ctx.stroke()
    # round 3D look: a soft light stripe on the upper-left side of the limb, a shadow on the other side
    L = math.hypot(x1 - x0, y1 - y0) or 1.0
    nx, ny = -(y1 - y0) / L, (x1 - x0) / L
    if nx + ny > 0:
        nx, ny = -nx, -ny
    for k, a, ww in ((0.22, (1, 1, 1, 0.28), 0.3), (-0.3, (0, 0, 0.05, 0.18), 0.28)):
        ctx.set_source_rgba(*a); ctx.set_line_width(w * ww)
        ctx.move_to(x0 + nx * w * k, y0 + ny * w * k); ctx.line_to(x1 + nx * w * k, y1 + ny * w * k); ctx.stroke()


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


def _leg(ctx, hip_x, hip_y, ln, swing, bend, w, color, out, shoe, side, s, lw):
    """A leg with a knee: thigh swings by `swing` (rad), the shin bends back by `bend`. Returns the foot point."""
    kx, ky = hip_x + math.sin(swing) * ln * 0.5, hip_y + math.cos(swing) * ln * 0.5
    fa = swing - bend
    fx, fy = kx + math.sin(fa) * ln * 0.5, ky + math.cos(fa) * ln * 0.5
    _limb(ctx, hip_x, hip_y, kx, ky, w, color, out)
    _limb(ctx, kx, ky, fx, fy, w * 0.9, color, out)
    ellipse(ctx, fx + s * 0.035, fy + s * 0.012, s * 0.075, s * 0.04); fill_stroke(ctx, shoe, out, lw * 0.8)
    return fx, fy


def _arm2(ctx, sx_, sy_, side, ang, ln, w, skin, sleeve, out, lw, s, sleeve_len=0.45):
    """A two-part arm hanging from the shoulder. ang is the engine's arm value: 0.35 = relaxed (hangs down),
    bigger = raised. The elbow bends a little, like a real arm."""
    a = ang - 1.55  # 0.35 -> about -1.2 rad: hanging down along the body
    ex, ey = sx_ + side * math.cos(a) * ln * 0.5, sy_ - math.sin(a) * ln * 0.5
    a2 = a + (0.12 if ang < 0.6 else 0.4)  # relaxed: almost straight; raised: elbow bends
    hx, hy = ex + side * math.cos(a2) * ln * 0.5, ey - math.sin(a2) * ln * 0.5
    _limb(ctx, sx_, sy_, ex, ey, w, skin, out)
    _limb(ctx, ex, ey, hx, hy, w * 0.9, skin, out)
    _limb(ctx, sx_, sy_, sx_ + (ex - sx_) * sleeve_len * 2, sy_ + (ey - sy_) * sleeve_len * 2, w * 1.25, sleeve, out)
    ctx.arc(hx, hy, w * 0.62, 0, TAU); fill_stroke(ctx, skin, out, lw * 0.7)


def draw_kid(ctx, x, ground, s, st, look):
    """A child of about 6-8 with human proportions (about 4 heads tall): knees, elbows, neck, long legs.
    Pose keys are the same as before, so every action in the engine still works."""
    skin = hexc(look.get("skin", "#F2C9A0"))
    out = hexc(look.get("outline", "#5B3A29"))
    hc = hexc(look.get("hair_color", "#3B2A20"))
    shirt, pants, shoes = hexc(look.get("shirt", "#FF6F91")), hexc(look.get("pants", "#4A6FE3")), hexc(look.get("shoes", "#FFFFFF"))
    dress = look.get("dress")
    lw = s * 0.016
    wob = st.get("antenna", 0.0) * 0.5
    lift = st.get("lift", 0.0) * 0.55  # people do not bounce like rubber balls
    _shadow(ctx, x, ground, s * 0.8, lift)
    ctx.save()
    ctx.translate(x, ground - lift)
    ctx.rotate(st.get("tilt", 0.0) * 0.5)
    sx, sy = st.get("squash", (1.0, 1.0))
    ctx.scale(st.get("facing", 1) * (1 + (sx - 1) * 0.25), 1 + (sy - 1) * 0.25)

    hip_y, leg_ln = -s * 0.66, s * 0.64
    sh_y = -s * 1.1
    # legs: a walking stride with knees
    step = st.get("step", 0.0)
    walking = abs(step) > 1e-6
    legc = (hexc(look.get("leggings", "#FFFFFF")) if look.get("leggings") else skin) if dress else pants
    for side in (-1, 1):
        ph = step + (0 if side < 0 else math.pi)
        swing = math.sin(ph) * 0.38 if walking else side * 0.04
        bend = max(0.0, math.cos(ph)) * 0.55 if walking else 0.0
        _leg(ctx, side * s * 0.07, hip_y, leg_ln, swing, bend, s * 0.095, legc, out, shoes, side, s, lw)

    # body
    if dress:  # frock to the knees
        ctx.move_to(-s * 0.13, sh_y); ctx.line_to(s * 0.13, sh_y)
        ctx.curve_to(s * 0.15, sh_y + s * 0.25, s * 0.2, hip_y, s * 0.27, -s * 0.36)
        ctx.curve_to(s * 0.1, -s * 0.32, -s * 0.1, -s * 0.32, -s * 0.27, -s * 0.36)
        ctx.curve_to(-s * 0.2, hip_y, -s * 0.15, sh_y + s * 0.25, -s * 0.13, sh_y); ctx.close_path()
        fill_stroke(ctx, shirt, out, lw)
        ctx.set_source_rgba(1, 1, 1, 0.35); ctx.set_line_width(s * 0.02)
        ctx.move_to(-s * 0.15, sh_y + s * 0.3); ctx.line_to(s * 0.15, sh_y + s * 0.3); ctx.stroke()  # waist band
    else:
        rounded_rect(ctx, -s * 0.15, hip_y - s * 0.08, s * 0.3, s * 0.16, s * 0.04); fill_stroke(ctx, pants, out, lw)  # waist of the trousers
        ctx.move_to(-s * 0.15, sh_y); ctx.line_to(s * 0.15, sh_y)
        ctx.curve_to(s * 0.17, sh_y + s * 0.15, s * 0.16, hip_y - s * 0.1, s * 0.16, hip_y + s * 0.02)
        ctx.line_to(-s * 0.16, hip_y + s * 0.02)
        ctx.curve_to(-s * 0.16, hip_y - s * 0.1, -s * 0.17, sh_y + s * 0.15, -s * 0.15, sh_y); ctx.close_path()
        fill_stroke(ctx, shirt, out, lw)
    if look.get("pattern") == "star":
        from draw import star_path
        star_path(ctx, 0, sh_y + s * 0.17, s * 0.05); ctx.set_source_rgba(1, 1, 1, 0.9); ctx.fill()
    elif look.get("pattern") == "stripe":
        ctx.set_source_rgba(1, 1, 1, 0.5)
        for yy in (0.12, 0.22):
            ctx.rectangle(-s * 0.15, sh_y + s * yy, s * 0.3, s * 0.03); ctx.fill()
    # collar
    ctx.move_to(-s * 0.05, sh_y); ctx.line_to(0, sh_y + s * 0.05); ctx.line_to(s * 0.05, sh_y)
    ctx.set_source_rgba(*out); ctx.set_line_width(lw * 0.8); ctx.stroke()

    # arms
    for side in (-1, 1):
        ang = st.get("arm_r" if side > 0 else "arm_l", 0.35)
        _arm2(ctx, side * s * 0.15, sh_y + s * 0.04, side, ang, s * 0.5, s * 0.07, skin, shirt, out, lw, s)

    # neck + head (smaller than before: a child, not a baby)
    hr = s * 0.2
    hx, hy = 0.0, sh_y - s * 0.035 - hr * 0.95
    rounded_rect(ctx, -s * 0.045, sh_y - s * 0.07, s * 0.09, s * 0.09, s * 0.02); fill_stroke(ctx, skin, out, lw * 0.6)
    _hair_back(ctx, look, hx, hy, hr, s, wob, hc, out, lw)
    for side in (-1, 1):  # ears
        if look.get("hair") != "hijab":
            ellipse(ctx, side * hr * 0.92, hy + hr * 0.12, hr * 0.14, hr * 0.19); fill_stroke(ctx, skin, out, lw * 0.8)
    ctx.save(); ctx.translate(hx, hy); ctx.scale(0.9, 1.0)  # face a little longer than wide
    ellipse(ctx, 0, 0, hr, hr); fill_stroke(ctx, skin, out, lw / 0.9)
    _hair_front(ctx, look, 0, 0, hr, s, wob, hc, out, lw / 0.9)
    ctx.restore()
    # face (smaller eyes, a nose, natural brows)
    ey = hy + hr * 0.1
    sf = hr / (s * 0.31)  # face features scaled to the smaller head
    for side in (-1, 1):
        _eye(ctx, side * hr * 0.34, ey, s * 0.052 * sf * 1.6, s * 0.062 * sf * 1.6, s * 0.8, st)
        ellipse(ctx, side * hr * 0.55, ey + hr * 0.36, s * 0.03, s * 0.018); ctx.set_source_rgba(*CHEEK[:3], CHEEK[3] * 0.6 if len(CHEEK) > 3 else 0.35); ctx.fill()
        if st.get("mood") not in ("sleep", "laugh"):
            ctx.set_source_rgba(*hc); ctx.set_line_width(s * 0.013); ctx.set_line_cap(cairo.LINE_CAP_ROUND)
            ctx.move_to(side * hr * 0.17, ey - hr * 0.3); ctx.curve_to(side * hr * 0.3, ey - hr * 0.38, side * hr * 0.42, ey - hr * 0.36, side * hr * 0.5, ey - hr * 0.3); ctx.stroke()
    if look.get("freckles"):
        for side in (-1, 1):
            for k in range(3):
                ctx.arc(side * hr * (0.42 + 0.07 * k), ey + hr * (0.28 + 0.05 * (k % 2)), s * 0.005, 0, TAU)
        ctx.set_source_rgba(*hexc("#B9785A")); ctx.fill()
    # nose
    ctx.set_source_rgba(*hexc(look.get("outline", "#5B3A29"), 0.55)); ctx.set_line_width(s * 0.011); ctx.set_line_cap(cairo.LINE_CAP_ROUND)
    ctx.move_to(0, ey + hr * 0.12); ctx.curve_to(hr * 0.06, ey + hr * 0.3, hr * 0.04, ey + hr * 0.34, -hr * 0.04, ey + hr * 0.34); ctx.stroke()
    _mouth(ctx, 0, ey + hr * 0.52, s * 0.085, s * 0.8, st)

    # accessories
    acc, ac = look.get("acc"), hexc(look.get("acc_color", "#FFD43B"))
    if acc == "bow":
        ctx.save(); ctx.translate(hr * 0.5, hy - hr * 0.78); ctx.rotate(0.3 + wob * 0.15)
        for side in (-1, 1):
            ctx.move_to(0, 0); ctx.line_to(side * s * 0.065, -s * 0.04); ctx.line_to(side * s * 0.065, s * 0.04); ctx.close_path(); fill_stroke(ctx, ac, out, lw * 0.6)
        ctx.arc(0, 0, s * 0.018, 0, TAU); fill_stroke(ctx, ac, out, lw * 0.6); ctx.restore()
    elif acc == "cap":
        ctx.save()
        ctx.arc(hx, hy - hr * 0.25, hr * 0.98, math.pi, TAU); ctx.close_path(); fill_stroke(ctx, ac, out, lw)
        ellipse(ctx, hx + hr * 0.72, hy - hr * 0.25, hr * 0.5, hr * 0.11); fill_stroke(ctx, ac, out, lw * 0.8)
        ctx.restore()
    elif acc == "clip":
        ctx.arc(-hr * 0.55, hy - hr * 0.6, s * 0.02, 0, TAU); fill_stroke(ctx, ac, out, lw * 0.6)
        ctx.arc(-hr * 0.4, hy - hr * 0.7, s * 0.02, 0, TAU); fill_stroke(ctx, ac, out, lw * 0.6)
    elif acc == "glasses":
        ctx.set_source_rgba(*ac); ctx.set_line_width(s * 0.012)
        for side in (-1, 1):
            ctx.new_path(); ctx.arc(side * hr * 0.33, ey, s * 0.055, 0, TAU); ctx.stroke()
        ctx.move_to(-hr * 0.12, ey); ctx.line_to(hr * 0.12, ey); ctx.stroke()
    ctx.restore()


def draw_grownup(ctx, x, ground, s, st, look):
    """Grown-ups of the family (Dadi, Ammi, Abbu): taller, smaller head, shalwar kameez, optional dupatta,
    moustache, glasses, grey hair. Same pose keys as draw_kid, so every action works for them too."""
    skin = hexc(look.get("skin", "#E8B48A"))
    out = hexc(look.get("outline", "#5B3A29"))
    hc = hexc(look.get("hair_color", "#2B1B14"))
    kam, shal = hexc(look.get("shirt", "#5A8CFF")), hexc(look.get("pants", "#F4F1EA"))
    shoes = hexc(look.get("shoes", "#6B4A2E"))
    dup = look.get("dupatta")
    lw = s * 0.02
    wob = st.get("antenna", 0.0)
    lift = st.get("lift", 0.0) * 0.45
    k = float(look.get("height", 1.0))  # 1.0 = grown-up, a little less for Dadi
    _shadow(ctx, x, ground, s * 1.0, lift)
    ctx.save()
    ctx.translate(x, ground - lift)
    ctx.rotate(st.get("tilt", 0.0) * 0.6)
    sx, sy = st.get("squash", (1.0, 1.0))
    ctx.scale(sx * st.get("facing", 1), 1 + (sy - 1) * 0.5)

    # legs (shalwar) + shoes
    step = st.get("step", 0.0)
    hip = -s * 0.8 * k
    walking = abs(step) > 1e-6
    for side in (-1, 1):
        ph = step + (0 if side < 0 else math.pi)
        swing = math.sin(ph) * 0.32 if walking else side * 0.03
        bend = max(0.0, math.cos(ph)) * 0.45 if walking else 0.0
        _leg(ctx, side * s * 0.08, hip, -hip - s * 0.04, swing, bend, s * 0.13, shal, out, shoes, side, s * 1.15, lw)

    # kameez (long shirt to the knees)
    top, bot = -s * 1.52 * k, -s * 0.5 * k
    ctx.move_to(-s * 0.2, top); ctx.line_to(s * 0.2, top)
    ctx.curve_to(s * 0.26, top + s * 0.2, s * 0.3, bot - s * 0.2, s * 0.3, bot)
    ctx.line_to(-s * 0.3, bot)
    ctx.curve_to(-s * 0.3, bot - s * 0.2, -s * 0.26, top + s * 0.2, -s * 0.2, top); ctx.close_path()
    fill_stroke(ctx, kam, out, lw)
    if look.get("pattern") == "buttons":
        for j in range(3):
            ctx.arc(0, top + s * (0.08 + j * 0.07), s * 0.012, 0, TAU); ctx.set_source_rgba(1, 1, 1, 0.9); ctx.fill()
    elif look.get("pattern") == "border":
        ctx.set_source_rgba(1, 1, 1, 0.55); ctx.rectangle(-s * 0.3, bot - s * 0.05, s * 0.6, s * 0.025); ctx.fill()

    # dupatta across the shoulders (behind the arms)
    if dup:
        dc = hexc(dup)
        ctx.move_to(-s * 0.22, top + s * 0.02); ctx.curve_to(-s * 0.1, top + s * 0.22, s * 0.1, top + s * 0.22, s * 0.22, top + s * 0.02)
        ctx.line_to(s * 0.27, top + s * 0.1); ctx.curve_to(s * 0.1, top + s * 0.32, -s * 0.1, top + s * 0.32, -s * 0.27, top + s * 0.1)
        ctx.close_path(); fill_stroke(ctx, dc, out, lw * 0.8)
        ctx.move_to(-s * 0.24, top + s * 0.08); ctx.line_to(-s * 0.32, top + s * 0.55); ctx.line_to(-s * 0.2, top + s * 0.55); ctx.line_to(-s * 0.17, top + s * 0.12)
        ctx.close_path(); fill_stroke(ctx, dc, out, lw * 0.8)

    # arms
    for side in (-1, 1):
        ang = st.get("arm_r" if side > 0 else "arm_l", 0.35)
        _arm2(ctx, side * s * 0.2, top + s * 0.06, side, ang, s * 0.62, s * 0.08, skin, kam, out, lw, s, sleeve_len=0.42)
    if look.get("stick"):  # Dadi's walking stick
        ctx.set_source_rgba(*hexc("#8A5A2B")); ctx.set_line_width(s * 0.03); ctx.set_line_cap(cairo.LINE_CAP_ROUND)
        ctx.move_to(s * 0.4, -s * 0.02); ctx.line_to(s * 0.38, top + s * 0.4); ctx.stroke()
        ctx.arc(s * 0.33, top + s * 0.4, s * 0.05, math.pi, TAU); ctx.stroke()

    # neck + head
    hx, hy, hr = 0.0, top - s * 0.2, s * 0.2
    rounded_rect(ctx, -s * 0.06, top - s * 0.06, s * 0.12, s * 0.1, s * 0.03); fill_stroke(ctx, skin, out, lw * 0.6)
    h = look.get("hair", "short")
    if h == "long":  # hair falls behind the shoulders at the sides (never under the chin)
        ellipse(ctx, hx, hy - hr * 0.08, hr * 1.08, hr * 1.06); fill_stroke(ctx, hc, out, lw)
        for side in (-1, 1):
            rounded_rect(ctx, hx + side * hr * 0.62 - (hr * 0.46 if side > 0 else 0), hy - hr * 0.2, hr * 0.46, hr * 1.75, hr * 0.22)
            fill_stroke(ctx, hc, out, lw)
    if dup and look.get("head_cover"):
        ellipse(ctx, hx, hy + hr * 0.05, hr * 1.22, hr * 1.25); fill_stroke(ctx, hexc(dup), out, lw)
    for side in (-1, 1):
        ellipse(ctx, side * hr * 0.98, hy + hr * 0.1, hr * 0.15, hr * 0.2); fill_stroke(ctx, skin, out, lw * 0.8)
    ellipse(ctx, hx, hy, hr * 0.95, hr); fill_stroke(ctx, skin, out, lw)
    # hair on top
    ctx.save(); ellipse(ctx, hx, hy, hr * 0.97, hr * 1.02); ctx.clip(); ctx.new_path()
    ctx.arc(hx, hy + hr * 0.05, hr * 1.1, math.pi, TAU)
    if h in ("short", "bald_top"):
        ctx.line_to(hx + hr * 1.1, hy - hr * 0.3); ctx.curve_to(hx + hr * 0.4, hy - hr * 0.55, hx - hr * 0.4, hy - hr * 0.45, hx - hr * 1.1, hy - hr * 0.25)
    else:  # parted in the middle
        ctx.line_to(hx + hr * 1.1, hy - hr * 0.05); ctx.curve_to(hx + hr * 0.35, hy - hr * 0.5, hx, hy - hr * 0.75, hx, hy - hr * 0.75)
        ctx.curve_to(hx, hy - hr * 0.75, hx - hr * 0.35, hy - hr * 0.5, hx - hr * 1.1, hy - hr * 0.05)
    ctx.close_path(); ctx.set_source_rgba(*hc); ctx.fill(); ctx.restore()
    if h == "bun":
        ctx.arc(hx - hr * 0.2, hy - hr * 1.0, hr * 0.3, 0, TAU); fill_stroke(ctx, hc, out, lw)
    if dup and look.get("head_cover"):  # the dupatta's edge over the hair
        ctx.new_path(); ctx.arc(hx, hy + hr * 0.05, hr * 1.12, math.pi * 1.05, math.pi * 1.95)
        ctx.set_source_rgba(*hexc(dup)); ctx.set_line_width(hr * 0.28); ctx.stroke()
    ellipse(ctx, hx, hy, hr * 0.95, hr); ctx.set_source_rgba(*out); ctx.set_line_width(lw); ctx.stroke()
    # face
    ey = hy + hr * 0.08
    for side in (-1, 1):
        _eye(ctx, side * hr * 0.34, ey, s * 0.048, s * 0.056, s * 0.85, st)
        ellipse(ctx, side * hr * 0.6, ey + hr * 0.4, s * 0.04, s * 0.025); ctx.set_source_rgba(*CHEEK); ctx.fill()
        if st.get("mood") not in ("sleep", "laugh"):
            ctx.set_source_rgba(*hc); ctx.set_line_width(s * 0.016); ctx.set_line_cap(cairo.LINE_CAP_ROUND)
            ctx.move_to(side * hr * 0.2, ey - hr * 0.3); ctx.line_to(side * hr * 0.52, ey - hr * 0.34 + (0.04 * hr if side > 0 else 0)); ctx.stroke()
    if look.get("wrinkles"):
        ctx.set_source_rgba(*hexc("#B9785A", 0.7)); ctx.set_line_width(s * 0.006)
        for side in (-1, 1):
            ctx.move_to(side * hr * 0.62, ey - hr * 0.05); ctx.line_to(side * hr * 0.74, ey - hr * 0.1); ctx.stroke()
    ctx.set_source_rgba(*hexc(look.get("outline", "#5B3A29"), 0.55)); ctx.set_line_width(s * 0.011); ctx.set_line_cap(cairo.LINE_CAP_ROUND)
    ctx.move_to(0, ey + hr * 0.1); ctx.curve_to(hr * 0.07, ey + hr * 0.3, hr * 0.05, ey + hr * 0.34, -hr * 0.05, ey + hr * 0.34); ctx.stroke()
    _mouth(ctx, 0, ey + hr * 0.55, s * 0.085, s * 0.85, st)
    if look.get("moustache"):
        ctx.save(); ctx.translate(0, ey + hr * 0.4)
        for side in (-1, 1):
            ctx.move_to(0, 0); ctx.curve_to(side * hr * 0.15, -hr * 0.1, side * hr * 0.35, -hr * 0.05, side * hr * 0.42, hr * 0.06)
            ctx.curve_to(side * hr * 0.3, hr * 0.04, side * hr * 0.15, hr * 0.06, 0, hr * 0.04); ctx.close_path()
        ctx.set_source_rgba(*hc); ctx.fill(); ctx.restore()
    if look.get("glasses"):
        ctx.set_source_rgba(*hexc(look.get("glasses_color", "#333344"))); ctx.set_line_width(s * 0.014)
        for side in (-1, 1):
            ctx.new_path(); ctx.arc(side * hr * 0.34, ey, s * 0.055, 0, TAU); ctx.stroke()
        ctx.move_to(-hr * 0.15, ey); ctx.line_to(hr * 0.15, ey); ctx.stroke()
    ctx.restore()
