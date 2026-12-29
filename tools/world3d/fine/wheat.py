"""Ripe wheat as pictures of whole tufts, seen as the game's camera sees them (it never turns): Crops3D stands them on the fields.

  blender -b --python tools/world3d/fine/wheat.py -- [--spp=48]

Eight tiles of 256 x 512, four to a row: six tufts of wheat (stalks, dry leaves, ears of single grains with their beards), and two of what grows at
the edge of a field (long grass, dry blades, a poppy or two). Each shows 0.70 x 1.40 units of the picture's plane, its foot 0.12 over the lower edge.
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
LEAF, FRESH, DRY, POPPY = (srgb(c) for c in ('#3f6a22', '#6f9a34', '#b7a45c', '#c8321c'))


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


def edge(n, poppies):
    for k in range(n):
        s = G.uniform(-1, 1)
        foot = RIGHT * s * .24 + np.array([EYE[0], EYE[1], 0]) / .866 * G.uniform(-.08, .08)
        a = G.uniform(0, math.tau)
        w = np.array([math.cos(a), math.sin(a), 0]) * G.uniform(.03, .16)
        L = (G.uniform(.10, .24) if k % 4 else G.uniform(.26, .44)) * (1 - .55 * abs(s) ** 2)
        t = np.linspace(0, 1, 8)[:, None]
        dry = G.random() < .14
        c = DRY if dry else LEAF + (FRESH - LEAF) * G.random()
        ribbon(foot + w * t ** 2 + np.array([0, 0, 1.]) * L * (t - .28 * t ** 3), G.uniform(.006, .0105), c * .70, c * 1.1)
    for k in range(poppies):
        foot = RIGHT * G.uniform(-.17, .17)
        L = G.uniform(.30, .42)
        t = np.linspace(0, 1, 6)[:, None]
        top = foot + np.array([.03, -.02, 0]) + (0, 0, L)
        tube(foot + np.array([.03, -.02, 0]) * t ** 2 + np.array([0, 0, L]) * t, .0032, LEAF, FRESH, 5)
        for j in range(4):
            q = j * math.pi / 2 + .4
            e = unit(np.array([math.cos(q), math.sin(q), .55]))
            a, b = frame(e)
            v, c = [], []
            for i in range(5):
                for m in range(5):
                    u, x = i / 4, (m - 2) / 2
                    v.append(top + e * .044 * u * (1 - .15 * x * x) + a * x * .030 * math.sin(math.pi * (.18 + .55 * u)) + b * .010 * math.cos(x * 3) * u)
                    c.append(POPPY * (.35 + .75 * u))
            add(np.array(v), [(i * 5 + m, i * 5 + m + 1, i * 5 + m + 6, i * 5 + m + 5) for i in range(4) for m in range(4)], np.array(c))
        grain(top - (0, 0, .002), np.array([0, 0, 1.]), .014, .008, LEAF * .3)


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


colour, normal = np.zeros((H * 2, W * 4, 4), np.float32), np.zeros((H * 2, W * 4, 4), np.float32)
for i in range(int(O.get('tiles', 8))):
    G = np.random.default_rng(40 + i)
    V.clear(), F.clear(), C.clear()
    N[0] = 0
    wheat(16) if i < 6 else edge(64, 3 if i == 7 else 0)
    me = bpy.data.meshes.new('t')
    me.from_pydata(np.concatenate(V).tolist(), [], F)
    k = me.color_attributes.new('c', 'FLOAT_COLOR', 'POINT')
    k.data.foreach_set('color', np.concatenate([np.concatenate(C), np.ones((N[0], 1))], 1).astype(np.float32).ravel())
    me.shade_smooth()
    ob = bpy.data.objects.new('t', me)
    S.collection.objects.link(ob)
    a, b = picture('c%d' % i, 0, ob), picture('n%d' % i, 1, ob)
    bpy.data.objects.remove(ob)
    y, x = (1 - i // 4) * H, i % 4 * W  # (rows are counted from below here)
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
    im = bpy.data.images.new(name, W * 4, H * 2, alpha=True, float_buffer=False)
    im.alpha_mode = 'CHANNEL_PACKED'
    im.pixels.foreach_set(np.clip(px, 0, 1).astype(np.float32).ravel())
    im.filepath_raw, im.file_format = os.path.join(OUT, name + '.png'), 'PNG'
    im.save()
print('WHEAT OK', flush=True)
