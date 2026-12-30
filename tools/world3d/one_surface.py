#!/usr/bin/env python3
"""Every part of a baked set in one piece: the .glb export makes a surface of its own for every tint, and Godot takes 256 a part at most (the rest is
lost) and draws each by itself. Tint and layer lie in the vertices (COLOR_0), so nothing is lost by joining them.

  python tools/world3d/one_surface.py assets/world3d/sets/<id>/<id>_front.glb [...]      build_set.py does it after every bake
"""
import json, struct, sys

WIDTH = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3, 'VEC4': 4}
BYTES = {5121: 1, 5123: 2, 5125: 4, 5126: 4}


def join(path):
    b = open(path, 'rb').read()
    n = struct.unpack('<I', b[12:16])[0]
    d, body = json.loads(b[20:20 + n]), b[28 + n:]
    acc, views = d['accessors'], d['bufferViews']

    def raw(i):
        a = acc[i]
        v, one = views[a['bufferView']], WIDTH[a['type']] * BYTES[a['componentType']]
        assert v.get('byteStride', one) == one and 'sparse' not in a
        at = v.get('byteOffset', 0) + a.get('byteOffset', 0)
        return body[at:at + one * a['count']]

    out, new_acc, new_views, most = bytearray(), [], [], 0

    def put(data, about, target):
        while len(out) % 4:
            out.append(0)
        new_views.append({'buffer': 0, 'byteOffset': len(out), 'byteLength': len(data), 'target': target})
        out.extend(data)
        new_acc.append({**about, 'bufferView': len(new_views) - 1})
        return len(new_acc) - 1

    before = sum(acc[p['indices']]['count'] for m in d['meshes'] for p in m['primitives'])
    for m in d['meshes']:
        ps = m['primitives']
        most = max(most, len(ps))
        kinds = [(k, acc[i]['componentType'], acc[i]['type']) for k, i in ps[0]['attributes'].items()]
        for p in ps:  # only what is alike may be joined
            assert 'material' not in p and p.get('mode', 4) == 4 and [(k, acc[i]['componentType'], acc[i]['type']) for k, i in p['attributes'].items()] == kinds, m['name']
        index, start = [], 0
        for p in ps:
            a = acc[p['indices']]
            index += [start + i for i in struct.unpack('<%d%s' % (a['count'], {5121: 'B', 5123: 'H', 5125: 'I'}[a['componentType']]), raw(p['indices']))]
            start += acc[p['attributes']['POSITION']]['count']
        attributes = {}
        for k, _, _ in kinds:
            of = [acc[p['attributes'][k]] for p in ps]
            about = {q: v for q, v in of[0].items() if q in ('componentType', 'type', 'normalized')}
            about['count'] = start
            if k == 'POSITION':
                about['min'], about['max'] = [min(c) for c in zip(*(a['min'] for a in of))], [max(c) for c in zip(*(a['max'] for a in of))]
            attributes[k] = put(b''.join(raw(p['attributes'][k]) for p in ps), about, 34962)
        big = start > 65535
        at = put(struct.pack('<%d%s' % (len(index), 'I' if big else 'H'), *index), {'componentType': 5125 if big else 5123, 'type': 'SCALAR', 'count': len(index)}, 34963)
        m['primitives'] = [{'attributes': attributes, 'indices': at}]
    assert before == sum(new_acc[m['primitives'][0]['indices']]['count'] for m in d['meshes'])
    while len(out) % 4:
        out.append(0)
    d.update(accessors=new_acc, bufferViews=new_views, buffers=[{'byteLength': len(out)}])
    head = json.dumps(d, separators=(',', ':')).encode()
    head += b' ' * (-len(head) % 4)
    open(path, 'wb').write(struct.pack('<4sIII4s', b'glTF', 2, 28 + len(head) + len(out), len(head), b'JSON') + head + struct.pack('<I4s', len(out), b'BIN\0') + out)
    return '%s: %d surfaces at most in a part, now 1' % (path.replace('\\', '/').split('/')[-1], most)


if __name__ == '__main__':
    for f in sys.argv[1:]:
        print(join(f))
