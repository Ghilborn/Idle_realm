"""Size each split item to its real length and put it in its hold frame.

blender -b --python tools/blender/char_pipeline/size_items.py

Reads  items/working/items_split.blend, items_rules.json
Writes items/working/items_sized.blend (+ .json), working/preview/sized_items.png (line-up beside a 1.9 m bar)

Hold frame of every item: origin = grip point (centre of the haft at `grip`), +Z = out of the thumb side of the fist
(`tip`), +X = the sheet's +X (blade edge / axe head) = towards the knuckles, Y = Z x X. Uniform scale to `length`;
the bardiche is scaled so its head is `head` m long, then only its haft is drawn out to `length` (owner).
"""
import bpy, sys, os, json
sys.path.insert(0, os.path.dirname(__file__))
import cpkit as C
import numpy as np
from mathutils import Matrix, Vector

HERE = os.path.dirname(__file__); ROOT = "A:/IdleRealm/art_src/characters/items"
R = json.load(open(os.path.join(HERE, "items_rules.json")))["items"]
bpy.ops.wm.open_mainfile(filepath=f"{ROOT}/working/items_split.blend")
out = {}


def plain(name, rgb):
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    m.use_nodes = True; bsdf = m.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (*rgb, 1); bsdf.inputs["Roughness"].default_value = 0.7
    m.diffuse_color = (*rgb, 1)
    return m


def add_back(o, cfg):
    """Shield back: faces turned to +Y get one plain colour; a forearm strap and a hand grip are added on the back.
    Hold frame: +Z = up (thumb), the emblem faces -Y, the hand lies to -X (shield worn on the left forearm)."""
    import bmesh
    me = o.data
    mb = plain(o.name + "_back", cfg["colour"]); ms = plain(o.name + "_strap", cfg["strap"])
    me.materials.append(mb); me.materials.append(ms); ib, is_ = len(me.materials) - 2, len(me.materials) - 1
    bm = bmesh.new(); bm.from_mesh(me); bm.faces.ensure_lookup_table(); bm.normal_update()
    # a flat board back: Meshy made the wooden shield a solid lens (25 cm deep, the boss bulging out of the back),
    # which held the forearm 6-15 cm off it. Everything behind the rim's back is pressed onto the rim's back plane;
    # the front (emblem, -Y) is untouched.
    P_ = np.array([v.co[:] for v in bm.verts]); cx, cz = (P_[:, 0].max() + P_[:, 0].min()) / 2, (P_[:, 2].max() + P_[:, 2].min()) / 2
    r_ = np.hypot(P_[:, 0] - cx, P_[:, 2] - cz)
    rim = r_ > 0.85 * r_.max()
    yp = float(np.percentile(P_[rim, 1], 90)) if rim.sum() > 20 else float(P_[:, 1].max())
    flat = 0
    for v in bm.verts:
        if v.co.y > yp:
            v.co.y = yp; flat += 1
    bm.normal_update()
    n_back = 0
    for f in bm.faces:
        if f.normal.y > 0.3:
            f.material_index = ib; n_back += 1
    co = np.array([v.co[:] for v in bm.verts])
    def back_y(x, z):
        m = (np.abs(co[:, 0] - x) < 0.03) & (np.abs(co[:, 2] - z) < 0.03)
        return float(co[m, 1].max()) if m.sum() else float(co[:, 1].max())
    def box(c, size):
        r = bmesh.ops.create_cube(bm, size=1.0)
        for v in r["verts"]:
            v.co = Vector((c[0] + v.co.x * size[0], c[1] + v.co.y * size[1], c[2] + v.co.z * size[2]))
        for f in {f for v in r["verts"] for f in v.link_faces}: f.material_index = is_
    # hand grip: a bar along Z at x = -0.12 on two posts, standing BAR_OFF off the back so the closed fist is round it
    # (the palm faces the wearer, the back of the hand the shield; owner 2026-12-12: "the hero isn't holding the
    # handle"); forearm strap: a band at x = +0.08, STRAP_OFF off the back, on posts: a loop the forearm passes through
    # (the forearm runs 3 cm nearer the shield than the grip, `rigkit.GRIP_N`)
    # The Meshy shields' backs bulge toward the wearer (a solid lens), so the forearm lies on ONE straight line along
    # X clear of the whole back under it (ARM_R: forearm radius + a little), the bar 3 cm past that line, the strap
    # band just over the forearm.
    # The arm line's height (z) is chosen where the back is flattest near the middle: through the centre it had to
    # clear the boss bulging out of the back and stood 10-15 cm off on long posts (close-ups 2026-12-12).
    ARM_R, GRIP_N, BAND = 0.06, 0.03, 0.07          # the male forearm is ~5.5 cm thick in radius near the strap
    def line_y(za):
        return max(back_y(x, z) for x in np.linspace(-0.16, 0.26, 15) for z in (za - 0.04, za, za + 0.04))
    zs = co[:, 2]; zr = 0.6 * min(-zs.min(), zs.max())
    za = min(np.linspace(-zr, zr, 15), key=lambda z_: line_y(z_) + 0.15 * abs(z_))
    axis = line_y(za) + ARM_R
    info = {"back_faces": n_back, "arm_axis_y": round(axis, 4), "arm_z": round(float(za), 4),
            "back_plane_y": round(yp, 4), "flattened": flat}
    for x, y, w, h, key in ((-0.12, axis + GRIP_N, 0.026, 0.13, "bar"), (0.08, axis + BAND, 0.045, 0.17, "strap")):
        box((x, y, za), (w, 0.012 if key == "strap" else w, h))                   # bar / band
        for z in (za - h / 2, za + h / 2):                                           # posts to the shield
            yb = back_y(x, z); box((x, (yb + y) / 2, z), (0.02, y - yb + 0.01, 0.02))
        info[key] = [round(x, 4), round(y, 4), round(float(za), 4)]                # centre, hold frame (before any scale)
    bm.to_mesh(me); bm.free(); me.update()
    return info


