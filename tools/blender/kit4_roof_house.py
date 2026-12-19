"""Kit v4 check: one house roofed from a roofs_* cell sheet, assembled the way the game draws pieces (anchor maths,
scale 2.0 sheets, ground shadow sprites, painter order far to near), so two sheet folders can be compared side by side.

    python tools/blender/kit4_roof_house.py <out.png> <sheet dir> [<sheet dir> ...] [--sheet=roofs_steep]
        [--walls=assets/rendered/buildings3] [--wsheet=walls_common] [--gsheet=roofs_steep_gables_<style>] [--w=4] [--d=4]
        [--flat=roofs_flat_<style>: a flat roof with parapets from that sheet, in the walls folder] [--hatch=i,j,y|x]

House: w cells along x (ridge x), d cells deep (an even number), one common storey, door and windows on the front
(-y) side, the gable end on +x. Needs only numpy and Pillow.
"""
import json
import os
import sys

import numpy as np
from PIL import Image

RX, RY = 64.0, 32.0
GROUND = np.array((0.47, 0.45, 0.42), np.float32)
TOP = 192          # common ground storey top, sheet px (kit3_dims)


def lin(c):
    return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)


class Sheets:
    def __init__(self, d):
        self.d, self.idx, self.pages = d, {}, {}

    def get(self, sheet, pid):
        if sheet not in self.idx:
            p = os.path.join(self.d, sheet + ".json")
            self.idx[sheet] = json.load(open(p)) if os.path.exists(p) else {"pieces": {}}
        m = self.idx[sheet]["pieces"].get(pid)
        if m is None:
            return None, None
        pg = os.path.join(self.d, m["page"])
        if pg not in self.pages:
            self.pages[pg] = np.asarray(Image.open(pg).convert("RGBA"), np.float32) / 255.0
        x, y, w, h = m["rect"]
        img = self.pages[pg][y:y + h, x:x + w]
        k = int(round(2.0 / float(self.idx[sheet].get("scale", 2.0))))
        anc = m["anchor"]
        if k > 1:
            img = np.repeat(np.repeat(img, k, 0), k, 1)
            anc = [anc[0] * k, anc[1] * k]
        return img, dict(m, anchor=anc)


def place(canvas, img, ox, oy, u, v, z, anc, mode="over"):
    px = int(round(ox + RX * (u + v) - anc[0]))
    py = int(round(oy - RY * (v - u) - z - anc[1]))
    h, w = img.shape[:2]
    y0, x0 = max(py, 0), max(px, 0)
    y1, x1 = min(py + h, canvas.shape[0]), min(px + w, canvas.shape[1])
    if y1 <= y0 or x1 <= x0:
        return
    s = img[y0 - py:y1 - py, x0 - px:x1 - px]
    d = canvas[y0:y1, x0:x1]
    a = s[..., 3:4]
    if mode == "over":
        d[...] = s[..., :3] * a + d * (1 - a)
    else:
        d[...] = d * (1 - a + a * s[..., :3])


