#!/usr/bin/env python3
"""One Egg, One Legendary Breakfast -- "The Golden Nest".

Pure-stdlib procedural food photograph: one glossy sunny-side-up egg
crowning a crispy golden potato-rosti nest on a ceramic plate, with
bacon, tomato, herbs, steam and warm morning light. Writes one PNG to
$MAKEFUN_OUTPUT_DIR/entry.png (fallback /output/entry.png).
"""
import os
import math
import random
import struct
import zlib

W = H = 1024
img = bytearray(W * H * 3)
rnd = random.Random(20261206)


def clamp(v, lo=0, hi=255):
    return lo if v < lo else hi if v > hi else int(v)


def set_px(x, y, r, g, b):
    if 0 <= x < W and 0 <= y < H:
        i = (y * W + x) * 3
        img[i] = clamp(r)
        img[i + 1] = clamp(g)
        img[i + 2] = clamp(b)


def blend_px(x, y, r, g, b, a):
    if 0 <= x < W and 0 <= y < H and a > 0.001:
        i = (y * W + x) * 3
        img[i] = clamp(img[i] * (1 - a) + r * a)
        img[i + 1] = clamp(img[i + 1] * (1 - a) + g * a)
        img[i + 2] = clamp(img[i + 2] * (1 - a) + b * a)


def lerp(a, b, t):
    return a + (b - a) * t


def lerp3(c1, c2, t):
    return (lerp(c1[0], c2[0], t), lerp(c1[1], c2[1], t),
            lerp(c1[2], c2[2], t))


def mix(c1, c2, t):
    """Mix two RGB tuples; t=1 gives c2."""
    return (clamp(lerp(c1[0], c2[0], t)), clamp(lerp(c1[1], c2[1], t)),
            clamp(lerp(c1[2], c2[2], t)))


def hnoise(x, y, s=0):
    n = (x * 374761393 + y * 668265263 + s * 974634211) & 0xFFFFFFFF
    n = ((n ^ (n >> 13)) * 1274126177) & 0xFFFFFFFF
    return ((n ^ (n >> 16)) & 0xFF) / 255.0


def row_fill(y, x0, x1, r, g, b):
    """Fast horizontal span fill on row y (clamped)."""
    if y < 0 or y >= H:
        return
    x0 = max(0, x0)
    x1 = min(W - 1, x1)
    if x1 < x0:
        return
    i0 = (y * W + x0) * 3
    img[i0:i0 + (x1 - x0 + 1) * 3] = bytes((clamp(r), clamp(g), clamp(b))) * (x1 - x0 + 1)


def fill_ellipse(cx, cy, rx, ry, color):
    """Flat filled ellipse using fast row spans."""
    r, g, b = color
    for y in range(max(0, cy - ry), min(H, cy + ry + 1)):
        dy = (y - cy) / ry
        dx = rx * math.sqrt(max(0.0, 1.0 - dy * dy))
        row_fill(y, int(cx - dx), int(cx + dx), r, g, b)


def fill_ellipse_vgrad(cx, cy, rx, ry, c_top, c_bot):
    """Ellipse with a vertical colour gradient (top -> bottom)."""
    for y in range(max(0, cy - ry), min(H, cy + ry + 1)):
        dy = (y - cy) / ry
        dx = rx * math.sqrt(max(0.0, 1.0 - dy * dy))
        t = (y - (cy - ry)) / (2.0 * ry)
        c = lerp3(c_top, c_bot, t)
        row_fill(y, int(cx - dx), int(cx + dx), c[0], c[1], c[2])


def radial_ellipse(cx, cy, rx, ry, colors):
    """Concentric rings: colors[0] is the rim, colors[-1] the centre."""
    n = len(colors)
    for k in range(n):
        f = 1.0 - k / n
        fill_ellipse(cx, cy, int(rx * f) + 1, int(ry * f) + 1, colors[k])


def fill_circle(cx, cy, r, color):
    fill_ellipse(cx, cy, r, r, color)


def draw_disc(cx, cy, r, color):
    fill_circle(cx, cy, r, color)


