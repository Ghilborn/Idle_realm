"""The owner's treasure chest, cut open along the gap under its lid (the owner, 2026-12-26: "I had a chest already too, not sure if you can make
mine open"). The outside is his, untouched; new are the lining of boards, the rims and a plate behind the hasp. Lid and hasp turn about the hinges.
build() gives bake.py the dense parts and the light mesh; the lid lies 3 units to the side for the baking, already open, so each side gets its own light.
poses() then makes the two meshes of the game from the light one: chest_shut (without what nobody sees) and chest_open."""
import math, os, subprocess, tempfile
import bpy, bmesh
import numpy as np
from mathutils import Matrix
import shapes
from shapes import at, plank, put, low, unit

REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..'))
SRC = '3d assets/Google Colab Assets/Outputs/Misc/Treasure Chest.glb'
LONG, SEAM = .95, .417
HINGE, SWING = (0, .283, SEAM), math.radians(-106)
X, Y0, Y1 = .425, -.240, .255  # the inside
OPEN = Matrix.Translation(HINGE) @ Matrix.Rotation(SWING, 4, 'X') @ Matrix.Translation([-a for a in HINGE])
ASIDE = Matrix.Translation((3, 0, 0)) @ OPEN
VAULT = [(Y0, SEAM), (Y0, .468), (-.207, .510), (-.155, .536), (-.085, .559), (.004, .567), (.090, .560), (.166, .537), (.223, .505), (Y1, .466), (Y1, SEAM)]
BODY, LID, BODY_IN, LID_IN = range(4)


def owners():
    """His model, its front to -y, on the ground, as long as in models.json."""
    path = os.path.join(REPO, SRC)
    if not os.path.exists(path):  # (a clone without the heavy sources)
        path = os.path.join(tempfile.mkdtemp(), 'chest.glb')
        with open(path, 'wb') as f:
            subprocess.run(['git', '-C', REPO, 'show', 'HEAD:' + SRC], stdout=f, check=True)
    bpy.ops.import_scene.gltf(filepath=path)
    o = [o for o in bpy.context.scene.objects if o.type == 'MESH'][0]
    o.data.transform(o.matrix_world)
    o.parent, o.matrix_world = None, Matrix()
    o.data.transform(Matrix.Rotation(math.radians(-90), 4, 'Z'))
    v = np.array([p.co for p in o.data.vertices])
    a, b = v.min(0), v.max(0)
    k = LONG / (b[0] - a[0])
    o.data.transform(Matrix.Scale(k, 4) @ Matrix.Translation((-(a[0] + b[0]) / 2, -(a[1] + b[1]) / 2, -a[2])))
    m = o.data.materials[0]
    t, p = m.node_tree, next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
    for n in ('Metallic', 'Alpha', 'Roughness'):
        for l in list(p.inputs[n].links):
            t.links.remove(l)
    p.inputs['Metallic'].default_value, p.inputs['Alpha'].default_value = 0, 1
    hsv, step = t.nodes.new('ShaderNodeSeparateColor'), t.nodes.new('ShaderNodeMapRange')  # grey is iron and a little smoother than the boards
    hsv.mode = 'HSV'
    t.links.new(p.inputs['Base Color'].links[0].from_socket, hsv.inputs[0])
    t.links.new(hsv.outputs[1], step.inputs['Value'])
    for n, q in (('From Min', .18), ('From Max', .42), ('To Min', .50), ('To Max', .76)):
        step.inputs[n].default_value = q
    t.links.new(step.outputs[0], p.inputs['Roughness'])
    return o


