"""Kit v4 preview: a whole two-storey house in one wall style, with a 3D roof, rendered on the kit camera and lights
(art scale 2.0, ground visible), so each style can be judged as a building. Also a cut-away room with floor, stair,
inner walls and an open door.

    python tools/blender/kit4_house.py -- <out_dir> --style=timber [--upper=timber] [--roof=slate] [--samples=48]
    python tools/blender/kit4_house.py -- <out_dir> --room=planks [--style=timber]

Writes <out_dir>/house_<style>[_<upper>].png or room_<floor>_<style>.png.
"""
import math
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.append(HERE)
import bpy  # noqa: E402
import bmesh  # noqa: E402
import kit3_render as KR  # noqa: E402
import kit3_style as ST  # noqa: E402
import roof3d as R3  # noqa: E402
import kit4_solid as KS  # noqa: E402
import wall3d as W  # noqa: E402

ROOF_FOR = {"timber": "slate", "stone": "slate", "brick": "slate", "log": "log", "sandstone": "clay", "marble": "slate",
            "fieldstone": "thatch", "plank": "log", "adobe": "clay", "limestone": "slate", "bluestone": "slate",
            "greybrick": "slate"}


COVER_KIND = {"slate": 2.0, "clay": 7.0, "log": 1.0, "thatch": 8.0, "shake": 1.0}


def roof_mesh(prisms, cover="slate"):
    """A roof3d covering as a kit v4 mesh: its colours, a material kind for the cover, the grain down the slope."""
    b2 = R3.to_bmesh(prisms)
    tmp = bpy.data.meshes.new("_r")
    b2.to_mesh(tmp)
    b2.free()
    bm = bmesh.new()
    bm.from_mesh(tmp)
    bpy.data.meshes.remove(tmp)
    lay = {k: bm.faces.layers.float_color.get(k) or bm.faces.layers.float_color.new(k) for k in KS.LAYERS}
    kind = COVER_KIND.get(cover, 2.0)
    z = np.array([0, 0, 1.0])
    for f in bm.faces:
        n = np.array(f.normal)
        d = np.cross(np.cross(n, z), n)
        if np.linalg.norm(d) < 1e-3 or abs(n[2]) < 0.2:
            d = np.array([0, 1.0, -1.0]) if abs(n[0]) < 0.7 else np.array([1.0, 0, -1.0])
        d = d / np.linalg.norm(d)
        f[lay["Fo"]] = (*f.calc_center_median(), 0.37 * (hash(tuple(np.round(n, 2))) % 7))
        f[lay["Fu"]] = (*d, kind)
        f[lay["Fv"]] = (*np.cross(n, d), 0.0)
        f[lay["Em"]] = (0.0, 0.0, 0.0, 1.0)
    return bm


