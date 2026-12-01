"""Swamp ground (ground redesign): moss carpet, mossy/ochre bog, mud bank, reed/cattail tall kind, and floating lily pads / duckweed sprites.
Extends the meadow system (ground_v5 palette-free machinery, ground_v6 heightfield + lumps + twigs, ground_v7 tall tiles): voxels at 1/84 u,
torus variants (P=3 low ground, P=2 tall), owned-and-holdout method. Palette from reference_art/swamp/swamp_diorama_open.jpg: olive and moss
greens with ochre-orange and brown patches; the same zone field colours the ground columns, the blades and the clumps (one palette per family).

    blender -b --python tools/blender/ground_v8_swamp.py -- <out_dir> --kind=turf,mud,reed,floaters [--phases=all] [--samples=12]
            [--slots=0,1,2,4,8,5,6,9,10] --art-scale=2.0
Writes <out_dir>/v8_<kind>_<i>_<j>.png (128 px, diamond in the bottom 64 px); reed: v8_reed_s<slot>_<i>_<j>_<back|front>.png (128 x 256);
floaters: <out_dir>/v8_floaters.png (one row of 128 px cells: 4 lily pads, 4 duckweed clusters, foot (64, 98)).
"""
import math
import os
import sys
import time

import bpy
import numpy as np

for v in ("GROUND_V4_NO_MAIN", "GROUND_V5_NO_MAIN", "GROUND_V6_NO_MAIN", "GROUND_V7_NO_MAIN"):
    os.environ[v] = "1"
sys.path.append(os.path.dirname(__file__))
import common as C  # noqa: E402
import ground_v4 as G  # noqa: E402
import ground_v5 as V5  # noqa: E402
import ground_v6 as V6  # noqa: E402
import ground_v7 as V7  # noqa: E402

lin = G.lin
VOX = V5.VOX
TAU = math.tau

# --- palette (from the diorama) -------------------------------------------------------------------------------------------
GREENS = [lin(h) for h in ("#2e3d17", "#475b20", "#617828", "#7f9a32")]  # dark olive .. moss (ground columns)
OCHRES = [lin(h) for h in ("#7e6a1e", "#9c8024", "#b8962e")]  # olive-ochre (the reference's yellow-brown, not orange-red)
BROWNS = [lin(h) for h in ("#4e3d24", "#68513a", "#826a48")]
# blade tones: (root, tip). 0-2 greens, 3-4 ochre, 5 dry brown
BLADE = [(lin(a), lin(b)) for a, b in (("#27350f", "#566f26"), ("#34451a", "#6b8830"), ("#425622", "#85a23c"),
                                       ("#6a5a16", "#b09228"), ("#7a6418", "#c0a030"), ("#54402a", "#8a6e46"))]

# per kind: ochre / brown thresholds on their noise fields (higher = rarer), terrace levels, relief
KINDS = {
    # ONE mottled swamp turf with real relief: moss cushions and hummocks (up to ~8 voxels), sedge tufts, low clods, twigs,
    # dark wet hollows between hummocks. "mud" is the mossy mud bank: dark brown mud with wet hollows, stepping up into moss patches.
    "turf": dict(och=0.56, brn=0.62, drk=0.52, levels=4, blades=700, lump_g=26, lump_o=10, lump_b=8, twig=5, stone=0, hum=20, tufts=24, hollow=0.30),
    "mud": dict(och=0.66, brn=0.28, drk=0.56, levels=3, blades=260, lump_g=14, lump_o=4, lump_b=34, twig=5, stone=6, hum=5, tufts=3, hollow=0.40, P=2),
}
SEEDS = {"turf": 3, "mud": 8}
WET_MUD = lin("#4a3f20")


def zones(tx, ty, P, kind):
    """(ochre, brown) weights 0..1 at torus (x, y): shared by ground columns, blades and the tone choice."""
    k = KINDS[kind]
    s = SEEDS[kind]
    a = G.pfbm(tx, ty, P, 100 + s, (2.2, 4.5, 9.0), (1.0, 0.8, 0.6))
    b = G.pfbm(tx, ty, P, 200 + s, (2.0, 4.0, 8.0), (1.0, 0.8, 0.6))
    ochre = G.smooth((a - k["och"]) * 9.0)
    brown = G.smooth((b - k["brn"]) * 9.0) * (1.0 - ochre)
    return ochre, brown


