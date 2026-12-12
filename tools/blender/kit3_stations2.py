"""Kit v3 trade stations, part 2 (A 2.0): fletching bench, tanning rack, spinning wheel, loom, leatherworker's bench,
oven, cauldron, alchemist table, scribe table, enchanter table. Plan: docs/plans/station_art.md; references in
reference_art/stations/. Frame as the forge pieces: built facing +X (the front/long face toward +X, the short end toward
-Y), long side along Y, the back wall at low X. Footprints: benches/tables 2x1 (X depth 1, Y length 2), cauldron 1x1.
"""
import math
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.append(HERE)
import kit3_stations as K  # noqa: E402
from kit3_style import Vox, sub, put, erase, box, hsh, GV  # noqa: E402

K.PAL.update({
    "burlap": "#a08458", "burlap_dk": "#7a6040", "straw": "#d8bc62", "stew": "#6e4220", "roast": "#9a5a28", "roast_lt": "#c88840", "roast_dk": "#6a3a18", "stew_lt": "#9a6430",
    "carrot": "#d8702a", "onion": "#c8a8a0", "target_red": "#a02a22", "target_wh": "#d8d0b8", "steam": "#e8e4dc",
    "hide": "#b98d63", "hide_pink": "#c9928a", "hide_dk": "#7c5a3c", "tan_leather": "#8a5a36", "leather_dk": "#4a2e1d",
    "feather_wh": "#f2eee4", "feather": "#6a5f58", "feather_lt": "#a89a8a", "string": "#cfc3a0", "bow": "#6a4326", "bow_dk": "#3e2716",
    "wool": "#d8d2c4", "wool_dk": "#a89f8c", "thread_red": "#8a2d28", "thread_blue": "#2d4a78", "thread_gold": "#c9a24a",
    "gold": "#c9a24a", "gold_dk": "#8a6a2a", "redwood": "#5a2a22", "redwood_lt": "#7a3a2c", "cream": "#d8c9a0",
    "clay": "#a67848", "clay_lt": "#bc8f5c", "clay_dk": "#7a5634", "grate": "#2a2624", "log": "#6a4a2c", "log_end": "#a07a4a",
    "glass": "#9cc0c8", "glass_dk": "#5f8a96", "potion_red": "#c8302a", "potion_blue": "#2a62c8", "potion_green": "#3aa05a",
    "stone_top": "#5c5650", "stone_top_lt": "#756e66", "parchment": "#d2bd8c", "parchment_dk": "#a89466", "ink": "#1c1a22",
    "felt": "#2f4a2a", "felt_dk": "#1f3320", "candle": "#e8d8a8", "flame": "#ffc040", "book_red": "#7a2a28", "book_brn": "#5a3a24",
    "night": "#171a2c", "night_lt": "#232844", "rune": "#7ad0ff", "rune_pu": "#a070ff", "crystal": "#4aa0ff", "crystal_lt": "#9ad8ff",
    "stone_wh": "#d8d6d0", "stone_pu": "#8a52d8", "brass": "#b89346", "rust": "#7a4a2a", "water": "#8a7040", "brew": "#1d5a2a", "brew_bub": "#8ab870",
    "brew_lt": "#2f7a34", "ash2": "#2a2624", "bone": "#c9bfa0", "moss_dk": "#3a3226",
})
mt = K.mt
wood_box = K.wood_box
blocks = K.blocks
debris = K.debris


def rod(S, p0, p1, th, mat, glow=False, n=None, tone=0.0):
    L = math.dist(p0, p1)
    n = n or max(2, int(L / (GV * 0.6)))
    for t in np.linspace(0, 1, n):
        c = [p0[i] + (p1[i] - p0[i]) * t for i in range(3)]
        box(S, c[0] - th, c[0] + th, c[1] - th, c[1] + th, c[2] - th, c[2] + th, mat, glow=glow, tone=tone)


def ball(S, cx, cy, cz, rx, ry, rz, mat, glow=False, tone=0.0, noise=0.04, mask=None):
    s = sub(S, cx - rx, cx + rx, cy - ry, cy + ry, cz - rz, cz + rz)
    if s is None:
        return
    X, Y, Z = np.broadcast_arrays(s.X, s.Y, s.Z)
    m = (((X - cx) / rx) ** 2 + ((Y - cy) / ry) ** 2 + ((Z - cz) / rz) ** 2) < 1.0
    if mask is not None:
        m &= mask(X, Y, Z)
    put(S, s, m, mat, tone, glow=glow, noise=noise)


def cyl(S, cx, cy, z0, z1, r, mat, r_in=0.0, tone=0.0, glow=False, taper=0.0):
    s = sub(S, cx - r, cx + r, cy - r, cy + r, z0, z1)
    if s is None:
        return
    X, Y, Z = np.broadcast_arrays(s.X, s.Y, s.Z)
    rr = np.hypot(X - cx, Y - cy)
    rad = r * (1.0 - taper * (Z - z0) / max(z1 - z0, 1e-6))
    put(S, s, (rr < rad) & (rr >= r_in), mat, tone, glow=glow)


def legs4(S, x0, x1, y0, y1, h, t=0.1, seed=10):
    for n, (x, y) in enumerate(((x0, y0), (x0, y1), (x1, y0), (x1, y1))):
        wood_box(S, x - t, x + t, y - t, y + t, 0.0, h, "z", seed=seed + n)


def top_boards(S, x0, x1, y0, y1, z0, z1, seed=60, mats=("wood_c", "wood_a", "plank"), n=8):
    """Boards along Y (the long side), slightly different heights."""
    w = (x1 - x0) / n
    for i in range(n):
        wood_box(S, x0 + i * w + 0.006, x0 + (i + 1) * w - 0.004, y0 + 0.01 * (i % 3), y1 - 0.01 * ((i + 1) % 3), z0, z1 - 0.012 * (i % 3), "y",
                 seed=seed + i, board=0.3, mats=mats)


# ----------------------------------------------------------------------------------------------------------------------
def fletching_bench():
    """2x1 fletcher's bench: drawers at the short end, a bow rack, bowls of feathers, arrows, rope and timber below."""
    S = Vox(-0.9, 0.9, -0.9, 1.9, 2.4)
    legs4(S, -0.4, 0.4, -0.38, 1.38, 0.84, t=0.09)
    wood_box(S, -0.44, 0.44, -0.4, 1.4, 0.2, 0.28, "y", seed=21)                        # stretcher shelf frame
    wood_box(S, -0.34, 0.34, -0.3, 1.3, 0.28, 0.31, "y", seed=22, mats=("wood_c", "wood_b"))
    top_boards(S, -0.5, 0.5, -0.5, 1.5, 0.84, 0.96, mats=("wood_c", "wood_b", "wood_c"))
    wood_box(S, -0.52, 0.52, -0.52, -0.46, 0.8, 0.98, "y", seed=27)                      # front lip of the top
    wood_box(S, -0.52, 0.52, 1.46, 1.52, 0.8, 0.98, "y", seed=28)
    for i in range(4):                                                                 # four drawers on the long face, near the -Y end
        zb = 0.4 + i * 0.1
        wood_box(S, 0.34, 0.46, -0.44, 0.34, zb, zb + 0.092, "y", seed=30 + i, board=0.1)
        box(S, 0.46, 0.48, -0.06, 0.06, zb + 0.04, zb + 0.054, mt("brass"))
    wood_box(S, 0.3, 0.36, -0.46, 0.36, 0.34, 0.84, "z", seed=26, groove=False)
    for yy in (0.3, 1.1):                                                              # bow rack: base, uprights, rail
        wood_box(S, -0.06, 0.06, yy - 0.05, yy + 0.05, 0.96, 1.9, "z", seed=40)
    wood_box(S, -0.2, 0.2, 0.2, 1.2, 0.96, 1.02, "y", seed=41)
    wood_box(S, -0.06, 0.06, 0.22, 1.18, 1.86, 1.94, "y", seed=42)
    for i in range(1, 7, 2):                                                           # bows hanging from the rail, bowed
        yy = 0.32 + i * 0.1
        pts = [(0.0, yy, 1.54 - k * 0.07, ) for k in range(0)]
        for k in range(34):
            z = 2.1 - k * 0.034
            xo = 0.17 * math.sin(k / 33 * math.pi) * (1 if i % 2 else -1) + 0.03 * math.sin(i * 2 + k * 0.2)
            box(S, xo - 0.03, xo + 0.03, yy - 0.025, yy + 0.025, z - 0.04, z, mt("bow" if i % 3 else "bow_dk"))
    for i, (yy, xx) in enumerate(((0.05, 0.22), (1.2, 0.18))):          # bowls with feathers
        ball(S, xx, yy, 1.03, 0.2, 0.2, 0.11, mt("wood_a"), mask=lambda X, Y, Z: Z < 1.06)
        for f in range(11):
            a = f * 0.58
            rod(S, (xx, yy, 1.02), (xx + 0.11 * math.cos(a), yy + 0.11 * math.sin(a), 1.12 + 0.02 * (f % 3)), 0.012,
                mt("feather_wh"))
    for k in range(12):                                                                # arrows laid along Y
        box(S, 0.2 + k * 0.025, 0.215 + k * 0.025, 0.55, 1.3, 0.96, 0.975, mt("bow_dk" if k % 3 else "plank"))
        box(S, 0.2 + k * 0.025, 0.215 + k * 0.025, 0.5, 0.56, 0.96, 0.98, mt("feather_wh"))
    ball(S, -0.3, 0.9, 0.99, 0.06, 0.06, 0.05, mt("thread_red"))                       # spool of thread
    for i in range(1, 7, 2):                                                           # bow strings
        yy = 0.32 + i * 0.1
        box(S, 0.0 + (0.17 if i % 2 else -0.17) * 0.0 - 0.005, 0.005, yy - 0.004, yy + 0.004, 1.32, 2.08, mt("rope"))
    box(S, 0.25, 0.4, 0.05, 0.12, 0.96, 1.05, mt("grip"))                              # a knife
    for yy in (0.3, 1.1):                                                              # finials and a brace on the rack
        ball(S, 0.0, yy, 1.96, 0.07, 0.07, 0.07, mt("wood_a"))
        box(S, -0.1, 0.1, yy - 0.03, yy + 0.03, 1.2, 1.26, mt("wood_b"))
    for k in range(26):                                                                # shavings, nails and feather bits on the top
        x, y = -0.42 + hsh(k, 71) * 0.84, -0.4 + hsh(k, 73) * 1.8
        box(S, x, x + 0.05, y, y + 0.03 + 0.05 * hsh(k, 75), 0.96, 0.975, mt("plank_lt" if k % 3 else "iron"))
    box(S, -0.32, -0.26, 1.15, 1.5, 0.96, 1.0, mt("bow_dk"))                           # crossbow lying on the bench
    for k in range(9):
        yy = 1.18 + k * 0.045
        d = abs(k - 4) * 0.012
        box(S, -0.4 + d * 3, -0.34 + d * 3, yy, yy + 0.045, 0.96, 1.0, mt("bow"))
    for i in range(3):                                                                 # timber stacks and rope coils on the lower shelf
        wood_box(S, -0.28, 0.1 + i * 0.02, 0.5 + i * 0.12, 0.62 + i * 0.12, 0.31, 0.5 + 0.03 * i, "y", seed=50 + i, mats=("plank", "plank_lt"))
    for yy in (0.2, 0.95):
        cyl(S, 0.15, yy, 0.31, 0.5, 0.17, mt("rope"), r_in=0.07)
    for i in range(4):                                                                 # drawer panel frames
        zb = 0.4 + i * 0.1
        box(S, 0.46, 0.475, -0.42, -0.4, zb + 0.01, zb + 0.085, mt("wood_c"))
        box(S, 0.46, 0.475, 0.3, 0.32, zb + 0.01, zb + 0.085, mt("wood_c"))
    return S


