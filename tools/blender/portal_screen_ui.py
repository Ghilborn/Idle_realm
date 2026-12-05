"""The teleport screen's pictures: the rendered scene graded, and the caption and progress bar drawn as rounded,
rough-edged bodies (own letter shapes, no system font).
python tools/blender/portal_screen_ui.py <scene.png> assets/ui/teleport"""
import sys

import os
import random
from PIL import Image, ImageChops, ImageDraw, ImageFilter

GLYPHS = {  # 7 x 9, blackletter-leaning
    "L": ["#.#....", ".##....", "..#....", "..#....", "..#....", "..#....", "..#...#", ".######", "#.####."],
    "O": ["..###..", ".##.##.", "##...##", "##...##", "##...##", "##...##", "##...##", ".##.##.", "..###.."],
    "A": ["..###..", ".#..##.", "....##.", ".#####.", "##..##.", "##..##.", "##..##.", "##.###.", ".###.##"],
    "D": ["#####..", ".##.##.", ".##..##", ".##..##", ".##..##", ".##..##", ".##..##", ".##.##.", "#####.."],
    "I": ["######.", "#.##.#.", "..##...", "..##...", "..##...", "..##...", "..##...", "#.##.#.", "######."],
    "N": ["#....#.", "##..###", ".##..##", ".###.##", ".######", ".##.###", ".##..##", "###..##", ".#...#."],
    "G": ["..####.", ".##..##", "##.....", "##.....", "##..###", "##...##", "##...##", ".##..##", "..####."],
    "T": ["#######", "#.###.#", "..###..", "..###..", "..###..", "..###..", "..###..", "..###..", ".#####."],
    "E": ["#######", ".##...#", ".##....", ".##.#..", ".####..", ".##.#..", ".##....", ".##...#", "#######"],
    "P": ["######.", ".##..##", ".##..##", ".##..##", ".#####.", ".##....", ".##....", ".##....", "####..."],
    "R": ["######.", ".##..##", ".##..##", ".##..##", ".#####.", ".##.#..", ".##.##.", ".##..##", "####.##"],
}


def epx(rows):
    """Scale2x: twice the resolution with the diagonals smoothed."""
    h, w = len(rows), len(rows[0])
    get = lambda r, c: rows[r][c] if 0 <= r < h and 0 <= c < w else "."
    out = []
    for r in range(h):
        a_line, b_line = "", ""
        for c in range(w):
            p, a, b, cc, dd = get(r, c), get(r - 1, c), get(r, c + 1), get(r, c - 1), get(r + 1, c)
            e0 = a if cc == a and cc != dd and a != b else p
            e1 = b if a == b and a != cc and b != dd else p
            e2 = cc if dd == cc and dd != b and cc != a else p
            e3 = dd if b == dd and b != a and dd != cc else p
            a_line += e0 + e1
            b_line += e2 + e3
        out += [a_line, b_line]
    return out


W, H = 1080, 1920
random.seed(5)


def jitter_mesh(img, cell, amp):
    """Pushes the picture about by up to `amp` px on a grid of `cell` px (wandering outlines)."""
    cols, rows = W // cell + 1, H // cell + 1
    pts = [[(i * cell + random.uniform(-amp, amp), j * cell + random.uniform(-amp, amp)) for j in range(rows + 1)] for i in range(cols + 1)]
    mesh = []
    for i in range(cols):
        for j in range(rows):
            quad = pts[i][j] + pts[i][j + 1] + pts[i + 1][j + 1] + pts[i + 1][j]
            mesh.append(((i * cell, j * cell, (i + 1) * cell, (j + 1) * cell), quad))
    return img.transform((W, H), Image.MESH, mesh, Image.BILINEAR)


def roughen(mask, amp=2.6, soft=2.2):
    """Rounds a shape's corners and lets its outline wander."""
    m = mask.filter(ImageFilter.GaussianBlur(soft))
    m = jitter_mesh(jitter_mesh(m, 14, amp), 6, amp * 0.5)
    return m.point(lambda v: 255 if v > 127 else 0)


def gradient(box_top, box_bottom, top, bottom):
    col = Image.new("RGB", (W, H), tuple(bottom))
    d = ImageDraw.Draw(col)
    for y in range(H):
        t = max(0.0, min(1.0, (y - box_top) / max(1, box_bottom - box_top)))
        d.line([(0, y), (W, y)], fill=tuple(int(p + (q - p) * t) for p, q in zip(top, bottom)))
    return col


