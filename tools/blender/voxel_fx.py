"""Voxel spell effects as short flipbooks (the game still moves and places them).

    blender -b --python tools/blender/voxel_fx.py -- <out_dir> <sheets_dir> [effect ...]

Each effect renders N frames of 256x256 (the 2x world scale; rings 512x512) with the ground
point at the frame's foot like a character frame, into <out_dir>/<effect>.png (frames side by
side), plus a bloom pass so bright parts glow past their edges. A review image
<out_dir>/fx_review.png shows every effect with the hero beside it for scale.
Grey effects (cloud) are tinted by the game (black for Hex, green for Poison).
"""
import math
import os
import sys

import bpy
import numpy as np

sys.path.append(os.path.dirname(__file__))
import common as C  # noqa: E402
import voxelize as V  # noqa: E402

F = 256
_em = {}


def emit(color, strength=1.0):
    """An emissive voxel colour (strength kept low so the colour survives, bloom adds glow)."""
    key = (color, round(strength, 2))
    if key not in _em:
        m, nt, bsdf = C._nodes(f"fx_{color}_{strength:.2f}")
        rgb = (*C.hex_rgb(color), 1.0)
        bsdf.inputs["Base Color"].default_value = rgb
        bsdf.inputs["Emission Color"].default_value = rgb
        bsdf.inputs["Emission Strength"].default_value = strength
        _em[key] = m
    return _em[key]


def blob(c, r, mat, s=(1, 1, 1)):
    o = C.ico(max(r, 0.012), c, 2)
    o.scale = s
    C.assign(o, mat)


def seg(a, b, r, mat):
    C.assign(C.branch(a, b, r, r * 0.8, mat), mat)


def cube(c, s, mat):
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=c)
    o = bpy.context.active_object
    o.scale = (s, s, s)
    C.assign(o, mat)


# White-hot core to dull red edge, then smoke.
FIRE = ["#fffbe0", "#ffe270", "#ffb030", "#ff7418", "#e8400c", "#a01e08"]
SMOKE = ["#3a3430", "#5a524a"]


def fire_col(k, strength=1.6):
    k = max(0, min(len(FIRE) - 1, int(k)))
    return emit(FIRE[k], strength * (1.0 - k * 0.1))


def flame(base, height, width, phase, rng, embers=6, smoke=True):
    """A flickering flame: several twisting tongues, hot at the root and the middle, red at
    the tips, with embers above and a wisp of smoke."""
    for tongue in range(4):
        a = tongue * math.tau / 4 + phase * 0.7
        off = width * 0.35
        steps = 9
        for k in range(steps):
            t = k / (steps - 1)
            sway = math.sin(phase * 2.3 + t * 5.0 + tongue) * width * 0.35 * t
            r = width * 0.55 * (1.0 - t) ** 0.8 + 0.02
            x = base[0] + math.cos(a) * off * (1.0 - t) + sway
            y = base[1] + math.sin(a) * off * (1.0 - t) + math.cos(phase * 1.7 + t * 4.0) * width * 0.2 * t
            z = base[2] + t * height * (0.75 + 0.25 * math.sin(phase + tongue * 1.7))
            core = 1 if t < 0.25 else 2 if t < 0.5 else 3 if t < 0.72 else 4 if t < 0.9 else 5
            blob((x, y, z), r, fire_col(core))
            if t < 0.6:
                blob((x, y, z), r * 0.55, fire_col(core - 1, 2.2))
    for k in range(embers):
        cube((base[0] + rng.uniform(-width, width), base[1] + rng.uniform(-width, width), base[2] + height * rng.uniform(0.8, 1.5)),
             rng.uniform(0.025, 0.05), fire_col(rng.choice((1, 2, 3)), 2.4))
    if smoke:
        for k in range(3):
            blob((base[0] + rng.uniform(-0.1, 0.1), base[1] + rng.uniform(-0.1, 0.1), base[2] + height * (1.05 + k * 0.18)),
                 width * (0.3 + k * 0.12), emit(SMOKE[k % 2], 0.15), (1, 1, 0.8))


