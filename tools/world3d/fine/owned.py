"""The owner's models for close up: his shape and his paint, on a light mesh without holes (2026-12-26: "dirt piles, mining cart look low quality").
Thinned straight (model_in.py), a model of many loose skins tears: flaps, holes, wheels with corners. Here one closed skin is laid round all of it
first, what no camera from above can see goes, and only then it is thinned."""
import math, os, subprocess, tempfile
import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree
from shapes import plank

REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..'))
V = lambda *a: np.array(a, float)
HOME = '3d assets/Google Colab Assets/Outputs/'


def fetch(src):
    path = os.path.join(REPO, HOME + src)
    if not os.path.exists(path):  # (a clone without the heavy sources)
        path = os.path.join(tempfile.mkdtemp(), 'model.glb')
        with open(path, 'wb') as f:
            subprocess.run(['git', '-C', REPO, 'show', 'HEAD:' + HOME + src], stdout=f, check=True)
    bpy.ops.import_scene.gltf(filepath=path)
    o = [o for o in bpy.context.scene.objects if o.type == 'MESH'][0]
    o.data.transform(o.matrix_world)
    o.parent, o.matrix_world = None, Matrix()
    m = o.data.materials[0]
    p = next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
    for n in ('Metallic', 'Alpha'):  # (metal has no colour of its own to bake)
        for l in list(p.inputs[n].links):
            m.node_tree.links.remove(l)
    p.inputs['Metallic'].default_value, p.inputs['Alpha'].default_value = 0, 1
    return o


def loose(bm):
    """The faces of a mesh by the piece they hang together in."""
    todo, out = set(bm.verts), []
    while todo:
        part, front = [], [todo.pop()]
        while front:
            v = front.pop()
            part.append(v)
            for e in v.link_edges:
                w = e.other_vert(v)
                if w in todo:
                    todo.remove(w)
                    front.append(w)
        out.append(part)
    return out


def dark(part, uv, paint):
    """How light the paint of a piece is: what the generator left lying about is black."""
    at = [l[uv].uv for v in part for l in v.link_loops[:1]]
    h, w = paint.shape
    return float(np.mean([paint[int(p.y * h) % h, int(p.x * w) % w] for p in at])) if at else 0.0


def tidy(o, spec):
    """Off with the black slab and crumbs that came with it; its real size, on the ground."""
    im = next(n.image for n in o.data.materials[0].node_tree.nodes if n.type == 'TEX_IMAGE' and n.image and n.image.colorspace_settings.name == 'sRGB')
    paint = np.empty(im.size[0] * im.size[1] * 4, np.float32)
    im.pixels.foreach_get(paint)
    paint = paint.reshape(im.size[1], im.size[0], 4)[:, :, :3].mean(2) ** 2.2
    bm = bmesh.new()
    bm.from_mesh(o.data)
    bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=1e-5)
    high = [v.co.z for v in bm.verts]
    lo, tall = min(high), max(high) - min(high)
    if spec.get('cut'):
        bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=(0, 0, lo + spec['cut'] * tall), plane_no=(0, 0, 1), clear_inner=True)
    gone = []
    for part in loose(bm):
        size = [max(v.co[k] for v in part) - min(v.co[k] for v in part) for k in range(3)]
        if max(size) < spec.get('crumb', .02) or max(size) < .4 and dark(part, bm.loops.layers.uv[0], paint) < .045:
            gone += part
    bmesh.ops.delete(bm, geom=gone, context='VERTS')
    bm.to_mesh(o.data)
    bm.free()
    v = np.array([p.co for p in o.data.vertices])
    a, b = v.min(0), v.max(0)
    k = spec['height'] / (b[2] - a[2]) if 'height' in spec else spec['long'] / max(b[0] - a[0], b[1] - a[1])
    o.data.transform(Matrix.Scale(k, 4) @ Matrix.Translation((-(a[0] + b[0]) / 2, -(a[1] + b[1]) / 2, -a[2])))


def seen(bm):
    """The faces that somebody who looks down at the thing can see, from any side."""
    tree = BVHTree.FromBMesh(bm)
    ways = [Vector((math.cos(a) * math.cos(h), math.sin(a) * math.cos(h), math.sin(h))) for h, n in ((.12, 16), (.52, 16), (1.0, 8), (1.5, 1)) for a in (math.tau * (k + .5 * (n == 16)) / n for k in range(n))]
    out = set()
    for f in bm.faces:
        at, n = f.calc_center_median(), f.normal
        if any(w.dot(n) > .02 and tree.ray_cast(at + n * 1e-4 + w * 1e-3, w)[0] is None for w in ways):
            out.add(f)
    return out


