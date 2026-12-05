"""The loading screen's words and bar, over the rendered scene (a mock-up of the finished screen).
python tools/blender/loading_screen_ui.py <scene.png> <out.png>"""
import sys

from PIL import Image, ImageDraw, ImageFilter, ImageFont

W, H = 1080, 1920


def font(size, bold=True):
    return ImageFont.truetype("C:/Windows/Fonts/%s" % ("segoeuib.ttf" if bold else "seguisb.ttf"), size)


def words(im, text, y, size, colour, glow=None, blocky=0):
    f = font(size // blocky if blocky else size)
    box = f.getbbox(text)
    t = Image.new("L", (box[2] + 8, box[3] + 8), 0)
    ImageDraw.Draw(t).text((4, 4), text, font=f, fill=255)
    if blocky:  # drawn small and blown up without smoothing: voxel letters
        t = t.point(lambda v: 255 if v > 100 else 0).resize((t.width * blocky, t.height * blocky), Image.NEAREST)
    x = (W - t.width) // 2
    shade = Image.new("L", (W, H), 0)
    shade.paste(t, (x, y + 5))
    im.paste((0, 0, 0), (0, 0), shade.filter(ImageFilter.GaussianBlur(4)))
    full = Image.new("L", (W, H), 0)
    full.paste(t, (x, y))
    if glow:
        im.paste(glow, (0, 0), full.filter(ImageFilter.GaussianBlur(11)).point(lambda v: v * 3 // 4))
    im.paste(colour, (0, 0), full)


GLYPHS = {  # our own blocky letters, 5 x 7
    "0": "01110100011001110101110011000101110", "1": "00100011000010000100001000010001110", "2": "01110100010000100110010001000011111",
    "3": "11110000010000101110000010000111110", "4": "00010001100101010010111110001000010", "5": "11111100001111000001000011000101110",
    "6": "00110010001000011110100011000101110", "7": "11111000010001000100010000100001000", "8": "01110100011000101110100011000101110",
    "9": "01110100011000101111000010001001100", "%": "11001110100001000100010000101110011", " ": "0" * 35,
    "A": "01110100011000111111100011000110001", "D": "11110100011000110001100011000111110", "E": "11111100001000011110100001000011111",
    "G": "01110100011000010111100011000101111", "I": "01110001000010000100001000010001110", "M": "10001110111010110101100011000110001",
    "N": "10001110011010110011100011000110001", "P": "11110100011000111110100001000010000", "R": "11110100011000111110101001001010001",
    "T": "11111001000010000100001000010000100",
}


def blocky(im, text, y, px, colour, glow=None):
    wide = len(text) * 6 * px - px
    x0 = (W - wide) // 2
    mask = Image.new("L", (W, H), 0)
    d = ImageDraw.Draw(mask)
    for n, ch in enumerate(text):
        for i, bit in enumerate(GLYPHS[ch]):
            if bit == "1":
                x, yy = x0 + n * 6 * px + (i % 5) * px, y + (i // 5) * px
                d.rectangle((x, yy, x + px - 1, yy + px - 1), fill=255)
    shade = Image.new("L", (W, H), 0)
    shade.paste(mask, (px // 2, px))
    im.paste((8, 8, 14), (0, 0), shade)
    if glow:
        im.paste(glow, (0, 0), mask.filter(ImageFilter.GaussianBlur(12)).point(lambda v: v * 3 // 4))
    im.paste(colour, (0, 0), mask)
    lit = mask.point(lambda v: v)  # a lighter top edge on every block
    lit.paste(0, (0, 0), Image.frombytes("L", mask.size, mask.tobytes()).transform(mask.size, Image.AFFINE, (1, 0, 0, 0, 1, -px // 3)))
    im.paste(tuple(min(255, c + 45) for c in colour), (0, 0), lit)


def bar(im, share):
    """An iron-bound wooden trough of embers, drawn on a 6 px grid so it reads as voxels."""
    g = 6
    w, h = 150, 20
    art = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(art)
    d.polygon([(0, 10), (5, 3), (145, 3), (149, 10), (145, 17), (5, 17)], fill=(46, 28, 18), outline=(16, 12, 12))
    d.rectangle((7, 5, 142, 15), fill=(70, 38, 22), outline=(24, 14, 10))
    end = 8 + int(133 * share)
    for x in range(8, end + 1):
        for y in range(6, 15):
            k = max(0.0, 1.0 - abs(y - 10) / 4.5)
            n = ((x * 37 + y * 19) % 17) / 17.0
            flare = 1.0 if (y == 10 + ((x // 3) % 3) - 1) else 0.0
            d.point((x, y), fill=(int(150 + 105 * k), int(48 + 108 * k + 36 * n * k + 60 * flare), int(14 + 30 * k * n + 70 * flare)))
    for x in range(7, 143):
        d.point((x, 4), fill=(126, 84, 48))
        d.point((x, 16), fill=(72, 46, 28))
    for x in (8, 142, end):
        for y0, y1 in ((0, 5), (15, 19)):
            d.rectangle((x - 3, y0, x + 3, y1), fill=(104, 100, 104), outline=(30, 28, 32))
            d.line((x - 2, y0 + 1, x + 2, y0 + 1), fill=(168, 164, 166))
            d.point((x, (y0 + y1) // 2 + 1), fill=(48, 44, 48))
    art = art.resize((w * g, h * g), Image.NEAREST)
    glow = Image.new("L", (W, H), 0)
    ImageDraw.Draw(glow).rectangle((90 + 8 * g, 1748 + 7 * g, 90 + end * g, 1748 + 14 * g), fill=170)
    im.paste((255, 130, 30), (0, 0), glow.filter(ImageFilter.GaussianBlur(24)).point(lambda v: v // 2))
    im.paste(art, ((W - w * g) // 2, 1748), art)


def main(scene, out):
    im = Image.open(scene).convert("RGB").resize((W, H))
    fade = Image.new("L", (1, H), 0)
    for y in range(H):
        fade.putpixel((0, y), int(255 * max(max(0.0, 1 - y / 330.0), max(0.0, (y - 1620) / 220.0) * 0.9)))
    im.paste((0, 0, 0), (0, 0), fade.resize((W, H)))
    words(im, "LOADING... PLEASE WAIT", 62, 72, (205, 232, 255), glow=(60, 130, 220))
    words(im, "GENERAL ADVENTURE TIPS", 170, 40, (176, 158, 132))
    words(im, "Tip: Bank your gold in town. Death takes all you carry.", 238, 36, (222, 218, 210))
    blocky(im, "58%", 1658, 11, (176, 214, 255), glow=(50, 110, 200))
    bar(im, 0.58)
    blocky(im, "PREPARING GAME DATA", 1876, 5, (184, 160, 134))
    im.save(out)
    print("saved", out)


main(sys.argv[1], sys.argv[2])
