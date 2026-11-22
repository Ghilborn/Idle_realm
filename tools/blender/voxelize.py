"""Turns posed rig parts into voxels for the voxel art style.

Each mesh object becomes cubes on a grid in its own space, so limbs move as solid voxel
chunks. Every cube gets one colour: materials that read Object coordinates are switched to
the cube's centre (attribute "vpos"), so their noise becomes per-voxel texture.
"""
import math
import random

import bmesh
import bpy
import mathutils
from mathutils.bvhtree import BVHTree

# Each face: neighbour direction, corners (outward-facing winding).
FILL = True  # fill solids along Z; False keeps only the surface shell (big static scenery: far less memory)
LAST_COUNT = 0  # filled voxels of the last voxelize() call (parts that share a grid counted once)
SHADE = 0.0  # > 0: bake voxel ambient occlusion into each face corner (darkens creases by up to 3x this)
_FACES = [
    ((1, 0, 0), [(1, -1, -1), (1, 1, -1), (1, 1, 1), (1, -1, 1)]),
    ((-1, 0, 0), [(-1, -1, -1), (-1, -1, 1), (-1, 1, 1), (-1, 1, -1)]),
    ((0, 1, 0), [(-1, 1, -1), (-1, 1, 1), (1, 1, 1), (1, 1, -1)]),
    ((0, -1, 0), [(-1, -1, -1), (1, -1, -1), (1, -1, 1), (-1, -1, 1)]),
    ((0, 0, 1), [(-1, -1, 1), (1, -1, 1), (1, 1, 1), (-1, 1, 1)]),
    ((0, 0, -1), [(-1, -1, -1), (-1, 1, -1), (1, 1, -1), (1, -1, -1)]),
]


def voxelize(objs, size, world=False, group=False):
    """`world`: one grid aligned to the world for everything (static scenery), instead of
    a grid per part that moves with it (characters). `group`: parts that share a parent joint
    share one grid in that joint's space (so they merge: no seams or hidden faces between them,
    e.g. hair clumps on a head) and still move with the joint."""
    dg = bpy.context.evaluated_depsgraph_get()
    mats = set()
    # World matrices first: clearing a parent below would move its children.
    mws = {o.name: (o.matrix_basis.copy() if group else o.matrix_world.copy()) for o in objs}
    shared = world or group
    parts = []  # (object, inverse matrix, cells, rnd, jitter)
    for o in objs:
        if o.type != "MESH":
            continue
        ev = o.evaluated_get(dg)
        me = ev.to_mesh()
        bm = bmesh.new()
        bm.from_mesh(me)
        ev.to_mesh_clear()
        mw = mws[o.name]
        inv = mw.inverted()
        if shared:
            bm.transform(mw)
        else:
            bmesh.ops.scale(bm, vec=o.scale, verts=bm.verts)
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)  # inside test needs outward faces
        bm.normal_update()
        if not bm.verts:
            bm.free()
            continue
        lo = mathutils.Vector([min(v.co[i] for v in bm.verts) for i in range(3)])
        hi = mathutils.Vector([max(v.co[i] for v in bm.verts) for i in range(3)])
        tree = BVHTree.FromBMesh(bm)
        bm.free()
        cells = _cells(tree, lo, hi, size)
        leafy = any(m and m.name.startswith("leaf") for m in o.data.materials)
        rnd = random.Random(hash(o.name) & 0xFFFF)
        if leafy:
            # Foliage: knock random voxels out of the surface so canopies read as many
            # small leaf bunches with gaps, not smooth faceted lumps.
            surface = [c for c in cells if any((c[0] + d[0], c[1] + d[1], c[2] + d[2]) not in cells for d, _q in _FACES)]
            for c in surface:
                if rnd.random() < 0.35:
                    cells.discard(c)
        parts.append((o, inv, cells, rnd, 0.28 if leafy else 0.06, o.parent if group else None))
    # On the shared world grid, each voxel belongs to one part (the later one: details like
    # eyes and markings win over the body), and faces are hidden against every part, so
    # touching parts never leave duplicate faces (which render black) or hidden walls.
    owners = {}
    if shared:
        for i, (_o, _inv, cells, _r, _j, key) in enumerate(parts):
            ow = owners.setdefault(key, {})
            for c in cells:
                ow[c] = i
    global LAST_COUNT
    LAST_COUNT = sum(len(ow) for ow in owners.values()) if shared else sum(len(p[2]) for p in parts)
    for i, (o, inv, cells, rnd, jit, key) in enumerate(parts):
        if shared:
            owner = occupied = owners[key]
            cells = [c for c in cells if owner[c] == i]
        else:
            occupied = cells
        verts, faces, vpos, vjit, wpos = [], [], [], [], []
        h = size * 0.5
        for c in cells:
            centre = mathutils.Vector(c) * size
            shade = 1.0 + rnd.uniform(-jit, jit)
            for d, quad in _FACES:
                if (c[0] + d[0], c[1] + d[1], c[2] + d[2]) in occupied:
                    continue
                base = len(verts)
                for q in quad:
                    verts.append(centre + mathutils.Vector(q) * h)
                    vpos.extend((inv @ centre) if world else centre)
                    vjit.append(shade * (_corner_ao(occupied, c, d, q) if SHADE > 0.0 else 1.0))
                    wpos.extend(centre)  # world position (when world=True): patterns that span parts
                faces.append((base, base + 1, base + 2, base + 3))
        new = bpy.data.meshes.new(o.name + "_vox")
        new.from_pydata(verts, [], faces)
        attr = new.attributes.new("vpos", "FLOAT_VECTOR", "POINT")
        attr.data.foreach_set("vector", vpos)
        attr = new.attributes.new("vjit", "FLOAT", "POINT")
        attr.data.foreach_set("value", vjit)
        attr = new.attributes.new("wpos", "FLOAT_VECTOR", "POINT")
        attr.data.foreach_set("vector", wpos)
        for m in o.data.materials:
            new.materials.append(m)
            if m:
                mats.add(m)
        o.modifiers.clear()
        o.data = new
        if group:
            o.location, o.rotation_euler, o.scale = (0, 0, 0), (0, 0, 0), (1, 1, 1)
        elif world:
            o.parent = None
            o.matrix_world = mathutils.Matrix.Identity(4)
        else:
            o.scale = (1.0, 1.0, 1.0)
    for m in mats:
        _per_voxel(m)