def zigzag(a, b, n, jitter, r, mat, rng, branches=0, glow=None):
    pts = [a]
    for k in range(1, n):
        t = k / n
        p = [a[j] + (b[j] - a[j]) * t for j in range(3)]
        pts.append((p[0] + rng.uniform(-jitter, jitter), p[1] + rng.uniform(-jitter, jitter), p[2] + rng.uniform(-jitter * 0.3, jitter * 0.3)))
    pts.append(b)
    for p, q in zip(pts, pts[1:]):
        seg(p, q, r, mat)
        if glow:
            seg(p, q, r * 2.2, glow)
    for k in range(branches):
        p = pts[rng.randint(1, len(pts) - 2)]
        q = (p[0] + rng.uniform(-0.7, 0.7), p[1] + rng.uniform(-0.7, 0.7), p[2] - rng.uniform(0.3, 0.9))
        zigzag(p, q, 3, jitter * 0.6, r * 0.6, mat, rng)


# --- Effects: fn(frame, frames, rng) builds one frame ---------------------------------

def bolt(f, n, rng):
    """Fireball: 4 frames in flight (a blazing comet with an ember trail toward the caster,
    up-left), then 4 frames of explosion: a fire sphere, shock ring, debris and smoke."""
    z = 0.8
    back = (-0.45, 0.45, 0.05)  # trail direction (toward the caster)
    if f < 4:
        ph = f * 1.9
        blob((0, 0, z), 0.13, fire_col(0, 3.0))
        blob((0, 0, z), 0.2, fire_col(1, 2.2))
        for k in range(14):
            a, b = rng.uniform(0, math.tau), rng.uniform(-1, 1)
            s = math.sqrt(1 - b * b)
            blob((math.cos(a) * s * 0.22, math.sin(a) * s * 0.22, z + b * 0.2), 0.07, fire_col(rng.choice((2, 3, 3, 4))))
        for k in range(16):
            t = (k + 1) / 16
            jit = 0.05 + t * 0.12
            p = (back[0] * t * 1.6 + rng.uniform(-jit, jit), back[1] * t * 1.6 + rng.uniform(-jit, jit), z + back[2] * t + rng.uniform(-jit, jit))
            blob(p, 0.16 * (1.0 - t) + 0.03, fire_col(2 + t * 3.5) if t < 0.85 else emit(SMOKE[0], 0.2))
        for k in range(8):
            t = rng.uniform(0.2, 1.0)
            cube((back[0] * t * 1.9 + rng.uniform(-0.25, 0.25), back[1] * t * 1.9 + rng.uniform(-0.25, 0.25), z + rng.uniform(-0.3, 0.3)),
                 0.03, fire_col(rng.choice((1, 2)), 2.6))
    else:
        t = (f - 3) / 4
        r = 0.25 + 0.55 * t
        for k in range(40):
            a, b = rng.uniform(0, math.tau), rng.uniform(-0.6, 1)
            s = math.sqrt(1 - b * b)
            d = r * rng.uniform(0.5, 1.0)
            col = 0 if d < r * 0.4 and t < 0.5 else 1 + int((d / r) * 2 + t * 2.5)
            blob((math.cos(a) * s * d, math.sin(a) * s * d, z * 0.6 + b * d), 0.11 * (1.15 - t), fire_col(col) if col < 6 else emit(SMOKE[0], 0.2))
        for k in range(28):
            a = k * math.tau / 28
            rr = 0.3 + 1.2 * t
            blob((math.cos(a) * rr, math.sin(a) * rr, 0.05), 0.05 * (1.2 - t), fire_col(2 + t * 3, 1.8), (1, 1, 0.5))
        for k in range(14):
            a = rng.uniform(0, math.tau)
            rr = 0.4 + 1.3 * t
            cube((math.cos(a) * rr, math.sin(a) * rr, z * 0.6 + rng.uniform(0, 0.9) * (1 - t)), 0.035, fire_col(rng.choice((1, 2, 3)), 2.4))
        if t > 0.4:
            for k in range(5):
                blob((rng.uniform(-0.4, 0.4), rng.uniform(-0.4, 0.4), z + 0.2 + t * 0.4), 0.18 * t, emit(SMOKE[k % 2], 0.15))


