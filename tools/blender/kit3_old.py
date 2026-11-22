"""Kit v3 Garden District remodel of the last kit v2 designs: loom, kiln, smelter, oven, cart, potter's and spinning
wheels, dye / tanning vats (furniture), crops and scarecrow (docks_farm), ale stake, fountain, gallows and haystack
(props). Same ids, footprints, frames and anchors as kit v2; the fountain keeps its jets, basin and bowl heights
(so the fountain_water frames still fit). Fire flames (fire_small / fire_big) are separate sprites, untouched.
Builders are reached through kit3_furn.FURN, kit3_props.props_builder and kit3_terrain.builder.
"""
import math
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.append(HERE)
import kit3_props as PR  # noqa: E402
from kit3_props import m, planks, lathe, post, stone_mass, ball, beam_between, ring, sack  # noqa: E402
from kit3_style import Vox, sub, put, erase, box, hsh, GV  # noqa: E402


def _t(f=0.1, k=0.06):
    """Tone jitter by board along x."""
    return lambda s: (hsh(np.floor(s.X / k), np.floor(s.Y / k), np.floor(s.Z / k)) - 0.5) * f


def grain(s, w=0.03, f=0.14, seed=1):
    return (hsh(np.floor((s.X + s.Y) / w), seed) - 0.5) * f


def coals(S, x0, x1, y0, y1, z, h=0.03):
    s = sub(S, x0, x1, y0, y1, z, z + h)
    hot = hsh(np.floor(s.X / 0.025), np.floor(s.Y / 0.025), 5) > 0.4
    put(S, s, True, np.where(hot, m("ember"), m("coal")), 0.0, glow=hot, noise=0.1)


def hoop(S, cx, cy, z, R, r=0.012, name="iron"):
    ring(S, cx, cy, z, R, r, "xy", name, tone=0.02)


def brick_dome(S, cx, cy, z0, rx, ry, rz, seed=1, rows=0.07, ncol=28, a="brick", b="clay", zmin=None):
    """Brick-coursed ellipsoid dome (upper half), mortar joints recessed."""
    s = sub(S, cx - rx - 0.04, cx + rx + 0.04, cy - ry - 0.04, cy + ry + 0.04, z0, z0 + rz + 0.04)
    if s is None:
        return
    d = np.sqrt(((s.X - cx) / rx) ** 2 + ((s.Y - cy) / ry) ** 2 + ((s.Z - z0) / rz) ** 2)
    r = np.floor((s.Z - z0) / rows)
    ang = np.arctan2(s.Y - cy, s.X - cx) / (2 * math.pi)
    nc = np.maximum(3, np.round(ncol * np.sqrt(np.clip(1 - ((r + 0.5) * rows / rz) ** 2, 0.05, 1))))
    u = (ang + 0.5) * nc + (r % 2) * 0.5
    bi = np.floor(u)
    mort = (((s.Z - z0) / rows - r) < 0.17) | ((u - bi) < 0.09)
    mk = (d <= 1.0) & ~(mort & (d > 0.93))
    h = hsh(r, bi, seed)
    mm = np.where(mort, m("mortar"), np.where(h > 0.55, m(a), m(b)))
    put(S, s, mk, mm, np.where(mort, -0.05, (h - 0.5) * 0.2), noise=0.025)


def tapered_masonry(S, cx, cy, h0, h1, z0, z1, rowh=0.1, bw=0.19, a="stone", b="stoned", seed=1):
    s = sub(S, cx - h0 - 0.02, cx + h0 + 0.02, cy - h0 - 0.02, cy + h0 + 0.02, z0, z1)
    f = (s.Z - z0) / (z1 - z0)
    rr = h0 + (h1 - h0) * f
    dx, dy = np.abs(s.X - cx), np.abs(s.Y - cy)
    r = np.floor((s.Z - z0) / rowh)
    u = (s.X + s.Y) + (r % 2) * bw * 0.5
    bi = np.floor(u / bw)
    mort = (((s.Z - z0) - r * rowh) < 1.2 * GV) | ((u - bi * bw) < 1.2 * GV)
    face = rr - np.maximum(dx, dy)
    mk = (dx <= rr) & (dy <= rr) & ~(mort & (face < 1.2 * GV))
    h = hsh(r, bi, seed)
    put(S, s, mk, np.where(mort, m("mortar"), np.where(h > 0.5, m(a), m(b))), np.where(mort, -0.04, (h - 0.5) * 0.2), noise=0.02)


def vat_boards(S, cx, cy, z0, z1, rfn, hooprows, seed=1, bulge=0.0, mask=None):
    """Stave vessel with iron hoops at heights `hooprows`."""
    def nm(s, r, a):
        hp = np.zeros(s.Z.shape, bool)
        for z in hooprows:
            hp |= np.abs(s.Z - z) < 1.4 * GV
        return np.where(hp & (r > rfn(s.Z) - 3 * GV), m("iron"), m("barrel"))

    def tn(s, r, a):
        st = a / (2 * math.pi) * 18
        idx, fr = np.floor(st), st - np.floor(st)
        return (hsh(idx, seed) - 0.5) * 0.17 - (fr < 0.07) * 0.2

    lathe(S, cx, cy, z0, z1, lambda Z: rfn(Z) + GV * sum((np.abs(Z - z) < 1.4 * GV) for z in hooprows), nm, tn, mask=mask)


