"""Mine kit: reusable generators for the redesigned mine interior (mock-up stage).

Everything here builds GEOMETRY from numpy arrays in one go (never one object per voxel):
  * cell_mask_field   - set of world cells -> smooth signed-distance field (positive inside)
  * cave_height       - wall/floor height field from that field (strata ledges, bulges, flutes,
                        back walls tall, front walls cut low with a flat dark-topped rim)
  * grid_mesh         - heightfield -> Blender mesh (surface quantised to 1/168 unit in height)
  * surface_of_revolution / stalagmite / crystal_cluster / timber_support / torch / minecart /
    rubble / voxelize (Remesh BLOCKS at ~1/168)
  * cave_material, wood_material, crystal_material
Frame: local coords (u right on screen, v away from the camera, z up); the scene parents the
local objects to an empty turned 45 degrees about Z (see mine_v2_mockup.py).
"""
import math
import os
import sys

import bpy
import mathutils
import numpy as np

sys.path.append(os.path.dirname(__file__))
import common as C  # noqa: E402

VOX = 1.0 / 168.0  # owner decision: twice as fine as the ground (1/84)
V3 = mathutils.Vector


# --- numpy noise -------------------------------------------------------------------------

def _lattice(seed):
    return np.random.RandomState(seed).rand(256, 256).astype(np.float32)


def vnoise(x, y, seed=0):
    """Smooth value noise in [0,1] at lattice spacing 1."""
    t = _lattice(seed)
    xi = np.floor(x).astype(np.int64)
    yi = np.floor(y).astype(np.int64)
    fx = (x - xi).astype(np.float32)
    fy = (y - yi).astype(np.float32)
    fx = fx * fx * (3 - 2 * fx)
    fy = fy * fy * (3 - 2 * fy)
    x0, x1 = xi & 255, (xi + 1) & 255
    y0, y1 = yi & 255, (yi + 1) & 255
    a = t[x0, y0] * (1 - fx) + t[x1, y0] * fx
    b = t[x0, y1] * (1 - fx) + t[x1, y1] * fx
    return a * (1 - fy) + b * fy


PERIOD = None  # when set (in units), fbm repeats exactly every PERIOD in x and y (torus noise for the dual-grid wall pieces)


def pnoise(x, y, n, seed=0):
    """Smooth value noise in [0,1] whose lattice wraps after n cells (n lattice cells per period)."""
    t = _lattice(seed)
    xi = np.floor(x).astype(np.int64)
    yi = np.floor(y).astype(np.int64)
    fx = (x - xi).astype(np.float32)
    fy = (y - yi).astype(np.float32)
    fx = fx * fx * (3 - 2 * fx)
    fy = fy * fy * (3 - 2 * fy)
    x0, x1 = xi % n, (xi + 1) % n
    y0, y1 = yi % n, (yi + 1) % n
    a = t[x0, y0] * (1 - fx) + t[x1, y0] * fx
    b = t[x0, y1] * (1 - fx) + t[x1, y1] * fx
    return a * (1 - fy) + b * fy


def _pfbm(x, y, scale, octaves, seed, gain):
    tot = np.zeros_like(x, dtype=np.float32)
    amp, norm, f = 1.0, 0.0, 1.0 / scale
    for i in range(octaves):
        n = max(2, int(round(PERIOD * f)))
        fe = n / PERIOD
        tot += amp * (pnoise(x * fe, y * fe, n, seed + i * 31) * 2 - 1)
        norm += amp
        amp *= gain
        f *= 2.03
    return tot / norm


def fbm(x, y, scale, octaves=4, seed=0, gain=0.5):
    """Fractal noise in [-1, 1]; `scale` = size of the biggest feature in units."""
    if PERIOD:
        return _pfbm(x, y, scale, octaves, seed, gain)
    tot = np.zeros_like(x, dtype=np.float32)
    amp, norm, f = 1.0, 0.0, 1.0 / scale
    for i in range(octaves):
        tot += amp * (vnoise(x * f + 17.3 * i, y * f + 5.1 * i, seed + i * 31) * 2 - 1)
        norm += amp
        amp *= gain
        f *= 2.03
    return tot / norm


def smoothstep(a, b, x):
    t = np.clip((x - a) / (b - a), 0.0, 1.0)
    return t * t * (3 - 2 * t)


# --- cells -> smooth field ----------------------------------------------------------------

class CellField:
    """Signed distance (units, positive inside) to the smoothed outline of a set of world cells.
    The outline follows a blurred version of the mask, so it never shows cell diamonds."""

    def __init__(self, cells, res=8, sigma=0.9, pad=4.0):
        xs = [c[0] for c in cells]
        ys = [c[1] for c in cells]
        self.res = res
        self.x0, self.y0 = min(xs) - pad, min(ys) - pad
        w = int((max(xs) - min(xs) + 1 + 2 * pad) * res)
        h = int((max(ys) - min(ys) + 1 + 2 * pad) * res)
        gx = (np.arange(w) + 0.5) / res + self.x0
        gy = (np.arange(h) + 0.5) / res + self.y0
        mask = np.zeros((w, h), np.float32)
        for (cx, cy) in cells:  # a cell covers [cx-.5, cx+.5]
            i0, i1 = int((cx - 0.5 - self.x0) * res), int((cx + 0.5 - self.x0) * res)
            j0, j1 = int((cy - 0.5 - self.y0) * res), int((cy + 0.5 - self.y0) * res)
            mask[i0:i1, j0:j1] = 1.0
        k = int(sigma * res * 3)
        kern = np.exp(-0.5 * (np.arange(-k, k + 1) / (sigma * res)) ** 2)
        kern /= kern.sum()
        for ax in (0, 1):
            mask = np.apply_along_axis(lambda a: np.convolve(a, kern, mode="same"), ax, mask)
        inside = mask > 0.5
        # boundary pixels, brute-force distance (coarse grid, a few hundred boundary points)
        pad_in = np.pad(inside, 1, mode="edge")
        nb = (pad_in[:-2, 1:-1] != inside) | (pad_in[2:, 1:-1] != inside) | \
             (pad_in[1:-1, :-2] != inside) | (pad_in[1:-1, 2:] != inside)
        bi, bj = np.nonzero(nb)
        bx = gx[bi]
        by = gy[bj]
        X, Y = np.meshgrid(gx, gy, indexing="ij")
        d = np.full(X.shape, 1e9, np.float32)
        for s in range(0, len(bx), 64):
            dx = X[..., None] - bx[None, None, s:s + 64]
            dy = Y[..., None] - by[None, None, s:s + 64]
            d = np.minimum(d, np.sqrt(dx * dx + dy * dy).min(axis=-1))
        self.sd = np.where(inside, d, -d).astype(np.float32)

    def sample(self, x, y):
        fx = (x - self.x0) * self.res - 0.5
        fy = (y - self.y0) * self.res - 0.5
        w, h = self.sd.shape
        fx = np.clip(fx, 0, w - 1.001)
        fy = np.clip(fy, 0, h - 1.001)
        i, j = fx.astype(np.int64), fy.astype(np.int64)
        tx, ty = fx - i, fy - j
        s = self.sd
        return (s[i, j] * (1 - tx) * (1 - ty) + s[i + 1, j] * tx * (1 - ty)
                + s[i, j + 1] * (1 - tx) * ty + s[i + 1, j + 1] * tx * ty)


