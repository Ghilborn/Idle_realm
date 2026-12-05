"""The loading screen's hero, torch and sword, painted as voxel pixel art over the rendered cave. Every piece is an
outline read off a close grid of the owner's reference, shaded as a rounded form: warm light from the torch (upper
right), a cool rim from the left, a dark outline, then seams, straps, studs and buckles on top.
python tools/blender/loading_hero.py <cave.png> <out.png>"""
import math
import random
import sys

from PIL import Image, ImageChops, ImageDraw, ImageFilter

W, H = 988, 1999          # the reference
ART = (1080, 2185)        # the screen's art
CELL = 0.8                # one painted dot, in reference pixels (finer than the art: smoothed when brought down)
K = 3.0 / CELL            # seam widths and studs are given in the old 3 px steps
GW, GH = int(W / CELL) + 1, int(H / CELL) + 1
TORCH = (668, 1105)       # where the light comes from
RNG = random.Random(9)


def rgb(h):
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


# material -> five tones from deep shadow to highlight
RAMPS = {
    "leather": ["0d0807", "1d110c", "341c11", "5c301a", "9a5426"],
    "tan": ["170d08", "2e1a0e", "563018", "8c5026", "d08a40"],
    "dark": ["07070a", "0f1015", "191a22", "2a2830", "4a3c38"],
    "steel_dk": ["0a0c10", "161a22", "272e3a", "434e5e", "7e8a9c"],
    "pad": ["1a0e08", "3c2210", "74421c", "bc7430", "f8bc6c"],
    "hood": ["08090d", "11141b", "1c222d", "2c3442", "45506200"[:6]],
    "skin": ["2a140c", "59291a", "a05a36", "da8c52", "ffc886"],
    "beard": ["120a06", "241309", "3c2010", "5e341a", "90562c"],
    "iron": ["16161a", "393940", "6c6a70", "a8a4a4", "eee6d8"],
    "steel": ["1c1e28", "424658", "7c8296", "c2c8d6", "ffffff"],
    "brass": ["241404", "563408", "946216", "d8a038", "ffe49a"],
    "wood": ["150b05", "2e1a0c", "4e2e14", "7a4a20", "b87432"],
}
COOL = ["07090d", "121821", "212c3a", "3a4c60", "6f8aa4"]


def smooth_noise(x, y, s, seed):
    def at(i, j):
        n = (i * 374761393 + j * 668265263 + seed * 1442695041) & 0xffffffff
        n = ((n ^ (n >> 13)) * 1274126177) & 0xffffffff
        return (n & 0xffff) / 65535.0
    fx, fy = x / s, y / s
    i, j = math.floor(fx), math.floor(fy)
    u, v = fx - i, fy - j
    return at(i, j) * (1 - u) * (1 - v) + at(i + 1, j) * u * (1 - v) + at(i, j + 1) * (1 - u) * v + at(i + 1, j + 1) * u * v