def tanning_rack():
    """2x1 tanning rack: a leaning frame with a hide stretched and laced to it, a tub, a stool, leather stack, scraper."""
    S = Vox(-0.9, 1.0, -0.9, 1.9, 1.9)
    for yy in (-0.3, 1.3):                                                             # leaning A-frame legs at both ends
        rod(S, (0.42, yy, 0.0), (0.0, yy, 1.5), 0.09, mt("wood_a"))
        rod(S, (-0.42, yy, 0.0), (0.0, yy, 1.5), 0.09, mt("wood_a"))
    wood_box(S, -0.08, 0.08, -0.46, 1.46, 1.38, 1.52, "y", seed=3)                        # ridge beam
    for yy in (-0.3, 1.3):
        box(S, -0.1, 0.1, yy - 0.04, yy + 0.04, 1.3, 1.4, mt("string"))               # lashings
    wood_box(S, 0.3, 0.38, -0.3, 1.3, 0.3, 0.38, "y", seed=4)                           # lower bar
    wood_box(S, -0.3, -0.22, -0.34, 1.34, 0.42, 0.5, "y", seed=5)                       # back cross bar
    s = sub(S, 0.06, 0.4, -0.2, 1.2, 0.34, 1.4)                                         # the hide, laced to both bars
    X, Y, Z = np.broadcast_arrays(s.X, s.Y, s.Z)
    t = (Z - 0.34) / 1.06
    plane = np.abs(X - (0.38 - 0.32 * t)) < 0.03
    ed = 0.55 + 0.2 * np.sin(np.arctan2(zc_ := (t - 0.5) / 0.5, (Y - 0.5) / 0.7) * 5 + 1) + 0.1 * np.sin(Y * 11 + Z * 5) + 0.05 * np.sin(Y * 23 + Z * 17) * np.sin(Z * 11)
    yc = (Y - 0.5) / 0.7
    zc = (t - 0.5) / 0.5
    inside = (yc ** 2 + zc ** 2 * 1.3) < ed * 1.6
    pat = hsh(np.floor(Y / 0.18), np.floor(Z / 0.18)) * 0.6 + hsh(np.floor(Y / 0.04), np.floor(Z / 0.04)) * 0.4
    put(S, s, plane & inside, mt("tan_leather"), (pat - 0.5) * 0.06, noise=0.015)
    for k in range(26):                                                                # cords from the ragged edge to the frame
        an = k * 2 * math.pi / 26
        rr_ = 0.95 + 0.02 * hsh(k, 9)
        yc_, zc_ = rr_ * math.cos(an), rr_ * math.sin(an) / 1.14
        tt = 0.5 + 0.5 * zc_
        P0 = (0.38 - 0.32 * tt, 0.5 + 0.7 * yc_, 0.34 + 1.06 * tt)
        if abs(math.cos(an)) > 0.8:
            P1 = (P0[0], -0.3 if yc_ < 0 else 1.3, P0[2])
        elif zc_ > 0:
            P1 = (0.02, P0[1], 1.38)
        else:
            P1 = (0.34, P0[1], 0.38)
        rod(S, P0, P1, 0.01, mt("rope"))
    for k in range(7):                                                                 # lacing cords to the top and bottom bars
        yy = -0.05 + k * 0.17
        rod(S, (0.02, yy, 1.34), (0.1, yy, 1.12), 0.01, mt("hide_dk"))
        rod(S, (0.36, yy, 0.38), (0.34, yy, 0.55), 0.01, mt("hide_dk"))
    cyl(S, 0.45, 0.2, 0.0, 0.34, 0.25, mt("wood_b"), r_in=0.2, tone=0.05)              # tub with water
    cyl(S, 0.45, 0.2, 0.28, 0.3, 0.2, mt("water"))
    for z in (0.08, 0.22):
        cyl(S, 0.45, 0.2, z, z + 0.03, 0.255, mt("iron"), r_in=0.235)
    for k in range(7):                                                                 # leather stack
        wood_box(S, 0.35, 0.7, 0.85 + 0.02 * (k % 2), 1.2, 0.0 + k * 0.045, 0.045 + k * 0.045, "y", seed=70 + k, mats=("tan_leather", "hide"), groove=False)
    wood_box(S, 0.38, 0.66, 1.36, 1.62, 0.24, 0.31, "y", seed=75)                         # stool
    for xx, yy in ((0.42, 1.4), (0.6, 1.4), (0.42, 1.56), (0.6, 1.56)):
        wood_box(S, xx - 0.025, xx + 0.025, yy - 0.025, yy + 0.025, 0.0, 0.2, "z", seed=76)
    box(S, 0.3, 0.36, 0.55, 0.95, 0.38, 0.4, mt("steel"))                                 # a draw knife lying on the bar: blade and two grips
    box(S, 0.29, 0.37, 0.5, 0.56, 0.38, 0.46, mt("grip"))
    box(S, 0.29, 0.37, 0.94, 1.0, 0.38, 0.46, mt("grip"))
    for k in range(22):
        box(S, 0.55 + hsh(k) * 0.4, 0.58 + hsh(k) * 0.4, -0.1 + hsh(k, 2) * 0.6, -0.07 + hsh(k, 2) * 0.6, 0.0, 0.02, mt("shaving"))
    cyl(S, -0.1, 1.5, 0.0, 0.06, 0.2, mt("rope"), r_in=0.1)                              # rope coil on the floor
    cyl(S, -0.1, 1.5, 0.06, 0.1, 0.18, mt("rope"), r_in=0.1)
    return S


def spinning_wheel(phase=0.0):
    """2x1 spinning wheel (tier 1 redesign, art scale 4): a long thin bench on three splayed legs, a big 10-spoke wheel
    with a grooved rim, mother-of-all with flyer and bobbin, a tall distaff of wool, a slanted treadle plank, a stool
    with a ball of yarn and a spindle, an oil can and wool wisps. `phase` turns the spokes (animation frames)."""
    S = Vox(-0.9, 2.2, -0.9, 1.1, 2.0)
    bw = mt("wood_a")
    # bench: two parallel rails with a thin top and a front apron
    wood_box(S, -0.32, 1.12, -0.04, 0.2, 0.66, 0.74, "x", seed=5)
    wood_box(S, -0.28, 1.08, 0.2, 0.22, 0.58, 0.66, "x", seed=15)
    for (x, y, fx, fy) in ((-0.15, 0.02, -0.36, -0.1), (-0.15, 0.17, -0.36, 0.32), (0.98, 0.1, 1.22, 0.1)):
        rod(S, (fx, fy, 0.0), (x, y, 0.68), 0.04, mt("wood_a"))                          # splayed turned legs
        cyl(S, x * 0.15 + fx * 0.85, y * 0.15 + fy * 0.85, 0.0, 0.05, 0.055, mt("wood_b"))   # feet
    rod(S, (-0.3, 0.0, 0.2), (1.0, 0.1, 0.22), 0.025, mt("wood_b"))                  # long stretcher
    # the wheel, XZ plane at Y=0.11
    cx, cz, R = 0.05, 1.25, 0.6
    s = sub(S, -0.6, 0.7, 0.0, 0.24, 0.6, 1.9)
    X, Y, Z = np.broadcast_arrays(s.X, s.Y, s.Z)
    r = np.hypot(X - cx, Z - cz)
    ang = np.arctan2(Z - cz, X - cx) + phase
    dy = np.abs(Y - 0.11)
    groove = (r > R - 0.05) & (r < R - 0.02) & (dy < 0.03)
    rim = (r < R) & (r > R - 0.1) & (dy < 0.06) & ~groove
    felloe = (np.abs(np.sin(ang * 5)) < 0.04) & (r > R - 0.1) & (r < R) & (dy < 0.062)       # joints between rim segments
    spk = np.abs(((ang / (2 * math.pi) * 10) % 1.0) - 0.5) * 2 * math.pi * r / 10 * 2   # distance to nearest spoke axis
    spoke = (r < R - 0.08) & (r > 0.09) & (spk < 0.03 - 0.012 * (r / R)) & (dy < 0.022)
    hub = (r < 0.11) & (dy < 0.1)
    hubring = (r > 0.075) & (r < 0.11) & (dy < 0.11)
    put(S, s, rim | spoke | hub | hubring | groove, np.where(felloe | groove, mt("wood_b"), np.where(hub | hubring, mt("wood_c"), mt("wood_a"))),
        (hsh(np.floor(ang * 12), np.floor(r / 0.05)) - 0.5) * 0.3, noise=0.05)
    rod(S, (cx, -0.02, cz), (cx, 0.26, cz), 0.03, mt("iron_hi"))                          # axle
    rod(S, (cx, 0.11, cz), (cx + 0.14, 0.06, cz - 0.12), 0.018, mt("wood_b"))             # crank
    # mother-of-all: two posts, a cross piece, the flyer with its hooks and the bobbin
    for (x, y) in ((0.58, 0.04), (0.58, 0.18)):
        rod(S, (x, y, 0.72), (x, y, 1.05), 0.03, mt("wood_b"))
    wood_box(S, 0.5, 0.95, 0.0, 0.22, 1.02, 1.1, "x", seed=6, groove=False)
    cyl(S, 0.82, 0.11, 1.1, 1.2, 0.06, mt("wood_c"))                                  # bobbin
    cyl(S, 0.82, 0.11, 1.2, 1.24, 0.085, mt("wood_b"))
    cyl(S, 0.82, 0.11, 1.24, 1.26, 0.05, mt("iron_hi"))
    rod(S, (0.82, -0.02, 1.12), (0.82, 0.24, 1.12), 0.012, mt("wood_b"))                 # flyer arms
    rod(S, (0.82, -0.02, 1.12), (0.82, -0.02, 1.32), 0.012, mt("wood_b"))
    rod(S, (0.82, 0.24, 1.12), (0.82, 0.24, 1.32), 0.012, mt("wood_b"))
    cyl(S, 0.82, 0.11, 1.16, 1.2, 0.055, mt("wood_b"))                                  # whorl (pulley) on the bobbin
    for dz in (1, -1):                                                                  # drive band: from the wheel's groove to the whorl
        ang_ = dz * 0.22
        rod(S, (cx + (R - 0.035) * math.cos(ang_), 0.11, cz + (R - 0.035) * math.sin(ang_)), (0.82 - 0.045, 0.11, 1.18 + dz * 0.03), 0.011, mt("string"))
    # distaff with a tall tuft of wool
    rod(S, (1.0, 0.12, 0.7), (1.04, 0.12, 1.55), 0.022, mt("wood_b"))
    ball(S, 1.04, 0.12, 1.6, 0.1, 0.1, 0.17, mt("wool_dk"), noise=0.2)
    ball(S, 1.05, 0.12, 1.42, 0.07, 0.07, 0.09, mt("wool_dk"), noise=0.08)
    # treadle: a slanted plank at the floor, pitman rod up to the crank
    wood_box(S, 0.05, 0.75, -0.55, -0.15, 0.02, 0.07, "x", seed=7)
    box(S, 0.02, 0.1, -0.55, -0.15, 0.0, 0.05, mt("wood_b"))
    rod(S, (0.32, -0.1, 0.08), (cx + 0.14, 0.06, cz - 0.12), 0.012, mt("wood_b"))
    # stool with a ball of yarn, spindle on top
    S_ = (1.55, 0.1)
    wood_box(S, 1.36, 1.8, -0.1, 0.32, 0.36, 0.42, "x", seed=8)
    for (x, y) in ((1.4, -0.07), (1.76, -0.07), (1.4, 0.29), (1.76, 0.29)):
        rod(S, (x + (x - 1.58) * 0.12, y + (y - 0.11) * 0.12, 0.0), (x, y, 0.37), 0.025, mt("wood_b"))
    rod(S, (1.4, 0.11, 0.14), (1.76, 0.11, 0.14), 0.012, mt("wood_b"))                   # stretchers
    # thread: from the tuft on the distaff down to the flyer, then to the bobbin
    rod(S, (1.03, 0.12, 1.46), (0.84, 0.11, 1.32), 0.011, mt('string'))
    rod(S, (0.84, 0.11, 1.32), (0.82, 0.11, 1.26), 0.011, mt('string'))
    # floor: oil can, wool wisps, wooden pegs
    cyl(S, 1.0, -0.55, 0.0, 0.1, 0.05, mt("iron_hi"))
    rod(S, (1.0, -0.55, 0.1), (1.12, -0.55, 0.14), 0.01, mt("iron_hi"))
    for (x, y, rr) in ((0.8, -0.65, 0.04), (0.9, -0.5, 0.03), (0.2, -0.8, 0.035), (1.3, -0.4, 0.03)):
        ball(S, x, y, 0.02, rr, rr, 0.02, mt("cream"), noise=0.1)
    return S


