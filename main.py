#!/usr/bin/env python3
"""Wordless sight gag: the world's worst guard dog proudly holds a ladder
steady while a raccoon, a squirrel and a mouse raid the cookie jar.
Pure standard library rasterizer; writes a deterministic 1024x1024 PNG.
"""
import math
import os
import struct
import zlib

W = H = 1024
SS = 2                      # supersample factor, downsampled at the end
CW, CH = W * SS, H * SS

# ---- palette -------------------------------------------------------------
CREAM   = (250, 238, 214)
WALL    = (196, 226, 220)
WALL_D  = (168, 205, 198)
FLOOR   = (176, 124, 84)
FLOOR_D = (150, 102, 66)
NIGHT   = (38, 54, 96)
MOON    = (252, 230, 150)
COUNTER = (245, 222, 184)
CABINET = (88, 140, 150)
CAB_D   = (66, 112, 122)
WOOD    = (166, 112, 62)
WOOD_D  = (128, 82, 42)
DOG     = (232, 178, 106)
DOG_D   = (198, 138, 72)
DOG_L   = (252, 226, 182)
EAR     = (146, 94, 52)
NAVY    = (44, 62, 110)
RED     = (204, 62, 62)
GOLD    = (250, 196, 64)
PINK    = (248, 150, 150)
TONGUE  = (240, 110, 130)
DARK    = (52, 38, 32)
WHITE   = (255, 252, 246)
GREY    = (138, 146, 158)
GREY_D  = (96, 104, 118)
GREY_L  = (214, 220, 228)
MASK    = (58, 62, 74)
ORANGE  = (226, 130, 58)
ORANGE_D= (188, 96, 40)
CREAM_B = (252, 232, 196)
MOUSE   = (168, 160, 176)
MOUSE_D = (128, 118, 140)
COOKIE  = (216, 154, 82)
COOKIE_D= (170, 112, 52)
CHOC    = (96, 58, 38)
GLASS   = (196, 232, 240)
SACK    = (150, 118, 84)
SACK_D  = (118, 90, 60)
GREEN   = (96, 168, 96)

canvas = bytearray(bytes(WALL) * (CW * CH))


def _span(y, x0, x1, col):
    if y < 0 or y >= CH:
        return
    x0 = max(0, x0); x1 = min(CW - 1, x1)
    if x1 < x0:
        return
    i = (y * CW + x0) * 3
    canvas[i:i + (x1 - x0 + 1) * 3] = bytes(col) * (x1 - x0 + 1)


def rect(x, y, w, h, col):
    for yy in range(int(y * SS), int((y + h) * SS)):
        _span(yy, int(x * SS), int((x + w) * SS) - 1, col)


def ellipse(cx, cy, rx, ry, col, rot=0.0):
    if rot == 0.0:
        for yy in range(int((cy - ry) * SS), int((cy + ry) * SS) + 1):
            t = (yy / SS - cy) / ry
            if abs(t) > 1:
                continue
            dx = rx * math.sqrt(1 - t * t)
            _span(yy, int((cx - dx) * SS), int((cx + dx) * SS), col)
        return
    # rotated: stamp scanline-by-scanline via inverse rotation test on rows
    c, s = math.cos(rot), math.sin(rot)
    R = max(rx, ry)
    for yy in range(int((cy - R) * SS), int((cy + R) * SS) + 1):
        py = yy / SS - cy
        # solve for x range numerically with a coarse-to-fine sweep
        lo = None; hi = None
        steps = int(2 * R) + 1
        for i in range(steps + 1):
            px = -R + 2 * R * i / steps
            u = (px * c + py * s) / rx
            v = (-px * s + py * c) / ry
            if u * u + v * v <= 1.0:
                if lo is None:
                    lo = px
                hi = px
        if lo is not None:
            _span(yy, int((cx + lo) * SS), int((cx + hi) * SS), col)


def circle(cx, cy, r, col):
    ellipse(cx, cy, r, r, col)