# --- the cave height field ----------------------------------------------------------------

def _hash(a):
    return (np.sin(a * 12.9898 + 78.233) * 43758.5453) % 1.0


def cave_height(U, V, sd, wb, H_back, H_front=0.42, seed=3, rim_back=0.9, rim_front=0.35,
                centre=(0.0, 0.0), radii=(4.0, 8.0), Hbump=None, along=None, warp=1.0):
    """Height field for walls + floor, cave style: stacked drip columns (flowstone drapery) down the
    faces, strata shelves broken into blocks by fractures, chipped edges, broken front rim.
    U, V: local grids; sd: signed distance (inside +); wb: 0 (front) .. 1 (back) weight."""
    sdn = (sd + warp * (0.42 * fbm(U, V, 2.4, 3, seed) + 0.16 * fbm(U, V, 0.9, 3, seed + 5) + 0.06 * fbm(U, V, 0.40, 3, seed + 9)))
    ang = np.arctan2((V - centre[1]) / radii[1], (U - centre[0]) / radii[0])
    s_arc = ang * 5.5  # distance along the wall, about
    flute = fbm(U, V, 0.30, 2, seed + 4)
    flute2 = fbm(U, V, 0.75, 2, seed + 6)
    chip = fbm(U, V, 0.22, 3, seed + 8)
    chip2 = fbm(U, V, 0.10, 2, seed + 18)
    crack = 1.0 - 2.0 * np.abs(fbm(U, V, 0.45, 2, seed + 16))
    # drip columns: vertical ridges along the face (constant along the wall's height)
    if along is not None:  # dual-grid pieces: two stripe sets in world position (period-safe), gated by noise
        g = smoothstep(-0.25, 0.25, fbm(U, V, 1.5, 2, seed + 33))
        wp = 1.6 * fbm(U, V, 1.3, 2, seed + 30)
        col = g * np.maximum(np.sin((3.0 * U + 1.5 * V + wp) * 2 * np.pi), 0.0) ** 1.4 + (1 - g) * np.maximum(np.sin((1.5 * U - 3.0 * V + wp) * 2 * np.pi), 0.0) ** 1.4
        col2 = g * np.maximum(np.sin((6.0 * U + 3.0 * V + wp) * 2 * np.pi + 1.0), 0.0) ** 2 + (1 - g) * np.maximum(np.sin((3.0 * U - 6.0 * V + wp) * 2 * np.pi + 1.0), 0.0) ** 2
    else:
        ph = s_arc / 0.30 + 1.6 * fbm(U, V, 1.3, 2, seed + 30)
        col = np.maximum(np.sin(ph * 2 * np.pi), 0.0) ** 1.4
        col2 = np.maximum(np.sin(ph * 2 * np.pi * 2.3 + 1.0), 0.0) ** 2
    lenm = smoothstep(0.0, 0.8, 0.45 + 0.9 * fbm(U, V, 1.1, 2, seed + 31))
    drape = (0.75 * col + 0.35 * col2) * lenm
    e = np.maximum(-sdn, 0.0)
    ramp_f = smoothstep(0.02, 0.22, e)
    ka, kd = (1.9, 0.4) if along is not None else (1.0, 1.0)   # dual-grid pieces: rougher chips and fractures, softer drip columns (they read as planks)
    e = np.maximum(e + (ka * (0.05 * flute + 0.08 * flute2 + 0.06 * chip + 0.03 * chip2 - 0.06 * crack) - kd * 0.17 * drape) * ramp_f, 0.0)
    nz = fbm(U, V, 3.5, 3, seed + 2) * 0.5 + 0.5
    H = (H_back * wb + H_front * (1 - wb)) * (0.78 + 0.42 * nz)
    if Hbump is not None:
        H = H + Hbump
    w = 0.30 + 0.30 * (fbm(U, V, 1.7, 2, seed + 7) * 0.5 + 0.5)
    s0 = np.clip(e / w, 0, 1)
    z0 = H * (1 - (1 - s0) ** 2.4)
    step = (0.15 + 0.07 * (fbm(U, V, 4.0, 2, seed + 11) * 0.5 + 0.5)) * (0.7 + 0.8 * (fbm(U, V, 1.5, 2, seed + 12) * 0.5 + 0.5))
    if along is not None:
        blk = _hash(np.mod(np.floor(6.0 * U + 3.0 * V), 6) + 3.1 * np.floor(z0 / 0.6)) - 0.5
    else:
        blk = _hash(np.floor(s_arc / 0.42) + 3.1 * np.floor(z0 / 0.6)) - 0.5   # fracture blocks: each shifts its strata
    t = z0 / step + 0.9 * fbm(U, V, 0.9, 3, seed + 14) + 1.4 * blk
    fr = t - np.floor(t)
    riser = smoothstep(0.45 + 0.3 * (fbm(U, V, 0.7, 2, seed + 15) * 0.5 + 0.5), 1.0, fr)
    k = 0.85 * smoothstep(0.02, 0.15, z0)
    zq = (np.floor(t) + riser - 0.9 * fbm(U, V, 0.9, 3, seed + 14) - 1.4 * blk) * step
    z = z0 * (1 - k) + np.minimum(zq, H) * k
    z += 0.035 * fbm(U, V, 0.20, 3, seed + 13) * smoothstep(0.0, 0.1, z)
    fw = 1 - wb
    rimw = w + rim_front + (rim_back - rim_front) * wb + fw * 0.22 * fbm(U, V, 0.5, 2, seed + 40)
    over = e - rimw
    drop = smoothstep(0.0, 0.2, over)
    blocky = _hash(np.mod(np.floor(U / 0.25), 8) * 1.7 + np.mod(np.floor(V / 0.25), 8) * 3.3) if along is not None else _hash(np.floor(U / 0.30) * 1.7 + np.floor(V / 0.30) * 3.3)
    plateau = H + 0.10 * fbm(U, V, 1.2, 3, seed + 21) + fw * ((0.10 if along is not None else 0.30) * (blocky - 0.45) + 0.08 * chip)   # (pieces: low rims without the square blocks)
    z = np.where(e >= w, plateau, z)
    z = z - drop * (H + 1.6)
    floorw = smoothstep(0.0, 0.12, sdn)
    rim = fw * ((e >= w * 0.9) & (over < 0.05)).astype(np.float32)
    return dict(void=drop.astype(np.float32), z=z.astype(np.float32), floorw=floorw.astype(np.float32), rim=rim,
                e=e, sdn=sdn, w=w, H=H)


