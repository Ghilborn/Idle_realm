"""The CURRENT in-game animations as the game draws them (for the comparison viewer): the hero base sheet stacked with the
weapon layer, frame by frame, as hero_sprites.gd does (weapon behind the body in rows 0-2), for the three game anims:
shoot (bow), mine (pickaxe), heavy (bardiche: the game's current bardiche attack; the newer pole_chop clip is not on the branch).

  python3 tools/blender/anim_rebuild/sprites_current.py <out dir>
Writes sprite_<sex>_<anim>.png (rows = directions E, SE, S, SW; one cell per frame) and sprites.json.
"""
import os, sys, json
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
LAY = os.path.join(HERE, '..', '..', '..', 'assets', 'rendered', 'layers')
OUT = sys.argv[1]
os.makedirs(OUT, exist_ok=True)
ROWS = {'E': 4, 'SE': 5, 'S': 6, 'SW': 7}
BEHIND = (0, 1, 2)
ANIMS = {'bow': ('shoot', 'bow', 0.55), 'mine': ('mine', 'pickaxe', 0.6), 'pole': ('heavy', 'bardiche', 0.6)}
PACE = 0.7
meta = {}
for sex in ('f', 'm'):
    base = json.load(open(os.path.join(LAY, 'hero_%s_base.json' % sex)))
    bimg = [Image.open(os.path.join(LAY, p)).convert('RGBA') for p in base['pages']]
    for key, (anim, weapon, dur) in ANIMS.items():
        wj = json.load(open(os.path.join(LAY, weapon + '.json')))
        wimg = [Image.open(os.path.join(LAY, p)).convert('RGBA') for p in wj['pages']]
        cells = []
        for dn, row in ROWS.items():
            rowc = []
            for k, fb in enumerate(base['anims'][anim][row]):
                fw = wj['anims'][anim][row][k] if anim in wj['anims'] else None
                rowc.append((fb, fw))
            cells.append(rowc)
        # common cell: anchor-relative box over every frame
        xs, ys = [], []
        for rowc in cells:
            for fb, fw in rowc:
                for fr in (fb, fw):
                    if fr:
                        _, x, y, w, h, ox, oy = fr
                        xs += [ox, ox + w]; ys += [oy, oy + h]
        x0, x1, y0, y1 = min(xs) - 2, max(xs) + 2, min(ys) - 2, max(ys) + 2
        W, H = x1 - x0, y1 - y0
        n = len(cells[0])
        sheet = Image.new('RGBA', (W * n, H * len(cells)), (0, 0, 0, 0))
        for r, (dn, rowc) in enumerate(zip(ROWS, cells)):
            for c, (fb, fw) in enumerate(rowc):
                layers = [(fb, bimg)] + ([(fw, wimg)] if fw else [])
                if ROWS[dn] in BEHIND:
                    layers.reverse()
                for fr, imgs in layers:
                    pg, x, y, w, h, ox, oy = fr
                    tile = imgs[pg].crop((x, y, x + w, y + h))
                    sheet.alpha_composite(tile, (c * W + ox - x0, r * H + oy - y0))
        name = 'sprite_%s_%s.png' % ('female' if sex == 'f' else 'male', key)
        sheet.save(os.path.join(OUT, name))
        meta.setdefault('female' if sex == 'f' else 'male', {})[key] = dict(png=name, cell=[W, H], frames=n, dirs=list(ROWS), fps=round(n / dur * PACE, 2),
                                                                           anim=anim, weapon=weapon, anchor=[-x0, -y0], scale=base.get('scale', 1))
        print(name, W, H, n)
json.dump(meta, open(os.path.join(OUT, 'sprites.json'), 'w'), indent=1)