# --------------------------------------------------------------------------------------------------------------
# Furniture (frame: built facing -Y, origin cell centre)
# --------------------------------------------------------------------------------------------------------------
def F_loom(S):
    for x in (-0.4, 0.4):                                      # side frames: posts, stretchers, feet
        for y in (-0.27, 0.27):
            post(S, x, y, 0.0, 1.45, 0.04, "woodd", seed=int(x * 5 + y * 7) + 3)
        box(S, x - 0.035, x + 0.035, -0.3, 0.3, 0.12, 0.19, m("woodd"), tone=_t(0.12))
        box(S, x - 0.03, x + 0.03, -0.3, 0.3, 0.75, 0.8, m("woodd"), tone=_t(0.12))
        box(S, x - 0.04, x + 0.04, -0.34, 0.34, 0.0, 0.05, m("woodd"), tone=_t(0.12))
        box(S, x - 0.04, x + 0.04, -0.3, 0.3, 1.38, 1.46, m("woodd"), tone=_t(0.12))
    for y, z in ((0.27, 1.28), (-0.27, 1.28)):                  # warp beam (back) and top rails
        beam_between(S, (-0.44, y, z), (0.44, y, z), 0.035, "wood", 0.02)
    beam_between(S, (-0.44, -0.22, 0.72), (0.44, -0.22, 0.72), 0.04, "wood", 0.0)         # cloth beam
    for x in (-0.44, 0.44):                                    # iron pegs
        beam_between(S, (x, -0.22, 0.72), (x + 0.04 * np.sign(x), -0.22, 0.72), 0.02, "iron", 0.0)
    # warp threads: a sloped sheet of fine linen threads from the warp beam down to the cloth beam
    s = sub(S, -0.37, 0.37, -0.26, 0.28, 0.7, 1.3)
    ty = np.clip((1.28 - s.Z) / (1.28 - 0.72), 0, 1)
    plane = 0.27 - 0.49 * ty
    thr = (np.abs(s.Y - plane) < 0.7 * GV) & (((s.X + 0.37) / 0.022) % 1 < 0.6)
    put(S, s, thr & (ty < 0.6), m("linen"), (hsh(np.floor(s.X / 0.022)) - 0.5) * 0.12, noise=0.02)
    # woven cloth: striped red / ochre / blue plaid on the front part
    cl = (np.abs(s.Y - plane) < 1.0 * GV) & (ty >= 0.55)
    stripe = np.floor((s.X + 0.37) / 0.07)
    wf = np.floor(s.Z / 0.05)
    col = np.where(stripe % 4 == 0, m("blue"), np.where(stripe % 4 == 2, m("ochre"), m("red")))
    put(S, s, cl, np.where(wf % 6 == 0, m("cream"), col), (hsh(np.floor(s.X / 0.02), wf) - 0.5) * 0.14, noise=0.03)
    # heddle frame (shafts) hanging in the shed, shuttle
    for z in (0.95, 1.18):
        box(S, -0.36, 0.36, -0.01, 0.025, z, z + 0.035, m("wood"), tone=_t(0.1))
    for x in (-0.36, 0.36):
        box(S, x - 0.015, x + 0.015, -0.01, 0.025, 0.95, 1.22, m("wood"), tone=_t(0.1))
    s = sub(S, -0.36, 0.36, 0.0, 0.015, 0.97, 1.17)
    put(S, s, ((s.X + 0.36) / 0.04) % 1 < 0.25, m("rope"), 0.0, noise=0.03)
    box(S, -0.1, 0.05, -0.19, -0.14, 0.77, 0.8, m("stonel"), 0.0)                      # shuttle on the bench rail
    beam_between(S, (-0.14, -0.165, 0.8), (0.0, -0.165, 0.8), 0.014, "woodl", 0.05)
    # weaver's bench in front with a seat plank
    for x in (-0.3, 0.3):
        post(S, x, -0.46, 0.0, 0.42, 0.03, "woodd", seed=int(x * 9))
    planks(S, -0.38, 0.38, -0.56, -0.36, 0.4, 0.45, "wood", run="x", pw=0.08, seed=4)
    # comb beam and weights
    for x in (-0.3, -0.12, 0.12, 0.3):
        beam_between(S, (x, 0.27, 1.25), (x, 0.27, 1.0), 0.008, "rope", 0.0)
        ball(S, x, 0.27, 0.97, 0.03, 0.03, 0.04, "stoned", seed=int(x * 9) + 5)


def F_kiln(S):
    stone_mass(S, -0.46, 0.46, -0.46, 0.46, 0.0, 0.1, "stone", "stoned", rowh=0.1, bw=0.22, seed=11)
    brick_dome(S, 0, 0, 0.1, 0.42, 0.42, 1.0, seed=12, rows=0.07, ncol=30)
    s = sub(S, -0.42, 0.42, -0.42, 0.42, 0.1, 0.5)                                      # fire arch, hollowed
    arch = (np.abs(s.X) < 0.17) & ((s.Z < 0.27) | (np.hypot(s.X / 0.17, (s.Z - 0.27) / 0.17) < 1.0)) & (s.Y < -0.1)
    erase(S, s, arch)
    put(S, s, arch & (s.Y > -0.22), m("coal"), -0.02)
    coals(S, -0.14, 0.14, -0.4, -0.14, 0.1, 0.04)
    s = sub(S, -0.24, 0.24, -0.5, -0.3, 0.1, 0.5)                                       # stone arch surround
    a1 = (np.abs(s.X) < 0.24) & ((s.Z < 0.3) | (np.hypot(s.X / 0.24, (s.Z - 0.3) / 0.22) < 1.0))
    a2 = (np.abs(s.X) < 0.17) & ((s.Z < 0.27) | (np.hypot(s.X / 0.17, (s.Z - 0.27) / 0.17) < 1.0))
    put(S, s, a1 & ~a2, m("stonel"), (hsh(np.floor(s.X / 0.05), np.floor(s.Z / 0.05)) - 0.5) * 0.16)
    box(S, -0.28, 0.28, -0.5, -0.36, 0.0, 0.1, m("stoned"), tone=_t(0.14))             # hearth step
    for z in (0.3, 0.62):                                                               # iron binding hoops
        s = sub(S, -0.46, 0.46, -0.46, 0.46, z - 0.015, z + 0.015)
        rr = np.hypot(s.X, s.Y)
        dm = 0.42 * np.sqrt(np.clip(1 - ((z - 0.1) / 1.0) ** 2, 0, 1)) + 0.02
        put(S, s, (np.abs(rr - dm) < 1.1 * GV) & ~((s.Y < -0.2) & (np.abs(s.X) < 0.3)), m("iron"), 0.03)
    lathe(S, 0, 0, 1.0, 1.13, lambda Z: 0.13 - 0.0 * Z, "brick", lambda s, r, a: (hsh(np.floor(a * 3), np.floor(s.Z / 0.05)) - 0.5) * 0.2,
          mask=lambda s, r, a: r > 0.07)                                                  # vent collar
    box(S, -0.05, 0.05, 0.38, 0.5, 0.06, 0.26, m("woodd"), tone=_t(0.1))                # spare wood stack
    for k in range(3):
        beam_between(S, (-0.2 + k * 0.17, 0.46, 0.1), (-0.2 + k * 0.17, 0.2, 0.1), 0.03, "log", 0.02)


def F_oven(S):
    stone_mass(S, -0.46, 0.46, -0.32, 0.42, 0.0, 0.5, "stone", "stoned", rowh=0.12, bw=0.24, seed=13)
    box(S, -0.48, 0.48, -0.34, 0.44, 0.47, 0.52, m("stonel"), tone=_t(0.12))            # slab
    brick_dome(S, 0, 0.05, 0.52, 0.4, 0.38, 0.62, seed=14, rows=0.065, ncol=26, a="brick", b="clay")
    s = sub(S, -0.2, 0.2, -0.45, 0.1, 0.5, 0.95)                                        # mouth, hollowed
    op = (np.abs(s.X) < 0.15) & ((s.Z < 0.62) | (np.hypot(s.X / 0.15, (s.Z - 0.62) / 0.13) < 1.0)) & (s.Z > 0.52)
    erase(S, s, op & (s.Y < 0.0))
    put(S, s, op & (s.Y >= -0.1) & (s.Y < 0.0), m("coal"), -0.02)
    coals(S, -0.12, 0.12, -0.3, -0.04, 0.52, 0.03)
    s = sub(S, -0.24, 0.24, -0.46, -0.26, 0.5, 0.95)                                    # arch surround
    a1 = (np.abs(s.X) < 0.22) & ((s.Z < 0.64) | (np.hypot(s.X / 0.22, (s.Z - 0.64) / 0.2) < 1.0))
    a2 = (np.abs(s.X) < 0.15) & ((s.Z < 0.62) | (np.hypot(s.X / 0.15, (s.Z - 0.62) / 0.13) < 1.0))
    put(S, s, a1 & ~a2 & (s.Z > 0.5), m("stonel"), (hsh(np.floor(s.X / 0.05), np.floor(s.Z / 0.05)) - 0.5) * 0.16)
    stone_mass(S, 0.28, 0.44, 0.0, 0.2, 0.9, 1.65, "brick", "mortar", rowh=0.075, bw=0.16, seed=15)   # flue
    box(S, 0.26, 0.46, -0.02, 0.22, 1.65, 1.7, m("stonel"), tone=0.0)
    box(S, 0.3, 0.42, 0.04, 0.16, 1.7, 1.78, m("iron"), tone=0.02)                      # rain cap
    beam_between(S, (-0.4, -0.38, 0.5), (-0.34, -0.12, 1.4), 0.016, "woodl", 0.03)      # bread peel
    box(S, -0.45, -0.3, -0.4, -0.33, 0.5, 0.52, m("woodl"), tone=0.0)