def strike(f, n, rng):
    """Lightning from the sky: a forked, glowing bolt, a scorch flash and sparks on the ground."""
    core = emit("#f4f8ff", 3.0)
    glow = emit("#6a8cff", 1.4)
    if f < 3:
        zigzag((0.25, 0.25, 4.6), (0, 0, 0.05), 9, 0.32, 0.035, core, rng, branches=3, glow=glow)
    if f < 3:
        blob((0, 0, 0.03), 0.25 + f * 0.08, emit("#a8c0ff", 1.6 - f * 0.4), (1, 1, 0.08))
    for k in range(10 if f < 3 else 4):
        a = rng.uniform(0, math.tau)
        d = rng.uniform(0.2, 0.6 + f * 0.2)
        cube((math.cos(a) * d, math.sin(a) * d, rng.uniform(0.05, 0.5)), 0.03, emit("#dce6ff", 2.5))
    if f >= 2:
        blob((0, 0, 0.01), 0.45, emit("#1a1410", 0.0), (1, 1, 0.04))


def pillar(f, n, rng):
    """A roaring column of fire: a ring of flame on the ground, a twisting pillar, embers."""
    grow = min(1.0, (f + 1) / 3) * (1.0 if f < n - 2 else 0.6 if f == n - 2 else 0.3)
    flame((0, 0, 0), 2.6 * grow, 0.42, f * 1.3, rng, embers=12)
    for k in range(10):
        a = k * math.tau / 10 + f * 0.5
        flame((math.cos(a) * 0.5, math.sin(a) * 0.5, 0), 0.5 * grow, 0.12, f + k, rng, embers=0, smoke=False)


def chain(f, n, rng):
    """A one-tile arc of lightning (the game stretches it between foes)."""
    zigzag((-0.5, 0.5, 1.0), (0.5, -0.5, 1.0), 7, 0.16, 0.03, emit("#f4f8ff", 3.0), rng, branches=1, glow=emit("#6a8cff", 1.4))


def heal(f, n, rng):
    """A ring of light on the ground, motes rising in a soft green column, glowing crosses."""
    t = f / (n - 1)
    for k in range(24):
        a = k * math.tau / 24 + t
        blob((math.cos(a) * 0.45, math.sin(a) * 0.45, 0.04), 0.045, emit("#9cffb0", 1.6), (1, 1, 0.5))
    for k in range(26):
        a = rng.uniform(0, math.tau)
        d = rng.uniform(0.05, 0.45)
        z = ((rng.random() + t) % 1.0) * 2.0
        cube((math.cos(a) * d, math.sin(a) * d, z), rng.uniform(0.02, 0.04), emit(rng.choice(("#c8ffd0", "#7aff8a", "#ffffff")), 2.0))
    for k in range(3):
        a = k * 2.1 + t * 2
        c = (math.cos(a) * 0.32, math.sin(a) * 0.32, 0.5 + ((t + k / 3) % 1.0) * 1.4)
        mat = emit("#6aff7e", 2.2)
        cube(c, 0.06, mat)
        for d in ((0.07, 0, 0), (-0.07, 0, 0), (0, 0, 0.07), (0, 0, -0.07)):
            cube((c[0] + d[0], c[1] + d[1], c[2] + d[2]), 0.06, mat)


def bubble(f, n, rng):
    """A shimmering shield: a bright rim, faint hexes across the face, sparkles."""
    rim = emit("#9ad8ff", 1.6)
    face = emit("#4a8ad0", 0.5)
    for k in range(320):
        u, v = rng.uniform(-1, 1), rng.uniform(0, math.tau)
        s = math.sqrt(1 - u * u)
        p = (math.cos(v) * s * 0.62, math.sin(v) * s * 0.62, 1.0 + u * 1.0)
        blob(p, 0.03, rim if (k + f * 7) % 9 == 0 else face)
    for k in range(6):
        a = rng.uniform(0, math.tau)
        cube((math.cos(a) * 0.6, math.sin(a) * 0.6, rng.uniform(0.3, 1.8)), 0.04, emit("#ffffff", 2.5))


def cloud(f, n, rng):
    """A grey roiling cloud with wisps (tinted by the game)."""
    mat = emit("#d8d8d8", 0.6)
    dark = emit("#a8a8a8", 0.4)
    for k in range(12):
        a = k * math.tau / 12 + f * 0.4
        r = 0.28 + 0.12 * math.sin(k * 1.7 + f)
        blob((math.cos(a) * r, math.sin(a) * r, 1.0 + math.sin(a * 2 + f) * 0.18), 0.17 + 0.05 * math.sin(k + f), mat if k % 3 else dark, (1, 1, 0.75))
    for k in range(6):
        a = rng.uniform(0, math.tau)
        blob((math.cos(a) * 0.55, math.sin(a) * 0.55, rng.uniform(0.6, 1.4)), 0.06, mat)


