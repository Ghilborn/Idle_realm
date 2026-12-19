"""Slot sheets from render_slots.py tiles: python sheet_slots.py <sex> [slot ..]  -> build/outfit_review/vox_slots/<sex>_<slot>_front_sheet.png"""
import os, sys, glob
from PIL import Image, ImageDraw, ImageFont
D = "A:/IdleRealm/build/outfit_review/vox_slots"; COLS = 5; LB = 40
F = ImageFont.truetype("arial.ttf", 26); BIG = ImageFont.truetype("arialbd.ttf", 80); BH = 110
BAN = {"female": (150, 40, 110), "male": (30, 80, 160)}
sex = sys.argv[1]; slots = sys.argv[2:] or ["head", "chest", "hands", "legs", "feet", "waist"]
for s in slots:
    fs = sorted(glob.glob(f"{D}/tiles/{sex}_{s}_*.png"))
    fs = [f for f in fs]
    if not fs: continue
    names = [os.path.basename(f)[len(f"{sex}_{s}_"):-4] for f in fs]
    names = [n for n in names if n != "_bare"]; fs = [f for f in fs if not f.endswith("__bare.png")]
    ref = f"{D}/tiles/{sex}_{s}__bare.png"
    tiles = ([("bare body", ref)] if os.path.exists(ref) else []) + list(zip(names, fs))
    im0 = Image.open(tiles[0][1]); w, h = im0.size
    COLS = max(1, min(5, 4096 // w)); rows = (len(tiles) + COLS - 1) // COLS
    sh = Image.new("RGB", (w * COLS, BH + rows * (h + LB)), (30, 32, 36)); d = ImageDraw.Draw(sh)
    d.rectangle([0, 0, sh.width, BH], fill=BAN[sex]); d.text((30, BH // 2), f"{sex.upper()} - {s.upper()}", fill=(255, 255, 255), font=BIG, anchor="lm")
    for i, (n, f) in enumerate(tiles):
        x, y = i % COLS * w, BH + i // COLS * (h + LB)
        sh.paste(Image.open(f).convert("RGB"), (x, y))
        d.text((x + w // 2, y + h + 4), sex[0].upper() + " " + n, fill=(255, 220, 120), font=F, anchor="mt")
    sh.save(f"{D}/{sex}_{s}_front_sheet.png"); print(s, len(tiles), sh.size)
