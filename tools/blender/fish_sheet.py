"""Compose mockup_sheet_v2.png (system python + Pillow): python tools/blender/fish_sheet.py <out dir>
rows: iso 96 px, iso 192 px, turntable 0/120/240 deg (96 px each)."""
import os, sys
from PIL import Image, ImageDraw
out = sys.argv[1]
names = ["mackerel", "halibut", "eel", "tuna", "koi_golden", "sailfish"]
CW = 304
sheet = Image.new("RGBA", (len(names) * CW + 8, 20 + 96 + 200 + 104 + 12), (150, 160, 170, 255))
d = ImageDraw.Draw(sheet)
P = lambda n: Image.open(os.path.join(out, "parts", n + ".png"))
for k, nm in enumerate(names):
    x = 8 + k * CW
    d.text((x + 4, 4), nm, fill=(20, 20, 20, 255))
    sheet.alpha_composite(P(nm + "_96"), (x + 100, 20))
    sheet.alpha_composite(P(nm + "_192"), (x + 56, 120))
    for t in range(3):
        sheet.alpha_composite(P("%s_t%d" % (nm, t)), (x + t * 98, 324))
sheet.save(os.path.join(out, "mockup_sheet_v2.png"))