def loom():
    """2x1 upright loom: ornate red-brown frame with gold trim, warp threads, a woven strip, shuttles on the tray."""
    S = Vox(-0.9, 0.9, -0.9, 1.9, 1.9)
    for yy in (-0.2, 1.2):                                                              # carved posts and feet
        wood_box(S, -0.09, 0.09, yy - 0.09, yy + 0.09, 0.0, 1.6, "z", seed=11, mats=("wood_b", "wood_b", "wood_c"))
        wood_box(S, -0.34, 0.34, yy - 0.14, yy + 0.14, 0.0, 0.12, "x", seed=12, mats=("wood_b", "wood_c"))
        ball(S, 0.0, yy, 1.66, 0.09, 0.09, 0.09, mt("gold_dk"))
        for zz in (0.3, 0.7, 1.1, 1.5):
            box(S, 0.08, 0.12, yy - 0.06, yy + 0.06, zz, zz + 0.05, mt("gold"))
    wood_box(S, -0.08, 0.08, -0.25, 1.25, 1.5, 1.62, "y", seed=13, mats=("wood_b", "wood_c"))      # top beam with crest
    for k in range(9):
        ball(S, 0.0, -0.1 + k * 0.15, 1.68 + 0.06 * math.sin(k / 8 * math.pi), 0.055, 0.055, 0.055, mt("gold"))
    wood_box(S, -0.07, 0.07, -0.2, 1.2, 0.33, 0.44, "y", seed=14, mats=("wood_b", "wood_c"))      # cloth beam
    wood_box(S, -0.06, 0.06, -0.2, 1.2, 0.93, 1.02, "y", seed=15, mats=("wood_c", "wood_b"))       # heddle bar
    s = sub(S, -0.03, 0.03, -0.17, 1.22, 0.72, 1.5)                                     # warp threads as a banded panel
    X, Y, Z = np.broadcast_arrays(s.X, s.Y, s.Z)
    put(S, s, np.ones(X.shape, bool), np.where(hsh(np.floor(Y / 0.034)) > 0.4, mt("cream"), mt("hide")), (hsh(np.floor(Y / 0.034), 5) - 0.5) * 0.3, noise=0.04)
    s = sub(S, -0.03, 0.03, -0.15, 1.2, 0.42, 0.72)                                     # the woven strip with a pattern
    X, Y, Z = np.broadcast_arrays(s.X, s.Y, s.Z)
    pat = (np.floor(Y / 0.07) + np.floor(Z / 0.07)) % 4
    put(S, s, np.ones(X.shape, bool), np.choose(pat.astype(int), [mt("wood_b"), mt("moss_dk"), mt("night"), mt("gold_dk")]), -0.15, noise=0.08)
    for yy in (-0.2, 1.2):
        ball(S, 0.0, yy, 1.66, 0.1, 0.1, 0.12, mt("wood_c"))
    wood_box(S, -0.02, 0.38, -0.15, 1.1, 0.1, 0.16, "y", seed=16, mats=("wood_b", "wood_c"))        # tray
    for k, yy in enumerate((0.2, 0.55, 0.9)):
        ball(S, 0.2, yy, 0.21, 0.06, 0.16, 0.045, mt("brass"))
    return S


def leather_bench():
    """2x1 leatherworker's bench: carved dark bench, knives, thread spools, stamps, dye pots, a hide and a saddle bag."""
    S = Vox(-0.9, 0.9, -0.9, 1.9, 1.5)
    legs4(S, -0.38, 0.38, -0.36, 1.36, 0.78, t=0.11, seed=80)
    wood_box(S, -0.42, 0.42, -0.4, 1.4, 0.28, 0.34, "y", seed=84)
    wood_box(S, -0.34, 0.34, -0.3, 1.3, 0.34, 0.37, "y", seed=85)                      # lower shelf
    wood_box(S, -0.55, 0.55, -0.55, -0.5, 0.74, 0.96, "y", seed=86)                    # carved top trim
    wood_box(S, -0.55, 0.55, 1.5, 1.55, 0.74, 0.96, "y", seed=87)
    top_boards(S, -0.52, 0.52, -0.52, 1.52, 0.78, 0.94, seed=90, mats=("wood_b", "leather_dk", "wood_c"), n=9)
    for k in range(5):                                                                 # carved front panel squares on the long face
        box(S, 0.39, 0.43, -0.2 + k * 0.34, 0.1 + k * 0.34, 0.43, 0.75, mt("wood_c"))
        box(S, 0.43, 0.45, -0.17 + k * 0.34, 0.07 + k * 0.34, 0.5, 0.68, mt("wood_c"))
        box(S, 0.45, 0.46, -0.05 + k * 0.34, -0.02 + k * 0.34, 0.56, 0.62, mt("brass"))
    for yy in (0.0, 0.14, 0.28, 0.5):                                                              # knives
        box(S, -0.05, 0.3, yy - 0.015, yy + 0.015, 0.94, 0.955, mt("steel"))
        box(S, -0.2, -0.05, yy - 0.025, yy + 0.025, 0.94, 0.98, mt("grip"))
    for k in range(3):                                                                 # stacked thread spools
        cyl(S, -0.3, 0.15 + k * 0.0, 0.94 + k * 0.05, 0.99 + k * 0.05, 0.07, mt("thread_red" if k % 2 else "leather_dk"))
    for k in range(2):
        cyl(S, 0.0 + k * 0.0, 1.35 + k * 0.1, 0.94, 1.08, 0.06, mt("leather_dk"))
    wood_box(S, 0.1, 0.38, -0.5 + 0.4, -0.2 + 0.4, 0.94, 1.02, "y", seed=91)           # stamp boxes with brass punches
    for k in range(10):
        box(S, 0.12 + k * 0.035, 0.16 + k * 0.035, 0.22, 0.24, 1.02, 1.1, mt("brass"))
    for k, c in enumerate(("potion_red", "potion_green", "potion_blue", "thread_gold")):  # dye pots
        cyl(S, 0.3, 0.92 + k * 0.13, 0.94, 1.03, 0.065, mt("wood_b"))
        cyl(S, 0.3, 0.95 + k * 0.12, 1.02, 1.04, 0.045, mt(c))
    s = sub(S, -0.1, 0.35, 0.55, 1.05, 0.94, 1.02)                                      # a leather piece with a saddle shape
    X, Y, Z = np.broadcast_arrays(s.X, s.Y, s.Z)
    put(S, s, (np.abs(X - 0.12) < 0.2 - 0.12 * np.abs(Y - 0.8) / 0.25) & (np.abs(Y - 0.8) < 0.25) & (Z < 0.98 + 0.03 * np.cos((Y - 0.8) * 8)), mt("tan_leather"), 0.08, noise=0.08)
    box(S, 0.0, 0.2, 0.72, 0.9, 1.0, 1.05, mt("leather_dk"))
    box(S, -0.35, -0.2, 0.55, 0.62, 0.94, 0.99, mt("iron"))                             # a hammer
    box(S, -0.4, -0.3, 0.52, 0.66, 0.99, 1.04, mt("steel"))
    for k in range(4):                                                                 # folded hides on the shelf, a bag, a rope
        wood_box(S, -0.28, 0.28, 0.0, 0.55, 0.37 + k * 0.05, 0.42 + k * 0.05, "y", seed=95 + k, mats=("tan_leather", "leather_dk"), groove=False)
    ball(S, 0.0, 1.0, 0.5, 0.2, 0.17, 0.13, mt("tan_leather"), tone=0.04, mask=lambda X, Y, Z: Z > 0.37)
    box(S, 0.0, 0.05, 0.97, 1.03, 0.55, 0.62, mt("brass"))
    box(S, 0.2, 0.54, 0.3, 0.8, 0.96, 1.02, mt("leather_dk"), tone=0.1)                          # a big apron hide draped over the front edge
    box(S, 0.5, 0.56, 0.3, 0.8, 0.5, 0.98, mt("leather_dk"), tone=0.05)
    box(S, 0.52, 0.58, 0.42, 0.68, 0.6, 0.9, mt("leather_dk"))
    cyl(S, 0.15, 1.2, 0.37, 0.48, 0.14, mt("rope"), r_in=0.06)
    ball(S, -0.2, 1.25, 0.43, 0.12, 0.1, 0.08, mt("leather_dk"), mask=lambda X, Y, Z: Z > 0.37)   # a pouch on the shelf
    return S


def oven():
    """2x1 clay oven: a domed body of clay in plated courses, a chimney, a stone-arched mouth with an iron grate and a lit fire, a log shelf."""
    S = Vox(-0.8, 1.0, -0.8, 1.9, 1.9)
    cx, cy = 0.0, 0.5
    s = sub(S, -0.6, 0.6, -0.3, 1.3, 0.0, 1.35)   # (the whole dome: a narrower box cut its ends flat, owner 2026-12-08)
    X, Y, Z = np.broadcast_arrays(s.X, s.Y, s.Z)
    dome = (((X - cx) / 0.6) ** 2 + ((Y - cy) / 0.78) ** 2 + (Z / 1.3) ** 2) < 1.0
    ang = np.arctan2(Y - cy, X - cx)
    course = np.floor(Z / 0.13)
    plate = np.floor((X + 0.25 * (course % 2)) / 0.26) * 7 + np.floor((Y + 0.1 * (course % 3)) / 0.26)
    n = hsh(plate, course, 5)
    seam = (np.abs((Z / 0.13) % 1.0) < 0.1) & (Z < 0.9) & (np.abs(X - cx) > 0.2)
    patch = (hsh(np.floor(X / 0.22), np.floor(Y / 0.22), np.floor(Z / 0.22)) > 0.84) & (Z > 0.45)
    mat = np.full(X.shape, mt("clay"))
    mouth = (X > 0.2) & (np.abs(Y - cy) < 0.34) & (Z < 0.62) & (Z > 0.1)
    put(S, s, dome & ~mouth, mat, 0.0, noise=0.02)
    # chimney at the back top
    blocks(S, -0.4, -0.16, 0.38, 0.62, 1.1, 1.5, ("clay", "clay"), bw=0.12, rowh=0.08, seed=4,
           keep=lambda X, Y, Z: ~((Z > 1.4) & (np.abs(X + 0.28) < 0.07) & (np.abs(Y - 0.5) < 0.07)))
    # mouth: dark cavity, stone arch, iron frame, grate bars, a bright bed of embers and flames inside
    s = sub(S, 0.1, 0.62, 0.1, 0.9, 0.05, 0.7)
    X, Y, Z = np.broadcast_arrays(s.X, s.Y, s.Z)
    cav = (X > 0.1) & (np.abs(Y - cy) < 0.31) & (Z < 0.58) & (Z > 0.1) & (X < 0.56)
    put(S, s, cav & ((X < 0.16) | (Z < 0.13) | (np.abs(Y - cy) > 0.28)), mt("soot"), 0.0)
    K.coal_heap(S, 0.2, 0.46, 0.25, 0.75, 0.1, 0.2, 60, 14)
    for k in range(22):
        x, y = 0.2 + hsh(k, 11) * 0.28, 0.28 + hsh(k, 13) * 0.44
        ball(S, x, y, 0.2 + 0.12 * hsh(k, 17), 0.05, 0.05, 0.09 + 0.09 * hsh(k, 19), mt("flame" if k % 2 else "ember"), glow=True)
    for k in range(8):
        x, y = 0.2 + hsh(k) * 0.25, 0.3 + hsh(k, 3) * 0.4
        rod(S, (x, y, 0.2), (x + 0.15, y + 0.1 * (hsh(k, 5) - 0.5), 0.26 + 0.1 * hsh(k, 7)), 0.025, mt("log"))
    for k in range(9):
        yy = 0.32 + k * 0.045
        box(S, 0.5, 0.54, yy - 0.012, yy + 0.012, 0.12, 0.34, mt("grate"))
    box(S, 0.5, 0.54, 0.34, 0.66, 0.34, 0.37, mt("grate"))
    box(S, 0.48, 0.6, 0.16, 0.2, 0.08, 0.64, mt("iron")); box(S, 0.48, 0.58, 0.8, 0.84, 0.08, 0.64, mt("iron"))
    box(S, 0.48, 0.58, 0.16, 0.84, 0.6, 0.66, mt("iron")); box(S, 0.48, 0.58, 0.16, 0.84, 0.08, 0.12, mt("iron"))
    blocks(S, 0.4, 0.56, 0.1, 0.16, 0.08, 0.7, ("clay", "clay"), bw=0.1, rowh=0.1, seed=31)   # stone jambs
    blocks(S, 0.4, 0.56, 0.84, 0.9, 0.08, 0.7, ("clay", "clay"), bw=0.1, rowh=0.1, seed=32)
    blocks(S, 0.38, 0.58, 0.08, 0.92, 0.66, 0.78, ("clay", "clay"), bw=0.12, rowh=0.08, seed=33)  # lintel
    blocks(S, 0.3, 0.7, 0.05, 0.95, 0.0, 0.1, ("clay", "clay"), bw=0.2, rowh=0.1, seed=35)   # hearth step
    # wood shelf with logs on the right side
    wood_box(S, 0.2, 0.62, 0.95, 1.4, 0.4, 0.5, "x", seed=21)
    for k in range(4):
        for j in range(4 - k):
            cyl(S, 0.28 + 0.14 * j + 0.07 * k, 1.1, 0.5 + 0.12 * k, 0.5 + 0.12 * k + 0.1, 0.055, mt("log"))
    blocks(S, 0.1, 0.6, 1.0, 1.45, 0.0, 0.4, ("clay", "clay"), bw=0.16, rowh=0.1, seed=22)
    return S


