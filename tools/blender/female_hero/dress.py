"""Dress the female body in the owner's OWN garment meshes: size each garment to clear the body, layer them, and hide the
skin underneath. Replaces the shell-wrap approach (wrap_outfit.py), which invented the garment shape from the body and
threw the modelled collar, placket, cuffs, pouches and laces away.
python dress.py <body label f500> <clothes label split500> <out label> [--nofit]   (needs only numpy)

--nofit skips the sizing and only layers and hides skin: use it for garments already fitted in MESH space by
fit_mesh.py, which is the right way round. The voxel sizing below is kept only for a quick look at a raw garment set;
it scales each z-slice independently and WILL shred a garment whose cross-section changes shape between slices.

Writes clothes_<out>.npz (the dressed garments) and body_<out>_skin.npz (the body with the covered skin removed).

Why each step:
  size   The garments are modelled the right SHAPE but came out too small when matched box-to-box against the body
         (measured: the shirt was a median 20 voxels too tight per slice). Each piece is scaled until it clears the body
         with EASE to spare in most slices. The 90th percentile, not the worst slice, so one tight spot cannot balloon
         the whole garment; the leftover tight spots are handled by hiding the skin.
         Scaling is per CONNECTED COMPONENT of each slice, never about the body's midline: a slice of the boots holds two
         boots and a slice of the shirt holds a torso and two sleeves, so a single centre would fling the pair apart
         (scaling the bracers about x=0 pushed them off the arms and out of the grid entirely).
  hide   Skin enclosed by a garment is deleted rather than the garment being inflated to cover it. This is what kills
         poke-through, and it is why no shell is needed.
  layer  Inner to outer: trousers, shirt, belt, bracers, boots. The belt is a real modelled belt with thickness, so once
         the shirt is sized correctly it sits ON the shirt instead of being swallowed by the hem.
"""
import sys, os
import math
import numpy as np

a = sys.argv[1:]
bl, cl, ol = a[0], a[1], a[2]
NOFIT = '--nofit' in a
D = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))), "build", "mockups", "female_hero")

b = np.load(os.path.join(D, f"body_{bl}.npz"))
c = np.load(os.path.join(D, f"clothes_{cl}.npz"))
hv = float(b["hv"]); zmin = float(b["zmin"])

EASE = 3                      # voxels of room between skin and garment
PCTL = 90                     # which slice decides the scale (not the worst one)
MAX_SCALE = 1.9
# part -> (id, layer order inner..outer); the sleeves of the shirt are part of the shirt
PARTS = {"trousers": 3, "shirt": 2, "belt": 4, "bracers": 6, "boots": 5, "laces": 7}
ORDER = ["trousers", "shirt", "belt", "bracers", "boots", "laces"]   # laces last: they lie on top of the shirt

PAD = 24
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
CP = embed(c["part"], c["origin"])


def fill_shell_holes(m, cap=4000):
    """Close holes in a garment's SHELL. The belt mesh came out of Meshy with genuine gaps, so no amount of thickening
    fills them - there is no surface there to thicken. A hole in a face shows up as a small empty island, fully
    enclosed by garment, in the slices taken across that face, so fill those. The open areas along the bottom edge
    survive untouched: they reach the slice border, so they are never enclosed. The cap keeps the body-sized interior
    of the band (also enclosed, but enormous) from being filled in."""
    out = m.copy(); added = 0
    for axis in (0, 1):
        for idx in range(m.shape[axis]):
            sl = m[idx] if axis == 0 else m[:, idx]
            if not sl.any(): continue
            lab, cnt = label2d(~sl)
            if cnt == 0: continue
            edge = set(lab[0]) | set(lab[-1]) | set(lab[:, 0]) | set(lab[:, -1])
            for c in range(1, cnt + 1):
                if c in edge: continue
                sel = lab == c
                n = int(sel.sum())
                if n > cap: continue
                added += n
                if axis == 0: out[idx] |= sel
                else: out[:, idx] |= sel
    print("belt shell holes filled:", added, "voxels")
    return out


