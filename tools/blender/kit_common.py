"""Common-district pieces for the 14.11 kit (rev 3): honey/amber oak board panels with braces,
rubble-filled panels, arched leaded windows that glow, arched plank doors in stone arches with
steps, carved jetty brackets (corbels) under a moulded jetty beam, chunky slate shingle roofs
with bargeboards and an upturned finial, and gabled dormers. Built on kit_pieces/kit_slum.
"""
import math
import os
import sys

sys.path.append(os.path.dirname(__file__))
import common as C  # noqa: E402
import kit_pieces as K  # noqa: E402
import kit_slum as SL  # noqa: E402

WALL_T = K.WALL_T
_h = SL._h


def mats():
    """The common set (amber oak) plus extras. Voxel-only: plank_x/y, frame, stone, rubble,
    trim, glow, lead. Smooth-only: slate0-2, barge, roof."""
    m = K.mats("common")
    b = K.banded
    m.update(
        stone=b("common_stone", [(0.0, "#4a443a"), (0.5, "#6e6758"), (1.0, "#9a9282")], scale=20.0),
        rubble=b("common_rubble", [(0.0, "#3e3830"), (0.4, "#6a6050"), (0.75, "#8c8270"), (1.0, "#5a5a3c")],
                 scale=34.0),
        mud=b("common_mud", [(0.0, "#1f1810"), (0.6, "#3a2c1c"), (1.0, "#54422a")], scale=18.0),
        glow=SL._glow("common_glow"),
        lead=C.flat_material("common_lead", "#2a2320", 0.5),
        slates=[b(f"common_slate{i}", c, scale=14.0) for i, c in enumerate((
            [(0.0, "#232a33"), (1.0, "#3e4a58")], [(0.0, "#2e3640"), (1.0, "#4e5c6c")],
            [(0.0, "#1c2128"), (1.0, "#343e4a")]))],
        barge=b("common_barge", [(0.0, "#3a200c"), (1.0, "#7a4a1e")], scale=10.0),
        puddle=SL._puddle("common_puddle"),
        cloths=[C.flat_material(f"common_cl{i}", c, 1.0) for i, c in enumerate(("#8a3a22", "#c49040", "#d2c49a"))],
    )
    m["void"] = m["glow"]
    return m


# --- Geometry helpers ----------------------------------------------------------------------

def prism(name, axis, pts, n0, n1, mat):
    """Polygon (u, z) in the wall plane, extruded across it from n0 to n1."""
    n = len(pts)
    v = [K._ax(axis, u, n0, z) for u, z in pts] + [K._ax(axis, u, n1, z) for u, z in pts]
    faces = [tuple(range(n)), tuple(range(2 * n - 1, n - 1, -1))]
    faces += [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)]
    return K._mesh(name, v, faces, mat)


def _arc(uc, zs, r, a0, a1, k=8):
    return [(uc + r * math.cos(math.radians(a0 + (a1 - a0) * i / k)),
             zs + r * math.sin(math.radians(a0 + (a1 - a0) * i / k))) for i in range(k + 1)]


def ring(tag, axis, uc, zs, r, t, n0, n1, mats_, k=9):
    """Arch ring (voussoirs) of k stones from 180 to 0 degrees, alternating materials."""
    for i in range(k):
        a0, a1 = 180 - 180 * i / k, 180 - 180 * (i + 1) / k
        inner = _arc(uc, zs, r, a0, a1, 2)
        outer = _arc(uc, zs, r + t, a1, a0, 2)
        prism(f"{tag}_v{i}", axis, inner + outer, n0, n1, mats_[i % len(mats_)])


# --- Walls ---------------------------------------------------------------------------------