def poly_fill(points, color):
    """Scanline fill of a simple polygon."""
    r, g, b = color
    ys = [p[1] for p in points]
    for y in range(max(0, min(ys)), min(H, max(ys) + 1)):
        xs = []
        n = len(points)
        for i in range(n):
            x1, y1 = points[i]
            x2, y2 = points[(i + 1) % n]
            if (y1 <= y < y2) or (y2 <= y < y1):
                xs.append(x1 + (y - y1) * (x2 - x1) / (y2 - y1))
        if len(xs) >= 2:
            xs.sort()
            row_fill(y, int(xs[0]), int(xs[-1]), r, g, b)


def stroke_polyline(points, width, color):
    """Thick polyline drawn as overlapping discs."""
    for i in range(len(points) - 1):
        x1, y1 = points[i]
        x2, y2 = points[i + 1]
        steps = max(2, int(math.hypot(x2 - x1, y2 - y1) // 2) + 1)
        for s in range(steps + 1):
            t = s / steps
            fill_circle(int(lerp(x1, x2, t)), int(lerp(y1, y2, t)),
                        max(1, width // 2), color)


# ---- tiny 5x7 bitmap font (chars used by the caption) ----
FONT = {
    'O': ["01110", "10001", "10001", "10001", "10001", "10001", "01110"],
    'N': ["10001", "11001", "10101", "10011", "10001", "10001", "10001"],
    'E': ["11111", "10000", "10000", "11110", "10000", "10000", "11111"],
    'G': ["01110", "10001", "10000", "10111", "10001", "10001", "01111"],
    'L': ["10000", "10000", "10000", "10000", "10000", "10000", "11111"],
    'D': ["11110", "10001", "10001", "10001", "10001", "10001", "11110"],
    '.': ["00000", "00000", "00000", "00000", "00000", "01100", "01100"],
    ' ': ["00000", "00000", "00000", "00000", "00000", "00000", "00000"],
}


def draw_text(text, cx, y, scale, color):
    """Draw centred bitmap text."""
    cw = 6 * scale
    total = len(text) * cw - scale
    x = cx - total // 2
    for ch in text:
        glyph = FONT.get(ch, FONT[' '])
        for gy, row in enumerate(glyph):
            for gx, bit in enumerate(row):
                if bit == '1':
                    for dy in range(scale):
                        for dx in range(scale):
                            set_px(x + gx * scale + dx, y + gy * scale + dy,
                                   color[0], color[1], color[2])
        x += cw


def write_png(path):
    raw = bytearray()
    for y in range(H):
        raw.append(0)
        raw.extend(img[y * W * 3:(y + 1) * W * 3])
    comp = zlib.compress(bytes(raw), 6)

    def chunk(typ, data):
        out = struct.pack(">I", len(data)) + typ + data
        out += struct.pack(">I", zlib.crc32(typ + data) & 0xFFFFFFFF)
        return out

    png = b"\x89PNG\r\n\x1a\n"
    png += chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0))
    png += chunk(b"IDAT", comp)
    png += chunk(b"IEND", b"")
    with open(path, "wb") as f:
        f.write(png)
    return len(png)


# ---------------------------------------------------------------- scene
TABLE_TOP = 430


def table_color(y):
    """Wood colour at row y (used for shadows blended over the table)."""
    t = (y - TABLE_TOP) / (H - TABLE_TOP)
    return lerp3((176, 123, 69), (138, 90, 46), t)


def draw_background():
    # Warm kitchen wall: vertical gradient, brighter toward the window
    # light at upper left.
    for y in range(0, TABLE_TOP):
        t = y / TABLE_TOP
        c = lerp3((250, 233, 200), (238, 214, 168), t)
        row_fill(y, 0, W - 1, c[0], c[1], c[2])
    # (No separate glow blob: the wall gradient already carries the
    # morning light; discrete rings read as a target.)
    # Wooden table with plank bands and grain.
    for y in range(TABLE_TOP, H):
        c = table_color(y)
        n = hnoise(y, 7) * 6 - 3
        row_fill(y, 0, W - 1, c[0] + n, c[1] + n, c[2] + n)
    # Plank seams.
    for py in (540, 660, 790, 920):
        for dy in range(3):
            row_fill(py + dy, 0, W - 1, 96, 60, 28)
    # Grain strokes: long wavy darker lines.
    for _ in range(70):
        gy = rnd.randint(TABLE_TOP + 8, H - 8)
        gx = rnd.randint(0, W - 300)
        glen = rnd.randint(120, 300)
        pts = [(gx + i, gy + int(3 * math.sin(i / 40.0 + gx))) for i in range(0, glen, 14)]
        stroke_polyline(pts, 2, (110, 72, 36))
    # A few lighter grain highlights.
    for _ in range(40):
        gy = rnd.randint(TABLE_TOP + 8, H - 8)
        gx = rnd.randint(0, W - 300)
        glen = rnd.randint(80, 220)
        pts = [(gx + i, gy + int(2 * math.sin(i / 50.0 + gy))) for i in range(0, glen, 16)]
        stroke_polyline(pts, 2, (196, 146, 92))


def draw_coffee_cup():
    """Soft, out-of-focus coffee cup in the background, upper right."""
    cx, cy = 838, 178
    # Saucer shadow, softly blended into the wall.
    for k in range(6):
        f = 1.0 - k * 0.12
        col = mix((238, 214, 168), (196, 168, 128), 0.35 * (1 - k / 6))
        fill_ellipse(cx, cy + 78, int(120 * f), int(26 * f), col)
    # Cup body (cream ceramic, low contrast = out of focus).
    fill_ellipse_vgrad(cx, cy, 92, 96, (243, 231, 210), (226, 208, 180))
    # Handle: thick arc on the right side.
    pts = []
    for a in range(-70, 71, 6):
        ang = math.radians(a)
        pts.append((cx + 92 + int(26 * math.cos(ang)),
                    cy + int(52 * math.sin(ang))))
    stroke_polyline(pts, 13, (232, 216, 188))
    # Coffee surface, seen from above.
    fill_ellipse(cx, cy - 8, 74, 62, (107, 58, 31))
    fill_ellipse(cx, cy - 10, 62, 50, (126, 72, 38))
    # Coffee gloss.
    fill_ellipse(cx - 22, cy - 26, 22, 10, (168, 110, 62))
    # Cup rim highlight.
    fill_ellipse(cx - 30, cy - 78, 46, 10, (252, 242, 224))


def draw_plate():
    # Soft shadow under the plate, blended over the table colour.
    for y in range(560, 940):
        dy = (y - 720) / 210.0
        if abs(dy) >= 1.0:
            continue
        dx = 430 * math.sqrt(1.0 - dy * dy)
        tc = table_color(y)
        sc = mix(tc, (46, 24, 10), 0.22)
        row_fill(y, int(512 - dx), int(512 + dx), sc[0], sc[1], sc[2])
    # Plate: rim, then inner face, then a shallow well for the food.
    radial_ellipse(512, 580, 400, 310,
                   [(214, 196, 160), (232, 218, 188), (246, 236, 214)])
    fill_ellipse(512, 580, 372, 284, (252, 247, 234))
    fill_ellipse(512, 580, 340, 256, (247, 240, 222))


def draw_rosti():
    """Crispy golden potato-rosti nest: shredded texture, darker rim."""
    # Nest body: crisp golden edge -> glowing golden heart.
    radial_ellipse(512, 575, 258, 198,
                   [(150, 96, 30), (178, 122, 44), (201, 146, 58),
                    (217, 164, 65), (232, 182, 90)])
    # Shredded-potato strokes: hundreds of short golden strands.
    palette = [(94, 58, 16), (122, 74, 22), (150, 96, 30), (178, 122, 44),
               (201, 146, 58), (224, 170, 78), (238, 190, 100)]
    for _ in range(1500):
        ang = rnd.uniform(0, 2 * math.pi)
        rr = math.sqrt(rnd.random())
        x = 512 + int(rr * 245 * math.cos(ang))
        y = 575 + int(rr * 185 * math.sin(ang))
        a2 = rnd.uniform(0, 2 * math.pi)
        ln = rnd.randint(5, 16)
        col = palette[rnd.randint(0, len(palette) - 1)]
        for s in range(ln):
            set_px(x + int(s * math.cos(a2)), y + int(s * math.sin(a2)) * 0 // 1 + int(s * math.sin(a2)),
                   col[0], col[1], col[2])
    # Extra-crisp dark speckles near the rim.
    for _ in range(220):
        ang = rnd.uniform(0, 2 * math.pi)
        rr = 0.82 + 0.18 * rnd.random()
        x = 512 + int(rr * 250 * math.cos(ang))
        y = 575 + int(rr * 190 * math.sin(ang))
        col = (140, 88, 28) if rnd.random() < 0.6 else (110, 66, 20)
        fill_circle(x, y, rnd.randint(1, 3), col)
    # Shallow golden depression where the egg sits.
    fill_ellipse(512, 566, 168, 118, (186, 130, 52))
    fill_ellipse(512, 566, 150, 102, (202, 148, 62))


def draw_egg():
    """One sunny-side-up egg: wavy white, glossy golden yolk."""
    # Soft contact shadow of the white on the nest.
    fill_ellipse(512, 578, 218, 152, (150, 106, 44))
    # Egg white: slightly wavy edge, warm-tinted rim, bright centre.
    for y in range(560 - 158, 560 + 159):
        dy = (y - 560) / 155.0
        if abs(dy) >= 1.0:
            continue
        wob = 1.0 + 0.05 * math.sin(y * 0.11) + 0.03 * math.sin(y * 0.031 + 2.0)
        dx = 212 * wob * math.sqrt(1.0 - dy * dy)
        t = (y - (560 - 155)) / 310.0
        c = lerp3((243, 226, 190), (255, 253, 244), min(1.0, t * 1.4))
        row_fill(y, int(512 - dx), int(512 + dx), c[0], c[1], c[2])
    # A few translucent thin-white swirls for a just-set look.
    for _ in range(14):
        ang = rnd.uniform(0, 2 * math.pi)
        rr = 0.55 + 0.4 * rnd.random()
        x = 512 + int(rr * 190 * math.cos(ang))
        y = 560 + int(rr * 140 * math.sin(ang))
        fill_ellipse(x, y, rnd.randint(6, 14), rnd.randint(2, 4), (255, 255, 250))
    # Yolk: radial rings, deep orange rim -> glowing gold heart.
    radial_ellipse(512, 545, 96, 90,
                   [(206, 96, 4), (224, 118, 8), (240, 140, 14),
                    (250, 162, 22), (252, 180, 34), (255, 196, 52),
                    (255, 210, 77)])
    # Yolk gloss: bright highlight upper-left + specular dot.
    fill_ellipse(478, 508, 38, 20, (255, 232, 150))
    fill_ellipse(470, 500, 13, 7, (255, 246, 214))
    # Warm light bounce on the yolk's lower edge.
    fill_ellipse(516, 618, 44, 11, (255, 176, 60))
    # Salt + pepper specks on the white.
    for _ in range(60):
        ang = rnd.uniform(0, 2 * math.pi)
        rr = 0.5 + 0.45 * rnd.random()
        x = 512 + int(rr * 195 * math.cos(ang))
        y = 560 + int(rr * 140 * math.sin(ang))
        if math.hypot(x - 512, (y - 545) * 1.07) < 100:
            continue
        col = (40, 30, 20) if rnd.random() < 0.5 else (255, 255, 255)
        set_px(x, y, col[0], col[1], col[2])


def draw_bacon():
    """Two crispy bacon strips draped over the nest's lower-left edge."""
    def strip(points, width):
        # Meaty red body with a lighter red centre.
        stroke_polyline(points, width, (158, 50, 34))
        stroke_polyline(points, max(2, width - 8), (182, 66, 44))
        # Fatty pale stripe down the middle.
        mid = [(x, y - 3) for x, y in points]
        stroke_polyline(mid, max(2, width // 4), (232, 172, 128))
        # A few crisp dark flecks along the strip.
        for px, py in points[::3]:
            fill_circle(px + rnd.randint(-6, 6), py + rnd.randint(-6, 6),
                        2, (110, 32, 20))

    pts1 = []
    for i in range(0, 121, 8):
        t = i / 120.0
        pts1.append((306 + int(168 * t), 698 + int(12 * math.sin(t * 2.4)) - int(14 * t)))
    strip(pts1, 42)
    pts2 = []
    for i in range(0, 121, 8):
        t = i / 120.0
        pts2.append((318 + int(158 * t), 744 + int(11 * math.sin(t * 2.1 + 1.0)) - int(10 * t)))
    strip(pts2, 40)


def draw_tomato():
    """A roasted tomato wedge on the right of the plate."""
    # Wedge: curved outer skin, pointed tip toward the plate centre.
    skin = [(700, 700)]
    for k in range(9):
        a = math.radians(200 + k * 12)
        skin.append((716 + int(62 * math.cos(a)), 652 + int(62 * math.sin(a))))
    skin.append((700, 700))
    poly_fill(skin, (192, 57, 32))
    flesh = [(700, 692)]
    for k in range(9):
        a = math.radians(200 + k * 12)
        flesh.append((716 + int(50 * math.cos(a)), 652 + int(50 * math.sin(a))))
    flesh.append((700, 692))
    poly_fill(flesh, (224, 92, 56))
    # Seeds.
    for sx, sy in ((706, 640), (722, 628), (700, 664), (730, 652)):
        fill_ellipse(sx, sy, 6, 4, (246, 196, 140))
    # Roast char flecks + gloss.
    for _ in range(12):
        fill_circle(rnd.randint(672, 768), rnd.randint(600, 706), 2, (120, 34, 18))
    fill_ellipse(726, 606, 22, 7, (255, 150, 110))


def draw_herbs():
    """Chopped parsley + chives scattered over egg and nest."""
    greens = [(34, 110, 40), (46, 139, 52), (27, 94, 32), (76, 175, 80)]
    for _ in range(64):
        ang = rnd.uniform(0, 2 * math.pi)
        rr = math.sqrt(rnd.random())
        x = 512 + int(rr * 250 * math.cos(ang))
        y = 575 + int(rr * 190 * math.sin(ang))
        col = greens[rnd.randint(0, len(greens) - 1)]
        ln = rnd.randint(4, 9)
        a2 = rnd.uniform(0, 2 * math.pi)
        for s in range(ln):
            set_px(x + int(s * math.cos(a2)), y + int(s * math.sin(a2)),
                   col[0], col[1], col[2])
    # One proud parsley sprig on the yolk's edge.
    pts = [(560, 600), (566, 588), (572, 576)]
    stroke_polyline(pts, 3, (34, 110, 40))
    for lx, ly in ((572, 576), (566, 584), (578, 584)):
        fill_ellipse(lx, ly, 7, 4, (46, 139, 52))


def draw_steam():
    """Three soft steam wisps rising off the hot egg."""
    for phase, cx0, amp in ((0.0, 470, 14), (1.6, 512, 18), (3.1, 556, 13)):
        for y in range(280, 470):
            t = (470 - y) / 190.0  # 0 at the egg, 1 at the top
            cx = cx0 + int(amp * math.sin(y * 0.028 + phase))
            half = int(26 * (1.0 - 0.5 * t) + 5)
            # Faint grey edge gives the white wisp definition on cream.
            for x in range(cx - half + 3, cx + half + 4):
                d = abs(x - (cx + 3)) / max(1, half)
                blend_px(x, y, 196, 186, 168, 0.10 * (1.0 - d * d))
            alpha = 0.32 * (1.0 - t * 0.7)
            for x in range(cx - half, cx + half + 1):
                d = abs(x - cx) / max(1, half)
                blend_px(x, y, 255, 252, 246, alpha * (1.0 - d * d))


def main():
    import time
    t0 = time.time()
    draw_background()
    draw_coffee_cup()
    draw_plate()
    draw_rosti()
    draw_egg()
    draw_bacon()
    draw_tomato()
    draw_herbs()
    draw_steam()
    # Caption: clear a clean band on the table first, then draw the text.
    for y in range(944, 984):
        c = table_color(y)
        row_fill(y, 240, 784, c[0], c[1], c[2])
    draw_text("ONE EGG. ONE LEGEND.", 512, 948, 4, (80, 48, 20))
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR") or "/output"
    in_dir = os.environ.get("MAKEFUN_INPUT_DIR") or "/input"
    _ = in_dir  # no input files needed; the dish is drawn procedurally
    os.makedirs(out_dir, exist_ok=True)
    path = os.path.join(out_dir, "entry.png")
    size = write_png(path)
    dt = time.time() - t0
    print(f"wrote {path}: {size} bytes, {W}x{H}, {dt:.1f}s")


if __name__ == "__main__":
    main()