def F_smelter(S):
    stone_mass(S, -0.5, 0.5, -0.5, 0.5, 0.0, 0.3, "stone", "stoned", rowh=0.14, bw=0.26, seed=16)
    tapered_masonry(S, 0, 0, 0.42, 0.28, 0.3, 1.9, rowh=0.1, bw=0.2, seed=17)
    for z in (0.55, 1.05, 1.55):                                                        # iron tie bands
        for dx in (-1, 1):
            rr = 0.42 + (0.28 - 0.42) * (z - 0.3) / 1.6
            box(S, dx * rr - 0.014 + (0.014 if dx < 0 else -0.0) * 0, dx * rr + 0.016, -rr, rr, z - 0.025, z + 0.025, m("iron"), tone=0.03)
            box(S, -rr, rr, dx * rr - 0.014, dx * rr + 0.016, z - 0.025, z + 0.025, m("iron"), tone=0.03)
    s = sub(S, -0.2, 0.2, -0.5, -0.1, 0.3, 0.75)                                        # charging arch and fire mouth
    op = (np.abs(s.X) < 0.15) & ((s.Z < 0.5) | (np.hypot(s.X / 0.15, (s.Z - 0.5) / 0.14) < 1.0)) & (s.Z > 0.32)
    erase(S, s, op)
    put(S, s, op & (s.Y > -0.2), m("coal"), -0.03)
    coals(S, -0.13, 0.13, -0.42, -0.2, 0.32, 0.05)
    s = sub(S, -0.24, 0.24, -0.52, -0.38, 0.3, 0.75)
    a1 = (np.abs(s.X) < 0.22) & ((s.Z < 0.52) | (np.hypot(s.X / 0.22, (s.Z - 0.52) / 0.2) < 1.0))
    a2 = (np.abs(s.X) < 0.15) & ((s.Z < 0.5) | (np.hypot(s.X / 0.15, (s.Z - 0.5) / 0.14) < 1.0))
    put(S, s, a1 & ~a2, m("stonel"), (hsh(np.floor(s.X / 0.05), np.floor(s.Z / 0.05)) - 0.5) * 0.16)
    # top: stone rim with glowing throat and coal
    box(S, -0.3, 0.3, -0.3, 0.3, 1.88, 1.96, m("stonel"), tone=_t(0.12))
    s = sub(S, -0.2, 0.2, -0.2, 0.2, 1.88, 1.98)
    erase(S, s, (np.hypot(s.X, s.Y) < 0.17) & (s.Z > 1.9))
    put(S, s, (np.hypot(s.X, s.Y) < 0.17) & (s.Z <= 1.94) & (s.Z > 1.9), m("ember"), 0.0, glow=True)
    # bellows on the right: leather bag between two boards, iron nozzle into the base
    planks(S, 0.5, 0.95, -0.2, 0.2, 0.2, 0.26, "wood", run="x", pw=0.07, seed=18)
    s = sub(S, 0.5, 0.95, -0.2, 0.2, 0.26, 0.62)
    f = (s.X - 0.5) / 0.45
    put(S, s, (np.abs(s.Y) < 0.2 * (1 - 0.7 * f) - 0.02) & (s.Z < 0.26 + 0.36 * (1 - 0.8 * f) * (1 - (np.abs(s.Y) / 0.2) ** 2)) & (np.abs(s.Y) > 0.0) | (np.abs(s.Y) <= 0.0) & (s.Z < 0.5),
        m("leather"), ((hsh(np.floor(s.Z / 0.03), np.floor(s.Y / 0.05))) - 0.5) * 0.18)
    planks(S, 0.5, 0.95, -0.2, 0.2, 0.62, 0.67, "wood", run="x", pw=0.07, seed=19)
    beam_between(S, (0.5, 0.0, 0.42), (0.2, -0.1, 0.42), 0.03, "iron", 0.02)          # nozzle (tuyere)
    beam_between(S, (0.92, 0.0, 0.66), (1.0, 0.0, 0.95), 0.02, "woodl", 0.0)           # handle
    beam_between(S, (1.0, -0.15, 0.95), (1.0, 0.15, 0.95), 0.02, "woodl", 0.0)
    for y in (-0.2, 0.2):
        box(S, 0.5, 0.95, y - 0.01, y + 0.01, 0.26, 0.62, m("iron"), 0.0)             # iron straps
    # slag spout and cast pig on the floor
    box(S, -0.08, 0.08, -0.62, -0.5, 0.28, 0.31, m("iron2"), tone=0.0)
    ball(S, -0.35, -0.62, 0.05, 0.14, 0.06, 0.05, "iron2", seed=7)


def F_cart(S):
    # bed: planked floor on two long rails, side boards with stakes
    for y in (-0.28, 0.28):
        box(S, -0.35, 1.35, y - 0.035, y + 0.035, 0.32, 0.4, m("woodd"), tone=_t(0.12))
    planks(S, -0.3, 1.3, -0.3, 0.3, 0.4, 0.45, "wood", run="x", pw=0.09, seed=21)
    for y in (-0.32, 0.29):
        planks(S, -0.3, 1.3, y, y + 0.03, 0.45, 0.7, "wood", run="x", pw=0.08, seed=22 + int(y * 9))
    for y in (-0.32, 0.29):
        for x in (-0.28, 0.2, 0.5, 0.8, 1.28):
            post(S, x, y + 0.015, 0.45, 0.8, 0.028, "woodd", seed=int(x * 9 + y * 5))
    planks(S, -0.32, -0.27, -0.3, 0.3, 0.45, 0.7, "wood", run="y", pw=0.08, seed=26)    # tail board
    # axle under the bed and two spoked wheels with iron tyres
    beam_between(S, (0.5, -0.4, 0.33), (0.5, 0.4, 0.33), 0.035, "woodd", 0.0)
    for y in (-0.38, 0.38):
        s = sub(S, 0.14, 0.86, y - 0.035, y + 0.035, 0.0, 0.7)
        dx, dz = s.X - 0.5, s.Z - 0.33
        rr = np.hypot(dx, dz)
        a = (np.arctan2(dz, dx) + math.pi) / (2 * math.pi) * 12
        spoke = np.abs(((a % 1) - 0.5)) * rr < 0.016
        put(S, s, ((rr <= 0.355) & (rr > 0.325)), m("iron"), 0.03)
        put(S, s, ((rr <= 0.325) & (rr > 0.27)), m("woodd"), (hsh(np.floor(a * 1.0)) - 0.5) * 0.2)
        put(S, s, (rr <= 0.27) & (rr > 0.06) & (np.abs((a % 1) - 0.5) * rr < 0.022), m("wood"), 0.0)
        put(S, s, rr <= 0.07, m("woodd"), 0.0)
        put(S, s, rr <= 0.03, m("iron"), 0.0)
    # shafts forward to -X, with a cross-bar and a leather trace
    for y in (-0.2, 0.2):
        beam_between(S, (0.4, y, 0.4), (-0.75, y, 0.62), 0.03, "woodd", 0.02)
        beam_between(S, (-0.75, y, 0.62), (-0.82, y, 0.6), 0.034, "iron", 0.0)
    beam_between(S, (-0.55, -0.2, 0.58), (-0.55, 0.2, 0.58), 0.022, "wood", 0.0)
    # load: sacks, straw bundle, rope lashing
    sack(S, 0.15, 0.1, 0.45, r=0.17, h=0.36, seed=3)
    sack(S, 0.55, -0.1, 0.45, r=0.17, h=0.34, seed=5, name="cream")
    ball(S, 0.95, 0.0, 0.62, 0.3, 0.22, 0.17, "straw", seed=4, rough=0.35)
    ball(S, 0.95, 0.05, 0.66, 0.24, 0.18, 0.12, "hay", seed=9, rough=0.3)
    beam_between(S, (0.3, -0.32, 0.7), (0.9, 0.3, 0.74), 0.01, "rope", 0.0)
    beam_between(S, (0.3, 0.3, 0.7), (0.9, -0.32, 0.74), 0.01, "rope", 0.0)


