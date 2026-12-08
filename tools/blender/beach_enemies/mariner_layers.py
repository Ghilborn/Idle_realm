"""Drowned Mariner as layers (owner decision 2026-12-08, option B): one shared BODY layer (body + lantern) and one
layer per WEAPON (anchor, harpoon). Stance, run and die share the body frames (the harpoon follows the anchor's arm
motion); each weapon has its own attack in the body layer: "swing" (anchor slam) and "stab" (harpoon thrust).

canvases(weapon) -> (body, weapon_only, combined), all on one grid (same origin and size):
  body      parts 1 (body) and 3 (lantern); the hole the anchor shank left through the fist is filled with hand
  weapon    part 2 only: the anchor, or the hero spear (weapon_models._build_spear_grid, unchanged art) through the fist
  combined  body + weapon, for the rig's weights (part 2 rides r_hand)
Build each mesh on its own (no faces culled where body and weapon touch) and lift the weapon mesh by
(k_min(weapon) - k_min(body)) voxels, since build_blender_mesh grounds each canvas at its own lowest voxel.
Needs Blender for the harpoon (weapon_models imports bpy)."""
import math, os, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); BL = os.path.dirname(HERE)
sys.path.insert(0, BL); sys.path.insert(0, HERE)
import build_mariner_glb as B
from hero_v6.sdf_core import VoxelCanvas, MAT_STEEL, MAT_GOLD, MAT_LEATHER, MAT_CLOTH, MAT_EMISSIVE
VOX = B.VOX; NPZ = B.NPZ
HARPOON_TILT = 25.0          # degrees tip-up the harpoon rests at in the hand (carried at the side); poses aim from here
PAD_FRONT, PAD_BACK = 122, 30  # grid voxels added in front of / behind the anchor model (room for the harpoon)
_cache = {}


def _load():
    if "base" in _cache:
        return _cache["base"]
    d = np.load(NPZ); occ = d["occ"].copy(); rgb = d["rgb"].copy(); mat = d["mat"].copy(); part = d["part"].copy()
    lo = d["origin"].astype(float); hv = float(d["hv"]); zmin = float(d["zmin"])
    x0, y0, z0 = lo + 0.5
    I, J, K = np.nonzero(occ & (part == 2)); mz = (K + z0) / hv + zmin
    sel = (mz > 0.0) & (mz < 0.06)
    grip = np.array([I[sel].mean(), J[sel].mean(), K[sel].mean()])
    # fill the fist: anchor voxels near the grip enclosed by hand voxels become hand (outside in), in a box round the grip
    r = int(0.07 * hv); g0 = np.maximum(np.rint(grip).astype(int) - r, 0); g1 = np.minimum(np.rint(grip).astype(int) + r + 1, occ.shape)
    box = tuple(slice(int(g0[a]), int(g1[a])) for a in range(3))
    so, sr, sm, sp = occ[box], rgb[box], mat[box], part[box]          # views: edits land in the full arrays
    gi, gj, gk = np.indices(so.shape); gc = grip - g0
    near = ((gi - gc[0]) ** 2 + (gj - gc[1]) ** 2 + (gk - gc[2]) ** 2) < (0.06 * hv) ** 2
    body = so & (sp != 2)
    filled = 0
    for _ in range(10):
        cand = so & (sp == 2) & near
        nb = np.zeros(so.shape, np.int8); col = np.zeros(sr.shape, np.float32)
        for ax in range(3):
            for sh in (1, -1):
                nb += np.roll(body, sh, ax); col += np.roll(sr * body[..., None], sh, ax)
        conv = cand & (nb >= 3)
        if not conv.any():
            break
        sr[conv] = col[conv] / nb[conv][:, None]; sp[conv] = 1; sm[conv] = MAT_CLOTH; body |= conv; filled += int(conv.sum())
    pad = ((0, 0), (PAD_FRONT, PAD_BACK), (0, 0))
    occ, mat, part = (np.pad(a, pad) for a in (occ, mat, part)); rgb = np.pad(rgb, pad + ((0, 0),))
    grip[1] += PAD_FRONT; y0 -= PAD_FRONT
    print("fist filled", filled, "grip model", np.round([(grip[0] + x0) / hv, (grip[1] + y0) / hv, (grip[2] + z0) / hv + zmin], 3))
    _cache["base"] = (occ, rgb, mat, part, (x0, y0, z0), grip)
    return _cache["base"]


