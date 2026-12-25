"""The picture of what a market stall sells: one tile of 1024, the last free layer (15) of the array models_big, so that stall, wares and flags are
one surface and cost no picture memory of their own (S2-11).

  python tools/world3d/pieces/market_paint.py          needs numpy and Pillow; run again after convert_models.py --pack, which empties the layer

The heroes' weapons and armour come from armour_in.py, the owner's flag, pig and chops from their arrays. Lower half: painted food, cloth and wood; TILES says where, in pixels from the upper left.
"""
import json, os
import numpy as np
from PIL import Image
Image.MAX_IMAGE_PIXELS = None
ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..'))
LIB = os.path.join(ROOT, 'assets/world3d/library')
LAYER = 15
OWN = {'flag_market': ('models_out', 512, 0), 'platter_pig': ('models_in', 512, 256), 'plate_pork': ('models_in', 768, 256)}
TILES = {'cabbage': (0, 512, 256, 128), 'fish': (256, 512, 256, 128), 'apple': (512, 512, 128, 128), 'apple_g': (640, 512, 128, 128),
         'bread': (768, 512, 128, 128), 'potato': (896, 512, 128, 128), 'onion': (0, 640, 128, 128), 'pumpkin': (128, 640, 128, 128),
         'grain': (256, 640, 128, 128), 'plank': (384, 640, 128, 128), 'cloth': (512, 640, 128, 128), 'carrot': (640, 640, 128, 64),
         'rind': (640, 704, 128, 64), 'cheese': (768, 640, 128, 64), 'sausage': (768, 704, 128, 64), 'leaf': (896, 640, 64, 64), 'linen': (960, 640, 64, 64),
         'wicker': (896, 704, 128, 64), 'dark': (768, 768, 64, 64)}
# the heroes' armour and weapons (armour_in.py), with their size
WARES = {'bust': (0, 768, 256), 'helm': (256, 768, 256), 'suit': (512, 768, 256), 'sword': (0, 0, 256), 'plate_shield': (256, 0, 256),
         'battle_axe': (0, 256, 256), 'bardiche': (256, 256, 256), 'mace': (768, 0, 128), 'dagger': (896, 0, 128), 'spear': (768, 128, 128)}
S = 4  # painted this many times larger
rng = np.random.default_rng(11)


def noise(h, w, fu, fv, seed=None):
    """Soft noise, seamless; fu, fv: about how many spots across and up."""
    n = np.fft.fft2(rng.standard_normal((h, w)))
    y, x = np.fft.fftfreq(h) * h, np.fft.fftfreq(w) * w
    n *= np.exp(-((x[None] / fu) ** 2 + (y[:, None] / fv) ** 2))
    n = np.real(np.fft.ifft2(n))
    return (n - n.mean()) / (n.std() + 1e-9)


