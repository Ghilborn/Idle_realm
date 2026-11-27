"""IdleRealm Hero V6 — Pure NumPy Float32 300-Voxel SDF Sculpting Core.

Canonical Coordinate Contract:
    - Scale: 1.0 unit = 1 voxel (TARGET_HEIGHT = 300 voxels)
    - +X: viewer's right / character's anatomical left
    - -Y: front facing camera
    - +Z: up (Z = 0 floor sole to Z = 300 top hair spike)

Design priorities:
    1. Strictly float32 SDF math & tight bounding-box slicing via VoxelCanvas so
       local features (eyes, nose, individual hair tufts, fingers, buckles) run
       in milliseconds with minimal peak RAM.
    2. Pure NumPy separable Gaussian smoothing & wide-radius pocket AO (zero
       scipy dependency, zero 3x3x3 stairstep contour-ring artifacts).
    3. Quadratic Bezier swept elliptical hair-tuft SDF with parallel-transport
       frames for crisp, flowing anime spikes and ponytails.
"""

from __future__ import annotations

import math
import numpy as np

# -----------------------------------------------------------------------------
# Canonical Constants & Material IDs
# -----------------------------------------------------------------------------

TARGET_HEIGHT = 300

MAT_EMPTY = 0
MAT_SKIN = 1
MAT_HAIR = 2
MAT_EYE = 3
MAT_CLOTH = 4
MAT_LEATHER = 5
MAT_STEEL = 6
MAT_GOLD = 7
MAT_EMISSIVE = 8

MAT_NAMES = {
    MAT_EMPTY: "empty",
    MAT_SKIN: "skin",
    MAT_HAIR: "hair",
    MAT_EYE: "eye",
    MAT_CLOTH: "cloth",
    MAT_LEATHER: "leather",
    MAT_STEEL: "steel",
    MAT_GOLD: "gold",
    MAT_EMISSIVE: "emissive",
}


# -----------------------------------------------------------------------------
# Color Utilities (sRGB <-> Linear float32 for Blender vertex color attributes)
# -----------------------------------------------------------------------------

def srgb_to_lin(rgb):
    """Convert sRGB float(s) in [0, 1] to linear RGB np.float32."""
    arr = np.asarray(rgb, dtype=np.float32)
    out = np.where(
        arr <= np.float32(0.04045),
        arr * np.float32(1.0 / 12.92),
        np.power(np.maximum((arr + np.float32(0.055)) * np.float32(1.0 / 1.055), np.float32(0.0)), np.float32(2.4)),
    ).astype(np.float32)
    return out


def lin_to_srgb(rgb):
    """Convert linear RGB float(s) in [0, 1] to sRGB np.float32."""
    arr = np.maximum(np.asarray(rgb, dtype=np.float32), np.float32(0.0))
    out = np.where(
        arr <= np.float32(0.0031308),
        arr * np.float32(12.92),
        np.float32(1.055) * np.power(arr, np.float32(1.0 / 2.4)) - np.float32(0.055),
    ).astype(np.float32)
    return np.clip(out, np.float32(0.0), np.float32(1.0))


def hex_to_lin(h: str) -> np.ndarray:
    """Convert '#RRGGBB' (or 'RRGGBB') sRGB hex string to (3,) linear float32 array."""
    s = h.strip().lstrip("#")
    if len(s) != 6:
        raise ValueError(f"Expected 6-digit hex color, got {h!r}")
    srgb = np.array(
        [int(s[0:2], 16) / 255.0, int(s[2:4], 16) / 255.0, int(s[4:6], 16) / 255.0],
        dtype=np.float32,
    )
    return srgb_to_lin(srgb)


# -----------------------------------------------------------------------------
# 3D Rotation Helper (Euler XYZ or Axis-Angle -> float32 3x3 orthogonal matrix)
# -----------------------------------------------------------------------------

def rotation_matrix(
    rot=(0.0, 0.0, 0.0),
    degrees: bool = True,
    axis_angle=None,
) -> np.ndarray:
    """Return a (3, 3) float32 rotation matrix from Euler (rx, ry, rz) or axis_angle=(ax, ay, az, angle)."""
    if axis_angle is not None:
        ax, ay, az, ang = axis_angle
        if degrees:
            ang = math.radians(ang)
        n = math.sqrt(ax * ax + ay * ay + az * az)
        if n < 1e-8 or abs(ang) < 1e-12:
            return np.eye(3, dtype=np.float32)
        ux, uy, uz = ax / n, ay / n, az / n
        c = math.cos(ang)
        s = math.sin(ang)
        t = 1.0 - c
        return np.array(
            [
                [t * ux * ux + c,      t * ux * uy - s * uz, t * ux * uz + s * uy],
                [t * ux * uy + s * uz, t * uy * uy + c,      t * uy * uz - s * ux],
                [t * ux * uz - s * uy, t * uy * uz + s * ux, t * uz * uz + c],
            ],
            dtype=np.float32,
        )

    rx, ry, rz = rot
    if degrees:
        rx, ry, rz = math.radians(rx), math.radians(ry), math.radians(rz)
    cx, sx = math.cos(rx), math.sin(rx)
    cy, sy = math.cos(ry), math.sin(ry)
    cz, sz = math.cos(rz), math.sin(rz)

    # R = Rz @ Ry @ Rx (standard XYZ extrinsic / ZYX intrinsic)
    return np.array(
        [
            [cz * cy, cz * sy * sx - sz * cx, cz * sy * cx + sz * sx],
            [sz * cy, sz * sy * sx + cz * cx, sz * sy * cx - cz * sx],
            [-sy,     cy * sx,                cy * cx],
        ],
        dtype=np.float32,
    )


# -----------------------------------------------------------------------------
# Smooth Boolean Combinators (float32)
# -----------------------------------------------------------------------------