def quantise(z, step=VOX):
    return np.round(z / step) * step


# --- meshes from arrays -----------------------------------------------------------------------

def mesh_from_arrays(name, verts, faces, smooth=True, attrs=None, collection=None):
    me = bpy.data.meshes.new(name)
    nv, nf = len(verts), len(faces)
    me.vertices.add(nv)
    me.vertices.foreach_set("co", np.ascontiguousarray(verts, np.float32).ravel())
    k = faces.shape[1]
    me.loops.add(nf * k)
    me.loops.foreach_set("vertex_index", np.ascontiguousarray(faces, np.int32).ravel())
    me.polygons.add(nf)
    me.polygons.foreach_set("loop_start", np.arange(nf, dtype=np.int32) * k)
    me.update(calc_edges=True)
    if smooth:
        me.polygons.foreach_set("use_smooth", np.ones(nf, dtype=bool))
    for an, arr in (attrs or {}).items():
        at = me.attributes.new(an, "FLOAT", "POINT")
        at.data.foreach_set("value", np.ascontiguousarray(arr, np.float32).ravel())
    ob = bpy.data.objects.new(name, me)
    (collection or bpy.context.scene.collection).objects.link(ob)
    return ob


def grid_mesh(name, z, u0, v0, step, attrs=None):
    """Height field z[i, j] at (u0 + i*step, v0 + j*step) -> quad mesh."""
    nu, nv = z.shape
    U = u0 + np.arange(nu, dtype=np.float32) * step
    Vv = v0 + np.arange(nv, dtype=np.float32) * step
    verts = np.stack(np.broadcast_arrays(U[:, None], Vv[None, :], z), axis=-1).reshape(-1, 3)
    idx = np.arange(nu * nv).reshape(nu, nv)
    faces = np.stack([idx[:-1, :-1], idx[1:, :-1], idx[1:, 1:], idx[:-1, 1:]], axis=-1).reshape(-1, 4)
    a2 = {k: v.reshape(-1) for k, v in (attrs or {}).items()}
    return mesh_from_arrays(name, verts, faces, True, a2)


def surface_of_revolution(name, radius_fn, height, rings=120, segs=28, seed=0, base=(0, 0, 0), wobble=0.12):
    """Lathe a profile r(t) (t 0 at the foot .. 1 at the tip) with angular noise."""
    t = np.linspace(0, 1, rings)[:, None]
    a = np.linspace(0, 2 * np.pi, segs, endpoint=False)[None, :]
    rs = np.random.RandomState(seed)
    ph = rs.rand(4) * 6.28
    ang_noise = 1 + wobble * (np.sin(3 * a + ph[0] + 5 * t) + 0.6 * np.sin(5 * a + ph[1] - 7 * t))
    # chips: stepped ledges every few cm
    r = radius_fn(t) * ang_noise
    x = r * np.cos(a)
    y = r * np.sin(a)
    z = np.broadcast_to(t * height, x.shape)
    verts = np.stack([x + base[0], y + base[1], z + base[2]], axis=-1).reshape(-1, 3)
    idx = np.arange(rings * segs).reshape(rings, segs)
    nxt = np.roll(idx, -1, axis=1)
    faces = np.stack([idx[:-1], nxt[:-1], nxt[1:], idx[1:]], axis=-1).reshape(-1, 4)
    return mesh_from_arrays(name, verts.astype(np.float32), faces, False)


def revolve_parts(base, height, rfn, rings=40, segs=14, seed=0, wobble=0.12, lean=(0.0, 0.0)):
    """Surface of revolution as (verts, faces); height < 0 hangs downward; lean = (du, dv) offset of the tip."""
    t = np.linspace(0, 1, rings)[:, None]
    a = np.linspace(0, 2 * np.pi, segs, endpoint=False)[None, :]
    rs = np.random.RandomState(seed)
    ph = rs.rand(2) * 6.28
    r = rfn(t) * (1 + wobble * (np.sin(3 * a + ph[0] + 5 * t) + 0.6 * np.sin(5 * a + ph[1] - 7 * t)))
    x = r * np.cos(a) + base[0] + lean[0] * t
    y = r * np.sin(a) + base[1] + lean[1] * t
    z = np.broadcast_to(base[2] + t * height, x.shape)
    verts = np.stack([x, y, z], -1).reshape(-1, 3).astype(np.float32)
    idx = np.arange(rings * segs).reshape(rings, segs)
    nxt = np.roll(idx, -1, axis=1)
    faces = np.stack([idx[:-1], nxt[:-1], nxt[1:], idx[1:]], -1).reshape(-1, 4).astype(np.int32)
    return verts, faces


def stalactite_parts(top, length, radius, seed, lean=(0.0, 0.0)):
    return revolve_parts(top, -length, lambda t: radius * (1 - t) ** 0.85 * (0.85 + 0.15 * np.cos(9 * t + seed)) + 0.004,
                         rings=int(length / 0.03) + 6, segs=12, seed=seed, wobble=0.16, lean=lean)


