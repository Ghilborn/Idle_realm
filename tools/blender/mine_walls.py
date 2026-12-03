"""Sheet renderer for the cave/mine walls and floor (look C; docs/plans/mine_redesign.md).

    set KIT_ART_SCALE=2.0
    blender -b --python tools/blender/mine_walls.py -- pieces <work dir> [--only=k1,k2] [--samples=32]
    blender -b --python tools/blender/mine_walls.py -- assemble <work dir>      (-> assets/rendered/mine/mine_walls.png + .json)
    blender -b --python tools/blender/mine_walls.py -- floor <out.png> [--samples=48]   (3x3 torus of cave dirt)

Wall pieces: one per (key, corner.x mod 2, corner.y mod 2). A key is the states (0 floor, 1 low rim, 2 tall wall) of the 4
cells round a corner, base 3: a + 3b + 9c + 27d for the cells (x,y) (x+1,y) (x,y+1) (x+1,y+1) (MineWalls.key_at).
The piece's surface is a height field from the bilinear blend of the 4 cell states, so the profile on each edge of the piece
depends only on the 2 cells there (neighbours match), and every noise is periodic in x and y with period 2 (torus noise), so the
variant is just (corner mod 2). Context (the neighbours, extended from the piece's own cells) is in the scene only as an
invisible shadow caster; the sprite keeps everything of the piece's own surface. Rock only: floor pixels stay clear, except a
soft contact shadow along the wall feet. Voxels (height steps) 1/168 u; day-lit, Cycles, OIDN.
"""
import json
import math
import os
import sys
import time

import bpy
import numpy as np

sys.path.append(os.path.dirname(__file__))
import common as C  # noqa: E402
import mine_kit as K  # noqa: E402

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
args = sys.argv[sys.argv.index("--") + 1:]
CMD = args[0]
OUT_DIR = os.path.join(ROOT, "assets", "rendered", "mine")
STEP = 1.0 / 84.0
SS = 2
FW, FH = 136, 410          # frame (art px at scale 2.0, 4 px clear border each side); tall walls reach 3.4 u (round 2, 2026-12-03)
ANCHOR = (68, 370)         # the corner point inside the frame
SD_K = 2.0                 # steepness of the bilinear field: the face reaches full height within ~0.2 u of the contour
SD_SHIFT = 0.2            # the rock grows a little over the floor, so the wall foot always stands on floor
WARP = 1.2                 # torus-noise displacement of the contour (sd units)
SIDE = 1.5                 # the scene holds 3 x 3 units round the corner
CFG = json.load(open(os.path.join(ROOT, "data", "mine_walls.json"), encoding="utf-8"))


def opt(name, default):
    for a in args:
        if a.startswith(f"--{name}="):
            return type(default)(a.split("=", 1)[1])
    return default


def _seed_of(*vals):
    h = 17
    for v in vals:
        h = (h * 1000003 + int(v)) % 2147483647
    return h



# --- colour baked per vertex from torus noise (so neighbouring pieces and floor tiles match exactly) -------------

def _ramp(stops, f):
    xs = [p for p, _ in stops]
    cols = [C.hex_rgb(c) for _, c in stops]
    return np.stack([np.interp(f, xs, [c[k] for c in cols]) for k in range(3)], -1).astype(np.float32)


def _n01(U, V, scale, octaves, seed):
    return np.clip(K.fbm(U, V, scale, octaves, seed) * 0.5 + 0.5, 0, 1)


def rock_rgb(U, V, z):
    big, mid, fine, cool = _n01(U, V, 0.77, 4, 3), _n01(U, V, 0.14, 4, 4), _n01(U, V, 0.03, 2, 5), _n01(U, V, 1.25, 2, 6)
    st = np.sin(z * 23.0 + big * 14.0) * 0.5 + 0.5
    fac = np.clip(big * 0.40 + st * 0.12 + mid * 0.18 + fine * 0.16 + 0.04, 0, 1)
    fac = np.clip((fac - 0.45) * 1.4 + 0.45, 0, 1)
    warm = _ramp([(0.0, "#3a2b1f"), (0.30, "#634a36"), (0.6, "#8b6c4f"), (0.85, "#a98a67"), (1.0, "#c1a07c")], fac)
    grey = _ramp([(0.0, "#3b342e"), (0.35, "#655a50"), (0.7, "#8d8073"), (1.0, "#a99c8c")], fac)
    t = np.clip((cool - 0.2) * 2.0, 0, 1)[..., None]
    col = warm * (1 - t) + grey * t
    vn = np.abs(K.fbm(U, V, 0.45, 3, 8))
    gate = K.smoothstep(0.15, 0.35, K.fbm(U, V, 1.1, 2, 9))
    vm = (K.smoothstep(0.03, 0.012, vn) * gate * 0.8)[..., None]
    return col * (1 - vm) + np.array(C.hex_rgb("#a4623a"), np.float32) * vm


def dirt_rgb(U, V):
    mid, fine = _n01(U, V, 0.14, 4, 4), _n01(U, V, 0.03, 2, 5)
    return _ramp([(0.0, "#2d2016"), (0.45, "#4d3624"), (0.8, "#6e4f33"), (1.0, "#86613d")], np.clip(fine * 0.35 + mid * 0.65, 0, 1))