def cauldron():
    """1x1 cauldron (tier 1 redesign): fat black cast-iron pot with three raised belly ribs, ears and a flared lip, hung
    from a gothic iron tripod with a lattice arch over a ring of boulders and glowing coals; swirling red brew;
    a stone side table with bottles, a brass mortar and a book."""
    S = Vox(-1.0, 1.0, -1.0, 1.0, 2.5)
    for k in range(13):                                                                # ring of rounded boulders
        a = k * 2 * math.pi / 13 + 0.2
        h = hsh(k, 4)
        rad = 0.5 + 0.04 * h
        c = ("stone_a", "stone_b", "stone_c")[k % 3]
        ball(S, rad * math.cos(a), rad * math.sin(a), 0.11, 0.15 + 0.03 * h, 0.15 + 0.03 * h, 0.13 + 0.04 * h, mt(c), noise=0.12)
    for k in range(9):                                                                 # second, higher course
        a = k * 2 * math.pi / 9 + 0.5
        ball(S, 0.42 * math.cos(a), 0.42 * math.sin(a), 0.2, 0.09, 0.09, 0.07, mt(("stone_b", "stone_a", "stone_c")[k % 3]), noise=0.12)
    K.coal_heap(S, -0.26, 0.26, -0.26, 0.26, 0.03, 0.13, 60, 6)                             # embers in the middle
    # tripod: three slim iron legs standing outside the pot, bending in to a ring above it
    for k in range(3):
        a = k * 2.094 + 0.5
        ca, sa = math.cos(a), math.sin(a)
        rod(S, (0.88 * ca, 0.88 * sa, 0.0), (0.7 * ca, 0.7 * sa, 1.5), 0.04, mt("iron"))
        rod(S, (0.7 * ca, 0.7 * sa, 1.5), (0.06 * ca, 0.06 * sa, 2.02), 0.036, mt("iron"))
        cyl(S, 0.88 * ca, 0.88 * sa, 0.0, 0.05, 0.06, mt("iron_hi"))
        for z in (0.5, 1.0):
            rr_ = 0.88 - 0.18 * z / 1.5
            rod(S, (rr_ * ca, rr_ * sa, z), (rr_ * math.cos(a + 2.094), rr_ * math.sin(a + 2.094), z), 0.018, mt("iron_hi"))
    cyl(S, 0.0, 0.0, 2.0, 2.1, 0.09, mt("iron_hi"))
    ball(S, 0.0, 0.0, 2.17, 0.05, 0.05, 0.09, mt("iron_hi"))                           # finial
    rod(S, (0.0, 0.0, 2.0), (0.0, 0.0, 1.15), 0.022, mt("iron"))                       # hook chain
    for z in (1.3, 1.45, 1.6, 1.75, 1.9):
        ball(S, 0.0, 0.0, z, 0.03, 0.03, 0.03, mt("iron_hi"), noise=0.03)
    # the pot: bulging belly, three raised ribs, a flared lip, two ears
    s = sub(S, -0.62, 0.62, -0.62, 0.62, 0.3, 1.2)
    X, Y, Z = np.broadcast_arrays(s.X, s.Y, s.Z)
    rr = np.hypot(X, Y)
    t = np.clip((Z - 0.32) / 0.85, 0, 1)
    R = 0.17 + 0.3 * np.sin(np.clip(t, 0, 1) * 1.75) ** 0.85 + 0.04 * (t > 0.93)
    shell = (rr < R) & (rr > R - 0.06)
    rib = (np.abs(Z - 0.6) < 0.025) | (np.abs(Z - 0.8) < 0.025) | (np.abs(Z - 1.0) < 0.025)
    rib = rib & (rr < R + 0.03) & (rr > R - 0.04)
    lip = (t > 0.92) & (rr < R + 0.04) & (rr > R - 0.07)
    put(S, s, shell | rib | lip | ((Z < 0.45) & (rr < 0.2)), np.where(rib | lip, mt("iron_hi"), mt("iron")),
        (hsh(np.floor(X / 0.03), np.floor(Z / 0.03)) - 0.5) * 0.2, noise=0.06)
    for sg in (-1, 1):
        ball(S, 0.0, sg * 0.56, 1.12, 0.05, 0.05, 0.06, mt("iron_hi"), noise=0.04)    # ears at the lip
    sw = np.arctan2(Y, X) + 5 * rr
    put(S, s, (rr < R - 0.06) & (np.abs(Z - 1.12) < 0.03),
        mt("brew"), 0.07 * np.sin(X * 19 + 1.0) * np.sin(Y * 15) + (hsh(np.floor(X / 0.05), np.floor(Y / 0.05)) - 0.5) * 0.12, noise=0.03)
    for k in range(16):                                                                # bubbles breaking the surface
        a_, r_ = hsh(k, 41) * 6.283, 0.05 + 0.34 * math.sqrt(hsh(k, 43))
        rb = 0.022 + 0.035 * hsh(k, 45)
        ball(S, r_ * math.cos(a_), r_ * math.sin(a_), 1.13 + 0.3 * rb, rb, rb, rb * 0.9, mt("brew_bub" if k % 3 else "brew_lt"), noise=0.02)
        if k % 4 == 0:
            ball(S, r_ * math.cos(a_) * 0.6, r_ * math.sin(a_) * 0.6, 1.16 + 0.35 * rb, rb * 0.45, rb * 0.45, rb * 0.45, mt("brew_bub"), noise=0.02)
    blocks(S, 0.5, 0.9, -0.22, 0.34, 0.0, 0.45, ("stone_a", "stone_b", "stone_c"), bw=0.16, rowh=0.1, seed=33)   # side table
    box(S, 0.48, 0.9, -0.22, 0.32, 0.45, 0.5, mt("stone_top"), tone=0.05)
    for k, c in enumerate(("potion_blue", "potion_red", "potion_green", "potion_blue")):
        bottle(S, 0.6 + 0.07 * k, -0.1 + 0.06 * k, 0.5, 0.2, 0.045, mt(c))
        box(S, 0.595 + 0.07 * k, -0.115 + 0.06 * k, 0.62, 0.67, 0.5, 0.0, mt("wood_a")) if False else None
    cyl(S, 0.72, 0.15, 0.5, 0.6, 0.09, mt("brass"), r_in=0.05)                         # mortar
    box(S, 0.58, 0.1, 0.12, 0.4, 0.5, 0.0, mt("book_red")) if False else box(S, 0.62, 0.8, 0.16, 0.3, 0.5, 0.56, mt("book_red"))
    box(S, 0.64, 0.78, 0.17, 0.29, 0.56, 0.57, mt("parchment"))
    return S


def bottle(S, x, y, z0, h, r, mat, cork=True):
    """A real bottle: round shoulders, a slim neck, a lip and a cork, lit liquid inside."""
    s = sub(S, x - r - 0.01, x + r + 0.01, y - r - 0.01, y + r + 0.01, z0, z0 + h + 0.05)
    if s is None:
        return
    X, Y, Z = np.broadcast_arrays(s.X, s.Y, s.Z)
    rh = np.hypot(X - x, Y - y)
    t = (Z - z0) / h
    prof = np.where(t < 0.08, r * (0.7 + 3.5 * t), np.where(t < 0.5, r, np.where(t < 0.68, r * (1 - 0.65 * (t - 0.5) / 0.18), r * 0.35)))
    prof = np.where((t > 0.93) & (t < 1.0), r * 0.46, prof)
    body = (rh < prof) & (t >= 0) & (t < 1.0)
    shell = body & ((rh > prof - 0.014) | (t > 0.58))
    put(S, s, body & (t >= 0.5), mt("glass"), 0.15)
    put(S, s, body & (t < 0.5), mat, 0.05, glow=True)
    if cork:
        put(S, s, (rh < r * 0.3) & (t >= 0.95) & (t < 1.04), mt("wood_c"), 0.0)