def cyl_parts(center, radius, length, axis_rot, segs=14):
    """Cylinder along the local x axis turned by axis_rot about z (a wheel when short and fat)."""
    a = np.linspace(0, 2 * np.pi, segs, endpoint=False)
    c, s = math.cos(axis_rot), math.sin(axis_rot)
    ring = []
    for xs in (-length / 2, length / 2):
        for ang in a:
            lx, ly, lz = xs, math.cos(ang) * radius, math.sin(ang) * radius
            ring.append((center[0] + lx * c - ly * s, center[1] + lx * s + ly * c, center[2] + lz))
    v = np.array(ring, np.float32)
    f = []
    for i in range(segs):
        j = (i + 1) % segs
        f.append([i, j, segs + j, segs + i])
    for i in range(1, segs - 1):
        f.append([0, i, i + 1, i + 1])
        f.append([segs, segs + i + 1, segs + i, segs + i])
    return v, np.array(f, np.int32)


def rails(name, pts, mat_rail, mat_sleeper, gauge=0.5, spacing=0.3):
    """Two thin iron rails on wooden sleepers along a 3D polyline (Nx3 array, local coords)."""
    pts = np.asarray(pts, np.float32)
    seg = np.diff(pts, axis=0)
    seglen = np.hypot(seg[:, 0], seg[:, 1])
    cum = np.concatenate([[0], np.cumsum(seglen)])
    tang = np.gradient(pts[:, :2], axis=0)
    tang /= np.maximum(np.hypot(tang[:, 0], tang[:, 1]), 1e-6)[:, None]
    nrm = np.stack([-tang[:, 1], tang[:, 0]], 1)
    parts_r = []
    n = len(pts)
    for sgn in (-1, 1):
        o = pts[:, :2] + nrm * sgn * gauge / 2
        hw, hz = 0.022, 0.05
        corners = []
        for side in (-1, 1):
            q = o + nrm * (side * hw)
            corners.append(np.stack([q[:, 0], q[:, 1], pts[:, 2] + 0.03], 1))
            corners.append(np.stack([q[:, 0], q[:, 1], pts[:, 2] + 0.03 + hz], 1))
        vv = np.stack(corners, 1).reshape(-1, 3)
        fs = []
        for i in range(n - 1):
            b0, b1 = i * 4, (i + 1) * 4
            fs += [[b0 + 1, b0 + 3, b1 + 3, b1 + 1], [b0, b0 + 1, b1 + 1, b1], [b0 + 2, b1 + 2, b1 + 3, b0 + 3]]
        parts_r.append((vv.astype(np.float32), np.array(fs, np.int32)))
    rail_ob = _merge(name + "_rails", parts_r, mat_rail)
    parts_s = []
    d = 0.1
    rs = np.random.RandomState(5)
    while d < cum[-1] - 0.05:
        i = int(min(np.searchsorted(cum, d) - 1, len(seglen) - 1))
        f = (d - cum[i]) / max(seglen[i], 1e-6)
        p = pts[i] + (pts[i + 1] - pts[i]) * f
        ang = math.atan2(tang[i][1], tang[i][0]) + (rs.rand() - 0.5) * 0.08
        # box long along local y; rot_z turns it so its long axis lies across the track
        parts_s.append(chipped_box((p[0], p[1], p[2] + 0.025), (0.09, gauge + 0.28, 0.05), ang, int(d * 100), 3, 0.004))
        d += spacing
    sl_ob = _merge(name + "_sleepers", parts_s, mat_sleeper)
    return [rail_ob, sl_ob]


def voxelize(obj, vox=VOX):
    """Replace obj's mesh with a Remesh BLOCKS version at about `vox` unit voxels."""
    dims = max(obj.dimensions)
    depth = int(max(3, min(10, round(math.log2(max(dims, 1e-3) / vox)))))
    m = obj.modifiers.new("vox", "REMESH")
    m.mode = "BLOCKS"
    m.octree_depth = depth
    m.scale = 0.99
    m.use_remove_disconnected = False
    dg = bpy.context.evaluated_depsgraph_get()
    new = bpy.data.meshes.new_from_object(obj.evaluated_get(dg))
    obj.modifiers.remove(m)
    old = obj.data
    obj.data = new
    bpy.data.meshes.remove(old)
    return obj


def stalagmite(name, base, height, radius, seed, vox=True, mat=None):
    def prof(t):
        # layered pillar: stepped bands, fat foot, tapering shaft, 1-voxel tip
        band = np.tanh(3.5 * np.sin(t * 2 * np.pi * (6 + seed % 4) + seed)) * 0.09
        return radius * ((1 - t) ** 0.95 * (0.80 + 0.20 * np.cos(5 * t + seed)) * (1.0 + band)) + 0.004
    ob = surface_of_revolution(name, prof, height, rings=int(height / 0.02) + 8, segs=36, seed=seed, base=base, wobble=0.14)
    if vox:
        voxelize(ob)
    if mat:
        C.assign(ob, mat)
    return ob


def _merge(name, parts, mat=None):
    """Join numpy (verts, faces) parts into one object."""
    vs, fs, off = [], [], 0
    for v, f in parts:
        vs.append(v)
        fs.append(f + off)
        off += len(v)
    ob = mesh_from_arrays(name, np.concatenate(vs).astype(np.float32), np.concatenate(fs).astype(np.int32), False)
    if mat:
        C.assign(ob, mat)
    return ob


def _box(center, size, rot_z=0.0, taper=0.0, tilt=(0, 0), jitter=0.0, rs=None):
    """Box as (verts, quad faces). taper shrinks the top; tilt=(dx,dy) leans the top."""
    sx, sy, sz = size
    base = np.array([[-1, -1, -1], [1, -1, -1], [1, 1, -1], [-1, 1, -1],
                     [-1, -1, 1], [1, -1, 1], [1, 1, 1], [-1, 1, 1]], np.float32)
    v = base * 0.5 * np.array([sx, sy, sz], np.float32)
    top = v[:, 2] > 0
    v[top, 0] = v[top, 0] * (1 - taper) + tilt[0]
    v[top, 1] = v[top, 1] * (1 - taper) + tilt[1]
    if jitter and rs is not None:
        v += (rs.rand(*v.shape).astype(np.float32) - 0.5) * jitter
    c, s = math.cos(rot_z), math.sin(rot_z)
    x = v[:, 0] * c - v[:, 1] * s
    y = v[:, 0] * s + v[:, 1] * c
    v = np.stack([x, y, v[:, 2]], 1) + np.array(center, np.float32)
    f = np.array([[0, 3, 2, 1], [4, 5, 6, 7], [0, 1, 5, 4], [1, 2, 6, 5], [2, 3, 7, 6], [3, 0, 4, 7]], np.int32)
    return v, f