def smin(a: np.ndarray, b: np.ndarray, k: float = 1.5) -> np.ndarray:
    """Polynomial smooth minimum (smooth union) in float32."""
    if k <= 0.0:
        return np.minimum(a, b)
    kf = np.float32(k)
    inv_k = np.float32(1.0 / k)
    h = np.maximum(kf - np.abs(a - b), np.float32(0.0)) * inv_k
    return np.minimum(a, b) - h * h * np.float32(0.25 * k)


def smax(a: np.ndarray, b: np.ndarray, k: float = 1.0) -> np.ndarray:
    """Polynomial smooth maximum (smooth intersection / smooth cut via smax(base, -cutter, k))."""
    if k <= 0.0:
        return np.maximum(a, b)
    return -smin(-a, -b, k)


# -----------------------------------------------------------------------------
# Core SDF Primitives (pure float32 NumPy)
# -----------------------------------------------------------------------------

def sd_sphere(x, y, z, cx, cy, cz, r):
    """Exact signed distance to a sphere centered at (cx, cy, cz) with radius r."""
    dx = x - np.float32(cx)
    dy = y - np.float32(cy)
    dz = z - np.float32(cz)
    return np.sqrt(dx * dx + dy * dy + dz * dz) - np.float32(r)


def sd_ellipsoid(x, y, z, cx, cy, cz, rx, ry, rz):
    """Unit-gradient ellipsoid SDF centered at (cx, cy, cz) with radii (rx, ry, rz)."""
    irx = np.float32(1.0 / max(float(rx), 1e-4))
    iry = np.float32(1.0 / max(float(ry), 1e-4))
    irz = np.float32(1.0 / max(float(rz), 1e-4))
    px = (x - np.float32(cx)) * irx
    py = (y - np.float32(cy)) * iry
    pz = (z - np.float32(cz)) * irz
    k0 = np.sqrt(px * px + py * py + pz * pz)
    qx = px * irx
    qy = py * iry
    qz = pz * irz
    k1 = np.sqrt(qx * qx + qy * qy + qz * qz)
    r_min = np.float32(-min(float(rx), float(ry), float(rz)))
    return np.where(
        k0 > np.float32(1e-4),
        k0 * (k0 - np.float32(1.0)) / np.maximum(k1, np.float32(1e-6)),
        r_min,
    )


def sd_rotated_ellipsoid(
    x, y, z,
    cx, cy, cz,
    rx, ry, rz,
    rot=(0.0, 0.0, 0.0),
    degrees: bool = True,
    axis_angle=None,
):
    """Oriented ellipsoid SDF transformed by 3D Euler rot=(rx, ry, rz) or axis_angle=(ax, ay, az, angle).

    Local axes align with world axes rotated by R; transforms world offset p into
    local space via R^T @ p so muscles, jaw planes, cheekbones, and hair locks
    can be angled cleanly without axis-aligned distortion.
    """
    R = rotation_matrix(rot=rot, degrees=degrees, axis_angle=axis_angle)
    dx = x - np.float32(cx)
    dy = y - np.float32(cy)
    dz = z - np.float32(cz)
    # Local coordinates = R^T @ [dx, dy, dz]
    lx = dx * R[0, 0] + dy * R[1, 0] + dz * R[2, 0]
    ly = dx * R[0, 1] + dy * R[1, 1] + dz * R[2, 1]
    lz = dx * R[0, 2] + dy * R[1, 2] + dz * R[2, 2]
    return sd_ellipsoid(lx, ly, lz, 0.0, 0.0, 0.0, rx, ry, rz)


def sd_capsule(x, y, z, ax, ay, az, bx, by, bz, r):
    """Exact signed distance to a constant-radius capsule from A=(ax,ay,az) to B=(bx,by,bz)."""
    pax = x - np.float32(ax)
    pay = y - np.float32(ay)
    paz = z - np.float32(az)
    bax = np.float32(bx - ax)
    bay = np.float32(by - ay)
    baz = np.float32(bz - az)
    inv_lsq = np.float32(1.0 / (float(bax) ** 2 + float(bay) ** 2 + float(baz) ** 2 + 1e-8))
    t = np.clip((pax * bax + pay * bay + paz * baz) * inv_lsq, np.float32(0.0), np.float32(1.0))
    dx = pax - t * bax
    dy = pay - t * bay
    dz = paz - t * baz
    return np.sqrt(dx * dx + dy * dy + dz * dz) - np.float32(r)


def sd_tapered_capsule(x, y, z, ax, ay, az, bx, by, bz, ra, rb):
    """Tapered capsule SDF interpolating linearly from radius ra at A to rb at B."""
    pax = x - np.float32(ax)
    pay = y - np.float32(ay)
    paz = z - np.float32(az)
    bax = np.float32(bx - ax)
    bay = np.float32(by - ay)
    baz = np.float32(bz - az)
    inv_lsq = np.float32(1.0 / (float(bax) ** 2 + float(bay) ** 2 + float(baz) ** 2 + 1e-8))
    t = np.clip((pax * bax + pay * bay + paz * baz) * inv_lsq, np.float32(0.0), np.float32(1.0))
    dx = pax - t * bax
    dy = pay - t * bay
    dz = paz - t * baz
    r = np.float32(ra) + t * np.float32(rb - ra)
    return np.sqrt(dx * dx + dy * dy + dz * dz) - r