for name, it in R.items():
    if not isinstance(it, dict):          # notes ("_owner", "_review_pass1") are not items
        continue
    o = bpy.data.objects[name]
    p = np.array([v.co[:] for v in o.data.vertices])
    if it.get("axis") == "pca":
        c0 = p.mean(0); q = p - c0; w, V = np.linalg.eigh(q[:, [0, 2]].T @ q[:, [0, 2]])
        a2 = V[:, np.argmax(w)]; ax = np.array([a2[0], 0, a2[1]])
        if ax[2] < 0: ax = -ax                       # 'up' = the end higher on the sheet
    else:
        ax = np.array([0, 0, 1.0])
    s_ = p @ ax; lo, hi = s_.min(), s_.max(); ext = hi - lo
    up = ax if it["tip"] == "up" else -ax
    xs = np.array([1.0, 0, 0]); xs = xs - xs.dot(ax) * ax; xs /= np.linalg.norm(xs)
    sg = lo + it["grip"] * ext
    sl = np.abs(s_ - sg) < 0.012 * ext / 0.5
    core = p[sl] if sl.sum() > 10 else p
    if it.get("string") and sl.sum() > 10:
        # bow: the slice at the grip height holds the riser and the string; the hand closes on the riser (owner
        # 2026-12-12: held by the handle, not the string): split the slice at its largest gap, keep the bigger side
        xv = core @ xs; o_ = np.argsort(xv); gaps = np.diff(xv[o_]); k_ = int(np.argmax(gaps))
        a_, b_ = core[o_[:k_ + 1]], core[o_[k_ + 1:]]
        core = a_ if len(a_) >= len(b_) else b_
    g = core.mean(0); g = g - (g @ ax - sg) * ax              # centre of the haft at the grip height
    Z = up; X = xs; Y = np.cross(Z, X)
    Rm = np.array([X, Y, Z])                                 # rows: sheet -> hold frame
    q = (p - g) @ Rm.T
    if it.get("head"):                                        # bardiche: head to `head` m, haft drawn out
        zz = q[:, 2]; top = zz.max(); bot = zz.min()
        # the head: from the top down to where the cross-section is no wider than the haft
        bins = np.linspace(bot, top, 80); wid = []
        for z0, z1 in zip(bins[:-1], bins[1:]):
            m = (zz >= z0) & (zz < z1); wid.append(np.ptp(q[m, 0]) if m.sum() > 3 else 0)
        wid = np.array(wid); haft = np.median(wid[:30])
        hb = next(bins[i] for i in range(len(wid)) if wid[i] > 2.5 * haft)
        s = it["head"] / (top - hb); q = q * s; hb *= s; top *= s; bot *= s
        need = it["length"] - (top - bot); k = (hb - bot + need) / (hb - bot)
        below = q[:, 2] < hb
        q[below, 2] = hb - (hb - q[below, 2]) * k
        # the grip stays at `grip` of the new length from the bottom
        nb = q[:, 2].min(); gz = nb + it["grip"] * (q[:, 2].max() - nb); q[:, 2] -= gz
        info = {"head_m": round(top - hb, 3), "haft_stretch": round(k, 2)}
    else:
        s = it["length"] / ext; q = q * s; info = {}
        if it.get("thin"):                                    # spear (owner 2026-12-12): thinner across the haft
            q[:, :2] *= it["thin"]; info["thin"] = it["thin"]
    for v, c in zip(o.data.vertices, q): v.co = c
    o.data.update(); o.matrix_world = Matrix.Identity(4)
    if it.get("back"):
        info["back"] = add_back(o, it["back"])
    out[name] = {"scale": round(float(s), 4), "length": round(float(np.ptp(q[:, 2])), 3),
                 "size": [round(float(x), 3) for x in np.ptp(q, 0)], **info}
    print("SIZED", name, out[name])
C.save_json(f"{ROOT}/working/items_sized.json", out)
bpy.ops.wm.save_as_mainfile(filepath=f"{ROOT}/working/items_sized.blend", compress=True)
# line-up: items stood up side by side, grip at 1.0 m, beside a 1.9 m bar
objs = []
x = 0.0
for name in R:
    if name not in bpy.data.objects:
        continue
    o = bpy.data.objects[name]; o.location = (x, 0, 1.0); o.rotation_euler = (0, 0, 0)
    x += max(0.25, out[name]["size"][0] + 0.12); objs.append(o)
bpy.ops.mesh.primitive_cube_add(size=1, location=(-0.3, 0, 0.95)); bar = bpy.context.object; bar.scale = (0.05, 0.05, 1.9)
C.setup_preview(res=(2000, 900), color="TEXTURE")
C.shoot(f"{ROOT}/working/preview/sized_items.png", Vector(((x - 0.3) / 2 - 0.15, 0, 1.1)), C.VIEWS["front"], x + 0.4)
print("SIZE ITEMS OK")
