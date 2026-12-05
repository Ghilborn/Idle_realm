"""The teleport loading screen still: a vortex floating over a ring of low rune walls in an old, misty forest,
built from very fine voxels (mood and layout after reference_art/ui/portal_grove_ref.jpg).
blender -b --python tools/blender/portal_forest.py -- <out.png> [samples]

How it stays smooth while being voxels: a voxel is about 1.3 screen px at any distance; surfaces are sampled
and snapped to a lattice; each voxel is lit by the true surface normal rather than its cube face; foliage,
ferns, moss and grass are small voxel clumps instanced tens of thousands of times."""
import math, os, sys

import bpy
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as C

argv = sys.argv[sys.argv.index("--") + 1:]
OUT = os.path.abspath(argv[0])
SAMPLES = int(argv[1]) if len(argv) > 1 else 32
rng = np.random.default_rng(12)

D, HORIZON, CAM_H, F_PX = 640.0, 520.0, 168.0, 3000.0  # camera distance, horizon row, eye height, focal (px)
CAM = np.array([0.0, -D, CAM_H], np.float32)


def srgb(h):
    h = h.lstrip("#")
    return np.array([(int(h[i:i + 2], 16) / 255.0) ** 2.2 for i in (0, 2, 4)], np.float32)


def pal(*hexes):
    return np.stack([srgb(h) for h in hexes])


COARSE = 1.55  # (one dial for memory: 1.0 needed over 26 GB)
FACE_LIMIT = 11_000_000


def voxel_at(y, px=1.35):
    return float(max(0.34, (y + D) / F_PX * px * COARSE))


def half_width(y):
    return (y + D) * 540.0 / F_PX


# --- noise -------------------------------------------------------------------------------------
_TAB = np.random.default_rng(11).random((64, 64, 64)).astype(np.float32)


def noise(x, y, z=0.0, scale=1.0, seed=0.0):
    x, y, z = np.broadcast_arrays(np.asarray(x, np.float32) * scale + seed, np.asarray(y, np.float32) * scale + seed * 1.7,
                                  np.asarray(z, np.float32) * scale + seed * 2.3)
    ix, iy, iz = np.floor(x).astype(np.int32), np.floor(y).astype(np.int32), np.floor(z).astype(np.int32)
    fx, fy, fz = x - ix, y - iy, z - iz
    fx, fy, fz = fx * fx * (3 - 2 * fx), fy * fy * (3 - 2 * fy), fz * fz * (3 - 2 * fz)
    out = np.zeros(x.shape, np.float32)
    for dx in (0, 1):
        for dy in (0, 1):
            for dz in (0, 1):
                out += (fx if dx else 1 - fx) * (fy if dy else 1 - fy) * (fz if dz else 1 - fz) \
                    * _TAB[(ix + dx) & 63, (iy + dy) & 63, (iz + dz) & 63]
    return out * 2.0 - 1.0


def fbm(p, scale, seed, octaves=4):
    out, amp = 0.0, 1.0
    for o in range(octaves):
        out = out + noise(p[:, 0], p[:, 1], p[:, 2], scale * 2.15 ** o, seed + o * 7.3) * amp
        amp *= 0.52
    return out


def ramp(colours, v):
    """v in 0..1 -> smoothly interpolated colour."""
    stops = np.linspace(0, 1, len(colours))
    return np.stack([np.interp(v, stops, colours[:, i]) for i in range(3)], 1).astype(np.float32)


MOSS = pal("#17300c", "#2b4c12", "#436b18", "#628a20", "#88a82c", "#b2c544")
BARK = pal("#171009", "#2c2013", "#44331f", "#5e482c", "#7a613c", "#8f7a52")
STONE = pal("#2c322c", "#454b42", "#5d6257", "#767a6c", "#92937f")
EARTH = pal("#22180d", "#3a2a17", "#554023", "#6f5731", "#8a7344")


# --- voxel surfaces ------------------------------------------------------------------------------
FACE = [((-1, 0, 0), [(0, 0, 0), (0, 0, 1), (0, 1, 1), (0, 1, 0)]), ((1, 0, 0), [(1, 0, 0), (1, 1, 0), (1, 1, 1), (1, 0, 1)]),
        ((0, -1, 0), [(0, 0, 0), (1, 0, 0), (1, 0, 1), (0, 0, 1)]), ((0, 0, 1), [(0, 0, 1), (1, 0, 1), (1, 1, 1), (0, 1, 1)]),
        ((0, 0, -1), [(0, 0, 0), (0, 1, 0), (1, 1, 0), (1, 0, 0)])]
WORLD = {False: [], True: []}  # glow -> (quads, colours, normals)


def keys(q):
    return ((q[:, 0] + (1 << 19)) << 42) + ((q[:, 1] + (1 << 19)) << 21) + (q[:, 2] + (1 << 19)) if len(q) else np.zeros(0, np.int64)


def voxels(p, n, col, vs):
    """Snaps surface samples to a lattice of `vs`; returns (quads, colours, normals) of the faces that show."""
    q = np.floor(p / vs).astype(np.int64)
    k = keys(q)
    order = np.unique(k, return_index=True)[1]
    q, k, n, col = q[order], k[order], n[order], col[order]
    sk = np.sort(k)
    quads, cols, nrms = [], [], []
    for d, quad in FACE:
        nb = keys(q + np.array(d))
        at = np.minimum(np.searchsorted(sk, nb), len(sk) - 1)
        m = sk[at] != nb
        if d == (0, 0, -1):
            m &= (q[:, 2] * vs) > CAM_H  # (undersides only show above the eye)
        if d[0] != 0:
            m &= (q[:, 0] * vs) * d[0] < 0  # sides that face the middle, where the camera is
        quads.append((q[m][:, None, :] + np.array(quad)[None]).astype(np.float32) * vs)
        cols.append(col[m])
        nrms.append(n[m])
    return np.concatenate(quads), np.concatenate(cols), np.concatenate(nrms)


PENDING = {False: 0, True: 0}
TOTAL = [0]


def flush(glowing):
    parts = WORLD[glowing]
    if not parts:
        return
    quads, cols, nrms = (np.concatenate([q[i] for q in parts]) for i in range(3))
    parts.clear()
    PENDING[glowing] = 0
    TOTAL[0] += len(quads)
    bpy.context.collection.objects.link(bpy.data.objects.new("world", make_mesh("world", quads, cols, nrms, MAT_GLOW if glowing else MAT)))
    print("faces so far", TOTAL[0], flush=True)
    if TOTAL[0] > FACE_LIMIT:
        raise SystemExit("too many faces for this PC: stopping")