def sd_elliptic_capsule(x, y, z, ax, ay, az, bx, by, bz, rxa, rya, rxb, ryb):
    """Tapered elliptical-cross-section capsule SDF from A to B (world-X/Y cross-section)."""
    pax = x - np.float32(ax)
    pay = y - np.float32(ay)
    paz = z - np.float32(az)
    bax = np.float32(bx - ax)
    bay = np.float32(by - ay)
    baz = np.float32(bz - az)
    inv_lsq = np.float32(1.0 / (float(bax) ** 2 + float(bay) ** 2 + float(baz) ** 2 + 1e-8))
    t = np.clip((pax * bax + pay * bay + paz * baz) * inv_lsq, np.float32(0.0), np.float32(1.0))
    dx = pax - t * bax
    dy = pay - t * bay
    dz = paz - t * baz
    rx = np.maximum(np.float32(rxa) + t * np.float32(rxb - rxa), np.float32(1e-4))
    ry = np.maximum(np.float32(rya) + t * np.float32(ryb - rya), np.float32(1e-4))
    rm = np.minimum(rx, ry)
    nx = dx / rx
    ny = dy / ry
    nz = dz / rm
    return (np.sqrt(nx * nx + ny * ny + nz * nz) - np.float32(1.0)) * rm


def sd_box(x, y, z, cx, cy, cz, hx, hy, hz):
    """Exact signed distance to an axis-aligned box centered at (cx,cy,cz) with half-extents (hx,hy,hz)."""
    dx = np.abs(x - np.float32(cx)) - np.float32(hx)
    dy = np.abs(y - np.float32(cy)) - np.float32(hy)
    dz = np.abs(z - np.float32(cz)) - np.float32(hz)
    qx = np.maximum(dx, np.float32(0.0))
    qy = np.maximum(dy, np.float32(0.0))
    qz = np.maximum(dz, np.float32(0.0))
    outside = np.sqrt(qx * qx + qy * qy + qz * qz)
    inside = np.minimum(np.maximum(dx, np.maximum(dy, dz)), np.float32(0.0))
    return outside + inside


def sd_rounded_box(x, y, z, cx, cy, cz, hx, hy, hz, r=0.8):
    """Exact signed distance to a rounded box with half-extents (hx,hy,hz) and corner radius r."""
    rr = min(float(r), float(hx), float(hy), float(hz))
    rr = max(rr, 0.0)
    dx = np.abs(x - np.float32(cx)) - np.float32(float(hx) - rr)
    dy = np.abs(y - np.float32(cy)) - np.float32(float(hy) - rr)
    dz = np.abs(z - np.float32(cz)) - np.float32(float(hz) - rr)
    qx = np.maximum(dx, np.float32(0.0))
    qy = np.maximum(dy, np.float32(0.0))
    qz = np.maximum(dz, np.float32(0.0))
    outside = np.sqrt(qx * qx + qy * qy + qz * qz)
    inside = np.minimum(np.maximum(dx, np.maximum(dy, dz)), np.float32(0.0))
    return outside + inside - np.float32(rr)


# -----------------------------------------------------------------------------
# Quadratic Bezier Swept Elliptical Tuft SDF (Anime Hair Spikes & Ponytails)
# -----------------------------------------------------------------------------

def _tuft_profile_radius(t: float, r0: float, r1: float, r2: float, tip_sharp: float) -> float:
    """Smooth tuft radius passing through r0 (t=0), r1 (t=0.5), r2 (t=1.0).

    tip_sharp == 1.0 gives a crisp conical anime taper on the distal half;
    tip_sharp > 1.0 (e.g. 1.5..2.4) yields a sleek concave needle spike;
    tip_sharp < 1.0 yields a fuller, plumper lock tip.
    """
    if t <= 0.5:
        u = t * 2.0
        val = r0 + (r1 - r0) * (2.0 * u - u * u)
    else:
        w = (t - 0.5) * 2.0
        p = max(float(tip_sharp), 0.2)
        val = r2 + (r1 - r2) * ((1.0 - w) ** p)
    return max(float(val), 0.05)


