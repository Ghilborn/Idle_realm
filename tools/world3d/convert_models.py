#!/usr/bin/env python3
"""Turns the owner's models (tools/world3d/models.json) into light ones and packs their pictures.

  python tools/world3d/convert_models.py [--only=chair,booth] [--again] [--jobs=2]    each into build/world3d/models/
  python tools/world3d/convert_models.py --all        the same for all, then the arrays, their json and all.blend
  python tools/world3d/convert_models.py --pack       only the arrays and all.blend, from what is converted
  python tools/world3d/convert_models.py --sheet      a contact sheet from the game's angle, a person of 1.65 beside each

A model that is converted already is skipped unless its line in models.json changed or --again is given. A model whose source is
not on this machine is named and left out: its place in the array stays empty, so no layer number ever moves.
Other paths: the environment variables BLENDER and W3_MODELS (the folder "Outputs").
"""
import json, os, re, subprocess, sys, time
from concurrent.futures import ThreadPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
BLENDER = os.environ.get('BLENDER', 'A:/Tools/blender/blender.exe')
SOURCES = [os.environ.get('W3_MODELS', ''), os.path.join(ROOT, '3d assets/Google Colab Assets/Outputs'), 'A:/IdleRealm/3d assets/Google Colab Assets/Outputs']
OUT = os.path.join(ROOT, 'build', 'world3d', 'models')
LIB = os.path.join(ROOT, 'assets', 'world3d', 'library')
ARRAYS = {'models_in': 512, 'models_out': 512, 'models_big': 1024}
ALONE = ('palm_a', 'palm_b')  # 6.5 million triangles: nothing beside them
OPT = dict((a[2:].split('=', 1) + ['1'])[:2] for a in sys.argv[1:] if a.startswith('--'))
MODELS = {k: v for k, v in json.load(open(os.path.join(HERE, 'models.json'), encoding='utf-8')).items() if k in ARRAYS}


def source(m):
    for d in SOURCES:
        p = os.path.join(d, m['source'])
        if d and os.path.isfile(p):
            return p
    return None


def blender(script, *args, blend=None):
    cmd = [BLENDER, '-b'] + ([blend] if blend else []) + ['--python', os.path.join(HERE, script), '--', *args]
    return subprocess.run(cmd, capture_output=True, text=True, encoding='utf-8', errors='replace')


def convert(m):
    """One model. Returns (id, ok, line)."""
    i, src = m['id'], source(m)
    if m.get('fine'):
        return i, True, 'left to fine/bake.py'
    mark = os.path.join(OUT, i + '.txt')
    args = ['--%s=%s' % (k, m[k]) for k in ('height', 'long', 'tris', 'tile', 'turn', 'tilt', 'floor', 'rough', 'paint', 'sheets', 'shell') if k in m]
    if src is None:
        return i, None, 'NOT HERE  ' + m['source']
    want = ' '.join(args)
    if 'again' not in OPT and os.path.isfile(mark):
        had = open(mark, encoding='utf-8').read().split('\n')
        if had[0] == want and had[1].startswith('MODEL OK'):
            return i, True, 'had it'
    t = time.time()
    r = blender('model_in.py', src, OUT, i, *args)
    said = re.findall(r'^MODEL .*$', r.stdout, re.M)
    last = said[-1] if said else 'FAILED ' + (r.stderr or r.stdout)[-300:]
    size = re.search(r'size \[(.*?)\]', r.stdout)
    light = re.search(r'light (\d+) triangles', r.stdout)
    used = re.search(r'(\d+)% of the tile', r.stdout)
    fact = '%s triangles, size %s, %s%% of the tile, %.0f s' % (light and light[1], size and size[1], used and used[1], time.time() - t)
    if said:
        open(mark, 'w', encoding='utf-8').write('\n'.join([want, last, fact]))
    return i, last.startswith('MODEL OK'), last + '  ' + fact


def places(rows, tile):
    """The array's layers in the order of models.json. Four models of 256 share a layer; a new one takes the first free quarter,
    so adding at the end moves nothing."""
    layers, free = [], None
    for m in rows:
        if tile == 512 and m['tile'] == 256:
            if free is None or len(layers[free]) == 4:
                free = len(layers)
                layers.append([])
            layers[free].append(m['id'])
        else:
            layers.append([m['id']])
    return ['+'.join(x) for x in layers]


def pack():
    os.makedirs(LIB, exist_ok=True)
    ok = True
    for name, tile in ARRAYS.items():
        if not any(os.path.isfile(os.path.join(OUT, m['id'] + '_col.png')) for m in MODELS[name]):
            print(name, 'left out: none of its models is converted')
            continue
        r = blender('library_models.py', OUT, LIB, name, '--tile=%d' % tile, *places(MODELS[name], tile))
        print('\n'.join(re.findall(r'^(?:ARRAY|EMPTY|FAIL).*$', r.stdout, re.M)) or r.stderr[-500:])
        ok = ok and 'ARRAY OK' in r.stdout
        n = 4096 // tile
        for kind in ('albedo', 'nrm'):
            text = open(os.path.join(ROOT, 'docs/plans/world_rebuild/reference/library_import.txt'), encoding='utf-8').read()
            text = re.sub(r'(slices/\w+)=\d+', r'\g<1>=%d' % n, text)
            there = os.path.join(LIB, '%s_%s.png.import' % (name, kind))
            if not os.path.isfile(there):  # (Godot adds its own lines to this file)
                open(there, 'w', encoding='utf-8', newline='\n').write(text)
    r = blender('models_file.py', 'join', OUT, LIB)
    print('\n'.join(re.findall(r'^MODELS .*$', r.stdout, re.M)) or r.stderr[-500:])
    return ok and 'MODELS OK' in r.stdout


def main():
    os.makedirs(OUT, exist_ok=True)
    rows = [m for v in MODELS.values() for m in v]
    ok = True
    if 'pack' not in OPT and 'sheet' not in OPT:
        only = OPT.get('only', '').split(',') if 'only' in OPT else None
        todo = [m for m in rows if only is None or m['id'] in only]
        res = []
        with ThreadPoolExecutor(int(OPT.get('jobs', 2))) as ex:
            for r in ex.map(convert, [m for m in todo if m['id'] not in ALONE]):
                print('%-16s %s' % (r[0], r[2]), flush=True)
                res.append(r)
        for m in todo:
            if m['id'] in ALONE:
                res.append(convert(m))
                print('%-16s %s' % (m['id'], res[-1][2]), flush=True)
        good, away = sum(r[1] is True for r in res), sum(r[1] is None for r in res)
        print('CONVERTED %d of %d, %d not on this machine, %d poor or failed' % (good, len(res), away, len(res) - good - away))
        ok = good + away == len(res)
    if 'all' in OPT or 'pack' in OPT:
        ok = pack() and ok
    if 'all' in OPT or 'sheet' in OPT:
        r = blender('models_file.py', 'sheet', OUT, LIB, os.path.join(ROOT, 'build', 'world3d', 'models_sheet.png'), *(OPT['only'].split(',') if 'only' in OPT and 'sheet' in OPT else []))
        print('\n'.join(re.findall(r'^SHEET .*$', r.stdout, re.M)) or r.stderr[-500:])
    sys.exit(0 if ok else 1)


if __name__ == '__main__':
    main()
