"""review_sheet: one picture per outfit for the owner's review (plain Python + Pillow, no Blender).

python tools/blender/char_pipeline/review_sheet.py <sex> <outfit> [<outfit> ...] [--suffix=_hair_<style>|_only_<slot>]
(one piece alone on the body: anim_test.py ... --show=<slot>, then --suffix=_only_<slot>)

Reads  working/preview/anim_<outfit>_REST.png (4 views stacked: front, left, back, iso)
       working/preview/anim_<outfit>_<clip>.png for the four test clips (rows = views, columns = frames)
Writes art_src/characters/review/<sex>_<outfit>.png : rest views on top, then each clip with its name
"""
import sys, os
from PIL import Image, ImageDraw

CLIPS = ["Walking", "Run_03", "Roll_Dodge", "Right_Hand_Sword_Slash"]
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
args = [x for x in sys.argv[1:] if not x.startswith("--")]
suffix = next((x.split("=", 1)[1] for x in sys.argv[1:] if x.startswith("--suffix=")), "")   # e.g. _hair_short
sex = args[0]
W = 1600
out_dir = os.path.join(ROOT, "art_src", "characters", "review")
os.makedirs(out_dir, exist_ok=True)
for outfit in args[1:]:
    pv = os.path.join(ROOT, "art_src", "characters", sex, "working", "preview")
    blocks = []
    rest = os.path.join(pv, f"anim_{outfit}_REST{suffix}.png")
    if os.path.exists(rest):
        im = Image.open(rest).convert("RGB")
        w, h = im.size[0], im.size[1] // 4
        row = Image.new("RGB", (w * 4, h))
        for i in range(4):
            row.paste(im.crop((0, i * h, w, (i + 1) * h)), (i * w, 0))
        blocks.append(("rest pose: front, left, back, iso", row))
    for c in CLIPS:
        p = os.path.join(pv, f"anim_{outfit}_{c}{suffix}.png")
        if os.path.exists(p):
            blocks.append((c.replace("_", " "), Image.open(p).convert("RGB")))
    if not blocks:
        print("no pictures for", outfit); continue
    scaled = []
    for label, im in blocks:
        k = W / im.size[0]
        scaled.append((label, im.resize((W, int(im.size[1] * k)), Image.LANCZOS)))
    H = sum(im.size[1] + 34 for _, im in scaled) + 40
    sheet = Image.new("RGB", (W, H), (40, 44, 52))
    d = ImageDraw.Draw(sheet)
    d.text((12, 10), f"{sex} - {outfit}  (fitted, not voxelised: for review)", fill=(240, 240, 240))
    y = 40
    for label, im in scaled:
        d.text((12, y + 8), label, fill=(230, 210, 150)); y += 34
        sheet.paste(im, (0, y)); y += im.size[1]
    path = os.path.join(out_dir, f"{sex}_{outfit}{suffix}.png")
    sheet.save(path, optimize=True)
    print("REVIEW", path, sheet.size)