class Canvas:
    def __init__(self):
        self.im = Image.new("RGBA", (GW, GH), (0, 0, 0, 0))
        self.px = self.im.load()

    def part(self, poly, mat, round_=18.0, lit=1.0, folds=0.0, fold_angle=0.0, grain=0.16, outline=True, flat=None):
        """A piece of the figure: `poly` in reference pixels, shaded as a form rounded over `round_` pixels."""
        ramp = [rgb(c) for c in RAMPS[mat]]
        cool = [rgb(c) for c in COOL]
        seed = int(poly[0][0] * 7 + poly[0][1] * 13)
        # soften the corners of the outline: half way to a curve through its points
        curve = smooth_loop(poly, 6)
        flatp = [(poly[i // 6][0] + (poly[(i // 6 + 1) % len(poly)][0] - poly[i // 6][0]) * (i % 6) / 6,
                  poly[i // 6][1] + (poly[(i // 6 + 1) % len(poly)][1] - poly[i // 6][1]) * (i % 6) / 6) for i in range(len(curve))]
        shape = [((a_[0] + b_[0]) / 2, (a_[1] + b_[1]) / 2) for a_, b_ in zip(curve, flatp)]
        pad = int(round_ / CELL) + 4
        x0 = int(min(p_[0] for p_ in shape) / CELL) - pad
        y0 = int(min(p_[1] for p_ in shape) / CELL) - pad
        w_ = int(max(p_[0] for p_ in shape) / CELL) - x0 + pad
        h_ = int(max(p_[1] for p_ in shape) / CELL) - y0 + pad
        mask = Image.new("L", (w_, h_), 0)
        ImageDraw.Draw(mask).polygon([(x / CELL - x0, y / CELL - y0) for x, y in shape], fill=255)
        # the form's height: the outline blurred, so the shading rolls round it with no facets
        radius = max(2.0, min(round_, 26.0) / CELL * 0.5)
        tall = mask.filter(ImageFilter.GaussianBlur(radius))
        near = mask.filter(ImageFilter.GaussianBlur(2.0 / CELL))
        m, t, e = mask.load(), tall.load(), near.load()
        step = max(1, int(radius * 0.35))
        steep = radius * 2.2 / (255.0 * 2 * step)
        for j in range(step, h_ - step):
            for i in range(step, w_ - step):
                if m[i, j] < 128 or not (0 <= i + x0 < GW and 0 <= j + y0 < GH):
                    continue
                x, y = (i + x0 + 0.5) * CELL, (j + y0 + 0.5) * CELL
                gx = -(t[i + step, j] - t[i - step, j]) * steep
                gy = -(t[i, j + step] - t[i, j - step]) * steep
                ln = math.sqrt(gx * gx + gy * gy + 1.0)
                nx, ny, nz = gx / ln, gy / ln, 1.0 / ln
                lean = math.hypot(nx, ny)
                tx, ty = TORCH[0] - x, TORCH[1] - y
                far = math.hypot(tx, ty) or 1.0
                key = max(0.0, nx * tx / far * 0.9 + ny * ty / far * 0.9 + nz * 0.42)
                reach = max(0.25, min(1.15, 1.25 - far / 520.0))
                warm = key * reach * 1.25 * lit
                rim = max(0.0, -nx * 0.95 - ny * 0.2) * min(1.0, lean * 1.6)
                v = 0.1 + warm
                if folds:
                    c, sn = math.cos(fold_angle), math.sin(fold_angle)
                    v += math.sin((x * c + y * sn) / folds + smooth_noise(x, y, 30, seed) * 4.0) * 0.11
                v += (smooth_noise(x, y, 6, seed) - 0.5) * grain * 1.1 + (smooth_noise(x, y, 19, seed + 5) - 0.5) * grain * 0.9
                v += (smooth_noise(x, y, 2.2, seed + 9) - 0.5) * grain * 0.9  # leather and cloth grain
                use = ramp
                if rim > 0.3 and warm < 0.5:
                    use, v = cool, 0.22 + rim * 0.7
                level = max(0.0, min(4.0, v * 4.4 - 0.4))
                if flat is not None:
                    level = float(flat)
                if outline and e[i, j] < 235 and warm < 0.55 and rim < 0.45:
                    level *= max(0.0, (e[i, j] - 128) / 107.0) * 0.7 + 0.15
                low = int(level)
                part_ = level - low
                a_, b_ = use[low], use[min(4, low + 1)]
                self.px[i + x0, j + y0] = (*[int(a_[n] + (b_[n] - a_[n]) * part_) for n in range(3)], 255)

    def line(self, points, colour, width=1, every=0):
        """A seam, stitch row or strap edge (reference pixels)."""
        d = ImageDraw.Draw(self.im)
        c = (*rgb(colour), 255)
        w = max(1, round(width * K * 0.62))
        step = 0.0
        for (ax, ay), (bx, by) in zip(points, points[1:]):
            long_ = math.hypot(bx - ax, by - ay)
            n = max(1, int(long_ / 3.0))
            for k in range(n):
                step += 1
                if every and step % every >= every / 2:
                    continue
                p0 = ((ax + (bx - ax) * k / n) / CELL, (ay + (by - ay) * k / n) / CELL)
                p1 = ((ax + (bx - ax) * (k + 1) / n) / CELL, (ay + (by - ay) * (k + 1) / n) / CELL)
                d.line([p0, p1], fill=c, width=w)
                d.ellipse([p1[0] - w / 2, p1[1] - w / 2, p1[0] + w / 2, p1[1] + w / 2], fill=c)
        self.px = self.im.load()

    def dots(self, points, colour, size=1):
        d = ImageDraw.Draw(self.im)
        r = size * K * 0.42
        for x, y in points:
            cx, cy = x / CELL + r, y / CELL + r
            d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=(*rgb(colour), 255))
        self.px = self.im.load()


def u(points):  # the 4x grid of the upper body
    return [(340 + x / 4.0, 1080 + y / 4.0) for x, y in points]


def lo(points):  # the 3x grid of the legs
    return [(150 + x / 3.0, 1300 + y / 3.0) for x, y in points]


def figure(c):
    # the cloak behind
    c.part(u([(470, 440), (620, 470), (820, 480), (880, 620), (880, 900), (860, 1100), (700, 1180), (420, 1160), (380, 900), (420, 620)]), "dark", 40, 0.5, 9, 0.2)
    # ---- legs
    c.part(lo([(800, 380), (960, 400), (960, 470), (930, 560), (880, 640), (790, 640), (770, 520), (790, 420)]), "dark", 38, 0.75, 8, 1.0)      # left thigh
    c.part(lo([(1060, 360), (1250, 360), (1340, 420), (1390, 500), (1400, 580), (1250, 590), (1220, 520), (1130, 440)]), "leather", 36, 0.85, 8, 2.1)  # right thigh
    c.part(lo([(775, 590), (885, 600), (850, 700), (800, 800), (775, 900), (780, 965), (690, 970), (680, 890), (700, 740), (740, 640)]), "dark", 24, 0.8, 7, 0.1)   # left boot
    c.part(lo([(1240, 560), (1400, 550), (1395, 660), (1365, 760), (1370, 850), (1262, 860), (1255, 780), (1225, 680)]), "leather", 28, 0.8, 7, 0.1)        # right boot
    c.part(lo([(680, 880), (780, 890), (785, 965), (760, 990), (630, 1000), (622, 965), (665, 930)]), "leather", 20, 0.7)          # left foot
    c.part(lo([(1255, 840), (1372, 840), (1430, 890), (1500, 925), (1505, 955), (1260, 945), (1250, 900)]), "leather", 20, 0.85)    # right foot
    c.part(lo([(770, 505), (870, 520), (885, 560), (860, 620), (775, 610)]), "tan", 16, 0.65)      # knee guards
    c.part(lo([(1340, 470), (1405, 468), (1420, 540), (1400, 590), (1340, 590)]), "tan", 16, 1.1)
    for top in ((lo([(745, 630), (850, 645)])), (lo([(715, 715), (835, 735)])), lo([(1225, 665), (1395, 650)]), lo([(1245, 745), (1385, 735)])):
        c.line(top, "070403", 2)
        c.line([(x, y - CELL * 1.2) for x, y in top], "6a3a1c")
    c.line(lo([(630, 998), (790, 985)]), "050303", 2)
    c.line(lo([(1260, 948), (1505, 958)]), "050303", 2)
    # ---- the coat's split skirts
    c.part(lo([(850, 130), (1035, 160), (985, 300), (940, 450), (860, 430), (790, 390), (760, 370), (810, 260)]), "leather", 24, 0.8, 6, 0.35)
    c.part(lo([(1100, 150), (1230, 140), (1300, 250), (1358, 385), (1275, 435), (1200, 310), (1120, 200)]), "tan", 22, 0.95, 6, -0.5)
    c.part(lo([(990, 170), (1100, 160), (1130, 260), (1180, 370), (1000, 380), (960, 340)]), "dark", 30, 0.55, 7, 0.1)
    c.line(lo([(1000, 170), (940, 300), (900, 420)]), "9a5a2a", 1)
    c.line(lo([(1025, 180), (968, 310), (935, 440)]), "0a0504", 2)
    c.line(lo([(1115, 165), (1210, 260), (1345, 380)]), "e09a50", 1)
    c.line(lo([(1100, 185), (1190, 290), (1280, 425)]), "0a0504", 2)
    c.line(lo([(780, 365), (870, 410), (945, 440)]), "6a4026", 1, 4)
    c.line(lo([(1205, 330), (1275, 430), (1355, 388)]), "c07830", 1, 4)
    # ---- torso
    c.part(u([(480, 480), (700, 490), (830, 520), (850, 640), (820, 780), (830, 960), (480, 970), (470, 830), (420, 640)]), "leather", 46, 0.85, 0, 0, 0.18)
    c.part(u([(430, 560), (520, 520), (560, 700), (500, 900), (440, 940), (420, 760)]), "steel_dk", 30, 0.6, 7, 1.4)  # the shaded side
    c.part(u([(640, 520), (790, 520), (835, 600), (820, 700), (740, 760), (660, 700), (620, 590)]), "tan", 34, 1.0, 0, 0, 0.24)   # chest plate
    c.part(u([(600, 800), (800, 790), (815, 950), (600, 960)]), "leather", 40, 0.8, 4.2, math.pi / 2)  # laced lower cuirass
    for y in (850, 905):
        c.line(u([(605, y), (800, y - 6)]), "080403", 2)
        c.line(u([(612, y - 16), (660, y - 18)]), "d89048", 1)
        c.line(u([(690, y - 18), (735, y - 20)]), "d89048", 1)
    c.line(u([(660, 800), (655, 955)]), "0a0504", 1)
    # crossed straps
    c.part(u([(480, 505), (545, 490), (860, 840), (850, 900), (800, 880), (490, 560)]), "tan", 14, 0.9, 0, 0, 0.1)
    c.part(u([(780, 520), (830, 560), (520, 880), (450, 900), (460, 850)]), "leather", 14, 0.8, 0, 0, 0.1)
    c.line(u([(545, 495), (858, 842)]), "f0b46a", 1, 6)
    c.line(u([(486, 560), (800, 884)]), "0a0504", 1)
    c.line(u([(450, 896), (780, 556)]), "070403", 1)
    c.dots(u([(545, 560), (590, 605), (700, 725), (750, 780), (790, 815), (520, 840), (575, 790)]), "ffdc9a")
    c.dots(u([(640, 545), (676, 540), (695, 555), (760, 565), (655, 645), (740, 690), (600, 620), (590, 640), (578, 636)]), "fff0c8")
    c.part(u([(618, 560), (665, 555), (672, 600), (625, 606)]), "iron", 10, 1.1)   # the strap's clasp
    # ---- belt, buckle, pouches
    c.part(u([(380, 955), (900, 950), (905, 1060), (390, 1068)]), "leather", 22, 0.75, 0, 0, 0.08)
    c.line(u([(385, 962), (900, 958)]), "b06c2e", 1)
    c.line(u([(390, 1062), (902, 1054)]), "050303", 2)
    for x in (520, 560, 790, 835):
        c.part(u([(x, 962), (x + 28, 962), (x + 28, 1056), (x, 1056)]), "tan", 8, 0.85)
    c.part(u([(618, 955), (732, 952), (736, 1072), (620, 1074)]), "iron", 14, 1.1)
    c.part(u([(646, 982), (706, 980), (708, 1046), (648, 1048)]), "dark", 8, 0.4, outline=False)
    c.line(u([(646, 1014), (690, 1012)]), "d8d0c0", 2)
    c.part(u([(325, 940), (462, 945), (466, 1130), (420, 1160), (340, 1130), (318, 1040)]), "leather", 28, 0.85)
    c.part(u([(325, 940), (462, 945), (455, 1005), (330, 1000)]), "tan", 16, 0.8)
    c.part(u([(845, 945), (935, 955), (950, 1105), (870, 1115), (850, 1050)]), "leather", 24, 1.05)
    c.part(u([(845, 945), (935, 955), (930, 1005), (850, 998)]), "tan", 14, 1.15)
    c.dots(u([(392, 1020), (893, 1030)]), "ffe0a0", 2)
    # ---- sword arm: banded sleeve and bracer in cool shade, running down to the fist
    c.part(u([(370, 530), (470, 520), (440, 640), (370, 720), (290, 830), (200, 810), (230, 690), (260, 590), (300, 540)]), "steel_dk", 26, 0.65, 0, 0, 0.14)
    for a, b in (((245, 610), (390, 640)), ((235, 660), (370, 700)), ((225, 715), (340, 760)), ((210, 765), (315, 800))):
        c.line(u([a, b]), "05070a", 2)
        c.line(u([(a[0], a[1] - 12), (a[0] + 50, a[1] - 4)]), "6a809a", 1)
    c.part(u([(180, 790), (300, 825), (240, 950), (190, 1040), (60, 1010), (90, 880), (120, 820)]), "leather", 24, 0.75, 0, 0, 0.22)
    c.part(u([(120, 830), (220, 850), (180, 950), (90, 930)]), "steel_dk", 14, 0.8, 0, 0, 0.2)
    c.dots(u([(130, 850), (98, 880), (75, 912), (160, 905), (200, 940), (110, 960), (70, 975)]), "b0c0d4")
    # ---- torch arm: sleeve, gold-lit bracer
    c.part(u([(780, 480), (900, 480), (1010, 560), (1100, 600), (1090, 690), (960, 700), (860, 640), (800, 590)]), "leather", 30, 1.1, 5.0, 0.7)
    c.part(u([(940, 590), (1100, 590), (1120, 560), (1230, 540), (1260, 640), (1150, 680), (1050, 730), (960, 700)]), "tan", 26, 1.15, 0, 0, 0.2)
    for a, b in (((1030, 600), (1060, 710)), ((1090, 595), (1120, 695)), ((1160, 560), (1190, 665))):
        c.line(u([a, b]), "1c0e06", 2)
        c.line(u([(a[0] - 14, a[1] + 4), (b[0] - 14, b[1] - 6)]), "ffc878", 1)
    c.part(u([(890, 640), (1000, 690), (960, 760), (900, 720)]), "dark", 18, 0.6)   # cloth hanging under the arm
    # ---- shoulder plates in lames
    for k in (2, 1, 0):
        d = k * 62
        c.part(u([(235 + k * 12, 510 + d), (300 + k * 10, 430 + d), (400, 400 + d), (500 - k * 14, 460 + d), (480 - k * 14, 530 + d), (420, 500 + d), (330, 490 + d), (260, 560 + d)]), "steel_dk", 18, 0.9, 0, 0, 0.18)
        c.line(u([(255 + k * 14, 530 + d), (345, 476 + d), (470 - k * 14, 512 + d)]), "93a6bc" if k == 0 else "52627a", 1)
        c.part(u([(775 + k * 6, 395 + d), (890, 400 + d), (985 - k * 14, 445 + d), (960 - k * 14, 530 + d), (880, 520 + d), (790 + k * 6, 480 + d)]), "pad", 20, 1.2, 0, 0, 0.16)
        c.line(u([(782, 478 + d), (880, 512 + d), (955 - k * 14, 524 + d)]), "1c0c04", 2)
        c.line(u([(790, 402 + d), (888, 406 + d), (975 - k * 14, 448 + d)]), "ffe0a4", 1)
    c.dots(u([(345, 475), (870, 455), (900, 462)]), "ffe8b8", 1)
    # ---- the hood's back, then the neck and face looking up to the right, then the hood's front
    c.part(u([(415, 330), (430, 200), (470, 100), (545, 55), (660, 45), (730, 70), (700, 120), (620, 140), (575, 300), (560, 420), (500, 500), (430, 450)]), "hood", 52, 0.8, 8, 0.9)
    c.part(u([(620, 100), (720, 80), (780, 170), (790, 330), (720, 440), (640, 470), (570, 400), (560, 280), (590, 160)]), "dark", 20, 0.3, outline=False)   # the shadow inside
    c.part(u([(600, 340), (700, 340), (715, 440), (665, 480), (605, 420)]), "skin", 28, 0.7)     # neck
    face = u([(625, 140), (680, 125), (718, 150), (722, 190), (742, 215), (760, 262), (738, 276), (746, 300), (738, 318), (752, 330), (740, 350), (690, 352), (635, 330), (600, 280), (598, 200)])
    c.part(face, "skin", 26, 1.05, 0, 0, 0.03)

    def soft(points, colour, alpha, blur=4.0):
        """A soft-edged touch of colour (4x grid points)."""
        over = Image.new("RGBA", c.im.size, (0, 0, 0, 0))
        ImageDraw.Draw(over).polygon([(x / CELL, y / CELL) for x, y in smooth_loop(u(points), 5)], fill=(*rgb(colour), alpha))
        over = over.filter(ImageFilter.GaussianBlur(blur / CELL * 0.4))
        over.putalpha(ImageChops.multiply(over.getchannel("A"), c.im.getchannel("A")))
        c.im.alpha_composite(over)
        c.px = c.im.load()

    soft([(600, 200), (645, 215), (650, 300), (620, 320), (598, 270)], "3a160c", 170, 10)     # the shaded cheek
    soft([(628, 190), (665, 180), (692, 196), (670, 215), (638, 214)], "4a1c0c", 190, 5)      # eye sockets
    soft([(702, 180), (728, 176), (732, 200), (710, 208)], "4a1c0c", 170, 4)
    soft([(690, 200), (706, 238), (716, 262), (698, 262), (686, 230)], "6a2c16", 170, 4)      # side of the nose
    soft([(700, 190), (710, 196), (734, 254), (742, 262), (726, 262), (708, 226)], "ffd8a4", 220, 3)  # its lit bridge
    soft([(646, 236), (682, 228), (690, 250), (658, 262)], "f0a468", 150, 7)                  # cheekbone
    soft([(654, 140), (710, 134), (718, 162), (668, 170)], "ffcc94", 150, 8)                  # forehead
    for lid in ([(640, 202), (656, 195), (678, 200), (660, 209)], [(706, 194), (716, 189), (728, 194), (717, 199)]):
        soft(lid, "f4e2cc", 255, 1.0)
    soft([(660, 196), (670, 196), (671, 207), (661, 207)], "120806", 255, 0.8)
    soft([(716, 190), (724, 190), (724, 199), (716, 199)], "120806", 255, 0.8)
    c.line(u([(638, 200), (656, 192), (680, 199)]), "3a1a0c", 1)
    c.line(u([(626, 182), (650, 170), (686, 180)]), "221006", 2)        # brows
    c.line(u([(703, 178), (716, 170), (732, 174)]), "221006", 2)
    c.line(u([(714, 262), (724, 266), (736, 262)]), "5a2410", 1)        # nostril
    c.part(u([(598, 255), (634, 288), (668, 298), (704, 290), (744, 296), (752, 330), (736, 352), (692, 358), (636, 336), (602, 302)]), "beard", 12, 1.0, 2.4, 0.9, 0.3, False)
    c.part(u([(662, 286), (690, 270), (718, 276), (746, 288), (724, 292), (694, 290), (668, 298)]), "beard", 6, 0.9, 2.0, 0.6, 0.2, False)  # moustache
    soft([(698, 298), (722, 294), (740, 298), (718, 308)], "a0503c", 255, 1.2)    # lips
    c.line(u([(698, 299), (718, 297), (740, 298)]), "3a140c", 1)
    # the hood's front edge: a leather band round the face, lit on the torch side
    c.part(u([(640, 55), (710, 50), (745, 95), (775, 170), (800, 260), (815, 345), (795, 355), (775, 280), (752, 200), (718, 115), (668, 85), (628, 120), (598, 180), (575, 270), (585, 360), (630, 430), (680, 470), (665, 500), (600, 450), (555, 400), (538, 330), (565, 230), (590, 120)]), "pad", 9, 0.95, 0, 0, 0.14)
    c.line(u([(648, 66), (706, 62), (738, 100), (768, 172), (794, 262), (808, 340)]), "ffd890", 1)
    c.part(u([(790, 340), (815, 345), (740, 440), (690, 495), (668, 478), (730, 420)]), "tan", 12, 1.0)
    c.part(u([(440, 420), (520, 470), (600, 480), (680, 500), (760, 450), (800, 500), (700, 545), (560, 540), (470, 500)]), "hood", 22, 0.9, 5, 0.3)   # the hood's collar
    c.line(u([(420, 205), (440, 130), (490, 90), (552, 58), (640, 50)]), "7890ac", 1)
    # ---- the fist on the torch
    c.part(u([(1245, 495), (1300, 480), (1385, 505), (1395, 610), (1330, 640), (1255, 625), (1232, 560)]), "tan", 22, 1.2)
    for y in (525, 562, 598):
        c.line(u([(1272, y), (1388, y - 4)]), "2a1206", 2)
        c.line(u([(1276, y - 18), (1370, y - 20)]), "ffd08a", 1)


def sword(c):
    """Held up and out at an angle from the lower fist (as the owner asked)."""
    hx, hy = 362.0, 1352.0
    ux, uy = -0.62, -0.785
    nx, ny = -uy, ux

    def at(d, s=0.0):
        return (hx + ux * d + nx * s, hy + uy * d + ny * s)

    c.part([at(34, 11), at(236, 8), at(282, 0), at(236, -8), at(34, -11)], "steel", 11, 1.05, 0, 0, 0.06)
    c.line([at(40, -8), at(236, -5), at(278, 0)], "ffffff", 1)
    c.line([at(40, 0), at(230, 0)], "3a3e50", 1)
    c.line([at(40, 8), at(236, 6)], "30343f", 1)
    c.part([at(34, 38), at(42, 34), at(34, 0), at(42, -34), at(34, -38), at(20, 0)], "brass", 8, 1.1)
    c.dots([at(30, 36), at(30, -36)], "fff0c0", 2)
    c.part([at(24, 8), at(24, -8), at(-40, -7), at(-40, 7)], "leather", 7, 0.9)
    for d in (-30, -16, -2, 12):
        c.line([at(d, -8), at(d + 6, 8)], "a86428", 1)
    c.part([at(-38, 0), at(-46, 11), at(-60, 0), at(-46, -11)], "brass", 8, 1.0)
    # the fist closed round the grip, over it
    c.part([(340, 1340), (368, 1326), (388, 1346), (384, 1376), (356, 1394), (336, 1374)], "leather", 14, 0.95)
    for k in range(3):
        c.line([(342 + k * 3, 1344 + k * 14), (374 + k * 2, 1334 + k * 14)], "070403", 1)
        c.line([(346 + k * 3, 1349 + k * 14), (366 + k * 2, 1343 + k * 14)], "b06c30", 1)


def torch(c):
    c.part([(660, 1150), (672, 1148), (684, 1280), (674, 1282)], "wood", 7, 1.1, 2.0, 0.0)
    for y in (1246, 1258, 1270):
        c.part([(667, y), (684, y - 3), (685, y + 5), (668, y + 8)], "leather", 4, 1.0)
    c.part([(650, 1128), (680, 1125), (676, 1170), (656, 1172)], "tan", 10, 1.2, 3.0, 0.8)
    c.line([(651, 1142), (678, 1136)], "2a1408", 2)
    c.line([(653, 1158), (677, 1152)], "2a1408", 2)
    c.line([(650, 1129), (680, 1126)], "ffd080", 2)


FLAME = (   # tongues, outermost first: colour, outline
    ("b82a02", [(648, 1130), (632, 1100), (640, 1070), (634, 1040), (652, 1055), (654, 1018), (668, 1042), (676, 996), (688, 1044), (702, 1026), (696, 1062), (712, 1084), (702, 1114), (684, 1132)]),
    ("f25a06", [(650, 1128), (640, 1100), (648, 1076), (644, 1056), (660, 1068), (662, 1032), (674, 1052), (680, 1018), (684, 1056), (694, 1046), (690, 1074), (702, 1092), (694, 1118), (680, 1130)]),
    ("ff9a10", [(652, 1127), (648, 1102), (656, 1082), (655, 1068), (664, 1076), (668, 1046), (676, 1066), (682, 1044), (682, 1072), (692, 1092), (688, 1116), (678, 1128)]),
    ("ffd038", [(655, 1126), (655, 1104), (664, 1090), (666, 1066), (674, 1082), (678, 1068), (684, 1096), (682, 1118), (674, 1127)]),
    ("fff6c8", [(660, 1124), (662, 1108), (670, 1090), (676, 1106), (678, 1118), (671, 1126)]),
)


def smooth_loop(points, n=8):
    out = []
    m = len(points)
    for i in range(m):
        p0, p1, p2, p3 = (points[(i + d) % m] for d in (-1, 0, 1, 2))
        for k in range(n):
            t = k / n
            out.append(tuple(0.5 * (2 * p1[a] + (p2[a] - p0[a]) * t + (2 * p0[a] - 5 * p1[a] + 4 * p2[a] - p3[a]) * t * t
                                    + (3 * p1[a] - p0[a] - 3 * p2[a] + p3[a]) * t ** 3) for a in (0, 1)))
    return out


def flame():
    """The fire: layered tongues with soft edges, and sparks."""
    over = 2  # supersampling
    im = Image.new("RGBA", (ART[0] * over, ART[1] * over), (0, 0, 0, 0))
    kx, ky = ART[0] * over / W, ART[1] * over / H
    for n, (colour, poly) in enumerate(FLAME):
        layer = Image.new("RGBA", im.size, (0, 0, 0, 0))
        ImageDraw.Draw(layer).polygon([(x * kx, y * ky) for x, y in smooth_loop(poly)], fill=(*rgb(colour), 255))
        im = Image.alpha_composite(im, layer.filter(ImageFilter.GaussianBlur((3.5 - n * 0.4) * over)))
    d = ImageDraw.Draw(im)
    for _ in range(34):
        x, y, r = RNG.gauss(670, 20), RNG.uniform(940, 1050), RNG.uniform(0.8, 2.0)
        d.ellipse([(x - r) * kx, (y - r) * ky, (x + r) * kx, (y + r) * ky], fill=(*rgb(RNG.choice(["ffb030", "ff7a10", "ffe080"])), 255))
    return im.resize(ART, Image.LANCZOS)


def voxels(art, size, seed=3, colours=56):
    """Turns a smooth picture (RGBA, art size) into voxel art: cubes `size` art pixels across, each one flat in one
    of a limited set of colours with its own slight tone, a lit top edge and a shaded foot and side."""
    w, h = math.ceil(ART[0] / size), math.ceil(ART[1] / size)
    small = art.resize((w, h), Image.BOX)
    alpha = small.getchannel("A").point(lambda v: 255 if v > 110 else 0)
    rgb_ = small.convert("RGB").quantize(colours, method=Image.MEDIANCUT, dither=Image.Dither.NONE).convert("RGB")
    r = random.Random(seed)
    tone = Image.new("L", (w, h))
    tone.putdata([r.choice((0, 0, 0, 7, 14)) for _ in range(w * h)])
    rgb_ = ImageChops.add(rgb_, Image.merge("RGB", (tone, tone, tone)), 1.0, -4)
    up = (round(w * size), round(h * size))
    colour = rgb_.resize(up, Image.NEAREST)
    cover = alpha.resize(up, Image.NEAREST)
    top, foot = Image.new("L", up, 0), Image.new("L", up, 0)
    dt, df = ImageDraw.Draw(top), ImageDraw.Draw(foot)
    for k in range(h):
        y = round(k * size)
        dt.line([(0, y), (up[0], y)], fill=24)
        df.line([(0, round((k + 1) * size) - 1), (up[0], round((k + 1) * size) - 1)], fill=30)
    for k in range(w):
        df.line([(round((k + 1) * size) - 1, 0), (round((k + 1) * size) - 1, up[1])], fill=18)
    colour = ImageChops.add(colour, Image.merge("RGB", (top, top, top)))
    colour = ImageChops.subtract(colour, Image.merge("RGB", (foot, foot, foot)))
    colour.putalpha(cover)
    return colour.crop((0, 0) + ART)


def finished(canvas):
    """The painted figure as voxel art: small cubes, finer still over the face."""
    big = canvas.im.resize((round(GW * CELL * ART[0] / W), round(GH * CELL * ART[1] / H)), Image.LANCZOS).crop((0, 0) + ART)
    big = big.filter(ImageFilter.UnsharpMask(1.2, 80, 2))
    out = voxels(big, 4.0)
    fine = voxels(big, 2.2, 5, 96)
    box = (round(484 * ART[0] / W), round(1108 * ART[1] / H), round(532 * ART[0] / W), round(1178 * ART[1] / H))
    out.paste(fine.crop(box), box)
    return out


def glow(base, centre, radius, colour, strength):
    """Adds soft light to `base` round a point (reference pixels)."""
    mask = Image.new("L", ART, 0)
    x, y = centre[0] * ART[0] / W, centre[1] * ART[1] / H
    r = radius * ART[0] / W
    ImageDraw.Draw(mask).ellipse([x - r, y - r, x + r, y + r], fill=int(255 * strength))
    mask = mask.filter(ImageFilter.GaussianBlur(r * 0.7))
    add = Image.merge("RGB", [mask.point(lambda v, c=c: v * c // 255) for c in colour])
    return ImageChops.add(base, add)


def main(cave, out):
    base = Image.open(cave).convert("RGB").resize(ART, Image.LANCZOS)
    # the ground shadow under the feet, and the torch's warmth on cave and floor behind the figure
    shade = Image.new("L", ART, 0)
    d = ImageDraw.Draw(shade)
    for cx, cy, rx, ry in ((390, 1636, 70, 16), (610, 1630, 80, 16), (500, 1632, 170, 26)):
        d.ellipse([(cx - rx) * ART[0] / W, (cy - ry) * ART[1] / H, (cx + rx) * ART[0] / W, (cy + ry) * ART[1] / H], fill=170)
    base = Image.composite(Image.new("RGB", ART, (2, 3, 4)), base, shade.filter(ImageFilter.GaussianBlur(12)))
    base = glow(base, (670, 1090), 150, (120, 50, 10), 0.55)
    base = glow(base, (560, 1600), 110, (90, 44, 14), 0.4)
    body = Canvas()
    torch(body)
    figure(body)
    sword(body)
    figure_im = finished(body)
    base.paste(figure_im, (0, 0), figure_im)
    flame_im = voxels(flame(), 4.0, 11, 40)
    base.paste(flame_im, (0, 0), flame_im)
    base = glow(base, (669, 1090), 36, (255, 150, 40), 0.55)
    base = glow(base, (668, 1075), 80, (150, 70, 14), 0.5)
    base.save(out)
    print("saved", out)


main(sys.argv[1], sys.argv[2])