def add(p, n, col, vs, glow=0.0, cull=True):
    if len(p) == 0:
        return
    n = n / (np.linalg.norm(n, axis=1, keepdims=True) + 1e-6)
    if cull:
        view = CAM - p
        view /= np.linalg.norm(view, axis=1, keepdims=True)
        m = (n * view).sum(1) > -0.32
        p, n, col = p[m], n[m], col[m]
        if len(p) == 0:
            return
    col = col * (1 + rng.uniform(-0.09, 0.09, (len(p), 1)))
    quads, c, nn = voxels(p.astype(np.float32), n.astype(np.float32), col.astype(np.float32), vs)
    WORLD[glow > 0].append((quads, (c * (glow if glow else 1.0)).astype(np.float32), nn))
    PENDING[glow > 0] += len(quads)
    if PENDING[glow > 0] > 700_000:
        flush(glow > 0)


def tube(points, radii, vs, bark_depth, colour_fn, seed, flare=0.0):
    """A trunk, limb or root along `points`: ridged, knotted, voxel skin. Returns samples (p, n) for moss to sit on."""
    pts = np.array(points, np.float32)
    seg = np.linalg.norm(np.diff(pts, axis=0), axis=1)
    run = np.concatenate([[0], np.cumsum(seg)])
    length, rmax = run[-1], max(radii)
    ns = max(4, int(length / (vs * 0.8)))
    nt = max(8, int(2 * math.pi * rmax * 1.25 / (vs * 0.8)))
    s = np.linspace(0, length, ns)
    # smooth the spine
    dense = np.stack([np.interp(s, run, pts[:, i]) for i in range(3)], 1)
    k = max(1, ns // 14)
    pad = np.pad(dense, ((k, k), (0, 0)), mode="edge")
    spine = np.stack([np.convolve(pad[:, i], np.ones(2 * k + 1) / (2 * k + 1), mode="valid") for i in range(3)], 1)
    spine[0], spine[-1] = dense[0], dense[-1]
    r = np.interp(s, run, radii)
    tan = np.gradient(spine, axis=0)
    tan /= np.linalg.norm(tan, axis=1, keepdims=True) + 1e-6
    ref = np.array([0.0, 1.0, 0.0])
    u = np.cross(tan, ref)
    u /= np.linalg.norm(u, axis=1, keepdims=True) + 1e-6
    v = np.cross(tan, u)
    th = np.linspace(0, 2 * math.pi, nt, endpoint=False)
    S, T = np.meshgrid(s, th, indexing="ij")
    outward = u[:, None, :] * np.cos(T)[..., None] + v[:, None, :] * np.sin(T)[..., None]
    # bark: long twisting furrows, knots, flaring buttresses at the foot
    twist = T * rmax + S * 0.22
    furrow = np.abs(noise(twist * 0.55, S * 0.07, 0, 1.0, seed))
    fine = noise(twist * 1.5, S * 0.35, 0, 1.0, seed + 3)
    knot = noise(twist * 0.14, S * 0.09, 0, 1.0, seed + 9)
    butt = np.exp(-S / (rmax * 1.7)) * flare * np.maximum(np.sin(T * 5 + seed) + noise(T * 3, 0, 0, 1.0, seed), 0)
    R = r[:, None] * (1 + butt + knot * 0.2) + (np.minimum(furrow, 0.45) - 0.22) * bark_depth * 2.2 + fine * bark_depth * 0.35
    p = spine[:, None, :] + outward * R[..., None]
    # normals from the displaced surface itself
    ds = np.gradient(p, axis=0)
    dt = (np.roll(p, -1, 1) - np.roll(p, 1, 1)) * 0.5
    n = np.cross(dt, ds)
    n *= np.sign((n * outward).sum(2, keepdims=True) + 1e-9)
    p, n = p.reshape(-1, 3).astype(np.float32), n.reshape(-1, 3).astype(np.float32)
    shade = np.clip(furrow.ravel() * 1.9 + fine.ravel() * 0.35 + 0.1, 0, 1)
    add(p, n, colour_fn(p, n, shade), vs)
    return p, n


def blob(c, r, vs, colour_fn, rough, seed, squash=(1.0, 1.0, 1.0), box=0.0):
    """A boulder or stone: a displaced sphere (box > 0 squares it off into dressed stone)."""
    r = float(r)
    n = int(4 * math.pi * (r * max(squash)) ** 2 / (vs * 0.72) ** 2) + 60
    n = min(n, 900000)
    i = np.arange(n) + 0.5
    z = 1 - 2 * i / n
    ph = i * 2.399963
    d = np.stack([np.sqrt(1 - z * z) * np.cos(ph), np.sqrt(1 - z * z) * np.sin(ph), z], 1).astype(np.float32)
    shape = d
    if box > 0:
        e = 1.0 / (1.0 + box * 3.0)
        shape = np.sign(d) * np.abs(d) ** e
    bump = fbm(d * r, 2.2 / r, seed) * rough + np.clip(np.abs(fbm(d * r, 4.0 / r, seed + 5, 2)) - 0.0, 0, 0.12) * rough * 1.6
    p = shape * (r * (1 + bump))[:, None] * np.array(squash, np.float32)
    nrm = d / np.array(squash, np.float32)
    if box > 0:
        nrm = np.sign(d) * np.abs(shape) ** (2 / e - 1) / np.array(squash, np.float32)
    nrm = nrm / np.linalg.norm(nrm, axis=1, keepdims=True) + fbm(d * r, 5.0 / r, seed + 8, 3)[:, None] * d * 0.0
    nrm += np.stack([fbm(d * r, 6.0 / r, seed + 11 + k, 2) for k in range(3)], 1) * rough * 1.1
    p = (p + np.array(c, np.float32)).astype(np.float32)
    add(p, nrm.astype(np.float32), colour_fn(p, nrm), vs)
    return p, nrm


# --- clumps to instance ------------------------------------------------------------------------------
COLL = bpy.data.collections.new("scatter")


def clump_mesh(name, p, col, nrm, vs, glow=0.0):
    quads, c, nn = voxels(p.astype(np.float32), nrm.astype(np.float32), col.astype(np.float32), vs)
    return make_mesh(name, quads, c * (glow if glow else 1.0), nn, MAT_GLOW if glow else MAT)


def make_mesh(name, quads, cols, nrms, mat):
    n = len(quads)
    me = bpy.data.meshes.new(name)
    me.vertices.add(n * 4)
    me.vertices.foreach_set("co", np.ascontiguousarray(quads, np.float32).reshape(-1))
    me.loops.add(n * 4)
    me.loops.foreach_set("vertex_index", np.arange(n * 4, dtype=np.int32))
    me.polygons.add(n)
    me.polygons.foreach_set("loop_start", np.arange(0, n * 4, 4, dtype=np.int32))
    me.update(calc_edges=True)
    me.attributes.new("col", "FLOAT_COLOR", "FACE").data.foreach_set("color", np.concatenate([cols, np.ones((n, 1))], 1).astype(np.float32).reshape(-1))
    me.attributes.new("nrm", "FLOAT_VECTOR", "FACE").data.foreach_set("vector", np.ascontiguousarray(nrms, np.float32).reshape(-1))
    me.materials.append(mat)
    return me


def put(mesh, loc, scale, yaw, tilt=(0.0, 0.0)):
    ob = bpy.data.objects.new("i", mesh)
    ob.location = (float(loc[0]), float(loc[1]), float(loc[2]))
    ob.scale = (scale, scale, scale)
    ob.rotation_euler = (tilt[0], tilt[1], yaw)
    bpy.context.collection.objects.link(ob)


def leaf_cluster(greens, count=170, vs=0.05):
    """A spray of small pointed leaves, radius about 1."""
    pts, cols, nrms = [], [], []
    for _ in range(count):
        c = rng.normal(0, 1, 3)
        c = c / np.linalg.norm(c) * rng.uniform(0.2, 1.0) ** 0.5 * np.array([1, 1, 0.55])
        a = rng.uniform(0, 6.283)
        along = np.array([math.cos(a), math.sin(a), rng.uniform(-0.45, 0.2)])
        along /= np.linalg.norm(along)
        side = np.cross(along, [0, 0, 1.0])
        side /= np.linalg.norm(side)
        up = np.cross(side, along)
        size = rng.uniform(0.13, 0.24)
        t = rng.uniform(0, 1, 60)
        w = rng.uniform(-1, 1, 60) * np.sin(t * math.pi) * 0.34
        p = c + np.outer(t * size, along) + np.outer(w * size, side)
        tone = greens[min(len(greens) - 1, max(0, int((c[2] * 1.6 + rng.uniform(0.2, 0.8)) * len(greens))))]
        pts.append(p)
        cols.append(np.where((np.abs(w) < 0.04)[:, None], tone * 1.35, tone * (0.9 + t[:, None] * 0.25)))
        nrms.append(np.broadcast_to(up if up[2] > 0 else -up, (60, 3)))
    return clump_mesh("leaves", np.concatenate(pts), np.concatenate(cols), np.concatenate(nrms), vs)


def fern_mesh(tone, fronds=9, vs=0.014):
    """A fern of radius about 1: arching fronds with toothed leaflets."""
    pts, cols, nrms = [], [], []
    for k in range(fronds):
        a = k * 6.283 / fronds + rng.uniform(-0.3, 0.3)
        reach, lift = rng.uniform(0.75, 1.1), rng.uniform(1.3, 2.0)
        out = np.array([math.cos(a), math.sin(a), 0.0])
        side = np.array([-math.sin(a), math.cos(a), 0.0])
        t = np.linspace(0, 1, 90)
        mid = np.outer(t * reach, out) + np.outer(reach * (lift * t - (lift - 0.35) * t * t) * 0.8, [0, 0, 1])
        pts.append(mid)
        cols.append(np.broadcast_to(tone * 1.3, (90, 3)))
        nrms.append(np.broadcast_to([0, 0, 1.0], (90, 3)))
        for i in range(5, 88, 4):
            ti = t[i]
            wide = math.sin(ti * math.pi) ** 0.8 * 0.27 * reach + 0.02
            for s in (-1, 1):
                u = rng.uniform(0, 1, 110)
                w = rng.uniform(-1, 1, 110) * (1 - u) * 0.028
                p = mid[i] + np.outer(u * wide * s, side) + np.outer(u * wide * 0.42 + w, out) + np.outer(-u * u * wide * 0.45, [0, 0, 1])
                pts.append(p)
                cols.append(tone * (0.78 + u[:, None] * 0.55))
                nrms.append(np.broadcast_to(np.array([0, 0, 1.0]) + out * 0.2 * s, (110, 3)))
    return clump_mesh("fern", np.concatenate(pts), np.concatenate(cols), np.concatenate(nrms), vs)


def moss_mesh(tone, vs=0.055):
    """A cushion of moss, radius 1: a lumpy dome of tiny sprigs."""
    n = 5200
    a, rr = rng.uniform(0, 6.283, n), np.sqrt(rng.uniform(0, 1, n))
    p = np.stack([np.cos(a) * rr, np.sin(a) * rr, np.zeros(n)], 1)
    bump = noise(p[:, 0], p[:, 1], 0, 3.3, rng.uniform(0, 30))
    h = np.sqrt(np.maximum(1 - rr * rr, 0)) * 0.62 + bump * 0.17
    p[:, 2] = h + rng.uniform(0, 0.14, n)
    cols = tone * np.clip(0.45 + (p[:, 2] / 0.72) * 0.8 + bump * 0.3, 0.3, 1.55)[:, None]
    nrms = np.stack([np.cos(a) * rr, np.sin(a) * rr, 0.75 + rng.uniform(-0.3, 0.3, n)], 1) + rng.normal(0, 0.25, (n, 3))
    return clump_mesh("moss", p, cols, nrms, vs)


def grass_mesh(tone, vs=0.03):
    pts, cols, nrms = [], [], []
    for _ in range(30):
        base = np.array([rng.normal(0, 0.22), rng.normal(0, 0.22), 0.0])
        lean = np.array([rng.normal(0, 0.5), rng.normal(0, 0.5), 0.0])
        h = rng.uniform(0.5, 1.2)
        t = np.linspace(0, 1, 70)
        pts.append(base + np.outer(t * t * h * 0.6, lean) + np.outer(t * h - t * t * h * 0.2, [0, 0, 1]))
        cols.append(tone * (0.5 + t[:, None] * 0.95))
        nrms.append(np.broadcast_to(np.array([0, -0.4, 0.9]) + lean * 0.4, (70, 3)))
    return clump_mesh("grass", np.concatenate(pts), np.concatenate(cols), np.concatenate(nrms), vs)


# --- materials: diffuse by the true surface normal, with the forest's mist over it ----------------------
MIST = srgb("#8fc4b4")


def material(name, glow):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    node = nt.nodes.new
    link = nt.links.new
    out = node("ShaderNodeOutputMaterial")
    col = node("ShaderNodeAttribute")
    col.attribute_name = "col"
    if glow:
        sh = node("ShaderNodeEmission")
        link(col.outputs["Color"], sh.inputs["Color"])
    else:
        nrm = node("ShaderNodeAttribute")
        nrm.attribute_name = "nrm"
        turn = node("ShaderNodeVectorTransform")  # (instances are rotated)
        turn.vector_type, turn.convert_from, turn.convert_to = "NORMAL", "OBJECT", "WORLD"
        link(nrm.outputs["Vector"], turn.inputs["Vector"])
        geo = node("ShaderNodeNewGeometry")
        mix = node("ShaderNodeVectorMath")
        mix.operation = "ADD"
        scale = node("ShaderNodeVectorMath")
        scale.operation = "SCALE"
        link(turn.outputs["Vector"], scale.inputs[0])
        scale.inputs["Scale"].default_value = 3.0
        link(scale.outputs[0], mix.inputs[0])
        link(geo.outputs["True Normal"], mix.inputs[1])
        unit = node("ShaderNodeVectorMath")
        unit.operation = "NORMALIZE"
        link(mix.outputs[0], unit.inputs[0])
        sh = node("ShaderNodeBsdfDiffuse")
        link(col.outputs["Color"], sh.inputs["Color"])
        link(unit.outputs[0], sh.inputs["Normal"])
    pos = node("ShaderNodeNewGeometry")
    sep = node("ShaderNodeSeparateXYZ")
    link(pos.outputs["Position"], sep.inputs[0])
    far = node("ShaderNodeMapRange")
    far.inputs["From Min"].default_value, far.inputs["From Max"].default_value = 20.0, 900.0
    far.inputs["To Min"].default_value, far.inputs["To Max"].default_value = 0.0, 1.0
    link(sep.outputs["Y"], far.inputs["Value"])
    curve = node("ShaderNodeMath")
    curve.operation = "POWER"
    curve.inputs[1].default_value = 0.9
    link(far.outputs["Result"], curve.inputs[0])
    strength = node("ShaderNodeMath")
    strength.operation = "MULTIPLY"
    strength.inputs[1].default_value = 0.35 if glow else 0.93
    link(curve.outputs[0], strength.inputs[0])
    haze = node("ShaderNodeEmission")
    haze.inputs["Color"].default_value = (*MIST, 1)
    haze.inputs["Strength"].default_value = 0.92
    blend = node("ShaderNodeMixShader")
    link(strength.outputs[0], blend.inputs["Fac"])
    link(sh.outputs[0], blend.inputs[1])
    link(haze.outputs[0], blend.inputs[2])
    link(blend.outputs[0], out.inputs["Surface"])
    return m


scene = C.reset()
MAT, MAT_GLOW = material("solid", False), material("glow", True)

LEAVES = [leaf_cluster(pal(*c)) for c in (("#132a14", "#21461a", "#35641f", "#4f8228", "#77a232"),
                                          ("#0f2a1e", "#19442c", "#286038", "#3d7c42", "#5c9a4c"),
                                          ("#1c3010", "#324e16", "#50701c", "#759224", "#a4b43a")) for _ in range(2)]
FERNS = [fern_mesh(srgb(c)) for c in ("#3f7a26", "#568f2a", "#2f6a34", "#6f9c30", "#3a7230", "#4d8638")]
MOSSES = [moss_mesh(srgb(c)) for c in ("#4c7418", "#648a1e", "#3a5e16", "#7e9e28", "#2f5218")]
GRASSES = [grass_mesh(srgb(c)) for c in ("#3c6c1e", "#548824", "#2c5622", "#789a2c")]


def pick(items):
    return items[int(rng.integers(0, len(items)))]


# --- the ground --------------------------------------------------------------------------------------
RING_R = 74.0


def path_centre(y):
    t = np.clip((-y - 70) / 260.0, 0, 1)
    return np.sin(t * 4.6) * 17.0 * np.clip(t * 3, 0, 1)


def on_path(x, y):
    return (y < 10) & (np.abs(x - path_centre(y)) < 13 + noise(x, y, 0, 0.1, 6) * 5.0)


def height(x, y):
    h = noise(x, y, 0, 0.02, 3) * 6.0 + noise(x, y, 0, 0.07, 9) * 2.0
    flat = np.clip((np.hypot(x, y) / RING_R - 0.9) * 1.4, 0.12, 1)
    banks = np.clip((np.abs(x - path_centre(y)) - 24.0) / 55.0, 0, 1) * 14.0 * np.clip(1 - y / 500.0, 0, 1)
    return h * flat + banks * flat + noise(x, y, 0, 0.006, 21) * 18.0 * np.clip((y - 150) / 400.0, 0, 1)


def gz(x, y):
    return float(height(np.float32(x), np.float32(y)))


def terrain(y0, y1):
    vs = voxel_at(y0, 2.2)
    half = half_width(y1) + 14
    x, y = np.meshgrid(np.arange(-half, half, vs * 0.8, dtype=np.float32), np.arange(y0, y1, vs * 0.8, dtype=np.float32), indexing="ij")
    x, y = x.ravel() + rng.uniform(-0.2, 0.2, x.size).astype(np.float32) * vs, y.ravel()
    z = height(x, y) + noise(x, y, 0, 0.5, 5) * 0.7
    p = np.stack([x, y, z], 1).astype(np.float32)
    e = 1.0
    n = np.stack([(height(x - e, y) - height(x + e, y)) / (2 * e), (height(x, y - e) - height(x, y + e)) / (2 * e), np.ones_like(x)], 1)
    n += np.stack([noise(x, y, 0, 0.9, 61), noise(x, y, 0, 0.9, 62), np.zeros_like(x)], 1) * 0.55
    green = ramp(MOSS[:5], np.clip(fbm(p, 0.045, 41) * 0.55 + 0.45, 0, 1))
    dirt = ramp(EARTH, np.clip(fbm(p, 0.14, 31) * 0.55 + 0.5 + noise(x, y, 0, 1.7, 33) * 0.2, 0, 1))
    bare = on_path(x, y) & (fbm(p, 0.12, 49, 3) < 0.5)
    add(p, n.astype(np.float32), np.where(bare[:, None], dirt, green), vs, cull=False)


for y0, y1 in ((-350, -230), (-230, -90), (-90, 90), (90, 330), (330, 720), (720, 1400)):
    terrain(y0, y1)


def spots(count, y0, y1, keep_path=6.0, clear_ring=True):
    y = rng.uniform(y0, y1, count)
    x = rng.uniform(-1, 1, count) * (half_width(y) + 6)
    ok = ~on_path(x, y) & ~on_path(x - keep_path, y) & ~on_path(x + keep_path, y)
    if clear_ring:
        ok &= np.hypot(x, y) > RING_R + 5
    return list(zip(x[ok], y[ok]))


# moss everywhere, grass, then ferns thickest along the sides
for count, y0, y1, r0, r1 in ((1700, -340, -60, 2.5, 6.5), (1500, -60, 200, 3.0, 8.5), (1100, 200, 520, 6.0, 15.0), (450, 520, 1100, 12, 28)):
    for x, y in spots(count, y0, y1, 3.0, False):
        put(pick(MOSSES), (x, y, gz(x, y) - 0.5), float(rng.uniform(r0, r1)) * (0.4 if math.hypot(x * 0.85, (y + 20) * 0.8) < RING_R + 22 else 1.0),
            float(rng.uniform(0, 6.28)))
def low_ground(x, y):
    """Smaller growth where the camera looks over the floor at the ring."""
    return 0.45 if math.hypot(x * 0.85, (y + 20) * 0.8) < RING_R + 22 else 1.0


for count, y0, y1, r0, r1, sink in ((900, -345, -60, 7.0, 13.0, 2.6), (1900, -345, -60, 2.5, 6.5, 0.4), (650, -60, 200, 7.0, 14.0, 2.8),
                                    (1100, -60, 200, 3.0, 7.0, 0.5), (700, 200, 520, 10.0, 22.0, 4.0)):
    for x, y in spots(count, y0, y1, 4.0, False):
        size = float(rng.uniform(r0, r1)) * low_ground(x, y)
        put(pick(MOSSES), (x, y, gz(x, y) - sink * low_ground(x, y)), size, float(rng.uniform(0, 6.28)))
for count, y0, y1, s0, s1 in ((220, -340, -80, 2.0, 4.0), (160, -80, 150, 2.0, 4.0)):
    for x, y in spots(count, y0, y1):
        put(pick(GRASSES), (x, y, gz(x, y) + 1.0), float(rng.uniform(s0, s1)), float(rng.uniform(0, 6.28)))
# (x across the screen as a share of its half width, y, size)
for share, y, size in ((-0.86, -318, 17), (0.9, -296, 19), (-0.95, -225, 18), (0.96, -190, 15), (-0.92, -95, 21), (0.9, -40, 20),
                       (-0.8, 90, 17), (0.74, 130, 18)):
    x = float(share * half_width(y))
    put(pick(FERNS), (x, y, gz(x, y) + 1.5), float(size), float(rng.uniform(0, 6.28)))
for x, y in spots(300, -70, 70, 0, False):  # short growth inside the ring
    if math.hypot(x, y) < RING_R - 6:
        put(pick(GRASSES), (x, y, gz(x, y) - 0.3), float(rng.uniform(1.0, 2.6)), float(rng.uniform(0, 6.28)))


# --- stones ------------------------------------------------------------------------------------------
def stone_col(seed, mossy):
    def fn(p, n):
        tone = np.clip(fbm(p, 0.2, seed) * 0.42 + 0.5 + noise(p[:, 0], p[:, 1], p[:, 2], 1.8, seed + 1) * 0.16, 0, 1)
        col = ramp(STONE, tone)
        lichen = np.clip((fbm(p, 0.42, seed + 2, 3) - 0.45) * 3, 0, 1)[:, None]
        col = col * (1 - lichen) + srgb("#a8ae8a") * lichen
        up = n[:, 2] / (np.linalg.norm(n, axis=1) + 1e-6)
        m = np.clip((fbm(p, 0.17, seed + 3) * 0.9 + up * 0.75 + mossy - 0.95) * 4, 0, 1)[:, None]
        green = ramp(MOSS, np.clip(fbm(p, 0.7, seed + 4, 3) * 0.5 + 0.55, 0, 1))
        return col * (1 - m) + green * m
    return fn


def moss_on(p, n, count, size, up_only=0.55):
    nn = n / (np.linalg.norm(n, axis=1, keepdims=True) + 1e-6)
    idx = np.nonzero(nn[:, 2] > up_only)[0]
    if len(idx) == 0:
        return
    for i in rng.choice(idx, min(count, len(idx)), replace=False):
        put(pick(MOSSES), p[i] - nn[i] * 0.4, float(rng.uniform(0.6, 1.0) * size), float(rng.uniform(0, 6.28)),
            (float(-nn[i][1] * 0.8), float(nn[i][0] * 0.8)))


def boulder(x, y, r, mossy=0.5):
    p, n = blob((x, y, gz(x, y) + r * 0.2), r, voxel_at(y), stone_col(float(rng.uniform(0, 80)), mossy), 0.22,
                float(rng.uniform(0, 80)), (1.0, float(rng.uniform(0.75, 1.0)), float(rng.uniform(0.55, 0.8))))
    moss_on(p, n, int(3 + r), r * 0.34)


for count, y0, y1, r0, r1, keep in ((28, -330, -90, 2.5, 9.0, 8), (22, -70, 90, 3.0, 10.0, 8), (50, 90, 450, 4.0, 14.0, 0)):
    for x, y in spots(count, y0, y1, keep):
        if math.hypot(x, y + 20) > RING_R + 34:
            boulder(float(x), float(y), float(rng.uniform(r0, r1)))


# --- the ring of low rune walls ------------------------------------------------------------------------
RUNES = [[(0, 0, 0, 4), (0, 4, 2, 3), (2, 3, 0, 2), (0, 2, 2, 0)], [(1, 0, 1, 4), (0, 3, 1, 4), (2, 3, 1, 4)],
         [(0, 0, 2, 4), (2, 0, 0, 4)], [(0, 0, 0, 4), (0, 4, 2, 2), (2, 2, 0, 2)],
         [(2, 4, 0, 2), (0, 2, 2, 0)], [(0, 0, 0, 4), (2, 0, 2, 4), (0, 3, 2, 1)]]


def block(angle, radius, z, half, seed, mossy=0.25, tilt=0.0):
    """A dressed, weathered block set on the ring: long side along the circle."""
    cx, cy = math.cos(angle) * radius, math.sin(angle) * radius
    yaw = angle + math.pi / 2
    hx, hy, hz = half
    vs = voxel_at(cy, 1.15)
    p, n = [], []
    for axis in range(3):
        a, b = [i for i in range(3) if i != axis]
        h = (hx, hy, hz)
        ua = np.arange(-h[a], h[a], vs * 0.55)
        ub = np.arange(-h[b], h[b], vs * 0.55)
        A, B = np.meshgrid(ua, ub, indexing="ij")
        for s in (-1, 1):
            q = np.zeros((A.size, 3), np.float32)
            q[:, a], q[:, b], q[:, axis] = A.ravel(), B.ravel(), s * h[axis]
            p.append(q)
            nn = np.zeros_like(q)
            nn[:, axis] = s
            n.append(nn)
    p, n = np.concatenate(p), np.concatenate(n)
    # round the edges, then weather
    rr = min(half) * 0.42
    core = np.clip(p, -np.array(half) + rr, np.array(half) - rr)
    d = p - core
    dn = np.linalg.norm(d, axis=1, keepdims=True) + 1e-6
    smooth_n = d / dn
    p = core + smooth_n * rr
    wear = fbm(p + seed, 0.17, seed) * 1.15 - np.clip(np.abs(noise(p[:, 0], p[:, 1], p[:, 2], 0.2, seed + 6)) < 0.03, 0, 1) * 0.9 \
        - np.clip(noise(p[:, 0], p[:, 1], p[:, 2], 0.3, seed + 7) - 0.4, 0, 1) * 4.0
    p = p + smooth_n * wear[:, None]
    n = smooth_n + np.stack([fbm(p + seed, 0.55, seed + 11 + k, 3) for k in range(3)], 1) * 0.6
    ct, st = math.cos(tilt), math.sin(tilt)
    p = np.stack([p[:, 0] * ct - p[:, 2] * st, p[:, 1], p[:, 0] * st + p[:, 2] * ct], 1)
    c, s = math.cos(yaw), math.sin(yaw)

    def turn(v):
        return np.stack([v[:, 0] * c - v[:, 1] * s, v[:, 0] * s + v[:, 1] * c, v[:, 2]], 1)

    p = (turn(p) + np.array([cx, cy, z])).astype(np.float32)
    n = turn(n).astype(np.float32)
    add(p, n, stone_col(seed, mossy)(p, n), vs)
    return p, n


def rune(angle, radius, depth, z, which, size):
    """Glowing strokes on a block's face (whichever face the camera sees)."""
    radial = np.array([math.cos(angle), math.sin(angle), 0])
    face = radial if radial[1] < 0 else -radial
    origin = radial * radius + face * (depth + 0.9)
    along = np.array([-face[1], face[0], 0])
    pts = []
    for x0, z0, x1, z1 in RUNES[which % len(RUNES)]:
        t = np.linspace(0, 1, 90)[:, None]
        a = along * (x0 - 1) * size + np.array([0, 0, (z0 - 2) * size * 0.9])
        b = along * (x1 - 1) * size + np.array([0, 0, (z1 - 2) * size * 0.9])
        line = a + (b - a) * t
        for _ in range(6):
            pts.append(line + rng.normal(0, 0.2, line.shape))
    p = (np.concatenate(pts) + origin + np.array([0, 0, z])).astype(np.float32)
    add(p, np.broadcast_to(face, p.shape).astype(np.float32), np.broadcast_to(srgb("#74e8ff"), p.shape), 0.3, glow=2.0, cull=False)


# two arcs, open to the path in front and behind
for side, a0, a1 in ((1, -66, 70), (-1, 110, 246)):
    angles = np.linspace(a0, a1, 8)
    for i, deg in enumerate(angles):
        a = math.radians(deg)
        end = i in (0, len(angles) - 1)
        if end:  # tall rune posts at the openings
            p, n = block(a, RING_R, 20.0, (7.0, 5.8, 23.0), 130 + i + side, 0.12, float(rng.uniform(-0.04, 0.04)))
            rune(a, RING_R, 5.8, 24.0, i + (side > 0), 3.8)
        else:
            p, n = block(a, RING_R, 7.0, (8.2, 4.8, 9.5), 140 + i * 3 + side, 0.22, float(rng.uniform(-0.05, 0.05)))
            p2, n2 = block(a + rng.uniform(-0.015, 0.015), RING_R, 20.0, (8.0, 6.0, 3.4), 170 + i * 3 + side, 0.35, float(rng.uniform(-0.05, 0.05)))
            if i % 2 == 0:
                rune(a, RING_R, 4.8, 8.0, i + 2, 2.4)
            moss_on(p2, n2, 12, 2.6, 0.7)
        moss_on(p, n, 6, 2.2, 0.7)
for deg in range(-70, 290, 9):  # growth at the wall's foot
    a = math.radians(deg + float(rng.uniform(-4, 4)))
    r = RING_R + float(rng.choice((-1, 1))) * 8.0
    x, y = math.cos(a) * r, math.sin(a) * r
    if not on_path(np.float32(x), np.float32(y)):
        put(pick(MOSSES), (x, y, gz(x, y) - 0.5), float(rng.uniform(4.0, 7.0)), float(rng.uniform(0, 6.28)))


# --- ancient trees ---------------------------------------------------------------------------------------
def bark_col(seed, mossy):
    def fn(p, n, shade):
        col = ramp(BARK, np.clip(shade + noise(p[:, 0], p[:, 1], p[:, 2], 0.12, seed + 2) * 0.22, 0, 1))
        up = n[:, 2] / (np.linalg.norm(n, axis=1) + 1e-6)
        m = np.clip((fbm(p, 0.07, seed + 3) * 0.85 + noise(p[:, 0], p[:, 1], p[:, 2], 0.8, seed + 4) * 0.3 + up * 0.55
                     + np.exp(-np.maximum(p[:, 2], 0) / 45.0) * 0.8 - shade * 0.15 + mossy - 0.62) * 3.2, 0, 1)[:, None]
        green = ramp(MOSS, np.clip(fbm(p, 0.55, seed + 5, 3) * 0.55 + 0.5, 0, 1))
        return col * (1 - m) + green * m
    return fn


def foliage(c, spread, count, size, flat=0.45):
    for _ in range(count):
        q = rng.normal(0, 0.5, 3) * np.array([spread, spread * 0.7, spread * flat])
        put(pick(LEAVES), np.array(c) + q, float(rng.uniform(0.7, 1.25) * size), float(rng.uniform(0, 6.28)),
            (float(rng.uniform(-0.35, 0.35)), float(rng.uniform(-0.35, 0.35))))


def tree(spine, radii, limbs, seed, roots=7, mossy=0.0, dress=True):
    y = spine[0][1]
    vs = voxel_at(y)
    colour = bark_col(seed, mossy)
    p, n = tube(spine, radii, vs, radii[0] * 0.13, colour, seed, flare=0.55)
    if dress:
        moss_on(p, n, int(radii[0] * 12), radii[0] * 0.2, 0.1)
    x0, y0, z0 = spine[0]
    for k in range(roots):
        a = seed + k * 6.283 / roots + rng.uniform(-0.3, 0.3)
        r = radii[0]
        mid = (x0 + math.cos(a) * r * 2.0, y0 + math.sin(a) * r * 1.7)
        end = (x0 + math.cos(a + 0.35) * r * 3.6, y0 + math.sin(a + 0.35) * r * 2.9)
        rp, rn = tube([(x0 + math.cos(a) * r * 0.7, y0 + math.sin(a) * r * 0.7, z0 + r * 1.2),
                       (mid[0], mid[1], gz(*mid) + r * 0.18), (end[0], end[1], gz(*end) - 1.5)],
                      [r * 0.38, r * 0.2, r * 0.05], vs, r * 0.04, colour, seed + k)
        if dress:
            moss_on(rp, rn, 10, r * 0.17, 0.35)
    for path, rads, leaves in limbs:
        lp, ln = tube(path, rads, max(vs, voxel_at(path[-1][1])), rads[0] * 0.12, colour, seed + 20 + len(path))
        if dress:
            moss_on(lp, ln, int(rads[0] * 9), rads[0] * 0.4, 0.55)
            for i in rng.choice(len(lp), 6, replace=False):
                if ln[i][2] > 0:
                    put(pick(FERNS), lp[i], float(rng.uniform(2.5, 5.0)), float(rng.uniform(0, 6.28)))
        for t, spread, count, size in leaves:
            i = min(len(path) - 2, int(t * (len(path) - 1)))
            f = t * (len(path) - 1) - i
            c = np.array(path[i]) * (1 - f) + np.array(path[i + 1]) * f
            foliage(c + np.array([0, 0, spread * 0.25]), spread, count, size)


# the two old giants that frame the portal, leaning and arching over it
tree([(-100, -10, -6), (-105, -6, 45), (-96, 0, 100), (-104, 4, 165), (-112, 8, 240), (-108, 10, 300)], [20, 14.5, 12.5, 11, 9, 7],
     [([(-100, 0, 118), (-78, -4, 146), (-58, 2, 158), (-36, 12, 178), (-10, 20, 190)], [7.5, 5.5, 4.2, 3.0, 1.4], [(0.75, 20, 70, 6), (1.0, 24, 90, 6.5)]),
      ([(-104, 4, 170), (-80, -20, 196), (-56, -30, 204)], [5.5, 3.5, 1.5], [(0.65, 18, 60, 6), (1.0, 22, 80, 6.5)]),
      ([(-98, -4, 72), (-118, -30, 96), (-132, -50, 130)], [5.0, 3.2, 1.6], [(1.0, 18, 40, 5.5)])], 3.0, roots=8)
tree([(103, 25, -6), (99, 24, 50), (110, 22, 105), (101, 20, 170), (96, 18, 250), (99, 18, 310)], [22, 15.5, 13, 11.5, 9, 7],
     [([(106, 20, 128), (84, 8, 156), (66, 16, 186), (42, 28, 196), (16, 34, 214)], [8.0, 6.0, 4.4, 3.0, 1.4], [(0.75, 22, 80, 6.5), (1.0, 24, 80, 6.5)]),
      ([(105, 18, 88), (84, -6, 100), (72, -26, 118)], [4.5, 3.0, 1.4], [(1.0, 13, 35, 4.5)]),
      ([(100, 22, 175), (128, 0, 205), (140, -30, 225)], [5.5, 3.5, 1.5], [(1.0, 24, 60, 6.5)])], 11.0, roots=8)
# near foreground trunk edges
tree([(-88, -230, -8), (-92, -230, 60), (-86, -228, 130), (-92, -228, 260)], [11, 8.5, 7.5, 6.5], [], 17.0, roots=6, mossy=0.12)
tree([(92, -190, -8), (96, -190, 70), (91, -188, 150), (95, -188, 260)], [12, 9, 8, 7], [], 23.0, roots=6, mossy=0.12)


def simple_tree(x, y, r, seed, dress):
    base = gz(x, y) - 4
    lean = float(rng.uniform(-18, 18))
    top = CAM_H + (y + D) * HORIZON / F_PX + 30
    spine = [(x, y, base), (x + lean * 0.2 + rng.uniform(-4, 4), y, base + top * 0.25), (x + lean * 0.6 + rng.uniform(-6, 6), y, base + top * 0.55),
             (x + lean, y, base + top)]
    limbs = []
    for k in range(int(rng.integers(2, 4))):
        z = base + top * float(rng.uniform(0.45, 0.85))
        s = float(rng.choice((-1, 1)))
        at = x + lean * 0.6
        reach = float(rng.uniform(22, 48))
        limbs.append(([(at, y, z), (at + s * reach * 0.5, y - 4, z + reach * 0.45), (at + s * reach, y - 8, z + reach * 0.55)],
                      [r * 0.4, r * 0.24, r * 0.1], [(1.0, reach * 0.45, 26 if dress else 14, max(6.0, (y + D) * 0.008))]))
    tree(spine, [r * 1.15, r * 0.82, r * 0.72, r * 0.5], limbs, seed, roots=5 if y < 450 else 0, dress=dress)


for i, (x, y, r) in enumerate([(-70, 150, 9), (74, 190, 10), (-132, 210, 11), (140, 130, 11), (-40, 330, 8), (48, 360, 9),
                               (-105, 390, 10), (115, 420, 10), (-180, 330, 11), (185, 300, 11)]):
    simple_tree(float(x), float(y), float(r), 30.0 + i, y < 250)
for i in range(40):  # the wood fading into the mist
    y = float(rng.uniform(480, 1150))
    x = float(rng.uniform(-1, 1) * (half_width(y) + 20))
    if abs(x) < 26:
        continue
    simple_tree(x, y, float(rng.uniform(6, 12)), 60.0 + i, False)
for _ in range(300):  # canopy overhead and in the distance
    y = float(rng.uniform(0, 900))
    x = float(rng.uniform(-1, 1) * (half_width(y) + 20))
    zmax = CAM_H + (y + D) * HORIZON / F_PX
    z = zmax - float(rng.uniform(0, 42))
    if abs(x) < half_width(y) * 0.28 and rng.random() < 0.8:
        continue  # (the bright gap in the middle)
    foliage((x, y, z), 22, 9, max(6.0, (y + D) * 0.009))
for x, y in spots(150, 420, 1100, 0, False):  # undergrowth closing the far floor
    if abs(x) > 20:
        foliage((x, y, gz(x, y) + 7), 16, 8, max(6.0, (y + D) * 0.008), 0.5)


# --- mushrooms, glowing blooms and motes ------------------------------------------------------------------
def mushroom(x, y, size, cap_colour, glow=0.0):
    z = gz(x, y)
    p, n = tube([(x, y, z), (x + size * 0.15, y, z + size * 0.7), (x + size * 0.1, y, z + size * 1.2)], [size * 0.26, size * 0.2, size * 0.18],
                0.28, 0.05, lambda p, n, s: np.broadcast_to(srgb("#cfc8a8"), p.shape), 4.0)
    k = 5000
    i = np.arange(k) + 0.5
    zz = i / k
    ph = i * 2.399963
    d = np.stack([np.sqrt(1 - zz * zz) * np.cos(ph), np.sqrt(1 - zz * zz) * np.sin(ph), zz], 1)
    cp = d * np.array([size * 0.75, size * 0.75, size * 0.5]) + np.array([x + size * 0.1, y, z + size * 1.1])
    col = srgb(cap_colour) * (0.7 + 0.5 * zz[:, None])
    add(cp.astype(np.float32), d.astype(np.float32), col.astype(np.float32), 0.3, glow=glow)


for cx, cy, n, c, g in ((52, -150, 11, "#e6dfc4", 0), (-46, -215, 6, "#c98a4a", 0), (-60, -66, 7, "#7fd8ff", 1.3), (66, 66, 6, "#7fd8ff", 1.3),
                        (-34, -300, 5, "#e6dfc4", 0)):
    for _ in range(n):
        mushroom(float(cx + rng.normal(0, 6)), float(cy + rng.normal(0, 6)), float(rng.uniform(2.2, 5.0)), c, g)
bloom = clump_mesh("bloom", rng.normal(0, 0.34, (260, 3)) * np.array([1, 1, 0.6]), np.broadcast_to(srgb("#58e4ff"), (260, 3)),
                   np.broadcast_to([0, 0, 1.0], (260, 3)), 0.13, glow=2.6)
for cx, cy in spots(46, -320, 200, 4):
    for _ in range(int(rng.integers(3, 9))):
        x, y = cx + rng.normal(0, 5), cy + rng.normal(0, 5)
        put(bloom, (x, y, gz(x, y) + rng.uniform(3, 8)), float(rng.uniform(0.7, 1.5)), float(rng.uniform(0, 6.28)))
for _ in range(420):
    y = rng.uniform(-120, 300)
    put(bloom, (rng.uniform(-1, 1) * half_width(y), y, rng.uniform(8, 190)), float(rng.uniform(0.18, 0.5)), 0.0)


# --- the vortex ------------------------------------------------------------------------------------------
PC, PA, PB = np.array([0.0, 0.0, 88.0]), 41.0, 70.0
STOPS = pal("#02010c", "#06042a", "#0c0c52", "#18207e", "#2c2c9c", "#4a38b4", "#5a74e0")


def vortex_layer(count, grow, depth, glow, keep=None, vs=0.28, swirl_seed=0.0):
    a = rng.uniform(0, 6.283, count)
    r = np.sqrt(rng.uniform(0, 1, count)) * grow
    x, z = np.cos(a) * r * PA, np.sin(a) * r * PB
    twist = a * 1.0 + np.log(r + 0.16) * 5.2
    wx, wz = np.cos(twist) * (r * 5), np.sin(twist) * (r * 5)
    band = noise(wx * 0.9, r * 11, wz * 0.9, 1.0, 90 + swirl_seed) * 0.75 + noise(wx * 2.4, r * 27, wz * 2.4, 1.0, 91 + swirl_seed) * 0.4
    v = np.clip(band * 0.75 + 0.42 + (r - 0.55) * 0.35 - np.clip(0.34 - r, 0, 1) * 1.3 - np.clip(r - 0.9, 0, 1) * 1.6, 0, 1)
    y = depth + 7.0 * np.maximum(0, 1 - r) ** 2 - 3.0 - band * 1.6
    p = np.stack([x, y, z], 1) + PC
    m = np.ones(count, bool) if keep is None else keep(r, v)
    p = p[m].astype(np.float32)
    add(p, np.broadcast_to([0, -1.0, 0], p.shape).astype(np.float32), ramp(STOPS, v[m]), vs, glow=glow, cull=False)


vortex_layer(520000, 1.0, 0.0, 1.0)
vortex_layer(120000, 1.07, -1.4, 1.5, keep=lambda r, v: (r > 0.9) & (rng.random(len(r)) < np.clip((1.07 - r) * 5, 0, 1) * (0.25 + v)), swirl_seed=4)
for _ in range(260):  # stars within
    a, r = rng.uniform(0, 6.283), math.sqrt(rng.uniform(0, 1)) * 0.8
    put(bloom, (math.cos(a) * r * PA, -6.0, PC[2] + math.sin(a) * r * PB), float(rng.uniform(0.12, 0.34)), 0.0)
for _ in range(500):  # sparks drawn round its rim
    a, r = rng.uniform(0, 6.283), rng.uniform(1.0, 1.22)
    put(bloom, (math.cos(a) * r * PA, rng.uniform(-5, 3), PC[2] + math.sin(a) * r * PB), float(rng.uniform(0.1, 0.3)), 0.0)


# --- into Blender ------------------------------------------------------------------------------------------
flush(False)
flush(True)
print("faces", TOTAL[0], "objects", len(bpy.context.collection.objects), flush=True)

scene.render.film_transparent = False
scene.cycles.samples = SAMPLES
nt = scene.world.node_tree
bg = nt.nodes["Background"]
tc = nt.nodes.new("ShaderNodeTexCoord")
sep = nt.nodes.new("ShaderNodeSeparateXYZ")
sky = nt.nodes.new("ShaderNodeValToRGB")
nt.links.new(tc.outputs["Generated"], sep.inputs[0])
nt.links.new(sep.outputs["Z"], sky.inputs[0])
els = sky.color_ramp.elements
els[0].position, els[0].color = 0.0, (*srgb("#9fd2c0"), 1)
els[1].position, els[1].color = 0.4, (*srgb("#3c6c78"), 1)
mid = els.new(0.08)
mid.color = (*srgb("#bfe6d2"), 1)
nt.links.new(sky.outputs[0], bg.inputs["Color"])
bg.inputs["Strength"].default_value = 0.9


def light(kind, energy, color, loc=(0, 0, 0), rot=(0, 0, 0), size=1.0):
    ld = bpy.data.lights.new(kind, kind)
    ld.energy = energy
    ld.color = color
    if kind == "SUN":
        ld.angle = 0.06
    else:
        ld.shadow_soft_size = size
    ob = bpy.data.objects.new(kind, ld)
    ob.location = loc
    ob.rotation_euler = rot
    scene.collection.objects.link(ob)


light("SUN", 5.0, (1.0, 0.9, 0.62), rot=(math.radians(42), math.radians(-40), 0))  # warm sun, upper left
light("SUN", 0.8, (0.5, 0.85, 1.0), rot=(math.radians(68), math.radians(52), 0))
light("SUN", 2.2, (0.75, 0.95, 0.85), rot=(math.radians(-50), math.radians(12), 0))  # back light: rims the leaves and bark
light("POINT", 45000, (0.34, 0.34, 1.0), loc=(0, -22, 46), size=16)  # the vortex's own light
light("POINT", 9000, (0.4, 0.7, 1.0), loc=(0, -60, 18), size=10)

cam = bpy.data.cameras.new("cam")
cam.sensor_fit = "VERTICAL"
cam.sensor_height = 32.0
cam.lens = F_PX * 32.0 / 1920.0
cam.shift_y = (HORIZON - 960.0) / 1920.0
cam.clip_end = 9000.0
co = bpy.data.objects.new("cam", cam)
co.location = (0, -D, CAM_H)
co.rotation_euler = (math.radians(90), 0, 0)
scene.collection.objects.link(co)
scene.camera = co
scene.render.resolution_x, scene.render.resolution_y = 1080, 1920
scene.render.filter_size = 1.1
scene.cycles.transparent_max_bounces = 8
scene.render.filepath = OUT
bpy.ops.render.render(write_still=True)
print("saved", OUT)