def _canvas(occ, rgb, mat, part, org):
    cv = VoxelCanvas(nx=occ.shape[0], ny=occ.shape[1], nz=occ.shape[2], x0=org[0], y0=org[1], z0=org[2])
    cv.occ[:] = occ; cv.rgb[:] = rgb * occ[..., None]; cv.mat[:] = np.where(occ, mat, 0); cv.part[:] = np.where(occ, part, 0)
    return cv


def _harpoon(grip, shape, tilt_deg):
    """The hero spear, shaft along -y through the grip, blade upright, rotated tip-up by tilt_deg about x.
    Inverse-sampled (no holes). Spear voxel = mariner voxel (0.0076 hero units ~ 1/168), 0.9 of his height."""
    import weapon_models as W
    g = W._build_spear_grid()
    a, b, c = np.nonzero(g.mat > 0)
    X, Y, Z = a + g.x0, b + g.y0, c + g.z0                      # spear voxels, origin at its own grip
    t = math.radians(-tilt_deg); ct, st = math.cos(t), math.sin(t)
    dj = ct * (-Z) - st * Y; dk = st * (-Z) + ct * Y                # forward map, to size the box
    DI, DJ, DK = np.meshgrid(np.arange(X.min() - 1, X.max() + 2), np.arange(math.floor(dj.min()) - 1, math.ceil(dj.max()) + 2),
                             np.arange(math.floor(dk.min()) - 1, math.ceil(dk.max()) + 2), indexing="ij")
    Zs = -(ct * DJ + st * DK); Ys = -st * DJ + ct * DK               # inverse rotation back to spear axes
    ia = np.rint(DI - g.x0).astype(int); ib = np.rint(Ys - g.y0).astype(int); ic = np.rint(Zs - g.z0).astype(int)
    ok = (ia >= 0) & (ia < g.mat.shape[0]) & (ib >= 0) & (ib < g.mat.shape[1]) & (ic >= 0) & (ic < g.mat.shape[2])
    ok[ok] = g.mat[ia[ok], ib[ok], ic[ok]] > 0
    ti = np.rint(grip[0] + DI[ok]).astype(int); tj = np.rint(grip[1] + DJ[ok]).astype(int); tk = np.rint(grip[2] + DK[ok]).astype(int)
    sm = g.mat[ia[ok], ib[ok], ic[ok]]; srgb = g.rgb[ia[ok], ib[ok], ic[ok]]
    inb = (ti >= 0) & (ti < shape[0]) & (tj >= 0) & (tj < shape[1]) & (tk >= 0) & (tk < shape[2])
    assert inb.all(), f"harpoon leaves the grid {shape}: i {ti.min()}..{ti.max()} j {tj.min()}..{tj.max()} k {tk.min()}..{tk.max()}"
    mmap = np.full(16, MAT_STEEL, np.uint8)
    mmap[[W.M_GOLD]] = MAT_GOLD; mmap[[W.M_WOOD, W.M_LEATHER]] = MAT_LEATHER; mmap[[W.M_CLOTH]] = MAT_CLOTH
    mmap[[W.M_GEM_BLUE, W.M_GEM_PURPLE]] = MAT_EMISSIVE
    return ti, tj, tk, mmap[sm], srgb


def canvases(weapon: str):
    occ, rgb, mat, part, org, grip = _load()
    body = occ & (part != 2)
    if weapon == "anchor":
        wocc = occ & (part == 2); wmat = mat; wrgb = rgb
    elif weapon == "harpoon":
        ti, tj, tk, hm, hc = _harpoon(grip, occ.shape, HARPOON_TILT)
        keep = ~body[ti, tj, tk]                                    # the fist stays in front of the shaft
        wocc = np.zeros_like(occ); wmat = np.zeros_like(mat); wrgb = np.zeros_like(rgb)
        wocc[ti[keep], tj[keep], tk[keep]] = True; wmat[ti[keep], tj[keep], tk[keep]] = hm[keep]; wrgb[ti[keep], tj[keep], tk[keep]] = hc[keep]
        print("harpoon voxels", int(keep.sum()), "inside the fist", int((~keep).sum()))
    else:
        raise ValueError(weapon)
    wpart = np.where(wocc, 2, 0).astype(np.uint8)
    cb = _canvas(body, rgb, mat, part, org)
    cw = _canvas(wocc, wrgb, wmat, wpart, org)
    cocc = body | wocc
    cc = _canvas(cocc, np.where(wocc[..., None], wrgb, rgb), np.where(wocc, wmat, mat), np.where(wocc, 2, part), org)
    return cb, cw, cc