def dark_zone(tx, ty, P, kind):
    d = G.pfbm(tx, ty, P, 400 + SEEDS[kind], (2.0, 4.2, 8.5), (1.0, 0.8, 0.6))
    return G.smooth((d - KINDS[kind]["drk"]) * 9.0)


def hf_swamp(P, kind):
    k = KINDS[kind]
    s = SEEDS[kind]

    def f(tx, ty):
        n = G.pfbm(tx, ty, P, 300 + s, (1.5, 4, 9), (1.0, 0.6, 0.4))
        fine = G.pfbm(tx, ty, P, 310 + s, (28, 46), (1.0, 0.7)) - 0.5
        big = G.pfbm(tx, ty, P, 320 + s, (1.1, 2.4), (1.0, 0.5))
        ochre, brown = zones(tx, ty, P, kind)
        lvl = np.floor(np.clip((big - 0.22) * 1.9, 0, 0.999) * k["levels"])  # whole terrace steps (2 voxels each)
        z = lvl * 2 * VOX + 0.006 * n
        g = np.clip(n * 1.25 - 0.1, 0, 1) * 3.0
        i = np.clip(np.floor(g).astype(int), 0, 2)
        fr = (g - i)[..., None]
        gr = np.array(GREENS)
        col = gr[i] + (gr[i + 1] - gr[i]) * fr
        oc = np.array(OCHRES)[np.clip((n * 3.4).astype(int), 0, 2)]
        bc = np.array(BROWNS)[np.clip((G.pfbm(tx, ty, P, 330 + s, (3, 9), (1, .6)) * 3.4).astype(int), 0, 2)]
        col = col + (oc - col) * ochre[..., None]
        col = col + (bc - col) * brown[..., None]
        dk = dark_zone(tx, ty, P, kind) * (1.0 - ochre) * (1.0 - brown)
        col = col + (GREENS[0] * 1.05 - col) * (0.75 * dk)[..., None]
        hol = G.smooth((k["hollow"] - big) * 7.0)  # low wet hollows between the hummocks: dark, muddy
        col = col + (np.array(WET_MUD) * 1.0 - col) * (0.6 * hol)[..., None]
        col = col * (1.0 + 0.30 * fine[..., None]) * (0.80 + 0.09 * lvl[..., None])
        return z, np.clip(col, 0, 1)
    return f


def zone_tones(f, P, kind, rng):
    o, b = zones(f.x, f.y, P, kind)
    t = rng.randint(0, 3, len(f.x))
    t = np.where(rng.random(len(f.x)) < dark_zone(f.x, f.y, P, kind) * 0.85, 0, t)
    t = np.where(rng.random(len(f.x)) < o * 0.9, rng.randint(3, 5, len(f.x)), t)
    t = np.where(rng.random(len(f.x)) < b * 0.9, 5, t)
    f.tone = t


def make_low(kind, seed=7):
    k = KINDS[kind]
    rng = np.random.RandomState(seed + 400 + SEEDS[kind])
    P = KINDS[kind].get("P", 3)  # turf P=3, the mud bank P=2 (4 tiles)
    hf = hf_swamp(P, kind)
    z0 = V6.top_of(hf)
    items = []
    blades = V5.Field(rng, P, k["blades"] * P * P, (0.015, 0.05), 0.011, BLADE, z0=z0, tall=0.1)
    zone_tones(blades, P, kind, rng)
    items.append(blades)
    G_, O_, B_ = (GREENS[0], GREENS[3]), (OCHRES[0], OCHRES[2]), (BROWNS[0], BROWNS[2])
    for n, (lo, hi), size, sq in ((k["lump_g"], G_, (0.018, 0.05), 0.55), (k["lump_o"], O_, (0.015, 0.04), 0.5), (k["lump_b"], B_, (0.012, 0.04), 0.55)):
        if n:
            items.append(V6.lumps(rng, P, n * P * P, size, sq, lo, hi, hf, bump=0.3))
    if k["hum"]:  # mossy cushions: big squat domes with a lighter top
        items.append(V6.lumps(rng, P, k["hum"] * P * P, (0.06, 0.13), 0.62, GREENS[0], GREENS[3], hf, bump=0.35, dry=lin("#b4c854"), shade=(0.62, 0.85)))
    if k["tufts"]:  # sedge tufts: clumps of taller blades
        tx, ty = clump_xy(rng, P, k["tufts"] * P * P, 8, 18, (0.015, 0.035))
        tf = V5.Field(rng, P, len(tx), (0.08, 0.20), 0.011, BLADE, z0=z0, tall=0.2, xy=(tx, ty))
        zone_tones(tf, P, kind, rng)
        items.append(tf)
    if k["twig"]:
        items.append(V6.twigs(rng, P, k["twig"] * P * P, (0.1, 0.24), lin("#4a3420"), lin("#7a5a38"), hf))
    if k["stone"]:
        items.append(V6.lumps(rng, P, k["stone"] * P * P, (0.01, 0.03), 0.6, lin("#6a6558"), lin("#a09a88"), hf, bump=0.25))
    return dict(kind=kind, P=P, hf=hf, items=items, ring=0.45, build="B", diamond=False)