def panel_wall(tag, axis, line, u0, u1, z0, h, m, out=-1, openings=(), rubble=False):
    """Oak board-panel wall: vertical boards, posts every half tile, a mid rail and diagonal
    braces, optional rubble-filled lower panels. openings: [(kind, u_centre)] with kind
    'awin' (arched window), 'awide' (wide arched shop window), 'adoor' (arched door)."""
    n0, n1 = line - WALL_T / 2, line + WALL_T / 2
    face = n0 if out < 0 else n1
    fo = face + out * 0.05
    pk = m["plank_" + axis]
    holes = []
    for kind, uc in openings:
        if kind == "adoor":
            r = 0.3
            zs = K.DOOR_H - r
            holes.append((kind, uc, r, 0.0, zs))
        elif kind == "awide":
            r = 0.42
            holes.append((kind, uc, r, K.pxh(24), K.pxh(54)))
        else:
            r = 0.19
            holes.append((kind, uc, r, K.pxh(30), K.pxh(60)))
    # Wall body around the holes (each hole cut to its arch top), then the spandrels.
    x = u0
    for kind, uc, r, lo, zs in sorted(holes, key=lambda q: q[1]):
        K.lbox(f"{tag}_w", axis, x, uc - r, n0, n1, z0, z0 + h, pk)
        if lo > 0:
            K.lbox(f"{tag}_wb", axis, uc - r, uc + r, n0, n1, z0, z0 + lo, pk)
        K.lbox(f"{tag}_wt", axis, uc - r, uc + r, n0, n1, z0 + zs + r, z0 + h, pk)
        for side in (-1, 1):
            arc = _arc(uc, z0 + zs, r, 180 if side < 0 else 0, 90, 6)
            corner = (uc + side * r, z0 + zs + r)
            prism(f"{tag}_sp{side}", axis, arc + [corner], n0, n1, pk)
        x = uc + r
    K.lbox(f"{tag}_w", axis, x, u1, n0, n1, z0, z0 + h, pk)
    blocked = []
    for kind, uc, r, lo, zs in holes:
        blocked.append((uc - r - 0.12, uc + r + 0.12, lo, zs + r + 0.12))
        top = z0 + zs
        if kind == "adoor":
            # Plank door with an arched head, strap hinges; stone arch and jambs; steps.
            body = [(uc - r, z0), (uc + r, z0)] + _arc(uc, top, r, 0, 180, 8)
            prism(f"{tag}_door", axis, body, face - out * 0.07, face - out * 0.03, m["door"])
            for zz in (0.35, 1.2):
                K.lbox(f"{tag}_hinge", axis, uc - r + 0.03, uc + r - 0.12, face - out * 0.03, face - out * 0.01,
                       z0 + zz, z0 + zz + 0.05, m["iron"])
            K.lbox(f"{tag}_ring", axis, uc + r - 0.14, uc + r - 0.08, face - out * 0.03, face,
                   z0 + 0.85, z0 + 0.92, m["iron"])
            for s in (-1, 1):
                K.lbox(f"{tag}_jamb{s}", axis, uc + s * r - (0.12 if s < 0 else 0), uc + s * r + (0.12 if s > 0 else 0),
                       face, face + out * 0.06, z0, top, m["stone"] if s < 0 else m["trim"])
            ring(f"{tag}_arch", axis, uc, top, r, 0.13, face, face + out * 0.07, [m["stone"], m["trim"]])
            K.lbox(f"{tag}_step1", axis, uc - r - 0.15, uc + r + 0.15, face, face + out * 0.42, z0 - 0.0, z0 + 0.09,
                   m["stone"])
            K.lbox(f"{tag}_step2", axis, uc - r - 0.05, uc + r + 0.05, face, face + out * 0.24, z0 + 0.09, z0 + 0.17,
                   m["trim"])
        else:
            # Glowing leaded panes behind a lattice, thick oak frame with an arched head.
            K.lbox(f"{tag}_glass", axis, uc - r, uc + r, line - 0.02, line + 0.02, z0 + lo, top + r, m["glow"])
            nl = line + out * 0.03
            step = 0.09
            u = uc - r + step
            while u < uc + r - 0.02:
                K.lbox(f"{tag}_lv", axis, u - 0.01, u + 0.01, nl - 0.01, nl + 0.01, z0 + lo, top + r, m["lead"])
                u += step
            z = z0 + lo + step
            while z < top + r:
                K.lbox(f"{tag}_lh", axis, uc - r, uc + r, nl - 0.01, nl + 0.01, z, z + 0.018, m["lead"])
                z += step
            t = 0.08
            for s in (-1, 1):
                K.lbox(f"{tag}_fr{s}", axis, uc + s * r - (t if s < 0 else 0), uc + s * r + (t if s > 0 else 0),
                       face, fo, z0 + lo, top, m["frame"])
            ring(f"{tag}_head", axis, uc, top, r, t, face, fo, [m["frame"]], k=6)
            K.lbox(f"{tag}_sill", axis, uc - r - 0.1, uc + r + 0.1, face, fo + out * 0.05, z0 + lo - 0.07, z0 + lo,
                   m["frame"])
            if kind == "awide":
                # Goods on the sill board.
                for i in range(3):
                    uu = uc - r + 0.12 + i * 0.27
                    K.lbox(f"{tag}_good{i}", axis, uu, uu + 0.16, fo, fo + out * 0.2, z0 + lo,
                           z0 + lo + 0.1 + 0.05 * (i % 2), m["frame"])
    # Frame: posts every half tile (skipping openings), sill beam, plate, mid rail, braces.
    fm = m["frame"]

    def free(u, za, zb):
        return not any(a < u < b and not (zb <= lo_ + z0 or za >= hi_ + z0) for a, b, lo_, hi_ in blocked)
    K.lbox(f"{tag}_sillb", axis, u0, u1, face, fo, z0, z0 + 0.12, fm)
    K.lbox(f"{tag}_plate", axis, u0, u1, face, fo, z0 + h - 0.12, z0 + h, fm)
    u = u0
    posts = []
    while u <= u1 + 1e-6:
        if free(u, z0, z0 + h):
            K.lbox(f"{tag}_post", axis, u - 0.06, u + 0.06, face, fo, z0, z0 + h, fm)
            posts.append(u)
        u += 0.5
    zm = z0 + h * 0.45
    for a, b in zip(posts, posts[1:]):
        if b - a > 0.55:
            continue
        mid = (a + b) / 2
        if not free(mid, z0, z0 + h):
            continue
        K.lbox(f"{tag}_rail", axis, a, b, face, fo, zm - 0.05, zm + 0.05, fm)
        if rubble and _h(tag, a) < 0.7:
            K.lbox(f"{tag}_rub", axis, a + 0.06, b - 0.06, face, face + out * 0.025, z0 + 0.12, zm - 0.05, m["rubble"])
        # One diagonal brace per panel (alternating), in the upper half.
        if int(round(a * 2)) % 2 == 0:
            SL.strut(f"{tag}_br", K._ax(axis, a + 0.05, face + out * 0.025, zm + 0.04),
                     K._ax(axis, b - 0.05, face + out * 0.025, z0 + h - 0.13), fm, w=0.04)
        else:
            SL.strut(f"{tag}_br", K._ax(axis, b - 0.05, face + out * 0.025, zm + 0.04),
                     K._ax(axis, a + 0.05, face + out * 0.025, z0 + h - 0.13), fm, w=0.04)


