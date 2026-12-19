"""The torch's flame as its own voxel layer `torch_flame` (owner 2026-12-18: torch held flame up; flame a separate zone,
not baked in the glb). Made at voxelising time by sprite_vox.py / sprite_vox_x.py for every item object that carries the
custom property `flame_top` (item-frame z of the rag head's top, set by make_torch_item_v2.py; the hidden procedural
`torch_placeholder` has none and gets no flame).

The flame always rises along WORLD up from the rag head (a flame does not tilt with the stick). 4 flicker variants
(height, lean, a side tongue) are cycled across an animation's frames: variant = pose index % 4.
sprite_render.py draws the layer emissive and writes the glow marker FLAME_ZONE = 249 into the alpha of its pixels
(the others are 247 hair, 248 skin, 252 leather/boots, 253 second dye, 254 main dye), so the game can keep it bright
at night or drop the layer to switch the flame off.
"""
import numpy as np
from mathutils import Vector

LAYER = "torch_flame"
FLAME_ZONE = 249
FLAME_LEN = 2.01825                 # owner 2026-12-19 (2nd pass): torch 30 % longer, 10 % wider: flame height x1.30, radius x1.10
FLAME_WID = 1.21
FLAME_SCALE = 1.25                 # owner 2026-12-19: torch 25 % bigger, the flame with it (make_torch_item_v2.py TORCH_SCALE)
SINK = 0.014 * FLAME_SCALE * FLAME_LEN                       # m the flame starts below the head's top, so it sits in the rag head
VARIANTS = (                       # height m, base radius m, lean m (at the tip), lean heading deg, tongue height m
    (0.118, 0.026, 0.010, 20, 0.060),
    (0.132, 0.024, 0.016, 110, 0.072),
    (0.106, 0.027, 0.006, 200, 0.050),
    (0.124, 0.025, 0.014, 290, 0.066),
)
COL = {"core": (255, 244, 170), "mid": (255, 200, 52), "outer": (255, 128, 20), "tip": (240, 78, 10)}


def flame_voxels(anchor, vpm, variant):
    """anchor: head top in voxel units. Returns (idx int32 (n,3), rgb uint8 (n,3))."""
    H, R, lean, hd, th = [x * (vpm * FLAME_SCALE * (FLAME_LEN if i in (0, 4) else FLAME_WID) if i != 3 else 1) for i, x in enumerate(VARIANTS[variant % 4])]
    ph = np.radians(hd)
    base = np.array(anchor, float) - np.array([0, 0, SINK * vpm])
    n = int(np.ceil(H + 2 * R + lean + 3))
    g = np.arange(-n, n + 1)
    X, Y, Z = np.meshgrid(g, g, np.arange(0, int(np.ceil(H)) + 3), indexing="ij")
    P = np.stack([X, Y, Z], -1).reshape(-1, 3).astype(float) + 0.5       # voxel centres relative to the base voxel
    off = base - np.floor(base)
    h = P[:, 2] - off[2]                                                  # height above the flame base
    u = np.clip(h / H, 0, 1.2)
    body_r = R * np.where(u < 0.18, 0.72 + 0.28 * (u / 0.18), np.clip(1 - ((u - 0.18) / 0.82) ** 0.85, 0, 1)) * (u <= 1.0)
    cx = lean * u ** 2 * np.cos(ph); cy = lean * u ** 2 * np.sin(ph)
    d = np.hypot(P[:, 0] - off[0] - cx, P[:, 1] - off[1] - cy)
    inside = (h >= 0) & (d <= body_r)
    # a thin side tongue (the flicker): a second narrower cone, leaning the other way
    ut = np.clip(h / th, 0, 1.0)
    tr = 0.45 * R * (1 - ut) * (h >= 0.25 * H) * (h <= th + 0.25 * H)
    tcx = -0.9 * R * np.cos(ph + 0.7) * (0.4 + 0.6 * ut); tcy = -0.9 * R * np.sin(ph + 0.7) * (0.4 + 0.6 * ut)
    dt = np.hypot(P[:, 0] - off[0] - tcx, P[:, 1] - off[1] - tcy)
    inside |= (dt <= tr) & (tr > 0.3)
    sel = inside
    rho = np.where(body_r[sel] > 0, d[sel] / np.maximum(body_r[sel], 1e-6), 1.0)
    uu = u[sel]
    rgb = np.empty((sel.sum(), 3), np.uint8)
    rgb[:] = COL["outer"]
    rgb[(rho < 0.7) & (uu < 0.85)] = COL["mid"]
    rgb[(rho < 0.42) & (uu < 0.55)] = COL["core"]
    rgb[uu > 0.78] = COL["tip"]
    rgb[(uu > 0.78) & (rho < 0.35) & (uu < 0.9)] = COL["mid"]
    idx = (P[sel] - 0.5).astype(int) + np.floor(base).astype(int)
    return idx.astype(np.int32), rgb


def add_flame(acc, o, dg, off, vpm, pose_i):
    """call after sampling item object `o`: adds the flame samples to `acc` (the sprite_vox layer accumulator) as
    layer torch_flame. Flame voxels are whole voxels, so they go in as samples at the voxel centres."""
    if "flame_top" not in o.keys():
        return False
    oe = o.evaluated_get(dg)
    w = oe.matrix_world @ Vector((0, 0, float(o["flame_top"])))
    anchor = (np.array([w.x, w.y, w.z]) - off) * vpm
    idx, rgb = flame_voxels(anchor, vpm, pose_i)
    acc.setdefault(LAYER, []).append((idx.astype(np.float32) + 0.5, rgb.astype(np.float32) / 255.0))
    return True


GAIN = 3.0
TINT = (1.08, 1.0, 0.86)


def brighten(col):
    """the glb's texture is nearly black in the lit sprite (median 0.12): lift it to a readable dark brown with grey iron
    bands (owner 2026-12-18). Call on the torch's sample colours (0..1) before accumulating."""
    return np.clip(col * GAIN * np.array(TINT, np.float32), 0, 1)


def fix_dark_shoulder(rig, C, Pp, col, off, vpm, radius=0.18, dark=0.30):
    """the body mesh has black interior texels in the armpit/shoulder socket that show as a dark gap when the arm is raised
    (owner 2026-12-18: 'black gap at the shoulder'): recolour dark samples within `radius` m of either shoulder joint with
    the mean of the nearby skin samples. Returns the new colour array."""
    out = col
    for side in ("Left", "Right"):
        pb = rig.pose.bones.get(C.PREFIX + side + "Arm")
        if pb is None:
            continue
        w = rig.matrix_world @ pb.head
        c = (np.array([w.x, w.y, w.z]) - off) * vpm
        near = np.linalg.norm(Pp - c, axis=1) < radius * vpm
        luma = col.mean(1)
        bad = near & (luma < dark)
        good = near & (luma > 0.30)
        if bad.any() and good.any():
            if out is col: out = col.copy()
            out[bad] = col[good].mean(0)
    return out
