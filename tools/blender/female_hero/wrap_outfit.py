"""Wrap the fitted outfit onto the female body: each garment is a SHELL grown outward from the body surface inside its own
region, so it can never sit inside the skin, plus the garment's own voxels where they stick out (pouches, laces, collar, boot fold).
blender -b --python tools/blender/female_hero/wrap_outfit.py -- <body label f500> <clothes label split500> <out label>
(plain python works too: it only needs numpy.)

Why a shell and not the fitted mesh: both outfit glbs are sheets of garments laid out FLAT. Box-fitting one onto the body
leaves the back of the garment inside the body (skin shows through the seat of the trousers and the shoulders go bare).
Growing the garment out from the body surface fixes that; `smooth` (dilate k+7, erode 7) fills the body's own creases so the
result reads as cloth rather than shrink-wrapped skin.

Colour is FLAT per dye zone, on purpose: the garments carry no colour of their own, and the game tints each zone per
character from data/looks.json. The zone array is carried through so the sheet render can write the alpha markers."""
import sys, os
import numpy as np

a = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
bl, cl, ol = a[0], a[1], a[2]
REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
D = os.path.join(REPO, "build", "mockups", "female_hero")
b = np.load(os.path.join(D, f"body_{bl}.npz"))
c = np.load(os.path.join(D, f"clothes_{cl}.npz"))
hv = float(b["hv"]); zmin = float(b["zmin"])

PAD = 10
lo_ = np.minimum(b["origin"], c["origin"]).astype(int)
hi_ = np.maximum(b["origin"] + b["occ"].shape, c["origin"] + c["occ"].shape).astype(int)
org = lo_ - PAD; shape = hi_ - lo_ + 2 * PAD
nx, ny, nz = shape


def embed(arr, o):
    out = np.zeros(tuple(shape) + arr.shape[3:], arr.dtype)
    d = np.array(o).astype(int) - org
    out[tuple(slice(d[i], d[i] + arr.shape[i]) for i in range(3))] = arr
    return out


B = embed(b["occ"], b["origin"])
CO = embed(c["occ"], c["origin"]); CP = embed(c["part"], c["origin"])
X = ((np.arange(nx) + org[0]) / hv)[:, None, None]
Y = ((np.arange(ny) + org[1]) / hv)[None, :, None]
Z = ((np.arange(nz) + org[2]) / hv + zmin)[None, None, :]
ax = np.abs(X) + 0 * Y + 0 * Z


def dilate(m, k):
    for _ in range(k):
        g = m.copy()
        g[1:] |= m[:-1]; g[:-1] |= m[1:]
        g[:, 1:] |= m[:, :-1]; g[:, :-1] |= m[:, 1:]
        g[:, :, 1:] |= m[:, :, :-1]; g[:, :, :-1] |= m[:, :, 1:]
        m = g
    return m


def erode(m, k):
    return ~dilate(~m, k)


def smooth(m, k, extra=7):
    """grow by k with the surface smoothed, so creases and wrinkles of the body under it are filled"""
    return erode(dilate(m, k + extra), extra)


NECK = 0.075            # half width of the neck opening (1 voxel at 1/500 is about 0.0023 glb units)


ARM = ax > 0.195                      # arms hang beside the body: |x| beyond the torso's half width
# part -> (shell thickness, z range, extra mask); the shirt is smoothed hard (SMOOTH below) so it reads as cloth,
# not as shrink-wrap over the ribs and stomach
SHELL = {
    2: (6, (0.055, 0.690), None),                       # shirt: up to the base of the neck, the opening cut out below
    3: (4, (-0.900, 0.175), None),                      # trousers
    4: (7, (0.095, 0.215), None),                       # belt band: thicker and on the waist, so the pouches ride the hip
    5: (2, (-0.950, -0.295), None),                     # boots: a THIN shell, so the glb's own laces and turned-over top stand proud of it
    6: (3, (0.000, 0.185), "arm"),                      # bracers
}
SLEEVE_Z = 0.165                                        # the sleeve runs UNDER the bracer top (0.185): abutting them left a lumpy double edge

