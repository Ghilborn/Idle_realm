"""compose_hold.py <sex>: hold_items.py tiles -> items/working/preview/hold_<sex>_<item>.png (system Python, Pillow)."""
import sys, json
from PIL import Image, ImageDraw, ImageFont
sex = sys.argv[1]; ROOT = "A:/IdleRealm/art_src/characters/items/working/preview"
man = json.load(open(f"{ROOT}/_hold_tmp/manifest_{sex}.json"))
f = ImageFont.truetype("arial.ttf", 18)
for name, rows in man.items():
    ims = [[Image.open(p).convert("RGB") for p in r] for _, r in rows]
    W = max(sum(i.size[0] for i in r) for r in ims) + 150; H = sum(max(i.size[1] for i in r) for r in ims)
    sh = Image.new("RGB", (W, H), (40, 44, 52)); d = ImageDraw.Draw(sh); y = 0
    for (lab, _), r in zip(rows, ims):
        d.text((6, y + 6), lab, fill=(255, 220, 120), font=f); x = 150
        for im in r: sh.paste(im, (x, y)); x += im.size[0]
        y += max(i.size[1] for i in r)
    sh.save(f"{ROOT}/hold_{sex}_{name}.png"); print("SHEET", name)