def F_potters_wheel(S):
    # timber frame: four legs, stretchers, lower kick wheel
    for x in (-0.22, 0.22):
        for y in (-0.22, 0.12):
            post(S, x, y, 0.0, 0.62, 0.032, "woodd", seed=int(x * 9 + y * 7) + 5)
    for z in (0.12, 0.5):
        for y in (-0.22, 0.12):
            box(S, -0.24, 0.24, y - 0.02, y + 0.02, z, z + 0.04, m("woodd"), tone=_t(0.1))
        for x in (-0.22, 0.22):
            box(S, x - 0.02, x + 0.02, -0.24, 0.14, z, z + 0.04, m("woodd"), tone=_t(0.1))
    lathe(S, 0, -0.05, 0.16, 0.24, lambda Z: 0.25, "wood", lambda s, r, a: (hsh(np.floor(a * 2.5), 8) - 0.5) * 0.1,
          mask=lambda s, r, a: (r > 0.04) & ~((r > 0.22) & (s.Z < 0.18)))                 # flywheel, rimmed
    lathe(S, 0, -0.05, 0.24, 0.27, lambda Z: 0.04, "woodd", 0.0)
    beam_between(S, (0, -0.05, 0.16), (0, -0.05, 0.66), 0.018, "iron", 0.0)             # spindle
    lathe(S, 0, -0.05, 0.64, 0.7, lambda Z: 0.17, "stonel", lambda s, r, a: (hsh(np.floor(a * 3), 2) - 0.5) * 0.1)   # wheel-head
    # wet clay vase being thrown
    lathe(S, 0, -0.05, 0.7, 0.98, lambda Z: 0.045 + 0.06 * np.sin(np.clip((Z - 0.7) / 0.2, 0, 1) * math.pi) + 0.01 * (Z > 0.94),
          "clay", lambda s, r, a: (hsh(np.floor(s.Z / 0.015)) - 0.5) * 0.1,
          mask=lambda s, r, a: ~((s.Z > 0.95) & (r < 0.04)))
    # seat and splash tub
    planks(S, -0.2, 0.2, 0.2, 0.42, 0.4, 0.45, "wood", run="x", pw=0.07, seed=30)
    for x in (-0.15, 0.15):
        post(S, x, 0.3, 0.0, 0.4, 0.028, "woodd", seed=int(x * 9))
    lathe(S, 0.38, -0.2, 0.55, 0.65, lambda Z: 0.1 + 0.02 * (Z - 0.55) / 0.1, "barrel", lambda s, r, a: (hsh(np.floor(a * 2), 4) - 0.5) * 0.1,
          mask=lambda s, r, a: ~((s.Z > 0.62) & (r < 0.09)))
    lathe(S, 0.38, -0.2, 0.62, 0.64, lambda Z: 0.088, "water", 0.0)
    for x in (0.38,):
        box(S, x - 0.1, x + 0.1, -0.3, -0.1, 0.5, 0.55, m("woodd"), 0.0)


def F_spinning_wheel(S):
    # base board on four turned legs, upright maidens, flyer and bobbin, big drive wheel at the side
    planks(S, -0.14, 0.14, -0.32, 0.36, 0.2, 0.25, "wood", run="y", pw=0.07, seed=31)
    for x in (-0.1, 0.1):
        for y in (-0.28, 0.32):
            post(S, x, y, 0.0, 0.2, 0.026, "woodd", seed=int(x * 9 + y * 5) + 11)
    cy, cz, R = -0.08, 0.64, 0.3
    ring(S, 0.0, cy, cz, R, 0.017, "yz", "wood", tone=0.02)
    ring(S, 0.0, cy, cz, R - 0.035, 0.009, "yz", "woodd", tone=0.0)
    for k in range(12):
        a = k * math.pi / 6
        beam_between(S, (0.0, cy, cz), (0.0, cy + (R - 0.02) * math.cos(a), cz + (R - 0.02) * math.sin(a)), 0.011, "woodl", 0.0)
    beam_between(S, (-0.06, cy, cz), (0.06, cy, cz), 0.032, "woodd", 0.0)                 # hub
    beam_between(S, (-0.1, cy, cz), (0.1, cy, cz), 0.011, "iron", 0.0)                    # axle
    for x in (-0.1, 0.1):                                                                 # frame uprights to the axle
        beam_between(S, (x, -0.28, 0.25), (x, cy, cz), 0.022, "woodd", 0.0)
        beam_between(S, (x, 0.3, 0.25), (x, 0.24, 0.62), 0.02, "woodd", 0.0)
    box(S, -0.1, 0.1, 0.2, 0.28, 0.55, 0.62, m("woodd"), tone=_t(0.1))
    box(S, -0.1, 0.1, 0.3, 0.38, 0.75, 0.8, m("woodd"), tone=_t(0.1))
    for x in (-0.07, 0.07):                                                               # maidens
        post(S, x, 0.34, 0.56, 0.78, 0.014, "wood", seed=int(x * 20))
    beam_between(S, (0.0, 0.18, 0.66), (0.0, 0.5, 0.66), 0.012, "iron", 0.0)             # spindle
    lathe(S, 0.0, 0.3, 0.6, 0.72, lambda Z: 0.04, "linen", lambda s, r, a: (hsh(np.floor(s.Z / 0.01)) - 0.5) * 0.12,
          mask=lambda s, r, a: r > 0.0)
    for dz in (-0.04, 0.04):
        beam_between(S, (0.0, 0.28, 0.66 + dz), (0.0, 0.5, 0.66 + 1.4 * dz), 0.008, "woodl", 0.0)   # flyer arms
    beam_between(S, (0.035, cy + R, cz), (0.035, 0.3, 0.66), 0.005, "rope", 0.0)          # drive band (top run)
    beam_between(S, (0.035, cy - R, cz), (0.035, 0.3, 0.64), 0.005, "rope", 0.0)
    beam_between(S, (0.0, -0.3, 0.1), (0.0, -0.26, 0.22), 0.012, "woodd", 0.0)            # treadle link
    box(S, -0.1, 0.1, -0.34, -0.2, 0.03, 0.07, m("woodd"), tone=_t(0.1))                  # treadle
    # distaff on a stick with a flax tuft
    beam_between(S, (0.1, 0.32, 0.78), (0.12, 0.2, 1.15), 0.01, "woodd", 0.0)
    ball(S, 0.12, 0.2, 1.1, 0.06, 0.06, 0.1, "linen", seed=5, rough=0.4)


