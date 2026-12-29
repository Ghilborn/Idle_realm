"""The crops of the fields as pictures of whole plants, seen as the game's camera sees them (it never turns): Crops3D stands them on the fields.

  blender -b --python tools/world3d/fine/wheat.py -- [--spp=48]

Sixteen tiles of 256 x 512, four to a row: eight tufts of wheat (stalks, dry leaves, ears of single grains with their beards), four plants of maize, four cabbages. Each shows 0.70 x 1.40 units of the picture's plane, its foot 0.12 over the lower edge.
Writes assets/world3d/crops/wheat.png (colour x how open it lies, and what is there) and wheat_nrm.png (how it faces in the world, red = x, green = up, blue = z)."""
import bpy, math, os, sys
import numpy as np
O = dict((a[2:].split('=') + ['1'])[:2] for a in sys.argv if a.startswith('--') and '=' in a)
REPO = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..')
OUT, TMP = os.path.join(REPO, 'assets/world3d/crops'), os.path.join(REPO, 'build/world3d/crops')
W, H, WIDE, FOOT = 256, 512, .70, .12
EYE, RIGHT, UP = np.array([.6123724, -.6123724, .5]), np.array([.7071068, .7071068, 0]), np.array([-.3535534, .3535534, .8660254])
bpy.ops.wm.read_factory_settings(use_empty=True)
S = bpy.context.scene
G = np.random.default_rng(5)
V, F, C, N = [], [], [], [0]


def srgb(h):
    c = np.array([int(h[i:i + 2], 16) for i in (1, 3, 5)]) / 255
    return np.where(c <= .04045, c / 12.92, ((c + .055) / 1.055) ** 2.4)


DEEP, STRAW, GOLD, PALE = (srgb(c) for c in ('#7a4f1c', '#b98a3c', '#c98724', '#f3cf78'))


def add(v, f, c):
    V.append(v), C.append(np.broadcast_to(c, v.shape))
    F.extend([[i + N[0] for i in q] for q in f])
    N[0] += len(v)


def unit(v):
    return v / max(np.linalg.norm(v), 1e-9)


def frame(d):
    a = unit(np.cross(d, (0, 0, 1.) if abs(d[2]) < .95 else (1., 0, 0)))
    return a, np.cross(d, a)


def tube(p, r, c0, c1, sides=6):
    n = len(p)
    r = np.broadcast_to(r, n)
    v, c = [], []
    for i in range(n):
        a, b = frame(unit(p[min(i + 1, n - 1)] - p[max(i - 1, 0)]))
        for k in range(sides):
            t = k * math.tau / sides
            v.append(p[i] + (a * math.cos(t) + b * math.sin(t)) * r[i])
            c.append(c0 + (c1 - c0) * i / (n - 1))
    add(np.array(v), [(i * sides + k, i * sides + (k + 1) % sides, (i + 1) * sides + (k + 1) % sides, (i + 1) * sides + k) for i in range(n - 1) for k in range(sides)], np.array(c))


def ribbon(p, wide, c0, c1, fold=.35):
    n = len(p)
    v, c = [], []
    for i in range(n):
        d = unit(p[min(i + 1, n - 1)] - p[max(i - 1, 0)])
        a, b = frame(d)
        w = wide * math.sin(math.pi * min(1, .25 + .75 * i / (n - 1))) ** .7 + .0006
        for s in (-1, 0, 1):
            v.append(p[i] + a * s * w + b * abs(s) * w * fold)
            c.append((c0 + (c1 - c0) * i / (n - 1)) * (.80 if s == 0 else 1.0))
    add(np.array(v), [(i * 3 + k, i * 3 + k + 1, i * 3 + k + 4, i * 3 + k + 3) for i in range(n - 1) for k in range(2)], np.array(c))


def grain(at, d, long, thick, c):
    a, b = frame(d)
    v, f, k, R = [], [], 7, 6
    for i in range(R + 1):
        t = i / R
        r = thick * math.sin(math.pi * min(.985, .06 + .94 * t ** .8)) ** .75
        for j in range(k):
            q = j * math.tau / k
            v.append(at + d * long * t + (a * math.cos(q) + b * math.sin(q)) * r)
            if i < R:
                f.append((i * k + j, i * k + (j + 1) % k, (i + 1) * k + (j + 1) % k, (i + 1) * k + j))
    t = np.repeat(np.arange(R + 1) / R, k)[:, None]
    add(np.array(v), f, c * (.62 + .38 * np.clip(t * 2.2, 0, 1)) + (PALE - c) * .55 * t ** 2)