def poly(pts, col):
    ys = [p[1] for p in pts]
    for yy in range(int(min(ys) * SS), int(max(ys) * SS) + 1):
        py = yy / SS
        xs = []
        n = len(pts)
        for i in range(n):
            x1, y1 = pts[i]; x2, y2 = pts[(i + 1) % n]
            if (y1 <= py < y2) or (y2 <= py < y1):
                xs.append(x1 + (py - y1) * (x2 - x1) / (y2 - y1))
        xs.sort()
        for i in range(0, len(xs) - 1, 2):
            _span(yy, int(xs[i] * SS), int(xs[i + 1] * SS), col)


def line(x1, y1, x2, y2, w, col):
    dist = math.hypot(x2 - x1, y2 - y1)
    steps = max(2, int(dist * 2))
    for i in range(steps + 1):
        t = i / steps
        circle(x1 + (x2 - x1) * t, y1 + (y2 - y1) * t, w / 2, col)


def arc(cx, cy, rx, ry, a0, a1, w, col):
    steps = 90
    prev = None
    for i in range(steps + 1):
        a = a0 + (a1 - a0) * i / steps
        p = (cx + rx * math.cos(a), cy + ry * math.sin(a))
        if prev:
            line(prev[0], prev[1], p[0], p[1], w, col)
        prev = p


def outline_ellipse(cx, cy, rx, ry, w, col, rot=0.0):
    ellipse(cx, cy, rx + w, ry + w, col, rot)


def cookie(cx, cy, r):
    circle(cx, cy, r, COOKIE_D)
    circle(cx, cy - r * 0.06, r * 0.92, COOKIE)
    for dx, dy in [(-0.4, -0.3), (0.3, -0.45), (0.05, 0.1),
                   (-0.35, 0.4), (0.45, 0.35), (0.0, -0.05)]:
        circle(cx + dx * r, cy + dy * r, r * 0.16, CHOC)


def sparkle(cx, cy, r, col=GOLD):
    poly([(cx, cy - r), (cx + r * 0.28, cy - r * 0.28), (cx + r, cy),
          (cx + r * 0.28, cy + r * 0.28), (cx, cy + r),
          (cx - r * 0.28, cy + r * 0.28), (cx - r, cy),
          (cx - r * 0.28, cy - r * 0.28)], col)


def star(cx, cy, r, col):
    pts = []
    for i in range(10):
        a = -math.pi / 2 + i * math.pi / 5
        rr = r if i % 2 == 0 else r * 0.45
        pts.append((cx + rr * math.cos(a), cy + rr * math.sin(a)))
    poly(pts, col)


# ---- room ----------------------------------------------------------------
def room():
    rect(0, 0, W, 800, WALL)
    # wall tiles
    for x in range(0, W, 128):
        rect(x, 0, 4, 800, WALL_D)
    for y in range(0, 800, 128):
        rect(0, y, W, 4, WALL_D)
    # floor
    rect(0, 800, W, 224, FLOOR)
    for i in range(6):
        rect(0, 800 + i * 38, W, 4, FLOOR_D)
    for x in range(-200, W, 220):
        line(x, 1024, x + 130, 800, 4, FLOOR_D)
    # window with moon, top-left
    rect(56, 52, 236, 268, WOOD_D)
    rect(72, 68, 204, 236, NIGHT)
    circle(218, 140, 42, MOON)
    circle(200, 128, 38, NIGHT)
    for sx, sy in [(110, 110), (150, 200), (250, 240), (105, 262), (255, 95)]:
        sparkle(sx, sy, 11, (255, 244, 190))
    rect(168, 68, 10, 236, WOOD_D)
    rect(72, 178, 204, 10, WOOD_D)
    # hanging pans / utensils silhouettes, top centre (no lettering)
    line(430, 40, 430, 96, 7, GREY_D); circle(430, 140, 46, GREY_D)
    circle(430, 140, 34, GREY)
    line(540, 40, 540, 110, 7, GREY_D); ellipse(540, 152, 30, 44, GREY_D)
    ellipse(540, 152, 20, 34, GREY)
    # shelf with plain jars
    rect(596, 118, 380, 16, WOOD)
    for jx, jc in [(640, RED), (720, GOLD), (800, GREEN), (880, ORANGE)]:
        rect(jx, 58, 52, 60, GLASS)
        rect(jx + 4, 84, 44, 30, jc)
        rect(jx - 3, 48, 58, 14, WOOD_D)


