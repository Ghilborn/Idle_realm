"""Pack the viewer's data for hosting: every .glb in the data dir becomes a self-contained .gltf.json (the binary chunk
inlined as base64) and index.json is rewritten to point at them. three.js GLTFLoader reads the JSON form directly.

  python3 tools/blender/anim_rebuild/viewer_pack.py <viewer data dir>
"""
import sys, json, struct, base64, os


def conv(src, dst):
    b = open(src, 'rb').read()
    magic, _ver, length = struct.unpack('<III', b[:12])
    assert magic == 0x46546C67, src
    off, js, binc = 12, None, b''
    while off < length:
        clen, ctype = struct.unpack('<II', b[off:off + 8])
        data = b[off + 8:off + 8 + clen]
        off += 8 + clen
        if ctype == 0x4E4F534A:
            js = json.loads(data.decode().rstrip(' \0'))
        elif ctype == 0x004E4942:
            binc = data
    if binc:
        js['buffers'][0]['uri'] = 'data:application/octet-stream;base64,' + base64.b64encode(binc).decode()
    with open(dst, 'w') as f:
        json.dump(js, f, separators=(',', ':'))


def fix(o):
    if isinstance(o, dict):
        return {k: fix(v) for k, v in o.items()}
    if isinstance(o, list):
        return [fix(v) for v in o]
    if isinstance(o, str) and o.endswith('.glb'):
        return o[:-4] + '.gltf.json'
    return o


if __name__ == '__main__':
    d = sys.argv[1]
    for fn in sorted(os.listdir(d)):
        if fn.endswith('.glb'):
            conv(os.path.join(d, fn), os.path.join(d, fn[:-4] + '.gltf.json'))
            os.remove(os.path.join(d, fn))
            print('packed', fn)
    ip = os.path.join(d, 'index.json')
    json.dump(fix(json.load(open(ip))), open(ip, 'w'), indent=1)
