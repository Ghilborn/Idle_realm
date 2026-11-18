"""Market stall variants: different builds (flat striped awning, peaked tent, handcart with
a parasol, long double counter, lean-to sheet, scalloped canopy), awning colours and wares.
STALLS: "stall_0".."stall_11" -> builder(); the game picks one per stall.
"""
import math

import common as C
import voxel_props as P

box, cyl, ball, rod = P.box, P.cyl, P.ball, P.rod
_m = {}

CLOTH = {  # (main, stripe)
    "red": ("#8e2a22", "#e0d6c0"), "blue": ("#2a4a7a", "#d8d0b8"), "green": ("#3a5a2a", "#d8cca8"),
    "ochre": ("#a87a2a", "#5a3a1e"), "purple": ("#4e2e5e", "#c8a050"), "teal": ("#22605a", "#e2dccc"),
    "canvas": ("#b8ac8c", "#9a8e70"), "orange": ("#b0581e", "#ece2cc"),
}


def cm(hexcol):
    if hexcol not in _m:
        r, g, b = (int(hexcol[i:i + 2], 16) for i in (1, 3, 5))
        dark = "#%02x%02x%02x" % (int(r * 0.78), int(g * 0.78), int(b * 0.78))
        _m[hexcol] = C.noise_material("st_" + hexcol, [(0.0, dark), (1.0, hexcol)], scale=12.0, bump=0.0)
    return _m[hexcol]


def _box(m, c, s, rz=0.0, rx=0.0, ry=0.0):
    o = box("wood", c, s, rz=rz, rx=rx)
    o.rotation_euler[1] = ry
    C.assign(o, cm(m) if m.startswith("#") else P.mat(m))
    return o


def _posts(w, d, h, mat="wood_d"):
    for x in (-w / 2, w / 2):
        for y in (-d / 2, d / 2):
            box(mat, (x, y, h / 2), (0.07, 0.07, h))


def _counter(w, d=0.8, mat="wood"):
    box(mat, (0, 0, 0.85), (w, d, 0.08))
    box("wood_d", (0, 0.1, 0.45), (w - 0.1, d - 0.2, 0.7))


def wares(kind, w, y=-0.15, z=0.95):
    n = max(3, int(w / 0.3))
    for k in range(n):
        x = -w / 2 + 0.2 + k * (w - 0.4) / max(1, n - 1)
        if kind == "fruit":
            ball(("red", "leaf", "straw", "gold")[k % 4], (x, y, z), 0.08)
            ball(("leaf", "red", "gold", "straw")[k % 4], (x + 0.06, y + 0.12, z), 0.07)
        elif kind == "cloth":
            c = ("#8e2a22", "#2a4a7a", "#3a5a2a", "#c8a050", "#4e2e5e")[k % 5]
            _box(c, (x, y, z + 0.05), (0.18, 0.4, 0.12))
        elif kind == "pots":
            cyl("copper" if k % 2 else "red0", (x, y, z + 0.1), 0.09, 0.2, 0.06)
        elif kind == "fish":
            _box("#8a96a0", (x, y, z), (0.08, 0.32, 0.06), rz=0.3 * (k % 3 - 1))
        elif kind == "bread":
            ball("straw", (x, y, z), 0.1, s=(1.0, 1.4, 0.6))
        elif kind == "weapons":  # swords and axes laid out, a rack of spears behind
            _box("#9aa0a8", (x, y, z + 0.01), (0.05, 0.5, 0.02), rz=0.25 * (k % 2))
            _box("#4a3220", (x, y + 0.27, z + 0.01), (0.12, 0.04, 0.03), rz=0.25 * (k % 2))
            if k % 2 == 0:
                rod("wood_d", (x, 0.38, 0.9), (x + 0.05, 0.38, 2.0), 0.02)
                _box("#9aa0a8", (x + 0.05, 0.38, 2.05), (0.04, 0.04, 0.14))
        elif kind == "armour":  # helmets on the counter, a mail shirt on a stand
            ball("iron", (x, y, z + 0.06), 0.1, s=(1.0, 1.1, 0.9))
            if k % 2 == 0:
                rod("wood_d", (x, 0.35, 0.9), (x, 0.35, 1.8), 0.02)
                _box("#6e7378", (x, 0.35, 1.55), (0.36, 0.14, 0.42))
                ball("iron", (x, 0.35, 1.82), 0.08)
        elif kind == "greens":
            _box("#5a3e22", (x, y, z + 0.06), (0.24, 0.3, 0.12))
            ball("leaf", (x, y, z + 0.16), 0.1, s=(1.1, 1.3, 0.6))


