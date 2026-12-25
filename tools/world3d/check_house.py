#!/usr/bin/env python3
"""The house gate: takes real buildings of the generator, puts them up from the kit and says whether they hold (stages/stage_2.md, S2-27).

  python3 tools/world3d/check_house.py house blacksmith general_store [--seeds=5 | --seeds=7,9] [--style=timber] [--nth=0] [--layout=9] [--out=<folder>]

--seeds: how many worlds (7, 9, 12, 1, 2, ...), or which; the building is the --nth one of its type in the home city, in
its own style unless --style dresses it over (--layout=9: in a new world, layout version 9). For each: closed and open, by day and at night, smooth and
blocky (and upstairs where there is one); every piece has a model; every seat, bed, counter and station can be walked to; one focal light in
each room, six lamps a floor at most, no table burnt white; triangles; the critic on the open night pictures, as check_set.py asks it (its
figures of the others are only told: the day limits are a guess until S2-20). One contact sheet per type: <out>/sheet_<type>.jpg, a row for
each world. Ends in HOUSE PASS or HOUSE FAIL with the seeds. A picture needs a graphics driver: tools/world3d/cloud/setup.sh art.
"""
import os, re, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
GODOT = os.environ.get('GODOT', 'A:/Tools/godot/godot.exe')
OPT = dict((a[2:].split('=', 1) + ['1'])[:2] for a in sys.argv[1:] if a.startswith('--'))
TYPES = [a for a in sys.argv[1:] if not a.startswith('--')]
WORLDS = [7, 9, 12, 1, 2, 3, 4, 5, 6, 8]
JOBS = min(4, max(1, (os.cpu_count() or 2)))


def seeds():
    s = OPT.get('seeds', '5')
    return [int(x) for x in s.split(',')] if ',' in s else WORLDS[:int(s)]


def run(jobs):
    """Every (name, command) at once, JOBS at a time; gives back name -> what it printed."""
    out, left, on = {}, list(jobs), {}
    while left or on:
        while left and len(on) < JOBS:
            name, cmd = left.pop(0)
            log = open(name, 'w+', encoding='utf-8', errors='replace')
            on[name] = (subprocess.Popen(cmd, stdout=log, stderr=subprocess.STDOUT, cwd=ROOT), log)
        name = next(iter(on))
        p, log = on.pop(name)
        try:
            p.wait(timeout=float(OPT.get('limit', 400)))
        except subprocess.TimeoutExpired:
            p.kill()
        log.seek(0)
        out[name] = log.read()
        log.close()
    return out


def main():
    if not TYPES:
        sys.exit(__doc__)
    out = os.path.abspath(OPT.get('out', os.path.join(ROOT, 'build', 'world3d', 'houses')))
    os.makedirs(out, exist_ok=True)
    for f in os.listdir(out):  # (only what this script makes)
        if re.match(r'^(%s)_\d+_\w+\.(png)$' % '|'.join(TYPES), f):
            os.remove(os.path.join(out, f))
    screen = ['xvfb-run', '-a', '-s', '-screen 0 1280x1280x24'] if sys.platform.startswith('linux') and not os.environ.get('DISPLAY') else []
    jobs = []
    for s in seeds():  # one world in one process: its types share it
        jobs.append((os.path.join(out, 'run_%d.log' % s), screen + [GODOT, '--path', ROOT, '--audio-driver', 'Dummy', '--resolution', '560x560', '--script',
                     'res://tools/world3d/check_house.gd', '--', '--type=' + ','.join(TYPES), '--seeds=%d' % s, '--out=' + out] + ['--%s=%s' % (k, OPT[k]) for k in ('style', 'nth', 'only', 'layout') if k in OPT]))
    said = run(jobs)
    bad = {}
    for t in TYPES:
        for s in seeds():
            text = said[os.path.join(out, 'run_%d.log' % s)]
            lines = re.findall(r'^(?:PASS|FAIL|NOTE) %s %d .*$' % (t, s), text, re.M)
            if t == TYPES[0]:  # (what the engine complains of belongs to the world)
                lines += ['FAIL %s %d %s' % (t, s, e[:240]) for e in re.findall(r'^(?:SCRIPT ERROR|ERROR): .*$', text, re.M) if 'still in use at exit' not in e and 'leaked' not in e][:4]
            if not any(' reach:' in l for l in lines):
                lines.append('FAIL %s %d it did not come to the end, see run_%d.log' % (t, s, s))
            print('\n'.join(lines), flush=True)
            if any(l.startswith('FAIL') for l in lines):
                bad.setdefault(t, set()).add(s)
    pics = sorted(f for f in os.listdir(out) if f.endswith('.png') and any(f.startswith(t + '_') for t in TYPES))
    kinds = [(k, [f for f in pics if k in f]) for k in ('night', 'day')]
    critic = [GODOT, '--headless', '--path', ROOT, '--script', 'res://tools/world3d/critic.gd', '--']
    told = run([(os.path.join(out, 'critic_%s.log' % k), critic + ['--kind=' + k] + [os.path.join(out, f) for f in fs]) for k, fs in kinds if fs])
    for (_, fs), text in zip([k for k in kinds if k[1]], (told[os.path.join(out, 'critic_%s.log' % k)] for k, fs in kinds if fs)):
        for pic, (ok, c, f, sp, e, r) in zip(fs, re.findall(r'^(PASS|FAIL)\s+\S.*?\s+contrast (\S+)\s+focus (\S+)\s+split (\S+)\s+empty (\S+)\s+repeat (\S+)', text, re.M)):
            t, s, name = re.match(r'(.+)_(\d+)_((?:open|closed|upstairs).*)\.png', pic).groups()
            asked = name in ('open_night', 'open_night_blocky')
            if asked:  # GUIDE.md 8.1: repeat may be 0.05 higher when blocky
                ok = 'PASS' if float(c) >= .42 and float(f) >= 2.3 and float(sp) >= .35 and float(e) <= .20 and float(r) <= (.25 if 'blocky' in name else .20) else 'FAIL'
                if ok == 'FAIL':
                    bad.setdefault(t, set()).add(int(s))
            print('%s %s %s critic %s: contrast %s focus %s split %s empty %s repeat %s' % (ok if asked else 'NOTE', t, s, name, c, f, sp, e, r))
    sheet = run([(os.path.join(out, 'sheet.log'), [GODOT, '--headless', '--path', ROOT, '--script', 'res://tools/world3d/check_house.gd', '--', '--sheet=' + ','.join(TYPES), '--out=' + out])])
    print('\n'.join(re.findall(r'^SHEET .*$', next(iter(sheet.values())), re.M)))
    n = len(TYPES) * len(seeds())
    if bad:
        print('HOUSE FAIL: ' + '; '.join('%s in world %s' % (t, ', '.join(map(str, sorted(s)))) for t, s in bad.items()))
        sys.exit(1)
    print('HOUSE PASS: %d buildings (%s; worlds %s)' % (n, ', '.join(TYPES), ', '.join(map(str, seeds()))))


if __name__ == '__main__':
    main()
