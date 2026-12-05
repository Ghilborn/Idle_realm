"""The loading screen's words and bar, over the rendered scene (a mock-up of the finished screen).
python tools/blender/loading_screen_ui.py <scene.png> <out.png>"""
import os
import sys

from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont

W, H = 1080, 2185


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


TELEPORT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "assets", "ui", "teleport")


def bar(im, share):
    """The teleport screen's own bar, as the game lays it out (LoadingScreen.BAR_AT, FILL_AT)."""
    def piece(name):
        return Image.open(os.path.join(TELEPORT, name + ".png")).convert("RGBA")
    frame, fill, ends = piece("bar_frame"), piece("bar_fill"), piece("bar_ends")
    im.paste(frame, (60, 1990), frame)
    part = fill.crop((0, 0, max(1, int(fill.width * share)), fill.height))
    im.paste(part, (134, 2028), part)
    im.paste(ends, (60, 1990), ends)


def softened(scene):
    """The render at the screen art's size."""
    return Image.open(scene).convert("RGB").resize((W, H), Image.LANCZOS)


def layer(draw):
    """What `draw` paints, as a transparent picture: painted on black and on white, the difference is the alpha."""
    shots = []
    for ground in ((0, 0, 0), (255, 255, 255)):
        im = Image.new("RGB", (W, H), ground)
        draw(im)
        shots.append(im)
    alpha = ImageChops.invert(ImageChops.subtract(shots[1], shots[0]).convert("L"))
    out = Image.new("RGBA", (W, H))
    box = alpha.point(lambda v: 255 if v > 2 else 0).getbbox()
    px, a, black = out.load(), alpha.load(), shots[0].load()
    for y in range(box[1], box[3]):
        for x in range(box[0], box[2]):
            k = a[x, y]
            if k > 2:
                px[x, y] = tuple(min(255, c * 255 // k) for c in black[x, y]) + (k,)
    return out


def heading(im):
    words(im, "LOADING... PLEASE WAIT", 66, 72, (205, 232, 255), glow=(60, 130, 220), blocky=4)
    words(im, "GENERAL ADVENTURE TIPS", 184, 36, (176, 158, 132), blocky=3)


def status(im):
    blocky(im, "PREPARING GAME DATA", 2128, 4, (184, 160, 134))


def pieces(scene, folder):
    """The game's layers: background, heading, bar (empty and full), status and the digits of the percentage."""
    os.makedirs(folder, exist_ok=True)
    softened(scene).save(os.path.join(folder, "background.png"))
    layer(heading).crop((0, 0, W, 260)).save(os.path.join(folder, "heading.png"))
    layer(status).crop((0, 2100, W, H)).save(os.path.join(folder, "status.png"))
    digits = Image.new("RGBA", (11 * 90, 100))
    for i, ch in enumerate("0123456789%"):
        one = layer(lambda im, ch=ch: blocky(im, ch, 40, 9, (176, 214, 255), glow=(50, 110, 200)))
        digits.paste(one.crop((W // 2 - 45, 20, W // 2 + 45, 120)), (i * 90, 0))
    digits.save(os.path.join(folder, "digits.png"))
    print("pieces in", folder)


def main(scene, out):
    im = softened(scene)
    fade = Image.new("L", (1, H), 0)
    for y in range(H):
        fade.putpixel((0, y), int(255 * max(max(0.0, 1 - y / 330.0), max(0.0, (y - 1850) / 240.0) * 0.9)))
    im.paste((0, 0, 0), (0, 0), fade.resize((W, H)))
    heading(im)
    words(im, "Tip: Bank your gold in town. Death takes all you carry.", 238, 32, (222, 218, 210))
    blocky(im, "58%", 1936, 9, (176, 214, 255), glow=(50, 110, 200))
    bar(im, 0.58)
    status(im)
    im.save(out)
    print("saved", out)


main(sys.argv[1], sys.argv[2])
if len(sys.argv) > 3:
    pieces(sys.argv[1], sys.argv[3])