# --- reeds and cattails (tall, 128 x 256) ---------------------------------------------------------------------------------

REED = [(lin(a), lin(b)) for a, b in (("#3a5a22", "#7aa83c"), ("#456a26", "#94bc46"), ("#34521e", "#6c9a36"))]
HEAD_LO, HEAD_HI = lin("#3e2410"), lin("#7a4a22")
HEAD_LEN = 11  # voxels of brown "sausage"


class Reed(V5.Field):
    """Stiff stalks two voxels wide (one at the very top); some carry a brown cattail head (2 x 2 voxels, 9 long) just under the tip."""

    def init_extra(self, rng, head_frac, thick=True):
        n = len(self.x)
        self.head = rng.random(n) < head_frac
        self.thick = thick

    def vox(self, idx, shift, hmul):
        hmul = np.broadcast_to(hmul, (len(idx),))
        n = np.maximum(2, np.rint(self.h[idx] * hmul / VOX).astype(int))
        cx, cy, _, _ = self.centerline(idx, hmul)
        lx, ly = cx[:, -1] / VOX, cy[:, -1] / VOX
        bi = np.repeat(np.arange(len(idx)), n)
        k = np.arange(n.sum()) - np.repeat(np.cumsum(n) - n, n)
        t = k / np.maximum(1, (n[bi] - 1))
        ox = np.rint(lx[bi] * t ** 1.6).astype(int)
        oy = np.rint(ly[bi] * t ** 1.6).astype(int)
        gx = np.rint((self.x[idx][bi] + shift[0]) / VOX).astype(int) + ox
        gy = np.rint((self.y[idx][bi] + shift[1]) / VOX).astype(int) + oy
        gz = k + np.rint(self.z0[idx][bi] / VOX).astype(int)
        root, tip = self.root[self.tone[idx]][bi], np.clip(self.tip[self.tone[idx]] * self.jit[idx], 0, 1)[bi]
        col = root + (tip - root) * (t ** 0.85)[:, None]
        col = col * np.minimum(1.0, 0.6 + 0.4 * np.minimum(1.0, k / 2.5))[:, None]
        wa = self.wa[idx][bi]
        sx = np.where(np.abs(np.cos(wa)) >= np.abs(np.sin(wa)), np.sign(np.cos(wa)), 0).astype(int)
        sy = np.where(np.abs(np.cos(wa)) < np.abs(np.sin(wa)), np.sign(np.sin(wa)), 0).astype(int)
        parts = [(gx, gy, gz, col)]
        wide = (t < 0.92) & (n[bi] >= 5) if self.thick else (t < 0.4) & (n[bi] >= 5)
        parts.append((gx[wide] + sx[wide], gy[wide] + sy[wide], gz[wide], col[wide] * 0.9))
        if self.thick:  # 2 x 2 over most of the length
            w2 = (t < 0.7) & (n[bi] >= 5)
            parts.append((gx[w2] + 1, gy[w2] + 1, gz[w2], col[w2] * 0.82))
            parts.append((gx[w2] + sx[w2] + 1, gy[w2] + sy[w2] + 1, gz[w2], col[w2] * 0.8))
        hd = self.head[idx][bi] & (hmul[bi] > 0.8) & (k >= n[bi] - 1 - HEAD_LEN - 3) & (k <= n[bi] - 1 - 3)
        if hd.any():
            u = ((k[hd] - (n[bi][hd] - 1 - HEAD_LEN - 3)) / HEAD_LEN)[:, None]
            hc = (HEAD_LO + (HEAD_HI - HEAD_LO) * (0.35 + 0.65 * np.sin(np.clip(u, 0, 1) * math.pi))) * self.jit[idx][bi][hd]
            hx, hy, hz = gx[hd], gy[hd], gz[hd]
            parts = [p_ for p_ in (parts if False else [(gx[~hd], gy[~hd], gz[~hd], col[~hd]), (gx[wide & ~hd] + sx[wide & ~hd], gy[wide & ~hd] + sy[wide & ~hd], gz[wide & ~hd], col[wide & ~hd] * 0.9)])]
            wl = (t < 0.7) & (n[bi] >= 5) & ~hd
            parts += [(gx[wl] + 1, gy[wl] + 1, gz[wl], col[wl] * 0.82), (gx[wl] + sx[wl] + 1, gy[wl] + sy[wl] + 1, gz[wl], col[wl] * 0.8)] if self.thick else []
            for dx, dy in ((0, 0), (1, 0), (-1, 0), (0, 1), (0, -1), (1, 1), (1, -1), (-1, 1), (-1, -1)):
                parts.append((hx + dx, hy + dy, hz, np.clip(hc * (0.88 if (abs(dx) + abs(dy)) else 1.0), 0, 1)))
        return tuple(np.concatenate([p[i] for p in parts]) for i in range(4))