def jetty(tag, axis, line, u0, u1, z, out, m, depth=0.32, every=0.5):
    """Moulded jetty beam on carved brackets (corbels): the upper storey's wall line moves
    `depth` out. The brackets are stepped wedges under joist ends."""
    face = line + out * WALL_T / 2
    u = u0 + 0.1
    while u <= u1 - 0.05:
        # Bracket: a wedge from low on the wall up to the beam, with a carved notch.
        pts = [(face, z - 0.62), (face, z - 0.1), (line + out * depth, z - 0.1), (line + out * (depth - 0.05), z - 0.22)]
        v = []
        for uu in (u - 0.06, u + 0.06):
            v += [K._ax(axis, uu, n, zz) for n, zz in pts]
        K._mesh(f"{tag}_cor", v, [(0, 1, 2, 3), (7, 6, 5, 4), (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0)],
                m["frame"])
        K.lbox(f"{tag}_corb", axis, u - 0.07, u + 0.07, face, face + out * 0.07, z - 0.7, z - 0.56, m["frame"])
        u += every
    # Moulded beam: three stepped fascias.
    for i, (dn, za, zb) in enumerate(((0.0, -0.1, 0.06), (0.04, -0.04, 0.04), (0.07, 0.02, 0.1))):
        K.lbox(f"{tag}_beam{i}", axis, u0 - 0.05, u1 + 0.05, line + out * (depth - 0.1),
               line + out * (depth + dn), z + za, z + zb, m["frame"])