def house(style, upper, cover, Wn=3, Dn=2, seed=3.0):
    stg = W.STYLES[style]
    stu = W.STYLES[upper]
    parts = []
    T0, T1 = stg["T"], stu["T"]
    win_g = dict(kind="window", z0=0.98, z1=1.76)
    sides = [  # A, U, N, length, ends, openings (ground), openings (upper), log phase
        ((0, 0, 0), (1, 0, 0), (0, -1, 0), Wn, (1, 1), [dict(win_g, s0=0.24, s1=0.76), dict(kind="door", s0=1.5 - W.DOOR_W / 2,
                                                                                         s1=1.5 + W.DOOR_W / 2,
                                                                                         z0=W.PL, z1=W.PL + W.DOOR_H),
                                                        dict(win_g, s0=2.24, s1=2.76)], 0.0),
        ((Wn, 0, 0), (0, 1, 0), (1, 0, 0), Dn, (-1, -1), [dict(win_g, s0=0.74, s1=1.26)], 0.5),
        ((Wn, Dn, 0), (-1, 0, 0), (0, 1, 0), Wn, (1, 1), [dict(win_g, s0=1.24, s1=1.76)], 0.0),
        ((0, Dn, 0), (0, -1, 0), (-1, 0, 0), Dn, (-1, -1), [], 0.5),
    ]
    top_g = W.TOP
    top_u = W.TOP + W.STOREY
    for (A, U, N, L, ends, ops, phase) in sides:
        e = tuple(x * (T0 / 2) for x in ends)
        z0 = W.PL if stg.get("plinth") else 0.0
        if stg.get("plinth"):
            pw = W.WF(A, U, N)
            pp = W.Part()
            W.plinth(pw, "fieldstone", L, 0.0, W.PL, T0, tuple(x * (T0 / 2 + 0.03) for x in ends), pp, seed)
            parts.append(pp)
        doors = [o for o in ops if o["kind"] == "door"]
        ops_g = [dict(o, z0=max(o["z0"], z0)) for o in ops]
        parts.append(W.wall(style, A, U, N, L, z0, top_g, ops_g, e, seed=seed, lit=False, log_phase=phase))
        # upper storey: windows above the ground ones
        ops_u = [dict(kind="window", s0=o["s0"], s1=o["s1"], z0=top_g + 0.74, z1=top_g + 1.46) for o in ops
                 if o["kind"] == "window"] + [dict(kind="window", s0=d["s0"] + 0.02, s1=d["s1"] - 0.02, z0=top_g + 0.74,
                                                   z1=top_g + 1.46) for d in doors]
        eu = tuple(x * (T1 / 2) for x in ends)
        parts.append(W.wall(upper, A, U, N, L, top_g, top_u, ops_u, eu, seed=seed + 1, lit=False,
                            log_phase=phase + (0.0 if upper != "log" else 0.0)))
    # jetty-like beam between storeys for timber over stone (stone_base): a moulded oak beam
    # roof
    E, OV, T = 0.45, 0.35, 0.16
    ze = top_u - 0.05
    hw = Dn / 2 + E
    sp = ST.gable_spec("common", -OV, Wn + OV, -E, Dn + E, ze, 1.0, "x", Dn / 2, hw, T, verge=("x0", "x1"), seed=4)
    sp["hips"] = []
    sp["edc"] = sp["hw"]
    roof = R3.build([sp], (-OV, Wn + OV, -E, Dn + E), cover)
    # gable walls: the upper style above the top, cut to the roof's underside
    gparts = []
    for (A, U, N, L, ends) in (((Wn, 0, 0), (0, 1, 0), (1, 0, 0), Dn, (-1, -1)), ((0, Dn, 0), (0, -1, 0), (-1, 0, 0), Dn,
                                                                                (-1, -1))):
        gparts.append(W.wall(upper, A, U, N, L, top_u, top_u + hw + 0.1, [], (0.0, 0.0), seed=seed + 2, lit=False, gable=True,
                             log_phase=0.5))
    return parts, gparts, roof, (sp, ze, hw, T, cover)


def build_scene(parts, gparts, roof, rspec):
    objs = []
    allp = W.Part()
    for p in parts:
        allp.add(p)
    bm = KS.to_bmesh(allp.solids + allp.glow, allp.sheets)
    ob = KS.to_object(bm, "walls")
    bm.free()
    objs.append(ob)
    gp = W.Part()
    for p in gparts:
        gp.add(p)
    bm = KS.to_bmesh(gp.solids, gp.sheets)
    sp, ze, hw, T = rspec[:4]
    top = ze + hw
    rc = sp["rc"]
    for sg in (-1, 1):
        # remove what is above the roof's underside: planes through the ridge line at (top - T), sloping down
        no = np.array([0.0, sg * 1.0, 1.0]) / math.sqrt(2)
        co = (0.0, rc, top - T - 0.02)
        geom = list(bm.verts) + list(bm.edges) + list(bm.faces)
        bmesh.ops.bisect_plane(bm, geom=geom, dist=1e-7, plane_co=co, plane_no=tuple(no), clear_outer=True)
    ob = KS.to_object(bm, "gables")
    bm.free()
    if ob:
        objs.append(ob)
    bm = roof_mesh(roof, rspec[4] if len(rspec) > 4 else "slate")
    ob = KS.to_object(bm, "roof")
    bm.free()
    objs.append(ob)
    return objs


