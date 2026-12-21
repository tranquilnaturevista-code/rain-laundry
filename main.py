#!/usr/bin/env python3
"""One frame: rain starts the second the laundry goes out.

Stdlib-only flat illustration. A small rasterizer (scanline polygons,
rotated ellipses, capsules, arcs) draws at 2x supersampling, then the
canvas is box-downsampled and written as a PNG via zlib/struct.

The joke, readable at thumbnail size: a smug storm cloud parked exactly
over a fresh clothesline lets go of the first fat raindrops -- the white
shirt in the middle is already blotched wet -- while the sun still shines
on the other half of the yard. The owner, sprinting in with the laundry
basket, has just felt a drop on the forehead and realised the sky waited
for this moment. No text anywhere.
"""
import math
import os
import struct
import zlib

W = H = 1024
SS = 2
CW, CH = W * SS, H * SS
buf = bytearray(CW * CH * 3)


def _blend(i, color, alpha):
    if alpha >= 255:
        buf[i] = color[0]; buf[i + 1] = color[1]; buf[i + 2] = color[2]
    elif alpha > 0:
        a = alpha / 255.0
        buf[i]     = int(buf[i]     * (1 - a) + color[0] * a)
        buf[i + 1] = int(buf[i + 1] * (1 - a) + color[1] * a)
        buf[i + 2] = int(buf[i + 2] * (1 - a) + color[2] * a)


def _span(y, x0, x1, color, alpha=255):
    if y < 0 or y >= CH:
        return
    x0 = max(0, x0); x1 = min(CW - 1, x1)
    if x1 < x0:
        return
    i = (y * CW + x0) * 3
    if alpha >= 255:
        n = x1 - x0 + 1
        buf[i:i + n * 3] = bytes(color) * n
    else:
        for _ in range(x0, x1 + 1):
            _blend(i, color, alpha)
            i += 3


def _s(v):
    return v * SS


def rect(x, y, w, h, color, alpha=255):
    for yy in range(int(_s(y)), int(_s(y + h))):
        _span(yy, int(_s(x)), int(_s(x + w)) - 1, color, alpha)


def ellipse(cx, cy, rx, ry, color, alpha=255, rot=0.0):
    th = math.radians(rot)
    ct, st = math.cos(th), math.sin(th)
    ext = math.hypot(rx, ry) + 2
    y0, y1 = int(_s(cy - ext)), int(_s(cy + ext))
    for yy in range(max(0, y0), min(CH - 1, y1) + 1):
        py = (yy + 0.5) / SS - cy
        A = (ct / rx) ** 2 + (st / ry) ** 2
        B = 2 * py * st * ct * (1 / rx ** 2 - 1 / ry ** 2)
        C = (py * st / rx) ** 2 + (py * ct / ry) ** 2 - 1
        disc = B * B - 4 * A * C
        if disc < 0:
            continue
        sq = math.sqrt(disc)
        dx0 = (-B - sq) / (2 * A); dx1 = (-B + sq) / (2 * A)
        _span(yy, int(_s(cx + dx0)), int(_s(cx + dx1)), color, alpha)


def circle(cx, cy, r, color, alpha=255):
    ellipse(cx, cy, r, r, color, alpha)


def polygon(points, color, alpha=255):
    pts = [(float(x), float(y)) for x, y in points]
    ymin = min(p[1] for p in pts); ymax = max(p[1] for p in pts)
    n = len(pts)
    for yy in range(max(0, int(_s(ymin))), min(CH - 1, int(_s(ymax))) + 1):
        py = (yy + 0.5) / SS
        xs = []
        for i in range(n):
            x1, y1 = pts[i]; x2, y2 = pts[(i + 1) % n]
            if (y1 <= py < y2) or (y2 <= py < y1):
                xs.append(x1 + (py - y1) * (x2 - x1) / (y2 - y1))
        xs.sort()
        for i in range(0, len(xs) - 1, 2):
            _span(yy, int(_s(xs[i])), int(_s(xs[i + 1])), color, alpha)