def solidify_depth(m, label=""):
    """Close see-through in a piece that has no legitimate openings, such as a boot. Owner, 2026-12-10: the trousers
    were reading through gaps in the boot leather. Any cell with leather both in front of it and behind it (along the
    depth axis, and again across it) becomes leather, so no inner garment can show through the shaft from any side."""
    # DEPTH ONLY. Both boots share one mask, so bracketing across x instead fills the gap BETWEEN the legs.
    a = np.cumsum(m, 1) > 0
    b = np.flip(np.cumsum(np.flip(m, 1), 1), 1) > 0
    out = m | (a & b)
    print("%s solidified: %d voxels" % (label, int((out & ~m).sum())))
    return out


def solidify_band(m, band_vox=46):
    """Close what is left of the see-through in the belt BAND. A 3D flood fill would not catch these: they connect
    downward into the gaps between the hanging straps, so they are reachable from outside and are not cavities at all.
    Instead make the band solid through its depth - any cell with leather both in front of it and behind it becomes
    leather. Nothing can then read through the band, and the hanging straps below are left alone, so the legitimate
    glimpses of shirt and trouser between them survive."""
    ks = np.nonzero(m.any((0, 1)))[0]
    if not len(ks): return m
    z0 = ks.max() - band_vox
    band = np.zeros_like(m); band[:, :, z0:] = m[:, :, z0:]
    front = np.cumsum(band, 1) > 0                       # leather somewhere in front along the depth axis
    back = np.cumsum(band[:, ::-1], 1)[:, ::-1] > 0      # and somewhere behind
    solid = front & back
    solid[:, :, :z0] = False
    print("belt band solidified:", int((solid & ~m).sum()), "voxels")
    return m | solid


def erode3(m, k):
    return ~dilate3(~m, k)


def dilate3(m, k):
    for _ in range(k):
        g = m.copy()
        g[1:] |= m[:-1]; g[:-1] |= m[1:]
        g[:, 1:] |= m[:, :-1]; g[:, :-1] |= m[:, 1:]
        g[:, :, 1:] |= m[:, :, :-1]; g[:, :, :-1] |= m[:, :, 1:]
        m = g
    return m


def label2d(mask):
    """connected components of a 2D mask, 4-connected. Run-length + union-find; numpy has no labeller and scipy is not
    installed in Blender's python. Returns (labels, count) with labels 0 = empty."""
    nxl, nyl = mask.shape
    parent = [0]
    def find(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]; x = parent[x]
        return x
    def union(x, y):
        rx, ry = find(x), find(y)
        if rx != ry: parent[max(rx, ry)] = min(rx, ry)
    runs = []                       # per row: list of (y0, y1, label)
    for i in range(nxl):
        row = mask[i]
        if not row.any():
            runs.append([]); continue
        d = np.diff(row.astype(np.int8))
        st = list(np.nonzero(d == 1)[0] + 1); en = list(np.nonzero(d == -1)[0] + 1)
        if row[0]: st = [0] + st
        if row[-1]: en = en + [nyl]
        cur = []
        for y0, y1 in zip(st, en):
            parent.append(len(parent)); lab = len(parent) - 1
            if i:
                for py0, py1, plab in runs[i - 1]:
                    if py0 < y1 and y0 < py1: union(lab, plab)
            cur.append((y0, y1, lab))
        runs.append(cur)
    lab_img = np.zeros(mask.shape, np.int32)
    for i, cur in enumerate(runs):
        for y0, y1, lab in cur: lab_img[i, y0:y1] = find(lab)
    uniq = np.unique(lab_img); uniq = uniq[uniq > 0]
    remap = np.zeros(int(lab_img.max()) + 1, np.int32)
    remap[uniq] = np.arange(1, len(uniq) + 1)
    return remap[lab_img], len(uniq)


def half_extents(mask2d, cx, cy):
    """how far the mask reaches from (cx, cy) along -x, +x, -y, +y"""
    xi = np.nonzero(mask2d.any(1))[0]; yi = np.nonzero(mask2d.any(0))[0]
    if not len(xi) or not len(yi): return None
    return np.array([cx - xi.min(), xi.max() - cx, cy - yi.min(), yi.max() - cy], float)


