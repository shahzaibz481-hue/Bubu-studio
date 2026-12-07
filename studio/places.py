"""More places for the family stories, so a story moves around instead of staying in one field:
kitchen, living (lounge with a sofa and TV), street (a mohalla lane with houses and shops), garden (the home's
courtyard with plants), jungle (thick trees, bushes, a pond) and school (a classroom).
Static layer only (drawn once per background); clouds and sun are added by draw.Background.draw.
Original vector art, no faces on anything: plants and things look like the real ones."""
import math

from draw import ellipse, hexc, rounded_rect

TAU = 2 * math.pi
OUTDOOR = ("street", "garden", "jungle")
PLACES = ("kitchen", "living", "street", "garden", "jungle", "school")


def _grad(ctx, W, H, top, bottom, y0=0, y1=None):
    import cairo
    g = cairo.LinearGradient(0, y0, 0, y1 if y1 is not None else H)
    g.add_color_stop_rgba(0, *hexc(top)); g.add_color_stop_rgba(1, *hexc(bottom))
    ctx.rectangle(0, y0, W, (y1 if y1 is not None else H) - y0); ctx.set_source(g); ctx.fill()


def _fill(ctx, c, a=1.0):
    ctx.set_source_rgba(*hexc(c, a)); ctx.fill()


def _plank_floor(ctx, W, H, g, u, c, line=0.07):
    ctx.rectangle(0, g - u * 0.03, W, H); _fill(ctx, c)
    ctx.set_source_rgba(0, 0, 0, line); ctx.set_line_width(u * 0.004)
    for xx in range(0, W, int(u * 0.14)):
        ctx.move_to(xx, g - u * 0.03); ctx.line_to(xx - u * 0.05, H); ctx.stroke()


def _window(ctx, x, y, w, h, u, sky="#8FD3FF", curtain=None):
    rounded_rect(ctx, x, y, w, h, u * 0.01); _fill(ctx, "#FFFFFF")
    ctx.rectangle(x + u * 0.012, y + u * 0.012, w - u * 0.024, h - u * 0.024); _fill(ctx, sky)
    # a tree and a roof seen through the window
    ellipse(ctx, x + w * 0.3, y + h * 0.75, w * 0.25, h * 0.3); _fill(ctx, "#5FAF5A")
    ctx.rectangle(x + w / 2 - u * 0.006, y, u * 0.012, h); ctx.rectangle(x, y + h / 2 - u * 0.006, w, u * 0.012); _fill(ctx, "#FFFFFF")
    if curtain:
        for side in (0, 1):
            cx = x - w * 0.12 if side == 0 else x + w * 0.88
            ctx.move_to(cx, y - u * 0.02); ctx.line_to(cx + w * 0.24, y - u * 0.02)
            ctx.curve_to(cx + w * 0.16, y + h * 0.5, cx + w * 0.22, y + h * 0.9, cx + w * 0.2, y + h + u * 0.03)
            ctx.line_to(cx, y + h + u * 0.03); ctx.close_path(); _fill(ctx, curtain)
        ctx.rectangle(x - w * 0.15, y - u * 0.03, w * 1.3, u * 0.015); _fill(ctx, "#8A5A2B")


def _tree(ctx, x, g, h, u, rng, dark=False):
    """A real-looking tree: a brown trunk with branches and several layers of leaves in different greens."""
    tw = h * 0.07
    ctx.move_to(x - tw, g); ctx.curve_to(x - tw * 0.6, g - h * 0.3, x - tw * 0.7, g - h * 0.45, x - tw * 0.4, g - h * 0.55)
    ctx.line_to(x + tw * 0.4, g - h * 0.55); ctx.curve_to(x + tw * 0.7, g - h * 0.45, x + tw * 0.6, g - h * 0.3, x + tw, g)
    ctx.close_path(); _fill(ctx, "#6B4A2E")
    greens = ("#2F6B34", "#3E8440", "#4E9A4A", "#63AE57") if not dark else ("#1F4F2A", "#2A6234", "#357440", "#438549")
    for k, c in enumerate(greens):
        for _ in range(5):
            bx = x + rng.uniform(-h * 0.3, h * 0.3) * (1 - k * 0.15)
            by = g - h * (0.62 + k * 0.08) + rng.uniform(-h * 0.12, h * 0.12)
            ctx.arc(bx, by, h * rng.uniform(0.13, 0.2) * (1 - k * 0.1), 0, TAU); _fill(ctx, c)