def wave(f, n, rng):
    """A ring of water rushing out: a curling crest, foam and flying droplets."""
    t = (f + 1) / n
    rad = 0.3 + 1.9 * t
    water = emit("#3a8ae0", 1.2 * (1.15 - t))
    foam = emit("#e8f6ff", 1.6 * (1.15 - t))
    m = int(30 + 34 * t)
    for k in range(m):
        a = k * math.tau / m
        c, s = math.cos(a), math.sin(a)
        blob((c * rad, s * rad, 0.1), 0.09, water, (1, 1, 1.5))
        blob((c * (rad + 0.06), s * (rad + 0.06), 0.27), 0.06, foam)
        if k % 4 == 0:
            cube((c * (rad + 0.15), s * (rad + 0.15), 0.35 + rng.uniform(0, 0.3)), 0.035, foam)


def nova(f, n, rng):
    """Jagged ice crystals bursting out in a ring, frost mist and glints."""
    t = (f + 1) / n
    rad = 0.3 + 1.9 * min(1.0, t * 1.4)
    ice = emit("#bfeaff", 1.4 * (1.15 - t))
    deep = emit("#5ab0ff", 1.0 * (1.15 - t))
    for k in range(18):
        a = k * math.tau / 18 + rng.uniform(-0.05, 0.05)
        c = (math.cos(a) * rad, math.sin(a) * rad, 0.0)
        for j in range(2):
            lean = rng.uniform(0.15, 0.4)
            tip = (c[0] * (1 + lean * 0.3) + rng.uniform(-0.1, 0.1), c[1] * (1 + lean * 0.3) + rng.uniform(-0.1, 0.1), rng.uniform(0.35, 0.7))
            seg(c, tip, 0.07 - j * 0.02, ice if j == 0 else deep)
    for k in range(24):
        a = rng.uniform(0, math.tau)
        d = rad * rng.uniform(0.6, 1.1)
        blob((math.cos(a) * d, math.sin(a) * d, 0.05), 0.12, emit("#e0f4ff", 0.35 * (1.1 - t)), (1, 1, 0.35))


def wall(f, n, rng):
    """One tile of a wall of fire (looping)."""
    for k in range(3):
        x = -0.32 + k * 0.32
        flame((x, rng.uniform(-0.08, 0.08), 0), 0.9 + 0.25 * math.sin(f * 1.6 + k * 1.9), 0.2, f * 1.5 + k * 2.1, rng, embers=3, smoke=k == 1)


def flash(f, n, rng):
    """Teleport: a glowing rune circle on the ground, a pillar of light, sparks spiralling up,
    then a burst."""
    t = (f + 1) / n
    rune = emit("#8ab4ff", 1.8)
    for k in range(40):
        a = k * math.tau / 40
        blob((math.cos(a) * 0.62, math.sin(a) * 0.62, 0.03), 0.035, rune, (1, 1, 0.5))
        if k % 5 == 0:
            cube((math.cos(a + 0.08) * 0.5, math.sin(a + 0.08) * 0.5, 0.03), 0.07, emit("#c8d8ff", 2.2))
    beam = min(1.0, t * 2.0) * (1.0 if t < 0.85 else 0.4)
    for k in range(int(90 * beam)):
        a = rng.uniform(0, math.tau)
        d = rng.uniform(0.0, 0.32)
        cube((math.cos(a) * d, math.sin(a) * d, rng.uniform(0.0, 2.6)), 0.035, emit(rng.choice(("#ffffff", "#c8d8ff", "#8ab4ff")), 2.4))
    for k in range(14):
        h = ((k / 14) + t * 0.6) % 1.0
        a = h * 9.0 + t * 4
        cube((math.cos(a) * 0.5 * (1 - h * 0.5), math.sin(a) * 0.5 * (1 - h * 0.5), h * 2.4), 0.045, emit("#ffffff", 3.0))
    if f == n - 1:
        for k in range(24):
            a, b = rng.uniform(0, math.tau), rng.uniform(-1, 1)
            s = math.sqrt(1 - b * b)
            cube((math.cos(a) * s * 0.9, math.sin(a) * s * 0.9, 1.0 + b * 0.9), 0.04, emit("#ffffff", 3.0))


FX = {"bolt": (bolt, 8), "strike": (strike, 4), "pillar": (pillar, 8), "chain": (chain, 4), "heal": (heal, 8),
      "bubble": (bubble, 4), "cloud": (cloud, 4), "wave": (wave, 6), "nova": (nova, 6), "wall": (wall, 4), "flash": (flash, 6)}


