"""Draw the voxel grid (1/168 u voxels) over the 3-view reference (system python + PIL).
Feet row 710 = z 0.  1 voxel = 580/302.4 = 1.918 ref px.  Lines every 10 voxels, bright + labelled every 50.
Centre columns: front 207, side 480, back 725 (model x=0 / y=0)."""
from PIL import Image, ImageDraw
import os, sys
R = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
G = os.path.join(R, "build", "mockups", "mariner_grid")
PXV = 580.0 / 302.4
FEET = 710
CENTRES = (207, 480, 725)


def draw(src, dst, box=None, scale=1):
    im = Image.open(src).convert("RGB")
    d = ImageDraw.Draw(im, "RGBA")
    for cx in CENTRES:
        for k in range(-30, 31):
            x = cx + k * 10 * PXV
            major = k % 5 == 0
            d.line([(x, 100), (x, 720)], fill=(255, 220, 0, 150) if k == 0 else ((0, 255, 255, 110) if major else (255, 255, 255, 40)))
    for z in range(0, 320, 10):
        y = FEET - z * PXV
        major = z % 50 == 0
        d.line([(0, y), (896, y)], fill=(0, 255, 255, 110) if major else (255, 255, 255, 40))
        if major:
            d.text((2, y - 10), f"z{z}", fill=(0, 255, 255, 255))
    if box:
        im = im.crop(box)
    if scale != 1:
        im = im.resize((int(im.width * scale), int(im.height * scale)), Image.NEAREST)
    im.save(dst)


if __name__ == "__main__":
    draw(os.path.join(G, "ref.ppm"), os.path.join(G, "ref_grid.png"), box=(0, 100, 896, 730))