def capsule(x1, y1, x2, y2, width, color, alpha=255):
    r = width / 2.0
    dx, dy = x2 - x1, y2 - y1
    length = math.hypot(dx, dy) or 1.0
    steps = max(2, int(length * SS / max(1.0, r * SS * 0.5)))
    for i in range(steps + 1):
        t = i / steps
        circle(x1 + dx * t, y1 + dy * t, r, color, alpha)


def polyline(points, width, color, alpha=255):
    for i in range(len(points) - 1):
        capsule(points[i][0], points[i][1], points[i + 1][0],
                points[i + 1][1], width, color, alpha)


def bezier(p0, p1, p2, p3, width, color, alpha=255, samples=48):
    pts = []
    for i in range(samples + 1):
        t = i / samples; mt = 1 - t
        x = mt**3*p0[0] + 3*mt*mt*t*p1[0] + 3*mt*t*t*p2[0] + t**3*p3[0]
        y = mt**3*p0[1] + 3*mt*mt*t*p1[1] + 3*mt*t*t*p2[1] + t**3*p3[1]
        pts.append((x, y))
    polyline(pts, width, color, alpha)
    return pts


def arc(cx, cy, r, a0, a1, width, color, alpha=255):
    steps = max(8, int(abs(a1 - a0) / 3))
    pts = []
    for i in range(steps + 1):
        a = math.radians(a0 + (a1 - a0) * i / steps)
        pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    polyline(pts, width, color, alpha)


def outline(points, width, color, alpha=255):
    polyline(points + [points[0]], width, color, alpha)


# ---------------------------------------------------------------- palette
SKY_TOP   = (86, 178, 240)
SKY_LOW   = (196, 236, 252)
STORM     = (70, 88, 118)
STORM_DK  = (48, 62, 90)
STORM_LT  = (104, 124, 156)
SUN       = (255, 206, 54)
SUN_LT    = (255, 232, 140)
GRASS_SUN = (116, 204, 92)
GRASS_WET = (62, 148, 84)
GRASS_DK  = (44, 120, 66)
FENCE     = (196, 154, 104)
FENCE_DK  = (164, 122, 78)
POLE      = (96, 70, 52)
INK       = (34, 40, 62)
WHITE     = (255, 255, 255)
CREAM     = (255, 248, 230)
WET       = (150, 178, 208)     # wet blotch on cloth
WET_DK    = (110, 146, 186)
DROP      = (64, 156, 240)
DROP_LT   = (170, 224, 255)
RED       = (232, 64, 72)
RED_DK    = (188, 40, 56)
TEAL      = (28, 178, 176)
TEAL_DK   = (18, 140, 142)
YELLOW    = (255, 196, 48)
BLUE      = (56, 104, 214)
BLUE_DK   = (40, 78, 172)
PINK      = (250, 150, 170)
SKIN      = (250, 196, 156)
SKIN_SH   = (232, 164, 122)
HAIR      = (84, 50, 34)
SWEATER   = (244, 128, 44)
PANTS     = (52, 72, 140)
BASKET    = (206, 152, 88)
BASKET_DK = (166, 116, 60)


def lerp(a, b, t):
    return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))


# ---------------------------------------------------------------- helpers
def raindrop(cx, cy, size, alpha=255):
    """One fat teardrop, tip up, with a bright highlight."""
    polygon([(cx, cy - size * 1.5),
             (cx - size * 0.72, cy + size * 0.25),
             (cx + size * 0.72, cy + size * 0.25)], DROP, alpha)
    circle(cx, cy + size * 0.28, size * 0.72, DROP, alpha)
    ellipse(cx - size * 0.28, cy + size * 0.30, size * 0.20, size * 0.34,
            DROP_LT, alpha, rot=18)