def fill2d(mask2d):
    """the mask plus whatever it encloses"""
    free = ~mask2d
    reach = np.zeros_like(free)
    reach[0] |= free[0]; reach[-1] |= free[-1]; reach[:, 0] |= free[:, 0]; reach[:, -1] |= free[:, -1]
    while True:
        g = reach.copy()
        g[1:] |= reach[:-1]; g[:-1] |= reach[1:]
        g[:, 1:] |= reach[:, :-1]; g[:, :-1] |= reach[:, 1:]
        g &= free
        if g.sum() == reach.sum(): break
        reach = g
    return mask2d | (free & ~reach)


def fit_part(pid):
    """size one garment: per slice, per component, work out the scale that clears the body it covers, then apply the
    garment's own PCTL scale about each component's own centre."""
    g = CP == pid
    need = []
    comps = {}
    for k in range(nz):
        gs = g[:, :, k]
        if not gs.any(): continue
        bs = B[:, :, k]
        lab, n = label2d(gs)
        comps[k] = (lab, n)
        for ci in range(1, n + 1):
            cm = lab == ci
            xi = np.nonzero(cm.any(1))[0]; yi = np.nonzero(cm.any(0))[0]
            cx = (xi.min() + xi.max()) / 2.0; cy = (yi.min() + yi.max()) / 2.0
            # the body this component is responsible for: the skin it encloses, or failing that the skin in its own box
            inside = bs & fill2d(cm)
            if not inside.any():
                box = np.zeros_like(bs); box[xi.min():xi.max() + 1, yi.min():yi.max() + 1] = True
                inside = bs & box
            if not inside.any(): continue
            gh = half_extents(cm, cx, cy); bh = half_extents(inside, cx, cy)
            if gh is None or bh is None: continue
            ok = gh > 1.0
            if not ok.any(): continue
            need.append(np.max((bh[ok] + EASE) / gh[ok]))
    s = float(np.clip(np.percentile(need, PCTL), 1.0, MAX_SCALE)) if need else 1.0
    out = np.zeros_like(g)
    for k, (lab, n) in comps.items():
        for ci in range(1, n + 1):
            cm = lab == ci
            xi = np.nonzero(cm.any(1))[0]; yi = np.nonzero(cm.any(0))[0]
            cx = (xi.min() + xi.max()) / 2.0; cy = (yi.min() + yi.max()) / 2.0
            X = (np.arange(nx) - cx) / s + cx; Y = (np.arange(ny) - cy) / s + cy
            ix = np.clip(np.rint(X).astype(int), 0, nx - 1); iy = np.clip(np.rint(Y).astype(int), 0, ny - 1)
            sl = cm[ix][:, iy]
            sl &= ((X >= 0) & (X <= nx - 1))[:, None] & ((Y >= 0) & (Y <= ny - 1))[None, :]
            out[:, :, k] |= sl
    return out, s, len(need)


worn = {}
for name in ORDER:
    pid = PARTS[name]
    m, s, n = ((CP == pid), 1.0, 0) if NOFIT else fit_part(pid)
    worn[name] = m
    print("%-9s components %5d  scale %.3f  voxels %d -> %d" % (name, n, s, int((CP == pid).sum()), int(m.sum())), flush=True)

# The trouser legs are tucked INTO the tall boots, so BELOW THE BOOT CUFF no trouser should be visible at all.
# Dropping only what the boot's cross-section encloses was not enough: where the trouser leg is wider than the shaft
# it stood proud of the boot's edge, which is what the owner saw as the trousers showing through the boots.
if worn.get("boots") is not None and worn.get("trousers") is not None:
    bo = worn["boots"]; tr = worn["trousers"]
    bz = np.nonzero(bo.any((0, 1)))[0]
    if len(bz):
        # leave the trouser running a little way DOWN into the boot: cutting it exactly at the cuff left a thin gap
        # where the boot's top edge is uneven. The boot is outer, so the overlap is hidden, and the cuff is the
        # widest part of the shaft, so nothing of the trouser escapes it.
        top = max(bz.max() - 10, 0)
        cut = tr[:, :, :top]
        print("trouser legs tucked into the boots:", int(cut.sum()), "voxels below the boot cuff")
        tr[:, :, :top] = False