def F_dye_vat(S):
    vat_boards(S, 0, 0, 0.0, 0.52, lambda Z: 0.33 + 0.012 * np.sin(np.clip(Z / 0.52, 0, 1) * math.pi), (0.1, 0.25, 0.42), seed=3,
               mask=lambda s, r, a: ~((s.Z > 0.5) & (r < 0.3)))
    lathe(S, 0, 0, 0.44, 0.49, lambda Z: 0.31, "purple",
          lambda s, r, a: (hsh(np.floor(s.X / 0.035), np.floor(s.Y / 0.035)) - 0.5) * 0.14 + 0.05 * np.sin(r * 24), mask=lambda s, r, a: r > 0.0)
    lathe(S, 0, 0, 0.5, 0.53, lambda Z: 0.35, "wood", 0.04, mask=lambda s, r, a: r > 0.3)   # lip
    for a0 in (0.3, 2.1, 3.9, 5.2):                                                         # dye drips down the staves
        s = sub(S, -0.4, 0.4, -0.4, 0.4, 0.26, 0.52)
        ang = np.arctan2(s.Y, s.X)
        d = np.abs(((ang - a0 + math.pi) % (2 * math.pi)) - math.pi)
        put(S, s, (d < 0.07) & (s.Z > 0.52 - 0.12 * (1 + math.sin(a0 * 5))) & (np.hypot(s.X, s.Y) > 0.32) & (np.hypot(s.X, s.Y) < 0.37),
            m("purple"), -0.05)
    beam_between(S, (0.1, 0.0, 0.46), (0.3, 0.32, 1.3), 0.02, "woodl", 0.02)                # stirring paddle
    box(S, 0.08, 0.14, -0.03, 0.03, 0.4, 0.58, m("woodl"), tone=0.0)
    # cloth skein over a drying bar at the back
    beam_between(S, (-0.34, 0.36, 0.9), (0.34, 0.36, 0.9), 0.018, "woodd", 0.0)
    for x in (-0.34, 0.34):
        post(S, x, 0.36, 0.0, 0.9, 0.025, "woodd", seed=int(x * 9))
    s = sub(S, -0.25, 0.1, 0.33, 0.39, 0.5, 0.92)
    put(S, s, (s.Z > 0.5 + 0.1 * np.sin(s.X * 14)), m("blue"), (hsh(np.floor(s.X / 0.03)) - 0.5) * 0.14)


def F_tanning_vat(S):
    planks(S, -0.38, 0.38, -0.3, 0.3, 0.0, 0.5, "wood", run="z", pw=0.085, seed=33)
    for x in (-0.38, 0.38):
        for y in (-0.3, 0.3):
            post(S, x, y, 0.0, 0.56, 0.035, "woodd", seed=int(x * 9 + y * 5) + 21)
    for z in (0.12, 0.36):
        box(S, -0.4, 0.4, -0.32, -0.29, z, z + 0.03, m("iron"), 0.03)
        box(S, -0.4, 0.4, 0.29, 0.32, z, z + 0.03, m("iron"), 0.03)
    s = sub(S, -0.34, 0.34, -0.26, 0.26, 0.44, 0.49)
    put(S, s, True, m("leather"), (hsh(np.floor(s.X / 0.05), np.floor(s.Y / 0.05)) - 0.5) * 0.2 + 0.06 * np.sin(s.X * 16 + s.Y * 9))
    # hides folded over the rim, bark chips
    for k, (x, c) in enumerate(((-0.18, "leather"), (0.1, "clay"), (0.26, "leather"))):
        s = sub(S, x - 0.09, x + 0.09, -0.36, -0.2, 0.3, 0.55)
        put(S, s, (np.abs(s.Y + 0.28 + 0.0) < 0.07) & (s.Z < 0.5 + 0.0) & (s.Z > 0.3 + 0.1 * np.abs(s.X - x) * 3), m(c), (hsh(np.floor(s.X / 0.04), k) - 0.5) * 0.2)
        box(S, x - 0.09, x + 0.09, -0.34, -0.29, 0.5, 0.54, m(c), tone=(hsh(k, 7) - 0.5) * 0.2)
    for k in range(7):
        ball(S, -0.28 + (hsh(k, 3) * 0.56), -0.12 + hsh(k, 4) * 0.24, 0.5, 0.03, 0.025, 0.012, "endgrain", seed=k)
    beam_between(S, (0.34, 0.1, 0.5), (0.46, -0.1, 1.1), 0.016, "woodd", 0.0)              # liquor pole
    box(S, 0.38, 0.46, -0.1, 0.16, 0.5, 0.58, m("woodd"), tone=0.0)
    beam_between(S, (-0.3, 0.3, 0.5), (-0.46, 0.34, 0.95), 0.014, "woodd", 0.0)            # scraping beam
    box(S, -0.5, -0.4, 0.28, 0.4, 0.94, 0.98, m("iron"), 0.0)