def _subdivide_quads(v, f, n):
    """Split every quad into n x n smaller ones (so a displacement can chip the surface)."""
    nv, nf = [], []
    off = 0
    g = np.linspace(0, 1, n + 1)
    for q in f:
        p = v[q]
        pts = []
        for a in g:
            for b in g:
                pts.append(p[0] * (1 - a) * (1 - b) + p[1] * a * (1 - b) + p[2] * a * b + p[3] * (1 - a) * b)
        nv.append(np.array(pts))
        ix = np.arange((n + 1) ** 2).reshape(n + 1, n + 1) + off
        nf.append(np.stack([ix[:-1, :-1], ix[1:, :-1], ix[1:, 1:], ix[:-1, 1:]], -1).reshape(-1, 4))
        off += (n + 1) ** 2
    return np.concatenate(nv).astype(np.float32), np.concatenate(nf).astype(np.int32)


def chipped_box(center, size, rot_z=0.0, seed=0, sub=10, chip=0.012, taper=0.0, tilt=(0, 0)):
    rs = np.random.RandomState(seed)
    v, f = _box(center, size, rot_z, taper, tilt)
    v, f = _subdivide_quads(v, f, sub)
    # weld duplicates so chips don't open cracks
    key = np.round(v * 2000).astype(np.int64)
    _, inv = np.unique(key, axis=0, return_inverse=True)
    inv = inv.ravel()
    nvert = inv.max() + 1
    acc = np.zeros((nvert, 3), np.float32)
    acc[inv] = v
    nz = (rs.rand(nvert, 3).astype(np.float32) - 0.5) * 2 * chip
    return acc + nz, inv[f].astype(np.int32)


def timber_support(name, u, v, width=1.6, height=2.0, rot_z=0.0, seed=0, mat=None, with_planks=True, pw=0.17):
    """Two posts and a beam (a portal frame), chipped, slightly leaning. Local (u,v) at the foot;
    rot_z turns it so the opening faces the camera along v. Returns (object, top-of-post points)."""
    rs = np.random.RandomState(seed)
    c, s = math.cos(rot_z), math.sin(rot_z)

    def at(du, dv=0.0, z=0.0):
        return (u + du * c - dv * s, v + du * s + dv * c, z)

    parts = []
    for sgn in (-1, 1):
        lean = (rs.rand() - 0.5) * 0.04
        px, py, pz = at(sgn * width / 2)
        parts.append(chipped_box((px, py, height / 2), (pw, pw, height), rot_z, seed + sgn + 5, 8, 0.008, 0.06, (lean, 0)))
    bx, by, bz = at(0, 0, height + 0.08)
    parts.append(chipped_box((bx, by, bz), (width + 0.5, pw * 1.2, pw * 1.2), rot_z, seed + 11, 14, 0.008))
    if with_planks:  # cross brace / short planks resting on the beam
        for k in range(3):
            qx, qy, qz = at(-width / 2 + 0.2 + k * width / 3.0, 0.16, height + 0.22)
            parts.append(chipped_box((qx, qy, qz), (0.16, 0.5, 0.05), rot_z + 0.05 * (k - 1), seed + 20 + k, 4, 0.006))
    ob = _merge(name, parts, mat)
    return ob


def torch(name, pos, mat_wood, mat_flame, h=0.55):
    """A small wall/post torch: handle, wrap, flame (emissive). Returns (objects, flame position)."""
    x, y, z = pos
    stick = _merge(name + "_stick", [chipped_box((x, y, z + h / 2), (0.05, 0.05, h), 0, 3, 4, 0.004, 0.2)], mat_wood)
    # flame: a stacked, tapering voxel-ish teardrop
    parts = []
    for i, (r, hh) in enumerate([(0.055, 0.06), (0.045, 0.06), (0.032, 0.06), (0.018, 0.05)]):
        parts.append(_box((x, y, z + h + 0.03 + i * 0.055), (r * 2, r * 2, hh), i * 0.4))
    fl = _merge(name + "_flame", parts, mat_flame)
    return [stick, fl], (x, y, z + h + 0.12)


def crystal_cluster(name, base, seed, n=6, size=0.28, mat=None):
    rs = np.random.RandomState(seed)
    parts = []
    for i in range(n):
        h = size * (0.9 + rs.rand() * 1.1) * (1.3 if i == 0 else 1.0)
        r = size * (0.085 + rs.rand() * 0.05)
        ang = rs.rand() * 6.28
        lean = (rs.rand() * 0.6) * (0 if i == 0 else 1)
        dirx, diry = math.cos(ang), math.sin(ang)
        off = (0, 0) if i == 0 else (math.cos(ang + 0.5) * size * 0.35, math.sin(ang + 0.5) * size * 0.35)
        seg = 6
        a = np.linspace(0, 2 * np.pi, seg, endpoint=False)
        ring = np.stack([np.cos(a) * r, np.sin(a) * r, np.zeros(seg)], 1)
        top = np.stack([np.cos(a) * r * 0.85, np.sin(a) * r * 0.85, np.full(seg, h * 0.78)], 1)
        tip = np.array([[0, 0, h]])
        v = np.concatenate([ring, top, tip]).astype(np.float32)
        v[:, 0] += v[:, 2] * lean * dirx
        v[:, 1] += v[:, 2] * lean * diry
        v += np.array([base[0] + off[0], base[1] + off[1], base[2]], np.float32)
        f = []
        for k in range(seg):
            k2 = (k + 1) % seg
            f.append([k, k2, seg + k2, seg + k])
            f.append([seg + k, seg + k2, 2 * seg, 2 * seg])  # degenerate quad = triangle
        parts.append((v, np.array(f, np.int32)))
    ob = _merge(name, parts, mat)
    return ob