def render(scene, objs, out, lo, hi):
    KR.set_mode(scene, "day", objs, [])
    KR.RIG["ground"].hide_render = False
    KR.RIG["bounce"].hide_render = True
    win = KR.win_of(KR.corners(np.array(lo), np.array(hi)))
    KR.window(scene, win)
    scene.render.filepath = out
    bpy.ops.render.render(write_still=True)
    print("saved", out, win[2], "x", win[3], flush=True)


def room(floor_kind, style, seed=2.0):
    """A cut-away room 3 x 3: the far walls (inner faces), the floor, a stair along the back wall, an open door."""
    parts = []
    p = W.Part()
    W.floor(floor_kind, 0, 0, 3, 3, W.PL, p, seed)
    parts.append(p)
    st = W.STYLES[style]
    T = st["T"]
    # far walls seen from inside: the back (y = 3, facing -y inward... built facing +y, we see the inner face) and left
    parts.append(W.wall(style, (3, 3, 0), (-1, 0, 0), (0, 1, 0), 3, W.PL, W.TOP, [dict(kind="window", s0=1.9, s1=2.42,
                                                                                         z0=0.98, z1=1.76)],
                        (T / 2, T / 2), seed=seed, lit=False))
    parts.append(W.wall(style, (0, 3, 0), (0, -1, 0), (-1, 0, 0), 3, W.PL, W.TOP,
                        [dict(kind="door_open", s0=1.98 - W.DOOR_W / 2, s1=1.98 + W.DOOR_W / 2, z0=W.PL,
                              z1=W.PL + W.DOOR_H)], (-T / 2, -T / 2), seed=seed,
                        lit=False))
    # cut wall stubs on the near sides (low, so the room reads)
    parts.append(W.wall(style, (0, 0, 0), (1, 0, 0), (0, -1, 0), 3, W.PL, W.PL + 0.35, [], (T / 2, T / 2), seed=seed, lit=False))
    parts.append(W.wall(style, (3, 0, 0), (0, 1, 0), (1, 0, 0), 3, W.PL, W.PL + 0.35, [], (-T / 2, -T / 2), seed=seed, lit=False))
    sp = W.Part()
    W.stair(0.35, 0.25, (0, 1), W.PL, W.STOREY, 3 - 0.25 - T / 2 - 0.05, sp, kind="wood" if floor_kind != "marble" else
            "stone", width=0.62)
    # stair along the left wall, climbing toward the back
    parts.append(sp)
    return parts


def main():
    argv = sys.argv[sys.argv.index("--") + 1:]
    out_dir = os.path.abspath(argv[0])
    o = dict((a[2:].split("=", 1) + [""])[:2] for a in argv[1:] if a.startswith("--"))
    style = o.get("style", "timber")
    os.makedirs(out_dir, exist_ok=True)
    scene = KR.setup(int(o.get("samples", 48)))
    KR.RIG["ground"].location.z = 0.0
    if "room" in o:
        parts = room(o["room"], style)
        allp = W.Part()
        for p in parts:
            allp.add(p)
        bm = KS.to_bmesh(allp.solids + allp.glow, allp.sheets)
        objs = [KS.to_object(bm, "room")]
        bm.free()
        render(scene, objs, os.path.join(out_dir, f"room_{o['room']}_{style}.png"), (-0.3, -0.3, 0), (3.3, 3.3, W.TOP + 1.2))
        return
    upper = o.get("upper", style)
    cover = o.get("roof", ROOF_FOR.get(upper, "slate"))
    parts, gparts, roof, rspec = house(style, upper, cover)
    objs = build_scene(parts, gparts, roof, rspec)
    name = f"house_{style}" + (f"_{upper}" if upper != style else "") + ".png"
    sp, ze, hw, T = rspec[:4]
    render(scene, objs, os.path.join(out_dir, name), (-0.6, -0.7, 0), (3.6, 2.7, ze + hw + 0.3))


if __name__ == "__main__":
    main()