def _sample_bezier_tuft(p0, p1, p2, rx0, ry0, rx1, ry1, rx2, ry2, tip_sharp, segments, roll, up_hint):
    """Precompute Bezier sample points, parallel-transported local frames, and radii."""
    P0 = np.asarray(p0, dtype=np.float32)
    P1 = np.asarray(p1, dtype=np.float32)
    P2 = np.asarray(p2, dtype=np.float32)

    n_pts = segments + 1
    ts = np.linspace(0.0, 1.0, n_pts, dtype=np.float32)
    om = np.float32(1.0) - ts

    pts = (
        (om * om)[:, None] * P0[None, :]
        + (np.float32(2.0) * om * ts)[:, None] * P1[None, :]
        + (ts * ts)[:, None] * P2[None, :]
    ).astype(np.float32)

    # Analytic tangents
    d0 = P1 - P0
    d1 = P2 - P1
    tang = (np.float32(2.0) * om)[:, None] * d0[None, :] + (np.float32(2.0) * ts)[:, None] * d1[None, :]
    t_norm = np.linalg.norm(tang, axis=1, keepdims=True)
    fallback_t = P2 - P0
    fn = float(np.linalg.norm(fallback_t))
    fallback_t = (fallback_t / fn) if fn > 1e-6 else np.array([0.0, 0.0, -1.0], dtype=np.float32)
    tang = np.where(t_norm > 1e-6, tang / np.maximum(t_norm, np.float32(1e-6)), fallback_t[None, :]).astype(np.float32)

    # Initial orthonormal frame (T0, U0, V0)
    t0 = tang[0]
    if up_hint is not None:
        ref = np.asarray(up_hint, dtype=np.float32)
        rn = float(np.linalg.norm(ref))
        ref = ref / rn if rn > 1e-6 else np.array([0.0, -1.0, 0.0], dtype=np.float32)
        if abs(float(np.dot(t0, ref))) > 0.96:
            ref = np.array([0.0, 0.0, 1.0], dtype=np.float32) if abs(float(t0[2])) < 0.9 else np.array([1.0, 0.0, 0.0], dtype=np.float32)
    else:
        # Default reference points toward front (-Y) so rx = ribbon width, ry = depth thickness
        ref = np.array([0.0, -1.0, 0.0], dtype=np.float32)
        if abs(float(np.dot(t0, ref))) > 0.90:
            ref = np.array([0.0, 0.0, 1.0], dtype=np.float32)

    u0 = np.cross(t0, ref)
    u0 /= max(float(np.linalg.norm(u0)), 1e-6)
    v0 = np.cross(u0, t0)
    v0 /= max(float(np.linalg.norm(v0)), 1e-6)

    if abs(float(roll)) > 1e-6:
        rad = math.radians(float(roll))
        cr, sr = np.float32(math.cos(rad)), np.float32(math.sin(rad))
        u0, v0 = (cr * u0 + sr * v0).astype(np.float32), (-sr * u0 + cr * v0).astype(np.float32)

    # Parallel transport (Bishop frame) along curve
    U = np.empty((n_pts, 3), dtype=np.float32)
    V = np.empty((n_pts, 3), dtype=np.float32)
    U[0] = u0
    V[0] = v0
    for k in range(segments):
        tk1 = tang[k + 1]
        u_proj = U[k] - np.float32(np.dot(U[k], tk1)) * tk1
        un = float(np.linalg.norm(u_proj))
        if un < 1e-5:
            alt = np.array([1.0, 0.0, 0.0], dtype=np.float32) if abs(float(tk1[0])) < 0.8 else np.array([0.0, 1.0, 0.0], dtype=np.float32)
            u_proj = np.cross(tk1, alt)
            un = float(np.linalg.norm(u_proj))
        U[k + 1] = u_proj / np.float32(max(un, 1e-6))
        v_next = np.cross(U[k + 1], tk1)
        V[k + 1] = v_next / np.float32(max(float(np.linalg.norm(v_next)), 1e-6))

    rxs = np.array([_tuft_profile_radius(float(t), rx0, rx1, rx2, tip_sharp) for t in ts], dtype=np.float32)
    rys = np.array([_tuft_profile_radius(float(t), ry0, ry1, ry2, tip_sharp) for t in ts], dtype=np.float32)
    return pts, U, V, rxs, rys


def tuft_bbox(p0, p1, p2, max_r: float, pad: float = 2.0):
    """Return conservative tight world-voxel bbox (xmin, xmax, ymin, ymax, zmin, zmax) for a curved tuft."""
    pts = np.asarray([p0, p1, p2], dtype=np.float32)
    margin = float(max_r) + float(pad)
    lo = pts.min(axis=0) - margin
    hi = pts.max(axis=0) + margin
    return (float(lo[0]), float(hi[0]), float(lo[1]), float(hi[1]), float(lo[2]), float(hi[2]))


def _eval_curved_tuft_core(x, y, z, pts, U, V, rxs, rys):
    """Evaluate minimum elliptical-segment distance across all Bezier segments in float32."""
    # Determine broadcasted output shape cleanly
    shape = np.broadcast_shapes(np.shape(x), np.shape(y), np.shape(z))
    d_min = np.full(shape, np.float32(1e4), dtype=np.float32)

    segments = len(pts) - 1
    for k in range(segments):
        a = pts[k]
        b = pts[k + 1]
        ab = b - a
        lsq = float(ab[0] * ab[0] + ab[1] * ab[1] + ab[2] * ab[2])
        if lsq < 1e-8:
            continue
        inv_lsq = np.float32(1.0 / lsq)
        seg_len = math.sqrt(lsq)
        tm = (ab / np.float32(seg_len)).astype(np.float32)

        # Midpoint orthonormal frame orthogonalized to exact segment tangent tm
        um = U[k] + U[k + 1]
        um = um - np.float32(np.dot(um, tm)) * tm
        un = float(np.linalg.norm(um))
        if un < 1e-5:
            um = U[k]
        else:
            um = (um / np.float32(un)).astype(np.float32)
        vm = np.cross(um, tm).astype(np.float32)
        vn = float(np.linalg.norm(vm))
        if vn > 1e-6:
            vm = vm / np.float32(vn)

        pax = x - a[0]
        pay = y - a[1]
        paz = z - a[2]
        t = np.clip((pax * ab[0] + pay * ab[1] + paz * ab[2]) * inv_lsq, np.float32(0.0), np.float32(1.0))
        dx = pax - t * ab[0]
        dy = pay - t * ab[1]
        dz = paz - t * ab[2]

        du = dx * um[0] + dy * um[1] + dz * um[2]
        dv = dx * vm[0] + dy * vm[1] + dz * vm[2]
        dt = dx * tm[0] + dy * tm[1] + dz * tm[2]

        rxa, rxb = rxs[k], rxs[k + 1]
        rya, ryb = rys[k], rys[k + 1]
        rx = rxa + t * (rxb - rxa)
        ry = rya + t * (ryb - rya)
        rm = np.minimum(rx, ry)

        nx = du / rx
        ny = dv / ry
        nt = dt / rm
        d_seg = (np.sqrt(nx * nx + ny * ny + nt * nt) - np.float32(1.0)) * rm
        d_min = np.minimum(d_min, d_seg)

    return d_min