def crystal_prisms(name, base, seed, n=4, size=0.3, mat=None, up=(0.0, 0.0, 1.0)):
    """Slender faceted crystal prisms (hexagonal shaft, pointed tip of 3 facets), clustered and leaning out; flat shaded.
    The earlier crystal_cluster read as grass tufts (thin, round, many): these are few, thicker at the foot, sharp-edged."""
    rs = np.random.RandomState(seed)
    parts = []
    for i in range(n):
        h = size * (1.0 + rs.rand() * 0.9) * (1.25 if i == 0 else 0.85)
        r = size * (0.075 + rs.rand() * 0.04) * (1.2 if i == 0 else 1.0)
        ang = rs.rand() * 6.28
        lean = 0.0 if i == 0 else 0.25 + rs.rand() * 0.35
        off = (0.0, 0.0) if i == 0 else (math.cos(ang) * size * 0.28, math.sin(ang) * size * 0.28)
        seg = 6
        a = np.linspace(0, 2 * np.pi, seg, endpoint=False) + rs.rand()
        foot = np.stack([np.cos(a) * r, np.sin(a) * r, np.zeros(seg)], 1)
        mid = np.stack([np.cos(a) * r * 0.95, np.sin(a) * r * 0.95, np.full(seg, h * 0.72)], 1)
        sh = np.stack([np.cos(a[::2]) * r * 0.35, np.sin(a[::2]) * r * 0.35, np.full(3, h * 0.9)], 1)
        tip = np.array([[r * 0.05, 0.0, h]])
        v = np.concatenate([foot, mid, sh, tip]).astype(np.float32)
        v[:, 0] += v[:, 2] * lean * math.cos(ang)
        v[:, 1] += v[:, 2] * lean * math.sin(ang)
        v += np.array([base[0] + off[0], base[1] + off[1], base[2]], np.float32)
        f = []
        for k in range(seg):
            k2 = (k + 1) % seg
            f.append([k, k2, seg + k2, seg + k])
        # mid ring -> 3 shoulder points (hex to triangle) -> tip
        for k in range(seg):
            k2 = (k + 1) % seg
            s_ = 2 * seg + (k // 2) % 3
            s2 = 2 * seg + ((k2 // 2) % 3 if k2 != 0 else 0)
            f.append([seg + k, seg + k2, s2, s_])
        for k in range(3):
            f.append([2 * seg + k, 2 * seg + (k + 1) % 3, 2 * seg + 3, 2 * seg + 3])
        parts.append((v, np.array(f, np.int32)))
    ob = _merge(name, parts, mat)
    for p_ in ob.data.polygons:
        p_.use_smooth = False
    return ob


def rubble(name, pts, sizes, seed, mat, subdiv=1, round_=False):
    """Many rocks in one mesh: squashed, jittered icospheres at the given points (x, y, z).
    round_: finer sphere, little jitter, smooth shading (boulders and pebbles)."""
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=subdiv, radius=1.0)
    proto = bpy.context.active_object
    pv = np.array([v.co[:] for v in proto.data.vertices], np.float32)
    pf = np.array([[*p.vertices] for p in proto.data.polygons], np.int32)
    bpy.data.objects.remove(proto)
    rs = np.random.RandomState(seed)
    parts = []
    for (x, y, z), sz in zip(pts, sizes):
        jit = 1 + (rs.rand(len(pv), 1).astype(np.float32) - 0.5) * (0.22 if round_ else 0.55)
        sc = np.array([1.0 + rs.rand() * 0.5, 1.0 + rs.rand() * 0.5, 0.5 + rs.rand() * 0.35], np.float32) * sz
        a = rs.rand() * 6.28
        c, s = math.cos(a), math.sin(a)
        v = pv * jit * sc
        v = np.stack([v[:, 0] * c - v[:, 1] * s, v[:, 0] * s + v[:, 1] * c, v[:, 2]], 1)
        v[:, 2] = np.maximum(v[:, 2], -sz * 0.25)
        v += np.array([x, y, z + sz * 0.22], np.float32)
        parts.append((v, pf))
    ob = _merge(name, parts, mat)
    for p in ob.data.polygons:
        p.use_smooth = bool(round_)
    return ob


def minecart(name, pos, rot_z, mat_wood, mat_iron, mat_ore, mat_ore2=None):
    """Planked cart (gaps between boards), iron bands, four wheels, a heap of ore."""
    x, y, z = pos
    c, s = math.cos(rot_z), math.sin(rot_z)

    def at(du, dv, zz):
        return (x + du * c - dv * s, y + du * s + dv * c, z + zz)

    pw_, pi_ = [], []
    L, Wd = 0.95, 0.62
    pw_.append(chipped_box(at(0, 0, 0.26), (Wd, L, 0.05), rot_z, 31, 6, 0.004))
    for sgn in (-1, 1):
        for k in range(4):  # side planks with gaps
            zz = 0.31 + k * 0.095
            fl = 0.05 * (k + 1) / 4
            pw_.append(chipped_box(at(sgn * (Wd / 2 + fl), 0, zz), (0.035, L, 0.08), rot_z, 32 + k + sgn, 5, 0.004))
            pw_.append(chipped_box(at(0, sgn * (L / 2 + fl * 0.2), zz), (Wd, 0.035, 0.08), rot_z, 40 + k + sgn, 5, 0.004))
    for sgn in (-1, 1):
        for sg2 in (-1, 1):
            pi_.append(chipped_box(at(sgn * (Wd / 2 + 0.03), sg2 * (L / 2 + 0.01), 0.46), (0.05, 0.05, 0.42), rot_z, 50, 3, 0.002))
    for zz in (0.33, 0.62):
        pi_.append(chipped_box(at(0, 0, zz), (Wd + 0.13, L + 0.05, 0.028), rot_z, 44, 6, 0.003))
    for sgn in (-1, 1):
        for sg2 in (-1, 1):
            pi_.append(cyl_parts(at(sgn * (Wd / 2 + 0.07), sg2 * 0.3, 0.12), 0.115, 0.05, rot_z, 14))
    for sg2 in (-1, 1):
        pi_.append(chipped_box(at(0, sg2 * 0.3, 0.12), (Wd + 0.14, 0.035, 0.035), rot_z, 46, 3, 0.002))
    a = _merge(name + "_wood", pw_, mat_wood)
    b = _merge(name + "_iron", pi_, mat_iron)
    rs = np.random.RandomState(7)
    pts = [at(rs.uniform(-0.22, 0.22), rs.uniform(-0.34, 0.34), 0.5 + rs.rand() * 0.06) for _ in range(20)]
    ore = rubble(name + "_ore", pts, [0.07 + rs.rand() * 0.06 for _ in pts], 8, mat_ore, 1)
    out = [a, b, ore]
    if mat_ore2 is not None:
        pts2 = [at(rs.uniform(-0.2, 0.2), rs.uniform(-0.3, 0.3), 0.55 + rs.rand() * 0.05) for _ in range(9)]
        out.append(rubble(name + "_ore2", pts2, [0.06 + rs.rand() * 0.05 for _ in pts2], 9, mat_ore2, 1))
    return out


# --- materials ----------------------------------------------------------------------------------

def _math(nt, op, a=None, b=None, c=None, clamp=False):
    n = nt.nodes.new("ShaderNodeMath")
    n.operation = op
    n.use_clamp = clamp
    for i, v in enumerate((a, b, c)):
        if v is None:
            continue
        if isinstance(v, (int, float)):
            n.inputs[i].default_value = v
        else:
            nt.links.new(v, n.inputs[i])
    return n.outputs[0]


def cave_material(name="cave_rock", seed=3, veins=True):
    """Rock + dirt floor in one shader. Needs point attributes `floorw`, `rim`, `path` on the mesh.
    Colour varies only within warm umber / grey-brown (no moss)."""
    mat, nt, bsdf = C._nodes(name)
    tc = nt.nodes.new("ShaderNodeTexCoord")
    obj = tc.outputs["Object"]
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(obj, sep.inputs["Vector"])
    z = sep.outputs["Z"]

    def noise(scale, detail, rough=0.6, off=0.0):
        n = nt.nodes.new("ShaderNodeTexNoise")
        n.inputs["Scale"].default_value = scale
        n.inputs["Detail"].default_value = detail
        n.inputs["Roughness"].default_value = rough
        mp = nt.nodes.new("ShaderNodeMapping")
        mp.inputs["Location"].default_value = (off * 3.1 + seed, off * 1.7, off * 2.3)
        nt.links.new(obj, mp.inputs["Vector"])
        nt.links.new(mp.outputs["Vector"], n.inputs["Vector"])
        return n.outputs["Fac"]

    big = noise(1.3, 5, 0.6, 0)
    mid = noise(7.0, 4, 0.6, 1)
    fine = noise(34.0, 2, 0.5, 2)
    cool = noise(0.8, 2, 0.5, 3)
    # strata: sine of height distorted by noise
    st = _math(nt, "MULTIPLY_ADD", z, 23.0, _math(nt, "MULTIPLY", big, 14.0))
    st = _math(nt, "SINE", st)
    st = _math(nt, "MULTIPLY_ADD", st, 0.5, 0.5)
    fac = _math(nt, "MULTIPLY", big, 0.40)
    fac = _math(nt, "MULTIPLY_ADD", st, 0.12, fac)
    fac = _math(nt, "MULTIPLY_ADD", mid, 0.18, fac)
    fac = _math(nt, "MULTIPLY_ADD", fine, 0.16, fac)
    warm = C._ramp(nt, [(0.0, "#3a2b1f"), (0.30, "#634a36"), (0.6, "#8b6c4f"), (0.85, "#a98a67"), (1.0, "#c1a07c")], fac)
    grey = C._ramp(nt, [(0.0, "#3b342e"), (0.35, "#655a50"), (0.7, "#8d8073"), (1.0, "#a99c8c")], fac)
    mixc = nt.nodes.new("ShaderNodeMix")
    mixc.data_type = "RGBA"
    nt.links.new(_math(nt, "MULTIPLY", cool, 1.0, None, True), mixc.inputs["Factor"])
    nt.links.new(warm.outputs["Color"], mixc.inputs["A"])
    nt.links.new(grey.outputs["Color"], mixc.inputs["B"])
    rock = mixc.outputs["Result"]
    # dirt floor
    dfac = _math(nt, "MULTIPLY_ADD", fine, 0.35, _math(nt, "MULTIPLY", mid, 0.65))
    dirt = C._ramp(nt, [(0.0, "#2d2016"), (0.45, "#4d3624"), (0.8, "#6e4f33"), (1.0, "#86613d")], dfac)
    at_f = nt.nodes.new("ShaderNodeAttribute")
    at_f.attribute_name = "floorw"
    ragged = _math(nt, "MULTIPLY_ADD", fine, 0.5, _math(nt, "MULTIPLY", at_f.outputs["Fac"], 1.0))
    ragged = _math(nt, "SUBTRACT", ragged, 0.25)
    rmap = nt.nodes.new("ShaderNodeMapRange")
    rmap.inputs["From Min"].default_value = 0.42
    rmap.inputs["From Max"].default_value = 0.62
    nt.links.new(ragged, rmap.inputs["Value"])
    mf = nt.nodes.new("ShaderNodeMix")
    mf.data_type = "RGBA"
    nt.links.new(rmap.outputs["Result"], mf.inputs["Factor"])
    nt.links.new(rock, mf.inputs["A"])
    nt.links.new(dirt.outputs["Color"], mf.inputs["B"])
    col = mf.outputs["Result"]
    # trodden cart track
    at_p = nt.nodes.new("ShaderNodeAttribute")
    at_p.attribute_name = "path"
    pm = nt.nodes.new("ShaderNodeMapRange")
    pm.inputs["From Min"].default_value = 0.35
    pm.inputs["From Max"].default_value = 0.6
    pf = _math(nt, "MULTIPLY_ADD", fine, 0.35, _math(nt, "MULTIPLY", at_p.outputs["Fac"], 0.85))
    nt.links.new(pf, pm.inputs["Value"])
    track = C._ramp(nt, [(0.0, "#6a4a2c"), (0.5, "#8d6a40"), (1.0, "#a58052")], dfac)
    mp2 = nt.nodes.new("ShaderNodeMix")
    mp2.data_type = "RGBA"
    nt.links.new(pm.outputs["Result"], mp2.inputs["Factor"])
    nt.links.new(col, mp2.inputs["A"])
    nt.links.new(track.outputs["Color"], mp2.inputs["B"])
    col = mp2.outputs["Result"]
    # ore veins in the wall (thin bands inside patches), pale teal
    if veins:
        vn = noise(2.2, 3, 0.5, 5)
        band = _math(nt, "ABSOLUTE", _math(nt, "SUBTRACT", vn, 0.5))
        vm = nt.nodes.new("ShaderNodeMapRange")
        vm.inputs["From Min"].default_value = 0.014
        vm.inputs["From Max"].default_value = 0.006
        nt.links.new(band, vm.inputs["Value"])
        gate = nt.nodes.new("ShaderNodeMapRange")
        gate.inputs["From Min"].default_value = 0.60
        gate.inputs["From Max"].default_value = 0.70
        nt.links.new(noise(0.9, 2, 0.5, 6), gate.inputs["Value"])
        wallw = _math(nt, "SUBTRACT", 1.0, rmap.outputs["Result"])
        vmask = _math(nt, "MULTIPLY", _math(nt, "MULTIPLY", vm.outputs["Result"], gate.outputs["Result"]), wallw)
        vcol = nt.nodes.new("ShaderNodeMix")
        vcol.data_type = "RGBA"
        nt.links.new(vmask, vcol.inputs["Factor"])
        nt.links.new(col, vcol.inputs["A"])
        vcol.inputs["B"].default_value = (*C.hex_rgb("#a4623a"), 1.0)
        col = vcol.outputs["Result"]
    # dark cut top of the low front rim
    at_r = nt.nodes.new("ShaderNodeAttribute")
    at_r.attribute_name = "rim"
    geo = nt.nodes.new("ShaderNodeNewGeometry")
    sepn = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(geo.outputs["Normal"], sepn.inputs["Vector"])
    topf = nt.nodes.new("ShaderNodeMapRange")
    topf.inputs["From Min"].default_value = 0.75
    topf.inputs["From Max"].default_value = 0.95
    nt.links.new(sepn.outputs["Z"], topf.inputs["Value"])
    cut = _math(nt, "MULTIPLY", at_r.outputs["Fac"], topf.outputs["Result"])
    dk = nt.nodes.new("ShaderNodeMix")
    dk.data_type = "RGBA"
    nt.links.new(cut, dk.inputs["Factor"])
    nt.links.new(col, dk.inputs["A"])
    dk.inputs["B"].default_value = (*C.hex_rgb("#17110d"), 1.0)
    col = dk.outputs["Result"]
    at_ft = nt.nodes.new("ShaderNodeAttribute")
    at_ft.attribute_name = "foot"
    at_dk = nt.nodes.new("ShaderNodeAttribute")
    at_dk.attribute_name = "dark"
    dfac2 = _math(nt, "MAXIMUM", _math(nt, "MULTIPLY", at_ft.outputs["Fac"], 0.6), at_dk.outputs["Fac"], None, True)
    dk2 = nt.nodes.new("ShaderNodeMix")
    dk2.data_type = "RGBA"
    nt.links.new(dfac2, dk2.inputs["Factor"])
    nt.links.new(col, dk2.inputs["A"])
    dk2.inputs["B"].default_value = (0.01, 0.008, 0.006, 1)
    col = dk2.outputs["Result"]
    # below ground level: fades to black (the void outside the cave)
    vf = nt.nodes.new("ShaderNodeMapRange")
    vf.inputs["From Min"].default_value = -2.2
    vf.inputs["From Max"].default_value = -0.1
    vf.inputs["To Min"].default_value = 0.4
    nt.links.new(z, vf.inputs["Value"])
    at_v = nt.nodes.new("ShaderNodeAttribute")
    at_v.attribute_name = "void"
    # deeper = darker (sloping tunnel), void outside the cave = black
    dcol = nt.nodes.new("ShaderNodeMix")
    dcol.data_type = "RGBA"
    dcol.blend_type = "MULTIPLY"
    dcol.inputs["Factor"].default_value = 1.0
    nt.links.new(col, dcol.inputs["A"])
    nt.links.new(vf.outputs["Result"], dcol.inputs["B"])
    col = dcol.outputs["Result"]
    vd = nt.nodes.new("ShaderNodeMix")
    vd.data_type = "RGBA"
    nt.links.new(_math(nt, "MULTIPLY", at_v.outputs["Fac"], 1.0, None, True), vd.inputs["Factor"])
    nt.links.new(col, vd.inputs["A"])
    vd.inputs["B"].default_value = (0, 0, 0, 1)
    nt.links.new(vd.outputs["Result"], bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = 0.92
    if "Specular IOR Level" in bsdf.inputs:
        nt.links.new(_math(nt, "MULTIPLY", _math(nt, "SUBTRACT", 1.0, at_v.outputs["Fac"]), 0.15), bsdf.inputs["Specular IOR Level"])
    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.55
    bump.inputs["Distance"].default_value = 0.02
    nt.links.new(_math(nt, "MULTIPLY_ADD", fine, 0.5, _math(nt, "MULTIPLY", mid, 0.5)), bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    return mat


def wood_material(name="timber", dark=False):
    cols = [(0.0, "#1d130b"), (0.5, "#3a2819"), (1.0, "#5a4129")] if not dark else \
           [(0.0, "#150d07"), (0.5, "#2a1c11"), (1.0, "#43301e")]
    return C.noise_material(name, cols, scale=14.0, detail=4.0, roughness=0.9, bump=0.5, seed=2.0,
                            fine_scale=60.0, fine_mix=0.4)


def iron_material(name="iron"):
    return C.flat_material(name, "#2b2a2b", 0.55)


def crystal_material(name="crystal"):
    mat, nt, bsdf = C._nodes(name)
    bsdf.inputs["Base Color"].default_value = (*C.hex_rgb("#8fd6c8"), 1.0)
    bsdf.inputs["Roughness"].default_value = 0.25
    bsdf.inputs["Emission Color"].default_value = (*C.hex_rgb("#59c7a6"), 1.0)
    bsdf.inputs["Emission Strength"].default_value = 0.22
    return mat


def flame_material(name="flame", strength=14.0):
    mat, nt, bsdf = C._nodes(name)
    bsdf.inputs["Base Color"].default_value = (1.0, 0.55, 0.15, 1.0)
    bsdf.inputs["Emission Color"].default_value = (1.0, 0.55, 0.16, 1.0)
    bsdf.inputs["Emission Strength"].default_value = strength
    return mat


def copper_ore_material(name="ore"):
    mat, nt, bsdf = C._nodes(name)
    bsdf.inputs["Base Color"].default_value = (*C.hex_rgb("#9a5a2e"), 1.0)
    bsdf.inputs["Roughness"].default_value = 0.5
    return mat


def pools_lightmap(w, h, ambient, pools):
    """Game-style lighting: multiplier = ambient + sum of radial pools (Light2D-like add).
    pools: list of (x_px, y_px, radius_px, (r, g, b) intensity)."""
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    L = np.zeros((h, w, 3), np.float32) + np.array(ambient, np.float32)
    for (x, y, r, col) in pools:
        d = np.sqrt((xx - x) ** 2 + ((yy - y) * 1.15) ** 2) / r
        f = np.clip(1 - d, 0, 1)
        f = f * f * (3 - 2 * f)
        L += f[..., None] * np.array(col, np.float32)
    return L
