"""Side-by-side: reference view (same scale/framing) | model render. usage: cmp.py tag view [view...]"""
import sys, os
from PIL import Image
R = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
G = os.path.join(R, "build", "mockups", "mariner_grid")
tag = sys.argv[1]; views = sys.argv[2:]
ref = Image.open(os.path.join(G, "ref.ppm")).convert("RGB")
CEN = dict(front=207, side=480, back=725)
out = []
for v in views:
    mod = Image.open(os.path.join(G, f"r_{tag}_{v}.png")).convert("RGB")
    c = Image.new("RGB", (700, 900), (30, 32, 42))
    cx = CEN[v]; dy = 723 - 710
    c.paste(ref.crop((cx - 350, 0, cx + 350, 900 - dy)), (0, dy))
    both = Image.new("RGB", (1400, 900)); both.paste(c, (0, 0)); both.paste(mod, (700, 0)); out.append(both)
W = Image.new("RGB", (1400, 900 * len(out)))
for i, o in enumerate(out): W.paste(o, (0, 900 * i))
W.save(os.path.join(G, f"cmp_{tag}_{'_'.join(views)}.png"))