def part(o, lid):
    """What belongs to the lid, or the rest. The hasp hangs below the gap but goes with the lid; its staple and the lock stay."""
    c = o.copy()
    c.data = o.data.copy()
    bpy.context.scene.collection.objects.link(c)
    bm = bmesh.new()
    bm.from_mesh(c.data)
    bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=1e-5)
    hinge = lambda p: p.y > .2835 + (.006 if p.z > SEAM else .003) and .188 < abs(p.x) < .345 and p.z < .452 and p.y > .291
    near = [f for f in bm.faces if not hinge(f.calc_center_median())]
    bmesh.ops.bisect_plane(bm, geom=list({v for f in near for v in f.verts}) + list({e for f in near for e in f.edges}) + near, plane_co=(0, 0, SEAM), plane_no=(0, 0, 1))
    gone = []
    for f in bm.faces:
        p = f.calc_center_median()
        hasp = abs(p.x) < .0395 and .3265 < p.z < SEAM + .001 and (-.2925 < p.y < -.2712)
        if (hasp or (p.z > SEAM and not hinge(p))) != lid:
            gone.append(f)
    bmesh.ops.delete(bm, geom=gone, context='FACES')
    bm.to_mesh(c.data)
    bm.free()
    return c


def rim(o, up):
    """Closes the wall between his skin and the lining, along the cut. -> points, faces"""
    bm = bmesh.new()
    bm.from_mesh(o.data)
    v, f = [], []
    for e in bm.edges:
        a, b = (p.co for p in e.verts)
        if not e.is_boundary or max(abs(a.z - SEAM), abs(b.z - SEAM)) > 1e-4 or max(abs(a.x), abs(b.x)) > .470 or not -.279 < min(a.y, b.y) <= max(a.y, b.y) < .2915:
            continue
        q = [(p.x, p.y, SEAM) for p in (a, b)] + [(float(np.clip(p.x, -X, X)), float(np.clip(p.y, Y0, Y1)), SEAM) for p in (b, a)]
        n = np.cross(np.subtract(q[2], q[0]), np.subtract(q[3], q[1]))[2]
        if abs(n) < 1e-9:
            continue
        f.append([len(v) + i for i in ((0, 1, 2, 3) if (n > 0) == up else (3, 2, 1, 0))])
        v += q
    bm.free()
    return np.array(v), f


def thin(o, tris):
    c = o.copy()
    c.data = o.data.copy()
    bpy.context.scene.collection.objects.link(c)
    bpy.context.view_layer.objects.active = c
    for _ in range(2):
        have = sum(p.loop_total - 2 for p in c.data.polygons)
        if have > tris:
            m = c.modifiers.new('d', 'DECIMATE')
            m.ratio = tris / have
            bpy.ops.object.modifier_apply(modifier='d')
    return c


def lining_body():
    K = dict(kind='wood_in', wear=.4, chips=.1, split=.3, segs=1, r=.0025)
    t = .012
    n, z0, z1 = 3, .062, SEAM - .001
    for i in range(n):
        h = (z1 - z0) / n
        z = z0 + h * (i + .5)
        for y, s in ((Y0 - t / 2, 1), (Y1 + t / 2, -1)):
            plank((-X - .01, y, z), (X + .01, y, z), h - .003, t, up=(0, s, 0), tone=shapes.rnd(.3), age=.12, bend=(0, 0), **K)
        for x, s in ((-X - t / 2, 1), (X + t / 2, -1)):
            plank((x, Y0 - .01, z), (x, Y1 + .01, z), h - .003, t, up=(s, 0, 0), tone=shapes.rnd(.3), age=.12, bend=(0, 0), **K)
    plank((-X - .022, .2685, SEAM - .008), (X + .022, .2685, SEAM - .008), .027, .012, tone=.1, age=.25, bend=(0, 0), **K)  # under the hinges
    n = 4
    for i in range(n):
        w = (Y1 - Y0) / n
        plank((-X - .005, Y0 + w * (i + .5), .056), (X + .005, Y0 + w * (i + .5), .056), w - .004, t, tone=-.1 + shapes.rnd(.3), age=.2, bend=(0, 0), **K)
    plank((-.044, -.2665, .368), (.044, -.2665, .368), .088, .012, up=(0, -1, 0), kind='plate', wear=.6, chips=.1, split=0, segs=1, r=.003, bend=(0, 0))  # behind the hasp