def _bush(ctx, x, g, w, rng, flowers=None):
    for k, c in enumerate(("#3E8440", "#4E9A4A", "#5FAF5A")):
        for j in range(4):
            ctx.arc(x + (j - 1.5) * w * 0.25 + rng.uniform(-w * 0.05, w * 0.05), g - w * (0.18 + k * 0.08), w * (0.22 - k * 0.03), 0, TAU); _fill(ctx, c)
    if flowers:
        for _ in range(6):
            ctx.arc(x + rng.uniform(-w * 0.45, w * 0.45), g - w * rng.uniform(0.15, 0.45), w * 0.035, 0, TAU); _fill(ctx, flowers)


def _pot(ctx, x, g, h, rng, flower=None):
    ctx.move_to(x - h * 0.22, g - h * 0.35); ctx.line_to(x + h * 0.22, g - h * 0.35); ctx.line_to(x + h * 0.16, g); ctx.line_to(x - h * 0.16, g); ctx.close_path()
    _fill(ctx, "#C0643A")
    for k in range(9):  # leaves
        a = -math.pi / 2 + (k - 4) * 0.28
        ctx.save(); ctx.translate(x, g - h * 0.35); ctx.rotate(a + math.pi / 2)
        ellipse(ctx, 0, -h * 0.3, h * 0.07, h * 0.3); _fill(ctx, "#3E8440" if k % 2 else "#55A04E"); ctx.restore()
    if flower:
        for k in range(3):
            ctx.arc(x + (k - 1) * h * 0.15, g - h * 0.85 + abs(k - 1) * h * 0.1, h * 0.06, 0, TAU); _fill(ctx, flower)


