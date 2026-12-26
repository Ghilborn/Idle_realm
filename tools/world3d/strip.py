#!/usr/bin/env python3
"""Pictures side by side with labels, 1080 x 1920 for the phone:
  ~/w3cloud/venv/bin/python tools/world3d/strip.py OUT.jpg "Label=picture.png[@x0,y0,x1,y1]" ... [--cols=1] [--size=1080x1920] [--title="..."]
@: only this part of the picture, in shares of its width and height (0 to 1). Each cell is filled: the middle is kept, the rest is cut off."""
import sys
from PIL import Image, ImageDraw, ImageFont, ImageOps
opt = dict(a[2:].split('=', 1) for a in sys.argv[1:] if a.startswith('--'))
out, *cells = [a for a in sys.argv[1:] if not a.startswith('--')]
W, H = map(int, opt.get('size', '1080x1920').split('x'))
cols, top, gap = int(opt.get('cols', 1)), 70 if 'title' in opt else 0, 6
rows = -(-len(cells) // cols)
font = lambda s: ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', s)
sheet = Image.new('RGB', (W, H), (18, 18, 20))
draw = ImageDraw.Draw(sheet)
if top:
    draw.text((20, 14), opt['title'], font=font(36), fill='white')
w, h = (W - gap * (cols - 1)) // cols, (H - top - gap * (rows - 1)) // rows
for n, cell in enumerate(cells):
    label, path = cell.split('=', 1)
    path, _, part = path.partition('@')
    im = Image.open(path).convert('RGB')
    if part:
        im = im.crop([round(float(v) * im.size[i % 2]) for i, v in enumerate(part.split(','))])
    x, y = n % cols * (w + gap), top + n // cols * (h + gap)
    sheet.paste(ImageOps.fit(im, (w, h), Image.LANCZOS), (x, y))
    if label:
        box = draw.textbbox((x + 18, y + 14), label, font=font(30))
        draw.rectangle((box[0] - 10, box[1] - 8, box[2] + 10, box[3] + 8), fill=(0, 0, 0))
        draw.text((x + 18, y + 14), label, font=font(30), fill='white')
sheet.save(out, quality=92)
print('STRIP', out, sheet.size)
