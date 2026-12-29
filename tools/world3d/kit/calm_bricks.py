"""Flat stone roofs whose bricks do not repeat to the eye: the brick that lies across two cells is the same in every cell, so it takes the mean
tone of the others; the ground in the joints is lighter (a dark line thinner than a pixel is drawn as dots). The same as bricks() of
castle_house.py makes, for models that are baked already. Run once after a bake with an older bricks(): python calm_bricks.py <kit folder>"""
import glob, json, os, struct, sys
import numpy as np
KIT = sys.argv[1]
for p in sorted(glob.glob(KIT + '/castle_bricks_?.glb') + glob.glob(KIT + '/flat_deck_castle*.glb') + glob.glob(KIT + '/flat_deck_field*.glb')):
    b = bytearray(open(p, 'rb').read())
    n = struct.unpack('<I', b[12:16])[0]
    j = json.loads(b[20:20 + n])
    at = 28 + n
    q = j['meshes'][0]['primitives'][0]['attributes']

    def acc(i):
        a = j['accessors'][i]
        v = j['bufferViews'][a['bufferView']]
        assert 'byteStride' not in v, p
        return np.frombuffer(b, {5126: 'f4', 5123: 'u2', 5121: 'u1'}[a['componentType']], a['count'] * {'VEC2': 2, 'VEC3': 3, 'VEC4': 4}[a['type']],
                             at + v.get('byteOffset', 0) + a.get('byteOffset', 0)).reshape(a['count'], -1)
    pos, col = acc(q['POSITION']), acc([v for k, v in q.items() if k.startswith('COLOR')][0])
    top = 65535 if col.dtype == np.uint16 else 255 if col.dtype == np.uint8 else 1.0
    if j.get('extras', {}).get('calm'):
        continue
    ground = pos[:, 1] < -.025
    quads = {}
    ids = acc_ids = None
    a = j['accessors'][j['meshes'][0]['primitives'][0]['indices']]
    v = j['bufferViews'][a['bufferView']]
    tri = np.frombuffer(b, {5123: 'u2', 5125: 'u4', 5121: 'u1'}[a['componentType']], a['count'], at + v.get('byteOffset', 0) + a.get('byteOffset', 0)).reshape(-1, 3).astype(int)
    group = np.arange(len(pos))
    for _ in range(4):
        for t in tri:
            group[t] = group[t].min()
    mean = col[~ground][:, :3].astype(float).mean(0)
    done = 0
    for g in np.unique(group):
        who = group == g
        x = pos[who]
        if ground[who].all():
            col[who, :3] = np.minimum(col[who, :3] * (.62 / .38), top).astype(col.dtype)
        elif (np.abs(np.abs(x[:, 0]) - .5) < 1e-3).any() and x[:, 1].max() < .02:
            own = col[who, :3].astype(float)
            col[who, :3] = np.minimum(own * .25 + mean * .75, top).astype(col.dtype)
            done += 1
    open(p, 'wb').write(b)
    print(os.path.basename(p), len(pos), 'bricks across', done, 'ground', int(ground.sum()))
