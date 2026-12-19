"""Contact sheet of the refit stills (plain python):  python refit_sheet.py <stills dir> <out.png> <outfit> [<outfit> ...]
One row per outfit: rest front, stance SE, rest cuff, stance cuffS (from outfit_check.py ... old)."""
import sys
from PIL import Image, ImageDraw
d, out, outfits = sys.argv[1], sys.argv[2], sys.argv[3:]
KEYS = ['rest_front', 'stance_se', 'rest_cuff', 'rest_cuffT', 'stance_cuffS']
H = 300
rows = []
for o in outfits:
    ims = []
    for k in KEYS:
        try: im = Image.open(f'{d}/old_female_{o}_{k}.png').convert('RGB')
        except OSError: im = Image.new('RGB', (250, 300), (80, 0, 0))
        ims.append(im.resize((im.width * H // im.height, H)))
    r = Image.new('RGB', (sum(i.width for i in ims), H)); x = 0
    for i in ims: r.paste(i, (x, 0)); x += i.width
    ImageDraw.Draw(r).text((4, 4), o, fill=(255, 255, 255)); rows.append(r)
S = Image.new('RGB', (max(r.width for r in rows), H * len(rows)))
for n, r in enumerate(rows): S.paste(r, (0, n * H))
S.save(out)