def bloom(img):
    """Glow: blur the bright parts and add them back, spreading past the silhouette."""
    lum = img[..., 0:3].max(axis=2) * img[..., 3]
    bright = np.where(lum > 0.55, lum, 0.0)
    src = img[..., 0:3] * img[..., 3:4] * bright[..., None]
    glow = src.copy()
    for radius in (3, 6, 12):
        b = src
        for _ in range(3):  # box blur x3 ~ gaussian
            b = _box(_box(b, radius, 0), radius, 1)
        glow += b * 0.7
    a = np.clip(img[..., 3:4] + glow.max(axis=2, keepdims=True), 0.0, 1.0)
    rgb_premul = img[..., 0:3] * img[..., 3:4] + glow
    out = np.zeros_like(img)
    out[..., 0:3] = np.clip(rgb_premul / np.maximum(a, 1e-4), 0.0, 1.0)
    out[..., 3:4] = a
    return out


def _box(x, r, axis):
    k = 2 * r + 1
    pad = [(0, 0)] * x.ndim
    pad[axis] = (r + 1, r)
    c = np.cumsum(np.pad(x, pad, mode="constant"), axis=axis)
    hi = np.take(c, range(k, c.shape[axis]), axis=axis)
    lo = np.take(c, range(0, c.shape[axis] - k), axis=axis)
    return (hi - lo) / k


def main(fx=None, review_name="fx_review.png", big_names=("wave", "nova")):
    fx = fx or FX
    argv = sys.argv[sys.argv.index("--") + 1:]
    out_dir, sheets = argv[0], argv[1]
    names = argv[2:] or list(fx)
    os.makedirs(out_dir, exist_ok=True)
    strips = []
    for name in names:
        fn, n = fx[name]
        big = name in big_names  # wide effects need a 512 frame (halved for the review)
        fs = F * 2 if big else F
        frames, review = [], []
        for f in range(n):
            C.reset()
            _em.clear()
            scene = bpy.context.scene
            scene.cycles.samples = 16
            cam = C.camera(fs, fs, base_from_bottom=fs // 2 - 40 if big else F - 196, ss=1)
            cam.data.ortho_scale /= 2
            C.lights()
            rng = C.rng(sum(map(ord, name)) * 13 + f)
            fn(f, n, rng)
            V.voxelize([o for o in bpy.data.objects if o.type == "MESH"], 0.022727, world=True)
            path = os.path.join(out_dir, f"_{name}_{f}.png")
            scene.render.filepath = path
            bpy.ops.render.render(write_still=True)
            img = C.load_rgba(path)
            if name != "cloud":  # the cloud is tinted in game; no glow
                img = bloom(img)
            frames.append(img)
            review.append(img.reshape(F, 2, F, 2, 4).mean(axis=(1, 3)) if big else img)
        C.save_rgba(np.concatenate(frames, axis=1), os.path.join(out_dir, f"{name}.png"))
        strips.append(np.concatenate(review, axis=1))
        print("fx", name, flush=True)
    hero = None
    for layer_name in ("clothes", "male_head1", "staff"):
        layer = C.load_rgba(os.path.join(sheets, f"{layer_name}.png"))[5 * F:6 * F, 0:F]
        if hero is None:
            hero = layer.copy()
        else:
            a = layer[..., 3:4]
            hero[..., 0:3] = layer[..., 0:3] * a + hero[..., 0:3] * (1.0 - a)
            hero[..., 3:4] = np.maximum(hero[..., 3:4], a)
    width = F * (1 + max(s.shape[1] // F for s in strips))
    sheet = np.zeros((F * len(strips), width, 4), dtype=np.float32)
    sheet[..., 0:3] = (0.08, 0.08, 0.1)
    sheet[..., 3] = 1.0
    for i, s in enumerate(strips):
        for img, x in ((hero, 0), (s, F)):
            region = sheet[i * F:(i + 1) * F, x:x + img.shape[1]]
            a = img[..., 3:4]
            region[..., 0:3] = img[..., 0:3] * a + region[..., 0:3] * (1.0 - a)
    C.save_rgba(sheet, os.path.join(out_dir, review_name))
    print("review ->", os.path.join(out_dir, review_name), flush=True)


if __name__ == "__main__":
    main()
