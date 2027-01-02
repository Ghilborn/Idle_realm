"""The sheet for the owner: the five new fish of a water beside their old pictures, and under them a piece of the game at normal zoom.
  compare.py <kind> LOOK_DIR OUT.jpg [GAME.png x y]      LOOK_DIR: pictures of look.py --icon=1 --size=..., x y: the upper left corner of the piece"""
import sys; sys.dont_write_bytecode = True
import json, os
from PIL import Image, ImageDraw, ImageFont
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, '..', '..', '..')
kind, look, out = sys.argv[1:4]
fish = json.load(open(os.path.join(ROOT, 'data', 'fishing.json')))['kinds'][kind]['fish']
font = lambda n: ImageFont.truetype(next(p for p in ('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', '/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf') if os.path.exists(p)), n)
W, ROW, HEAD = 1080, 196, 66
s = Image.new('RGB', (W, 1920), (16, 34, 42))
d = ImageDraw.Draw(s)
d.text((40, 16), 'Old', font=font(32), fill=(170, 190, 196))
d.text((330, 16), 'New', font=font(32), fill=(255, 232, 170))
for i, f in enumerate(fish):
    y = HEAD + i * ROW
    d.rectangle((0, y, W, y + ROW - 4), fill=(24, 48, 58) if i % 2 == 0 else (20, 42, 51))
    old = Image.open(os.path.join(ROOT, 'assets', 'rendered', 'items', 'fish_large', f['id'] + '.png')).convert('RGBA').resize((192, 192), 3)
    s.paste(old, (36, y), old)
    new = Image.open(os.path.join(look, f['id'] + '.png')).convert('RGBA')
    b = new.getbbox()
    new = new.crop(b)
    k = min(430 / new.width, (ROW - 14) / new.height)
    new = new.resize((round(new.width * k), round(new.height * k)), 3)
    s.paste(new, (300 + (430 - new.width) // 2, y + (ROW - 4 - new.height) // 2), new)
    n = 32
    while d.textlength(f['name'], font=font(n)) > W - 790:
        n -= 1
    d.text((770, y + ROW // 2 - 24), f['name'], font=font(n), fill=(238, 240, 232))
if len(sys.argv) > 4:
    y = HEAD + 5 * ROW
    g = Image.open(sys.argv[4]).convert('RGB')
    gx, gy = int(sys.argv[5]), int(sys.argv[6])
    s.paste(g.crop((gx, gy, gx + W, gy + 1920 - y)), (0, y))
q = 90
s.save(out, quality=q)
while os.path.getsize(out) > 490000:
    q -= 4
    s.save(out, quality=q)
print(out, q, os.path.getsize(out))