def ear(at, d, bow, long, ripe):
    """Grains in four files up the ear, each overlapping the next, every one with a beard."""
    p, way, levels = at.copy(), d.copy(), 11
    a, _ = frame(d)
    turn = G.uniform(0, math.pi)
    for i in range(levels):
        t = i / (levels - 1)
        way = unit(way + bow * .055)
        a = unit(a - way * (a @ way))
        b = np.cross(way, a)
        full = (.72 + .28 * math.sin(math.pi * min(1, t * 1.15 + .12))) * (1 if i < levels - 1 else .8)
        for j in range(4):
            q = turn + j * math.pi / 2 + (i % 2) * math.pi / 4
            side = a * math.cos(q) + b * math.sin(q)
            c = GOLD + (PALE - GOLD) * np.clip(ripe + G.normal(0, .13), 0, .85)
            e = unit(way + side * (.42 - .22 * t))
            grain(p + side * .0075, e, .040 * full, .0098 * full, c)
            if j % 2 == i % 2:
                tip = p + side * .0075 + e * .038 * full
                w = unit(e + way * .9 + G.normal(0, .06, 3))
                L = G.uniform(.07, .12) * (1.1 - .3 * t)
                tube(np.stack([tip, tip + w * L * .5, tip + unit(w + bow * .10 + side * .1) * L]), np.array([.0021, .0017, .0009]), GOLD * .8 + PALE * .2, PALE * .9, 4)
        p = p + way * long / levels


def wheat(n):
    lean = G.normal(0, .03, 2)
    for k in range(n):
        s = (k + .5) / n * 2 - 1
        foot = RIGHT * (s * .215 + G.normal(0, .015)) + np.array([EYE[0], EYE[1], 0]) / .866 * G.uniform(-.10, .10)
        high = (G.uniform(.76, .93) if k % 3 else G.uniform(.62, .78)) * (1 - .05 * s * s)
        a = G.uniform(0, math.tau)
        out = np.array([math.cos(a) * .04 + lean[0], math.sin(a) * .04 + lean[1], 0]) + RIGHT * s * .015
        t = np.linspace(0, 1, 9)[:, None]
        p = foot + out * t ** 2 + np.array([0, 0, 1.]) * (high - .17) * t
        c = STRAW * G.uniform(.85, 1.1)
        tube(p, np.linspace(.0062, .0042, 9), c * .75, c)
        for z in (.32, .62):
            grain(p[int(z * 8)] - (0, 0, .006), np.array([0, 0, 1.]), .013, .0078, DEEP * 1.2)
        nod = unit(out * (1, 1, 0) + G.normal(0, .02, 3) * (1, 1, 0))
        ear(p[-1], unit(p[-1] - p[-2] + nod * .02), nod - np.array([0, 0, .55]) * G.uniform(0, .7), G.uniform(.150, .190), G.uniform(.10, .60))
        for _ in range(G.integers(1, 3)):
            z, b = G.uniform(.25, .72), G.uniform(0, math.tau)
            w, L = np.array([math.cos(b), math.sin(b), 0]), G.uniform(.14, .24)
            q = np.linspace(0, 1, 8)[:, None]
            ribbon(foot + out * z ** 2 + (0, 0, z * (high - .17)) + w * L * q * .75 + np.array([0, 0, 1.]) * L * (q * 1.0 - 1.25 * q ** 2), .0085, STRAW * .9, PALE * .85)


LEAF, FRESH, RIB, SILK, COB = (srgb(c) for c in ('#3f6b22', '#86ab3a', '#c3cf7c', '#a8683a', '#e8c65a'))
HEAD, HEART, OUTER, VEIN = (srgb(c) for c in ('#9dbb72', '#d3dfa0', '#4f7f58', '#c5d6a6'))


