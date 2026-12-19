"""One review sheet per outfit from piece_shots.py: a row per piece, [front whole body | front near | back near |
back whole body], labelled.  python tools/blender/char_pipeline/piece_sheets.py [sex_outfit ...]"""
import os, sys, glob
from PIL import Image, ImageDraw, ImageFont

D = "A:/IdleRealm/build/outfit_review/pieces"
W, H, LB = 300, 450, 34
try:
    FONT = ImageFont.truetype("arial.ttf", 22); SMALL = ImageFont.truetype("arial.ttf", 16)
except OSError:
    FONT = SMALL = ImageFont.load_default()

names = sys.argv[1:] or sorted(os.path.basename(p) for p in glob.glob(D + "/*_*") if os.path.isdir(p))
for n in names:
    pieces = sorted({os.path.basename(f).rsplit("_", 2)[0] for f in glob.glob(f"{D}/{n}/*_full.png")})
    if not pieces:
        continue
    sheet = Image.new("RGB", (W * 4, 50 + len(pieces) * (H + LB)), (32, 34, 38))
    d = ImageDraw.Draw(sheet)
    d.text((10, 12), n.replace("_", " ") + "  -  each piece alone on the body (bind pose)", fill=(235, 235, 235), font=FONT)
    for i, p in enumerate(pieces):
        y = 50 + i * (H + LB)
        d.text((10, y + 6), p, fill=(255, 214, 90), font=FONT)
        for j, (v, f) in enumerate((("front", "full"), ("front", "near"), ("back", "near"), ("back", "full"))):
            im = Image.open(f"{D}/{n}/{p}_{v}_{f}.png").convert("RGB").resize((W, H), Image.LANCZOS)
            sheet.paste(im, (j * W, y + LB))
            d.text((j * W + 8, y + LB + 6), f"{v}{'' if f == 'near' else ' (whole)'}", fill=(255, 255, 255), font=SMALL)
    sheet.save(f"{D}/{n}.png")
    print("SHEET", n, len(pieces), sheet.size)