def lining_lid():
    K = dict(kind='wood_in', wear=.4, chips=.1, split=.3, segs=1, r=.0025, age=.12, bend=(0, 0))
    t = .012
    for a, b in zip(VAULT, VAULT[1:]):
        a, b = np.array(a), np.array(b)
        d = unit(b - a)
        n = np.array((d[1], -d[0]))  # inwards
        m = (a + b) / 2 - n * t / 2
        plank((-X - .01, *m), (X + .01, *m), float(np.linalg.norm(b - a)) - .001, t, up=(0, *n), tone=shapes.rnd(.35), **K)
    plank((-X - .022, .2685, SEAM + .008), (X + .022, .2685, SEAM + .008), .027, .012, up=(0, 0, -1), tone=.1, **K)
    ys = np.linspace(Y0, Y1, 60)
    top = np.interp(ys, [p[0] for p in VAULT[1:-1]], [p[1] for p in VAULT[1:-1]])
    u = np.linspace(0, 1, 24)
    for s in (-1, 1):
        g = np.array([(s * X, y, SEAM + (h - SEAM) * k) for y, h in zip(ys, top) for k in u])
        groove = np.exp(-((g[:, 2] - .490) / .0022) ** 2) * .004  # two boards
        g[:, 0] += s * groove
        put('wood_in', g, shapes.grid(60, 24, flip=s < 0), np.stack([g[:, 1], g[:, 2] * 1.0 + s, g[:, 0] * 0 + .01], 1), (.05 * s, .12, 0, .4))
        c = np.array([(s * X, *p) for p in VAULT])
        low(c, [list(range(len(c)))[::-1 if s < 0 else 1]])
    plank((-.034, -.2805, .374), (.034, -.2805, .374), .092, .008, up=(0, -1, 0), kind='plate', wear=.6, chips=.1, split=0, segs=1, r=.002, bend=(0, 0))  # the hasp's back


def build(mesh, join, paint, spec):
    shapes.reset(spec.get('seed', 1))
    shapes.STEP[0] = spec.get('step', .008)
    o = owners()
    his, los = [], []
    skin = {}
    for lid in (False, True):
        hi = part(o, lid)
        lo = thin(hi, spec['tris'][lid])
        there = ASIDE if lid else Matrix()
        first = len(shapes.LO)
        m = np.array(there)
        with at(m[:3, 3], m[:3, :3]):
            v, f = rim(hi, not lid)
            put('wood_in', v, f, v * (1, 1, 0) + (0, .3, .02), (.15, .25, .0, .6))
            v, f = rim(lo, not lid)
            low(v, f)
            (lining_lid if lid else lining_body)()
        for q in (hi, lo):
            q.data.transform(there)
            q.data.polygons.foreach_set('use_smooth', np.ones(len(q.data.polygons), bool))
        his.append(hi)
        lo.data.materials.clear()
        v, f, s = join(shapes.LO[first:])
        los += [(lo, LID if lid else BODY), (mesh('in', v, f, s), LID_IN if lid else BODY_IN)]
    bpy.data.objects.remove(o)
    for q, k in los:
        while q.data.uv_layers:
            q.data.uv_layers.remove(q.data.uv_layers[0])
        q.data.attributes.new('side', 'INT', 'FACE').data.foreach_set('value', np.full(len(q.data.polygons), k, np.int32))
    bpy.ops.object.select_all(action='DESELECT')
    for q, _ in los:
        q.select_set(True)
    bpy.context.view_layer.objects.active = los[0][0]
    bpy.ops.object.join()
    return his, los[0][0]


def poses(lo):
    """{name: object}: the two chests of the game."""
    out = {}
    for name, back in (('chest_shut', OPEN.inverted() @ Matrix.Translation((-3, 0, 0))), ('chest_open', Matrix.Translation((-3, 0, 0)))):
        o = lo.copy()
        o.data = lo.data.copy()
        o.name = o.data.name = name
        bpy.context.scene.collection.objects.link(o)
        bm = bmesh.new()
        bm.from_mesh(o.data)
        side = bm.faces.layers.int['side']
        if name == 'chest_shut':
            bmesh.ops.delete(bm, geom=[f for f in bm.faces if f[side] in (BODY_IN, LID_IN)], context='FACES')
        for v in {v for f in bm.faces if f[side] in (LID, LID_IN) for v in f.verts}:
            v.co = back @ v.co
        bm.normal_update()
        bm.to_mesh(o.data)
        bm.free()
        out[name] = o
    return out