def alchemist_table():
    """2x1 alchemist's table: a stone-topped carved cabinet with an iron arch, flasks over a little fire, books, notes."""
    S = Vox(-0.9, 0.9, -0.9, 1.9, 1.9)
    wood_box(S, -0.42, 0.42, -0.42, 1.42, 0.0, 0.8, "y", seed=3, mats=("wood_a", "wood_c", "wood_b"), round_edges=False)
    for k in range(3):                                                                 # carved panels on the long face and the end
        box(S, 0.42, 0.45, -0.3 + k * 0.58, 0.18 + k * 0.58, 0.14, 0.66, mt("wood_b"))
        box(S, 0.45, 0.47, -0.26 + k * 0.58, 0.14 + k * 0.58, 0.2, 0.6, mt("wood_c"))
    box(S, -0.3, 0.3, -0.45, -0.42, 0.14, 0.66, mt("wood_b"))
    for yy in (-0.44, 1.44):
        wood_box(S, -0.3, 0.3, yy - 0.04, yy + 0.04, 0.0, 0.8, "z", seed=8)           # carved corner piers
    box(S, -0.56, 0.56, -0.56, 1.56, 0.8, 0.9, mt("stone_b"), tone=-0.05)              # slab top, chipped edge
    blocks(S, -0.55, 0.55, -0.55, 1.55, 0.88, 0.92, ("stone_b", "stone_a", "stone_c"), bw=0.45, rowh=0.04, seed=5)
    # iron arch frame over the fire
    for yy in (0.55, 0.95):
        rod(S, (-0.1, yy, 0.92), (-0.1, yy, 1.7), 0.03, mt("iron"))
    rod(S, (-0.1, 0.55, 1.7), (-0.1, 0.95, 1.7), 0.03, mt("iron"))
    rod(S, (-0.1, 0.55, 1.5), (-0.1, 0.95, 1.5), 0.02, mt("iron"))
    ball(S, -0.1, 0.75, 1.78, 0.05, 0.05, 0.05, mt("iron_hi"))
    for (x, y, rr, hh, c, liq) in ((0.0, 0.75, 0.15, 0.34, "glass", "potion_red"), (-0.05, 0.55, 0.09, 0.36, "glass", "potion_blue"), (-0.05, 0.95, 0.09, 0.34, "glass", "potion_green")):   # hollow glass flasks with liquid
        zc = 0.98 + rr
        sf = sub(S, x - rr - 0.02, x + rr + 0.02, y - rr - 0.02, y + rr + 0.02, 0.97, zc + hh + 0.14)
        Xf, Yf, Zf = np.broadcast_arrays(sf.X, sf.Y, sf.Z)
        rf = np.sqrt((Xf - x) ** 2 + (Yf - y) ** 2 + (Zf - zc) ** 2)
        rh = np.hypot(Xf - x, Yf - y)
        angf = np.arctan2(Yf - y, Xf - x)
        full = (rf < rr + 0.012) & (rf > rr - 0.03) & (Zf < zc + rr * 0.25)
        shell = ((rf < rr) & (rf > rr - 0.025) & (Zf >= zc + rr * 0.25)) | (full & (np.abs(np.sin(angf * 3)) > 0.97))
        liquid = (rf <= rr - 0.012) & (Zf < zc + rr * 0.25) & ~shell
        neck = (rh < rr * 0.34) & (rh > rr * 0.34 - 0.022) & (Zf > zc + rr * 0.8) & (Zf < zc + hh + 0.1)
        lip = (rh < rr * 0.44) & (rh > rr * 0.3) & (Zf > zc + hh + 0.07) & (Zf < zc + hh + 0.1)
        put(S, sf, shell | neck | lip, mt(c), 0.2)
        put(S, sf, liquid, mt(liq), 0.1, glow=True)
    cyl(S, 0.0, 0.75, 0.92, 0.97, 0.16, mt("stone_a"), r_in=0.1)                                  # fire ring
    K.coal_heap(S, -0.1, 0.1, 0.65, 0.85, 0.94, 0.07, 35, 9)
    ball(S, 0.0, 0.75, 1.02, 0.07, 0.07, 0.04, mt("potion_red"), glow=True)
    for k in range(5):                                                                 # an open book, notes, a scroll, a stack of books
        box(S, 0.05 + 0.0, 0.3, -0.35 + k * 0.0, -0.05, 0.92, 0.935, mt("parchment")) if False else None
    box(S, -0.05, 0.45, -0.5, 0.02, 0.92, 0.96, mt("book_brn"))
    box(S, 0.0, 0.4, -0.45, -0.22, 0.96, 0.99, mt("parchment"))
    box(S, 0.0, 0.4, -0.2, 0.0, 0.96, 0.99, mt("parchment_dk"))
    box(S, 0.2, 0.45, 0.2, 0.5, 0.92, 0.935, mt("parchment_dk"))
    box(S, 0.3, 0.5, 0.1, 0.3, 0.935, 0.95, mt("parchment"))
    box(S, 0.05, 0.25, 0.3, 0.45, 0.92, 0.935, mt("parchment_dk"))
    box(S, 0.1, 0.4, 1.05, 1.35, 0.92, 0.935, mt("parchment"))
    box(S, 0.3, 0.45, 1.2, 1.3, 0.935, 0.95, mt("parchment_dk"))
    for k in range(3):
        box(S, -0.36, 0.04, 1.08, 1.45, 0.92 + k * 0.05, 0.97 + k * 0.05, mt("book_red" if k % 2 else "book_brn"))
    cyl(S, 0.3, 0.95, 0.92, 1.0, 0.07, mt("brass"), r_in=0.04)
    ball(S, 0.4, 1.3, 0.97, 0.08, 0.07, 0.06, mt("stone_c"))                            # a skull                        # mortar
    cyl(S, 0.3, 0.55, 0.92, 0.96, 0.05, mt("glass"))
    for k, c in enumerate(("potion_blue", "potion_red", "potion_green", "potion_red")):   # bottles along the back edge
        bottle(S, -0.4, 0.0 + k * 0.2, 0.92, 0.22, 0.062, mt(c))
    return S


def rotisserie():
    """1x1 rotisserie (tier 1): a long stone fire trench with glowing coals, two forked iron posts carrying a spit with a
    roast on it, a hand crank at one end, a drip pan, a basting bowl and a log seat."""
    S = Vox(-0.9, 1.0, -0.9, 0.95, 1.6)
    # fire trench: stones along both long sides and the ends, coals and logs inside
    for k in range(9):
        y = -0.6 + 0.15 * k
        h = hsh(k, 4)
        for sg in (-1, 1):
            ball(S, sg * 0.34, y, 0.1, 0.1 + 0.03 * h, 0.11, 0.1 + 0.03 * hsh(k, 7), mt(("stone_a", "stone_b", "stone_c")[(k + (sg > 0)) % 3]), noise=0.12)
    for sg in (-1, 1):
        ball(S, 0.0, sg * 0.7, 0.1, 0.13, 0.1, 0.1, mt("stone_b"), noise=0.12)
    cyl(S, 0.0, 0.0, 0.0, 0.05, 0.3, mt("ash2"))
    K.coal_heap(S, -0.24, 0.24, -0.6, 0.6, 0.04, 0.12, 120, 6)
    for k in range(4):
        y = -0.42 + 0.28 * k
        rod(S, (-0.2, y, 0.14), (0.2, y + 0.08, 0.2), 0.04, mt("log"))
        ball(S, 0.0, y + 0.04, 0.15, 0.06, 0.07, 0.05, mt("ember"), glow=True, noise=0.05)
    for k in range(7):
        y = -0.5 + 0.17 * k
        ball(S, -0.05 + 0.1 * (k % 2), y, 0.25 + 0.04 * (k % 3), 0.035, 0.04, 0.07 + 0.03 * (k % 2), mt("flame"), glow=True, noise=0.02)
    # forked iron posts either end of the trench, braced with a foot plate
    zs = 0.74
    for sg in (-1, 1):
        y = sg * 0.62
        wood_box(S, -0.34, 0.34, y - 0.05, y + 0.05, 0.0, 0.06, "x", seed=80 + sg)
        rod(S, (0.0, y, 0.05), (0.0, y, zs - 0.06), 0.032, mt("iron"))
        rod(S, (0.0, y, zs - 0.06), (-0.075, y, zs + 0.1), 0.026, mt("iron"))          # the fork: two prongs holding the spit
        rod(S, (0.0, y, zs - 0.06), (0.075, y, zs + 0.1), 0.026, mt("iron"))
        rod(S, (0.0, y, 0.1), (0.2 * 1, y + sg * 0.1, 0.0), 0.02, mt("iron"))           # a splayed brace
        rod(S, (0.0, y, 0.1), (-0.2, y + sg * 0.1, 0.0), 0.02, mt("iron"))
        for z in (0.3, 0.55):
            box(S, -0.04, 0.04, y - 0.045, y + 0.045, z, z + 0.03, mt("iron_hi"))        # iron collars
    # spit through the roast, with holding forks at both ends and a crank
    rod(S, (0.0, -0.74, zs), (0.0, 0.76, zs), 0.02, mt("iron_hi"))
    for sg in (-1, 1):
        cyl(S, 0.0, sg * 0.4, zs - 0.07, zs + 0.07, 0.07, mt("iron"), taper=0.0) if False else None
        ball(S, 0.0, sg * 0.38, zs, 0.06, 0.012, 0.06, mt("iron_hi"), noise=0.02)         # fork discs against the meat
    rod(S, (0.0, 0.76, zs), (0.0, 0.84, zs), 0.02, mt("iron_hi"))
    rod(S, (0.0, 0.84, zs), (0.0, 0.84, zs - 0.2), 0.02, mt("iron_hi"))                    # crank arm
    rod(S, (0.0, 0.84, zs - 0.2), (0.0, 0.94, zs - 0.2), 0.026, mt("wood_a"))              # wooden handle
    cyl(S, 0.0, 0.78, zs - 0.1, zs + 0.1, 0.0, mt("iron")) if False else None
    # the roast: a plump trussed chicken on the spit toward the -Y end, glazed and browned, legs and wings tied
    cy_ = -0.27
    ball(S, 0.0, cy_, zs, 0.21, 0.33, 0.19, mt("roast"), noise=0.22)                         # body
    for sg in (-1, 1):
        ball(S, sg * 0.075, cy_ - 0.06, zs + 0.075, 0.115, 0.22, 0.12, mt("roast_lt"), noise=0.25)   # two breast lobes
        ball(S, sg * 0.17, cy_ - 0.02, zs - 0.01, 0.07, 0.2, 0.1, mt("roast_dk"), noise=0.12)         # wings folded along the sides
        ball(S, sg * 0.19, cy_ - 0.2, zs + 0.0, 0.05, 0.06, 0.06, mt("roast_dk"), noise=0.12)          # wing tips tucked under
        ball(S, sg * 0.15, cy_ + 0.2, zs - 0.07, 0.085, 0.14, 0.09, mt("roast_dk"), noise=0.12)        # thighs
        ball(S, sg * 0.12, cy_ + 0.34, zs - 0.1, 0.045, 0.1, 0.04, mt("roast"), noise=0.12)            # drumsticks tied up and crossed
        ball(S, sg * 0.1, cy_ + 0.44, zs - 0.11, 0.03, 0.04, 0.03, mt("onion"), noise=0.04)            # bone ends
        ball(S, sg * 0.1, cy_ + 0.47, zs - 0.11, 0.036, 0.018, 0.036, mt("onion"), noise=0.04)
    ball(S, 0.0, cy_ - 0.31, zs - 0.01, 0.07, 0.05, 0.08, mt("roast_dk"), noise=0.12)         # the neck-skin flap
    ball(S, 0.0, cy_ + 0.31, zs + 0.0, 0.08, 0.06, 0.09, mt("roast"), noise=0.15)            # the parson's nose
    for k in range(26):                                                                        # crisp, dark and glossy patches on the skin
        a_ = hsh(k, 91) * 6.283
        y_ = cy_ - 0.25 + 0.5 * hsh(k, 93)
        ball(S, 0.17 * math.cos(a_) * (1 - 0.3 * (abs(y_ - cy_) / 0.3)), y_, zs + 0.17 * math.sin(a_) * 0.95, 0.03, 0.03, 0.022,
             mt("roast_dk" if k % 3 else "roast_lt"), noise=0.15)
    for y_ in (cy_ + 0.12, cy_ + 0.27, cy_ - 0.2):                                             # twine bindings round the body and legs
        cyl(S, 0.0, y_, zs - 0.0, zs + 0.0, 0.0, mt("rope")) if False else None
        box(S, -0.22, 0.22, y_ - 0.012, y_ + 0.012, zs + 0.13, zs + 0.15, mt("rope"))
        box(S, -0.215, -0.195, y_ - 0.012, y_ + 0.012, zs - 0.12, zs + 0.15, mt("rope"))
        box(S, 0.195, 0.215, y_ - 0.012, y_ + 0.012, zs - 0.12, zs + 0.15, mt("rope"))
    for k in range(3):                                                                         # a rosemary sprig tucked under the twine
        rod(S, (-0.05 + 0.05 * k, cy_ - 0.05, zs + 0.17), (-0.02 + 0.07 * k, cy_ + 0.2, zs + 0.2), 0.008, mt("moss_dk"))
    ball(S, 0.0, cy_ - 0.38, zs, 0.075, 0.014, 0.075, mt("iron_hi"), noise=0.02)                 # holding forks either side
    ball(S, 0.0, cy_ + 0.2, zs + 0.0, 0.0, 0.0, 0.0, mt("iron_hi")) if False else None
    for k in range(3):                                                                         # drops of fat falling toward the pan
        ball(S, 0.03 * (k - 1), cy_ + 0.05 * k, zs - 0.28 - 0.1 * k, 0.012, 0.012, 0.02, mt("stew_lt"), noise=0.02)
    # a small pot hanging from the spit on a hook and chain, over the coals
    py = 0.42
    rod(S, (0.0, py, zs + 0.03), (0.0, py, zs - 0.12), 0.012, mt("iron"))
    ball(S, 0.0, py, zs + 0.0, 0.03, 0.03, 0.03, mt("iron_hi"), noise=0.02)                    # hook on the spit
    s2 = sub(S, -0.22, 0.22, py - 0.22, py + 0.22, 0.4, zs - 0.1)
    X, Y, Z = np.broadcast_arrays(s2.X, s2.Y, s2.Z)
    rr = np.hypot(X, Y - py)
    t = np.clip((Z - 0.42) / 0.2, 0, 1)
    Rp = 0.07 + 0.1 * np.sin(np.clip(t, 0, 1) * 1.6) ** 0.8 + 0.012 * (t > 0.9)
    put(S, s2, ((rr < Rp) & (rr > Rp - 0.025)) | ((Z < 0.46) & (rr < 0.08)), mt("iron"), 0.0, noise=0.05)
    put(S, s2, (rr < Rp - 0.025) & (np.abs(Z - 0.6) < 0.015), mt("stew"), 0.05, noise=0.04)
    put(S, s2, (np.abs(Z - 0.625) < 0.012) & (rr < Rp + 0.008) & (rr > Rp - 0.03), mt("iron_hi"), 0.05)
    rod(S, (-0.16, py, 0.6), (0.0, py, zs - 0.1), 0.01, mt("iron"))                          # bail handle
    rod(S, (0.16, py, 0.6), (0.0, py, zs - 0.1), 0.01, mt("iron"))
    # drip pan and basting bowl, log seat, a few herbs
    box(S, 0.38, 0.62, -0.28, 0.28, 0.0, 0.05, mt("iron"))
    box(S, 0.4, 0.6, -0.25, 0.25, 0.04, 0.055, mt("stew"))
    cyl(S, 0.75, -0.55, 0.0, 0.1, 0.1, mt("wood_a"), r_in=0.07)
    rod(S, (0.75, -0.55, 0.1), (0.62, -0.7, 0.28), 0.012, mt("wood_b"))                      # basting brush in the bowl
    cyl(S, 0.78, 0.45, 0.0, 0.28, 0.17, mt("wood_a"))
    cyl(S, 0.78, 0.45, 0.27, 0.28, 0.13, mt("log_end"))
    for k in range(5):
        ball(S, -0.62 + 0.06 * k, -0.7 + 0.04 * (k % 2), 0.03, 0.04, 0.025, 0.02, mt("moss_dk"), noise=0.06)
    return S


