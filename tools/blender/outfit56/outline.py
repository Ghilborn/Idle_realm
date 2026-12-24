"""Measured outline: the model's front and back laid over the owner's full-figure picture, and both half widths by height.

  python tools/blender/outfit56/outline.py "<FOLDER>" <reference picture> <picture of the model> --front=674 --back=2015 --floor=1446 --ppm=720 [--limit=0.015] [--dark=34: how bright a point of the picture must be to count, lower for dark cloth on black]      (system Python: needs Pillow)

front, back: pixel column of the middle of each figure in the owner's picture; floor: pixel row under the feet; ppm: its pixels per metre = (floor row - row of the top of the bare head) / body height
(male 1.90; or fit it on the floor and the crotch when a helmet hides the head). Leave out --back when the owner's picture has no back view.
The model's picture comes from shots.py with: --cols=2 --px=1512x1512 rest:0:0:0.98:2.0 rest:0:180:0.98:2.0
Writes <FOLDER>/preview/outline.png (grey: both, red: only the owner's, blue: only the model's) and prints the table, * where a half width is off by more than the limit. Between 1.36 and 1.66 m the
arms and shoulders hide the outline, and the table gives only the outer width, not the gap between the legs: look at the picture for both. Both pictures need a plain background; buckles, cloth tears and drooping arms count as outline, so judge each * by eye."""
import os, sys
from PIL import Image, ImageChops, ImageFilter

MW, MID = 2.0, 0.98        # metres across one view of the model's picture, height of its middle
o = dict(x[2:].split("=", 1) for x in sys.argv[1:] if x.startswith("--")); folder, ref, mod = [x for x in sys.argv[1:] if not x.startswith("--")]
K, floor, limit = float(o["ppm"]), float(o["floor"]), float(o.get("limit", 0.015)); hw = int(0.945 * K); H = int(floor + 0.09 * K)
load = lambda p: Image.open(p if os.path.exists(p) else os.path.join(folder, p)).convert("RGB"); r, m = load(ref), load(mod); side = m.height


def mask(i, t):
    w, h = i.size; b = Image.new("RGB", (2, 2))
    for x in (0, 1):
        for y in (0, 1):
            q = (x * (w - 40), y * (h - 40) + (1 - 2 * y) * 60); b.putpixel((x, y), i.crop((*q, q[0] + 40, q[1] + 40)).resize((1, 1), Image.BOX).getpixel((0, 0)))
    return ImageChops.difference(i, b.resize((w, h), Image.BILINEAR)).convert("L").point(lambda v: 255 if v > t else 0).filter(ImageFilter.MedianFilter(5))


def half(M, z):
    y = int(floor - z * K); lim = int((0.153 if z > 1.6 else 0.30) * K); q = M.crop((hw - lim, y - 1, hw + lim, y + 2)).getbbox(); return (q[2] - q[0]) / 2 / K if q else 0.0


views = [k for k in ("front", "back") if k in o]; out = Image.new("RGB", (2 * hw * len(views), H)); M = []
for n, k in enumerate(views):
    cx = int(float(o[k])); a = Image.new("RGB", (2 * hw, H), r.getpixel((20, 20))); x0, x1 = max(0, cx - hw), min(r.width, cx + hw)
    if "back" in views:                                            # not into the neighbour's hand
        mid = (int(float(o["front"])) + int(float(o["back"]))) // 2; x0, x1 = (x0, min(x1, mid - 2)) if cx < mid else (max(x0, mid + 2), x1)
    a.paste(r.crop((x0, 0, x1, min(H, r.height))), (x0 - cx + hw, 0)); s = int(MW * K); i = ("front", "back").index(k); b = m.crop((side * i, 0, side * (i + 1), side)).resize((s, s), Image.LANCZOS)
    c = Image.new("RGB", (2 * hw, H), b.getpixel((3, 3))); c.paste(b, (hw - s // 2, int(floor - MID * K - s / 2))); A, B = mask(a, int(o.get("dark", 34))), mask(c, 30); M += [A, B]
    g = Image.blend(Image.blend(a, c, 0.5), Image.new("RGB", a.size, (128, 128, 128)), 0.35); out.paste(Image.composite(Image.merge("RGB", (ImageChops.subtract(A, B), Image.new("L", A.size), ImageChops.subtract(B, A))), g, ImageChops.difference(A, B)), (2 * hw * n, 0))
out.save(os.path.join(folder, "preview", "outline.png")); print("half widths in metres\n   z  " + "".join(f"   {k}: owner  model   off " for k in views)); bad = tot = 0
for z in [1.93 - 0.03 * i for i in range(9)] + [1.32 - 0.04 * i for i in range(33)]:
    t = f"{z:5.2f} "
    for n in range(len(views)):
        p, q = half(M[2 * n], z), half(M[2 * n + 1], z); off = q - p; bad += abs(off) > limit; tot += 1; t += f"          {p:.3f}  {q:.3f} {off:+.3f}{'*' if abs(off) > limit else ' '}"
    print(t)
print(f"OUTLINE {tot - bad} of {tot} heights within {limit * 100:.1f} cm; look at preview/outline.png")