def counter():
    # cabinet block on the right
    rect(612, 452, 412, 360, CABINET)
    rect(612, 452, 412, 18, CAB_D)
    for dx in (640, 792):
        rect(dx, 500, 132, 130, CAB_D)
        rect(dx + 10, 510, 112, 110, CABINET)
        circle(dx + 66, 648, 9, GOLD)
        rect(dx, 668, 132, 118, CAB_D)
        rect(dx + 10, 678, 112, 98, CABINET)
        circle(dx + 66, 664, 9, GOLD)
    # counter top
    rect(592, 416, 432, 40, COUNTER)
    rect(592, 448, 432, 10, WOOD)
    # open drawer spilling a cookie trail (left end of cabinet)
    poly([(612, 470), (500, 500), (500, 560), (612, 545)], WOOD)
    poly([(612, 470), (500, 500), (612, 512)], WOOD_D)
    cookie(548, 508, 24)
    cookie(596, 496, 20)


def jar():
    # big glass cookie jar on the counter, lid flipped open
    ellipse(884, 420, 100, 13, (214, 190, 150))  # soft shadow on counter
    rect(796, 252, 176, 164, GLASS)
    ellipse(884, 416, 88, 14, GLASS)
    ellipse(884, 252, 88, 16, GLASS)
    # cookies inside
    for cx, cy, r in [(838, 372, 40), (918, 378, 42), (880, 322, 44),
                      (830, 300, 34), (934, 306, 34)]:
        cookie(cx, cy, r)
    # glass shine
    line(822, 282, 822, 392, 14, WHITE)
    line(946, 282, 946, 360, 9, WHITE)
    # rim + flipped lid leaning behind
    ellipse(884, 252, 92, 18, WOOD_D)
    ellipse(884, 250, 78, 13, CREAM)
    ellipse(986, 300, 52, 20, WOOD, rot=0.9)
    circle(1006, 262, 14, WOOD_D)
    sparkle(782, 214, 22)
    sparkle(972, 190, 17)
    sparkle(884, 168, 14)


def ladder():
    # diagonal ladder the dog is holding: floor (452,946) to counter (690,430)
    line(452, 946, 676, 424, 26, WOOD_D)
    line(452, 946, 676, 424, 16, WOOD)
    line(560, 946, 784, 424, 26, WOOD_D)
    line(560, 946, 784, 424, 16, WOOD)
    for i in range(1, 7):
        t = i / 7
        x1 = 452 + (676 - 452) * t; y1 = 946 + (424 - 946) * t
        x2 = 560 + (784 - 560) * t; y2 = y1
        line(x1, y1, x2, y2, 18, WOOD_D)
        line(x1, y1, x2, y2, 11, (196, 142, 84))