def patch(p, side, n, half, c0, c1, rib, wave=0., cup=0., seed=0.):
    """A leaf along `p`: seven points wide, with a pale rib, its rims in waves and turned up."""
    m = len(p)
    v, c = [], []
    for i in range(m):
        t = i / (m - 1)
        for j in range(7):
            s = j / 3 - 1
            h = cup * s * s + wave * abs(s) ** 2 * math.sin(t * 15 + seed + s * 2.2)
            v.append(p[i] + side * s * half[i] + n[i] * h * (half.max() + .01))
            k = c0 + (c1 - c0) * (t * .6 + .4 * abs(s))
            c.append(k + (rib - k) * (max(0, 1 - abs(s) * 5) * .75 * (1 - .5 * t)) + (rib - k) * .22 * (.5 + .5 * math.sin(t * 34 - abs(s) * 7)) * (cup > .1))
    add(np.array(v), [(i * 7 + j, i * 7 + j + 1, i * 7 + j + 8, i * 7 + j + 7) for i in range(m - 1) for j in range(6)], np.clip(np.array(c), 0, 1))


def maize():
    high, turn = G.uniform(1.04, 1.16), G.uniform(0, math.pi)
    lean = np.array([*G.normal(0, .025, 2), 0])
    t = np.linspace(0, 1, 14)[:, None]
    p = lean * t ** 2 + np.array([0, 0, 1.]) * high * t
    tube(p, np.linspace(.0165, .006, 14), LEAF * 1.1, FRESH, 8)
    n = 11
    for i in range(n):
        z = .06 + .84 * i / (n - 1)
        a = turn + i * math.pi + G.normal(0, .35)
        w, L = np.array([math.cos(a), math.sin(a), 0]), G.uniform(.36, .46) * (.62 + .75 * math.sin(math.pi * min(1, z * .9 + .15))) * .92
        q = np.linspace(0, 1, 15)
        rise, drop = G.uniform(.75, 1.0), G.uniform(.95, 1.45)
        line = (lean * z ** 2 + (0, 0, z * high))[None] + w[None] * (L * (q * .80 - .12 * q ** 3))[:, None] + np.array([0, 0, 1.])[None] * (L * (q * rise - drop * q ** 2.1))[:, None]
        side = np.array([-w[1], w[0], 0])
        d = np.gradient(line, axis=0)
        up = np.array([unit(np.cross(side, k)) * -1 for k in d])
        up *= np.sign(up[:, 2:3] + 1e-6)
        half = .030 * np.minimum(1, (q * 6 + .45)) * (1 - q ** 2.6) + .0008
        old = i < 2
        patch(line, side, up, half, DEEP * 1.5 if old else LEAF * G.uniform(.85, 1.1), STRAW if old else FRESH * G.uniform(.8, 1.05), RIB, .22, .55, i * 1.7)
    for k in range(G.integers(1, 3)):  # its cobs, in their husks, with silk
        z, a = .40 + .13 * k, turn + k * math.pi + .5
        w = np.array([math.cos(a), math.sin(a), 0])
        d, at_ = unit(w * .38 + (0, 0, 1.)), w * .018 + (0, 0, z * high)
        t = np.linspace(0, 1, 10)[:, None]
        tube(at_ + d * .19 * t, .029 * np.sin(np.pi * np.clip(t[:, 0] * .86 + .12, 0, 1)) ** .7, FRESH * .8, RIB, 9)
        tube(at_ + d * (.135 + .065 * t), .020 * np.sin(np.pi * np.clip(t[:, 0] * .8 + .2, 0, 1)) ** .6, COB, COB, 8)
        for _ in range(12):
            f = unit(d + G.normal(0, .5, 3))
            tube(at_ + d * .19 + np.array([f * .05 * s + np.array([0, 0, -.06]) * s * s for s in (0, .4, .7, 1)]), .0022, SILK, SILK * .6, 3)
    for k in range(9):  # the tassel
        a, o = k * 2.4, 0 if k == 0 else G.uniform(.35, .75)
        w = np.array([math.cos(a) * o, math.sin(a) * o, 1])
        L, s = G.uniform(.13, .19), np.linspace(0, 1, 7)[:, None]
        line = p[-1] + w * L * s + np.array([0, 0, -.06]) * o * s ** 2
        tube(line, .0026, STRAW, PALE, 4)
        for i in range(1, 7):
            for e in (-1, 1):
                grain(line[i], unit(w + np.array([-w[1], w[0], 0]) * e + G.normal(0, .3, 3)), .016, .0042, PALE * .9)


