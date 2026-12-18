#!/usr/bin/env python3
"""Procedural make.fun entry: "Proud Little Baker" — 1024x1024 PNG, stdlib only.

A tiny earnest kitchen robot, dusted in flour and wearing a tilted chef
hat, holds a hilariously lopsided sourdough loaf overhead like a trophy.
Painted with filled shapes on a 2048x2048 canvas, box-downscaled to
1024x1024 and PNG-encoded with zlib. Deterministic; no network, secrets,
or dependencies. Falls back to ./output/entry.png locally when /output
is absent.
"""
import math
import os
import struct
import zlib
from pathlib import Path

S = 2
W = H = 1024 * S
px = bytearray(W * H * 3)


def span(y, x0, x1, c, a=255):
    if y < 0 or y >= H:
        return
    x0 = max(0, x0)
    x1 = min(W - 1, x1)
    if x1 < x0:
        return
    i = (y * W + x0) * 3
    n = x1 - x0 + 1
    if a == 255:
        px[i : i + n * 3] = bytes(c) * n
    else:
        ia = 255 - a
        for k in range(i, i + n * 3, 3):
            px[k] = (c[0] * a + px[k] * ia) // 255
            px[k + 1] = (c[1] * a + px[k + 1] * ia) // 255
            px[k + 2] = (c[2] * a + px[k + 2] * ia) // 255


def rect(x, y, w, h, c, a=255):
    for yy in range(int(y * S), int((y + h) * S)):
        span(yy, int(x * S), int((x + w) * S) - 1, c, a)


def ellipse(cx, cy, rx, ry, c, a=255):
    y0, y1 = int((cy - ry) * S), int((cy + ry) * S)
    for yy in range(y0, y1 + 1):
        t = ((yy / S) - cy) / ry
        if abs(t) > 1:
            continue
        dx = rx * math.sqrt(1 - t * t)
        span(yy, int((cx - dx) * S), int((cx + dx) * S), c, a)


def rrect(x, y, w, h, r, c, a=255):
    rect(x + r, y, w - 2 * r, h, c, a)
    rect(x, y + r, w, h - 2 * r, c, a)
    for cx, cy in ((x + r, y + r), (x + w - r, y + r),
                   (x + r, y + h - r), (x + w - r, y + h - r)):
        ellipse(cx, cy, r, r, c, a)


def poly(pts, c, a=255):
    ys = [p[1] for p in pts]
    for yy in range(int(min(ys) * S), int(max(ys) * S) + 1):
        y = yy / S
        xs = []
        for i in range(len(pts)):
            x1, y1 = pts[i]
            x2, y2 = pts[(i + 1) % len(pts)]
            if (y1 <= y < y2) or (y2 <= y < y1):
                xs.append(x1 + (y - y1) * (x2 - x1) / (y2 - y1))
        xs.sort()
        for i in range(0, len(xs) - 1, 2):
            span(yy, int(xs[i] * S), int(xs[i + 1] * S), c, a)


def line(x1, y1, x2, y2, w, c, a=255):
    steps = max(2, int(math.hypot(x2 - x1, y2 - y1) * 2))
    for i in range(steps + 1):
        t = i / steps
        ellipse(x1 + (x2 - x1) * t, y1 + (y2 - y1) * t, w / 2, w / 2, c, a)


def arc(cx, cy, rx, ry, a0, a1, w, c, alpha=255):
    steps = 90
    for i in range(steps + 1):
        t = a0 + (a1 - a0) * i / steps
        ellipse(cx + rx * math.cos(t), cy + ry * math.sin(t), w / 2, w / 2, c, alpha)


def sparkle(cx, cy, r, c, a=255):
    pts = []
    for i in range(8):
        ang = i * math.pi / 4 - math.pi / 2
        rad = r if i % 2 == 0 else r * 0.32
        pts.append((cx + rad * math.cos(ang), cy + rad * math.sin(ang)))
    poly(pts, c, a)


