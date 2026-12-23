#!/usr/bin/env python3
"""Wordless comic: a proud cat beside the flowerpot it definitely knocked over.

Pure-stdlib analytic rasterizer: shapes are filled scanline-by-scanline on a
2x supersampled buffer, box-downsampled, and encoded as PNG with zlib.
No text anywhere in the picture -- the gag is purely visual.
"""
import math
import os
import struct
import zlib

W = 1024
SS = 2
SW = W * SS

buf = bytearray(SW * SW * 3)


def _span(y, x0, x1, rgb):
    if y < 0 or y >= SW:
        return
    x0 = max(0, int(math.ceil(x0)))
    x1 = min(SW - 1, int(math.floor(x1)))
    if x1 < x0:
        return
    i = (y * SW + x0) * 3
    n = x1 - x0 + 1
    buf[i:i + n * 3] = bytes(rgb) * n


def rect(x, y, w, h, rgb):
    for yy in range(int(y * SS), int((y + h) * SS)):
        _span(yy, x * SS, (x + w) * SS - 1, rgb)


def poly(points, rgb):
    pts = [(x * SS, y * SS) for x, y in points]
    ys = [p[1] for p in pts]
    y0 = max(0, int(math.floor(min(ys))))
    y1 = min(SW - 1, int(math.ceil(max(ys))))
    n = len(pts)
    for yy in range(y0, y1 + 1):
        yc = yy + 0.5
        xs = []
        for i in range(n):
            x1, y1p = pts[i]
            x2, y2p = pts[(i + 1) % n]
            if (y1p <= yc < y2p) or (y2p <= yc < y1p):
                xs.append(x1 + (yc - y1p) * (x2 - x1) / (y2p - y1p))
        xs.sort()
        for i in range(0, len(xs) - 1, 2):
            _span(yy, xs[i], xs[i + 1], rgb)


def ellipse(cx, cy, rx, ry, rgb, rot=0.0):
    if rot == 0.0:
        for yy in range(int((cy - ry) * SS), int((cy + ry) * SS) + 1):
            dy = (yy + 0.5) / SS - cy
            t = 1.0 - (dy / ry) ** 2
            if t < 0:
                continue
            dx = rx * math.sqrt(t)
            _span(yy, (cx - dx) * SS, (cx + dx) * SS, rgb)
    else:
        pts = []
        ca, sa = math.cos(rot), math.sin(rot)
        for i in range(56):
            a = 2 * math.pi * i / 56
            ex, ey = rx * math.cos(a), ry * math.sin(a)
            pts.append((cx + ex * ca - ey * sa, cy + ex * sa + ey * ca))
        poly(pts, rgb)


def capsule(x1, y1, x2, y2, r, rgb):
    dx, dy = x2 - x1, y2 - y1
    ln = math.hypot(dx, dy) or 1.0
    nx, ny = -dy / ln * r, dx / ln * r
    poly([(x1 + nx, y1 + ny), (x2 + nx, y2 + ny),
          (x2 - nx, y2 - ny), (x1 - nx, y1 - ny)], rgb)
    ellipse(x1, y1, r, r, rgb)
    ellipse(x2, y2, r, r, rgb)


def line(points, r, rgb):
    for i in range(len(points) - 1):
        capsule(points[i][0], points[i][1],
                points[i + 1][0], points[i + 1][1], r, rgb)


def arc(cx, cy, rx, ry, a0, a1, r, rgb, steps=24):
    pts = [(cx + rx * math.cos(a0 + (a1 - a0) * i / steps),
            cy + ry * math.sin(a0 + (a1 - a0) * i / steps))
           for i in range(steps + 1)]
    line(pts, r, rgb)


def blob(cx, cy, rx, ry, wobble, rgb, seed=0.0):
    pts = []
    for i in range(40):
        a = 2 * math.pi * i / 40
        k = 1.0 + wobble * math.sin(3 * a + seed) + 0.5 * wobble * math.sin(7 * a + seed * 2)
        pts.append((cx + rx * k * math.cos(a), cy + ry * k * math.sin(a)))
    poly(pts, rgb)