def splash(cx, cy, r, color=DROP):
    """Little crown splash where a drop has just landed."""
    for dx, dy in [(-1.0, -0.55), (-0.45, -0.95), (0.1, -1.1),
                   (0.6, -0.9), (1.05, -0.45)]:
        capsule(cx, cy, cx + dx * r, cy + dy * r, 6, color)
        circle(cx + dx * r, cy + dy * r, 5.5, color)
    ellipse(cx, cy + 3, r * 0.95, r * 0.30, color, 170)


def clothespin(x, y):
    rect(x - 7, y - 16, 14, 34, YELLOW)
    rect(x - 7, y - 16, 14, 8, (224, 160, 28))
    capsule(x, y - 2, x, y + 14, 4, INK)


def shirt(cx, top, w, h, body, shade):
    """T-shirt hanging by its shoulders; returns its outline points."""
    hw = w / 2
    pts = [(cx - hw * 0.55, top), (cx - hw, top + h * 0.10),
           (cx - hw * 0.92, top + h * 0.34), (cx - hw * 0.62, top + h * 0.30),
           (cx - hw * 0.62, top + h), (cx + hw * 0.62, top + h),
           (cx + hw * 0.62, top + h * 0.30), (cx + hw * 0.92, top + h * 0.34),
           (cx + hw, top + h * 0.10), (cx + hw * 0.55, top),
           (cx + hw * 0.28, top + h * 0.09), (cx - hw * 0.28, top + h * 0.09)]
    polygon(pts, body)
    # soft shading down the right side + hem
    polygon([(cx + hw * 0.34, top + h * 0.06), (cx + hw * 0.62, top + h * 0.30),
             (cx + hw * 0.62, top + h), (cx + hw * 0.34, top + h)], shade, 90)
    rect(cx - hw * 0.62, top + h - 12, hw * 1.24, 12, shade, 120)
    outline(pts, 6, INK)
    arc(cx, top + 2, hw * 0.30, 15, 165, 6, INK)   # collar
    return pts