def cabbage():
    big, turn = G.uniform(.92, 1.08), G.uniform(0, 6)
    for ring, (many, L, wide, tilt, c0, c1) in enumerate([(7, .200, .088, .28, OUTER * .72, OUTER), (6, .172, .086, .62, OUTER, HEAD * .82), (5, .145, .080, 1.02, HEAD * .8, HEAD)]):
        for k in range(many):
            a = turn + ring * .5 + k * math.tau / many + G.normal(0, .10)
            w, side = np.array([math.cos(a), math.sin(a), 0]), np.array([-math.sin(a), math.cos(a), 0])
            q, tl = np.linspace(0, 1, 13), tilt + G.normal(0, .07)
            ang = tl + (.55 - 1.15 * q) * (1.0 if ring < 2 else -.75)
            line = np.cumsum(np.stack([np.cos(ang), np.sin(ang)], 1) * (L * big / 12), 0)
            p = w[None] * (line[:, :1] + .012) + np.array([0, 0, 1.])[None] * (line[:, 1:] + .012)
            n = -w[None] * np.sin(ang)[:, None] + np.array([0, 0, 1.])[None] * np.cos(ang)[:, None]
            half = wide * big * np.sin(np.pi * np.clip(.10 + .84 * q ** .85, 0, 1)) ** .62
            patch(p, side, n, half, c0 * G.uniform(.9, 1.1), c1 * G.uniform(.92, 1.1), VEIN, .17, .42, a * 3)
    R, K = 14, 22  # the head: leaves closed over each other
    v, f, c = [], [], []
    for i in range(R + 1):
        th = math.pi * .72 * i / R
        for j in range(K):
            ph = j * math.tau / K
            seam = abs(math.sin(ph * 1.5 + turn + 1.1 * th + .5 * math.sin(th * 3)))
            rr = .082 * big * (1 + .035 * seam ** .5 - .05 * (seam < .12))
            v.append(np.array([math.sin(th) * math.cos(ph), math.sin(th) * math.sin(ph), math.cos(th) * .86]) * rr + (0, 0, .092 * big))
            vein = (.5 + .5 * math.sin(ph * 9 + 2 * math.sin(th * 5))) ** 6
            c.append((HEAD + (HEART - HEAD) * (1 - i / R) ** 1.3) * (.72 + .28 * min(1, seam * 3)) + (VEIN - HEAD) * .35 * vein)
            if i < R:
                f.append((i * K + j, (i + 1) * K + j, (i + 1) * K + (j + 1) % K, i * K + (j + 1) % K))
    add(np.array(v), f, np.clip(np.array(c), 0, 1))


def matter(facing):
    m = bpy.data.materials.new('m')
    m.use_nodes = True
    t = m.node_tree
    t.nodes.clear()
    out, e = t.nodes.new('ShaderNodeOutputMaterial'), t.nodes.new('ShaderNodeEmission')
    t.links.new(e.outputs[0], out.inputs[0])
    if facing:
        g, a, b = t.nodes.new('ShaderNodeNewGeometry'), t.nodes.new('ShaderNodeVectorMath'), t.nodes.new('ShaderNodeVectorMath')
        a.operation = b.operation = 'MULTIPLY_ADD'
        a.inputs[1].default_value, a.inputs[2].default_value = (.5,) * 3, (.5,) * 3
        t.links.new(g.outputs['Normal'], a.inputs[0])
        t.links.new(a.outputs[0], e.inputs[0])
    else:
        c, o, x = t.nodes.new('ShaderNodeVertexColor'), t.nodes.new('ShaderNodeAmbientOcclusion'), t.nodes.new('ShaderNodeMix')
        c.layer_name, o.samples, o.inputs['Distance'].default_value = 'c', 8, .10
        x.data_type, x.blend_type = 'RGBA', 'MULTIPLY'
        x.inputs['Factor'].default_value = 1
        p = t.nodes.new('ShaderNodeMath')
        p.operation, p.inputs[1].default_value = 'POWER', 1.25
        t.links.new(o.outputs['AO'], p.inputs[0])
        t.links.new(c.outputs[0], x.inputs[6]), t.links.new(p.outputs[0], x.inputs[7]), t.links.new(x.outputs[2], e.inputs[0])
    return m