regions = {}
SMOOTH = {2: 26, 3: 10, 5: 3}        # 36 bridged the bust and shoulder blades into hard plate-like facets           # the boots are barely smoothed: smoothing swallowed their laces and cuff                                 # how far the surface under each piece is smoothed before it is worn
for pid, (k, (z0, z1), extra) in SHELL.items():
    sh = smooth(B, k, SMOOTH.get(pid, 7)) & ~B & (Z >= z0) & (Z <= z1)
    if extra == "arm":
        sh &= ARM
    if pid == 2:
        sh &= ~(ARM & (Z < SLEEVE_Z))                   # the shirt stops at the rolled sleeve
        rad = np.sqrt((X + 0 * Y) ** 2 + (Y - 0.008) ** 2) + 0 * Z    # round the neck, not a slab across it; centred a little forward
        sh &= ~((rad < NECK * 0.58) & (Z > 0.645))      # neck opening: a small round placket, not a boat neck
        sh &= ~((rad < NECK * 0.80) & (Y < 0.0) & (Z > 0.625))  # a short placket slit at the front (wider cut opened a hole at the collarbone)
    if pid == 3:
        sh &= ~ARM                                      # trousers never climb the hanging hands
    regions[pid] = sh

# the garment's own voxels where they stand clear of the body: pouches and straps, boot laces and fold, collar and hem.
# Belt and boots keep theirs right down to the skin: their laces and the turned-over boot top hug the leg, and a 2-voxel
# standoff threw them away, leaving plain tubes.
STANDOFF = {4: 0, 5: 0}
detail = {}
for pid in SHELL:
    k = STANDOFF.get(pid, 2)
    own = CO & (CP == pid) & (~B if k == 0 else ~dilate(B, k))
    detail[pid] = own & ~regions[pid]          # the parts of it that stand proud of the shell: laces, the turned-over boot top, pouches
    regions[pid] |= own
    print("part %d shell %d  own %d  proud of the shell %d" % (pid, int(regions[pid].sum()), int(own.sum()), int(detail[pid].sum())))

# order: trousers under the shirt, belt over both, bracers and boots last
occ = np.zeros(shape, bool); part = np.zeros(shape, np.uint8)
for pid in (3, 2, 4, 6, 5):
    r = regions[pid] & ~occ if pid in (3,) else regions[pid]
    occ |= r; part[r] = pid

ZONE = {2: 0, 3: 1, 4: 2, 5: 2, 6: 2}
COL = {                                                 # preview colours only: the game dyes each zone per character
    2: (0.84, 0.80, 0.70),
    3: (0.37, 0.32, 0.27),
    4: (0.33, 0.22, 0.14),
    5: (0.29, 0.19, 0.12),
    6: (0.42, 0.29, 0.18),
}
DETAIL_WIDEN = {5: 1}
DETAIL_SHADE = {5: 0.45, 4: 0.80}                       # boot laces and cuff, belt straps and pouch seams
MAT = {2: 4, 3: 4, 4: 5, 5: 5, 6: 5}                    # MAT_CLOTH / MAT_LEATHER
rgb = np.zeros(tuple(shape) + (3,), np.float32)
mat = np.zeros(shape, np.uint8)
zone = np.full(shape, 255, np.uint8)
for pid in SHELL:
    m = part == pid
    if not m.any(): continue
    col = np.array(COL[pid], np.float32)
    rgb[m] = np.where(col <= 0.04045, col / 12.92, ((col + 0.055) / 1.055) ** 2.4)
    # Detail that stands proud of the shell is shaded DOWN within its own dye zone, not given a colour of its own: a flat
    # zone colour makes laces and the turned-over boot top invisible even though the geometry is there (measured: ~100k
    # boot voxels survive outside the body). The game's dye multiplies this, so the lacing stays darker once tinted.
    d = detail.get(pid)
    if d is not None and pid in DETAIL_SHADE:
        if pid in DETAIL_WIDEN:                 # a 1-voxel lace rung does not read at sprite size: thicken it
            d = dilate(d, DETAIL_WIDEN[pid]) & regions[pid]
        dm = d & m
        rgb[dm] = rgb[dm] * DETAIL_SHADE[pid]
        print("part %d shaded detail %d" % (pid, int(dm.sum())))
    mat[m] = MAT[pid]; zone[m] = ZONE[pid]
    print("part %d voxels %d" % (pid, int(m.sum())))

OUT = os.path.join(D, f"clothes_{ol}.npz")
np.savez_compressed(OUT, occ=occ, rgb=rgb, mat=mat, part=part, zone=zone, origin=org, zmin=zmin, hv=hv)
print("grid", tuple(shape), "cloth voxels", int(occ.sum()), "saved", OUT)