def draw():
    # ---- sky: sunny gradient everywhere first
    for yy in range(CH):
        t = yy / CH
        _span(yy, 0, CW - 1, lerp(SKY_TOP, SKY_LOW, min(1.0, t * 1.5)))

    # ---- sun, top right, still shining on its half of the yard
    for a in range(0, 360, 30):
        ar = math.radians(a)
        capsule(868 + 96 * math.cos(ar), 148 + 96 * math.sin(ar),
                868 + 132 * math.cos(ar), 148 + 132 * math.sin(ar), 15, SUN)
    circle(868, 148, 104, SUN_LT, 90)
    circle(868, 148, 80, SUN)
    circle(868, 148, 64, SUN_LT)
    # sun's cheerful, oblivious face
    arc(842, 140, 13, 180, 360, 7, (196, 130, 20))
    arc(894, 140, 13, 180, 360, 7, (196, 130, 20))
    arc(868, 156, 24, 20, 160, 8, (196, 130, 20))
    circle(830, 166, 11, (255, 170, 90), 200)
    circle(906, 166, 11, (255, 170, 90), 200)

    # small innocent white cloud on the sunny side
    for (x, y, r) in [(676, 286, 34), (714, 268, 44), (754, 288, 32)]:
        circle(x, y, r, WHITE)
    rect(648, 282, 136, 30, WHITE)

    # ---- ground: sunlit right, rain-darkened left, hard diagonal edge
    rect(0, 742, 1024, 282, GRASS_SUN)
    polygon([(0, 742), (612, 742), (470, 1024), (0, 1024)], GRASS_WET)
    ellipse(512, 1080, 720, 190, GRASS_SUN, 120)
    polygon([(0, 880), (520, 880), (470, 1024), (0, 1024)], GRASS_DK, 90)
    # puddles already forming under the line
    for (x, y, rx) in [(210, 906, 96), (430, 956, 120), (330, 848, 64),
                       (120, 982, 80)]:
        ellipse(x, y, rx, rx * 0.20, (140, 200, 240), 215)
        ellipse(x, y, rx * 0.62, rx * 0.12, DROP_LT, 200)
    # grass tufts on the dry side + two flowers
    for (x, y) in [(700, 820), (790, 900), (920, 850), (660, 950),
                   (970, 960), (860, 790)]:
        for dx in (-10, 0, 10):
            capsule(x, y, x + dx, y - 26, 6, GRASS_DK)
    for (x, y, c) in [(742, 876, PINK), (948, 916, YELLOW)]:
        capsule(x, y + 26, x, y, 6, GRASS_DK)
        for a in range(0, 360, 72):
            ar = math.radians(a)
            circle(x + 13 * math.cos(ar), y + 13 * math.sin(ar), 10, c)
        circle(x, y, 9, YELLOW if c == PINK else RED)

    # ---- back fence
    for x in range(-10, 1030, 86):
        polygon([(x, 668), (x + 34, 640), (x + 68, 668), (x + 68, 776),
                 (x, 776)], FENCE)
        rect(x + 30, 668, 6, 108, FENCE_DK, 140)
    rect(0, 700, 1024, 14, FENCE_DK)
    rect(0, 744, 1024, 14, FENCE_DK)
    # wet sheen on the fence under the cloud
    polygon([(0, 640), (600, 640), (560, 776), (0, 776)], STORM_DK, 46)

    # =================================================================
    # THE SMUG STORM CLOUD -- parked exactly over the laundry
    # =================================================================
    for (x, y, r) in [(120, 190, 92), (228, 138, 118), (356, 118, 132),
                      (486, 140, 112), (584, 196, 84), (300, 196, 120),
                      (440, 200, 104)]:
        circle(x, y, r, STORM)
    rect(52, 176, 600, 84, STORM)
    # darker belly, lighter crown
    ellipse(352, 238, 292, 44, STORM_DK)
    for (x, y, r) in [(228, 112, 74), (356, 92, 84), (486, 116, 66)]:
        circle(x, y, r, STORM_LT, 110)
    # smug face: half-closed eyes looking down at the laundry, sly grin
    ellipse(292, 178, 30, 26, WHITE)
    ellipse(404, 178, 30, 26, WHITE)
    circle(292, 192, 13, INK)          # pupils aimed down at the line
    circle(404, 192, 13, INK)
    circle(287, 186, 4.5, WHITE)
    circle(399, 186, 4.5, WHITE)
    rect(258, 146, 68, 22, STORM)      # heavy lids = smug
    rect(370, 146, 68, 22, STORM)
    capsule(262, 168, 322, 162, 9, STORM_DK)
    capsule(374, 162, 434, 168, 9, STORM_DK)
    capsule(252, 128, 318, 116, 11, STORM_DK)   # raised brows
    capsule(378, 116, 444, 128, 11, STORM_DK)
    bezier((300, 226), (348, 252), (404, 248), (438, 214), 11, (196, 212, 236))
    circle(438, 214, 8, (196, 212, 236))  # grin hook
    circle(238, 216, 20, (120, 140, 176), 160)  # cheeks
    circle(462, 216, 20, (120, 140, 176), 160)

    # =================================================================
    # CLOTHESLINE + FRESH LAUNDRY
    # =================================================================
    # poles with crossbars
    for px in (96, 772):
        rect(px - 11, 322, 22, 486, POLE)
        rect(px - 52, 322, 104, 16, POLE)
        ellipse(px, 812, 44, 12, GRASS_DK, 160)
    # sagging line (two strands for depth)
    bezier((52, 338), (300, 392), (560, 392), (816, 338), 5, INK)
    bezier((52, 330), (300, 380), (560, 380), (816, 330), 6, INK)

    # 1) teal towel, left
    towel = [(128, 356), (252, 366), (248, 574), (132, 574)]
    polygon(towel, TEAL)
    polygon([(128, 356), (252, 366), (250, 408), (130, 398)], TEAL_DK, 110)
    rect(136, 512, 108, 16, WHITE, 220)
    rect(136, 538, 108, 10, YELLOW, 230)
    outline(towel, 6, INK)
    clothespin(150, 356); clothespin(232, 364)

    # 2) THE white shirt, centre stage -- already blotched by first drops
    shirt(372, 372, 196, 218, WHITE, WET)
    for (x, y, rx, ry) in [(340, 452, 34, 26), (402, 502, 42, 30),
                           (356, 544, 26, 18), (418, 424, 22, 16),
                           (318, 500, 18, 24)]:
        ellipse(x, y, rx, ry, WET, 235, rot=-12)
        ellipse(x - rx * 0.3, y + ry * 0.25, rx * 0.5, ry * 0.5, WET_DK, 130, rot=-12)
        capsule(x + rx * 0.4, y + ry * 0.6, x + rx * 0.4, y + ry * 0.6 + 26, 7, WET_DK, 190)
    clothespin(322, 376); clothespin(424, 376)

    # 3) red dress / shirt
    dress = [(508, 368), (596, 362), (616, 470), (640, 580),
             (470, 580), (494, 470)]
    polygon(dress, RED)
    polygon([(556, 364), (596, 362), (616, 470), (640, 580), (556, 580)],
            RED_DK, 110)
    for (x, y) in [(524, 470), (576, 520), (540, 548), (592, 440)]:
        circle(x, y, 11, WHITE, 235)
    outline(dress, 6, INK)
    clothespin(524, 366); clothespin(582, 362)

    # 4) blue trousers, right end of the line (nearest the sun, still dry)
    pants = [(652, 356), (748, 350), (742, 576), (712, 576), (700, 440),
             (688, 576), (656, 576)]
    polygon(pants, BLUE)
    rect(652, 350, 96, 26, BLUE_DK)
    capsule(700, 376, 700, 436, 6, BLUE_DK)
    rect(656, 552, 32, 24, BLUE_DK, 160)
    rect(710, 552, 32, 24, BLUE_DK, 160)
    outline(pants, 6, INK)
    clothespin(668, 354); clothespin(732, 350)

    # one small striped sock between towel and shirt, swinging
    sock = [(268, 368), (298, 370), (296, 428), (316, 452), (300, 478),
            (268, 462), (272, 428)]
    polygon(sock, PINK)
    rect(269, 388, 29, 10, WHITE)
    rect(270, 408, 28, 10, WHITE)
    outline(sock, 5, INK)
    clothespin(283, 368)

    # =================================================================
    # FIRST FAT RAINDROPS -- only over the laundry half
    # =================================================================
    # slanted streaks behind the drops
    for (x, y, ln) in [(150, 300, 74), (250, 286, 88), (350, 300, 80),
                       (452, 290, 90), (548, 300, 76), (632, 316, 64),
                       (196, 470, 70), (492, 480, 72), (596, 452, 62),
                       (120, 560, 66), (300, 620, 70), (540, 624, 66)]:
        capsule(x, y, x - 16, y + ln, 7, DROP, 150)
    for (x, y, s) in [(168, 408, 21), (262, 330, 17), (348, 322, 23),
                      (446, 338, 18), (540, 322, 21), (628, 372, 16),
                      (214, 612, 20), (404, 648, 22), (516, 612, 18),
                      (140, 692, 19), (318, 726, 17), (586, 700, 16),
                      (664, 520, 15), (96, 486, 17)]:
        raindrop(x, y, s)
    # splashes: on the white shirt, the towel, the dress, the ground
    splash(372, 446, 30)
    splash(404, 500, 24)
    splash(190, 420, 24)
    splash(556, 428, 24)
    splash(252, 858, 26)
    splash(452, 902, 28)
    splash(142, 798, 22)
    splash(560, 818, 22)

    # =================================================================
    # THE OWNER -- sprinting in with the basket, betrayal dawning
    # =================================================================
    ox, oy = 700, 640           # head centre; body leans left, running left
    # motion lines + kicked-up puffs behind (to the right)
    ellipse(946, 922, 52, 24, (226, 240, 220), 200)
    ellipse(884, 946, 40, 18, (226, 240, 220), 180)
    ellipse(716, 962, 150, 22, GRASS_DK, 170)     # ground shadow

    # trailing leg (right, kicked back) + shoe
    capsule(782, 826, 872, 848, 46, PANTS)
    capsule(872, 848, 922, 800, 40, PANTS)
    ellipse(940, 790, 36, 17, RED, rot=-30)
    capsule(916, 806, 962, 776, 10, WHITE)
    # front leg (left, reaching forward, knee bent) + shoe
    capsule(736, 830, 648, 880, 48, PANTS)
    capsule(648, 880, 636, 946, 42, PANTS)
    ellipse(622, 956, 38, 17, RED, rot=8)
    rect(588, 962, 64, 10, WHITE)

    # torso: orange sweater leaning into the run
    torso = [(664, 700), (756, 688), (806, 800), (806, 856),
             (700, 862), (648, 776)]
    polygon(torso, SWEATER)
    polygon([(736, 690), (756, 688), (806, 800), (806, 856), (748, 858)],
            (216, 102, 30), 130)
    rect(692, 836, 114, 24, (216, 102, 30))
    outline(torso, 6, INK)

    # reaching arm (left, up toward the shirt) with open hand
    capsule(672, 716, 576, 652, 40, SWEATER)
    capsule(576, 652, 522, 600, 34, SKIN)
    circle(514, 592, 24, SKIN)
    for (dx, dy) in [(-26, -22), (-10, -32), (8, -30), (22, -18)]:
        capsule(514, 592, 514 + dx, 592 + dy, 11, SKIN)
    outline([(672, 700), (576, 640)], 5, INK, 120)

    # basket arm (right, hooked under the basket handle)
    capsule(784, 722, 856, 788, 40, SWEATER)
    circle(862, 796, 21, SKIN)

    # laundry basket, bottom right, full of just-folded clothes
    basket = [(828, 846), (998, 846), (974, 978), (852, 978)]
    polygon(basket, BASKET)
    for i in range(4):
        y = 872 + i * 27
        capsule(836 + i * 4, y, 990 - i * 4, y, 8, BASKET_DK, 170)
    for x in (872, 914, 956):
        capsule(x, 852, x - 8, 972, 8, BASKET_DK, 150)
    outline(basket, 7, BASKET_DK)
    rect(820, 834, 186, 22, BASKET_DK)
    bezier((840, 846), (874, 762), (952, 762), (986, 846), 13, BASKET_DK)
    # folded clothes heaped in the basket
    ellipse(878, 828, 44, 25, TEAL)
    ellipse(942, 822, 48, 27, PINK)
    ellipse(912, 804, 40, 23, WHITE)
    rect(884, 792, 56, 12, BLUE, 200)
    # one sock escaping mid-sprint
    sock2 = [(952, 668), (980, 674), (976, 718), (996, 738), (982, 762),
             (952, 748), (954, 716)]
    polygon(sock2, YELLOW)
    rect(953, 688, 27, 9, RED)
    outline(sock2, 5, INK)

    # ---- head: big, turned up-left at the cloud, betrayal dawning
    circle(ox, oy, 82, SKIN)
    ellipse(ox + 34, oy + 30, 52, 58, SKIN_SH, 90)       # cheek shade
    # hair: cap + bun flying behind
    arc(ox, oy - 6, 80, 168, 372, 44, HAIR)
    circle(ox + 84, oy - 52, 34, HAIR)                   # bun
    capsule(ox + 52, oy - 66, ox + 84, oy - 52, 30, HAIR)
    circle(ox + 84, oy - 52, 12, RED)                    # hair tie
    ellipse(ox - 74, oy + 18, 16, 24, SKIN)              # ear
    # wide eyes, pupils up-left at the cloud
    ellipse(ox - 34, oy - 8, 21, 25, WHITE)
    ellipse(ox + 26, oy - 12, 21, 25, WHITE)
    circle(ox - 44, oy - 22, 10.5, INK)
    circle(ox + 16, oy - 26, 10.5, INK)
    circle(ox - 47, oy - 26, 3.5, WHITE)
    circle(ox + 13, oy - 30, 3.5, WHITE)
    outline([(ox - 54, oy - 30), (ox - 14, oy - 34)], 5, INK)  # upper lids
    # brows shot up and angled: "you waited for THIS?!"
    capsule(ox - 58, oy - 58, ox - 16, oy - 44, 11, HAIR)
    capsule(ox + 48, oy - 62, ox + 8, oy - 48, 11, HAIR)
    # nose + open O mouth of disbelief
    capsule(ox - 8, oy + 8, ox - 16, oy + 28, 8, SKIN_SH)
    ellipse(ox - 18, oy + 56, 20, 26, (122, 44, 48))
    ellipse(ox - 18, oy + 68, 13, 11, PINK)
    outline([(ox - 38, oy + 56), (ox - 30, oy + 34), (ox - 6, oy + 32),
             (ox + 2, oy + 56), (ox - 6, oy + 80), (ox - 30, oy + 80)],
            5, (150, 80, 70))
    circle(ox - 56, oy + 36, 17, PINK, 190)              # flushed cheeks
    circle(ox + 46, oy + 30, 15, PINK, 170)
    # sweat / shock drop flying off the temple
    raindrop(ox + 96, oy - 6, 13)
    # THE drop that just landed on the forehead
    splash(ox - 46, oy - 66, 24)
    raindrop(ox - 52, oy - 126, 19)

    # a few last drops in front, for depth (still only on the wet half)
    raindrop(84, 640, 24)
    raindrop(640, 660, 20)