def striped(w, cols, tilt=0.2, z=2.35, d=1.0):
    n = max(5, int(w / 0.22))
    sw = w / n
    for k in range(n):
        _box(cols[k % 2], (-w / 2 + sw / 2 + k * sw, 0, z), (sw, d, 0.04), rx=tilt)


def flat_stall(w, cols, ware):
    _counter(w)
    _posts(w - 0.1, 0.7, 2.3)
    striped(w + 0.05, cols)
    wares(ware, w)


def tent_stall(w, cols, ware):
    _counter(w)
    _posts(w - 0.1, 0.7, 2.2)
    for s in (-1, 1):  # two slopes meeting over the middle
        n = max(5, int(w / 0.22))
        sw = w / n
        for k in range(n):
            _box(cols[k % 2], (-w / 2 + sw / 2 + k * sw, s * 0.3, 2.45), (sw, 0.7, 0.04), rx=-s * 0.6)
    wares(ware, w)


def cart(w, cols, ware):
    box("wood", (0, 0, 0.75), (w, 0.8, 0.1))
    for x in (-w / 2, w / 2):
        box("wood_d", (x, 0, 0.9), (0.06, 0.8, 0.25))
    for y in (-0.42, 0.42):
        cyl("wood_d", (-w * 0.2, y, 0.38), 0.36, 0.06, rot=(math.pi / 2, 0, 0), verts=18)
    rod("wood_d", (w / 2, 0, 0.75), (w / 2 + 0.6, 0, 0.55), 0.03)
    rod("wood_d", (0.1, 0.2, 0.75), (0.1, 0.2, 2.2), 0.025)  # parasol
    for k in range(8):
        a = k * math.pi / 4
        _box(cols[k % 2], (0.1 + math.cos(a) * 0.35, 0.2 + math.sin(a) * 0.35, 2.12), (0.5, 0.36, 0.04), rz=a, rx=0.0, ry=0.0)
    wares(ware, w, y=0.0, z=0.85)


def double_stall(w, cols, ware):
    _counter(w)
    box("wood", (0, 0.45, 1.15), (w, 0.3, 0.06))  # upper shelf at the back
    _posts(w - 0.1, 0.7, 2.4)
    striped(w + 0.05, cols, tilt=0.35, z=2.4, d=1.2)
    wares(ware, w)
    wares(("pots", "bread", "fruit")[len(ware) % 3], w * 0.8, y=0.45, z=1.25)


def lean_to(w, cols, ware):
    for x in (-w / 2, w / 2):
        box("wood_d", (x, -0.4, 1.0), (0.07, 0.07, 2.0))
    _box(cols[0], (0, 0.0, 1.75), (w + 0.1, 1.1, 0.04), rx=0.45)  # sheet down to the back
    for x in (-w / 3, 0.0, w / 3):
        cyl("wood", (x, 0.15, 0.4), 0.22, 0.8, 0.2)  # barrels as the counter
        box("wood", (x, 0.15, 0.82), (0.45, 0.45, 0.04))
    wares(ware, w * 0.8, y=0.15, z=0.92)
    box("wood", (w / 2 + 0.3, 0.3, 0.25), (0.45, 0.45, 0.5))


def canopy(w, cols, ware):
    _counter(w)
    _posts(w - 0.1, 0.7, 2.3)
    _box(cols[0], (0, 0, 2.35), (w + 0.2, 1.0, 0.05))
    for s in (-1, 1):  # scalloped valance front and back
        for k in range(int(w / 0.25) + 1):
            _box(cols[1], (-w / 2 + k * 0.25, s * 0.5, 2.22), (0.2, 0.03, 0.2 if k % 2 else 0.14))
    wares(ware, w)


def _variant(build, w, cols, ware):
    return lambda: build(w, CLOTH[cols], ware)


# Each sells one kind of thing (the market notes: armour, weapons, food, clothes, goods).
STALLS = {f"stall_{k}": _variant(*v) for k, v in enumerate([
    (flat_stall, 1.9, "red", "fruit"), (tent_stall, 2.0, "blue", "cloth"), (cart, 1.4, "green", "greens"),
    (double_stall, 2.6, "ochre", "bread"), (lean_to, 2.0, "canvas", "pots"), (canopy, 2.2, "purple", "cloth"),
    (flat_stall, 2.2, "teal", "fish"), (double_stall, 2.6, "red", "weapons"), (canopy, 2.4, "blue", "armour"),
    (tent_stall, 2.2, "orange", "weapons"), (flat_stall, 2.4, "canvas", "armour"), (cart, 1.2, "red", "bread"),
])}