# palette
INK = (74, 44, 32)
WALL_T = (250, 222, 178)
WALL_B = (238, 196, 146)
FLOOR = (176, 118, 74)
FLOOR_D = (150, 96, 58)
RUG = (196, 84, 72)
RUG_IN = (232, 178, 132)
ORANGE = (240, 150, 62)
ORANGE_D = (205, 108, 38)
CREAM = (255, 238, 214)
PINK = (244, 150, 150)
TERRA = (196, 96, 58)
TERRA_D = (158, 70, 40)
TERRA_L = (222, 128, 84)
SOIL = (92, 60, 38)
SOIL_D = (66, 42, 26)
LEAF = (86, 160, 84)
LEAF_D = (58, 122, 62)
SHADOW = (198, 152, 104)


def lerp(a, b, t):
    return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))


def draw():
    # ---- room: warm wall, floor, baseboard ----
    for i in range(44):
        y = i * 16
        rect(0, y, W, 17, lerp(WALL_T, WALL_B, i / 43))
    rect(0, 688, W, 336, FLOOR)
    for i, y in enumerate(range(724, 1024, 52)):
        rect(0, y, W, 5, FLOOR_D)
    for x in (-80, 190, 470, 750, 1030):
        line([(x + 90, 688), (x - 130, 1024)], 4, FLOOR_D)
    rect(0, 664, W, 26, (252, 240, 218))
    rect(0, 664, W, 5, (214, 182, 140))

    # crooked picture frame on the wall (knocked askew, of course)
    for pts, col in (
        ([(742, 96), (952, 138), (928, 330), (718, 288)], (146, 96, 58)),
        ([(764, 122), (930, 156), (912, 306), (742, 272)], (188, 216, 222)),
    ):
        poly(pts, col)
    ellipse(848, 196, 34, 34, (250, 214, 110))          # sun in the picture
    poly([(742, 272), (812, 196), (872, 244), (912, 306)], (120, 172, 110))

    # window light patch, left
    poly([(0, 90), (210, 90), (210, 430), (0, 430)], (252, 236, 196))
    poly([(18, 108), (96, 108), (96, 412), (18, 412)], (196, 226, 232))
    poly([(114, 108), (192, 108), (192, 412), (114, 412)], (206, 233, 238))
    ellipse(62, 170, 30, 30, (252, 220, 120))

    # ---- rug ----
    ellipse(512, 876, 478, 142, RUG)
    ellipse(512, 876, 428, 116, RUG_IN)
    ellipse(512, 876, 372, 92, (240, 196, 150))

    # soft shadows
    ellipse(452, 908, 250, 44, SHADOW)
    ellipse(762, 856, 190, 36, (170, 112, 70))

    # ---- spilled soil: big mound pouring left from the pot ----
    blob(648, 842, 210, 52, 0.16, SOIL, seed=1.3)
    blob(560, 866, 150, 38, 0.2, SOIL_D, seed=4.1)
    blob(700, 812, 120, 40, 0.18, SOIL, seed=2.2)
    for cx, cy, r in ((470, 884, 16), (520, 842, 12), (610, 896, 14),
                       (760, 884, 15), (838, 852, 11), (430, 856, 10),
                       (676, 902, 12), (884, 892, 13)):
        ellipse(cx, cy, r, r * 0.62, SOIL_D)
    # a broken terracotta shard in the dirt
    poly([(528, 908), (584, 892), (596, 922), (548, 930)], TERRA)
    poly([(528, 908), (584, 892), (580, 906), (540, 918)], TERRA_L)

    # ---- flopped plant, spilling out and wilting ----
    line([(668, 760), (600, 800), (528, 828)], 9, LEAF_D)
    line([(664, 724), (586, 724), (512, 756)], 8, LEAF_D)
    line([(672, 796), (626, 852), (566, 884)], 8, LEAF_D)
    for cx, cy, rx, ry, rot, col in (
        (520, 830, 62, 26, 0.5, LEAF), (500, 752, 58, 24, -0.35, LEAF),
        (556, 888, 56, 23, 0.25, LEAF_D), (596, 792, 48, 20, 0.9, LEAF),
        (578, 712, 44, 19, -0.8, LEAF_D), (636, 852, 46, 20, 0.6, LEAF),
        (470, 806, 40, 17, 0.15, LEAF_D),
    ):
        ellipse(cx, cy, rx + 5, ry + 5, INK, rot)
        ellipse(cx, cy, rx, ry, col, rot)
        capsule(cx - rx * 0.7 * math.cos(rot), cy - rx * 0.7 * math.sin(rot),
                cx + rx * 0.7 * math.cos(rot), cy + rx * 0.7 * math.sin(rot),
                3, LEAF_D)

    # ---- overturned pot, lying on its side, mouth facing the cat ----
    pot = [(672, 612), (872, 652), (842, 828), (668, 812)]
    poly([(x, y + 8) for x, y in pot], INK)
    poly(pot, TERRA)
    poly([(700, 624), (872, 652), (862, 716), (696, 700)], TERRA_L)
    poly([(688, 756), (852, 772), (842, 828), (668, 812)], TERRA_D)
    ellipse(872, 740, 26, 92, TERRA_D)                  # base disc, right end
    ellipse(868, 740, 17, 78, TERRA)
    ellipse(668, 712, 58, 108, INK)                     # rim outline
    ellipse(668, 712, 52, 102, TERRA_L)                 # rim
    ellipse(660, 712, 38, 86, TERRA_D)
    ellipse(654, 712, 30, 76, SOIL_D)                   # dark soil inside mouth
    blob(646, 748, 34, 52, 0.22, SOIL, seed=0.7)
    # crack lines on the pot body
    line([(760, 668), (736, 716), (762, 756)], 4, TERRA_D)
    line([(736, 716), (706, 730)], 4, TERRA_D)

    # ---- paw-print trail: from the soil straight to the cat ----
    for cx, cy, s, ang in ((612, 922, 1.0, 0.4), (540, 946, 1.0, -0.3),
                           (466, 926, 1.05, 0.35), (398, 950, 1.0, -0.25)):
        ellipse(cx, cy, 17 * s, 13 * s, SOIL_D, ang)
        for dx, dy in ((-20, -14), (-7, -20), (7, -20), (20, -14)):
            ellipse(cx + dx * s, cy + dy * s, 6.5 * s, 8 * s, SOIL_D, ang)

    # ---- THE CAT: big, proud, innocent ----
    # tail sweeping around the front, tip flicked up smugly
    line([(600, 830), (668, 884), (600, 928), (470, 940), (372, 924)],
         34, INK)
    line([(600, 830), (668, 884), (600, 928), (470, 940), (372, 924)],
         27, ORANGE)
    for x, y in ((648, 902), (566, 932), (478, 938)):
        capsule(x, y - 22, x + 6, y + 20, 9, ORANGE_D)
    ellipse(362, 918, 30, 24, CREAM, 0.5)               # cream tail tip

    # haunches + body
    ellipse(448, 672, 202, 238, INK)
    ellipse(448, 672, 194, 230, ORANGE)
    ellipse(448, 716, 118, 168, CREAM)                  # chest / belly
    # body stripes
    for x, y, rot in ((300, 600, 0.5), (292, 676, 0.25), (310, 752, 0.05),
                      (596, 600, -0.5), (606, 676, -0.25)):
        ellipse(x, y, 44, 15, ORANGE_D, rot)
    # hind paws splayed at the base
    for cx in (322, 574):
        ellipse(cx, 896, 66, 36, INK)
        ellipse(cx, 892, 60, 31, ORANGE)
        for dx in (-22, 0, 22):
            capsule(cx + dx, 874, cx + dx, 902, 4, INK)

    # front leg planted straight down (the "at attention" leg)
    capsule(398, 700, 392, 884, 40, INK)
    capsule(398, 700, 392, 884, 33, ORANGE)
    ellipse(392, 896, 46, 30, INK)
    ellipse(392, 892, 41, 26, CREAM)
    for dx in (-18, 2, 20):
        capsule(392 + dx, 876, 392 + dx, 900, 4, INK)

    # other front leg stretched out, paw resting ON the pot like a trophy
    capsule(512, 676, 664, 640, 38, INK)
    capsule(512, 676, 664, 640, 31, ORANGE)
    capsule(566, 646, 578, 686, 10, ORANGE_D)           # stripe on the arm
    ellipse(686, 634, 52, 36, INK, -0.25)
    ellipse(686, 630, 47, 32, CREAM, -0.25)             # the trophy paw
    for dx, dy in ((-26, 8), (-4, 14), (18, 12)):
        capsule(686 + dx, 630 + dy - 14, 686 + dx + 4, 630 + dy + 12, 4, INK)
    ellipse(664, 612, 10, 7, SOIL_D)                    # dirt on the guilty paw
    ellipse(700, 606, 8, 6, SOIL)

    # ears
    for pts, inner in (
        ([(318, 300), (296, 128), (446, 208)], [(330, 272), (322, 172), (410, 220)]),
        ([(578, 300), (600, 128), (450, 208)], [(566, 272), (574, 172), (486, 220)]),
    ):
        poly(pts, INK)
        cx = sum(p[0] for p in pts) / 3
        cy = sum(p[1] for p in pts) / 3
        poly([(cx + (x - cx) * 0.88, cy + (y - cy) * 0.88) for x, y in pts], ORANGE)
        poly(inner, PINK)

    # head, held HIGH
    ellipse(448, 368, 178, 168, INK)
    ellipse(448, 368, 170, 160, ORANGE)
    # forehead stripes
    for x, y in ((398, 238), (448, 226), (498, 238)):
        capsule(x, y, x, y + 44, 10, ORANGE_D)
    # cheek stripes
    for x, y, rot in ((300, 420, 0.25), (596, 420, -0.25)):
        ellipse(x, y, 40, 13, ORANGE_D, rot)
    # cream muzzle, chin lifted
    ellipse(448, 452, 104, 72, CREAM)
    ellipse(448, 500, 56, 34, CREAM)

    # half-lidded smug eyes, glancing AWAY from the pot (to the left)
    for cx in (372, 524):
        ellipse(cx, 368, 44, 40, INK)
        ellipse(cx, 368, 39, 35, (255, 252, 240))
        ellipse(cx - 14, 372, 17, 24, (70, 140, 90))    # iris, looking left
        ellipse(cx - 16, 372, 8, 17, (30, 26, 24))      # pupil
        ellipse(cx - 20, 360, 5, 5, (255, 255, 255))    # glint
        # heavy lowered lid = pure smug
        poly([(cx - 46, 330), (cx + 46, 330), (cx + 44, 362),
              (cx, 376), (cx - 44, 362)], ORANGE)
        arc(cx, 356, 45, 26, math.pi * 1.02, math.pi * 1.98, 6, INK)
        # raised innocent brow
        arc(cx, 322, 42, 22, math.pi * 1.08, math.pi * 1.92, 7, ORANGE_D)

    # nose + tiny self-satisfied mouth
    poly([(428, 438), (468, 438), (448, 462)], PINK)
    poly([(428, 438), (468, 438), (448, 462)], PINK)
    capsule(448, 462, 448, 476, 4, INK)
    arc(430, 472, 20, 13, math.pi * 0.05, math.pi * 0.95, 5, INK)
    arc(468, 466, 20, 15, math.pi * 0.05, math.pi * 0.95, 5, INK)  # smirk side lifted
    # whiskers
    for x1, y1, x2, y2 in ((356, 446, 238, 424), (354, 466, 240, 470),
                           (360, 486, 256, 514), (540, 446, 658, 424),
                           (542, 466, 656, 470), (536, 486, 640, 514)):
        capsule(x1, y1, x2, y2, 3.5, (255, 250, 238))

    # the leaf stuck on its head -- the smoking gun
    capsule(452, 214, 470, 176, 5, LEAF_D)
    ellipse(496, 162, 58, 27, INK, -0.55)
    ellipse(496, 162, 52, 22, LEAF, -0.55)
    capsule(458, 190, 534, 134, 3.5, LEAF_D)
    ellipse(420, 222, 9, 6, SOIL_D)                     # soil speck on forehead
    ellipse(478, 210, 7, 5, SOIL)

    # ---- foreground mess, drawn last so nothing hides the evidence ----
    # soil pouring out of the pot mouth and spreading across the rug
    blob(726, 872, 196, 46, 0.18, SOIL, seed=5.6)
    blob(640, 896, 128, 34, 0.22, SOIL_D, seed=2.9)
    blob(664, 828, 74, 30, 0.2, SOIL, seed=0.4)
    for cx, cy, r in ((548, 918, 13), (612, 862, 10), (806, 916, 14),
                       (892, 884, 11), (716, 932, 12), (498, 892, 9)):
        ellipse(cx, cy, r, r * 0.6, SOIL_D)
    # the plant, flopped flat and wilting across the dirt toward the cat
    line([(660, 800), (606, 856), (540, 888)], 9, LEAF_D)
    line([(652, 764), (588, 800), (520, 812)], 8, LEAF_D)
    line([(676, 836), (650, 892), (596, 922)], 8, LEAF_D)
    for cx, cy, rx, ry, rot, col in (
        (528, 892, 64, 27, 0.45, LEAF), (506, 812, 58, 25, -0.2, LEAF),
        (588, 926, 56, 24, 0.15, LEAF_D), (606, 846, 48, 21, 0.85, LEAF),
        (574, 788, 46, 20, -0.65, LEAF_D), (662, 900, 44, 19, 0.55, LEAF),
        (468, 856, 42, 18, 0.3, LEAF_D),
    ):
        ellipse(cx, cy, rx + 5, ry + 5, INK, rot)
        ellipse(cx, cy, rx, ry, col, rot)
        capsule(cx - rx * 0.7 * math.cos(rot), cy - rx * 0.7 * math.sin(rot),
                cx + rx * 0.7 * math.cos(rot), cy + rx * 0.7 * math.sin(rot),
                3, LEAF_D)
    # paw prints in the dirt, trailing from the pot right up to the cat
    for cx, cy, s, ang in ((724, 952, 1.0, 0.5), (636, 972, 1.05, -0.35),
                           (548, 954, 1.0, 0.4), (466, 976, 1.05, -0.3)):
        ellipse(cx, cy, 17 * s, 13 * s, SOIL_D, ang)
        for dx, dy in ((-20, -14), (-7, -20), (7, -20), (20, -14)):
            ellipse(cx + dx * s, cy + dy * s, 6.5 * s, 8 * s, SOIL_D, ang)
    # one lone leaf that landed on the rug, far from the pot
    ellipse(238, 928, 46, 20, INK, 0.35)
    ellipse(238, 928, 41, 16, LEAF, 0.35)
    capsule(206, 916, 270, 940, 3, LEAF_D)