def fieldstone(S, cx, cy, cz, rx, ry, rz, mat, seed=1, fire=(0.0, 0.0)):
    """An irregular river-stone: a lumpy ellipsoid with a flattened top, a thin diagonal crack, the side facing the fire
    sooted dark and the top edge warmed by it."""
    s = sub(S, cx - rx * 1.2, cx + rx * 1.2, cy - ry * 1.2, cy + ry * 1.2, cz - rz * 1.2, cz + rz * 1.2)
    if s is None:
        return
    X, Y, Z = np.broadcast_arrays(s.X, s.Y, s.Z)
    dx, dy, dz = (X - cx) / rx, (Y - cy) / ry, (Z - cz) / rz
    lump = 1.0 + 0.16 * np.sin(dx * 4.1 + seed) * np.sin(dy * 3.7 + seed * 1.7) + 0.1 * np.sin(dz * 5.3 + seed * 0.6)
    r = np.sqrt(dx * dx + dy * dy + (np.maximum(dz, -2) * 1.0) ** 2)
    m = (r < lump) & (dz < 0.7)
    crack = (np.abs(np.sin(dx * 3.0 + dy * 2.1 + seed * 2.3)) < 0.03) & (hsh(seed, 7) > 0.5) & (r > 0.55)
    m &= ~crack
    toward = (cx - fire[0]) * (X - cx) + (cy - fire[1]) * (Y - cy)                              # >0 away from the fire, <0 facing it
    soot = (toward < 0) & (hsh(np.floor(X / 0.04), np.floor(Y / 0.04), np.floor(Z / 0.04)) > 0.3)
    warm = (Z > cz + rz * 0.2) & (toward < 0)
    mat_ = np.where(soot, mt("soot"), np.where(warm, mt("stone_warm"), mat))
    put(S, s, m, mat_, (hsh(np.floor(X / 0.03), np.floor(Y / 0.03), np.floor(Z / 0.03)) - 0.5) * 0.22, noise=0.08)


def cooking_pot():
    """1x1 cooking fire (tier 1): a ring of fieldstones round glowing logs, a straight-legged wooden tripod with a small
    cast-iron stew pot on a chain, a ladle, a few spilled vegetables, a wooden bowl and a log seat."""
    S = Vox(-0.9, 1.0, -0.9, 1.0, 2.1)
    for k in range(12):                                                                # fieldstone ring
        a = k * 2 * math.pi / 12 + 0.1
        h = hsh(k, 4)
        fieldstone(S, 0.5 * math.cos(a), 0.5 * math.sin(a), 0.1, 0.14 + 0.03 * h, 0.14 + 0.03 * h, 0.11 + 0.04 * h, mt(("stone_a", "stone_b", "stone_c")[k % 3]), seed=k + 1)
    for k in range(7):                                                                 # second course on the far side
        a = 2.6 + k * 0.45
        fieldstone(S, 0.45 * math.cos(a), 0.45 * math.sin(a), 0.25, 0.11, 0.11, 0.09, mt(("stone_b", "stone_c", "stone_a")[k % 3]), seed=k + 20)
    cyl(S, 0.0, 0.0, 0.0, 0.05, 0.4, mt("ash2"))                                       # ash bed
    K.coal_heap(S, -0.3, 0.3, -0.3, 0.3, 0.04, 0.12, 60, 6)
    for k in range(5):                                                                 # burning logs, crossed
        a = k * 1.256 + 0.3
        rod(S, (0.36 * math.cos(a), 0.36 * math.sin(a), 0.1), (0.04 * math.cos(a), 0.04 * math.sin(a), 0.2), 0.04, mt("log"))
        ball(S, 0.2 * math.cos(a), 0.2 * math.sin(a), 0.16, 0.05, 0.05, 0.06, mt("ember"), glow=True, noise=0.05)
    for k in range(6):                                                                 # little flames between the logs
        a = k * 1.05
        ball(S, 0.12 * math.cos(a), 0.12 * math.sin(a), 0.26 + 0.05 * (k % 3), 0.035, 0.035, 0.08 + 0.03 * (k % 2), mt("flame"), glow=True, noise=0.02)
    for k in range(3):                                                                 # straight wooden legs lashed at the top
        a = k * 2.094 + 0.7
        rod(S, (0.82 * math.cos(a), 0.82 * math.sin(a), 0.0), (0.04 * math.cos(a), 0.04 * math.sin(a), 1.75), 0.0225, mt("wood_a"))
    cyl(S, 0.0, 0.0, 1.68, 1.82, 0.075, mt("rope"))
    rod(S, (0.0, 0.0, 1.68), (0.0, 0.0, 0.94), 0.016, mt("iron"))                      # chain with links
    for z in (1.55, 1.42, 1.29, 1.16, 1.03):
        ball(S, 0.0, 0.0, z, 0.026, 0.026, 0.032, mt("iron_hi"), noise=0.02)
    s = sub(S, -0.3, 0.3, -0.3, 0.3, 0.55, 1.0)                                        # a small pot: half the earlier size
    X, Y, Z = np.broadcast_arrays(s.X, s.Y, s.Z)
    rr = np.hypot(X, Y)
    t = np.clip((Z - 0.62) / 0.3, 0, 1)
    R = 0.075 + 0.15 * np.sin(np.clip(t, 0, 1) * 1.6) ** 0.8 + 0.016 * (t > 0.92)
    shell = (rr < R) & (rr > R - 0.03) & (Z < 0.95)
    put(S, s, shell | ((Z < 0.67) & (rr < 0.09)), mt("iron"), (hsh(np.floor(X / 0.02), np.floor(Z / 0.02)) - 0.5) * 0.2, noise=0.05)
    put(S, s, (rr < R - 0.03) & (np.abs(Z - 0.86) < 0.015), mt("stew"), (hsh(np.floor(X / 0.03), np.floor(Y / 0.03)) - 0.5) * 0.2, noise=0.04)
    put(S, s, (np.abs(Z - 0.95) < 0.012) & (rr < R + 0.01) & (rr > R - 0.02), mt("iron_hi"), 0.05)
    for sg in (-1, 1):
        ball(S, 0.0, sg * (R.max() * 0.98), 0.88, 0.025, 0.025, 0.028, mt("iron_hi"), noise=0.03)
        rod(S, (0.0, sg * 0.24, 0.9), (0.0, 0.0, 0.99), 0.008, mt("iron"))
    for k in range(5):                                                                 # bubbles and bits of vegetable
        a_, r_ = hsh(k, 51) * 6.283, 0.03 + 0.12 * math.sqrt(hsh(k, 53))
        ball(S, r_ * math.cos(a_), r_ * math.sin(a_), 0.875, 0.018, 0.018, 0.012, mt(("stew_lt", "carrot", "onion")[k % 3]), noise=0.05)
    rod(S, (0.12, -0.05, 0.88), (0.62, -0.5, 0.62), 0.012, mt("wood_b"))                 # ladle leaning out of the pot
    ball(S, 0.08, -0.03, 0.87, 0.03, 0.03, 0.02, mt("iron_hi"), noise=0.02)
    cyl(S, 0.82, 0.3, 0.0, 0.3, 0.17, mt("wood_a"))
    cyl(S, 0.82, 0.3, 0.29, 0.3, 0.13, mt("log_end"))                                  # log seat
    for k in range(4):                                                                 # carrots and an onion spilled on the ground
        box(S, -0.78 + 0.07 * k, -0.7 + 0.07 * k, 0.4 + 0.05 * k, 0.42 + 0.05 * k, 0.0, 0.035, mt("carrot"))
    ball(S, -0.7, 0.7, 0.05, 0.06, 0.06, 0.05, mt("onion"), noise=0.05)
    cyl(S, 0.7, -0.35, 0.0, 0.07, 0.09, mt("wood_a"), r_in=0.06)                       # wooden bowl
    return S