# Palette
INK = (39, 55, 72)
TEAL = (84, 182, 166)
TEAL_D = (52, 138, 128)
TEAL_L = (140, 216, 200)
CREAM = (255, 248, 232)
RED = (228, 87, 46)
PINK = (248, 150, 140)
CRUST = (216, 132, 52)
CRUST_L = (244, 178, 92)
CRUST_D = (150, 84, 32)
WOOD = (176, 116, 66)
WOOD_D = (140, 88, 48)
WHITE = (255, 253, 248)


def loaf_points(cx, cy, rx, ry, grow=0.0):
    """Lopsided loaf silhouette: plump left, drooping narrow right end."""
    pts = []
    tilt = -0.10
    for i in range(72):
        t = i / 72 * 2 * math.pi
        ct, st = math.cos(t), math.sin(t)
        # Right side (ct>0) sags down and pinches; left side stays proud.
        sag = 96 * max(0.0, ct) ** 2
        pinch = 1.0 - 0.30 * max(0.0, ct) ** 2
        x = (rx + grow) * ct
        y = (ry + grow) * st * pinch + sag * (0.35 + 0.65 * max(0.0, st + 0.4))
        if st > 0:  # flatter bottom
            y *= 0.88
        xr = x * math.cos(tilt) - y * math.sin(tilt)
        yr = x * math.sin(tilt) + y * math.cos(tilt)
        pts.append((cx + xr, cy + yr))
    return pts