def ss(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def mix(a, b, t):
    return np.asarray(a, float) * (1 - t[..., None]) + np.asarray(b, float) * t[..., None]


def grid(name):
    _, _, w, h = TILES[name]
    u, v = np.meshgrid((np.arange(w * S) + .5) / (w * S), 1 - (np.arange(h * S) + .5) / (h * S))
    return u, v, h * S, w * S


def spots(h, w, n, r, seed=0):
    """Distance to the nearest of n points in units of r, seamless across."""
    u, v = np.meshgrid(np.arange(w), np.arange(h))
    d = np.full((h, w), 9.0)
    for x, y in zip(rng.uniform(0, w, n), rng.uniform(0, h, n)):
        dx = np.abs(u - x)
        d = np.minimum(d, np.hypot(np.minimum(dx, w - dx), v - y) / r)
    return d


# each: colour (sRGB 0..1), height (pixels of the finished tile), roughness, cavity
def apple(green=False):
    u, v, h, w = grid('apple')
    streak = noise(h, w, 34, 2.2) * .5 + noise(h, w, 9, 1.5) * .5
    a, b = ((.56, .63, .20), (.72, .72, .30)) if green else ((.60, .07, .06), (.80, .50, .20))
    c = mix(a, b, ss(.55, 1.7, streak + (v - .55) * 1.3))
    c = mix(c, (.36, .03, .04) if not green else (.40, .50, .13), ss(.4, 2, noise(h, w, 3, 2)) * .6)
    c = mix(c, (.90, .74, .50), (spots(h, w, 230, 2.6) < 1) * .55)
    c = mix(c, (.42, .36, .14), ss(.90, .98, v))
    c = mix(c, (.20, .13, .06), ss(.05, .0, v))
    return c, noise(h, w, 5, 4) * .15, np.full((h, w), .32), 1 - .5 * ss(.92, 1, v)


def cabbage():
    u, v, h, w = grid('cabbage')
    k = u * 4  # four leaves side by side
    x = (k % 1) * 2 - 1
    wob = noise(h, w, 12, 8)
    rib = np.exp(-(x / (.05 + .05 * (1 - v))) ** 2)
    f = (v * 7 - np.abs(x) * 3.2 + wob * .10)
    side = np.exp(-((f % 1 - .5) / .075) ** 2) * ss(1, .5, np.abs(x))
    fine = np.exp(-(((v * 17 + np.abs(x) * 6 + wob * .3) % 1 - .5) / .12) ** 2) * .35
    vein = np.clip(rib + side * .75 + fine * .5, 0, 1)
    c = mix((.36, .52, .17), (.20, .38, .13), ss(-.6, 1.5, wob + np.abs(x) * 1.2 + v * .6))
    c = mix(c, (.70, .78, .46), vein * .75)
    c = mix(c, (.80, .84, .60), ss(.30, 0, v) * .8)
    puff = -vein * 1.4 + noise(h, w, 26, 16) * .55
    return c, puff, np.full((h, w), .52), 1 - .30 * ss(.6, 1, np.abs(x))


def fish():
    u, v, h, w = grid('fish')  # u from the tail to the mouth, v from the belly to the back
    c = mix((.80, .79, .74), (.42, .50, .52), ss(.40, .68, v + noise(h, w, 9, 5) * .02))
    c = mix(c, (.12, .20, .23), ss(.66, .88, v + noise(h, w, 14, 6) * .035))
    c = mix(c, (.72, .46, .40), np.exp(-((v - .50) / .05) ** 2) * .45)
    r, q = v * 17, u * 30
    row = np.floor(r)
    cu = (q + (row % 2) * .5) % 1 - .5
    cv = r % 1
    arc = np.hypot(cu, cv - .15)
    scale = np.exp(-((arc - .55) / .10) ** 2) * ss(.80, .74, u)
    c = mix(c, (.06, .09, .10), scale * .40)
    c = mix(c, (.95, .95, .92), np.exp(-((arc - .30) / .14) ** 2) * ss(.80, .74, u) * .25)
    c = mix(c, (.10, .14, .15), (spots(h, w, 34, 9) < 1) * ss(.55, .7, v) * ss(.8, .74, u) * .7)
    gill = np.exp(-((u - .775 - .05 * np.sin(v * 3.1)) / .008) ** 2) * ss(.12, .25, v) * ss(.85, .7, v)
    c = mix(c, (.33, .10, .08), gill * .85)
    eye = np.hypot((u - .905) * 2, v - .62)
    c = mix(c, (.86, .74, .32), ss(.062, .052, eye))
    c = mix(c, (.02, .02, .02), ss(.038, .030, eye))
    c = mix(c, (1, 1, 1), ss(.012, .008, np.hypot((u - .912) * 2, v - .645)))
    c = mix(c, (.25, .16, .14), np.exp(-((v - .42 - (u - .95) * .5) / .012) ** 2) * ss(.94, .95, u))
    return c, scale * -.7 - gill * 2 + noise(h, w, 6, 4) * .2, np.full((h, w), .26), 1 - .5 * gill


def bread():
    u, v, h, w = grid('bread')  # u round the loaf (.25 is the top), v along it
    n, m = noise(h, w, 16, 16), noise(h, w, 55, 55)
    top = np.clip(np.sin(u * 2 * np.pi), -1, 1)
    c = mix((.80, .56, .29), (.50, .24, .08), ss(-.6, 1.4, top + n * .35))
    cut = np.zeros((h, w))
    for k in (.22, .41, .60, .79):  # slashes
        cut = np.maximum(cut, np.exp(-((v - k - (u - .25) * .35) / .032) ** 2) * ss(.04, .12, u) * ss(.46, .38, u))
    c = mix(c, (.90, .75, .50), cut * (.80 + .12 * m))
    c = mix(c, (.95, .90, .80), ss(.4, 2.0, noise(h, w, 30, 30) + top * .7) * .42)  # flour
    return c * (1 + m[..., None] * .025), -cut * 2.2 + n * .7 + m * .25, np.full((h, w), .80), 1 - .25 * ss(.1, -.9, top)


def potato():
    u, v, h, w = grid('potato')
    n = noise(h, w, 9, 9)
    c = mix((.70, .54, .34), (.50, .35, .19), ss(-1, 1.6, n + noise(h, w, 45, 45) * .5))
    eye = np.exp(-spots(h, w, 9, 11) ** 2)
    c = mix(c, (.30, .19, .10), eye * .75)
    c = mix(c, (.36, .25, .15), (noise(h, w, 24, 24) > 1.7) * .5)
    return c, -eye * 2 + n * .4, np.full((h, w), .82), 1 - eye * .4


def onion():
    u, v, h, w = grid('onion')
    n = noise(h, w, 40, 1.2)
    c = mix((.74, .42, .13), (.50, .22, .07), ss(-1, 1.5, n))
    c = mix(c, (.88, .64, .32), np.exp(-((noise(h, w, 18, 1.4)) / .10) ** 2) * .55)
    c = mix(c, (.80, .66, .42), ss(.84, .97, v))
    c = mix(c, (.40, .28, .16), ss(.08, .0, v))
    return c, n * .3, np.full((h, w), .36), 1 - .3 * ss(.9, 1, v)


def pumpkin():
    u, v, h, w = grid('pumpkin')
    rib = np.abs(np.sin(u * np.pi * 9))
    n = noise(h, w, 24, 9)
    c = mix((.55, .22, .04), (.86, .43, .09), rib ** .6)
    c = mix(c, (.92, .58, .20), ss(.6, 2, n) * .5)
    c = mix(c, (.42, .40, .14), ss(.88, 1, v + n * .02) * .8)
    return c, rib * 2 + n * .25, np.full((h, w), .46), .55 + .45 * rib ** .7


def grain():
    u, v, h, w = grid('grain')
    d = spots(h, w, 1500, 11)
    c = mix((.88, .70, .38), (.46, .30, .12), ss(.15, .9, d))
    c = c * (1 + noise(h, w, 60, 60)[..., None] * .06)
    return c, -d * 1.6, np.full((h, w), .75), 1 - .6 * ss(.5, 1, d)


def plank():
    u, v, h, w = grid('plank')
    b = np.floor(u * 4)
    edge = np.minimum((u * 4) % 1, 1 - (u * 4) % 1)
    g = noise(h, w, 60, 1.6) + np.sin(b * 5.1) * .8
    c = mix((.40, .26, .16), (.23, .14, .085), ss(-1.4, 1.6, g))
    gap = np.exp(-(edge / .035) ** 2)
    return mix(c, (.05, .03, .02), gap * .9), g * .25 - gap * 2.5, np.full((h, w), .68), 1 - gap * .7


def cloth():
    u, v, h, w = grid('cloth')
    n = noise(h, w, 3.5, 3.5)
    e = np.minimum(np.minimum(u, 1 - u), np.minimum(v, 1 - v))
    c = mix((.42, .045, .05), (.27, .02, .035), ss(-1.2, 1.4, n))
    trim = ss(.045, .055, e) * ss(.115, .105, e)
    orn = .6 + .4 * np.sin((u + v) * 90) * np.sin((u - v) * 90)
    c = mix(c, (.80, .58, .22), trim * orn)
    return c, n * 1.6 + trim * .6 + noise(h, w, 90, 90) * .12, np.full((h, w), .85), 1 - .2 * ss(.2, 1.5, -n)


def carrot():
    u, v, h, w = grid('carrot')  # u round it, v from the tip to the crown
    n = noise(h, w, 2, 40)
    c = mix((.88, .40, .08), (.70, .25, .04), ss(-.6, 1.8, n))
    c = mix(c, (.40, .15, .04), ss(1.2, 2.2, noise(h, w, 5, 46)) * .7)
    c = mix(c, (.36, .36, .12), ss(.93, 1, v) * .7)
    return c, -ss(1, 2.2, n) * .8, np.full((h, w), .5), np.ones((h, w))


def rind():
    u, v, h, w = grid('rind')
    n = noise(h, w, 10, 6)
    return mix((.82, .55, .16), (.62, .34, .07), ss(-1, 1.7, n + noise(h, w, 50, 50) * .4)), n * .3, np.full((h, w), .42), np.ones((h, w))


def cheese():
    u, v, h, w = grid('cheese')
    d = np.minimum(spots(h, w, 13, 17), spots(h, w, 16, 8))
    c = mix((.93, .78, .42), (.88, .68, .30), ss(-1, 1, noise(h, w, 8, 6)))
    hole = ss(1.05, .85, d)
    return mix(c, (.58, .38, .12), hole * .85), -hole * 3, np.full((h, w), .5), 1 - hole * .4


def sausage():
    u, v, h, w = grid('sausage')
    n = noise(h, w, 26, 12)
    c = mix((.44, .13, .08), (.28, .06, .045), ss(-1, 1.5, n))
    return mix(c, (.74, .46, .36), (spots(h, w, 150, 5) < 1) * .55), n * .25, np.full((h, w), .30), np.ones((h, w))


def leaf():
    u, v, h, w = grid('leaf')
    x = np.abs(u * 2 - 1)
    vein = np.clip(np.exp(-(x / .06) ** 2) + np.exp(-(((v * 6 - x * 2.4) % 1 - .5) / .09) ** 2) * .6, 0, 1)
    return mix(mix((.13, .29, .07), (.27, .43, .12), v), (.52, .62, .28), vein * .6), -vein, np.full((h, w), .55), np.ones((h, w))


def linen():
    u, v, h, w = grid('linen')
    t = np.sin(u * np.pi * 60) * np.sin(v * np.pi * 60)
    return mix((.76, .66, .50), (.60, .50, .36), ss(-1.5, 1.5, noise(h, w, 4, 4) + t * .7)), t * .3, np.full((h, w), .9), np.ones((h, w))


def wicker():
    u, v, h, w = grid('wicker')
    col, row = u * 16, v * 8
    over = np.abs(np.sin((col + np.floor(row)) * np.pi))
    bend = np.sin((row % 1) * np.pi)
    c = mix((.22, .12, .05), (.66, .44, .22), (over * bend) ** .6)
    return c * (1 + noise(h, w, 50, 10)[..., None] * .05), over * bend * 2.4, np.full((h, w), .7), .4 + .6 * (over * bend) ** .5


def dark():
    u, v, h, w = grid('dark')
    return np.full((h, w, 3), .05), np.zeros((h, w)), np.full((h, w), .9), np.ones((h, w))


def small(a, box=S):
    h, w = a.shape[0] // box, a.shape[1] // box
    return a[:h * box, :w * box].reshape(h, box, w, box, -1).mean((1, 3))


def main():
    col, nrm = np.ones((1024, 1024, 3)) * .5, np.zeros((1024, 1024, 4)) + (.5, .5, .75, 1)
    for i, (array, x, y) in OWN.items():
        about = json.load(open(os.path.join(LIB, array + '.json')))[i]
        n, (u, v, k) = about['layer'], about['uv']
        px, py, w = n % 8 * 512 + round(u * 512), n // 8 * 512 + round((1 - v - k) * 512), round(k * 512)
        box = (px, py, px + w, py + w)
        for big, kind in ((col, 'albedo'), (nrm, 'nrm')):
            im = Image.open(os.path.join(LIB, '%s_%s.png' % (array, kind))).crop(box).resize((256, 256), Image.LANCZOS)
            big[y:y + 256, x:x + 256] = (np.asarray(im, float) / 255)[..., :big.shape[2]]
    for i, (x, y, w) in WARES.items():
        for big, kind in ((col, 'col'), (nrm, 'nrm')):
            im = Image.open(os.path.join(ROOT, 'tools/world3d/models_light/goods_%s_%s.png' % (i, kind)))
            big[y:y + w, x:x + w] = (np.asarray(im, float) / 255)[..., :big.shape[2]]
    for name, (x, y, w, h) in TILES.items():
        c, high, rough, cav = {'apple_g': lambda: apple(True)}.get(name, globals()[name] if name in globals() else None)()
        c = (c * .82 + c.mean(2, keepdims=True) * .18) * .90  # (the game's film deepens colours)
        gy, gx = np.gradient(high)
        n = np.dstack([-gx * 1.0, gy * 1.0, np.ones_like(gx)])  # (v runs up, the rows run down)
        n /= np.linalg.norm(n, axis=2, keepdims=True)
        col[y:y + h, x:x + w] = small(np.clip(c, 0, 1))
        nrm[y:y + h, x:x + w] = np.dstack([small(n)[..., :2] * .5 + .5, small(rough), small(cav)])
    out = [np.round(np.clip(a, 0, 1) * 255).astype(np.uint8) for a in (col, nrm)]
    for a, kind, mode in zip(out, ('albedo', 'nrm'), ('RGB', 'RGBA')):
        path = os.path.join(LIB, 'models_big_%s.png' % kind)
        im = Image.open(path)
        im.load()
        im.paste(Image.fromarray(a, mode), (LAYER % 4 * 1024, LAYER // 4 * 1024))
        im.save(path, compress_level=6)
    info = json.load(open(os.path.join(LIB, 'models_big.json')))
    info['market_goods'] = {'layer': LAYER, 'uv': [0.0, 0.0, 1.0]}
    json.dump(info, open(os.path.join(LIB, 'models_big.json'), 'w', newline='\n'), indent=1)
    Image.fromarray(out[0], 'RGB').save('/tmp/w/tile.png') if os.path.isdir('/tmp/w') else None
    print('PAINTED layer', LAYER)


if __name__ == '__main__':
    main()