# ---- characters ----------------------------------------------------------
def dog():
    # wagging tail with motion arcs (left), dark so it never reads as an arm
    arc(96, 700, 74, 74, -2.5, -0.4, 12, DOG_D)
    arc(96, 700, 110, 110, -2.5, -0.5, 10, DOG_D)
    line(204, 824, 84, 668, 46, DOG_D)
    ellipse(78, 656, 26, 44, DOG_L, rot=0.55)
    # hind legs + feet
    ellipse(238, 872, 86, 66, DOG_D)
    ellipse(420, 872, 86, 66, DOG_D)
    ellipse(216, 946, 78, 30, DOG)
    ellipse(446, 946, 78, 30, DOG)
    for fx in (216, 446):
        for dx in (-34, 0, 34):
            line(fx + dx, 928, fx + dx, 952, 6, DOG_D)
    # body
    ellipse(330, 700, 176, 218, DOG)
    ellipse(330, 736, 118, 168, DOG_L)
    # front arms reaching right to grip the ladder rails, holding it steady
    line(448, 604, 540, 644, 62, DOG)
    line(466, 716, 548, 752, 64, DOG)
    # paws wrapped around the left rail, fingers curled over it
    circle(546, 650, 42, DOG)
    circle(556, 756, 44, DOG)
    for dx in (-22, 0, 22):
        line(546 + dx, 620, 546 + dx, 650, 7, DOG_D)
        line(556 + dx, 726, 556 + dx, 754, 7, DOG_D)
    # strain / effort marks: he is really holding that ladder
    line(500, 560, 478, 532, 8, DOG_D)
    line(528, 548, 518, 514, 8, DOG_D)
    # ears
    ellipse(176, 420, 58, 128, EAR, rot=0.35)
    ellipse(488, 420, 58, 128, EAR, rot=-0.35)
    ellipse(188, 436, 32, 92, DOG_D, rot=0.35)
    ellipse(476, 436, 32, 92, DOG_D, rot=-0.35)
    # head
    ellipse(332, 420, 178, 164, DOG)
    ellipse(332, 470, 128, 104, DOG_L)          # muzzle area
    # guard cap, tipped jauntily
    poly([(196, 330), (238, 222), (420, 206), (472, 316), (400, 352),
          (258, 356)], NAVY)
    ellipse(332, 348, 148, 30, NAVY)
    ellipse(332, 356, 196, 26, (32, 46, 84))     # brim
    star(332, 282, 30, GOLD)
    circle(332, 282, 9, NAVY)
    # proud raised brows, eyes looking up-right at the thieves
    arc(262, 392, 44, 30, math.pi * 1.15, math.pi * 1.85, 11, EAR)
    arc(402, 392, 44, 30, math.pi * 1.15, math.pi * 1.85, 11, EAR)
    ellipse(262, 428, 34, 40, WHITE)
    ellipse(402, 428, 34, 40, WHITE)
    circle(278, 410, 17, DARK)
    circle(418, 410, 17, DARK)
    circle(284, 402, 6, WHITE)
    circle(424, 402, 6, WHITE)
    # nose + huge grin + tongue
    ellipse(332, 486, 44, 32, DARK)
    ellipse(318, 474, 16, 10, (110, 96, 92))
    arc(332, 500, 92, 66, math.pi * 0.12, math.pi * 0.88, 13, DARK)
    poly([(292, 548), (372, 548), (360, 632), (332, 650), (304, 632)],
         TONGUE)
    line(332, 566, 332, 626, 7, (214, 84, 106))
    # blush
    ellipse(208, 506, 34, 20, PINK)
    ellipse(456, 506, 34, 20, PINK)
    # collar + guard badge
    arc(332, 566, 128, 60, math.pi * 0.08, math.pi * 0.92, 30, RED)
    circle(332, 640, 34, GOLD)
    circle(332, 640, 26, (252, 214, 110))
    star(332, 640, 17, (196, 140, 30))


def raccoon():
    # climbing the ladder, centre-right, cheeks stuffed, cookie in paw
    cx, cy = 648, 606
    # striped tail curling behind
    for i, (tx, ty, r) in enumerate([(548, 640, 34), (522, 596, 36),
                                     (520, 546, 34), (540, 500, 30)]):
        circle(tx, ty, r, GREY if i % 2 == 0 else MASK)
    # legs on rungs
    line(cx - 30, cy + 96, cx - 66, cy + 168, 40, GREY_D)
    line(cx + 44, cy + 96, cx + 78, cy + 160, 40, GREY_D)
    ellipse(cx - 74, cy + 176, 34, 16, MASK)
    ellipse(cx + 86, cy + 168, 34, 16, MASK)
    # body + bulging sack on its back
    ellipse(cx - 92, cy - 6, 62, 84, SACK, rot=0.3)
    ellipse(cx - 92, cy - 78, 30, 24, SACK_D)
    cookie(cx - 108, cy - 96, 26)
    cookie(cx - 66, cy - 100, 22)
    ellipse(cx, cy + 30, 92, 108, GREY)
    ellipse(cx + 8, cy + 52, 58, 76, GREY_L)
    # arm up holding a cookie high, other paw gripping rail
    line(cx + 66, cy - 30, cx + 150, cy - 96, 36, GREY)
    circle(cx + 154, cy - 100, 24, MASK)
    cookie(cx + 186, cy - 128, 40)
    line(cx - 70, cy - 10, cx - 128, cy + 62, 36, GREY)
    circle(cx - 132, cy + 68, 24, MASK)
    # head
    circle(cx - 62, cy - 128, 30, GREY_D)   # ears
    circle(cx + 66, cy - 128, 30, GREY_D)
    circle(cx - 62, cy - 128, 16, PINK)
    circle(cx + 66, cy - 128, 16, PINK)
    ellipse(cx, cy - 84, 88, 76, GREY)
    # bulging stuffed cheeks
    circle(cx - 66, cy - 38, 40, GREY_L)
    circle(cx + 68, cy - 38, 40, GREY_L)
    ellipse(cx, cy - 44, 46, 36, GREY_L)
    # burglar mask band
    ellipse(cx, cy - 96, 86, 34, MASK)
    ellipse(cx - 34, cy - 98, 24, 20, WHITE)
    ellipse(cx + 36, cy - 98, 24, 20, WHITE)
    circle(cx - 28, cy - 104, 11, DARK)     # gleeful eyes looking up
    circle(cx + 42, cy - 104, 11, DARK)
    circle(cx - 24, cy - 108, 4, WHITE)
    circle(cx + 46, cy - 108, 4, WHITE)
    # nose + smug grin with crumbs
    ellipse(cx + 2, cy - 56, 17, 12, DARK)
    arc(cx + 2, cy - 52, 38, 26, math.pi * 0.15, math.pi * 0.85, 8, DARK)
    for dx, dy in [(-52, -6), (58, -2), (-30, 14), (40, 16)]:
        circle(cx + dx, cy + dy, 6, COOKIE_D)
    ellipse(cx - 84, cy - 58, 20, 12, PINK)
    ellipse(cx + 88, cy - 58, 20, 12, PINK)