def _corner_ao(occupied, c, d, q):
    """Classic voxel AO for one face corner: count the voxels that touch the corner on the
    face's open side (two edge neighbours and the diagonal); both edges -> fully dark."""
    out = (c[0] + d[0], c[1] + d[1], c[2] + d[2])
    t = [i for i in range(3) if d[i] == 0]
    def at(offs):
        p = list(out)
        for i, o in offs:
            p[i] += o
        return tuple(p) in occupied
    s1 = at([(t[0], q[t[0]])])
    s2 = at([(t[1], q[t[1]])])
    occ = 3 if (s1 and s2) else int(s1) + int(s2) + int(at([(t[0], q[t[0]]), (t[1], q[t[1]])]))
    up = 1.0 + SHADE * 0.6 if d[2] == 1 else 1.0  # top faces catch a little more light
    return up * (1.0 - SHADE * occ)


def _cells(tree, lo, hi, size):
    """Grid cells inside the mesh. Rays along each axis through every row of cells: the
    cells they cross the surface in are kept (so thin parts and open sheets still show),
    and along Z the spans between entering and leaving hits are filled (the inside)."""
    cells = set()
    rng = [range(math.floor(lo[i] / size) - 1, math.ceil(hi[i] / size) + 2) for i in range(3)]
    for axis in (2, 0, 1):
        a, b = [x for x in (0, 1, 2) if x != axis]
        d = mathutils.Vector((0.0, 0.0, 0.0))
        d[axis] = 1.0
        end = hi[axis] + size
        for ia in rng[a]:
            for ib in rng[b]:
                o = mathutils.Vector((0.0, 0.0, 0.0))
                o[a] = ia * size + 1.3e-5  # off the grid lines, so rays miss exact edges
                o[b] = ib * size + 0.7e-5
                o[axis] = lo[axis] - size
                hits = []
                while len(hits) < 256:
                    loc, _n, _i, _dist = tree.ray_cast(o, d, end - o[axis])
                    if loc is None:
                        break
                    hits.append(loc[axis])
                    o = loc + d * 1e-5
                for h in hits:
                    c = [0, 0, 0]
                    c[a], c[b], c[axis] = ia, ib, round(h / size)
                    cells.add(tuple(c))
                if axis == 2 and FILL:
                    for k in range(0, len(hits) - 1, 2):
                        for z in range(math.ceil(hits[k] / size), math.floor(hits[k + 1] / size) + 1):
                            cells.add((ia, ib, z))
    return cells


def _per_voxel(mat):
    if not mat.use_nodes or mat.get("voxel"):
        return
    nt = mat.node_tree
    attr = None
    for node in list(nt.nodes):
        if node.type != "TEX_COORD":
            continue
        for out in node.outputs:
            for link in list(out.links):
                if attr is None:
                    attr = nt.nodes.new("ShaderNodeAttribute")
                    attr.attribute_name = "vpos"
                nt.links.new(attr.outputs["Vector"], link.to_socket)
    # Per-voxel brightness jitter ("vjit") on the base colour.
    for node in list(nt.nodes):
        if node.type != "BSDF_PRINCIPLED":
            continue
        sock = node.inputs["Base Color"]
        jit = nt.nodes.new("ShaderNodeAttribute")
        jit.attribute_name = "vjit"
        mul = nt.nodes.new("ShaderNodeMix")
        mul.data_type = "RGBA"
        mul.blend_type = "MULTIPLY"
        mul.inputs["Factor"].default_value = 1.0
        if sock.links:
            nt.links.new(sock.links[0].from_socket, mul.inputs["A"])
        else:
            mul.inputs["A"].default_value = sock.default_value
        nt.links.new(jit.outputs["Fac"], mul.inputs["B"])
        nt.links.new(mul.outputs["Result"], sock)
    mat["voxel"] = True