def training_dummy():
    """1x1 training dummy (tier 1): a crossed-post frame on a heavy foot, a burlap-and-straw torso with rope bindings
    and a painted target, a sack head, straw spilling from the arms, battered wood with cuts and a dented old shield."""
    S = Vox(-0.9, 0.9, -0.9, 0.9, 2.2)
    for sg in (-1, 1):                                                                 # a cross foot and a heavy base block
        wood_box(S, -0.45, 0.45, sg * 0.28 - 0.06, sg * 0.28 + 0.06, 0.0, 0.1, "x", seed=70 + sg)
    wood_box(S, -0.28, 0.28, -0.4, 0.4, 0.0, 0.1, "y", seed=72)
    wood_box(S, -0.07, 0.07, -0.07, 0.07, 0.08, 1.45, "z", seed=73)                    # the post
    wood_box(S, -0.05, 0.05, -0.55, 0.55, 1.12, 1.2, "y", seed=74)                     # the arm bar
    for sg in (-1, 1):
        rod(S, (0.0, sg * 0.22, 0.14), (0.0, sg * 0.0, 0.6), 0.03, mt("wood_b"))       # braces
        cyl(S, 0.0, sg * 0.56, 1.1, 1.22, 0.05, mt("wood_c"))                          # arm ends
    s = sub(S, -0.36, 0.36, -0.36, 0.36, 0.5, 1.5)                                     # burlap torso: stuffed barrel shape
    X, Y, Z = np.broadcast_arrays(s.X, s.Y, s.Z)
    rr = np.hypot(X, Y)
    t = np.clip((Z - 0.58) / 0.72, 0, 1)
    R = 0.1 + 0.1 * np.sin(np.clip(t, 0, 1) * math.pi) ** 0.8
    body = (rr < R) & (Z > 0.58) & (Z < 1.3)
    weave = (np.floor(Z / 0.03) + np.floor(np.arctan2(Y, X) * 14)) % 2
    mat = np.where(weave > 0, mt("burlap"), mt("burlap_dk"))
    ang = np.arctan2(Y, X)
    tgt = (np.abs(Z - 0.98) < 0.2) & (X > 0.0) & (rr > R - 0.03) & (np.abs(Y) < 0.17)                      # painted target on the +X face
    dr = np.hypot(Y, Z - 0.98)
    mat = np.where(tgt & (dr < 0.18), mt("target_wh"), mat)
    mat = np.where(tgt & (dr < 0.13), mt("target_red"), mat)
    mat = np.where(tgt & (dr < 0.08), mt("target_wh"), mat)
    mat = np.where(tgt & (dr < 0.035), mt("target_red"), mat)
    bind = (np.abs(Z - 0.66) < 0.018) | (np.abs(Z - 1.24) < 0.018) | ((np.abs(Z - 0.95) < 0.012) & (np.sin(ang * 18) > 0.6))
    mat = np.where(bind & (rr > R - 0.04), mt("rope"), mat)
    cut = (np.abs(np.sin(Y * 30 + Z * 18)) < 0.05) & (hsh(np.floor(Y / 0.12), np.floor(Z / 0.12), 3) > 0.86) & (X > 0)
    put(S, s, body & ~(cut & (rr > R - 0.06)), mat, (hsh(np.floor(X / 0.03), np.floor(Y / 0.03), np.floor(Z / 0.03)) - 0.5) * 0.14, noise=0.04)
    ball(S, 0.0, 0.0, 1.46, 0.12, 0.12, 0.14, mt("burlap"), noise=0.08)                # sack head tied at the neck
    cyl(S, 0.0, 0.0, 1.3, 1.34, 0.085, mt("rope"))
    ball(S, 0.0, 0.0, 1.64, 0.04, 0.04, 0.05, mt("burlap_dk"), noise=0.05)             # the knot on top
    for (dy, dz) in ((-0.1, 0.0), (0.1, 0.0)):                                         # two stitched eyes
        ball(S, 0.11, dy * 0.8, 1.5 + dz, 0.02, 0.025, 0.025, mt("soot"), noise=0.02)
    for k in range(18):                                                                # straw bursting out at the arm ends, neck and hem
        sg = -1 if k % 2 else 1
        a = hsh(k, 61) * 0.5
        rod(S, (0.0, sg * 0.58, 1.14), (0.04 * math.cos(a * 6), sg * (0.7 + 0.1 * hsh(k, 63)), 1.1 + 0.25 * (hsh(k, 65) - 0.4)), 0.008, mt("straw"))
    for k in range(10):
        a = hsh(k, 67) * 6.28
        rod(S, (0.2 * math.cos(a), 0.2 * math.sin(a), 0.62), (0.3 * math.cos(a), 0.3 * math.sin(a), 0.5), 0.008, mt("straw"))
    wood_box(S, 0.1, 0.16, 0.34, 0.52, 0.86, 1.12, "x", seed=75)                       # an old shield strapped to one arm
    ball(S, 0.17, 0.43, 0.99, 0.02, 0.1, 0.13, mt("iron_hi"), noise=0.05)
    rod(S, (0.2, 0.1, 0.22), (0.45, 0.35, 0.32), 0.02, mt("wood_c"))                   # a wooden practice sword left leaning
    box(S, 0.42, 0.5, 0.32, 0.4, 0.3, 0.34, mt("grip"))
    return S


def mirror_y(S, about=0.5):
    """Flip a finished scene across the plane y = about (keeps the voxel lattice exact when about is a lattice value)."""
    for a in ("occ", "mat", "jit", "glow"):
        setattr(S, a, np.ascontiguousarray(np.flip(getattr(S, a), axis=1)))
    ny = S.n[1]
    S.org = np.array((S.org[0], 2 * about - (float(S.org[1]) + ny * GV), S.org[2]))
    S.i0 = np.round(S.org / GV).astype(int)
    return S


def desk_base(S, seed=1):
    """Shared slanted writing desk: carved cabinet at the -Y end, trestle at the +Y end, sloped top."""
    wood_box(S, -0.4, 0.4, -0.46, 0.0, 0.0, 0.84, "z", seed=seed, mats=("wood_a", "wood_c", "wood_b"))         # cabinet end
    box(S, 0.4, 0.43, -0.4, -0.06, 0.1, 0.7, mt("wood_b"))
    box(S, 0.43, 0.45, -0.36, -0.1, 0.14, 0.66, mt("wood_c"))
    for xx in (-0.34, 0.34):                                                           # trestle at the other end
        wood_box(S, xx - 0.06, xx + 0.06, 1.28, 1.42, 0.0, 0.8, "z", seed=seed + 1)
    wood_box(S, -0.34, 0.34, 1.3, 1.4, 0.0, 0.1, "x", seed=seed + 2)
    wood_box(S, -0.4, 0.4, -0.46, 1.48, 0.78, 0.86, "y", seed=seed + 3, mats=("wood_a", "wood_b"))           # apron
    # sloped top: high at the back (x=-0.4), low at the front (x=+0.45)
    s = sub(S, -0.5, 0.52, -0.5, 1.5, 0.84, 1.3)
    X, Y, Z = np.broadcast_arrays(s.X, s.Y, s.Z)
    zt = 0.9 + 0.3 * ((X + 0.5) / 1.02)
    wood_box(S, 0.4, 0.5, -0.46, 1.48, 1.0, 1.42, "y", seed=105, mats=("wood_a", "wood_b"))       # tall back board
    for yy in (-0.48, 1.4):                                                                       # raking side cheeks
        wood_box(S, -0.5, 0.5, yy, yy + 0.08, 0.84, 1.0, "y", seed=106)
        for k in range(5):
            xk = -0.5 + 0.2 * k
            wood_box(S, xk, xk + 0.2, yy, yy + 0.08, 0.84, (0.9 + 0.3 * ((xk + 0.2 + 0.5) / 1.02)) + 0.03, "y", seed=107 + k)
    return s, X, Y, Z, zt


def scribe_table():
    """2x1 scribe's slanted desk: green felt top, candles, an open book, parchments, a quill and inkwell."""
    S = Vox(-0.9, 0.9, -0.9, 1.9, 1.9)
    s, X, Y, Z = None, None, None, None
    s, X, Y, Z, zt = desk_base(S, seed=100)
    edge = (X > 0.46) | (X < -0.44) | (Y < -0.46) | (Y > 1.46)
    put(S, s, (np.abs(Z - zt) < 0.03) & edge, mt("wood_a"), (hsh(np.floor(X / 0.05), np.floor(Y / 0.05)) - 0.5) * 0.3, noise=0.05)
    put(S, s, (np.abs(Z - zt) < 0.03) & ~edge & (hsh(np.floor(X / 0.2), np.floor(Y / 0.2), 3) > 0.8), mt("felt_dk") if "felt_dk" in K.PAL else mt("felt"), -0.1, noise=0.05)
    put(S, s, (np.abs(Z - zt) < 0.03) & ~edge, mt("felt"), (hsh(np.floor(X / 0.03), np.floor(Y / 0.03)) - 0.5) * 0.25, noise=0.05)
    put(S, s, (Z < zt - 0.03) & (Z > 0.84), mt("wood_b"), 0.0)

    def on(x, y=0.0, h=0.0):
        return 0.9 + 0.3 * ((x + 0.5) / 1.02) + h
    for k, yy in enumerate((-0.05, 0.4, 1.35)):                                         # candles with flames on the rail
        z = 1.42
        cyl(S, 0.43, yy, z, z + 0.16, 0.025, mt("candle"))
        ball(S, 0.43, yy, z + 0.2, 0.03, 0.03, 0.06, mt("flame"), glow=True)
        cyl(S, 0.43, yy, z - 0.02, z, 0.045, mt("brass"))
    z0 = on(0.0)                                                                        # open book, pages, quill, inkwell
    box(S, -0.3, 0.25, -0.02, 0.52, z0 + 0.0, z0 + 0.04, mt("book_brn"))
    box(S, -0.26, 0.22, 0.0, 0.25, z0 + 0.04, z0 + 0.06, mt("parchment")); box(S, -0.26, 0.22, 0.26, 0.5, z0 + 0.04, z0 + 0.06, mt("parchment_dk"))
    for k in range(4):
        box(S, 0.1 + 0.02 * k, 0.4, 0.7 + 0.1 * k, 1.0 + 0.1 * k, on(0.25) - 0.0, on(0.25) + 0.015, mt("parchment" if k % 2 else "parchment_dk"))
    cyl(S, 0.0, 1.2, on(0.0) + 0.0, on(0.0) + 0.09, 0.055, mt("brass"), r_in=0.025)
    rod(S, (0.0, 1.2, on(0.0) + 0.09), (-0.12, 1.3, on(0.0) + 0.4), 0.02, mt("feather_lt"))
    for k in range(5):                                                                  # a loose pile of papers and a rolled scroll
        box(S, -0.1 + 0.01 * k, 0.28 + 0.01 * k, 0.72 + 0.02 * k, 1.0 + 0.01 * k, on(0.1) + 0.012 * k, on(0.1) + 0.012 * k + 0.012, mt("parchment" if k % 2 else "parchment_dk"))
    cyl(S, 0.1, 0.7, on(0.0) - 0.0, on(0.0) + 0.06, 0.04, mt("parchment"))
    ball(S, 0.1, 0.7, on(0.0) + 0.04, 0.05, 0.12, 0.05, mt("parchment_dk"))
    box(S, -0.38, -0.3, 0.1, 0.4, z0 + 0.06, z0 + 0.1, mt("parchment_dk"))               # page edges of the book (raised)
    ball(S, 0.0, 0.0, z0 + 0.06, 0.06, 0.06, 0.04, mt("wax_red") if "wax_red" in K.PAL else mt("book_red"))   # wax seal
    wood_box(S, 0.25, 0.42, 1.05, 1.42, on(0.3), on(0.3) + 0.1, "y", seed=108)                 # tool box
    box(S, 0.2, 0.36, 0.25, 0.3, on(0.3), on(0.3) + 0.03, mt("steel"))                  # a pen knife
    return S


