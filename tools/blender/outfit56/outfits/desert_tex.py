"""Own sheets of the desert outfit: plain woven tiles, border bands, shawl, triangle scarf, half cape, sash end.
  blender -b --factory-startup --python desert_tex.py -- <tex dir> [sheet ...]"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import numpy as np
import texkit
from texkit import noise, fbm, sstep, lerp, ramp, normal_map, write, _leather
C = lambda *a: np.array(a, float)
_write = write
texkit.write = lambda d, n, c, nr, o, ro, m: _write(d, n, c, nr, o, np.clip(ro + .20, 0, .92), m)      # leather: duller
SAND, BROWN = C(.52, .42, .30), C(.27, .165, .095)
OCHRE, RUST, BLUE, DUSK = C(.435, .275, .125), C(.335, .145, .082), C(.185, .195, .225), C(.15, .115, .10)


def cloth(h, w, p=8, seed=1, slub=1.0):
    """plain weave, height 0..1 with slubs"""
    y, x = np.mgrid[0:h, 0:w]; a, b = np.sin(x * np.pi / p) ** 2, np.sin(y * np.pi / p) ** 2; o = ((x // p + y // p) % 2) > 0
    return np.where(o, a * (.6 + .4 * b), b * (.6 + .4 * a)) + slub * .10 * (noise(h, w, .8, seed, 45) + noise(h, w, 45, seed + 1, .8))


def tile_(d, n, base, seed, p=8, mott=0.10, dark=0.0):
    N = 1024; th = cloth(N, N, p, seed); b = fbm(N, N, 110, seed + 3, 3); c = ramp(base * .45, base, np.minimum(base * 1.4, 1), .42 * (th - .52) + mott * b)
    if dark:
        c = c * (1 - dark * sstep(.2, 1.6, fbm(N, N, 60, seed + 7, 3)))[..., None]
    write(d, n, c, normal_map(th, 1.2), .75 + .25 * np.clip(th, 0, 1), np.full((N, N), .90), np.zeros((N, N)))


def ink(col, m, thread, th):
    return lerp(col, thread * (.75 + .5 * th[..., None]), np.clip(m, 0, 1) * (.72 + .28 * np.clip(th, 0, 1)))


def ln(d, w, s=.05):
    return 1 - sstep(w, w + s, np.abs(d))


def diamonds(x, y, p, fill=True):
    """nested lozenges; x in band heights, y 0..1"""
    a = np.abs((x / p) % 1 - .5) * 2; b = np.abs(y - .5) * 2; q = a + b; r = (1 - a) + b
    m = np.maximum(ln(q - .92, .055), ln(q - .56, .05)); m = np.maximum(m, 1 - sstep(.18, .24, q))
    return np.maximum(m, ln(r - .30, .05) * (q > 1.0)) if fill else m


def zig(x, y, p, k=.5, w=.10):
    return ln(y - (.5 + k * (np.abs((x / p) % 1 - .5) * 2 - .5)), w)


def lines(y, *at, w=.018):
    return np.max([ln(y - a, w, .02) for a in at], 0)


def dband(d):
    N = 1024; Y, X = np.mgrid[0:N, 0:N]; th = cloth(N, N, 3, 5); col = ramp(SAND * .5, SAND, SAND * 1.4, .35 * (th - .5) + .08 * fbm(N, N, 90, 8, 3)); R = Y // 128; y = (Y % 128) / 128; x = X / 128; m = np.zeros((N, N)); k = lambda lo, hi: np.clip((y - lo) / (hi - lo), 0, 1)
    ins = lambda lo, hi: (y > lo) & (y < hi)
    m = np.where(R == 0, np.maximum(lines(y, .06, .15, .85, .94), diamonds(x, k(.19, .81), .8) * ins(.19, .81)), m)                      # coat hem and fronts
    m = np.where(R == 1, .65 * np.maximum(lines(y, .10, .90), np.maximum(zig(x, k(.2, .8), .5), 1 - sstep(.08, .14, np.hypot((x / .5) % 1 - .5, (k(.2, .8) - .25) * .9))) * ins(.2, .8)), m)      # tunic hem, faint
    fr = np.maximum(ln(np.maximum(np.abs((x % 1) - .5), np.abs(k(.2, .8) - .5)) * 2 - .55, .07), np.maximum(ln((np.abs((x % 1) - .5) + np.abs(k(.2, .8) - .5)) * 2 - 1.05, .07), 1 - sstep(.10, .16, np.hypot((x % 1) - .5, k(.2, .8) - .5))))
    m = np.where(R == 2, np.maximum(lines(y, .06, .15, .85, .94), fr * ins(.19, .81)), m)                                                # sleeves: fretwork
    wear = .72 + .28 * sstep(-1.2, .6, fbm(N, N, 26, 12, 3)); col = ink(col, m * wear * .92, BROWN * 1.25, th)
    write(d, "dband", col, normal_map(th * .7 + .5 * m, 1.2), .8 + .2 * np.clip(th, 0, 1), np.full((N, N), .9), np.zeros((N, N)))


def finish(d, n, col, th, m=0):
    h, w = th.shape; f = fbm(h, w, 70, 31, 3); col = col * np.clip(1 + .38 * (th - .52) + .07 * f, .4, 1.6)[..., None]
    write(d, n, np.clip(col, 0, 1), normal_map(th + .4 * m, 1.2, False), .78 + .22 * np.clip(th, 0, 1), np.full((h, w), .92), np.zeros((h, w)))


def mix(*p):
    """colour stops along a field: (value, colour), ..."""
    def f(t):
        return np.dstack([np.interp(t, [q[0] for q in p], [q[1][i] for q in p]) for i in range(3)])
    return f


def dmantle(d):                                     # u: her right .. front .. her left, v 0 = lower edge .. 1 neck
    h, w = 768, 1536; Y, X = np.mgrid[0:h, 0:w]; u, v = X / w, Y / h; th = cloth(h, w, 3, 41); n = .07 * fbm(h, w, 60, 42, 4) + .03 * noise(h, w, 2, 43, 40); t = v + n
    a = mix((.0, RUST * .85), (.26, RUST), (.50, lerp(RUST, OCHRE, .6)), (.70, OCHRE))(t); b = mix((.0, BLUE * .85), (.24, BLUE), (.36, lerp(BLUE, RUST, .75)), (.52, lerp(RUST, OCHRE, .5)), (.72, OCHRE))(t)
    col = lerp(a, b, sstep(.50, .60, u + .4 * n)); m = .5 * np.maximum(diamonds(u * 26, np.clip((v - .10) / .13, 0, 1), 1, False) * (v > .10) * (v < .23), np.max([ln(v - q, .005, .005) for q in (.07, .26, .56)], 0)) * sstep(-1.0, .6, fbm(h, w, 40, 44, 3))
    finish(d, "dmantle", ink(col, m, DUSK, th), th, m)


def dtri(d):                                        # planar: u = x -0.24..0.24, v = z 1.26..1.64; stripes run along the two lower edges
    h, w = 1024, 1290; Y, X = np.mgrid[0:h, 0:w]; x, z = np.abs(X / w - .5) * .48, 1.26 + Y / h * .38; e = (z - 1.30 - 1.15 * x) / 1.52; th = cloth(h, w, 4, 51); n = .004 * fbm(h, w, 60, 52, 3); q = e + n
    g = np.maximum(np.cos(2 * np.pi * q / .024), -1); col = lerp(OCHRE[None, None], lerp(OCHRE, RUST, .75), sstep(.0, .9, np.cos(2 * np.pi * q / .058)) * sstep(.012, .03, q))
    s = X / w * .48 * 1.0 + z * .6; m = np.zeros((h, w))
    for lo, hi, p in ((.030, .044, .014), (.058, .080, .020), (.094, .112, .016)):
        y = (e - lo) / (hi - lo); m = np.maximum(m, zig(np.where(X > w / 2, 1, -1) * s, y, p, .7, .17) * (y > 0) * (y < 1))
    m = np.maximum(m, np.max([ln(e - a, .0011, .001) for a in (.010, .014, .024, .050, .086, .118)], 0)); m = m * .75
    finish(d, "dtri", ink(col, m, RUST * .55, th), th, m)


def dcape(d):                                       # u 0 = inner edge (middle of the back) .. 1 = outer edge, v 0 hem .. 1 shoulder
    h, w = 2048, 1024; Y, X = np.mgrid[0:h, 0:w]; u, v = X / w, Y / h; th = cloth(h, w, 4, 61); n = .10 * fbm(h, w, 90, 62, 4) + .045 * noise(h, w, 2, 63, 60) + .03 * noise(h, w, 50, 64, 2)
    t = u + n * .9; top = mix((.10, OCHRE), (.30, OCHRE * .95), (.46, RUST * 1.05), (.62, RUST), (.78, BLUE), (1, BLUE * .9))(t)
    low = mix((.0, BLUE), (.36, BLUE * .95), (.52, RUST), (.72, RUST * 1.0), (.95, lerp(RUST, OCHRE, .55)))(t); mid = mix((.0, OCHRE), (.22, lerp(OCHRE, RUST, .6)), (.45, RUST * 1.08), (.75, RUST), (1, lerp(RUST, BLUE, .75)))(t)
    s = v + .16 * (u - .5) + n * .8; col = lerp(lerp(low, mid, sstep(.34, .46, s)), top, sstep(.58, .78, s)); y = (v - .10) / .16; x = u * 6.5
    b = np.maximum(diamonds(x, np.clip(y, 0, 1), 1.0), 0) * (y > 0) * (y < 1); e = np.max([ln(v - q, .0035, .003) for q in (.075, .088, .272, .285, .315)], 0); b2 = zig(x, (v - .29) / .025, .25, .6, .2) * (v > .29) * (v < .312)
    m = np.maximum(np.maximum(b, e), b2) * sstep(-1.5, .2, fbm(h, w, 45, 65, 3)) * .85; col = lerp(col, DUSK * 1.25, .55 * sstep(.13, .0, v + .3 * n))
    finish(d, "dcape", ink(col, m, DUSK * .8, th), th, m)


def dend(d):                                        # sash end: v 0 lower edge
    h, w = 1024, 420; Y, X = np.mgrid[0:h, 0:w]; u, y = X / w, Y / h * 1024 / 420; th = cloth(h, w, 4, 71); base = np.broadcast_to(C(.35, .145, .082), (h, w, 3)); m = np.zeros((h, w)); x = u * 5
    for i, y0 in enumerate(np.arange(.10, 2.3, .30)):
        q = (y - y0) / .20; f = diamonds(x, np.clip(q, 0, 1), 1.0) if i % 2 else np.maximum(zig(x, q, 1.0, .6, .10), zig(x + .5, q, 1.0, .6, .06)); m = np.maximum(m, f * (q > 0) * (q < 1)); m = np.maximum(m, np.maximum(ln(y - y0 + .035, .008, .006), ln(y - y0 + .06, .008, .006)))
    m = m * sstep(-1.6, .2, fbm(h, w, 30, 72, 3)) * .8; finish(d, "dend", ink(base, m, C(.19, .075, .045), th), th, m)


def dochre(d):                                      # scarf coils: streaked ochre, going rust in soft patches, faint worn print
    N = 1024; Y, X = np.mgrid[0:N, 0:N]; th = cloth(N, N, 4, 81); r = sstep(.3, 2.0, fbm(N, N, 120, 82, 3)); st = noise(N, N, 3, 83, 70); m = .35 * sstep(.35, .7, np.sin(2 * np.pi * X / 64) * np.sin(2 * np.pi * Y / 64 + 1.5 * np.sin(2 * np.pi * X / 256))) * sstep(.2, 1.2, fbm(N, N, 60, 84, 3))
    col = lerp(OCHRE[None, None], lerp(OCHRE, RUST, .55), r) * (1 + .06 * st)[..., None]; finish(d, "dochre", ink(col, m, RUST * .8, th), th, m)


def hide_(d, n, base, seed):                        # worn plain leather: fine pebble, soft even tone
    N = 1024; peb = np.minimum(np.abs(noise(N, N, 2.4, seed)), 1.8); mid = fbm(N, N, 40, seed + 1, 3); sc = np.exp(-(np.abs(noise(N, N, 40, seed + 2, 7)) / .010)) * sstep(1.2, 2.2, noise(N, N, 40, seed + 3)); t = .10 * (peb - .8) + .055 * mid + .30 * sc
    _write(d, n, ramp(base * .4, base, np.minimum(base * 1.7, 1), t), normal_map(.45 * peb + .2 * mid - .4 * sc, 1.0), np.full((N, N), .97), np.clip(.70 - .05 * mid, .55, .85), np.zeros((N, N)))


def dtwist(d):                                      # u along, v 0..0.5 a twisted roll of rust cloth (folds run slantwise), 0.5..1 loose tassel threads along u
    N = 512; Y, X = np.mgrid[0:N, 0:N]; th = cloth(N, N, 4, 91); q = X / 128 + Y / 150 + .10 * fbm(N, N, 50, 92, 2); f = np.abs(np.sin(np.pi * q)) ** .6; up = Y >= N // 2; g = .5 + .5 * np.sin(2 * np.pi * Y / 16 + .6 * noise(N, N, 2, 93, 40)); hgt = np.where(up, g, f)
    col = C(.36, .15, .085) * (.42 + .68 * hgt)[..., None] * (1 + .25 * (th - .5) * ~up)[..., None]; write(d, "dtwist", np.clip(col, 0, 1), normal_map(hgt * 3 + .5 * th * ~up, 1.4), .5 + .5 * hgt, np.full((N, N), .92), np.zeros((N, N)))


SHEETS = dict(dtwist=dtwist, dband=dband, dmantle=dmantle, dtri=dtri, dcape=dcape, dend=dend, dochre=dochre,
              dlinen=lambda d: tile_(d, "dlinen", SAND, 1), dhood=lambda d: tile_(d, "dhood", C(.58, .475, .34), 11),
              dtrou=lambda d: tile_(d, "dtrou", C(.335, .25, .165), 21, dark=.10), dwrap=lambda d: tile_(d, "dwrap", C(.33, .24, .155), 25, p=10, dark=.34),
              dleath=lambda d: hide_(d, "dleath", C(.305, .19, .125), 300), ddark=lambda d: hide_(d, "ddark", C(.235, .145, .095), 310), dflask=lambda d: hide_(d, "dflask", C(.36, .235, .145), 320))
if __name__ == "__main__":
    a = sys.argv[sys.argv.index("--") + 1:]; os.makedirs(a[0], exist_ok=True)
    for n in (a[1:] or SHEETS):
        SHEETS[n](a[0]); print("made", n, flush=True)
    print("TEX PASS")
