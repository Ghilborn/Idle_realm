#!/usr/bin/env python3
"""The standard pictures of the 3D world, all with one command, each judged (docs/plans/world_rebuild, S2-20):

  python3 tools/world3d/shots3d.py [--set=stage2] [--only=street,castle] [--voxel=0.0625] [--out=build/world3d/shots]

One start of the game takes them all: OUT/<name>.png, and OUT/sheet.png with all of them side by side. Every line says PASS or FAIL: the
picture critic (critic.gd, by what the picture is of) and the limits of Medium, 180,000 triangles and
120 draws. Exit code 1 when one fails. GODOT is the engine. A window opens: pictures need a graphics chip."""
import json
import os
import re
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))).replace('\\', '/')
GODOT = os.environ.get('GODOT', 'C:/Godot/Godot_v4.7.2-stable_win64_console.exe' if os.name == 'nt' else 'godot')
TRIANGLES, DRAWS = 180000, 120


def main():
    o = {'set': 'stage2', 'only': '', 'voxel': '0', 'out': ROOT + '/build/world3d/shots'}
    for a in sys.argv[1:]:
        k, _, v = a.lstrip('-').partition('=')
        o[k] = v
    out = os.path.abspath(o['out']).replace('\\', '/')
    os.makedirs(out, exist_ok=True)
    book = json.load(open(ROOT + '/tools/world3d/shots.json', encoding='utf8'))[o['set']]
    shots = [s for s in book['shots'] if not o['only'] or any(w in s[0] for w in o['only'].split(','))]
    env = dict(os.environ, IDLEREALM_TEST_CACHE=ROOT + '/.godot/shot_worlds')
    spec = '/'.join('%s@%s@%s' % (s[1], s[2], s[0]) for s in shots)
    log = out + '/log.txt'
    with open(log, 'w', encoding='utf8') as f:
        subprocess.run([GODOT, '--path', ROOT, '--audio-driver', 'Dummy', '--resolution', '720x1280', '--script', 'res://tools/world3d/shot_game.gd', '--',
                        '--view3d=1', '--nosave', '--layout=%d' % book['layout'], '--seed=%d' % book['seed'], '--wait=2', '--voxel=' + o['voxel'],
                        '--cell=' + spec, '--sheet=1', '--out=%s/x.png' % out], stdout=f, stderr=subprocess.STDOUT, env=env, timeout=600)
    text = open(log, encoding='utf8', errors='replace').read()
    cost = {m[1]: (int(m[2]), int(m[3])) for m in re.finditer(r'^SHOT \S*/(\w+)\.png .* triangles (\d+) draws (\d+)', text, re.M)}
    look = {}
    for kind in sorted({s[3] for s in shots}):
        files = ['%s/%s.png' % (out, s[0]) for s in shots if s[3] == kind and s[0] in cost]
        if files:
            said = subprocess.run([GODOT, '--headless', '--path', ROOT, '--script', 'res://tools/world3d/critic.gd', '--', '--kind=' + kind] + (['--blocky'] if float(o['voxel']) > 0 else []) + files, capture_output=True, text=True,
                                  encoding='utf8', errors='replace', timeout=120).stdout
            for m in re.finditer(r'^(PASS|FAIL)\s+(\S+)\.png\s+(.*)$', said, re.M):
                look[m[2]] = (m[1], m[3])
    bad = 0
    for s in shots:
        if s[0] not in cost:
            print('FAIL  %-16s no picture, see %s' % (s[0], log))
            bad += 1
            continue
        t, d = cost[s[0]]
        said = look.get(s[0], ('FAIL', 'not judged'))
        over = ('  TOO HEAVY' if t > TRIANGLES else '') + ('  TOO MANY DRAWS' if d > DRAWS else '')
        ok = said[0] == 'PASS' and not over
        bad += not ok
        print('%s  %-16s %7d triangles %4d draws%s  %s' % ('PASS' if ok else 'FAIL', s[0], t, d, over, said[1]))
    wrong = re.findall(r'^SCRIPT ERROR.*$', text, re.M)
    for w in wrong[:5]:
        print(w)
    print('%d of %d pass; %s/sheet.png' % (len(shots) - bad, len(shots), out))
    sys.exit(1 if bad or wrong else 0)


main()