def enchanter_table():
    """2x1 enchanter's desk: dark runed top, a glowing crystal over a rune circle, rune stones, a book and a box."""
    S = Vox(-0.9, 0.9, -0.9, 1.9, 1.9)
    s, X, Y, Z, zt = desk_base(S, seed=130)
    edge = (X > 0.46) | (X < -0.44) | (Y < -0.46) | (Y > 1.46)
    put(S, s, (np.abs(Z - zt) < 0.03) & edge, mt("wood_a"), (hsh(np.floor(X / 0.05), np.floor(Y / 0.05)) - 0.5) * 0.3, noise=0.05)
    put(S, s, (np.abs(Z - zt) < 0.03) & ~edge, np.where(hsh(np.floor(X / 0.04), np.floor(Y / 0.04)) > 0.9, mt("night_lt"), mt("night")), 0.0, noise=0.05)
    put(S, s, (Z < zt - 0.03) & (Z > 0.84), mt("wood_b"), 0.0)
    put(S, s, (np.abs(Z - zt) < 0.03) & ~edge & (hsh(np.floor(X / 0.1), np.floor(Y / 0.1), 4) > 0.93), mt("night_lt"), 0.1, glow=True)   # star specks
    # glowing rune circle on the top
    ccx, ccy = 0.0, 0.8
    zc = 0.9 + 0.3 * ((ccx + 0.5) / 1.02) + 0.03
    ss = sub(S, ccx - 0.46, ccx + 0.46, ccy - 0.46, ccy + 0.46, zc - 0.3, zc + 0.3)
    X2, Y2, Z2 = np.broadcast_arrays(ss.X, ss.Y, ss.Z)
    rr = np.hypot(X2 - ccx, Y2 - ccy)
    an = np.arctan2(Y2 - ccy, X2 - ccx)
    ring = (np.abs(rr - 0.4) < 0.014) | (np.abs(rr - 0.38) < 0.01) | (np.abs(rr - 0.25) < 0.012)
    star = (np.abs(np.cos(an * 2.5 + 0.3)) > 0.985) & (rr < 0.4)
    runes = (np.abs(rr - 0.32) < 0.02) & (hsh(np.floor(an * 24), np.floor(rr / 0.01)) > 0.6)
    put(S, ss, (ring | star | runes) & (np.abs(Z2 - zt[0:1, 0:1, 0:1].mean() if False else Z2 - (0.9 + 0.3 * ((X2 + 0.5) / 1.02))) < 0.06),
        np.where(hsh(np.floor(an * 6)) > 0.5, mt("rune"), mt("rune_pu")), 0.1, glow=True)
    # crystal on a tripod in the centre
    base = 0.9 + 0.3 * ((ccx + 0.5) / 1.02) + 0.03
    for k in range(3):
        a = k * 2.094
        rod(S, (ccx + 0.13 * math.cos(a), ccy + 0.13 * math.sin(a), base), (ccx, ccy, base + 0.18), 0.02, mt("iron"))
    s3 = sub(S, ccx - 0.16, ccx + 0.16, ccy - 0.16, ccy + 0.16, base + 0.12, base + 0.72)
    X3, Y3, Z3 = np.broadcast_arrays(s3.X, s3.Y, s3.Z)
    t = np.clip((Z3 - base - 0.12) / 0.6, 0, 1)
    w = 0.11 * (1 - t ** 1.8) * (1 + 0.25 * np.sin(np.arctan2(Y3 - ccy, X3 - ccx) * 3))
    put(S, s3, (np.abs(X3 - ccx) + np.abs(Y3 - ccy)) < w * 1.2, np.where(t > 0.8, mt("crystal_lt"), mt("crystal")), -0.2 + 0.2 * t, glow=True)
    K.glowing_coals(S, ccx - 0.0, ccx + 0.0, ccy - 0.0, ccy + 0.0, base, 0.0) if False else None
    for k in range(16):                                                                 # scattered rune stones
        x, y = -0.35 + hsh(k) * 0.7, hsh(k, 3) * 1.4 - 0.1
        if math.hypot(x - ccx, y - ccy) < 0.42:
            continue
        zz = 0.9 + 0.3 * ((x + 0.5) / 1.02) + 0.03
        ball(S, x, y, zz + 0.02, 0.05, 0.045, 0.03, mt("stone_pu" if k % 3 == 0 else "stone_wh"), glow=(k % 3 == 0))
    box(S, -0.3, 0.12, -0.14, 0.3, 0.9 + 0.3 * (0.5 / 1.02) + 0.0, 0.9 + 0.3 * (0.5 / 1.02) + 0.04, mt("book_brn"))   # open book
    box(S, 0.15, 0.42, 1.1, 1.45, 0.9 + 0.3 * (0.68 / 1.02), 0.9 + 0.3 * (0.68 / 1.02) + 0.06, mt("wood_a"))    # rune box
    return S


# (piece id, builder, cells (x, y), lit)
def chair():
    """1x1 work chair (tier 1, art scale 4): a plain turned-leg chair with a slatted back, the seat facing +x (E) like the
    other pieces, so whoever sits on it looks the way it faces. Seat height 0.5 (the hero's sit pose)."""
    S = Vox(-0.5, 0.5, -0.5, 0.5, 1.2)
    for (x, y) in ((-0.2, -0.2), (-0.2, 0.2), (0.2, -0.2), (0.2, 0.2)):
        rod(S, (x, y, 0.0), (x, y, 0.5), 0.032, mt("wood_a"))                           # legs
    for (a, b) in (((-0.2, -0.2, 0.2), (0.2, -0.2, 0.2)), ((-0.2, 0.2, 0.2), (0.2, 0.2, 0.2)), ((-0.2, -0.2, 0.2), (-0.2, 0.2, 0.2)), ((0.2, -0.2, 0.2), (0.2, 0.2, 0.2))):
        rod(S, a, b, 0.016, mt("wood_b"))                                              # stretchers
    wood_box(S, -0.25, 0.25, -0.25, 0.25, 0.5, 0.56, "y", seed=3)                       # the seat
    for y in (-0.2, 0.2):
        rod(S, (-0.2, y, 0.55), (-0.23, y, 1.1), 0.032, mt("wood_a"))                   # back posts, leaning back
    for k, z in enumerate((0.72, 0.88, 1.04)):
        wood_box(S, -0.245 - 0.03 * k, -0.2 - 0.03 * k, -0.2, 0.2, z, z + 0.06, "y", seed=7 + k)  # slats
    return S



# --- taproom pieces (layout 7, the tavern mock-up build/mockups/tavern/tavern_v1.png) -----------------------------------
K.PAL.update({"leather_red": "#862620", "leather_red2": "#9a3129", "leather_red_dk": "#5e1a16", "bar_wood": "#6e4426", "bar_wood_dk": "#4a2c18"})


def _candle(S, x, y, z):
    cyl(S, x, y, z, z + 0.1, 0.02, mt("candle"))
    box(S, x - 0.012, x + 0.012, y - 0.012, y + 0.012, z + 0.1, z + 0.15, mt("flame"), glow=True)


def _mug(S, x, y, z):
    cyl(S, x, y, z, z + 0.1, 0.045, mt("brass"))
    box(S, x + 0.04, x + 0.06, y - 0.012, y + 0.012, z + 0.03, z + 0.08, mt("brass"))


def bar_stool():
    """A round bar stool (1x1, symmetric): turned legs with a foot ring, a padded top. Seat height 0.56 (the sit pose)."""
    S = Vox(-0.5, 0.5, -0.5, 0.5, 0.8)
    for k in range(4):
        a = k * math.pi / 2 + math.pi / 4
        rod(S, (math.cos(a) * 0.16, math.sin(a) * 0.16, 0.0), (math.cos(a) * 0.12, math.sin(a) * 0.12, 0.52), 0.028, mt("wood_a"))
    for k in range(16):                                              # the foot ring
        a = k * math.tau / 16
        box(S, math.cos(a) * 0.14 - 0.018, math.cos(a) * 0.14 + 0.018, math.sin(a) * 0.14 - 0.018, math.sin(a) * 0.14 + 0.018, 0.2, 0.24, mt("wood_b"))
    cyl(S, 0.0, 0.0, 0.52, 0.58, 0.22, mt("wood_c"))
    cyl(S, 0.0, 0.0, 0.58, 0.62, 0.2, mt("leather_red"))
    return S


def round_table():
    """A round tavern table (1x1, symmetric): a turned pedestal on a foot, a planked top with a candle and mugs."""
    S = Vox(-0.5, 0.5, -0.5, 0.5, 1.2)
    cyl(S, 0.0, 0.0, 0.0, 0.05, 0.3, mt("wood_b"))
    cyl(S, 0.0, 0.0, 0.05, 0.74, 0.08, mt("wood_a"))
    cyl(S, 0.0, 0.0, 0.74, 0.79, 0.44, mt("wood_b"))                 # apron
    s = sub(S, -0.47, 0.47, -0.47, 0.47, 0.79, 0.86)
    if s is not None:
        X, Y, Z = np.broadcast_arrays(s.X, s.Y, s.Z)
        board = np.floor((X + 0.5) / 0.16).astype(int)
        sel = np.where(hsh(board, 11) > 0.5, 1, 0)
        put(S, s, (X * X + Y * Y) < 0.47 ** 2, np.choose(sel, [mt("wood_c"), mt("plank")]), (hsh(board, 5) - 0.5) * 0.2, noise=0.05)
    _candle(S, 0.0, 0.0, 0.86)
    _mug(S, 0.24, -0.16, 0.86)
    _mug(S, -0.2, 0.2, 0.86)
    return S


def booth():
    """A tavern booth (3 along the wall x 2 deep), built facing +X (the open end), back wall at low X, long side along Y:
    two high-backed benches with red padded backs at the two ends, a table between, a screen on each bench's open end."""
    S = Vox(-0.5, 1.5, -0.5, 2.5, 1.7)
    for (y0, y1, back0, back1, sgn) in ((-0.5, 0.28, -0.5, -0.36, 1), (1.72, 2.5, 2.36, 2.5, -1)):
        wood_box(S, -0.5, 1.5, y0, y1, 0.0, 0.46, "x", seed=3 + int(y0 * 3))                    # bench carcase
        box(S, -0.5, 1.5, y0 + (0.14 if sgn > 0 else 0.0), y1 - (0.0 if sgn > 0 else 0.14), 0.46, 0.56, mt("leather_red"))   # seat cushion
        wood_box(S, -0.5, 1.5, back0, back1, 0.0, 1.55, "x", seed=9 + int(y0 * 3))               # the high back
        for k in range(6):                                                                       # padded panels
            xa = -0.46 + k * 0.33
            ya, yb = (back1, back1 + 0.05) if sgn > 0 else (back0 - 0.05, back0)
            box(S, xa, xa + 0.3, ya, yb, 0.72, 1.4, mt("leather_red2" if k % 2 else "leather_red"))
        ys = (y0 + 0.02, y0 + 0.1) if sgn > 0 else (y1 - 0.1, y1 - 0.02)
        wood_box(S, 1.4, 1.5, y0, y1, 0.0, 0.95, "z", seed=17 + int(y0 * 3))                      # screen at the open end
    wood_box(S, -0.35, 1.35, 0.4, 1.6, 0.74, 0.8, "x", seed=21)                                  # the table top
    wood_box(S, 0.35, 0.65, 0.7, 1.3, 0.0, 0.74, "y", seed=22)                                   # its trestle
    _candle(S, 0.55, 1.0, 0.8)
    _mug(S, 0.1, 0.75, 0.8)
    _mug(S, 0.95, 1.2, 0.8)
    _mug(S, 0.3, 1.3, 0.8)
    return S

PIECES2 = [
    ("fletching_bench", fletching_bench, [2, 1], False, 3),
    ("tanning_rack", tanning_rack, [1, 2], False, 0),
    ("spinning_wheel", lambda: spinning_wheel(0.0), [2, 1], False, 0),
    ("spinning_wheel_2", lambda: spinning_wheel(math.pi / 8), [2, 1], False, 0),
    ("loom", loom, [1, 2], False, 0),
    ("leather_bench", leather_bench, [1, 2], False, 0),
    ("oven", oven, [2, 1], True, 3),
    ("cauldron", cauldron, [1, 1], True, 0),
    ("alchemist_table", alchemist_table, [1, 2], True, 0),
    ("scribe_table", lambda: mirror_y(scribe_table()), [2, 1], True, 1),
    ("enchanter_table", lambda: mirror_y(enchanter_table()), [2, 1], True, 1),
    ("cooking_pot", cooking_pot, [1, 1], True, 0),
    ("training_dummy", training_dummy, [1, 1], False, 0),
    ("chair", chair, [1, 1], False, 0),
    ("bar_stool", bar_stool, [1, 1], False, 0),
    ("round_table", round_table, [1, 1], True, 0),
    ("booth", booth, [3, 2], True, 0),
]