# A garment voxelised at a tight fit is only one or two voxels thick and has pinholes, and in a cell where the garment
# has no voxel the body wins: that is what put patches of skin and brown interior fill on the chest. Thicken each
# garment INWARD so the outer silhouette - the part you see - is unchanged and the fit stays tight.
THICKEN = 2
THICKEN_PART = {4: 3, 6: 1}                 # a bracer is thin leather: the default 2-voxel thickening made it bulky                       # the belt strap is thin: give it more radial depth, or it reads as shirt fabric and the hip stretches it into holes
if worn.get("belt") is not None:
    worn["belt"] = solidify_band(fill_shell_holes(worn["belt"]))
if worn.get("boots") is not None:
    bo = solidify_depth(fill_shell_holes(worn["boots"]), "boots")
    # Owner, 2026-12-10: notches still open on the shafts. Now that no trouser survives below the cuff they read as
    # dark holes straight to the background. A closing (dilate then erode) fills a notch of a few voxels without
    # changing the boot's shape anywhere it is already solid.
    worn["boots"] = erode3(dilate3(bo, 3), 3)
    print("boot notches closed:", int((worn["boots"] & ~bo).sum()), "voxels")

# Owner, 2026-12-10: skin still showing at the sternum, twice over. Measured at z 0.591: the shirt occupies y 178..182
# while the skin runs y 105..177 - the skin is entirely IN FRONT of the shirt, because the garment's V opening runs
# down that far and its front face simply has no geometry there. Neither extra ease nor solidifying between the
# shirt's own surfaces can close that, since there is no front surface to work from. So lay fabric over whatever
# torso skin is still exposed below the neckline, at the body's own front surface.
if worn.get("shirt") is not None:
    sh = worn["shirt"]
    kv = int((0.62 - zmin) * hv) - int(org[2])          # under the collar, so the V itself stays open
    gar_now = np.zeros_like(sh)
    for nm in worn:
        if worn[nm] is not None: gar_now |= worn[nm]
    ahead = np.cumsum(gar_now, 1) - gar_now             # garment in front of this cell
    exposed = B & (ahead == 0)
    exposed[:, :, kv:] = False
    # Only where the SHIRT itself is: without this the patch ran all the way down the body and drew cream fabric
    # over the legs and the boot toes, wherever a scrap of skin was exposed.
    cols = exposed.any(1) & sh.any(1)                   # (x, z) columns of the shirt that show bare skin
    if cols.any():
        has = B.any(1)
        first = np.argmax(B, 1)                         # the body's front-most voxel in each column
        yy = np.arange(sh.shape[1])[None, :, None]
        f = np.where(has, first, sh.shape[1])[:, None, :]
        patch = (yy >= f - 3) & (yy < f + 1) & cols[:, None, :]
        patch[:, :, kv:] = False
        print("shirt drawn over exposed torso skin:", int((patch & ~sh).sum()), "voxels")
        worn["shirt"] = sh | patch