S.render.engine = 'CYCLES'
S.cycles.samples, S.cycles.use_denoising = int(O.get('spp', 48)), False
S.render.film_transparent = True
S.view_settings.view_transform = 'Raw'
S.render.image_settings.file_format, S.render.image_settings.color_mode, S.render.image_settings.color_depth = 'OPEN_EXR', 'RGBA', '32'
S.render.resolution_x, S.render.resolution_y = W * 2, H * 2
cam = bpy.data.objects.new('c', bpy.data.cameras.new('c'))
S.collection.objects.link(cam)
S.camera = cam
cam.data.type, cam.data.ortho_scale, cam.data.sensor_fit = 'ORTHO', WIDE, 'HORIZONTAL'
from mathutils import Matrix
high = WIDE * H / W
at = EYE * 5 + UP * (high / 2 - FOOT)
cam.matrix_world = Matrix([[RIGHT[i], UP[i], EYE[i], at[i]] for i in range(3)] + [[0, 0, 0, 1]])
MAT = [matter(False), matter(True)]


def picture(name, m, ob):
    ob.data.materials.clear()
    ob.data.materials.append(MAT[m])
    S.render.filepath = os.path.join(TMP, name + '.exr')
    bpy.ops.render.render(write_still=True)
    im = bpy.data.images.load(S.render.filepath)
    a = np.array(im.pixels[:], np.float32).reshape(H * 2, W * 2, 4)
    bpy.data.images.remove(im)
    return a.reshape(H, 2, W, 2, 4).mean((1, 3))  # (its colours are multiplied by what is there)


def spread(rgb, a):
    """Colour also where nothing is, so that small copies of the picture get no dark rim."""
    c, w = rgb * a[..., None], a.copy()
    out, got = np.where(a[..., None] > .02, rgb, 0), a > .02
    for _ in range(9):
        k = 2 ** (_ // 3 + 1)
        for ax in (0, 1):
            c = sum(np.roll(c, s, ax) for s in (-k, 0, k)) / 3
            w = sum(np.roll(w, s, ax) for s in (-k, 0, k)) / 3
        new = ~got & (w > 1e-5)
        out[new] = (c / np.maximum(w, 1e-9)[..., None])[new]
        got |= new
    out[~got] = rgb[a > .5].mean(0)
    return out


ROWS = 4
colour, normal = np.zeros((H * ROWS, W * 4, 4), np.float32), np.zeros((H * ROWS, W * 4, 4), np.float32)
for i in range(ROWS * 4):
    G = np.random.default_rng(40 + i)
    V.clear(), F.clear(), C.clear()
    N[0] = 0
    wheat(16) if i < 8 else maize() if i < 12 else cabbage()
    me = bpy.data.meshes.new('t')
    me.from_pydata(np.concatenate(V).tolist(), [], F)
    k = me.color_attributes.new('c', 'FLOAT_COLOR', 'POINT')
    k.data.foreach_set('color', np.concatenate([np.concatenate(C), np.ones((N[0], 1))], 1).astype(np.float32).ravel())
    me.shade_smooth()
    ob = bpy.data.objects.new('t', me)
    S.collection.objects.link(ob)
    a, b = picture('c%d' % i, 0, ob), picture('n%d' % i, 1, ob)
    bpy.data.objects.remove(ob)
    y, x = (ROWS - 1 - i // 4) * H, i % 4 * W  # (rows are counted from below here)
    al = np.clip(a[..., 3], 0, 1)
    rgb = spread(a[..., :3] / np.maximum(al, 1e-4)[..., None], al)
    rgb = np.where(rgb <= .0031308, rgb * 12.92, 1.055 * np.maximum(rgb, 1e-9) ** (1 / 2.4) - .055)
    colour[y:y + H, x:x + W] = np.concatenate([rgb, al[..., None]], 2)
    n = b[..., :3] / np.maximum(b[..., 3:], 1e-4) * 2 - 1
    n = spread(np.stack([n[..., 0], n[..., 2], -n[..., 1]], 2) * .5 + .5, al)
    normal[y:y + H, x:x + W] = np.concatenate([n, np.ones((H, W, 1))], 2)
    print('TUFT', i, len(F), 'faces', '%.0f%% covered' % (al.mean() * 100), flush=True)
S.render.image_settings.file_format = 'PNG'
for name, px in (('wheat', colour), ('wheat_nrm', normal)):
    im = bpy.data.images.new(name, W * 4, H * ROWS, alpha=True, float_buffer=False)
    im.alpha_mode = 'CHANNEL_PACKED'
    im.pixels.foreach_set(np.clip(px, 0, 1).astype(np.float32).ravel())
    im.filepath_raw, im.file_format = os.path.join(OUT, name + '.png'), 'PNG'
    im.save()
print('WHEAT OK', flush=True)
