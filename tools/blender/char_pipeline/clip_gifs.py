"""GIFs: the approved preview (left) beside the BAKED clip (female row, male row; front, side), from clip_check.py's
frames. Same playback length on both sides.   python tools/blender/char_pipeline/clip_gifs.py [key ...]"""
import sys, glob
from PIL import Image, ImageDraw, ImageSequence

ROOT = "A:/IdleRealm"; A = ROOT + "/build/anim_new"; FR = A + "/check/fr"; OUT = A + "/check"
W = A + "/weapons/out/"
PREVIEW = {"swing": W + "pickaxe_torch.gif", "swing_axe": W + "wood_axe.gif", "chop_2h": W + "pickaxe_no_torch.gif",
           "heavy_2h": W + "magic_staff.gif", "bardiche": W + "bardiche.gif", "quarterstaff": W + "quarterstaff.gif",
           "bow": A + "/bow_left/bow.gif", "hammer": W + "smith_hammer.gif", "focus": W + "spell_focus.gif", "book": W + "spell_focus.gif"}
for key in (sys.argv[1:] or list(PREVIEW)):
    n = len(glob.glob(f"{FR}/{key}_female_front_*.png"))
    if not n:
        print("no frames", key); continue
    prev, durs = [], []
    for f in ImageSequence.Iterator(Image.open(PREVIEW[key])):
        durs.append(f.info.get("duration", 40)); prev.append(f.convert("RGB"))
    total = sum(min(d_, 100) for d_ in durs)
    pw = round(prev[0].width * 600 / prev[0].height)
    frames = []
    for i in range(n):
        t = total * i / n
        p = prev[i * len(prev) // n]          # by frame: a preview's end hold is not motion
        im = Image.new("RGB", (pw + 8 + 540, 600), (255, 255, 255))
        im.paste(p.resize((pw, 600)), (0, 0))
        for r, s in enumerate(("female", "male")):
            for c, v in enumerate(("front", "side")):
                fp = f"{FR}/{key}_{s}_{v}_{i:03d}.png"
                im.paste(Image.open(fp).convert("RGB"), (pw + 8 + c * 270, r * 300))
        d = ImageDraw.Draw(im); d.text((6, 588), "approved preview", fill=(255, 255, 0)); d.text((pw + 14, 588), f"BAKED {key} {i + 1}/{n}", fill=(255, 255, 0))
        frames.append(im)
    strip = Image.new("RGB", (frames[0].width, 600 * 4))
    for k in range(4):
        strip.paste(frames[k * n // 4], (0, 600 * k))
    pal = strip.quantize(colors=192)
    q = [x.quantize(palette=pal, dither=Image.Dither.NONE) for x in frames]
    q[0].save(f"{OUT}/{key}.gif", save_all=True, append_images=q[1:], duration=max(20, round(total / n / 10) * 10), loop=0, optimize=True)
    print("GIF", key, n, total)