def squirrel():
    # on the counter by the jar, handing a cookie down the chain
    cx, cy = 716, 348
    # huge tail
    ellipse(cx - 78, cy - 66, 52, 110, ORANGE_D, rot=-0.45)
    ellipse(cx - 86, cy - 80, 34, 88, ORANGE, rot=-0.45)
    ellipse(cx, cy + 18, 56, 62, ORANGE)
    ellipse(cx + 6, cy + 30, 34, 44, CREAM_B)
    ellipse(cx - 34, cy + 76, 38, 16, ORANGE_D)   # feet on counter
    ellipse(cx + 40, cy + 76, 38, 16, ORANGE_D)
    # arm reaching toward jar, arm offering cookie toward raccoon
    line(cx + 40, cy - 16, cx + 104, cy - 44, 28, ORANGE)
    circle(cx + 108, cy - 46, 17, ORANGE_D)
    line(cx - 40, cy - 8, cx - 104, cy + 30, 28, ORANGE)
    cookie(cx - 132, cy + 44, 34)
    # head + ear tufts
    poly([(cx - 44, cy - 92), (cx - 58, cy - 142), (cx - 18, cy - 104)],
         ORANGE_D)
    poly([(cx + 44, cy - 92), (cx + 58, cy - 142), (cx + 18, cy - 104)],
         ORANGE_D)
    ellipse(cx, cy - 62, 58, 52, ORANGE)
    ellipse(cx, cy - 40, 36, 28, CREAM_B)
    circle(cx - 24, cy - 72, 12, DARK)
    circle(cx + 26, cy - 72, 12, DARK)
    circle(cx - 20, cy - 76, 4, WHITE)
    circle(cx + 30, cy - 76, 4, WHITE)
    ellipse(cx + 1, cy - 50, 11, 8, DARK)
    arc(cx + 1, cy - 46, 24, 16, math.pi * 0.15, math.pi * 0.85, 7, DARK)
    # two front teeth
    rect(cx - 8, cy - 32, 16, 18, WHITE)
    line(cx, cy - 32, cx, cy - 14, 3, GREY_D)
    ellipse(cx - 46, cy - 44, 15, 9, PINK)
    ellipse(cx + 48, cy - 44, 15, 9, PINK)


