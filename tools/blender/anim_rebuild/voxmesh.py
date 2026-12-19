"""Voxel weapon models (reference_art/animation_weapons/voxel_models/<item>.npz) as Blender meshes.

The npz holds the item as it sits in items_sized.blend at the identity transform: idx = voxel indices (int16), rgb = sRGB
colours, vpm = voxels per metre. So the mesh's origin is the item's grip point (the right hand's hold) and its handle runs
along local +Z. Only exposed faces are built (a voxel face with no neighbour), coloured per face through the 'col' colour
attribute, which the material shows.
"""
import os
import numpy as np
import bpy

VOX_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..', 'reference_art', 'animation_weapons', 'voxel_models')
_FACES = [((1, 0, 0), [(1, 0, 0), (1, 1, 0), (1, 1, 1), (1, 0, 1)]),
          ((-1, 0, 0), [(0, 0, 0), (0, 0, 1), (0, 1, 1), (0, 1, 0)]),
          ((0, 1, 0), [(0, 1, 0), (0, 1, 1), (1, 1, 1), (1, 1, 0)]),
          ((0, -1, 0), [(0, 0, 0), (1, 0, 0), (1, 0, 1), (0, 0, 1)]),
          ((0, 0, 1), [(0, 0, 1), (1, 0, 1), (1, 1, 1), (0, 1, 1)]),
          ((0, 0, -1), [(0, 0, 0), (0, 1, 0), (1, 1, 0), (1, 0, 0)])]


def load(item):
    z = np.load(os.path.join(VOX_DIR, item + '.npz'))
    return z['idx'].astype(np.int32), z['rgb'], float(z['vpm'])


def material():
    m = bpy.data.materials.get('vox_col')
    if m:
        return m
    m = bpy.data.materials.new('vox_col')
    m.use_nodes = True
    nt = m.node_tree
    bs = nt.nodes['Principled BSDF']
    at = nt.nodes.new('ShaderNodeAttribute'); at.attribute_name = 'col'; at.attribute_type = 'GEOMETRY'
    nt.links.new(at.outputs['Color'], bs.inputs['Base Color'])
    bs.inputs['Roughness'].default_value = 0.7
    return m


def build(item, name=None, keep=None):
    """the item as a mesh object (origin = grip, handle +Z). keep: optional function idx(N,3) -> bool mask of voxels to keep"""
    idx, rgb, vpm = load(item)
    if keep is not None:
        m = keep(idx)
        idx, rgb = idx[m], rgb[m]
    occ = set(map(tuple, idx.tolist()))
    verts, faces, cols = [], [], []
    for (i, j, k), c in zip(idx.tolist(), rgb.tolist()):
        for (dx, dy, dz), quad in _FACES:
            if (i + dx, j + dy, k + dz) in occ:
                continue
            b = len(verts)
            verts += [((i + a) / vpm, (j + bb) / vpm, (k + cc) / vpm) for a, bb, cc in quad]
            faces.append((b, b + 1, b + 2, b + 3))
            cols.append(c)
    me = bpy.data.meshes.new(name or item)
    me.from_pydata(verts, [], faces)
    me.update()
    ca = me.color_attributes.new('col', 'BYTE_COLOR', 'CORNER')
    lin = (np.array(cols, dtype=np.float64) / 255.0)
    lin = np.where(lin <= 0.04045, lin / 12.92, ((lin + 0.055) / 1.055) ** 2.4)     # sRGB -> linear
    corner = np.repeat(np.c_[lin, np.ones(len(lin))], 4, axis=0).astype(np.float32)
    ca.data.foreach_set('color', corner.ravel())
    ob = bpy.data.objects.new(name or item, me)
    bpy.context.scene.collection.objects.link(ob)
    me.materials.append(material())
    # merge duplicate corners so the mesh is closed enough for BVH inside/outside tests
    import bmesh
    bm = bmesh.new(); bm.from_mesh(me)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
    bm.to_mesh(me); bm.free()
    ob.rotation_mode = 'QUATERNION'
    return ob
