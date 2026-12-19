"""One review sheet per held item and body: rest close-up, combat stance and mid-stride, each front | side | back.

python tools/blender/char_pipeline/weapon_views_compose.py   ->  review/weapons/<sex>_<item>.png
"""
import glob, os, re
from PIL import Image, ImageDraw

D = "A:/IdleRealm/art_src/characters/review/weapons"
keys = sorted({re.match(r"(.+?)_(rest|Combat_Stance|Walking)_", os.path.basename(f)).group(1) for f in glob.glob(f"{D}/raw/*_front.png")})
for k in keys:
    rows = []
    for pose, label in (("rest", "rest close-up"), ("Combat_Stance", "combat stance"), ("Walking", "walking, mid-stride")):
        ims = [Image.open(f"{D}/raw/{k}_{pose}_{v}.png").convert("RGB") for v in ("front", "side", "back")]
        rows.append((label, ims))
    W = sum(im.width for im in rows[1][1]) + 20
    H = sum(max(im.height for im in r[1]) + 24 for r in rows) + 34
    out = Image.new("RGB", (W, H), (30, 34, 42)); d = ImageDraw.Draw(out)
    d.text((8, 8), k.replace("_", " ", 1), fill=(255, 255, 255))
    y = 34
    for label, ims in rows:
        x = 0
        for v, im in zip(("front", "side", "back"), ims):
            d.text((x + 6, y + 4), f"{label} - {v}", fill=(235, 225, 160)); out.paste(im, (x, y + 22)); x += im.width + 10
        y += max(im.height for im in ims) + 24
    out.save(f"{D}/{k}.png"); print("SHEET", k)