def encode_png(rgb_rows):
    raw = b"".join(b"\x00" + row for row in rgb_rows)

    def chunk(tag, data):
        c = struct.pack(">I", len(data)) + tag + data
        return c + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)

    ihdr = struct.pack(">IIBBBBB", W, W, 8, 2, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr)
            + chunk(b"IDAT", zlib.compress(raw, 9)) + chunk(b"IEND", b""))


def main():
    draw()
    rows = []
    for y in range(W):
        row = bytearray(W * 3)
        r0 = (2 * y) * SW * 3
        r1 = (2 * y + 1) * SW * 3
        for x in range(W):
            i0 = r0 + 6 * x
            i1 = r1 + 6 * x
            o = 3 * x
            row[o] = (buf[i0] + buf[i0 + 3] + buf[i1] + buf[i1 + 3] + 2) >> 2
            row[o + 1] = (buf[i0 + 1] + buf[i0 + 4] + buf[i1 + 1] + buf[i1 + 4] + 2) >> 2
            row[o + 2] = (buf[i0 + 2] + buf[i0 + 5] + buf[i1 + 2] + buf[i1 + 5] + 2) >> 2
        rows.append(bytes(row))
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR") or "/output"
    os.makedirs(out_dir, exist_ok=True)
    path = os.path.join(out_dir, "entry.png")
    with open(path, "wb") as f:
        f.write(encode_png(rows))
    try:
        os.chmod(path, 0o644)
    except OSError:
        pass


if __name__ == "__main__":
    main()