# ---------------------------------------------------------------- output
def downsample():
    out = bytearray(W * H * 3)
    for y in range(H):
        row0 = (2 * y) * CW * 3
        row1 = (2 * y + 1) * CW * 3
        oi = y * W * 3
        for x in range(W):
            i0 = row0 + 6 * x
            i1 = row1 + 6 * x
            out[oi]     = (buf[i0]     + buf[i0 + 3] + buf[i1]     + buf[i1 + 3]) >> 2
            out[oi + 1] = (buf[i0 + 1] + buf[i0 + 4] + buf[i1 + 1] + buf[i1 + 4]) >> 2
            out[oi + 2] = (buf[i0 + 2] + buf[i0 + 5] + buf[i1 + 2] + buf[i1 + 5]) >> 2
            oi += 3
    return bytes(out)


def write_png(path, rgb):
    def chunk(tag, data):
        c = struct.pack(">I", len(data)) + tag + data
        return c + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)
    raw = bytearray()
    stride = W * 3
    for y in range(H):
        raw.append(0)
        raw += rgb[y * stride:(y + 1) * stride]
    png = (b"\x89PNG\r\n\x1a\n"
           + chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0))
           + chunk(b"IDAT", zlib.compress(bytes(raw), 9))
           + chunk(b"IEND", b""))
    parent = os.path.dirname(os.path.abspath(path))
    os.makedirs(parent, exist_ok=True)
    with open(path, "wb") as f:
        f.write(png)
    return len(png)


def main():
    draw()
    rgb = downsample()
    # Harness contract: /output/entry.png. MAKEFUN_OUTPUT_DIR / argv[1]
    # override only for local testing; default behaviour is unchanged.
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    path = os.path.join(out_dir, "entry.png")
    import sys
    if len(sys.argv) > 1:
        path = sys.argv[1]
    size = write_png(path, rgb)
    print(f"wrote {path}: {W}x{H}, {size} bytes")


if __name__ == "__main__":
    main()