# --------------------------------------------------------------------------------------------------------------
# Docks / farm
# --------------------------------------------------------------------------------------------------------------
def crop_row(kind, seed=1):
    S = Vox(-0.5, 0.5, -0.5, 0.5, 0.9)
    s = sub(S, -0.5, 0.5, -0.5, 0.5, 0.0, 0.06)
    ridge = 0.5 + 0.5 * np.cos((s.Y + 0.33) / 0.33 * 2 * math.pi)                        # furrows: ridges under each row
    put(S, s, s.Z <= 0.025 + 0.035 * ridge, m("dirt"), (hsh(np.floor(s.X / 0.03), np.floor(s.Y / 0.03), 2) - 0.5) * 0.3 - 0.06 * (1 - ridge), noise=0.04)
    for k in range(3):
        y = -0.33 + k * 0.33
        if kind == "wheat":
            for j in range(26):
                x = -0.46 + (j % 13) * 0.075 + (hsh(j, k, seed) - 0.5) * 0.03 + (j // 13) * 0.03
                yy = y + ((j // 13) - 0.5) * 0.09 + (hsh(j, k, 4) - 0.5) * 0.03
                h = 0.5 + hsh(j, k, 5) * 0.14
                lean = (hsh(j, k, 6) - 0.5) * 0.1
                beam_between(S, (x, yy, 0.05), (x + lean, yy, h), 0.007, "straw", (hsh(j, k) - 0.5) * 0.16)
                beam_between(S, (x + lean, yy, h - 0.02), (x + lean * 1.2, yy, h + 0.11), 0.016, "ochre", (hsh(j, k, 9) - 0.5) * 0.2)
                if j % 3 == 0:
                    beam_between(S, (x, yy, 0.18), (x + 0.07, yy, 0.38), 0.006, "foliage3", 0.0)
        elif kind == "corn":
            for j in range(5):
                x = -0.4 + j * 0.2 + (hsh(j, k, 1) - 0.5) * 0.04
                h = 0.74 + hsh(j, k, 2) * 0.1
                beam_between(S, (x, y, 0.04), (x, y, h), 0.013, "foliage2", 0.0)
                for q in range(4):
                    a = q * 1.6 + hsh(j, k, q) * 1.2
                    z0 = 0.2 + q * 0.13
                    beam_between(S, (x, y, z0), (x + 0.15 * math.cos(a), y + 0.15 * math.sin(a), z0 - 0.07 + 0.1), 0.008, "foliage1" if q % 2 else "foliage3", 0.0)
                ball(S, x + 0.025, y, 0.5, 0.025, 0.025, 0.07, "ochre", seed=j + k, rough=0.1)
                beam_between(S, (x, y, h), (x + 0.04, y, h + 0.07), 0.012, "straw", 0.0)
        else:
            for j in range(3):
                x = -0.35 + j * 0.35
                for q, (dx, dy, dz, rr) in enumerate(((0, 0, 0.1, 0.12), (0.07, 0.03, 0.14, 0.09), (-0.06, -0.03, 0.15, 0.08))):
                    ball(S, x + dx, y + dy, dz, rr, rr, rr * 0.85, "foliage1" if (j + k + q) % 2 else "foliage2", seed=j + k * 5 + q, rough=0.35)
                for q in range(5):
                    a = q * 1.26 + j
                    beam_between(S, (x, y, 0.1), (x + 0.15 * math.cos(a), y + 0.15 * math.sin(a), 0.1 + 0.04), 0.01, "foliage3", 0.0)
    return S


def scarecrow():
    S = Vox(-0.5, 0.5, -0.3, 0.3, 1.9)
    box(S, -0.06, 0.06, -0.06, 0.06, 0.0, 0.1, m("woodd"), tone=_t(0.1))                   # mound
    post(S, 0, 0, 0.0, 1.62, 0.036, "woodd", seed=3)
    beam_between(S, (-0.46, 0, 1.28), (0.46, 0, 1.28), 0.026, "woodd", 0.02)
    # shirt: ragged patched tunic on the cross
    s = sub(S, -0.44, 0.44, -0.1, 0.1, 0.75, 1.4)
    body = (np.abs(s.X) < 0.17) & (s.Z < 1.36)
    arms = (np.abs(s.X) < 0.44 - 0.02 * np.abs(s.Z - 1.28) * 4) & (s.Z > 1.2) & (s.Z < 1.34)
    hem = 0.75 + 0.06 * hsh(np.floor(s.X / 0.04), 5)
    mk = (body | arms) & (s.Z > hem) & (np.abs(s.Y) < 0.08 - 0.02 * (arms & ~body))
    patch = ((np.abs(s.X - 0.07) < 0.05) & (np.abs(s.Z - 1.02) < 0.05)) | ((np.abs(s.X + 0.28) < 0.05) & (np.abs(s.Z - 1.26) < 0.04))
    put(S, s, mk, np.where(patch, m("ochre"), np.where(hsh(np.floor(s.X / 0.05), np.floor(s.Z / 0.05)) > 0.7, m("blue"), m("red"))),
        (hsh(np.floor(s.X / 0.03), np.floor(s.Z / 0.03)) - 0.5) * 0.16, noise=0.03)
    box(S, -0.17, 0.17, -0.085, 0.085, 0.98, 1.0, m("leather"), 0.0)                       # rope belt
    for x in (-0.45, 0.45):
        for k in range(5):
            beam_between(S, (x * 0.96, 0, 1.28), (x + (k - 2) * 0.02, (k % 2 - 0.5) * 0.04, 1.14 - 0.03 * (k % 3)), 0.007, "straw", 0.0)
    for x in (-0.12, 0.0, 0.12):
        for k in range(3):
            beam_between(S, (x, 0, 0.78), (x + (k - 1) * 0.02, 0, 0.62 - 0.03 * k), 0.007, "straw", 0.0)
    # sack head with stitched face, straw hat
    ball(S, 0, 0, 1.5, 0.12, 0.11, 0.13, "linen", seed=2, rough=0.12)
    s = sub(S, -0.08, 0.08, -0.14, -0.08, 1.42, 1.6)
    eyes = (np.abs(np.abs(s.X) - 0.04) < 0.012) & (np.abs(s.Z - 1.53) < 0.012)
    mouth = (np.abs(s.X) < 0.05) & (np.abs(s.Z - 1.44 - 0.01 * np.cos(s.X * 70)) < 0.008)
    put(S, s, (eyes | mouth) & (s.Y < -0.085), m("coal"), 0.0)
    lathe(S, 0, 0, 1.6, 1.64, lambda Z: 0.2, "straw", lambda s, r, a: (hsh(np.floor(a * 4), np.floor(r / 0.03)) - 0.5) * 0.2)   # brim
    lathe(S, 0, 0, 1.63, 1.76, lambda Z: 0.1 - 0.02 * (Z - 1.63) / 0.13, "straw", lambda s, r, a: (hsh(np.floor(a * 6), np.floor(s.Z / 0.03)) - 0.5) * 0.2)
    lathe(S, 0, 0, 1.64, 1.67, lambda Z: 0.105, "red", 0.0, mask=lambda s, r, a: r > 0.0)
    # a crow on the right arm
    ball(S, 0.34, 0.0, 1.4, 0.05, 0.035, 0.045, "coal", seed=3)
    ball(S, 0.38, 0.0, 1.45, 0.025, 0.022, 0.025, "coal", seed=4)
    beam_between(S, (0.41, 0.0, 1.45), (0.45, 0.0, 1.44), 0.008, "ochre", 0.0)
    beam_between(S, (0.3, 0.0, 1.4), (0.2, 0.0, 1.36), 0.012, "coal", 0.0)
    return S


# --------------------------------------------------------------------------------------------------------------
# Props
# --------------------------------------------------------------------------------------------------------------
def ale_stake():
    S = Vox(-0.15, 0.15, -0.9, 0.05, 2.6)
    box(S, -0.05, 0.05, -0.02, 0.05, 1.9, 2.3, m("iron"), tone=0.02)                       # wall plate
    beam_between(S, (0.0, -0.01, 2.0), (0.0, -0.8, 2.12), 0.034, "woodd", 0.02)           # pole
    beam_between(S, (0.0, -0.1, 1.86), (0.0, -0.5, 2.06), 0.014, "iron", 0.03)            # brace
    ring(S, 0.0, -0.3, 2.08, 0.06, 0.008, "yz", "iron", tone=0.03)
    ring(S, 0.0, -0.78, 2.1, 0.07, 0.01, "xz", "iron", tone=0.0)
    # bush of leaves and twigs, tied with rope, hung from the tip
    cx, cy, cz = 0.0, -0.78, 1.93
    for k, nm in enumerate(("foliage1", "foliage2", "foliage3", "foliage2", "foliage1")):
        ang = k * 1.26
        ball(S, cx + 0.05 * math.cos(ang), cy + 0.05 * math.sin(ang), cz - 0.03 * (k % 2), 0.1, 0.1, 0.12, nm, seed=k + 4, rough=0.55)
    for k in range(9):
        a = k * 0.7
        beam_between(S, (cx, cy, cz + 0.12), (cx + 0.16 * math.cos(a), cy + 0.16 * math.sin(a), cz - 0.06 + 0.05 * (k % 3)), 0.006, "woodl", 0.0)
    box(S, cx - 0.05, cx + 0.05, cy - 0.05, cy + 0.05, cz + 0.03, cz + 0.06, m("rope"), tone=0.0)
    return S


def fountain_body():
    S = Vox(-1.6, 1.6, -1.6, 1.6, 2.2)
    R = 1.35
    s = sub(S, -1.6, 1.6, -1.6, 1.6, 0.0, 0.64)
    rad = np.hypot(s.X, s.Y)
    ang = np.arctan2(s.Y, s.X)
    blk = np.floor((ang + math.pi) / (2 * math.pi) * 20)
    row = np.floor(s.Z / 0.2)
    # stepped paving ring, coursed basin wall with carved panels, moulded coping (heights as kit v2)
    put(S, s, (rad <= R + 0.2) & (rad > R) & (s.Z < 0.08), m("slab"), (hsh(np.floor(ang * 14), 7) - 0.5) * 0.14)
    wall = (rad <= R) & (rad > R - 0.22) & (s.Z <= 0.58)
    mortar = (((s.Z / 0.2) % 1) < 0.07) | ((((ang + math.pi) / (2 * math.pi) * 20) % 1) < 0.05)
    panel = (rad > R - 0.03) & (np.abs((((ang + math.pi) / (2 * math.pi) * 20) % 1) - 0.5) < 0.3) & (s.Z > 0.14) & (s.Z < 0.46)
    put(S, s, wall & ~(mortar & (rad > R - 0.05)) & ~panel, np.where(mortar, m("mortar"), np.where(hsh(blk, row) > 0.5, m("stone"), m("stoned"))),
        np.where(mortar, -0.05, (hsh(blk, row, 2) - 0.5) * 0.2), noise=0.02)
    put(S, s, (rad <= R + 0.05) & (rad > R - 0.27) & (s.Z >= 0.54) & (s.Z < 0.62), m("stonel"), (hsh(blk, 4) - 0.5) * 0.12)
    put(S, s, (rad <= R + 0.07) & (rad > R + 0.02) & (s.Z >= 0.5) & (s.Z < 0.56), m("stonel"), -0.06)
    put(S, s, (rad <= R - 0.2) & (s.Z < 0.44) & (s.Z >= 0.0), m("water"), 0.0)             # water
    put(S, s, (rad <= R - 0.2) & (s.Z < 0.08), m("stoned"), 0.0)
    # pedestal: stacked turned drums, then the upper bowl with a gadrooned lip
    lathe(S, 0, 0, 0.0, 0.2, lambda Z: 0.44 - 0.1 * (Z / 0.2), "stonel", lambda s, r, a: (hsh(np.floor(a * 3), 5) - 0.5) * 0.12)
    lathe(S, 0, 0, 0.2, 1.05, lambda Z: 0.28 + 0.05 * (np.floor(Z / 0.17) % 2) - 0.04 * np.sin((Z - 0.2) / 0.85 * math.pi) * 0.0,
          lambda s, r, a: np.where(np.floor((s.Z) / 0.17) % 2 == 0, m("stonel"), m("stone")),
          lambda s, r, a: (hsh(np.floor(a * 3), np.floor(s.Z / 0.17)) - 0.5) * 0.14)
    s2 = sub(S, -0.85, 0.85, -0.85, 0.85, 1.0, 1.4)
    r2 = np.hypot(s2.X, s2.Y)
    a2 = np.arctan2(s2.Y, s2.X)
    rb = 0.3 + 0.5 * np.clip((s2.Z - 1.0) / 0.35, 0, 1)
    gad = 0.015 * (np.floor(a2 / (2 * math.pi) * 24) % 2)
    put(S, s2, (r2 <= rb + gad) & (r2 > rb - 0.12) & (s2.Z < 1.38), np.where(hsh(np.floor(a2 * 4), 3) > 0.5, m("stonel"), m("stone")),
        (hsh(np.floor(a2 * 6), 4) - 0.5) * 0.12)
    put(S, s2, (r2 <= rb - 0.1) & (s2.Z < 1.26), m("water"), 0.0)
    put(S, s2, (r2 <= rb + 0.04) & (r2 > rb - 0.12) & (s2.Z >= 1.34) & (s2.Z < 1.4), m("stonel"), 0.04)
    # stem and finial with a bronze spout
    lathe(S, 0, 0, 1.3, 1.95, lambda Z: 0.1 - 0.05 * np.clip((Z - 1.3) / 0.65, 0, 1) + 0.025 * (np.abs(Z - 1.55) < 0.03),
          "stonel", lambda s, r, a: (hsh(np.floor(a * 3), 6) - 0.5) * 0.1)
    ball(S, 0, 0, 2.0, 0.07, 0.07, 0.08, "gold", seed=2, rough=0.04)
    lathe(S, 0, 0, 2.06, 2.14, lambda Z: 0.03 * (1 - (Z - 2.06) / 0.1), "gold", 0.0)
    # four corner planters with flowers (inside the frame)
    for k in range(4):
        a = k * math.pi / 2 + math.pi / 4
        bx, by = 1.22 * math.cos(a) * 1.0, 1.22 * math.sin(a)
        bx, by = max(-1.3, min(1.3, 1.25 * math.copysign(1, math.cos(a)))), max(-1.3, min(1.3, 1.25 * math.copysign(1, math.sin(a))))
        stone_mass(S, bx - 0.24, bx + 0.24, by - 0.24, by + 0.24, 0.0, 0.2, "stoned", "stone", rowh=0.1, bw=0.2, seed=k + 40)
        box(S, bx - 0.2, bx + 0.2, by - 0.2, by + 0.2, 0.18, 0.22, m("dirt"), 0.0)
        for q in range(5):
            ball(S, bx + (hsh(k, q, 1) - 0.5) * 0.3, by + (hsh(k, q, 2) - 0.5) * 0.3, 0.3, 0.1, 0.1, 0.1, "foliage" + str(1 + q % 3), seed=q + k * 7, rough=0.45)
        for q in range(7):
            ball(S, bx + (hsh(k, q, 3) - 0.5) * 0.34, by + (hsh(k, q, 4) - 0.5) * 0.34, 0.37, 0.03, 0.03, 0.03, "flower" + str(1 + (q + k) % 4), seed=q, rough=0.1)
    return S


def gallows_piece():
    S = Vox(-1.3, 1.3, -1.8, 1.0, 3.6)
    x = y = 0.0
    wood, dark = "plank", "woodd"
    for px_ in (-0.98, -0.33, 0.33, 0.98):                                                 # posts and skirt
        for py_ in (-0.78, 0.78):
            post(S, px_, py_, 0.0, 0.62, 0.065, dark, seed=int(px_ * 9 + py_ * 4) + 8)
    for py_ in (-0.78, 0.78):
        planks(S, -1.02, 1.02, py_ - 0.05, py_ + 0.05, 0.5, 0.62, dark, run="x", pw=0.1, seed=41)
        for f in range(3):
            xa = -0.98 + f * 0.65
            beam_between(S, (xa, py_, 0.06), (xa + 0.65, py_, 0.5), 0.04, dark, 0.02)
            beam_between(S, (xa + 0.65, py_, 0.06), (xa, py_, 0.5), 0.04, dark, 0.02)
    for px_ in (-0.98, 0.98):
        box(S, px_ - 0.05, px_ + 0.05, -0.82, 0.82, 0.5, 0.62, m(dark), tone=_t(0.12))
    # planked deck with nail heads
    planks(S, -1.04, 1.04, -0.84, 0.84, 0.62, 0.72, wood, run="y", pw=0.16, seed=42, amp=0.18)
    s = sub(S, -1.04, 1.04, -0.84, 0.84, 0.71, 0.74)
    put(S, s, (((s.X + 1.04) / 0.16) % 1 < 0.07) & (((s.Y + 0.84) / 0.28) % 1 < 0.06) & (s.Z > 0.71), m("iron"), 0.0)
    # stair: stringers and treads
    for sx_ in (-0.32, 0.32):
        s = sub(S, sx_ - 0.04, sx_ + 0.04, -1.64, -0.8, 0.0, 0.72)
        put(S, s, np.abs(s.Z - (s.Y + 1.64) * 0.86) < 0.08, m(dark), (hsh(np.floor(s.Y / 0.05)) - 0.5) * 0.12)
    for k in range(4):
        y1 = -0.8 - 0.2 * k
        zt = 0.72 - 0.18 * (k + 1)
        planks(S, -0.34, 0.34, y1 - 0.2, y1, zt - 0.05, zt, wood, run="y", pw=0.1, seed=43 + k)
    # trapdoor with iron strap hinges
    box(S, 0.05, 0.65, -0.25, 0.25, 0.71, 0.73, m(dark), tone=0.0)
    planks(S, 0.08, 0.62, -0.22, 0.22, 0.72, 0.75, wood, run="y", pw=0.09, seed=44)
    for yy in (-0.14, 0.14):
        box(S, 0.08, 0.3, yy - 0.015, yy + 0.015, 0.75, 0.765, m("iron"), 0.02)
    box(S, 0.5, 0.57, -0.03, 0.03, 0.75, 0.78, m("iron"), 0.02)
    # upright, cross-beam, brace, iron straps
    post(S, -0.8, 0.0, 0.72, 3.5, 0.12, dark, seed=45)
    for z in (1.2, 2.0, 2.9):
        box(S, -0.93, -0.67, -0.13, 0.13, z, z + 0.05, m("iron"), 0.02)
    box(S, -0.98, 0.9, -0.09, 0.09, 3.22, 3.42, m(dark), tone=_t(0.12, 0.08))
    beam_between(S, (-0.7, 0.0, 2.4), (0.0, 0.0, 3.25), 0.06, dark, 0.02)
    beam_between(S, (-0.7, 0.0, 2.9), (-0.3, 0.0, 3.25), 0.045, dark, 0.02)
    # noose: rope with coils and a knot
    rx = 0.35
    beam_between(S, (rx, 0.0, 3.22), (rx, 0.0, 2.35), 0.022, "rope", 0.0)
    for k in range(5):
        ring(S, rx, 0.0, 2.5 + 0.05 * k, 0.05, 0.012, "xy", "rope", tone=0.0)
    ball(S, rx, 0.0, 2.28, 0.06, 0.06, 0.07, "rope", seed=3, rough=0.2)
    ring(S, rx, 0.0, 2.05, 0.17, 0.016, "xz", "rope", tone=0.0)
    return S


def haystack():
    S = Vox(-0.6, 0.6, -0.6, 0.6, 1.3)
    s = sub(S, -0.58, 0.58, -0.58, 0.58, 0.0, 1.25)
    rr = np.hypot(s.X, s.Y)
    ang = np.arctan2(s.Y, s.X)
    prof = 0.52 * np.sqrt(np.clip(1 - (s.Z / 1.2) ** 1.6, 0, 1)) + 0.025 * np.sin(s.Z * 9)
    helix = np.floor(ang / (2 * math.pi) * 26 + s.Z * 5.5)
    st = hsh(helix, np.floor(s.Z / 0.12))
    fine = hsh(np.floor(ang * 18), np.floor(s.Z / 0.04), 3)
    shag = 0.03 * st
    mk = (rr <= prof + shag) & ~((rr > prof - 0.02) & (st < 0.12))
    put(S, s, mk, np.where(st > 0.72, m("straw"), np.where(st < 0.3, m("hay"), m("ochre"))),
        (fine - 0.5) * 0.2 - 0.12 * (rr < prof - 0.05) - 0.05 * (st < 0.2), noise=0.04)
    # pole through the top with a bundled cap, rope bands with stone weights
    post(S, 0, 0, 1.0, 1.3, 0.025, "woodd", seed=6)
    ball(S, 0, 0, 1.12, 0.12, 0.12, 0.1, "hay", seed=7, rough=0.5)
    for z, rad in ((0.35, 0.52), (0.7, 0.42)):
        s = sub(S, -0.6, 0.6, -0.6, 0.6, z - 0.012, z + 0.012)
        pr = 0.52 * np.sqrt(np.clip(1 - (z / 1.2) ** 1.6, 0, 1)) + 0.025 * math.sin(z * 9)
        put(S, s, np.abs(np.hypot(s.X, s.Y) - pr - 0.02) < 0.017, m("rope"), (hsh(np.floor(s.X / 0.03), np.floor(s.Y / 0.03)) - 0.5) * 0.14)
    for a in (0.5, 2.4, 4.0):
        ball(S, 0.5 * math.cos(a), 0.5 * math.sin(a), 0.1, 0.05, 0.05, 0.04, "stoned", seed=int(a * 3))
    # pitchfork leaning on the stack
    beam_between(S, (0.42, -0.5, 0.0), (0.26, -0.36, 1.0), 0.016, "woodl", 0.02)
    for dx in (-0.04, 0.0, 0.04):
        beam_between(S, (0.26 + dx * 0.8, -0.36 + dx * 0.3, 1.0), (0.22 + dx, -0.33, 1.2), 0.007, "iron", 0.0)
    beam_between(S, (0.22 - 0.04, -0.33, 1.0), (0.22 + 0.04, -0.33, 1.0), 0.007, "iron", 0.0)
    return S


# --------------------------------------------------------------------------------------------------------------
FURN_NEW = dict(loom=F_loom, kiln=F_kiln, oven=F_oven, smelter=F_smelter, cart=F_cart, potters_wheel=F_potters_wheel,
                spinning_wheel=F_spinning_wheel, dye_vat=F_dye_vat, tanning_vat=F_tanning_vat)
FARM = {"scarecrow": scarecrow, "crop_wheat": lambda: crop_row("wheat"), "crop_corn": lambda: crop_row("corn"),
        "crop_veg": lambda: crop_row("veg")}
PROPS = {"fountain": fountain_body, "haystack": haystack}
PROPS_LR = {"ale_stake": ale_stake, "gallows": gallows_piece}