def clump_xy(rng, P, nc, lo, hi, spread):
    xs, ys = [], []
    for _ in range(nc):
        m = rng.randint(lo, hi)
        sp = rng.uniform(*spread)
        cx, cy = rng.uniform(0, P), rng.uniform(0, P)
        xs.append((cx + rng.normal(0, sp, m)) % P)
        ys.append((cy + rng.normal(0, sp, m)) % P)
    return np.concatenate(xs), np.concatenate(ys)


def make_reed(seed=7, nomoss=False):
    P = 2
    rng = np.random.RandomState(seed + 811)
    sx, sy = clump_xy(rng, P, 22 * P * P, 40, 80, (0.04, 0.09))
    stalks = Reed(rng, P, 0, (0.7, 1.25), 0.012, REED, k=(0.02, 0.22), th=(0.0, 0.07), xy=(sx, sy), tall=0.15, role="L")
    stalks.init_extra(rng, 0.09)
    lx, ly = clump_xy(rng, P, 10 * P * P, 10, 24, (0.07, 0.14))
    leaves = Reed(rng, P, 0, (0.35, 0.8), 0.012, REED, k=(0.5, 1.1), th=(0.05, 0.3), xy=(lx, ly), tall=0.0, role="L")
    leaves.init_extra(rng, 0.0, thick=False)
    moss = V5.Field(np.random.RandomState(seed + 812), P, 900 * P * P, (0.03, 0.10), 0.011, BLADE[:3], role="S")
    items = [stalks, leaves] if nomoss else [stalks, leaves, moss]  # (reeds in water carry no moss carpet)
    for f in items:
        f.noise = G.pfbm(f.x, f.y, P, seed + 5, (1.2, 2.5, 5), (1.0, 0.6, 0.35))
        f.gap = G.pfbm(f.x, f.y, P, seed + 9, (2.0, 4.0), (1.0, 0.7))
        f.tuft = np.random.RandomState(seed + 13).random(len(f.x))
    return dict(kind="reed", P=P, ring=0.45, diamond=False, build="B", items=items)


# --- floating sprites -----------------------------------------------------------------------------------------------------

PAD_LO, PAD_HI = lin("#2d7425"), lin("#5cb83c")
WEEDF = [lin(h) for h in ("#4f9a2c", "#74bb3a", "#92d048", "#5aa832")]


def pad_parts(radius, seed):
    """A lily pad: a one-voxel disc with a wedge cut out, a lighter rim and a darker centre vein."""
    rng = np.random.RandomState(seed)
    r = radius
    g = np.mgrid[-r - 1:r + 2, -r - 1:r + 2].reshape(2, -1)
    d = np.hypot(g[0], g[1])
    ang = np.arctan2(g[1], g[0])
    notch = rng.uniform(-math.pi, math.pi)
    da = np.abs((ang - notch + math.pi) % TAU - math.pi)
    m = (d <= r + 0.2 + rng.uniform(-0.3, 0.3, len(d)) * (d > r - 2)) & ~((da < 0.22) & (d > 1.5))
    x, y, dd = g[0][m], g[1][m], d[m]
    t = (dd / r)[:, None]
    col = PAD_LO + (PAD_HI - PAD_LO) * (0.25 + 0.75 * t) ** 1.2
    col = col * rng.uniform(0.93, 1.07, (len(x), 1))
    z = np.where(dd > r - 1.2, 1, 0)  # a raised lip
    return [(x, y, z, np.clip(col, 0, 1))]