def light(hi, spec, boxes=()):
    o = hi.copy()
    o.data = hi.data.copy()
    bm = bmesh.new()
    bm.from_mesh(o.data)
    for c, size in boxes:
        bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Translation(c) @ Matrix.Diagonal((*size, 1)))
    bm.to_mesh(o.data)
    bm.free()
    o.data.materials.clear()
    bpy.context.scene.collection.objects.link(o)
    bpy.context.view_layer.objects.active = o
    block = spec['skin']
    for kind, about in (('SOLIDIFY', {'thickness': block * spec.get('thick', 2.2), 'offset': spec.get('grow', -.6)}), ('REMESH', {'mode': 'VOXEL', 'voxel_size': block})):
        m = o.modifiers.new('m', kind)
        for k, v in about.items():
            setattr(m, k, v)
        bpy.ops.object.modifier_apply(modifier='m')
    m = o.modifiers.new('s', 'SMOOTH')  # (the steps of the blocks)
    m.factor, m.iterations = .5, spec.get('soft', 3)
    bpy.ops.object.modifier_apply(modifier='s')
    have = len(o.data.polygons)
    if have > 40000:
        m = o.modifiers.new('d', 'DECIMATE')
        m.ratio = 40000 / (have * 2)
        bpy.ops.object.modifier_apply(modifier='d')
    bm = bmesh.new()
    bm.from_mesh(o.data)
    bm.normal_update()
    keep = seen(bm)
    keep |= {g for f in keep for e in f.edges for g in e.link_faces}
    bmesh.ops.delete(bm, geom=[f for f in bm.faces if f not in keep], context='FACES')
    bmesh.ops.delete(bm, geom=[v for part in loose(bm) if len(part) < 12 for v in part], context='VERTS')
    bm.to_mesh(o.data)
    bm.free()
    now = sum(p.loop_total - 2 for p in o.data.polygons)
    m = o.modifiers.new('d', 'DECIMATE')
    m.ratio = min(1, spec['tris'] / now)
    bpy.ops.object.modifier_apply(modifier='d')
    print('owned: skin', have, 'seen', now, 'light', sum(p.loop_total - 2 for p in o.data.polygons), flush=True)
    return o


def close_beam(hi):
    """His beam is hollow at both ends and has a hole in its top: a core of wood goes in, and over the hole a piece of his own top beside it."""
    bm = bmesh.new()
    bm.from_mesh(hi.data)
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if abs(v.co.y) > .40], context='VERTS')  # (splinters in the air)
    bm.normal_update()
    top = [f for f in bm.faces if f.normal.z > .3 and (c := f.calc_center_median()).z > 2.42 and -.51 < c.x < -.10]
    new = bmesh.ops.duplicate(bm, geom=top + list({e for f in top for e in f.edges}) + list({v for f in top for v in f.verts}))['geom']
    bmesh.ops.translate(bm, verts=[v for v in new if isinstance(v, bmesh.types.BMVert)], vec=(.41, 0, -.004))
    bm.to_mesh(hi.data)
    bm.free()
    a, b = V(-1.262, .010, 2.355), V(1.262, .010, 2.355)
    plank(a, b, .350, .385, up=(0, 0, 1), kind='core', age=.5, wear=.3, chips=.2, split=.6, segs=2, r=.004, bend=(0, 0))
    return [((a + b) / 2, (2.524, .350, .385))]


def build(mesh, join, paint, spec):
    hi = fetch(spec['src'])
    tidy(hi, spec)
    boxes = globals()[spec['mend']](hi) if 'mend' in spec else []
    lo = light(hi, spec, boxes)
    low = min(v.co.z for v in lo.data.vertices)
    if 'rim' in spec:  # a heap whose underside bulges: the ground is where that share of its rim lies, and what is under it goes
        bm = bmesh.new()
        bm.from_mesh(lo.data)
        rim = {}
        for v in bm.verts:
            k = int((math.atan2(v.co.y, v.co.x) + math.pi) / math.tau * 48)
            rim[k] = max(rim.get(k, (0, 0)), (v.co.xy.length, v.co.z))
        low = float(np.quantile([z for _, z in rim.values()], spec['rim']))
        bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=(0, 0, low - .03), plane_no=(0, 0, 1), clear_inner=True)
        bm.to_mesh(lo.data)
        bm.free()
    lo.data.transform(Matrix.Translation((0, 0, -low)))
    hi.data.transform(Matrix.Translation((0, 0, -low)))
    lo.name = lo.data.name = spec['name']
    return [hi], lo
