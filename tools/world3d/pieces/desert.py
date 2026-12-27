"""The owner's desert plants as pieces for the ground of a desert city (stages/stage_5.md, S5-05, S5-36; scripts/world3d/desert_city.gd).

  model_in.py -- <his palm>.glb <dir> palm_1 --height=5.4 --tris=3000 --tile=1024 --floor=0.035     (and palm_2)
  w3 blender tools/world3d/pieces/desert.py -- --palms=<dir>
     writes build/world3d/pieces/desert.blend and data/world3d/pieces/desert.json
  then bake_piece.py on it, out to assets/world3d/pieces

Those with two levels: de_<name> for High and up, de_<name>_lo for the rest. They stand on 0, 0, 0.
"""
import bmesh, bpy, json, math, os, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, '..', '..', '..'))
# piece: the model, how high (0 = as it is), the triangles of its two levels, how far it goes under the ground
PLANTS = {'de_cactus_tall': ('cactus_tall', 0, 900, 420, .02), 'de_cactus_barrel': ('cactus_barrel', .55, 1600, 1600, .02),
          'de_joshua': ('joshua', 0, 7000, 7000, .12),
          'de_palm_a': ('palm_1', 0, 3000, 3000, .10), 'de_palm_b': ('palm_2', 0, 3000, 3000, .10), 'de_skull': ('skull_desert', 0, 800, 800, .03)}

WELD = {'cactus_barrel': .012}
OWN = ['palm_1', 'palm_2']  # the pictures of models_desert, in order: his newer palms ("Palm Tree - 1 first.glb", "Palm Tree - 2 hq.glb" on main); the older ones have no colours
O = dict((a[2:].split('=') + [''])[:2] for a in sys.argv if a.startswith('--'))  # corners so near (of its height) become one: thinned out no further than they hold together



def bring(path, name):
    with bpy.data.libraries.load(path) as (there, here):
        here.objects = [name if name in there.objects else next(iter(there.objects))]
    return here.objects[0]


def main():
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o)
    about, tiles = {}, []
    for piece, (model, high, fine, light, sink) in PLANTS.items():
        own = model in OWN
        ob = bring(os.path.join(O['palms'], model + '.blend') if own else os.path.join(REPO, 'tools', 'world3d', 'models_light', 'all.blend'), model)
        array, layer = ('models_desert', OWN.index(model)) if own else (ob['array'], int(ob.data.materials[0]['layer']))
        for a in list(ob.data.color_attributes):  # (bake_piece.py writes its own)
            ob.data.color_attributes.remove(a)
        me = ob.data
        co = np.empty(len(me.vertices) * 3, np.float32)
        me.vertices.foreach_get('co', co)
        co = co.reshape(-1, 3)
        co[:, :2] -= (co[:, :2].min(0) + co[:, :2].max(0)) / 2 if 'palm' not in model and 'joshua' not in model else co[co[:, 2] < co[:, 2].min() + .25][:, :2].mean(0)
        co[:, 2] -= co[:, 2].min()
        if high:
            co *= high / co[:, 2].max()
        co[:, 2] -= sink
        me.vertices.foreach_set('co', co.ravel())
        m = bpy.data.materials.new(piece)
        m['layer'], m['tint'] = layer, (1.0, 1.0, 1.0)
        me.materials.clear()
        me.materials.append(m)
        bm = bmesh.new()  # (each face of the light copies had corners of its own: nothing can be thinned out so; the pictures' seams stay)
        bm.from_mesh(me)
        tall = max(v.co.z for v in bm.verts) - min(v.co.z for v in bm.verts)
        bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=tall * WELD.get(model, .002))
        todo, specks = set(bm.verts), []  # what TRELLIS left hanging in the air beside the plant
        while todo:
            front = [todo.pop()]
            part = set(front)
            while front:
                for e in front.pop().link_edges:
                    for v in e.verts:
                        if v in todo:
                            todo.discard(v)
                            part.add(v)
                            front.append(v)
            if len(part) < 8:
                specks += part
        bmesh.ops.delete(bm, geom=specks, context='VERTS')
        bm.verts.index_update()
        seen, double = set(), []  # faces that lie on one another, and edges with three faces: a mesh cannot be thinned out across them
        for f in bm.faces:
            k = frozenset(v.index for v in f.verts)
            if k in seen:
                double.append(f)
            seen.add(k)
        bmesh.ops.delete(bm, geom=double, context='FACES_ONLY')
        bmesh.ops.split_edges(bm, edges=[e for e in bm.edges if len(e.link_faces) > 2])
        bm.to_mesh(me)
        bm.free()
        have = sum(len(f.vertices) - 2 for f in me.polygons)
        lod = []
        for level, want in (('', fine), ('_lo', light)) if light < fine else (('', fine),):
            q = ob.copy()
            q.data = me.copy()
            q.name = piece + level
            k = bpy.data.collections.new('piece_' + piece + level)
            bpy.context.scene.collection.children.link(k)
            k.objects.link(q)
            k['high'] = True  # (their pictures are dark already: no ground under them in the bake)
            if want < have:
                d = q.modifiers.new('d', 'DECIMATE')
                d.ratio = want / have
                bpy.context.view_layer.objects.active = q
                bpy.ops.object.select_all(action='DESELECT')
                q.select_set(True)
                bpy.ops.object.modifier_apply(modifier='d')
            lod.append(sum(len(f.vertices) - 2 for f in q.data.polygons))
        size = np.ptp(co, axis=0)
        if own:
            tiles.append(os.path.join(O['palms'], model))
        about[piece] = {'size': [round(float(size[0]), 2), round(float(size[2]), 2), round(float(size[1]), 2)], 'array': array, 'lod': lod}
        print('PIECE_', piece, about[piece], 'model', have, flush=True)
    with open(os.path.join(REPO, 'data', 'world3d', 'pieces', 'desert.json'), 'w', newline='\n') as f:
        f.write('{\n' + ',\n'.join('\t%s: %s' % (json.dumps(k), json.dumps(v)) for k, v in about.items()) + '\n}\n')
    for kind, name in (('col', 'albedo'), ('nrm', 'nrm')):  # side by side; the .import beside them cuts them into two layers
        both = []
        for t in tiles:
            im = bpy.data.images.load('%s_%s.png' % (t, kind))
            im.colorspace_settings.name, im.alpha_mode = 'Non-Color', 'CHANNEL_PACKED'
            p = np.empty(im.size[0] * im.size[1] * 4, np.float32)
            im.pixels.foreach_get(p)
            both.append(p.reshape(im.size[1], im.size[0], 4))
        big = np.concatenate(both, axis=1)
        im = bpy.data.images.new(kind, big.shape[1], big.shape[0], alpha=kind == 'nrm')
        im.colorspace_settings.name, im.alpha_mode = 'Non-Color', 'CHANNEL_PACKED'
        im.pixels.foreach_set(big.ravel())
        im.filepath_raw, im.file_format = os.path.join(REPO, 'assets', 'world3d', 'library', 'models_desert_%s.png' % name), 'PNG'
        im.save()
    out = os.path.join(REPO, 'build', 'world3d', 'pieces', 'desert.blend')
    os.makedirs(os.path.dirname(out), exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=out)


if __name__ == '__main__':
    main()