def plan(W, Dp, step_px):
    """[(sheet key, id, u, v, z_px, order)]: 'w' walls, 'r' roof. The draw order is the game's (BuildingKit and
    RoofPlan): walls, plinths and posts by u - v here (u + v in the game's frame, whose y is this one's -v), plinth edges
    -0.1, plinth corners +0.25, posts +0.3; every roof piece after the walls, by (cell x - cell y) * 8 + rank, rank 0
    for gable wall columns, 1 for the roof over a column (<id>_rim, from the roof sheet), 2 for the roof planes, 3 for ridge caps (so a gable column is drawn under the roof cell
    beside it)."""
    P = []
    for i in range(W):
        if i != W // 2:     # (no plinth across the doorway, as in the game: the door piece has its own)
            P.append(("w", "plinth_L", i + 0.5, 0, 0, (0, i + 0.5 - 0.1)))
        P.append(("w", "wall_door_closed_L" if i == W // 2 else "wall_window_L", i + 0.5, 0, 0, (0, i + 0.5)))
    for j in range(Dp):
        P.append(("w", "plinth_R", W, j + 0.5, 0, (0, W - j - 0.5 - 0.1)))
        P.append(("w", "wall_window_R" if j in (0, Dp - 1) else "wall_plain_R", W, j + 0.5, 0, (0, W - j - 0.5)))
    for (u, v) in ((0, 0), (W, 0), (W, Dp)):
        P.append(("w", "plinth_corner", u, v, 0, (0, u - v + 0.25)))
        P.append(("w", "post_outer", u, v, 0, (0, u - v + 0.3)))
    if FLAT[0]:
        # a flat roof (roofs_flat_<style>, anchored at the storey top): the back parapets (behind everything on the
        # roof), every deck cell, the front parapets in the walls' order (by u - v), then the corner piers (each pier
        # piece redraws the parapet ends in front of it)
        zt = TOP
        for i in range(W):
            for j in range(Dp):
                sides = (["ny"] if j == 0 else ["py"] if j == Dp - 1 else []) + (["px"] if i == W - 1 else ["nx"] if i == 0 else [])
                pid = "flat_deck" + "".join("_" + x for x in sides)
                if HATCH[0] and (i, j) == HATCH[0][:2]:
                    pid = pid.replace("flat_deck", "flat_hatch_" + HATCH[0][2])
                P.append(("f", pid, i + 0.5, j + 0.5, zt, (1, i - j)))
        for i in range(W):
            P.append(("f", "parapet_L", i + 0.5, 0, zt, (2, i + 0.5)))
            P.append(("f", "parapet_back_L", i + 0.5, Dp, zt, (0.5, i + 0.5 - Dp)))
        for j in range(Dp):
            P.append(("f", "parapet_R", W, j + 0.5, zt, (2, W - j - 0.5)))
            P.append(("f", "parapet_back_R", 0, j + 0.5, zt, (0.5, -j - 0.5)))
        for (nm, u, v) in (("pier_front", W, 0), ("pier_left", 0, 0), ("pier_right", W, Dp), ("pier_back", 0, Dp)):
            P.append(("f", nm, u, v, zt, (3, u - v)))
        return P
    half = Dp // 2
    S = 2.0 * step_px
    roof = []
    for a in range(W):
        end = a == W - 1
        for c in range(half):
            pid = ("rx_eave" if c == 0 else "rx_mid") + ("_end" if end else "")
            pid = pid.replace("rx_mid_end", "rx_end")
            roof.append((pid, a + 0.5, c + 0.5, c, (a, c), 2))
        roof.append(("rx_cap_end" if end else "rx_cap", a + 0.5, float(half), half, (a, half), 3))
    # gable wall columns at x = W, each belonging to the end cell beside it
    for c in range(Dp):
        if c < half:
            pid, m = f"gx_up{c}", c
        else:
            m = Dp - 1 - c
            pid = f"gx_dn{m}"
        roof.append((pid, float(W), c + 0.5, m, (W - 1, c), 0))
        roof.append((pid + "_rim", float(W), c + 0.5, m, (W - 1, c), 1))   # the roof over the column (roof sheet)
    for (pid, u, v, m, cell, rank) in roof:
        P.append(("r", pid, u, v, m * S, (1, (cell[0] - cell[1]) * 8 + rank)))
    return P


def plan_l():
    """An L-shaped house from pieces (walls and a flat roof only): a wing 2 x 2 in front of the left half of a block
    4 x 3, so its inside corner at (2, 2) faces the camera. Same orders as plan(); an inside corner piece (post_inner,
    plinth_corner_inner, parapet_inner) is drawn after the two edge pieces beside it (+0.55)."""
    cells = {(i, j) for i in range(2) for j in range(2)} | {(i, j) for i in range(4) for j in range(2, 5)}
    P = []
    L_edges = [(0.5, 0), (1.5, 0), (2.5, 2), (3.5, 2)]             # front runs facing -v
    R_edges = [(2, 0.5), (2, 1.5), (4, 2.5), (4, 3.5), (4, 4.5)]  # front runs facing +u
    door = (2.5, 2)
    for (u, v) in L_edges:
        if (u, v) != door:
            P.append(("w", "plinth_L", u, v, 0, (0, u - v - 0.1)))
        P.append(("w", "wall_door_closed_L" if (u, v) == door else "wall_window_L", u, v, 0, (0, u - v)))
    for (u, v) in R_edges:
        P.append(("w", "plinth_R", u, v, 0, (0, u - v - 0.1)))
        P.append(("w", "wall_window_R" if v in (0.5, 3.5) else "wall_plain_R", u, v, 0, (0, u - v)))
    for (u, v) in ((0, 0), (2, 0), (4, 2), (4, 5)):
        P.append(("w", "plinth_corner", u, v, 0, (0, u - v + 0.25)))
        P.append(("w", "post_outer", u, v, 0, (0, u - v + 0.3)))
    P.append(("w", "plinth_corner_inner", 2, 2, 0, (0, 0.45)))
    P.append(("w", "post_inner", 2, 2, 0, (0, 0.55)))
    zt = TOP
    for (i, j) in sorted(cells):
        sides = (["ny"] if (i, j - 1) not in cells else ["py"] if (i, j + 1) not in cells else []) + \
                (["px"] if (i + 1, j) not in cells else ["nx"] if (i - 1, j) not in cells else [])
        pid = "flat_deck" + "".join("_" + x for x in sides)
        if HATCH[0] and (i, j) == HATCH[0][:2]:
            pid = pid.replace("flat_deck", "flat_hatch_" + HATCH[0][2])
        P.append(("f", pid, i + 0.5, j + 0.5, zt, (1, i - j)))
    for (u, v) in L_edges:
        P.append(("f", "parapet_L", u, v, zt, (2, u - v)))
    for (u, v) in R_edges:
        P.append(("f", "parapet_R", u, v, zt, (2, u - v)))
    for i in range(4):
        P.append(("f", "parapet_back_L", i + 0.5, 5, zt, (0.5, i + 0.5 - 5)))
    for j in range(5):
        P.append(("f", "parapet_back_R", 0, j + 0.5, zt, (0.5, -j - 0.5)))
    P.append(("f", "parapet_inner", 2, 2, zt, (2, 0.55)))
    for (nm, u, v) in (("pier_left", 0, 0), ("pier_front", 2, 0), ("pier_front", 4, 2), ("pier_right", 4, 5),
                       ("pier_back", 0, 5)):
        P.append(("f", nm, u, v, zt, (3, u - v)))
    return P


SHAPE = [""]           # --shape=L: plan_l() (needs --flat)
WSHEET = ["walls_common"]
HATCH = [None]         # --hatch=i,j,y|x: a roof hatch in that cell of a flat roof (pieces exist for the plain cell and
                       # the cells by the back and left edges)
FLAT = [""]            # --flat=roofs_flat_<style>: a flat roof from that sheet (in the walls folder) instead
GSHEET = [""]          # --gsheet: gable wall columns from their own sheet (kit4_roofset --style)


def compose(d, sheet, walls_dir, W, Dp):
    rs, ws = Sheets(d), Sheets(walls_dir)
    step_px = float(rs.idx.get(sheet, {}).get("step_px", 0)) or None
    rs.get(sheet, "rx_mid")
    step_px = float(rs.idx[sheet].get("step_px", 39.19)) if not FLAT[0] else 0.0
    Hc, Wc = 900, 1100
    ox, oy = 260, 700
    img = np.zeros((Hc, Wc, 3), np.float32) + GROUND
    pl = sorted(plan_l() if SHAPE[0] == "L" else plan(W, Dp, step_px), key=lambda p: p[5])
    def get(k, pid):
        if k == "w":
            return ws.get(WSHEET[0], pid)
        if k == "f":
            return ws.get(FLAT[0], pid)
        if pid.startswith("g") and GSHEET[0] and not pid.endswith("_rim"):
            return rs.get(GSHEET[0], pid)
        return rs.get(sheet, pid)
    gshift = None
    for (k, pid, u, v, z, _o) in pl:          # ground shadows first
        sh = ws if k in "wf" else rs
        sn = (WSHEET[0] if k == "w" else FLAT[0] if k == "f" else sheet) + "_shadow"
        im, m = sh.get(sn, pid + "_ground")
        if im is not None:
            gs = sh.idx[sn].get("ground_shift", [0, 0])
            E = z + 2 * m.get("ground_z", 0)
            place(img, im, ox + E * gs[0], oy + E * gs[1], u, v, z - E, m["anchor"], "mul")
    missing = []
    for (k, pid, u, v, z, _o) in pl:
        im, m = get(k, pid)
        if im is None:
            missing.append(pid)
            continue
        place(img, im, ox, oy, u, v, z, m["anchor"])
    if missing:
        print("missing", d, missing)
    return img


def main():
    a = [x for x in sys.argv[1:] if not x.startswith("--")]
    o = dict((x[2:].split("=", 1) + [""])[:2] for x in sys.argv[1:] if x.startswith("--"))
    out, dirs = a[0], a[1:]
    sheet = o.get("sheet", "roofs_steep")
    walls = o.get("walls", "assets/rendered/buildings3")
    W, Dp = int(o.get("w", 4)), int(o.get("d", 4))
    WSHEET[0] = o.get("wsheet", "walls_common")
    GSHEET[0] = o.get("gsheet", "")
    FLAT[0] = o.get("flat", "")
    SHAPE[0] = o.get("shape", "")
    if o.get("hatch"):
        hi, hj, ha = o["hatch"].split(",")
        HATCH[0] = (int(hi), int(hj), ha)
    ims = [compose(d, sheet, walls, W, Dp) for d in dirs]
    row = np.concatenate([np.concatenate([i, np.zeros((i.shape[0], 8, 3), np.float32) + 0.1], 1) for i in ims], 1)
    Image.fromarray((np.clip(row, 0, 1) * 255).astype(np.uint8)).save(out)
    print("saved", out, row.shape[1], "x", row.shape[0])


if __name__ == "__main__":
    main()
