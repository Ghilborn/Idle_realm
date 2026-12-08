"""Draw a 0.05 u grid (labels every 0.1) on 800x1000 ortho renders from glb_grid.py. python grid_overlay.py <png> <horizontal axis label> [flip]"""
import sys
from PIL import Image, ImageDraw
p, hl = sys.argv[1], sys.argv[2]; flip = len(sys.argv) > 3
im = Image.open(p).convert("RGB"); d = ImageDraw.Draw(im); S = 800.0
for i in range(-12, 13):
    v = i * 0.05; x = 400 + v * S; y = 500 - v * S
    col = (255, 220, 0) if i % 2 == 0 else (90, 90, 110)
    d.line([(x, 0), (x, 999)], fill=col, width=1); d.line([(0, y), (799, y)], fill=col, width=1)
    if i % 2 == 0:
        d.text((x + 2, 2), f"{(-v if flip else v):+.1f}", fill=(200, 0, 0)); d.text((2, y + 2), f"z{v:+.1f}", fill=(200, 0, 0))
d.text((300, 985), f"horizontal = {hl}", fill=(0, 0, 0))
im.save(p.replace(".png", "_g.png"))