def mouse_and_sack():
    # mouse at the foot of the ladder holding the loot sack open
    sx, sy = 688, 884
    ellipse(sx, sy + 34, 86, 76, SACK)
    ellipse(sx, sy - 34, 64, 26, SACK_D)
    ellipse(sx, sy - 38, 52, 18, (84, 62, 40))
    cookie(sx - 26, sy - 52, 30)
    cookie(sx + 28, sy - 48, 26)
    line(sx - 60, sy + 6, sx + 60, sy + 6, 8, SACK_D)
    # mouse
    cx, cy = 548, 896
    arc(cx - 40, cy + 30, 66, 40, math.pi * 0.5, math.pi * 1.25, 9, PINK)
    ellipse(cx, cy + 22, 52, 48, MOUSE)
    ellipse(cx + 8, cy + 34, 30, 34, GREY_L)
    ellipse(cx - 30, cy + 66, 32, 13, MOUSE_D)
    ellipse(cx + 38, cy + 66, 32, 13, MOUSE_D)
    # arms holding sack rim
    line(cx + 38, cy - 2, sx - 58, sy - 30, 22, MOUSE)
    circle(sx - 60, sy - 32, 15, PINK)
    # head looking up, ears huge
    circle(cx - 36, cy - 52, 30, MOUSE)
    circle(cx + 38, cy - 54, 30, MOUSE)
    circle(cx - 36, cy - 52, 18, PINK)
    circle(cx + 38, cy - 54, 18, PINK)
    ellipse(cx, cy - 26, 46, 40, MOUSE)
    ellipse(cx + 22, cy - 12, 30, 22, GREY_L)
    circle(cx - 12, cy - 38, 10, DARK)
    circle(cx + 26, cy - 40, 10, DARK)
    circle(cx - 9, cy - 42, 3, WHITE)
    circle(cx + 29, cy - 44, 3, WHITE)
    circle(cx + 48, cy - 16, 8, PINK)       # nose
    arc(cx + 26, cy - 14, 20, 13, math.pi * 0.1, math.pi * 0.8, 6, DARK)
    for dy in (-6, 2, 10):                  # whiskers
        line(cx + 44, cy - 16 + dy, cx + 92, cy - 24 + dy * 2, 3, WHITE)


def crumbs():
    for cx, cy, r in [(470, 980, 10), (620, 990, 8), (790, 972, 11),
                      (880, 996, 8), (700, 806, 7), (640, 700, 7),
                      (760, 640, 6), (836, 452, 9), (668, 452, 8)]:
        circle(cx, cy, r, COOKIE_D)
        circle(cx - r * 0.3, cy - r * 0.3, r * 0.45, COOKIE)
    # paw-print trail across the floor
    for px, py in [(120, 972), (210, 992), (300, 970)]:
        ellipse(px, py, 16, 12, FLOOR_D)
        for dx in (-18, -6, 6, 18):
            circle(px + dx, py - 18, 6, FLOOR_D)


def draw():
    room()
    counter()
    jar()
    ladder()
    dog()
    raccoon()
    squirrel()
    mouse_and_sack()
    crumbs()
    sparkle(560, 300, 18)
    sparkle(120, 470, 15)


def downsample():
    out = bytearray(W * H * 3)
    for y in range(H):
        for x in range(W):
            r = g = b = 0
            for dy in range(SS):
                base = ((y * SS + dy) * CW + x * SS) * 3
                for dx in range(SS):
                    i = base + dx * 3
                    r += canvas[i]; g += canvas[i + 1]; b += canvas[i + 2]
            o = (y * W + x) * 3
            n = SS * SS
            out[o] = r // n; out[o + 1] = g // n; out[o + 2] = b // n
    return bytes(out)


def write_png(path, rgb):
    raw = b"".join(b"\x00" + rgb[y * W * 3:(y + 1) * W * 3]
                   for y in range(H))

    def chunk(tag, data):
        c = struct.pack(">I", len(data)) + tag + data
        return c + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)

    png = (b"\x89PNG\r\n\x1a\n"
           + chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0))
           + chunk(b"IDAT", zlib.compress(raw, 9))
           + chunk(b"IEND", b""))
    with open(path, "wb") as f:
        f.write(png)
    return len(png)


def main():
    draw()
    rgb = downsample()
    out_dir = "/output" if os.path.isdir("/output") else os.path.join(
        os.getcwd(), "output")
    os.makedirs(out_dir, exist_ok=True)
    # clear only the children, never the directory itself (it may be a mount)
    for name in os.listdir(out_dir):
        p = os.path.join(out_dir, name)
        if os.path.isfile(p):
            os.remove(p)
    size = write_png(os.path.join(out_dir, "entry.png"), rgb)
    print(f"entry.png {W}x{H} {size} bytes -> {out_dir}")


if __name__ == "__main__":
    main()