def draw_place(ctx, k, W, H, g, u, rng):
    """Draws the static layer of place k. Returns False if k is not one of these places."""
    if k not in PLACES:
        return False
    if k == "kitchen":
        _grad(ctx, W, H, "#FFF3DC", "#FFFFFF")
        ts = u * 0.07  # tiles behind the counter
        ctx.rectangle(0, g - u * 0.42, W, u * 0.2); _fill(ctx, "#E8F4F2")
        ctx.set_source_rgba(0.6, 0.7, 0.7, 0.5); ctx.set_line_width(u * 0.003)
        for xx in range(0, W + 1, int(ts)):
            ctx.move_to(xx, g - u * 0.42); ctx.line_to(xx, g - u * 0.22); ctx.stroke()
        for yy in (g - u * 0.35, g - u * 0.28):
            ctx.move_to(0, yy); ctx.line_to(W, yy); ctx.stroke()
        # upper cupboards
        for i in range(int(W / (u * 0.3)) + 1):
            x0 = i * u * 0.3 + u * 0.02
            if W * 0.55 < x0 < W * 0.8:
                continue
            rounded_rect(ctx, x0, H * 0.05, u * 0.26, u * 0.24, u * 0.01); _fill(ctx, "#C98B52")
            ctx.arc(x0 + u * 0.22, H * 0.05 + u * 0.18, u * 0.008, 0, TAU); _fill(ctx, "#6B4A2E")
        _window(ctx, W * 0.58, H * 0.07, u * 0.3, u * 0.24, u, curtain="#F7B267")
        # counter + lower cupboards
        ctx.rectangle(0, g - u * 0.22, W, u * 0.03); _fill(ctx, "#9E9E9E")
        ctx.rectangle(0, g - u * 0.19, W, u * 0.16); _fill(ctx, "#B97A45")
        for i in range(int(W / (u * 0.22)) + 1):
            ctx.rectangle(i * u * 0.22 + u * 0.01, g - u * 0.18, u * 0.2, u * 0.14); ctx.set_source_rgba(0, 0, 0, 0.08); ctx.set_line_width(u * 0.004); ctx.stroke()
        # stove with a pot and a pressure cooker, a kettle, a jar
        ctx.rectangle(W * 0.18, g - u * 0.25, u * 0.24, u * 0.03); _fill(ctx, "#3A3A3A")
        rounded_rect(ctx, W * 0.19, g - u * 0.34, u * 0.1, u * 0.09, u * 0.01); _fill(ctx, "#B0B4B8")
        rounded_rect(ctx, W * 0.19 + u * 0.12, g - u * 0.36, u * 0.09, u * 0.11, u * 0.02); _fill(ctx, "#D0D3D6")
        ctx.rectangle(W * 0.19 + u * 0.155, g - u * 0.39, u * 0.02, u * 0.03); _fill(ctx, "#3A3A3A")
        rounded_rect(ctx, W * 0.86, g - u * 0.31, u * 0.06, u * 0.09, u * 0.015); _fill(ctx, "#E0C080", 0.9)
        _plank_floor(ctx, W, H, g, u, "#CDB79A", 0.05)
        return True
    if k == "living":
        _grad(ctx, W, H, "#F3E2C7", "#FFF8EC")
        _window(ctx, W * 0.07, H * 0.1, u * 0.28, u * 0.3, u, curtain="#7FB3D5")
        # framed picture + wall clock
        rounded_rect(ctx, W * 0.42, H * 0.1, u * 0.2, u * 0.14, u * 0.005); _fill(ctx, "#8A5A2B")
        ctx.rectangle(W * 0.42 + u * 0.012, H * 0.1 + u * 0.012, u * 0.176, u * 0.116); _fill(ctx, "#9ED0F0")
        ctx.move_to(W * 0.42 + u * 0.012, H * 0.1 + u * 0.128); ctx.line_to(W * 0.42 + u * 0.08, H * 0.1 + u * 0.06); ctx.line_to(W * 0.42 + u * 0.188, H * 0.1 + u * 0.128); _fill(ctx, "#5FA35A")
        ctx.arc(W * 0.8, H * 0.14, u * 0.05, 0, TAU); _fill(ctx, "#FFFFFF"); ctx.arc(W * 0.8, H * 0.14, u * 0.05, 0, TAU)
        ctx.set_source_rgba(*hexc("#6B4A2E")); ctx.set_line_width(u * 0.008); ctx.stroke()
        ctx.move_to(W * 0.8, H * 0.14); ctx.line_to(W * 0.8, H * 0.14 - u * 0.035); ctx.move_to(W * 0.8, H * 0.14); ctx.line_to(W * 0.8 + u * 0.025, H * 0.14); ctx.stroke()
        _plank_floor(ctx, W, H, g, u, "#C79A6A")
        ellipse(ctx, W * 0.5, g + (H - g) * 0.45, W * 0.34, (H - g) * 0.32); _fill(ctx, "#B5473A", 0.55)  # rug
        # sofa at the back
        sx, sw = W * 0.3, W * 0.4
        rounded_rect(ctx, sx, g - u * 0.27, sw, u * 0.16, u * 0.04); _fill(ctx, "#5C7FA3")
        rounded_rect(ctx, sx - u * 0.04, g - u * 0.2, sw + u * 0.08, u * 0.1, u * 0.03); _fill(ctx, "#4A6B8C")
        for j in range(3):
            rounded_rect(ctx, sx + u * 0.02 + j * (sw - u * 0.04) / 3, g - u * 0.26, (sw - u * 0.04) / 3 - u * 0.01, u * 0.09, u * 0.02); _fill(ctx, "#6A8DB2")
        # TV on a cabinet, right
        ctx.rectangle(W * 0.83, g - u * 0.14, u * 0.22, u * 0.11); _fill(ctx, "#8A5A2B")
        rounded_rect(ctx, W * 0.84, g - u * 0.3, u * 0.2, u * 0.14, u * 0.008); _fill(ctx, "#222222")
        ctx.rectangle(W * 0.845, g - u * 0.295, u * 0.19, u * 0.13); _fill(ctx, "#2E4A6B")
        _pot(ctx, W * 0.06, g - u * 0.02, u * 0.22, rng)
        return True
    if k == "street":
        _grad(ctx, W, H, "#8CCBFF", "#E2F3FF", 0, g)
        # houses and shops along the lane
        x = -u * 0.05
        cols = ("#F2D7A6", "#E7B7A0", "#CFE3C1", "#F5E6C8", "#D9C3E8", "#F3C98B")
        i = 0
        while x < W:
            w = u * rng.uniform(0.3, 0.42); h = u * rng.uniform(0.38, 0.55)
            c = cols[i % len(cols)]
            ctx.rectangle(x, g - u * 0.05 - h, w, h); _fill(ctx, c)
            ctx.rectangle(x, g - u * 0.05 - h, w, u * 0.025); _fill(ctx, "#8A6A55", 0.8)  # roof edge
            if i % 2 == 0:  # a shop with an awning
                ctx.rectangle(x + w * 0.1, g - u * 0.05 - h * 0.42, w * 0.8, h * 0.42); _fill(ctx, "#5A3E2B")
                for j in range(6):
                    ctx.move_to(x + w * (0.05 + j * 0.15), g - u * 0.05 - h * 0.5); ctx.line_to(x + w * (0.2 + j * 0.15), g - u * 0.05 - h * 0.5)
                    ctx.line_to(x + w * (0.2 + j * 0.15), g - u * 0.05 - h * 0.42); ctx.line_to(x + w * (0.05 + j * 0.15), g - u * 0.05 - h * 0.42); ctx.close_path()
                    _fill(ctx, "#E4572E" if j % 2 else "#FFFFFF")
                for j in range(4):  # fruit crates
                    ctx.arc(x + w * (0.22 + j * 0.18), g - u * 0.07, u * 0.025, 0, TAU); _fill(ctx, ("#F4A300", "#D7263D", "#6BAA3A", "#F4D35E")[j])
            else:  # a house: door and window with a grill
                rounded_rect(ctx, x + w * 0.15, g - u * 0.05 - h * 0.45, w * 0.28, h * 0.45, u * 0.01); _fill(ctx, "#7A4E2D")
                ctx.rectangle(x + w * 0.55, g - u * 0.05 - h * 0.7, w * 0.3, h * 0.25); _fill(ctx, "#8FC6E8")
                ctx.set_source_rgba(0.2, 0.2, 0.2, 0.6); ctx.set_line_width(u * 0.004)
                for j in range(1, 4):
                    ctx.move_to(x + w * (0.55 + j * 0.075), g - u * 0.05 - h * 0.7); ctx.line_to(x + w * (0.55 + j * 0.075), g - u * 0.05 - h * 0.45); ctx.stroke()
            x += w; i += 1
        # electric pole with wires
        ctx.rectangle(W * 0.7, g - u * 0.7, u * 0.015, u * 0.66); _fill(ctx, "#555555")
        ctx.set_source_rgba(0.15, 0.15, 0.15, 0.7); ctx.set_line_width(u * 0.003)
        ctx.move_to(0, g - u * 0.6); ctx.curve_to(W * 0.3, g - u * 0.52, W * 0.5, g - u * 0.55, W * 0.7, g - u * 0.68); ctx.stroke()
        ctx.move_to(W * 0.7, g - u * 0.68); ctx.curve_to(W * 0.85, g - u * 0.6, W * 0.95, g - u * 0.6, W, g - u * 0.63); ctx.stroke()
        # footpath and road
        ctx.rectangle(0, g - u * 0.05, W, u * 0.05); _fill(ctx, "#B9B4AA")
        ctx.rectangle(0, g, W, H - g); _fill(ctx, "#8E8A84")
        for xx in range(0, W, int(u * 0.25)):
            ctx.rectangle(xx, g + (H - g) * 0.55, u * 0.12, u * 0.012); _fill(ctx, "#F2F2F2", 0.8)
        return True
    if k == "garden":
        _grad(ctx, W, H, "#8CCBFF", "#E8F6FF", 0, g)
        # the house wall with a door at the back of the courtyard
        ctx.rectangle(0, g - u * 0.5, W, u * 0.48); _fill(ctx, "#EBD9BD")
        for yy in range(int(g - u * 0.5), int(g), int(u * 0.05)):
            ctx.move_to(0, yy); ctx.line_to(W, yy)
        ctx.set_source_rgba(0.6, 0.45, 0.3, 0.15); ctx.set_line_width(u * 0.003); ctx.stroke()
        rounded_rect(ctx, W * 0.45, g - u * 0.4, u * 0.18, u * 0.38, u * 0.01); _fill(ctx, "#7A4E2D")
        _tree(ctx, W * 0.12, g - u * 0.02, u * 0.62, u, rng)
        _tree(ctx, W * 0.9, g - u * 0.02, u * 0.55, u, rng)
        ctx.rectangle(0, g - u * 0.03, W, H); _fill(ctx, "#79B95A")
        for i in range(int(W / u * 120)):  # grass blades
            gx, gy = rng.uniform(0, W), rng.uniform(g, H)
            ctx.move_to(gx, gy); ctx.line_to(gx + u * 0.004, gy - u * 0.018)
        ctx.set_source_rgba(0.3, 0.55, 0.25, 0.6); ctx.set_line_width(u * 0.003); ctx.stroke()
        _bush(ctx, W * 0.3, g, u * 0.22, rng, "#F25C8A")
        _bush(ctx, W * 0.7, g, u * 0.2, rng, "#FFD23F")
        _pot(ctx, W * 0.4, g, u * 0.16, rng, "#E4572E"); _pot(ctx, W * 0.62, g, u * 0.15, rng)
        return True
    if k == "jungle":
        _grad(ctx, W, H, "#9ED6F5", "#E3F5E8", 0, g)
        for i in range(int(W / (u * 0.25)) + 2):  # far trees
            _tree(ctx, i * u * 0.25 + rng.uniform(-u * 0.05, u * 0.05), g - u * 0.1, u * rng.uniform(0.5, 0.7), u, rng, dark=True)
        ctx.rectangle(0, g - u * 0.12, W, u * 0.12); _fill(ctx, "#4E8A3E")
        ellipse(ctx, W * 0.72, g - u * 0.04, u * 0.3, u * 0.05); _fill(ctx, "#5DA9D6")  # a small pond
        ellipse(ctx, W * 0.72, g - u * 0.05, u * 0.24, u * 0.025); _fill(ctx, "#8CCBEB")
        for i in range(4):  # near trees at the sides
            _tree(ctx, (0.03 + 0.31 * i) * W, g - u * 0.03, u * rng.uniform(0.65, 0.8), u, rng)
        ctx.rectangle(0, g - u * 0.03, W, H); _fill(ctx, "#5E9E48")
        ctx.move_to(W * 0.42, g - u * 0.03); ctx.curve_to(W * 0.4, g + (H - g) * 0.4, W * 0.3, g + (H - g) * 0.7, W * 0.22, H)
        ctx.line_to(W * 0.78, H); ctx.curve_to(W * 0.7, g + (H - g) * 0.7, W * 0.6, g + (H - g) * 0.4, W * 0.58, g - u * 0.03); ctx.close_path()
        _fill(ctx, "#B5946A", 0.6)  # a dirt path
        for i in range(int(W / u * 120)):
            gx, gy = rng.uniform(0, W), rng.uniform(g, H)
            ctx.move_to(gx, gy); ctx.line_to(gx + u * 0.004, gy - u * 0.02)
        ctx.set_source_rgba(0.25, 0.45, 0.2, 0.6); ctx.set_line_width(u * 0.003); ctx.stroke()
        _bush(ctx, W * 0.05, H, u * 0.25, rng); _bush(ctx, W * 0.95, H, u * 0.25, rng)
        return True
    if k == "school":
        _grad(ctx, W, H, "#E7F0D9", "#FFFFFF")
        rounded_rect(ctx, W * 0.25, H * 0.08, W * 0.5, u * 0.3, u * 0.01); _fill(ctx, "#8A5A2B")  # blackboard
        ctx.rectangle(W * 0.25 + u * 0.015, H * 0.08 + u * 0.015, W * 0.5 - u * 0.03, u * 0.27); _fill(ctx, "#2F4F3A")
        ctx.set_source_rgba(1, 1, 1, 0.75); ctx.set_line_width(u * 0.006)
        for j in range(3):  # chalk scribbles: A B C 1 2 3
            ctx.move_to(W * 0.3 + j * u * 0.08, H * 0.08 + u * 0.12); ctx.line_to(W * 0.3 + j * u * 0.08 + u * 0.025, H * 0.08 + u * 0.05)
            ctx.line_to(W * 0.3 + j * u * 0.08 + u * 0.05, H * 0.08 + u * 0.12); ctx.stroke()
        ctx.move_to(W * 0.3, H * 0.08 + u * 0.2); ctx.curve_to(W * 0.4, H * 0.08 + u * 0.17, W * 0.5, H * 0.08 + u * 0.23, W * 0.6, H * 0.08 + u * 0.2); ctx.stroke()
        _window(ctx, W * 0.04, H * 0.12, u * 0.22, u * 0.24, u)
        _window(ctx, W * 0.84, H * 0.12, u * 0.22, u * 0.24, u)
        _plank_floor(ctx, W, H, g, u, "#D6B48A")
        for j in range(4):  # desks at the back
            dx = W * (0.12 + j * 0.25)
            ctx.rectangle(dx - u * 0.1, g - u * 0.17, u * 0.2, u * 0.03); _fill(ctx, "#B97A45")
            ctx.rectangle(dx - u * 0.09, g - u * 0.14, u * 0.015, u * 0.12); ctx.rectangle(dx + u * 0.075, g - u * 0.14, u * 0.015, u * 0.12); _fill(ctx, "#6B4A2E")
        return True
    return False