def solid(img, shape, top, bottom, bevel=5.0, grain=0.12, shadow=True):
    """Paints a rounded, lit-from-the-upper-left body of `shape`, with a soft shadow."""
    if shadow:
        sh = ImageChops.offset(shape, 6, 8).filter(ImageFilter.GaussianBlur(5))
        img.paste((10, 8, 18), (0, 0), sh.point(lambda v: int(v * 0.8)))
    box = shape.getbbox()
    col = gradient(box[1], box[3], top, bottom)
    dome = shape.filter(ImageFilter.GaussianBlur(bevel))
    k = max(2, int(bevel))
    lit = ImageChops.subtract(dome, ImageChops.offset(dome, k, k))
    dark = ImageChops.subtract(dome, ImageChops.offset(dome, -k, -k))
    col = ImageChops.add(col, Image.merge("RGB", [lit.point(lambda v: int(v * 0.8))] * 3))
    col = ImageChops.subtract(col, Image.merge("RGB", [dark.point(lambda v: int(v * 0.75))] * 3))
    if grain:
        coarse = Image.effect_noise((W // 5, H // 5), 60).resize((W, H), Image.BICUBIC)
        fine = Image.effect_noise((W // 2, H // 2), 40).resize((W, H), Image.BILINEAR)
        n = Image.blend(coarse, fine, 0.4)
        amount = int(grain * 105)
        up = n.point(lambda v: max(0, min(255, (v - 128) * amount // 48)))
        down = n.point(lambda v: max(0, min(255, (128 - v) * amount // 48)))
        col = ImageChops.add(col, Image.merge("RGB", [up] * 3))
        col = ImageChops.subtract(col, Image.merge("RGB", [down] * 3))
    img.paste(col, (0, 0), shape.filter(ImageFilter.GaussianBlur(0.8)))


def text_mask(text, cx, y, s):
    mask = Image.new("L", (W, H), 0)
    d = ImageDraw.Draw(mask)
    x0 = cx - (len(text) * 16 - 2) * s // 2
    for i, ch in enumerate(text):
        for r, line in enumerate(epx(GLYPHS[ch])):
            for c, bit in enumerate(line):
                if bit == "#":
                    px, py = x0 + (i * 16 + c) * s, y + r * s
                    d.ellipse([px - 1, py - 1, px + s + 1, py + s + 1], fill=255)
                    d.rectangle([px, py + 1, px + s, py + s - 1], fill=255)
    return mask


def box_mask(box, radius):
    mask = Image.new("L", (W, H), 0)
    ImageDraw.Draw(mask).rounded_rectangle(box, radius, fill=255)
    return mask


def pebble(img, cx, cy, r, colour):
    mask = Image.new("L", (W, H), 0)
    ImageDraw.Draw(mask).polygon([(cx, cy - r * 1.25), (cx + r, cy), (cx, cy + r * 1.25), (cx - r, cy)], fill=255)
    solid(img, roughen(mask, 1.2, 2.5), tuple(min(255, int(c * 1.3)) for c in colour), tuple(int(c * 0.7) for c in colour), 4.0, 0.08)


def grade(im):
    """A soft glow off the bright parts and darkened edges."""
    bright = im.point(lambda v: max(0, v - 150) * 2)
    glow = bright.filter(ImageFilter.GaussianBlur(16))
    im = ImageChops.screen(im, glow.point(lambda v: int(v * 0.55)))
    edge = Image.new("L", (108, 192), 0)
    ImageDraw.Draw(edge).ellipse([-30, -22, 138, 214], fill=255)
    edge = edge.filter(ImageFilter.GaussianBlur(17)).resize((W, H), Image.BICUBIC)
    return Image.composite(im, im.point(lambda v: int(v * 0.45)), edge)


def layer(draw):
    """What `draw` paints, as a transparent picture: painted on black and on white, the difference is the alpha."""
    shots = []
    for ground in ((0, 0, 0), (255, 255, 255)):
        random.seed(5)
        im = Image.new("RGB", (W, H), ground)
        draw(im)
        shots.append(im)
    alpha = ImageChops.invert(ImageChops.subtract(shots[1], shots[0]).convert("L"))
    out = Image.new("RGBA", (W, H))
    px, a, black = out.load(), alpha.load(), shots[0].load()
    box = alpha.point(lambda v: 255 if v > 2 else 0).getbbox()
    for y in range(box[1], box[3]):
        for x in range(box[0], box[2]):
            k = a[x, y]
            if k > 2:
                px[x, y] = tuple(min(255, c * 255 // k) for c in black[x, y]) + (k,)
    return out, box


def caption(im):
    solid(im, roughen(text_mask("TELEPORTING", 540, 1590, 5), 1.9, 1.6), (255, 232, 156), (192, 126, 40), 3.5, 0.1)


def trough(im):
    solid(im, roughen(box_mask((106, 1710, 974, 1786), 36), 3.5, 3.0), (156, 156, 170), (90, 92, 110), 6.0, 0.18)
    solid(im, roughen(box_mask((130, 1726, 950, 1770), 21), 1.6, 2.0), (16, 16, 30), (30, 30, 50), 4.0, 0.08, shadow=False)


def fill(im):
    solid(im, roughen(box_mask((134, 1730, 946, 1766), 17), 2.2, 2.0), (150, 224, 255), (52, 86, 220), 6.0, 0.16, shadow=False)
    d = ImageDraw.Draw(im)
    for _ in range(86):
        x, y, r = random.uniform(142, 938), random.uniform(1735, 1760), random.uniform(0.8, 2.4)
        d.ellipse([x - r, y - r, x + r, y + r], fill=(222, 246, 255))


def ends(im):
    for x in (122, 958):
        pebble(im, x, 1748, 30, (160, 100, 230))


def main(scene, folder):
    """Writes the game's layers: background.png, caption.png, bar_frame.png, bar_fill.png, bar_ends.png."""
    os.makedirs(folder, exist_ok=True)
    grade(Image.open(scene).convert("RGB")).save(os.path.join(folder, "background.png"))
    for name, draw, area in (("caption", caption, (60, 1560, 1020, 1704)), ("bar_frame", trough, (60, 1690, 1020, 1810)),
                             ("bar_fill", fill, (134, 1728, 946, 1768)), ("bar_ends", ends, (60, 1690, 1020, 1810))):
        image, box = layer(draw)
        image.crop(area).save(os.path.join(folder, name + ".png"))
        print(name, "painted", box, "kept", area)


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