def sd_curved_tuft(
    x, y, z,
    p0, p1, p2,
    rx0, ry0,
    rx1, ry1,
    rx2, ry2,
    tip_sharp: float = 1.0,
    segments: int = 12,
    roll: float = 0.0,
    up_hint=None,
    bbox_pad: float = 3.0,
):
    """Quadratic Bezier swept elliptical-cross-section hair tuft SDF in float32.

    Automatically detects 3D axis-broadcasted grids `(nx,1,1), (1,ny,1), (1,1,nz)`
    and restricts computation strictly to the tuft's tight bounding box slice,
    making 40+ curved anime hair tufts run in well under 0.5 seconds total!

    Parameters
    ----------
    x, y, z : np.ndarray (float32)
        Voxel coordinates (either tight bbox slice from VoxelCanvas.bbox_slice or full grid axes).
    p0, p1, p2 : 3-tuple of float
        Quadratic Bezier root, mid control, and tip points in voxel coordinates.
    rx0, ry0 : float
        Cross-section half-width (ribbon width) and half-thickness at root (t=0).
    rx1, ry1 : float
        Cross-section half-width and half-thickness at midpoint (t=0.5).
    rx2, ry2 : float
        Cross-section half-width and half-thickness at tip (t=1.0).
    tip_sharp : float
        Distal taper sharpness (1.0 = crisp conical, 1.6..2.4 = sleek concave anime needle, <1 = blunt).
    segments : int
        Number of linear segments along the Bezier curve (default 12).
    roll : float
        Cross-section roll angle in degrees around the curve tangent.
    up_hint : 3-tuple or None
        Optional reference normal vector for ribbon flatness orientation.
    bbox_pad : float
        Extra voxel padding around the tight bounding box (useful when smooth-unioning with smin).
    """
    pts, U, V, rxs, rys = _sample_bezier_tuft(
        p0, p1, p2, rx0, ry0, rx1, ry1, rx2, ry2, tip_sharp, segments, roll, up_hint
    )

    # Fast path: if x, y, z are separated 3D axes (nx,1,1), (1,ny,1), (1,1,nz), slice tightly!
    if (
        isinstance(x, np.ndarray) and isinstance(y, np.ndarray) and isinstance(z, np.ndarray)
        and x.ndim == 3 and y.ndim == 3 and z.ndim == 3
        and x.shape[1] == 1 and x.shape[2] == 1
        and y.shape[0] == 1 and y.shape[2] == 1
        and z.shape[0] == 1 and z.shape[1] == 1
    ):
        nx, ny, nz = x.shape[0], y.shape[1], z.shape[2]
        max_r = float(max(rxs.max(), rys.max()))
        margin = max_r + float(bbox_pad)
        lo = pts.min(axis=0) - margin
        hi = pts.max(axis=0) + margin

        xs1 = x[:, 0, 0]
        ys1 = y[0, :, 0]
        zs1 = z[0, 0, :]

        # Check strictly ascending axes (always true for VoxelCanvas)
        if (nx <= 1 or xs1[-1] > xs1[0]) and (ny <= 1 or ys1[-1] > ys1[0]) and (nz <= 1 or zs1[-1] > zs1[0]):
            ix0 = int(np.searchsorted(xs1, lo[0], side="left"))
            ix1 = int(np.searchsorted(xs1, hi[0], side="right"))
            iy0 = int(np.searchsorted(ys1, lo[1], side="left"))
            iy1 = int(np.searchsorted(ys1, hi[1], side="right"))
            iz0 = int(np.searchsorted(zs1, lo[2], side="left"))
            iz1 = int(np.searchsorted(zs1, hi[2], side="right"))

            if ix0 >= ix1 or iy0 >= iy1 or iz0 >= iz1:
                return np.full((nx, ny, nz), np.float32(1e4), dtype=np.float32)

            # If already tight, evaluate directly without extra outer allocation
            if ix0 == 0 and ix1 == nx and iy0 == 0 and iy1 == ny and iz0 == 0 and iz1 == nz:
                return _eval_curved_tuft_core(x, y, z, pts, U, V, rxs, rys)

            out = np.full((nx, ny, nz), np.float32(1e4), dtype=np.float32)
            out[ix0:ix1, iy0:iy1, iz0:iz1] = _eval_curved_tuft_core(
                x[ix0:ix1, :, :],
                y[:, iy0:iy1, :],
                z[:, :, iz0:iz1],
                pts, U, V, rxs, rys,
            )
            return out

    return _eval_curved_tuft_core(x, y, z, pts, U, V, rxs, rys)


# -----------------------------------------------------------------------------
# Bounding-Box-Accelerated VoxelCanvas
# -----------------------------------------------------------------------------