def draw():
    # Warm kitchen wall: vertical gradient + soft halo behind the robot.
    for yy in range(H):
        t = yy / H
        c = (int(255 - 18 * t), int(243 - 42 * t), int(214 - 66 * t))
        span(yy, 0, W - 1, c)
    ellipse(512, 430, 405, 405, (255, 233, 178), 150)
    ellipse(512, 430, 330, 330, (255, 240, 198), 150)
    # Subtle wall tiles.
    for gx in range(64, 1024, 128):
        rect(gx, 0, 3, 800, (255, 255, 255), 55)
    for gy in range(96, 800, 128):
        rect(0, gy, 1024, 3, (255, 255, 255), 55)

    # Hanging utensils, kept to the edges for a clean silhouette.
    line(96, 60, 96, 150, 7, INK, 170)
    ellipse(96, 185, 30, 42, (196, 208, 216))
    ellipse(96, 185, 20, 32, (222, 232, 238))
    line(928, 60, 928, 140, 7, INK, 170)
    rrect(898, 140, 60, 86, 14, (196, 208, 216))
    for dx in (-18, 0, 18):
        rect(928 + dx - 3, 152, 6, 62, (150, 168, 180))

    # Counter.
    rect(0, 798, 1024, 226, WOOD)
    rect(0, 798, 1024, 20, (205, 146, 88))
    for gy in (862, 926, 986):
        rect(0, gy, 1024, 5, WOOD_D, 120)
    ellipse(512, 884, 300, 42, (90, 52, 28), 90)  # soft shadow

    # Mixing bowl (left) and rolling pin (right) on the counter.
    poly([(92, 792), (252, 792), (226, 862), (118, 862)], RED)
    ellipse(172, 792, 80, 17, (255, 214, 190))
    ellipse(172, 790, 66, 12, CREAM)
    line(196, 786, 258, 706, 13, WOOD_D)
    ellipse(262, 700, 17, 17, WOOD_D)
    line(742, 850, 928, 818, 44, (232, 190, 132))
    line(742, 850, 928, 818, 44, (0, 0, 0), 0)
    line(716, 855, 752, 848, 20, WOOD_D)
    line(918, 820, 954, 813, 20, WOOD_D)
    # Scattered flour on the counter.
    for cx, cy, rx in ((330, 880, 62), (700, 896, 74), (512, 922, 96), (210, 916, 48)):
        ellipse(cx, cy, rx, 13, WHITE, 150)

    # ---- Robot legs and shoes ----
    rect(442, 800, 34, 58, TEAL_D)
    rect(548, 800, 34, 58, TEAL_D)
    ellipse(452, 872, 58, 24, INK)
    ellipse(452, 864, 58, 24, RED)
    ellipse(572, 872, 58, 24, INK)
    ellipse(572, 864, 58, 24, RED)
    ellipse(430, 856, 20, 8, WHITE, 130)
    ellipse(550, 856, 20, 8, WHITE, 130)

    # ---- Arms raised to the loaf (behind body, in front of halo) ----
    for sx, hx, hy in ((398, 268, 392), (626, 772, 408)):
        line(sx, 668, hx, hy, 54, INK)
        line(sx, 668, hx, hy, 40, TEAL)
        line(sx, 668, hx, hy, 16, TEAL_L, 160)
    # Shoulder joints.
    for sx in (398, 626):
        ellipse(sx, 668, 42, 42, INK)
        ellipse(sx, 668, 34, 34, TEAL_D)
        ellipse(sx, 668, 15, 15, (255, 205, 92))

    # ---- Body with apron ----
    rrect(376, 606, 272, 222, 66, INK)
    rrect(386, 616, 252, 202, 58, TEAL)
    ellipse(452, 668, 66, 40, TEAL_L, 120)  # sheen
    poly([(440, 640), (584, 640), (606, 812), (418, 812)], INK)
    poly([(448, 648), (576, 648), (596, 804), (428, 804)], CREAM)
    rect(448, 648, 128, 16, RED)
    # Apron pocket with a heart.
    rrect(472, 736, 80, 58, 12, (255, 232, 205))
    rrect(472, 736, 80, 58, 12, (0, 0, 0), 0)
    ellipse(498, 762, 15, 15, RED)
    ellipse(526, 762, 15, 15, RED)
    poly([(484, 766), (540, 766), (512, 796)], RED)
    # Belly light peeking above the apron.
    ellipse(512, 700, 26, 26, INK)
    ellipse(512, 700, 19, 19, (255, 205, 92))

    # ---- Head ----
    # Ear knobs.
    for ex in (356, 668):
        ellipse(ex, 528, 30, 44, INK)
        ellipse(ex, 528, 22, 36, RED)
        ellipse(ex, 528, 10, 18, (255, 180, 150))
    rrect(362, 420, 300, 216, 84, INK)
    rrect(372, 430, 280, 196, 76, TEAL)
    ellipse(448, 472, 84, 34, TEAL_L, 130)
    # Face screen.
    rrect(398, 458, 228, 150, 62, INK)
    rrect(406, 466, 212, 134, 56, (32, 48, 64))
    # Big earnest eyes looking up at the loaf.
    for ex in (468, 556):
        ellipse(ex, 522, 34, 42, WHITE)
        ellipse(ex, 508, 19, 25, INK)
        ellipse(ex - 7, 496, 8, 11, WHITE)
        ellipse(ex + 8, 520, 5, 7, WHITE, 200)
    # Raised happy brows.
    arc(468, 486, 36, 22, math.pi * 1.12, math.pi * 1.88, 9, CREAM)
    arc(556, 486, 36, 22, math.pi * 1.12, math.pi * 1.88, 9, CREAM)
    # Open proud smile.
    arc(512, 544, 42, 36, math.pi * 0.05, math.pi * 0.95, 13, CREAM)
    ellipse(512, 576, 17, 9, (255, 140, 140))
    # Rosy cheeks.
    ellipse(436, 562, 24, 15, PINK, 190)
    ellipse(588, 562, 24, 15, PINK, 190)

    # ---- Tilted chef hat, dusted with flour ----
    hat = [(428, 446), (596, 424), (590, 372), (434, 392)]
    poly([(x, y + 8) for x, y in hat], INK)
    poly(hat, WHITE)
    for cx, cy, r in ((448, 384, 52), (512, 352, 62), (576, 374, 50)):
        ellipse(cx, cy + 7, r, r * 0.82, INK)
    for cx, cy, r in ((448, 384, 52), (512, 352, 62), (576, 374, 50)):
        ellipse(cx, cy, r, r * 0.82, WHITE)
    ellipse(486, 340, 34, 20, (255, 255, 255))
    poly(hat, WHITE)
    line(436, 404, 590, 384, 7, (226, 232, 238))

    # ---- The hilariously lopsided loaf, held overhead ----
    poly(loaf_points(500, 238, 308, 172, grow=9), CRUST_D)
    poly(loaf_points(500, 238, 308, 172), CRUST)
    poly(loaf_points(474, 208, 266, 140), CRUST_L)
    poly(loaf_points(446, 186, 198, 98), (250, 198, 122))
    # A bulge swelling on the proud left side; the right end just sags.
    ellipse(268, 252, 74, 96, CRUST_L, 110)
    # Score slashes opening pale along the top.
    for cx, cy, ln in ((340, 182, 76), (478, 150, 92), (616, 176, 78)):
        line(cx - ln / 2, cy + 16, cx + ln / 2, cy - 16, 26, CRUST_D)
        line(cx - ln / 2, cy + 13, cx + ln / 2, cy - 19, 17, (255, 232, 190))
    # Flour dusting on the crust.
    for cx, cy, rx, ry in ((300, 262, 44, 18), (560, 262, 58, 20),
                           (700, 300, 40, 16), (430, 300, 36, 14)):
        ellipse(cx, cy, rx, ry, WHITE, 165)

    # Hands gripping the loaf sides (over the crust).
    for hx, hy in ((238, 368), (786, 396)):
        ellipse(hx, hy, 44, 44, INK)
        ellipse(hx, hy, 36, 36, TEAL)
        for dx, dy in ((-20, -24), (2, -32), (24, -22)):
            ellipse(hx + dx, hy + dy, 15, 15, INK)
            ellipse(hx + dx, hy + dy, 11, 11, TEAL_L)

    # Squished chef hat peeking out under the loaf's weight.
    for cx, cy, r in ((420, 408, 54), (512, 392, 64), (604, 406, 52)):
        ellipse(cx, cy + 6, r, r * 0.62, INK)
    for cx, cy, r in ((420, 408, 54), (512, 392, 64), (604, 406, 52)):
        ellipse(cx, cy, r, r * 0.62, WHITE)
    poly([(428, 452), (596, 440), (592, 402), (432, 412)], INK)
    poly([(436, 446), (588, 435), (584, 404), (440, 413)], WHITE)
    line(444, 424, 584, 414, 6, (226, 232, 238))

    # Flour dust on robot + puffs + sparkles: the proud finish.
    for cx, cy, rx, ry in ((410, 470, 30, 14), (620, 486, 26, 12),
                           (452, 782, 34, 13), (590, 700, 24, 11),
                           (512, 428, 40, 12)):
        ellipse(cx, cy, rx, ry, WHITE, 175)
    for cx, cy, r in ((196, 300, 30), (232, 262, 22), (842, 250, 28),
                      (872, 300, 20), (512, 84, 24)):
        ellipse(cx, cy, r, r * 0.72, WHITE, 170)
    for cx, cy, r in ((150, 470, 26), (884, 520, 30), (820, 120, 22),
                      (196, 128, 20), (700, 96, 18)):
        sparkle(cx, cy, r, (255, 190, 70))