# Owner, 2026-12-10, with a reference photo: a laced placket. The outfit glb has NO lace geometry - the V is simply
# an opening - so there is nothing to recolour and the cords are modelled here instead: two strands criss-crossing
# down the placket, each turning at the eyelet line, with the ends hanging knotted below. Their own part id, so the
# game dyes them with the leather zone rather than the shirt's cloth.
    sh2 = worn["shirt"]
    ktop = int((0.628 - zmin) * hv) - int(org[2])
    kbot = int((0.500 - zmin) * hv) - int(org[2])
    xs_ = np.nonzero(sh2[:, :, (ktop + kbot) // 2].any(1))[0]
    if len(xs_) and ktop > kbot:
        cx = int((xs_.min() + xs_.max()) / 2)
        half = max(3, int(0.040 * hv))                  # eyelet line, each side of centre
        lace = np.zeros_like(sh2)

        def cord(x_, k_, r=1, out=3):               # a thin cord: r=2 read as a strap
            col = np.nonzero(sh2[x_, :, k_])[0]
            if not len(col): return
            y0 = col.min()
            lace[max(0, x_ - r):x_ + r + 1, max(0, y0 - out):y0 + 2, k_] = True

        # A triangle wave, not a cosine: a cosine's x velocity drops to zero at each turn, so voxels pile up there and
        # the crossings came out as bulbous loops instead of straight diagonals.
        TURNS = 1.5                                  # 1.5 periods = three crossings, as in the owner's reference
        for k in range(kbot, ktop):
            t = (ktop - k) / float(ktop - kbot)
            off = int(round(half * (2.0 * abs(2.0 * ((t * TURNS) % 1.0) - 1.0) - 1.0)))
            cord(cx + off, k); cord(cx - off, k)
        # the two ends hang below the last eyelet and finish in a knot
        for i, sgn in ((0, -1), (1, 1)):
            x_ = cx + sgn * int(half * 0.55)
            for k in range(kbot - int(0.055 * hv), kbot):
                cord(x_ + int(round(2 * math.sin((kbot - k) / 9.0))), k)
            kk = kbot - int(0.055 * hv)
            cord(x_, kk, r=4, out=4); cord(x_, kk - 1, r=4, out=4); cord(x_, kk - 2, r=3, out=4)
        worn["laces"] = lace
        print("laces drawn:", int(lace.sum()), "voxels")

# layer: an outer garment wins where they overlap
occ = np.zeros(shape, bool); part = np.zeros(shape, np.uint8)
for name in ORDER:
    m = worn[name]
    # ORDER runs inner to outer, so a later garment MUST win the voxels it shares with an earlier one. Masking with
    # ~occ did the opposite - it let the shirt keep the cells the belt wanted, which is why the belt strap came out
    # linen-coloured and read as shirt fabric pinched between the pouches.
    grown = dilate3(m, THICKEN_PART.get(PARTS[name], THICKEN))
    occ |= grown; part[grown] = PARTS[name]

# hide the skin that a garment encloses, so nothing has to be inflated to cover it
skin = B.copy()
hidden = 0
for k in range(nz):
    gs = occ[:, :, k]
    if not gs.any(): continue
    # fill2d alone needs the garment's cross-section to be a CLOSED ring. The shirt's front placket and open collar
    # break the ring, so the covered chest was not detected and the body showed through the tight weave as brown
    # interior-fill patches. Add a bracket test: skin with garment on both sides along x AND along y is inside it.
    # Both axes, not either: at the open V the front has no garment, so the neckline still shows skin as it should.
    cx_l = np.cumsum(gs, 0) > 0; cx_r = np.cumsum(gs[::-1], 0)[::-1] > 0
    cy_l = np.cumsum(gs, 1) > 0; cy_r = np.cumsum(gs[:, ::-1], 1)[:, ::-1] > 0
    ins = fill2d(gs) | (cx_l & cx_r & cy_l & cy_r)
    drop = skin[:, :, k] & ins
    hidden += int(drop.sum())
    skin[:, :, k] &= ~drop
# the feet are inside the boots: a horizontal slice through the toes is not a closed ring, so the slice test above
# leaves them bare. Anywhere a boot stands in a column, the skin below that boot's top in the same column is inside it.
if worn.get("boots") is not None:
    bo = worn["boots"]
    bz = np.nonzero(bo.any((0, 1)))[0]
    if len(bz):
        # below the boot top there is nothing but boot: the trouser legs are tucked in, so any skin left down there is
        # the foot pushing out through the toe or the sole. Hiding by column alone missed it, because the toe reaches
        # past the boot's own footprint and those columns hold no boot at all.
        drop = skin.copy(); drop[:, :, bz.max() + 1:] = False
        hidden += int(drop.sum()); skin &= ~drop
        print("skin hidden below the boot tops:", int(drop.sum()))
print("skin hidden under the garments:", hidden, "of", int(B.sum()))

# The body wears underwear in the glb; under an open collar the white bra reads as a mistake. Repaint it as skin
# (it cannot simply be deleted: it is the body's surface there).
def skin_sample(skin_m, rgb_m, Z):
    """Lit skin to take the repaint tone from. The torso band used to be the sample, but now that the shirt is drawn
    over every exposed chest voxel there is no visible torso skin left and the percentile had nothing to work on."""
    for lo, hi in ((0.30, 0.60), (0.62, 0.95), (-0.95, 0.95)):
        v = rgb_m[skin_m & SKIN_LIKE & (Z > lo) & (Z < hi)]
        if len(v): return v
    return np.zeros((0, 3), np.float32)


ZONE = {2: 0, 3: 1, 4: 2, 5: 2, 6: 2, 7: 2}
COL = {2: (0.84, 0.80, 0.70), 3: (0.37, 0.32, 0.27), 4: (0.33, 0.22, 0.14), 5: (0.29, 0.19, 0.12), 6: (0.42, 0.29, 0.18), 7: (0.55, 0.36, 0.20)}
MAT = {2: 4, 3: 4, 4: 5, 5: 5, 6: 5, 7: 5}
rgb = np.zeros(tuple(shape) + (3,), np.float32); mat = np.zeros(shape, np.uint8); zone = np.full(shape, 255, np.uint8)
for pid in set(PARTS.values()):
    m = part == pid
    if not m.any(): continue
    col = np.array(COL[pid], np.float32)
    rgb[m] = np.where(col <= 0.04045, col / 12.92, ((col + 0.055) / 1.055) ** 2.4)
    mat[m] = MAT[pid]; zone[m] = ZONE[pid]

np.savez_compressed(os.path.join(D, f"clothes_{ol}.npz"), occ=occ, rgb=rgb, mat=mat, part=part, zone=zone, origin=org, zmin=zmin, hv=hv)
# the body with its covered skin removed, on the same frame
brgb = embed(b["rgb"], b["origin"]); bmat = embed(b["mat"], b["origin"])
Zb = ((np.arange(nz) + org[2]) / hv + zmin)[None, None, :]
# voxelise_body_f.py paints every non-surface body voxel a flat brown (0.4, 0.28, 0.22 in sRGB). Any place a garment
# leaks shows that brown, which reads as dirt. Repaint it a skin tone so a leak is barely visible.
# real skin is both red-over-blue AND bright; the interior fill is red-over-blue but dark, and passed the old test
SKIN_LIKE = (brgb[..., 0] >= 1.4 * brgb[..., 2]) & (brgb.mean(-1) > 0.25)
fill_lin = np.array([((v + 0.055) / 1.055) ** 2.4 for v in (0.4, 0.28, 0.22)], np.float32)
inner = skin & (np.abs(brgb - fill_lin).max(-1) < 1e-4)
lum = brgb.mean(-1); sat = brgb.max(-1) - brgb.min(-1)
# whiteness, not saturation: the bra is near-grey (red close to blue) while skin is strongly red over blue
undies = skin & (brgb[..., 0] < 1.25 * brgb[..., 2]) & (lum > 0.08) & (Zb > -0.10) & (Zb < 0.82)   # the bra sits at z 0.45..0.81; a band stopping at 0.45 missed all of it
if inner.any():
    lit0 = skin_sample(skin, brgb, Zb)
    if len(lit0): brgb[inner] = np.percentile(lit0, 70, axis=0)
    print("brown interior fill repainted as skin:", int(inner.sum()), "voxels")
if undies.any():
    # a LIT skin tone: the median over all torso skin is dragged dark by shadowed voxels and repainted the bra brown
    lit = skin_sample(skin, brgb, Zb)
    if len(lit):
        brgb[undies] = np.percentile(lit, 75, axis=0)
    print("underwear repainted as skin:", int(undies.sum()), "voxels")
np.savez_compressed(os.path.join(D, f"body_{ol}_skin.npz"), occ=skin, rgb=brgb, mat=bmat, part=skin.astype(np.uint8), origin=org, zmin=zmin, hv=hv)
print("garment voxels", int(occ.sum()), "saved", f"clothes_{ol}.npz", "and", f"body_{ol}_skin.npz")