class VoxelCanvas:
    """Bounding-box-accelerated 3D voxel sculpting canvas (1 unit = 1 voxel).

    Attributes
    ----------
    occ : np.ndarray[bool], shape (nx, ny, nz)
        Occupancy mask.
    rgb : np.ndarray[float32], shape (nx, ny, nz, 3)
        Linear RGB albedo per voxel.
    mat : np.ndarray[uint8], shape (nx, ny, nz)
        Material ID (MAT_SKIN, MAT_HAIR, MAT_EYE, ...).
    part : np.ndarray[uint8], shape (nx, ny, nz)
        Anatomical / equipment part ID.
    x0, y0, z0 : float
        Voxel center coordinate of index (0, 0, 0). Default z0=0.5 places the
        bottom face of k=0 exactly on floor plane Z=0.0 and top of k=299 at Z=300.0.
    """

    def __init__(
        self,
        nx: int = 148,
        ny: int = 104,
        nz: int = 312,
        x0: float | None = None,
        y0: float | None = None,
        z0: float = 0.5,
    ):
        self.nx = int(nx)
        self.ny = int(ny)
        self.nz = int(nz)
        self.x0 = float(-(self.nx - 1) * 0.5) if x0 is None else float(x0)
        self.y0 = float(-(self.ny - 1) * 0.5) if y0 is None else float(y0)
        self.z0 = float(z0)

        self.occ = np.zeros((self.nx, self.ny, self.nz), dtype=bool)
        self.rgb = np.zeros((self.nx, self.ny, self.nz, 3), dtype=np.float32)
        self.mat = np.zeros((self.nx, self.ny, self.nz), dtype=np.uint8)
        self.part = np.zeros((self.nx, self.ny, self.nz), dtype=np.uint8)

        # Precomputed 1D float32 voxel-center coordinate axes
        self.xs = (np.arange(self.nx, dtype=np.float32) + np.float32(self.x0))
        self.ys = (np.arange(self.ny, dtype=np.float32) + np.float32(self.y0))
        self.zs = (np.arange(self.nz, dtype=np.float32) + np.float32(self.z0))

    @classmethod
    def from_bounds(
        cls,
        xmin: float, xmax: float,
        ymin: float, ymax: float,
        zmin: float = 0.0, zmax: float = 304.0,
    ) -> "VoxelCanvas":
        """Allocate a canvas spanning [xmin, xmax] x [ymin, ymax] x [zmin, zmax] at 1 unit/voxel."""
        x0 = math.floor(xmin) + 0.5
        y0 = math.floor(ymin) + 0.5
        z0 = math.floor(zmin) + 0.5
        nx = max(1, int(math.ceil(xmax - math.floor(xmin))))
        ny = max(1, int(math.ceil(ymax - math.floor(ymin))))
        nz = max(1, int(math.ceil(zmax - math.floor(zmin))))
        return cls(nx=nx, ny=ny, nz=nz, x0=x0, y0=y0, z0=z0)

    @property
    def shape(self):
        return (self.nx, self.ny, self.nz)

    @property
    def origin(self):
        return (self.x0, self.y0, self.z0)

    def coords(self):
        """Return broadcastable full-grid coordinate arrays (x, y, z) in float32."""
        return (
            self.xs[:, None, None],
            self.ys[None, :, None],
            self.zs[None, None, :],
        )

    def bbox_slice(
        self,
        xmin: float, xmax: float,
        ymin: float, ymax: float,
        zmin: float, zmax: float,
        pad: float = 0.0,
    ):
        """Return (sl, x, y, z) for the tight grid slice covering the requested voxel bounds.

        x, y, z have broadcastable shapes (bx, 1, 1), (1, by, 1), (1, 1, bz) in float32.
        Returns (None, None, None, None) if the bounds do not intersect the grid.
        """
        ix0 = max(0, int(math.floor(xmin - pad - self.x0)))
        ix1 = min(self.nx, int(math.ceil(xmax + pad - self.x0)) + 1)
        iy0 = max(0, int(math.floor(ymin - pad - self.y0)))
        iy1 = min(self.ny, int(math.ceil(ymax + pad - self.y0)) + 1)
        iz0 = max(0, int(math.floor(zmin - pad - self.z0)))
        iz1 = min(self.nz, int(math.ceil(zmax + pad - self.z0)) + 1)

        if ix0 >= ix1 or iy0 >= iy1 or iz0 >= iz1:
            return None, None, None, None

        sl = (slice(ix0, ix1), slice(iy0, iy1), slice(iz0, iz1))
        return (
            sl,
            self.xs[ix0:ix1, None, None],
            self.ys[None, iy0:iy1, None],
            self.zs[None, None, iz0:iz1],
        )

    def fill_mask(self, sl, mask, color=None, mat: int | None = None, part: int | None = None, overwrite: bool = True):
        """Fill occupied voxels inside slice `sl` where boolean `mask` is True."""
        if sl is None:
            return
        m = mask if overwrite else (mask & (~self.occ[sl]))
        if not np.any(m):
            return
        self.occ[sl][m] = True
        if color is not None:
            col = np.asarray(color, dtype=np.float32)
            self.rgb[sl][m] = col[m] if col.ndim == 4 else col
        if mat is not None:
            self.mat[sl][m] = np.uint8(mat)
        if part is not None:
            self.part[sl][m] = np.uint8(part)

    def paint_mask(self, sl, mask, color=None, mat: int | None = None, part: int | None = None, only_occupied: bool = True):
        """Paint color/material/part onto voxels inside slice `sl` (by default only existing voxels)."""
        if sl is None:
            return
        m = (mask & self.occ[sl]) if only_occupied else mask
        if not np.any(m):
            return
        if color is not None:
            col = np.asarray(color, dtype=np.float32)
            self.rgb[sl][m] = col[m] if col.ndim == 4 else col
        if mat is not None:
            self.mat[sl][m] = np.uint8(mat)
        if part is not None:
            self.part[sl][m] = np.uint8(part)

    def carve_mask(self, sl, mask):
        """Remove voxels inside slice `sl` where boolean `mask` is True."""
        if sl is None or not np.any(mask):
            return
        self.occ[sl][mask] = False
        self.mat[sl][mask] = 0
        self.part[sl][mask] = 0
        self.rgb[sl][mask] = 0.0

    def clean(self, protect_mask=None, passes: int = 1):
        """Remove single-voxel floating spurs in-place while preserving protected regions."""
        cleaned = clean_voxel_surface(self.occ, protect_mask=protect_mask, passes=passes)
        removed = self.occ & (~cleaned)
        if np.any(removed):
            self.occ[removed] = False
            self.mat[removed] = 0
            self.part[removed] = 0
            self.rgb[removed] = 0.0
        return int(removed.sum())

    def height_voxels(self):
        """Return (height_v, k_min, k_max) along Z. Returns (0, 0, -1) if empty."""
        zs = np.where(self.occ.any(axis=(0, 1)))[0]
        if len(zs) == 0:
            return 0, 0, -1
        k_min, k_max = int(zs[0]), int(zs[-1])
        return k_max - k_min + 1, k_min, k_max

    def stats(self) -> dict:
        """Compute exact occupancy, exposed-surface, bounding-box, and material/part stats."""
        solid = int(self.occ.sum())
        if solid == 0:
            return {
                "height_v": 0,
                "solid_voxels": 0,
                "exposed_voxels": 0,
                "bbox_voxels": None,
                "mat_counts": {},
                "part_counts": {},
            }

        xs = np.where(self.occ.any(axis=(1, 2)))[0]
        ys = np.where(self.occ.any(axis=(0, 2)))[0]
        zs = np.where(self.occ.any(axis=(0, 1)))[0]
        ix0, ix1 = int(xs[0]), int(xs[-1])
        iy0, iy1 = int(ys[0]), int(ys[-1])
        iz0, iz1 = int(zs[0]), int(zs[-1])

        fn = face_neighbor_count(self.occ)
        exposed = int((self.occ & (fn < 6)).sum())

        mat_counts = {}
        for mid, mname in MAT_NAMES.items():
            if mid == MAT_EMPTY:
                continue
            c = int((self.occ & (self.mat == mid)).sum())
            if c > 0:
                mat_counts[mname] = c

        part_counts = {}
        unique_parts = np.unique(self.part[self.occ])
        for pid in unique_parts:
            if int(pid) == 0:
                continue
            part_counts[str(int(pid))] = int((self.occ & (self.part == pid)).sum())

        return {
            "height_v": iz1 - iz0 + 1,
            "solid_voxels": solid,
            "exposed_voxels": exposed,
            "bbox_voxels": {
                "xmin": float(self.x0 + ix0 - 0.5),
                "xmax": float(self.x0 + ix1 + 0.5),
                "ymin": float(self.y0 + iy0 - 0.5),
                "ymax": float(self.y0 + iy1 + 0.5),
                "zmin": float(self.z0 + iz0 - 0.5),
                "zmax": float(self.z0 + iz1 + 0.5),
                "width_v": ix1 - ix0 + 1,
                "depth_v": iy1 - iy0 + 1,
                "height_v": iz1 - iz0 + 1,
            },
            "mat_counts": mat_counts,
            "part_counts": part_counts,
        }