def baked_material(name):
    """Principled shader whose colour comes from the point attributes colr, colg, colb."""
    mat, nt, bsdf = C._nodes(name)
    comb = nt.nodes.new("ShaderNodeCombineColor")
    for ch, an in zip(("Red", "Green", "Blue"), ("colr", "colg", "colb")):
        at = nt.nodes.new("ShaderNodeAttribute")
        at.attribute_name = an
        nt.links.new(at.outputs["Fac"], comb.inputs[ch])
    nt.links.new(comb.outputs["Color"], bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = 0.92
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = 0.02
    return mat


def with_colour(attrs, rgb):
    attrs = dict(attrs)
    attrs["colr"], attrs["colg"], attrs["colb"] = rgb[..., 0].astype(np.float32), rgb[..., 1].astype(np.float32), rgb[..., 2].astype(np.float32)
    return attrs


# --- geometry ----------------------------------------------------------------------------------

def union_sdf(rock, X, Y):
    """Signed distance (negative inside the rock) to the union of the rock cells' unit squares, on a 4 x 4 cell grid with
    centres at -1.5 .. 1.5. Capped by the caller at 0.5: from the piece's own edges the nearest interface of cells the
    neighbour does not share is at least that far, so neighbouring pieces get the same values on their common edge."""
    d = np.full(X.shape, 9.0, np.float32)
    for i in range(4):
        for j in range(4):
            if i < 3 and rock[i, j] != rock[i + 1, j]:     # vertical interface x = i - 1, y over cell row j
                xs, ya, yb = i - 1.0, j - 2.0, j - 1.0
                d = np.minimum(d, np.hypot(X - xs, np.maximum(np.maximum(ya - Y, Y - yb), 0)))
            if j < 3 and rock[i, j] != rock[i, j + 1]:     # horizontal interface y = j - 1
                ys, xa, xb = j - 1.0, i - 2.0, i - 1.0
                d = np.minimum(d, np.hypot(Y - ys, np.maximum(np.maximum(xa - X, X - xb), 0)))
    ci = np.clip(np.floor(X + 2.0).astype(int), 0, 3)
    cj = np.clip(np.floor(Y + 2.0).astype(int), 0, 3)
    return np.where(rock[ci, cj], -d, d)


def piece_fields(key, vx, vy):
    """Height field and attributes of a piece on [-1.5, 1.5]^2 (corner at the origin, x/y = cell axes)."""
    k = key
    st = []
    for _ in range(4):
        st.append(k % 3)
        k //= 3
    S = np.zeros((2, 2), int)
    S[0, 0], S[1, 0], S[0, 1], S[1, 1] = st
    S4 = np.pad(S, 1, mode="edge")  # [ix][iy], cell centres at -1.5 .. 1.5
    rock = (S4 != 0).astype(np.float32)
    tall = (S4 == 2).astype(np.float32)
    n = int(round(2 * SIDE / STEP)) + 1
    ax = (-SIDE + np.arange(n, dtype=np.float32) * STEP)
    X = ax[:, None] * np.ones((1, n), np.float32)
    Y = ax[None, :] * np.ones((n, 1), np.float32)
    gx = np.clip(X + 1.5, 0, 2.9999)
    gy = np.clip(Y + 1.5, 0, 2.9999)
    ix, iy = gx.astype(int), gy.astype(int)
    fx, fy = gx - ix, gy - iy

    def bil(A):
        return A[ix, iy] * (1 - fx) * (1 - fy) + A[ix + 1, iy] * fx * (1 - fy) + A[ix, iy + 1] * (1 - fx) * fy + A[ix + 1, iy + 1] * fx * fy
    b = bil(1.0 - 2.0 * rock)
    rw, tw = bil(rock), bil(rock * tall)
    wb = np.where(rw > 1e-3, tw / np.maximum(rw, 1e-3), 0.5).astype(np.float32)
    U, V = X + (vx + 0.5), Y + (vy + 0.5)   # world position: the noise repeats every 2
    sd = (SD_K * b - SD_SHIFT).astype(np.float32)   # iso-line b = SD_SHIFT / SD_K of the bilinear corner values: crossings on the edge midpoints, set by the 2 cells of an edge
    res = K.cave_height(U, V, sd, wb, 1.5, H_front=0.42, seed=3, rim_back=3.0, rim_front=3.0, along=True, warp=WARP)
    z = K.quantise(res["z"])
    e, w, sdn = res["e"], res["w"], res["sdn"]
    top = K.smoothstep(0.78 * w, 0.98 * w, e)
    foot = ((1 - K.smoothstep(0.0, 0.18, z)) * 0.5 * (z > 0.002)).astype(np.float32)
    rgb = rock_rgb(U, V, z)
    rgb = rgb * 1.18 * (1 - 0.55 * foot)[..., None]
    zp = np.pad(z, 1, mode="edge")
    conc = (zp[2:, 1:-1] + zp[:-2, 1:-1] + zp[1:-1, 2:] + zp[1:-1, :-2]) / 4 - z   # > 0 in crevices, < 0 on ridges
    fade = K.smoothstep(0.0, 0.07, np.maximum(0.5 - np.maximum(np.abs(X), np.abs(Y)), 0.0))   # 0 on the footprint's edge: both pieces agree there
    rgb = rgb * (1 - np.clip(conc * 90, 0, 0.6) * fade + np.clip(-conc * 45, 0, 0.3) * fade)[..., None]
    rgb = rgb * (1 - top)[..., None] + np.array([0.004, 0.003, 0.002], np.float32) * top[..., None]
    rgb = rgb * (1 - 0.8 * res["rim"] * K.smoothstep(0.7, 0.95, z / np.maximum(res["H"], 0.3)))[..., None]
    attrs = with_colour({}, rgb)
    return dict(X=X, Y=Y, U=U, V=V, z=z, sdn=sdn, e=e, w=w, wb=wb, H=res["H"], attrs=attrs, n=n)


def piece_mesh(name, f, region, exclude_region=False):
    """Quad mesh of the height field where it is above the floor. region = (i0, i1) index range (both axes)."""
    z = f["z"]
    i0, i1 = region
    zz = z[i0:i1 + 1, i0:i1 + 1]
    nu = zz.shape[0]
    X, Y = f["X"][i0:i1 + 1, i0:i1 + 1], f["Y"][i0:i1 + 1, i0:i1 + 1]
    verts = np.stack([X, Y, zz], -1).reshape(-1, 3).astype(np.float32)
    idx = np.arange(nu * nu).reshape(nu, nu)
    q = np.stack([idx[:-1, :-1], idx[1:, :-1], idx[1:, 1:], idx[:-1, 1:]], -1)
    zm = np.maximum.reduce([zz[:-1, :-1], zz[1:, :-1], zz[1:, 1:], zz[:-1, 1:]])
    keep = zm > 0.002
    faces = q[keep].astype(np.int32)
    if len(faces) == 0:
        return None
    attrs = {k: v[i0:i1 + 1, i0:i1 + 1].reshape(-1) for k, v in f["attrs"].items()}
    return K.mesh_from_arrays(name, verts, faces, True, attrs)


def context_mesh(f):
    """Everything outside the piece's own footprint (|x|,|y| <= 0.5): a shadow and bounce caster only."""
    z, n = f["z"], f["n"]
    X, Y = f["X"], f["Y"]
    verts = np.stack([X, Y, z], -1).reshape(-1, 3).astype(np.float32)
    idx = np.arange(n * n).reshape(n, n)
    q = np.stack([idx[:-1, :-1], idx[1:, :-1], idx[1:, 1:], idx[:-1, 1:]], -1)
    cx = (X[:-1, :-1] + X[1:, 1:]) / 2
    cy = (Y[:-1, :-1] + Y[1:, 1:]) / 2
    zm = np.maximum.reduce([z[:-1, :-1], z[1:, :-1], z[1:, 1:], z[:-1, 1:]])
    keep = (zm > 0.002) & ~((np.abs(cx) < 0.5) & (np.abs(cy) < 0.5))
    faces = q[keep].astype(np.int32)
    if len(faces) == 0:
        return None
    ob = K.mesh_from_arrays("context", verts, faces, True, {k: v.reshape(-1) for k, v in f["attrs"].items()})
    ob.visible_camera = False
    return ob


def contact_plane(f, region):
    """Flat plane over the footprint, clear except a soft contact shadow along the wall feet."""
    i0, i1 = region
    n = i1 - i0 + 1
    sdn = f["sdn"][i0:i1 + 1, i0:i1 + 1]
    contact = (1 - K.smoothstep(0.0, 0.5, sdn)) * K.smoothstep(-0.01, 0.04, sdn) * 0.62
    X, Y = f["X"][i0:i1 + 1, i0:i1 + 1], f["Y"][i0:i1 + 1, i0:i1 + 1]
    verts = np.stack([X, Y, np.full_like(X, 0.001)], -1).reshape(-1, 3).astype(np.float32)
    idx = np.arange(n * n).reshape(n, n)
    faces = np.stack([idx[:-1, :-1], idx[1:, :-1], idx[1:, 1:], idx[:-1, 1:]], -1).reshape(-1, 4).astype(np.int32)
    ob = K.mesh_from_arrays("contact", verts, faces, False, {"contact": contact.reshape(-1).astype(np.float32)})
    mat = bpy.data.materials.new("contact")
    mat.use_nodes = True
    nt = mat.node_tree
    for nd in list(nt.nodes):
        nt.nodes.remove(nd)
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    mix = nt.nodes.new("ShaderNodeMixShader")
    tr = nt.nodes.new("ShaderNodeBsdfTransparent")
    bk = nt.nodes.new("ShaderNodeBsdfDiffuse")
    bk.inputs["Color"].default_value = (0.0, 0.0, 0.0, 1.0)
    at = nt.nodes.new("ShaderNodeAttribute")
    at.attribute_name = "contact"
    nt.links.new(at.outputs["Fac"], mix.inputs["Fac"])
    nt.links.new(tr.outputs["BSDF"], mix.inputs[1])
    nt.links.new(bk.outputs["BSDF"], mix.inputs[2])
    nt.links.new(mix.outputs["Shader"], out.inputs["Surface"])
    C.assign(ob, mat)
    ob.visible_shadow = False
    return ob


def features(f, key, vx, vy, rock_m):
    """Stalactite fringe under the top edge and talus (rubble) at the wall foot, inside the piece's footprint."""
    rs = np.random.RandomState(_seed_of(key, vx, vy, 5))
    i0, i1 = int((SIDE - 0.5) / STEP), int((SIDE + 0.5) / STEP)
    sdn, e, w, wb, z, H = (f[k][i0:i1 + 1, i0:i1 + 1] for k in ("sdn", "e", "w", "wb", "z", "H"))
    gu, gv = np.gradient(f["sdn"], STEP, axis=(0, 1))
    gn = np.maximum(np.hypot(gu, gv), 1e-4)
    gu, gv = (gu / gn)[i0:i1 + 1, i0:i1 + 1], (gv / gn)[i0:i1 + 1, i0:i1 + 1]
    out = []
    # stalactites: along the lip of the tall wall
    lip = (np.abs(e - w) < 0.011) & (wb > 0.3) & (z > 0.6)
    ci, cj = np.nonzero(lip)
    taken = []
    parts = []
    for k in rs.permutation(len(ci)):
        i, j = ci[k], cj[k]
        pu, pv = -0.5 + i * STEP, -0.5 + j * STEP
        if any((pu - a) ** 2 + (pv - b) ** 2 < 0.11 ** 2 for a, b in taken):
            continue
        taken.append((pu, pv))
        zt = float(z[i, j])
        ln = (0.16 + rs.rand() ** 1.6 * 0.5) * (0.6 + H[i, j] / 3.0)
        dlt = min(float(w[i, j]) * (1 - (min(ln / max(H[i, j], 0.5), 1.0)) ** (1 / 2.4)) + 0.04, 0.45)
        parts.append(K.stalactite_parts((pu - gu[i, j] * 0.02, pv - gv[i, j] * 0.02, zt - 0.02), ln, 0.03 + rs.rand() * 0.045,
                                        int(rs.randint(1000)), lean=(gu[i, j] * dlt, gv[i, j] * dlt)))
        if len(taken) >= 14:
            break
    if parts:
        out.append(K._merge("stalactites", parts, rock_m))
    # talus on the floor along the wall foot
    foot = (sdn > 0.03) & (sdn < 0.42)
    fi, fj = np.nonzero(foot)
    pts, sizes = [], []
    for k in rs.permutation(len(fi))[:60]:
        i, j = fi[k], fj[k]
        s_ = float(sdn[i, j])
        if rs.rand() > 0.55 * (1 - s_ / 0.45):
            continue
        pts.append((-0.5 + i * STEP, -0.5 + j * STEP, -0.02))
        sizes.append(0.02 + rs.rand() ** 2.4 * 0.085 * (1 - s_ / 0.5))
        if len(pts) >= 9:
            break
    if pts:
        out.append(K.rubble("talus", pts, sizes, _seed_of(key, vx, vy, 9), rock_m, 2, True))
    return out


# --- rendering --------------------------------------------------------------------------------

def setup_scene(samples, w=FW, h=FH, base=FH - ANCHOR[1]):
    C.reset()
    scene = bpy.context.scene
    scene.cycles.samples = samples
    scene.cycles.use_denoising = True
    scene.cycles.denoiser = "OPENIMAGEDENOISE"
    cam = C.camera(w, h, base_from_bottom=base, ss=SS)
    C.lights(strength=3.6)
    return scene, cam


def bounce_plane():
    bpy.ops.mesh.primitive_plane_add(size=9.0, location=(0, 0, -0.004))
    pl = bpy.context.active_object
    pl.visible_camera = False
    C.assign(pl, C.flat_material("bounce", "#6b4c30", 0.95))
    return pl


def mirror_y():
    """The game's y axis points screen down-left, Blender's (with this camera) up-right: every object is built in game
    coordinates (x, y, z) and mirrored here, so a piece shows its cells where the game puts them."""
    for ob in bpy.context.scene.objects:
        if ob.type == "MESH":
            ob.scale = (1.0, -1.0, 1.0)


def render_to(path):
    scene = bpy.context.scene
    scene.render.filepath = path
    bpy.ops.render.render(write_still=True)
    px = C.load_rgba(path)
    return C.downsample(px, SS)


def render_piece(key, vx, vy, samples, work):
    K.PERIOD = 2.0
    f = piece_fields(key, vx, vy)
    setup_scene(samples)
    bounce_plane()
    rock_m = K.cave_material("cave_loose", 9, veins=False)
    cave = baked_material("cave_baked")
    i0, i1 = int((SIDE - 0.5) / STEP), int((SIDE + 0.5) / STEP)
    ob = piece_mesh("piece", f, (i0 - 3, i1 + 3))   # a hair (0.036 u) past the footprint: the antialiased cut edges of neighbours overlap, no seam lines
    if ob is not None:
        C.assign(ob, cave)
    ctx = context_mesh(f)
    if ctx is not None:
        C.assign(ctx, cave)
    contact_plane(f, (i0, i1))
    features(f, key, vx, vy, rock_m)
    mirror_y()
    img = render_to(os.path.join(work, "raw.png"))
    return img


def pieces_cmd():
    work = args[1]
    os.makedirs(work, exist_ok=True)
    samples = opt("samples", 32)
    only = opt("only", "")
    keys = [int(k) for k in only.split(",") if k] or [int(k) for k in CFG["keys"]]
    assert abs(C.ART_SCALE - 2.0) < 1e-6, "set KIT_ART_SCALE=2.0"
    t0 = time.time()
    n = 0
    for key in keys:
        for vy in range(2):
            for vx in range(2):
                path = os.path.join(work, f"k{key}_{vx}_{vy}.png")
                if os.path.exists(path) and not opt("redo", 0):
                    continue
                img = render_piece(key, vx, vy, samples, work)
                C.save_rgba(img, path)
                n += 1
                print(f"piece k{key}_{vx}_{vy} {time.time() - t0:.0f}s", flush=True)
    print("pieces rendered", n, "in %.0fs" % (time.time() - t0))


def assemble_cmd():
    work = args[1]
    keys = [int(k) for k in CFG["keys"]]
    names = []
    for key in keys:
        for vy in range(2):
            for vx in range(2):
                names.append((f"k{key}_{vx}_{vy}", os.path.join(work, f"k{key}_{vx}_{vy}.png")))
    names = [(n, p) for n, p in names if os.path.exists(p)]
    cols = 4096 // FW
    rows = (len(names) + cols - 1) // cols
    sheet = np.zeros((rows * FH, cols * FW, 4), np.float32)
    pieces = {}
    for i, (n, p) in enumerate(names):
        r, c = divmod(i, cols)
        sheet[r * FH:(r + 1) * FH, c * FW:(c + 1) * FW] = C.load_rgba(p)
        pieces[n] = [c * FW, r * FH]
    os.makedirs(OUT_DIR, exist_ok=True)
    C.save_rgba(sheet, os.path.join(OUT_DIR, "mine_walls.png"))
    json.dump({"scale": 2.0, "frame": [FW, FH], "anchor": list(ANCHOR), "pieces": pieces},
              open(os.path.join(OUT_DIR, "mine_walls.json"), "w"), indent=0)
    print("sheet", sheet.shape[1], "x", sheet.shape[0], "pieces", len(pieces))


# --- the floor: cave dirt with pebbles on a 3 x 3 torus --------------------------------------------

def floor_tile(i, j, samples):
    """Tile (i, j) of the 3 x 3 torus: a 128 x 128 art-px frame, the diamond in its lower 64 rows."""
    P = 3
    K.PERIOD = float(P)
    setup_scene(samples, 128, 128, 32)
    n = int(round(5.0 / STEP)) + 1
    ax = -2.5 + np.arange(n, dtype=np.float32) * STEP
    X = ax[:, None] * np.ones((1, n), np.float32)
    Y = ax[None, :] * np.ones((n, 1), np.float32)
    U, V = X + i, Y + j
    z = 0.016 * K.fbm(U, V, 0.20, 3, 41) + 0.022 * K.fbm(U, V, 0.75, 3, 42) + 0.02 * np.maximum(K.fbm(U, V, 0.12, 2, 43) - 0.15, 0)
    z = K.quantise(z).astype(np.float32)
    one = np.ones_like(z)
    zero = np.zeros_like(z)
    ob = K.grid_mesh("floor", z, -2.5, -2.5, STEP, with_colour({}, dirt_rgb(U, V)))
    C.assign(ob, baked_material("dirt_baked"))
    rock_m = K.cave_material("cave_loose", 9, veins=False)
    rs = np.random.RandomState(77)
    base = []
    for _ in range(int(P * P * 15)):
        base.append((rs.uniform(0, P), rs.uniform(0, P), 0.02 + rs.rand() ** 2.4 * 0.085))
    pts, sizes = [], []
    for (u, v, sz) in base:   # every tile gets the same pebbles in the same order (same jitter), only shifted
        for ox in (-P, 0, P):
            for oy in (-P, 0, P):
                pts.append((u + ox - i, v + oy - j, -0.012))
                sizes.append(sz)
    K.rubble("pebbles", pts, sizes, 6, rock_m, 1, True)
    mirror_y()
    img = render_to(os.path.join(os.environ.get("TEMP", "."), "mine_floor_raw.png"))
    yy, xx = np.mgrid[0:128, 0:128].astype(np.float32)
    d = np.abs(xx + 0.5 - 64) / 64.0 + np.abs(yy + 0.5 - 96) / 32.0
    img[..., 3] = np.where(d <= 1.0 + 1.6 / 32.0, 1.0, 0.0)
    return img


def floor_cmd():
    out = args[1]
    samples = opt("samples", 48)
    assert abs(C.ART_SCALE - 2.0) < 1e-6, "set KIT_ART_SCALE=2.0"
    sheet = np.zeros((384, 512, 4), np.float32)
    for j in range(3):
        for i in range(3):
            sheet[j * 128:(j + 1) * 128, i * 128:(i + 1) * 128] = floor_tile(i, j, samples)
            print("floor tile", i, j, flush=True)
    yy, xx = np.mgrid[0:128, 0:128].astype(np.float32)
    d = np.abs(xx + 0.5 - 64) / 64.0 + np.abs(yy + 0.5 - 96) / 32.0
    blk = np.zeros((128, 128, 4), np.float32)
    blk[..., :3] = 0.0
    blk[..., 3] = 0.0
    sheet[0:128, 384:512] = blk   # the 'nothing' tile for rock cells under the walls: fully clear, so the void behind shows (no black stair outline)
    C.save_rgba(sheet, out)
    print("saved", out)


# --- ore and crystal overlays for wall faces ---------------------------------------------------------------------

ORES = {"copper_ore": "#a5622f", "iron_ore": "#8a4b34", "silver_ore": "#c8ccd2", "gold_ore": "#e0b03a", "mithril_ore": "#6fb4d8"}
OFW, OFH, OANCH = 96, 112, (48, 88)


def overlay_frame(kind, variant, samples):
    """One overlay sprite: chunks (or crystals) standing out of a wall face towards the camera. Screen-aligned: u = (1,-1)/sqrt2, out = (1,1)/sqrt2."""
    K.PERIOD = None
    setup_scene(samples, OFW, OFH, OFH - OANCH[1])
    rs = np.random.RandomState(_seed_of(variant, len(kind), ord(kind[0]), 3))
    s2 = math.sqrt(2.0)

    def at(u, out, z):
        return ((u + out) / s2, (u - out) / s2, z)   # screen right u, towards the camera `out`, up z (this camera: right = x + y, down = x - y)
    if kind.startswith("crystal"):
        mat = bpy.data.materials.new("crystal")
        mat.use_nodes = True
        bs = mat.node_tree.nodes["Principled BSDF"]
        bs.inputs["Base Color"].default_value = (*C.hex_rgb("#a6e6da"), 1)
        bs.inputs["Roughness"].default_value = 0.18
        bs.inputs["Emission Color"].default_value = (*C.hex_rgb("#6fd6c0"), 1)
        bs.inputs["Emission Strength"].default_value = 0.35
        K.rubble("socket", [at(0, -0.02, 0.0)], [0.2], 4 + variant, K.cave_material("sock", 9, veins=False), 2, False)
        for c in range(1 + variant % 2):
            u0 = (c - 0.5 * (variant % 2)) * 0.22
            ob = K.crystal_prisms("cr%d" % c, at(u0, 0.12, 0.02), 31 + variant * 7 + c, 3 + (variant + c) % 3, 0.30, mat)
            # lean the cluster out of the wall (towards the camera)
            ob.rotation_mode = "AXIS_ANGLE"
            ob.rotation_axis_angle = (-0.75, 1 / s2, -1 / s2, 0.0)
    else:
        ore = kind[4:]
        mat = C.flat_material("ore_" + ore, ORES[ore], 0.45)
        sock = K.rubble("socket", [at(0, -0.06, 0.16)], [0.16], 4 + variant, K.cave_material("sock", 9, veins=False), 2, False)
        sock.scale = (1.0, 1.0, 1.0)
        pts, sizes = [], []
        for k in range(9 + variant * 2):
            u = rs.normal(0, 0.14)
            z = 0.16 + rs.normal(0, 0.10)
            pts.append(at(u, 0.14 + rs.rand() * 0.10, z))
            sizes.append(0.06 + rs.rand() * 0.06)
        K.rubble("chunks", pts, sizes, 70 + variant, mat, 1, False)
    return render_to(os.path.join(os.environ.get("TEMP", "."), "mine_ov_raw.png"))


def overlays_cmd():
    out = os.path.join(OUT_DIR, "mine_ore")
    samples = opt("samples", 40)
    names = []
    frames = []
    for ore in ORES:
        for v in range(3):
            names.append("ore_%s_%d" % (ore[:-4], v))
            frames.append(overlay_frame("ore_" + ore, v, samples))
    for v in range(4):
        names.append("crystal_%d" % v)
        frames.append(overlay_frame("crystal", v, samples))
    cols = 6
    rows = (len(frames) + cols - 1) // cols
    sheet = np.zeros((rows * OFH, cols * OFW, 4), np.float32)
    pieces = {}
    for i, (n, im) in enumerate(zip(names, frames)):
        r, c = divmod(i, cols)
        sheet[r * OFH:(r + 1) * OFH, c * OFW:(c + 1) * OFW] = im
        pieces[n] = [c * OFW, r * OFH]
    C.save_rgba(sheet, out + ".png")
    json.dump({"scale": 2.0, "frame": [OFW, OFH], "anchor": list(OANCH), "pieces": pieces}, open(out + ".json", "w"), indent=0)
    print("saved overlays", sheet.shape)


# --- voxel rock (owner's pick: cubes of 1/32 u, the approved "b2" face: deep jagged columnar relief, ragged top fading to black in whole cubes) -------------

VC = 1.0 / 32.0
NCUBE = 64    # cubes in 2 u: the cube hash and every noise repeat after this (torus period 2)


def hash01(a):
    return (np.sin(np.asarray(a, np.float64) * 12.9898 + 78.233) * 43758.5453) % 1.0


def pvor(U, V, cell, seed, period=2.0):
    """Distance to the border of Voronoi cells on a torus: d2 - d1 (0 on a crack)."""
    rs = np.random.RandomState(seed)
    m = int(round(period / cell))
    d1 = np.full(U.shape, 9.0, np.float32)
    d2 = np.full(U.shape, 9.0, np.float32)
    for i in range(m):
        for j in range(m):
            px, py = (i + rs.rand()) * cell, (j + rs.rand()) * cell
            dx = np.abs(((U - px) + period / 2) % period - period / 2)
            dy = np.abs(((V - py) + period / 2) % period - period / 2)
            d = np.hypot(dx, dy)
            m1 = d < d1
            d2 = np.where(m1, d1, np.minimum(d2, d))
            d1 = np.where(m1, d, d1)
    return d2 - d1


def pvor_id(U, V, cell, seed, period=2.0):
    """pvor, and a per-cell random number in [0, 1) of the nearest cell."""
    rs = np.random.RandomState(seed)
    m = int(round(period / cell))
    d1 = np.full(U.shape, 9.0, np.float32)
    d2 = np.full(U.shape, 9.0, np.float32)
    cid = np.zeros(U.shape, np.float32)
    for i in range(m):
        for j in range(m):
            px, py, rv = (i + rs.rand()) * cell, (j + rs.rand()) * cell, rs.rand()
            dx = np.abs(((U - px) + period / 2) % period - period / 2)
            dy = np.abs(((V - py) + period / 2) % period - period / 2)
            d = np.hypot(dx, dy)
            m1 = d < d1
            cid = np.where(m1, rv, cid)
            d2 = np.where(m1, d1, np.minimum(d2, d))
            d1 = np.where(m1, d, d1)
    return d2 - d1, cid


def emit_cubes(occ, lo, v, colour, sel, name, camera=True):
    """Quads for the exposed faces of the cubes in sel (a sub-set of occ), flat colours (colour: (N,3) in np.nonzero(sel & occ) order). Axes: x, y(+), z."""
    ix, iy, iz = np.nonzero(sel & occ)
    if len(ix) == 0:
        return None
    x_lo, y_lo, z_lo = lo[0] + ix * v, lo[1] + iy * v, lo[2] + iz * v
    pad = np.pad(occ, 1)
    x1, y1, z1 = x_lo + v, y_lo + v, z_lo + v
    verts, cols = [], []

    def quad(mask, corners):
        if mask.any():
            verts.append(np.stack([np.stack([c[0][mask], c[1][mask], c[2][mask]], -1) for c in corners], 1))
            cols.append(np.repeat(colour[mask][:, None, :], 4, 1))
    quad(~pad[ix + 2, iy + 1, iz + 1], [(x1, y_lo, z_lo), (x1, y1, z_lo), (x1, y1, z1), (x1, y_lo, z1)])
    quad(~pad[ix, iy + 1, iz + 1], [(x_lo, y_lo, z_lo), (x_lo, y_lo, z1), (x_lo, y1, z1), (x_lo, y1, z_lo)])
    quad(~pad[ix + 1, iy + 2, iz + 1], [(x_lo, y1, z_lo), (x_lo, y1, z1), (x1, y1, z1), (x1, y1, z_lo)])
    quad(~pad[ix + 1, iy, iz + 1], [(x_lo, y_lo, z_lo), (x1, y_lo, z_lo), (x1, y_lo, z1), (x_lo, y_lo, z1)])
    quad(~pad[ix + 1, iy + 1, iz + 2], [(x_lo, y_lo, z1), (x1, y_lo, z1), (x1, y1, z1), (x_lo, y1, z1)])
    if not verts:
        return None
    Vv = np.concatenate(verts).reshape(-1, 3).astype(np.float32)
    Cc = np.concatenate(cols).reshape(-1, 3).astype(np.float32)
    nq = len(Vv) // 4
    ob = K.mesh_from_arrays(name, Vv, np.arange(nq * 4, dtype=np.int32).reshape(nq, 4), False,
                            {"colr": Cc[:, 0], "colg": Cc[:, 1], "colb": Cc[:, 2]})
    C.assign(ob, baked_material(name + "_m"))
    if not camera:
        ob.visible_camera = False
    return ob


def _n01(U, V, scale, octaves, seed):
    return np.clip(K.fbm(U, V, scale, octaves, seed) * 0.5 + 0.5, 0, 1)


def palette(U, V, z, tint):
    """Grey-brown rock, all noise on the torus (colour varies within the rock's own hue)."""
    big, fine, mid = _n01(U, V, 0.9, 3, 11), _n01(U, V, 0.05, 2, 12), _n01(U, V, 0.3, 3, 13)
    fac = np.clip(0.50 + 0.22 * (big - 0.5) * 2 + 0.10 * (mid - 0.5) * 2 + 0.10 * (fine - 0.5) * 2 + tint * 1.1, 0, 1)
    return _ramp([(0.0, "#34302c"), (0.35, "#5f5750"), (0.7, "#8a7f74"), (1.0, "#b0a597")], fac)



# --- the approved face (mine_rock32.py wall_b2), with every noise periodic (period 2) in the along-wall coordinate S = U - V ------------------------------------

def _lat(seed):
    return np.random.RandomState(seed).rand(256, 256).astype(np.float32)


def pn2(s, z, fs, fz, seed):
    """Value noise in [0,1]: the lattice wraps in s every 2 u (n = round(2 fs) cells), free in z."""
    n = max(2, int(round(2.0 * fs)))
    t = _lat(seed)
    x, y = s * (n / 2.0), z * fz
    xi, yi = np.floor(x).astype(np.int64), np.floor(y).astype(np.int64)
    fx, fy = (x - xi).astype(np.float32), (y - yi).astype(np.float32)
    fx, fy = fx * fx * (3 - 2 * fx), fy * fy * (3 - 2 * fy)
    x0, x1, y0, y1 = xi % n, (xi + 1) % n, yi & 255, (yi + 1) & 255
    a = t[x0, y0] * (1 - fx) + t[x1, y0] * fx
    b = t[x0, y1] * (1 - fx) + t[x1, y1] * fx
    return a * (1 - fy) + b * fy


def fbm2(s, z, cs, cz, scale, octaves, seed, gain=0.5):
    """K.fbm(s * cs, z * cz, scale, octaves, seed) (in [-1, 1]), periodic in s."""
    tot, amp, norm, f = 0.0, 1.0, 0.0, 1.0 / scale
    for i in range(octaves):
        tot = tot + amp * (pn2(s, z, cs * f, cz * f, seed + i * 31) * 2 - 1)
        norm += amp
        amp *= gain
        f *= 2.03
    return (tot / norm).astype(np.float32)


def n01b(s, z, cs, cz, scale, octaves, seed):
    return np.clip(fbm2(s, z, cs, cz, scale, octaves, seed) * 0.5 + 0.5, 0, 1)


def vor2(s, z, sx, sz, ang_deg, stretch, seed):
    """mine_rock32.voronoi_edge on the torus in s: d2 - d1 of cells long along ang."""
    import math
    rs = np.random.RandomState(seed)
    a = math.radians(ang_deg)
    m = max(1, int(round(2.0 / sx)))
    sxe = 2.0 / m
    d1 = np.full(s.shape, 9.0, np.float32)
    d2 = np.full(s.shape, 9.0, np.float32)
    for i in range(m):
        for gz in np.arange(-sz, 2.4, sz):
            px, pz = (i + rs.rand()) * sxe, gz + rs.rand() * sz
            for sh in (-2.0, 0.0, 2.0):
                dx, dz = s - (px + sh), z - pz
                u = (dx * math.cos(a) + dz * math.sin(a)) / stretch
                w = -dx * math.sin(a) + dz * math.cos(a)
                d = np.sqrt(u * u + w * w)
                m1 = d < d1
                d2 = np.where(m1, d1, np.minimum(d2, d))
                d1 = np.where(m1, d, d1)
    return d2 - d1


def face_depth(S, Z):
    """The recession of the wall face (u), as mine_rock32.wall_b2: domain-warped columns, slanted cracks, soft strata; clipped to 0..0.38."""
    wx = S + 0.28 * fbm2(S, Z, 1, 1, 0.7, 3, 31)
    wz = Z + 0.22 * fbm2(S, Z, 1, 1, 0.9, 3, 32)
    base = 1.0 - np.clip(np.abs(fbm2(wx, wz, 3.2, 0.55, 1.0, 3, 43)) * 1.6, 0, 1)
    d = 0.26 * base + 0.10 * n01b(wx, wz, 2.0, 0.7, 0.5, 2, 44)
    d = d - 0.20 * np.clip(1 - vor2(wx, wz, 0.55, 1.1, 80.0, 2.4, 9) / 0.06, 0, 1)
    d = d - 0.10 * np.clip(1 - vor2(wx, wz, 0.8, 0.9, 35.0, 2.2, 10) / 0.045, 0, 1)
    d = d + 0.022 * np.sin(Z * 11.0 + 3.0 * n01b(S, Z, 1, 1, 0.8, 2, 45)) + 0.03 * Z
    return np.clip(d, 0.0, 0.38).astype(np.float32)


def _open_min(a, r):
    """Morphological opening of an integer height map (erode then dilate with a (2r+1)^2 window): thin spikes disappear, the silhouette stays solid."""
    h, w = a.shape
    p = np.pad(a, r, mode="edge")
    er = np.full(a.shape, 10 ** 6, a.dtype)
    for dy in range(-r, r + 1):
        for dx in range(-r, r + 1):
            er = np.minimum(er, p[r + dy:r + dy + h, r + dx:r + dx + w])
    p = np.pad(er, r, mode="edge")
    di = np.zeros(a.shape, a.dtype)
    for dy in range(-r, r + 1):
        for dx in range(-r, r + 1):
            di = np.maximum(di, p[r + dy:r + dy + h, r + dx:r + dx + w])
    return di


def vox_scene(key, vx, vy):
    """Cube occupancy and colours of the 3 x 3 u round a corner (96 x 96 x 64 cubes): the approved wall_b2 face on the iso-line contour."""
    K.PERIOD = 2.0
    k = key
    st = []
    for _ in range(4):
        st.append(k % 3)
        k //= 3
    S4s = np.zeros((2, 2), int)
    S4s[0, 0], S4s[1, 0], S4s[0, 1], S4s[1, 1] = st
    S4 = np.pad(S4s, 1, mode="edge")
    rock = (S4 != 0).astype(np.float32)
    tall = (S4 == 2).astype(np.float32)
    n = int(round(3.0 / VC))
    ax = (-1.5 + (np.arange(n) + 0.5) * VC).astype(np.float32)
    X = ax[:, None] * np.ones((1, n), np.float32)
    Y = ax[None, :] * np.ones((n, 1), np.float32)
    gx, gy = np.clip(X + 1.5, 0, 2.9999), np.clip(Y + 1.5, 0, 2.9999)
    ix_, iy_ = gx.astype(int), gy.astype(int)
    fx, fy = gx - ix_, gy - iy_

    def bil(A):
        return A[ix_, iy_] * (1 - fx) * (1 - fy) + A[ix_ + 1, iy_] * fx * (1 - fy) + A[ix_, iy_ + 1] * (1 - fx) * fy + A[ix_ + 1, iy_ + 1] * fx * fy
    b = bil(1.0 - 2.0 * rock)
    rw, tw = bil(rock), bil(rock * tall)
    wb = np.where(rw > 1e-3, tw / np.maximum(rw, 1e-3), 0.5).astype(np.float32)
    U, V = X + (vx + 0.5), Y + (vy + 0.5)
    Sc = (U - V).astype(np.float32)                                   # along-wall coordinate (period 2 in U and in V)
    s = (0.1 - b) * 0.5 + 0.15 * K.fbm(U, V, 1.4, 3, 71)            # depth into the rock (u): the iso-line of the corner values, a wandering foot line
    cu = np.floor(U / VC + 1e-3).astype(np.int64) % NCUBE
    cv = np.floor(V / VC + 1e-3).astype(np.int64) % NCUBE
    nz = int(round(3.4 / VC))
    zc = ((np.arange(nz) + 0.5) * VC).astype(np.float32)
    R3 = np.zeros((n, n, nz), np.float32)
    for kz in range(nz):
        z = float(zc[kz])
        R3[:, :, kz] = face_depth(Sc, np.full(Sc.shape, z, np.float32)) * float(K.smoothstep(0.0, 0.22, z))      # flush with the floor at the foot
    Z0 = np.full(Sc.shape, 5.0, np.float32)
    HlB = (0.42 + 2.78 * wb) * (0.92 + 0.25 * (n01b(Sc, Z0, 1, 1, 0.6, 3, 46) - 0.5) * 2)
    bump = 0.22 * wb * (np.sin(Sc * 37.70 + 1.7) * 0.5 + 0.5) * (n01b(Sc, Z0 + 3.0, 1, 1, 0.25, 2, 47) > 0.5)
    nzBase = np.clip(np.round(HlB / VC).astype(int), 4, nz)           # the wall's own top (it fades to black below it)
    nzBase = _open_min(nzBase, 3)                                    # a solid ragged top line: no 1-2 cube columns standing up (opening, radius 3 cubes)
    nzTop = nzBase                                                   # nothing above the top line
    izr = np.arange(nz)[None, None, :]
    ssc = K.smoothstep(0.6, 1.0, (izr + 0.5) / nzBase[..., None])
    thick = (16.0 - 14.0 * ssc) * VC                                  # the cap thins out from 16 to 2 cubes: no top slabs, nothing deep in the rock
    R3 = R3 * (1.0 - ssc) + 0.06 * ssc                                # the cap is flat: no deep recess up there, so the thin shell cannot show as a crown of columns
    sc = s[..., None]
    wall = (sc >= R3) & (sc <= R3 + thick) & (sc > 0) & (izr < nzTop[..., None])
    tal = (sc < 0) & (sc > -0.22) & (izr < 1) & (hash01(cu * 131 + cv * 71)[..., None] > 0.965)   # talus at the foot
    occ = wall | tal
    col = np.zeros(occ.shape + (3,), np.float32)
    wx, wy, wz = np.nonzero(wall)
    cube_t = (hash01(cu[wx, wy] * 7919 + cv[wx, wy] * 104729 + wz * 1299709) - 0.5) * 0.30
    tint = 0.16 * (n01b(Sc[wx, wy], zc[wz], 1, 1, 0.5, 3, 48) - 0.5) * 2 + 0.07 * np.sin(zc[wz] * 9.0) + cube_t
    rgb = palette(U[wx, wy], V[wx, wy], zc[wz], tint)
    fr = (wz + 0.5) / nzBase[wx, wy]
    f = np.round(K.smoothstep(0.45, 0.95, fr) * 10.0) / 10.0
    f = np.maximum(f, (wz >= nzBase[wx, wy] - 2).astype(np.float32))
    behind = np.round(K.smoothstep(0.10, 0.30, s[wx, wy] - R3[wx, wy, wz]) * 6.0) / 6.0          # rock well behind the face is black, so the cap never shows as lit pickets
    f = np.maximum(f, behind)
    col[wx, wy, wz] = rgb * (1 - f)[:, None]
    tx_, ty_, tz_ = np.nonzero(tal & ~wall)
    col[tx_, ty_, tz_] = palette(U[tx_, ty_], V[tx_, ty_], zc[tz_], np.zeros(len(tx_), np.float32)) * 0.85
    return occ, col, ax


def render_piece_vox(key, vx, vy, samples, work):
    occ, col, ax = vox_scene(key, vx, vy)
    setup_scene(samples)
    bounce_plane()
    lo = float(ax[0] - VC / 2)
    idx = np.arange(occ.shape[0])
    inner = (idx >= 16 - 3) & (idx < 80 + 3)
    foot_mask = inner[:, None, None] & inner[None, :, None] & np.ones(occ.shape, bool)
    emit_cubes(occ, (lo, lo, 0.0), VC, col[np.nonzero(foot_mask & occ)], foot_mask, "piece")
    ctx = ~foot_mask
    emit_cubes(occ, (lo, lo, 0.0), VC, col[np.nonzero(ctx & occ)], ctx, "context", camera=False)
    mirror_y()
    return render_to(os.path.join(work, "raw.png"))


render_piece = render_piece_vox


def floor_tile_vox(i, j, samples):
    """Tile (i, j) of the 3 x 3 torus built of 1/32 u cubes: dirt 1-3 cubes high, a few pebbles."""
    P = 3
    K.PERIOD = float(P)
    setup_scene(samples, 128, 128, 32)
    n = int(round(5.0 / VC))
    ax = (-2.5 + (np.arange(n) + 0.5) * VC).astype(np.float32)
    X, Y = ax[:, None] * np.ones((1, n), np.float32), ax[None, :] * np.ones((n, 1), np.float32)
    U, V = X + i, Y + j
    cu = np.floor(U / VC + 1e-3).astype(np.int64) % (P * 32)
    cv = np.floor(V / VC + 1e-3).astype(np.int64) % (P * 32)
    f1 = _n01(U, V, 0.35, 3, 61)
    h = 1 + (f1 > 0.62).astype(int) + (f1 > 0.8).astype(int)
    peb = hash01(cu * 73856 + cv * 19349) > 0.988              # about a third of the old pebbles
    h = h + peb.astype(int) + (peb & (hash01(cu * 13 + cv * 7) > 0.6)).astype(int)
    occ = np.arange(5)[None, None, :] < h[:, :, None]
    ix, iy, iz = np.nonzero(occ)
    rgb = dirt_rgb(U[ix, iy], V[ix, iy]) * (1 + (hash01(cu[ix, iy] * 31337 + cv[ix, iy] * 7727 + iz * 911) - 0.5) * 0.35)[:, None]
    pb = peb[ix, iy] & (iz >= 1 + (f1[ix, iy] > 0.62) + (f1[ix, iy] > 0.8))
    rgb[pb] = palette(U[ix, iy][pb], V[ix, iy][pb], (iz[pb] + 0.5) * VC, np.zeros(pb.sum(), np.float32)) * 0.9
    col = np.zeros(occ.shape + (3,), np.float32)
    col[ix, iy, iz] = rgb
    emit_cubes(occ, (-2.5, -2.5, -VC), VC, col[np.nonzero(occ)], np.ones(occ.shape, bool), "floor")
    mirror_y()
    img = render_to(os.path.join(os.environ.get("TEMP", "."), "mine_floor_raw.png"))
    yy, xx = np.mgrid[0:128, 0:128].astype(np.float32)
    d = np.abs(xx + 0.5 - 64) / 64.0 + np.abs(yy + 0.5 - 96) / 32.0
    img[..., 3] = np.where(d <= 1.0 + 1.6 / 32.0, 1.0, 0.0)
    return img


floor_tile = floor_tile_vox


# --- buttresses: sprites (ribs of the wall) with their face towards +y; the mirrored copy serves +x faces ------------------------------------------

BFW, BFH, BANCH = 160, 236, (80, 190)


def buttress_cmd():
    sys.path.insert(0, os.path.dirname(__file__))
    sys.modules.setdefault('mine_walls', sys.modules['__main__'])   # (mine_rock32 imports this very file)
    import mine_rock32 as RK
    out = os.path.join(OUT_DIR, "mine_buttress")
    samples = opt("samples", 32)
    specs = [dict(s) for s in RK.BUTT + RK.SHEET_B]
    frames, names = [], []
    PB = 16
    nz = int(round(1.95 / VC))
    nx = 64
    for k, sp in enumerate(specs):
        sp['x'] = 0.0
        K.PERIOD = None
        xs = -1.0 + (np.arange(nx) + 0.5) * VC
        zs = (np.arange(nz) + 0.5) * VC
        Xl = (xs[:, None] * np.ones((1, nz))).astype(np.float32)
        Zl = (zs[None, :] * np.ones((nx, 1))).astype(np.float32)
        reach = RK.buttress_field(Xl, Zl, [sp])
        nrel = np.round(reach / VC).astype(int)
        jit = np.where(reach > 0.02, np.round((hash01(np.arange(nx)[:, None] * 131 + np.arange(nz)[None, :] * 17 + k * 7) - 0.5) * 2.4), 0).astype(int)
        rough = np.round((0.19 - face_depth(Xl, Zl)) / VC * 0.6).astype(int)          # the wall's own face relief on the rib
        nrel = np.clip(nrel + jit + np.where(reach > 0.02, rough, 0), 0, PB)
        # depth axis iy runs towards +y (the floor): the wall line is at iy = 6, the rib reaches up to PB cubes past it, 6 cubes of root lie behind it
        iyv = np.arange(PB + 6)[None, :, None]
        occ = (iyv >= 0) & (iyv < 6 + nrel[:, None, :]) & (nrel > 0)[:, None, :]
        sp_h = max(c[3] for c in sp['cols'])
        ix, iy, kz = np.nonzero(occ)
        xc, zc = xs[ix], zs[kz]
        yc = (iy - 6 + 0.5) * VC
        cube_t = (hash01(ix * 7919 + iy * 104729 + kz * 1299709 + k * 31) - 0.5) * 0.30
        rgb = palette((xc + 0.37 * k).astype(np.float32), yc.astype(np.float32), zc.astype(np.float32), 0.16 * (n01b(xs[ix].astype(np.float32), zc.astype(np.float32), 1, 1, 0.5, 3, 48) - 0.5) * 2 + 0.07 * np.sin(zc * 9.0) + cube_t)
        reaches_top = float(np.clip((sp_h - 1.2) / 0.4, 0, 1))                          # only a rib that reaches the wall top fades to black; lower ones keep the wall's tone
        f = np.round(K.smoothstep(0.45, 0.95, zc / sp_h) * 10) / 10 * reaches_top
        f = np.maximum(f, ((kz >= int(round(sp_h / VC)) - 2) * reaches_top).astype(np.float32))
        col = np.zeros(occ.shape + (3,), np.float32)
        col[ix, iy, kz] = rgb * 0.9 * (1 - f)[:, None] * (1 - 0.35 * np.clip(1 - yc / 0.3, 0, 1) * 0)[:, None]
        setup_scene(samples, BFW, BFH, BFH - BANCH[1])
        bounce_plane()
        emit_cubes(occ, (-1.0, -6 * VC, 0.0), VC, col[np.nonzero(occ)], np.ones(occ.shape, bool), "rib")
        mirror_y()
        frames.append(render_to(os.path.join(os.environ.get("TEMP", "."), "mine_butt_raw.png")))
        names.append("b%d" % k)
        print("buttress", k, sp['kind'], flush=True)
    cols = 4096 // BFW
    rows = (len(frames) + cols - 1) // cols
    sheet = np.zeros((rows * BFH, cols * BFW, 4), np.float32)
    pieces = {}
    for i, (nm, im) in enumerate(zip(names, frames)):
        r, c = divmod(i, cols)
        sheet[r * BFH:(r + 1) * BFH, c * BFW:(c + 1) * BFW] = im
        pieces[nm] = [c * BFW, r * BFH]
    C.save_rgba(sheet, out + ".png")
    json.dump({"scale": 2.0, "frame": [BFW, BFH], "anchor": list(BANCH), "pieces": pieces}, open(out + ".json", "w"), indent=0)
    print("saved buttresses", sheet.shape)



if CMD == "pieces":
    pieces_cmd()
elif CMD == "assemble":
    assemble_cmd()
elif CMD == "floor":
    floor_cmd()
elif CMD == "overlays":
    overlays_cmd()
elif CMD == "buttress":
    buttress_cmd()
