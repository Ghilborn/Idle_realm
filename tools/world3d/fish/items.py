"""The pictures of the caught fish out of the large ones of look.py --icon=1 --size=512: 256 x 256 for the banner over the hero, 96 x 96 for the bag.
  items.py LOOK_DIR      -> assets/world3d/fish/items/<id>.png, <id>_small.png"""
import sys; sys.dont_write_bytecode = True
import glob, os
import numpy as np
from PIL import Image, ImageFilter
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..', 'assets', 'world3d', 'fish', 'items')
os.makedirs(OUT, exist_ok=True)
for p in sorted(glob.glob(os.path.join(sys.argv[1], '*.png'))):
    im = Image.open(p).convert('RGBA')
    im = im.crop(im.getbbox())
    for size, name, edge in ((256, '', .94), (96, '_small', .96)):
        k = size * edge / max(im.size)
        x = im.resize((max(1, round(im.width * k)), max(1, round(im.height * k))), Image.LANCZOS)
        s = Image.new('RGBA', (size, size), (0, 0, 0, 0))
        s.paste(x, ((size - x.width) // 2, (size - x.height) // 2))
        # a thin dark rim, so that it stands out on any ground
        a = s.split()[3]
        rim = Image.new('RGBA', (size, size), (14, 22, 26, 0))
        rim.putalpha(a.filter(ImageFilter.MaxFilter(3)).filter(ImageFilter.GaussianBlur(.6)).point(lambda v: int(v * .75)))
        Image.alpha_composite(rim, s).save(os.path.join(OUT, os.path.basename(p)[:-4] + name + '.png'), optimize=True)