# -----------------------------------------------------------------------------
# Pure NumPy 3D Separable Filters & Surface Cleaning
# -----------------------------------------------------------------------------

def face_neighbor_count(occ: np.ndarray) -> np.ndarray:
    """Count 6-connected face neighbors for every voxel (uint8)."""
    p = np.pad(occ.astype(np.uint8), 1, mode="constant", constant_values=0)
    return (
        p[2:, 1:-1, 1:-1] + p[:-2, 1:-1, 1:-1]
        + p[1:-1, 2:, 1:-1] + p[1:-1, :-2, 1:-1]
        + p[1:-1, 1:-1, 2:] + p[1:-1, 1:-1, :-2]
    )


def box_sum_3d(arr: np.ndarray, r: int) -> np.ndarray:
    """Exact O(N) separable 3D sliding-window box sum with radius r (window 2r+1)."""
    out = arr.astype(np.float32, copy=True)
    if r <= 0:
        return out
    w = 2 * r + 1
    for axis in (0, 1, 2):
        pad_cfg = [(0, 0), (0, 0), (0, 0)]
        pad_cfg[axis] = (r + 1, r)
        p = np.pad(out, pad_cfg, mode="constant", constant_values=0.0)
        cs = np.cumsum(p, axis=axis, dtype=np.float32)
        del p
        sl_hi = [slice(None)] * 3
        sl_lo = [slice(None)] * 3
        sl_hi[axis] = slice(w, None)
        sl_lo[axis] = slice(0, -w)
        out = cs[tuple(sl_hi)] - cs[tuple(sl_lo)]
        del cs
    return out


def gaussian_smooth_3d(arr: np.ndarray, sigma: float = 2.2) -> np.ndarray:
    """Separable 1D-convolved 3D Gaussian filter in pure NumPy float32 (zero scipy)."""
    out = arr.astype(np.float32, copy=True)
    if sigma <= 0.0:
        return out
    rad = max(1, int(math.ceil(3.0 * float(sigma))))
    t = np.arange(-rad, rad + 1, dtype=np.float32)
    kernel = np.exp(np.float32(-0.5) * (t / np.float32(sigma)) ** 2).astype(np.float32)
    kernel /= kernel.sum()
    klen = len(kernel)

    for axis in (0, 1, 2):
        n = out.shape[axis]
        pad_cfg = [(0, 0), (0, 0), (0, 0)]
        pad_cfg[axis] = (rad, rad)
        padded = np.pad(out, pad_cfg, mode="constant", constant_values=0.0)
        acc = np.zeros_like(out, dtype=np.float32)
        for m in range(klen):
            sl = [slice(None)] * 3
            sl[axis] = slice(m, m + n)
            acc += kernel[m] * padded[tuple(sl)]
        out = acc
        del padded
    return out


def clean_voxel_surface(occ: np.ndarray, protect_mask=None, passes: int = 1) -> np.ndarray:
    """Remove single-voxel floating spurs (<= 1 face neighbor) without damaging protected details.

    Pass `protect_mask` (e.g. sharp anime hair tips, eyes, fingers) so fine silhouette
    tips with 1 face neighbor are preserved intact.
    """
    out = occ.copy()
    prot = protect_mask if protect_mask is not None else np.zeros_like(out, dtype=bool)
    for _ in range(max(0, int(passes))):
        fn = face_neighbor_count(out)
        spurs = out & (fn <= 1) & (~prot)
        if not np.any(spurs):
            break
        out[spurs] = False
    return out


# -----------------------------------------------------------------------------
# Stylized JRPG Macroscopic Normal & Wide-Pocket AO Shading (Zero Contour Rings)
# -----------------------------------------------------------------------------