def shingle_gable(tag, x0, y0, x1, y1, ze, m, ridge="y", pitch=55.0, over=0.22, course=0.13, width=0.16,
                  ends="ab", gable_key=None, barge=True, ridge_tiles=False, gables=True):
    """Chunky slate shingle gable roof: overlapping courses of irregular slates (smooth meshes,
    three tones), ridge cap, thick bargeboards with a toothed lower edge, upturned finial."""
    tp = math.tan(math.radians(pitch))
    if ridge == "x":
        ua, ub, va, vb = x0, x1, y0, y1
    else:
        ua, ub, va, vb = y0, y1, x0, x1
    vm, half = (va + vb) / 2, (vb - va) / 2
    zr = ze + half * tp
    cp, sp = math.cos(math.radians(pitch)), math.sin(math.radians(pitch))

    def P(u, v, z):
        return (u, v, z) if ridge == "x" else (v, u, z)
    ga, gb = ua - (over if "a" in ends else 0.0), ub + (over if "b" in ends else 0.0)
    slope = (half + over) / cp
    for side in (-1, 1):
        ve = va - over if side < 0 else vb + over
        n_c = int(slope / course) + 1
        for c in range(n_c):
            s0 = c * course
            s1 = min(s0 + course * 1.6, slope)

            def at(s, lift):
                v = ve + (-side) * s * cp
                z = ze - over * tp + s * sp + lift
                return v, z
            # Courses start on a world-aligned grid so per-tile slices meet.
            u = math.floor((ga - (width * 0.5 if c % 2 else 0.0)) / width) * width + (width * 0.5 if c % 2 else 0.0)
            i = int(round(u / width * 2))
            while u < gb - 0.01:
                w = width * (0.75 + 0.5 * _h(tag, side, c, i))
                ua_, ub_ = max(u, ga), min(u + w - 0.012, gb)
                if ub_ - ua_ > 0.03:
                    lift = 0.03 + 0.025 * _h(tag, side, c, i, "z")
                    drop = 0.03 * _h(tag, side, c, i, "d")
                    va0, za0 = at(s0 - drop, lift)
                    va1, za1 = at(s1, 0.0)
                    th = 0.035
                    bot = [P(ua_, va0, za0), P(ua_, va1, za1), P(ub_, va1, za1), P(ub_, va0, za0)]
                    top = [(q[0], q[1], q[2] + th) for q in bot]
                    mat = m["slates"][int(_h(tag, side, c, i, "m") * 3) % 3]
                    K.smooth(K.hexa(f"{tag}_sl", bot + top, mat))
                u += w
                i += 1
        # Underlay so no gaps show through.
        bot = [P(ga, ve, ze - over * tp), P(ga, vm, zr), P(gb, vm, zr), P(gb, ve, ze - over * tp)]
        K.smooth(K.hexa(f"{tag}_under{side}", bot + [(q[0], q[1], q[2] + 0.03) for q in bot], m["slates"][2]))
    if ridge_tiles:
        # Separate ridge tiles (world-aligned so slices meet), alternating tone.
        u = math.floor(ga / 0.2) * 0.2
        k = 0
        while u < gb - 0.01:
            a, b = P(max(u, ga), vm - 0.09, zr + 0.05), P(min(u + 0.19, gb), vm + 0.09, zr + 0.15 + 0.015 * (k % 2))
            K.smooth(K.box(f"{tag}_rt", min(a[0], b[0]), min(a[1], b[1]), a[2], max(a[0], b[0]), max(a[1], b[1]),
                           b[2], m.get("ridge", m["slates"][k % 2])))
            u += 0.2
            k += 1
    else:
        a, b = P(ga, vm - 0.08, zr + 0.06), P(gb, vm + 0.08, zr + 0.16)
        K.smooth(K.box(f"{tag}_ridge", min(a[0], b[0]), min(a[1], b[1]), a[2], max(a[0], b[0]), max(a[1], b[1]), b[2],
                       m["slates"][2]))
    # Gable triangles (oak boards) and bargeboards with a toothed edge and a finial.
    key = gable_key or ("plank_y" if ridge == "x" else "plank_x")
    for u in [u_ for u_, e in ((ua, "a"), (ub, "b")) if e in ends and gables]:
        tri = [P(u - WALL_T / 2, va, ze), P(u - WALL_T / 2, vb, ze), P(u - WALL_T / 2, vm, zr),
               P(u + WALL_T / 2, va, ze), P(u + WALL_T / 2, vb, ze), P(u + WALL_T / 2, vm, zr)]
        K._mesh(f"{tag}_gable", tri, [(0, 1, 2), (5, 4, 3), (0, 3, 4, 1), (1, 4, 5, 2), (2, 5, 3, 0)], m[key])
        if not barge:
            continue
        ue = ga if u == ua else gb
        uo = ue + (-0.07 if u == ua else 0.07)
        for side in (-1, 1):
            ve = va - over if side < 0 else vb + over
            zl = ze - over * tp
            bw = 0.2  # board depth (vertical)
            vz = [(ve, zl - bw + 0.06), (vm, zr - bw + 0.06), (vm, zr + 0.14), (ve, zl + 0.14)]
            p = [P(ue, v_, z_) for v_, z_ in vz]
            p2 = [P(uo, v_, z_) for v_, z_ in vz]
            ob = K._mesh(f"{tag}_barge{u}{side}", p + p2,
                         [(0, 1, 2, 3), (7, 6, 5, 4), (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0)], m["barge"])
            K.smooth(ob)
            K.recalc(ob)
            # Teeth (carved drops) under the board.
            for k in range(1, 6):
                f = k / 6
                v = ve + (vm - ve) * f
                z = zl + (zr - zl) * f - bw + 0.06
                a_, b_ = P(min(ue, uo), v - 0.035, z - 0.08), P(max(ue, uo), v + 0.035, z)
                K.smooth(K.box(f"{tag}_tooth", min(a_[0], b_[0]), min(a_[1], b_[1]), a_[2],
                               max(a_[0], b_[0]), max(a_[1], b_[1]), b_[2], m["barge"]))
        # Finial: a post at the apex with an upturned tip.
        SL.strut(f"{tag}_fin{u}", P(uo, vm, zr - 0.15), P(uo, vm, zr + 0.42), m["barge"], w=0.045)
        K.smooth(bpy_last(f"{tag}_fin{u}"))
        SL.strut(f"{tag}_fintip{u}", P(uo, vm, zr + 0.38), P(uo + (-0.12 if u == ua else 0.12), vm, zr + 0.55),
                 m["barge"], w=0.035)
        K.smooth(bpy_last(f"{tag}_fintip{u}"))
    return zr


def bpy_last(name):
    import bpy
    return bpy.data.objects[name]


def dormer(tag, x, y0, y1, z_sill, m, depth=1.0, pitch=50.0):
    """Small gabled dormer on a roof slope facing +X (its window glows): oak cheeks, an arched
    leaded window, a little slate gable roof with bargeboards and a finial. x = front face,
    y0..y1 = width, z_sill = where the front meets the roof."""
    z0 = z_sill - K.pxh(26)
    h = K.pxh(60) + 0.19 + 0.12
    K.box(f"{tag}_cheekL", x - depth, y0, z0, x, y0 + 0.08, z0 + h, m["plank_x"])
    K.box(f"{tag}_cheekR", x - depth, y1 - 0.08, z0, x, y1, z0 + h, m["plank_x"])
    panel_wall(f"{tag}_f", "y", x, y0, y1, z0, h, m, out=1, openings=[("awin", (y0 + y1) / 2)])
    shingle_gable(f"{tag}_r", x - depth, y0 - 0.02, x + 0.02, y1 + 0.02, z0 + h, m, ridge="x", pitch=pitch,
                  over=0.1, course=0.11, width=0.13)