def weed_blob(radius, seed, fill=0.6):
    rng = np.random.RandomState(seed)
    r = radius
    g = np.mgrid[-r:r + 1, -r:r + 1].reshape(2, -1)
    ang = np.arctan2(g[1], g[0])
    wob = 1.0 + 0.35 * np.sin(ang * 3 + rng.uniform(0, TAU)) + 0.2 * np.sin(ang * 5 + rng.uniform(0, TAU))
    d = np.hypot(g[0], g[1]) / (r * wob / 1.35)
    m = (d < 1.0) & (rng.random(len(d)) < fill * (1.25 - 0.6 * d))
    x, y = g[0][m], g[1][m]
    col = np.array(WEEDF)[rng.randint(0, len(WEEDF), len(x))] * rng.uniform(0.92, 1.08, (len(x), 1))
    z = (rng.random(len(x)) < 0.25).astype(int)
    return [(x, y, z, np.clip(col, 0, 1))]


def floaters(out_png, samples):
    tmp = out_png + ".tmp"
    os.makedirs(tmp, exist_ok=True)
    specs = [("pad", 11, 1), ("pad", 14, 2), ("pad", 17, 3), ("pad", 21, 4), ("weed", 14, 5), ("weed", 20, 6), ("weed", 27, 7), ("weed", 34, 8)]
    cells = []
    for q, (kind, r, seed) in enumerate(specs):
        C.reset()
        G._mats.clear()
        scene = bpy.context.scene
        scene.cycles.samples = samples
        cam = C.camera(round(128 * C.ART_SCALE), round(128 * C.ART_SCALE), base_from_bottom=round(32 * C.ART_SCALE), ss=2)
        cam.data.ortho_scale /= 2
        C.lights()
        parts = pad_parts(r, seed) if kind == "pad" else weed_blob(r, seed, 0.62)
        V, Cc, F = V5.vox_mesh(parts)
        o = G.build_obj("fl", V, Cc, F, G.mat(True), False)
        o.data.polygons.foreach_set("use_smooth", np.zeros(len(F), dtype=bool))
        path = os.path.join(tmp, f"f{q}.png")
        scene.render.filepath = path
        bpy.ops.render.render(write_still=True)
        C.save_rgba(C.downsample(C.load_rgba(path), 4), path)
        cells.append(C.load_rgba(path))
    C.save_rgba(np.concatenate(cells, axis=1), out_png)
    print("floaters", out_png, flush=True)


def main():
    argv = sys.argv[sys.argv.index("--") + 1:]
    out_dir = argv[0]
    os.makedirs(out_dir, exist_ok=True)
    arg = lambda k, d: next((a[len(k) + 3:] for a in argv if a.startswith(f"--{k}=")), d)  # noqa: E731
    samples = int(arg("samples", "12"))
    for kind in arg("kind", "turf").split(","):
        if kind == "floaters":
            floaters(os.path.join(out_dir, "v8_floaters.png"), samples)
            continue
        nomoss = "--nomoss=1" in argv  # reeds standing in water (files v8_wreed_*)
        W = make_reed(nomoss=nomoss) if kind == "reed" else make_low(kind)
        W["ring"] = float(arg("ring", W["ring"]))
        P = W["P"]
        ph = arg("phases", "all")
        phases = [(a, b) for a in range(P) for b in range(P)] if ph == "all" else [tuple(int(v) for v in s.split(",")) for s in ph.split(";")]
        for (i, j) in phases:
            if kind == "reed":
                for m in [int(v) for v in arg("slots", "0").split(",")]:
                    for half in ("back", "front"):
                        t = time.time()
                        name = f"v8_{'wreed' if nomoss else 'reed'}_s{m}_{i}_{j}_{half}.png"
                        V7.render(W, i, j, m, half, os.path.join(out_dir, name), samples)
                        print(f"v8 {name} {time.time() - t:.1f}s", flush=True)
            else:
                t = time.time()
                name = f"v8_{kind}_{i}_{j}.png"
                V6.render(W, i, j, os.path.join(out_dir, name), samples)
                print(f"v8 {name} {time.time() - t:.1f}s", flush=True)


main()