def bake_stylized_shading(
    canvas: VoxelCanvas,
    normal_sigma: float = 2.6,
    ao_radius: int = 7,
    pocket_strength: float = 0.20,
    underside_strength: float = 0.04,
    top_lift: float = 0.06,
) -> None:
    """Bake smooth macroscopic-normal & wide-radius pocket shading onto surface voxels.

    Specifically engineered to eliminate the dark topographic stairstep contour-ring
    artifacts caused by tight 3x3x3 neighbor darkening:
      1. Computes smooth macroscopic surface normals from a Gaussian-smoothed
         occupancy field (sigma ~ 2.6 voxels, pure NumPy separable 1D passes).
      2. Computes wide-radius pocket AO via separable box sum (r = 5..9, default 7)
         whose onset starts above flat-wall density (0.50), darkening ONLY genuine
         anatomical pockets (under chin, under pecs, abs grooves, under bangs,
         armpits, inner thighs).
      3. Applies warm terracotta/umber shadow tint in crevices/undersides (with lifted
         floors so shadows stay warm instead of muddy grey-black) and a subtle warm
         top-normal lift so muscles and hair tufts read like clean, creamy stylized
         JRPG voxel art while keeping MAT_EYE crisp and luminous.
    """
    occ = canvas.occ
    if not np.any(occ):
        return

    # Identify exposed surface voxels (only ~3% of grid -> tiny color math footprint)
    fn = face_neighbor_count(occ)
    surf = occ & (fn < 6)
    del fn
    if not np.any(surf):
        return

    occ_f = occ.astype(np.float32)

    # 1. Smooth macroscopic surface normals via Gaussian-smoothed occupancy
    smooth = gaussian_smooth_3d(occ_f, sigma=normal_sigma)
    sp = np.pad(smooth, 1, mode="constant", constant_values=0.0)
    del smooth

    # Central difference gradient only evaluated on surface indices -> ultra-fast & low RAM!
    si, sj, sk = np.where(surf)
    gx = (sp[si + 2, sj + 1, sk + 1] - sp[si, sj + 1, sk + 1]) * np.float32(0.5)
    gy = (sp[si + 1, sj + 2, sk + 1] - sp[si + 1, sj, sk + 1]) * np.float32(0.5)
    gz = (sp[si + 1, sj + 1, sk + 2] - sp[si + 1, sj + 1, sk]) * np.float32(0.5)
    del sp

    inv_g = np.float32(1.0) / np.sqrt(gx * gx + gy * gy + gz * gz + np.float32(1e-8))
    nx_s = -gx * inv_g
    ny_s = -gy * inv_g
    nz_s = -gz * inv_g
    del gx, gy, gz, inv_g

    # 2. Gentle wide-radius pocket AO (separable box filter r=5..7, zero 3x3x3 noise!)
    r = max(5, min(int(ao_radius), 9))
    vol = np.float32((2 * r + 1) ** 3)
    density = box_sum_3d(occ_f, r) / vol
    del occ_f

    d_s = density[si, sj, sk]
    del density

    # Flat plane sits near ~0.50 density; genuine pockets sit in [0.54, 0.84]
    pocket = np.power(
        np.clip((d_s - np.float32(0.50)) * np.float32(1.0 / 0.30), np.float32(0.0), np.float32(1.0)),
        np.float32(1.35),
    )

    # 3. Macroscopic directional terms (+Z up, -Y front, -X key-left)
    up = np.clip(nz_s, np.float32(0.0), np.float32(1.0))
    down = np.clip(-nz_s, np.float32(0.0), np.float32(1.0))
    # Subtle soft front-upper-left key wrap so muscles & hair tufts have crisp sculptural read
    key_wrap = (
        nx_s * np.float32(-0.42)
        + ny_s * np.float32(-0.56)
        + nz_s * np.float32(0.71)
    )
    key_lift = np.clip(key_wrap, np.float32(-0.4), np.float32(1.0)) * np.float32(0.025)

    # Material-specific shading weights (keep eyes crisp/luminous and emissives untouched)
    mat_s = canvas.mat[si, sj, sk]
    w_mat = np.ones(len(si), dtype=np.float32)
    w_mat[mat_s == MAT_EMISSIVE] = np.float32(0.0)
    w_mat[mat_s == MAT_EYE] = np.float32(0.0)
    w_mat[mat_s == MAT_STEEL] = np.float32(0.55)
    w_mat[mat_s == MAT_GOLD] = np.float32(0.55)

    # Warm terracotta/umber shadow tint with lifted floors so crevices stay rich warm terracotta
    sh = w_mat * (
        np.float32(pocket_strength) * pocket
        + np.float32(underside_strength) * down * (np.float32(0.45) + np.float32(0.55) * pocket)
    )
    mul_r = np.clip(np.float32(1.0) - np.float32(0.70) * sh, np.float32(0.58), np.float32(1.0))
    mul_g = np.clip(np.float32(1.0) - np.float32(1.00) * sh, np.float32(0.45), np.float32(1.0))
    mul_b = np.clip(np.float32(1.0) - np.float32(1.24) * sh, np.float32(0.36), np.float32(1.0))

    # Subtle top-normal warm lift
    lift = w_mat * (np.float32(top_lift) * up + key_lift)
    mul_r = np.maximum(mul_r * (np.float32(1.0) + np.float32(1.15) * lift), np.float32(0.58))
    mul_g = np.maximum(mul_g * (np.float32(1.0) + np.float32(1.00) * lift), np.float32(0.45))
    mul_b = np.maximum(mul_b * (np.float32(1.0) + np.float32(0.80) * lift), np.float32(0.36))

    cols = canvas.rgb[si, sj, sk]
    cols[:, 0] *= mul_r
    cols[:, 1] *= mul_g
    cols[:, 2] *= mul_b

    # Clamp standard albedo cleanly to [0, 1], leaving emissive HDR values untouched
    non_em = mat_s != MAT_EMISSIVE
    cols[non_em] = np.clip(cols[non_em], np.float32(0.0), np.float32(1.0))
    canvas.rgb[si, sj, sk] = cols