def encode_png():
    # Box-downscale 2048 -> 1024, then filter-0 rows + zlib.
    raw = bytearray()
    for y in range(1024):
        raw.append(0)
        r0 = (2 * y) * W * 3
        r1 = (2 * y + 1) * W * 3
        for x in range(1024):
            i0 = r0 + 6 * x
            i1 = r1 + 6 * x
            raw.append((px[i0] + px[i0 + 3] + px[i1] + px[i1 + 3]) >> 2)
            raw.append((px[i0 + 1] + px[i0 + 4] + px[i1 + 1] + px[i1 + 4]) >> 2)
            raw.append((px[i0 + 2] + px[i0 + 5] + px[i1 + 2] + px[i1 + 5]) >> 2)
    comp = zlib.compress(bytes(raw), 9)

    def chunk(tag, data):
        body = tag + data
        return struct.pack(">I", len(data)) + body + struct.pack(">I", zlib.crc32(body))

    ihdr = struct.pack(">IIBBBBB", 1024, 1024, 8, 2, 0, 0, 0)
    return b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr) + chunk(b"IDAT", comp) + chunk(b"IEND", b"")


def main():
    draw()
    data = encode_png()
    out = Path("/output")
    if not out.is_dir():
        out = Path(__file__).resolve().parent / "output"
    out.mkdir(parents=True, exist_ok=True)
    (out / "entry.png").write_bytes(data)


if __name__ == "__main__":
    main()
