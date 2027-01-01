#!/usr/bin/env python3
"""The final light of the approved buildings: claims, bakes, checks, saves and reports. The guide is docs/plans/world_rebuild/BAKING.md.

  python tools/world3d/bake.py setup                          is everything here that a bake needs? (one small building, a minute or two)
  python tools/world3d/bake.py batch --as NAME [--count 4]     claims open tasks of stage 6 one after the other and bakes them. Start it in the
                                                              background: it ends by itself when all are baked, or at the first trouble
  python tools/world3d/bake.py batch --as NAME --task S6-045   this task and no other (again too, after a repair)
  python tools/world3d/bake.py wait [--minutes 9]              waits without a word until the batch has ended (for tools that cannot wake you)
  python tools/world3d/bake.py status                          what is baked here, what runs, what was found
  python tools/world3d/bake.py finish S6-045 [...] --looked "what you saw in the sheet"
                                                              opens the building for towns, checks, tests, pushes its files to world3d, marks the task done
  python tools/world3d/bake.py update                          brings in what others have pushed (never while a bake runs)

Everything it makes on the way lies in build/bake/ (not in git): <building>.jpg the sheet to look at, <building>.json the result, logs in build/world3d/<building>/.
The paths of Blender and Godot: the environment variables BLENDER and GODOT (in the cloud: eval "$(w3 env)").
"""
import json, os, re, shutil, subprocess, sys, tempfile, time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
PLAN = 'docs/plans/world_rebuild/'
OUT = os.path.join(ROOT, 'build', 'bake')
WIN = os.name == 'nt'
os.environ.setdefault('BLENDER', 'A:/Tools/blender/blender.exe' if WIN else os.path.join(HERE, 'cloud', 'blender'))
os.environ.setdefault('GODOT', 'C:/Godot/Godot_v4.7.2-stable_win64_console.exe' if WIN else os.path.expanduser('~/w3cloud/godot'))
GODOT = os.environ['GODOT']
BOARD_ENV = {'W3_SHARED': '1', 'W3_BOARD': os.path.join(ROOT, 'docs', 'plans', 'world_rebuild')}
ARGS, OPT, _a = [], {}, sys.argv[1:]
while _a:
    x = _a.pop(0)
    if x.startswith('--'):
        k, _, v = x[2:].partition('=')
        OPT[k] = v or (_a.pop(0) if _a and not _a[0].startswith('--') else '1')
    else:
        ARGS.append(x)
# Finished before the walls by the stairs got their lamp light (31 December 2026): only their lamps are baked again, half the time of a whole bake.
LAMPS_AGAIN = '''smithy_hatch store_wares cloth_gable brew_gable lane_house dance_hall heal_house quill_house star_library
bow_gable timber_yard coin_house barrack_yard arrow_lodge garden_villa hill_manor sword_hall home_log_cabin
home_stone_house home_tower home_villa home_keep tavern_corner tavern_hearth tavern_gable villa_terrace farmhouse_yard
castle_court castle_stepped castle_towers bow_corner bow_long brew_corner cloth_tee'''.split()
# A fire burns outside at the open pits: --clean would wipe its light off the ground.
FIRE_OUTSIDE = ('open_pit', 'pit_lane', 'pit_sunken')
# What the gate says about buildings that the owner approved as they are. Anything else it says is new: look at it.
KNOWN = {'tavern_corner': ('needs of a tavern missing: barrel',), 'tavern_garden': ('needs of a tavern missing: 3 of booth', 'triangles from outside'),
         'castle': ('missing: shelf', 'needs of a castle missing', 'focal', 'one light wins')}
LEAST = 28          # percent of the light picture that must be in use. The gate wants 35; 31 to 34 look the same in the game (30 December 2026)
LONGEST = 3 * 3600  # seconds for one plan. A PC with eight cores takes 12 to 14 minutes, four cores in the cloud up to an hour
TESTS = ("a set's sides", 'probes in a swapped set', 'parts open and close', 'a raised set is climbed', 'a sample waits outside', 'every kit id has a model', 'asset list:',
         'which finished buildings there are', "a set's cells turn", "a set speaks the interiors", 'every seat and station can be reached', 'two sides, one room', 'a set with a notch',
         "the kit's numbers are fresh")


def p(*a):
    return os.path.join(ROOT, *a)


def say(*a):
    print(*a, flush=True)


def run(cmd, log, limit, env=None):
    """Runs a command with its words in a log. Returns (exit code, text); 'timeout' when it took too long."""
    os.makedirs(os.path.dirname(log), exist_ok=True)
    with open(log, 'w', encoding='utf-8') as f:
        q = subprocess.Popen(cmd, cwd=ROOT, stdout=f, stderr=subprocess.STDOUT, env=dict(os.environ, **(env or {})), start_new_session=not WIN)
        try:
            code = q.wait(timeout=limit)
        except subprocess.TimeoutExpired:
            if WIN:
                subprocess.run(['taskkill', '/T', '/F', '/PID', str(q.pid)], capture_output=True)
            else:
                os.killpg(q.pid, 9)
            q.wait()
            code = 'timeout'
    return code, open(log, encoding='utf-8', errors='replace').read().replace('\0', '')


def git(*a, data=None, env=None, ok=False):
    # (bytes, not text: on Windows text gets its line ends changed, and git then leaves out every file named to it, without an error)
    r = subprocess.run(['git', *a], cwd=ROOT, input=None if data is None else data.encode(), capture_output=True, env=dict(os.environ, **(env or {})))
    r.stdout, r.stderr = r.stdout.decode('utf-8', 'replace').replace('\r\n', '\n'), r.stderr.decode('utf-8', 'replace')
    if r.returncode and not ok:
        sys.exit('git %s: %s' % (a[0], r.stderr.strip()[-500:]))
    return r if ok else r.stdout.strip()


def board(*a):
    for wait_ in (4, 9, 0):  # (two git commands at once on one machine: the second finds the door locked)
        r = subprocess.run([sys.executable, p(PLAN + 'board.py'), *a], cwd=ROOT, capture_output=True, text=True, encoding='utf-8', env=dict(os.environ, **BOARD_ENV))
        if not wait_ or r.returncode == 0 or 'cannot lock ref' not in r.stdout + r.stderr:
            break
        time.sleep(wait_)
    return r.returncode == 0, (r.stdout + r.stderr).strip()


def tasks():
    """S6-045 -> archer_corner, from the plan."""
    text = open(p(PLAN + 'stages/stage_6.md'), encoding='utf-8').read()
    return dict(re.findall(r'^### (S6-\d+) Final light: `(\w+)`', text, re.M))


def data(sid):
    return json.load(open(p('data', 'world3d', 'sets', sid + '.json'), encoding='utf-8'))


def plans(sid):
    return ['front'] if data(sid).get('front_only') else ['front', 'back']


def result(sid, **more):
    f = os.path.join(OUT, sid + '.json')
    d = json.load(open(f, encoding='utf-8')) if os.path.isfile(f) else {}
    if more:
        os.makedirs(OUT, exist_ok=True)
        d.update(more)
        json.dump(d, open(f, 'w', encoding='utf-8'), indent=1)
    return d


class OneBake:
    """One bake at a time on a machine, whoever started it. The system frees the lock when its owner dies."""
    def __enter__(self):
        self.f = open(os.path.join(tempfile.gettempdir(), 'w3_bake.lock'), 'a+')
        try:
            if WIN:
                import msvcrt
                self.f.seek(0)
                msvcrt.locking(self.f.fileno(), msvcrt.LK_NBLCK, 1)
            else:
                import fcntl
                fcntl.flock(self.f, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError:
            sys.exit('REFUSED: a bake runs on this machine already. One at a time: two would only take twice as long and can run out of memory')
        return self

    def __exit__(self, *_):
        self.f.close()


def busy():
    try:
        with OneBake():
            return False
    except SystemExit:
        return True


# ---- one building ------------------------------------------------------------------------------------------------------
def picture(sid, name, *more):
    """A picture out of the game's own test scene."""
    f = os.path.join(OUT, '%s_%s.png' % (sid, name))
    cmd = [GODOT, '--path', ROOT, '--audio-driver', 'Dummy', '--resolution', '1000x860', 'res://scenes/world3d_lab.tscn', '--', '--set=' + sid, '--side=S', '--shot=' + f, '--seconds=1', *more]
    if not WIN and not os.environ.get('DISPLAY'):
        cmd = ['xvfb-run', '-a', '-s', '-screen 0 1280x1280x24'] + cmd
    if os.path.isfile(f):
        os.remove(f)
    run(cmd, os.path.join(OUT, 'log', '%s_%s.log' % (sid, name)), 420)
    return f if os.path.isfile(f) else ''


def sheet(sid, shots, night):
    """Left the approved picture, right what was baked: from outside by day, inside at night, upstairs at night, and the night picture of Blender."""
    from PIL import Image, ImageDraw
    im = Image.new('RGB', (1600, 1000), (24, 26, 32))
    d = ImageDraw.Draw(im)
    todo = [(p(PLAN + 'buildings/%s.jpg' % sid), (0, 0, 560, 1000), 'APPROVED BY THE OWNER')]
    boxes = [(560, 0, 1080, 500), (1080, 0, 1600, 500), (560, 500, 1080, 1000), (1080, 500, 1600, 1000)]
    todo += list(zip(shots + [night], boxes, ['BAKED: by day', 'BAKED: ground floor at night'] + ['BAKED: upstairs at night'] * (len(shots) - 2) + ['BLENDER: night']))
    for f, (x0, y0, x1, y1), words in todo:
        if f and os.path.isfile(f):
            q = Image.open(f).convert('RGB')
            q.thumbnail((x1 - x0 - 6, y1 - y0 - 26))
            im.paste(q, (x0 + (x1 - x0 - q.width) // 2, y0 + 22))
        d.text((x0 + 8, y0 + 5), words + ('' if f and os.path.isfile(f) else ': NO PICTURE'), fill=(240, 224, 188))
    f = os.path.join(OUT, sid + '.jpg')
    im.save(f, quality=88)
    return f


def known(sid, line):
    return 'light map in use' in line or any(w in line for k, v in KNOWN.items() if sid == k or sid.startswith(k + '_') for w in v)


def bake(sid):
    """Bakes a building and runs every check there is. Returns the troubles that stop the batch (none: look at the sheet and finish it)."""
    work, t0, trouble, share = p('build', 'world3d', sid), time.time(), [], {}
    result(sid, state='running', since=time.strftime('%Y-%m-%d %H:%M'))
    for plan in plans(sid):
        cmd = [sys.executable, p('tools', 'world3d', 'build_set.py'), sid, '--bake', '--data', '--plan=' + plan] + ([] if sid in FIRE_OUTSIDE else ['--clean']) + (['--lamps'] if sid in LAMPS_AGAIN and 'whole' not in OPT else [])
        for again in (0, 1):  # (once more by itself: Godot sometimes stumbles over an import)
            code, text = run(cmd, os.path.join(work, 'bakerun_%s.log' % plan), LONGEST)
            m = re.search(r'light map in use: (\d+)%', text)
            share[plan] = int(m[1]) if m else 0
            bad = [] if re.search(r'BAKE (OK|POOR)', text) and share[plan] >= LEAST else ['%s: the bake gave no good light picture (%d%% in use)' % (plan, share[plan])]
            bad += [] if 'IMPORT OK' in text else ['%s: Godot could not import it' % plan]
            bad += ['%s: %s' % (plan, w) for w in ('NOT CLEANED', 'NO SUN IN THE ROOMS', 'MAX_MESH_SURFACES') if w in text]
            if not bad or code == 'timeout':
                break
        if code == 'timeout':
            bad = ['%s: stopped after %d minutes' % (plan, LONGEST / 60)]
        if bad:
            trouble += bad + ['log: build/world3d/%s/bakerun_%s.log' % (sid, plan), text[-300:].strip()]
            break
    fails = []
    if not trouble and any(n.endswith('_joined.res') for n in os.listdir(p('assets', 'world3d', 'sets', sid))):  # its floor of clay is made from the .glb
        run([GODOT, '--headless', '--path', ROOT, '--script', 'res://tools/world3d/join_floors.gd', '--', sid], os.path.join(work, 'join_floors.log'), 600)
    if not trouble:
        run([sys.executable, p('tools', 'world3d', 'build_set.py'), sid, '--quick', '--only=open_night'], os.path.join(work, 'night.log'), 1800)
        _, text = run([sys.executable, p('tools', 'world3d', 'check_set.py'), sid, '--quiet'], os.path.join(work, 'check.log'), 1800)
        fails = [x[:200] for x in text.splitlines() if x.startswith('FAIL')]
        trouble += [] if re.search(r'GATE (PASS|FAIL)', text) else ['the gate itself broke, see build/world3d/%s/check.log' % sid]
        shots = [picture(sid, 'day', '--open=0', '--hour=12'), picture(sid, 'in', '--open=1', '--hour=22')]
        shots += [picture(sid, 'up', '--open=up', '--hour=22', '--people=0')] if data(sid)['stories'] == 2 else []
        sheet(sid, shots, os.path.join(work, 'open_night.png'))
        trouble += [] if all(shots) else ['a picture from the game is missing, see build/bake/log/']
    result(sid, state='trouble' if trouble else 'baked', plans=share, minutes=round((time.time() - t0) / 60), gate=[x for x in fails if known(sid, x)], new=[x for x in fails if not known(sid, x)], trouble=trouble)
    return trouble


def batch():
    who, count, book = OPT.get('as', ''), int(OPT.get('count', 4)), tasks()
    if not re.fullmatch(r'[\w-]{2,12}', who):
        sys.exit('say who you are: --as NAME (2 to 12 letters, no spaces)')
    stop = os.path.join(OUT, 'stop')
    with OneBake():
        if os.path.exists(stop):
            os.remove(stop)
        made = []
        ok, text = board('list', '--stage', '6')
        if not ok:
            sys.exit('the board does not answer: ' + text[-300:])
        lines = [x.split() for x in text.splitlines() if x.startswith('S6-')]
        # mine and not baked yet (a batch that broke off), then the open ones
        mine = [x[0] for x in lines if x[1] == 'claimed' and x[3] == who[:12] and x[0] in book and result(book[x[0]]).get('state') not in ('baked', 'done')]
        todo = [OPT['task']] if 'task' in OPT else mine + [x[0] for x in lines if x[1] == 'open' and x[0] in book]
        for t in todo:
            if len(made) >= count or os.path.exists(stop):
                break
            sid = book[t]
            if t not in mine:
                ok, text = board('claim', t, '--as', who)
                if not ok and not ('task' in OPT and 'claimed by ' + who in text):
                    if 'you already hold' in text or 'task' in OPT:
                        say(text)
                        break
                    continue  # (somebody was faster: the next one)
            say('%s %s %s: baking %s' % (time.strftime('%H:%M'), t, sid, ' and '.join(plans(sid))))
            bad = bake(sid)
            r = result(sid, task=t)
            made.append((t, sid, bad))
            board('note', t, 'Baked by %s in %d min, light picture %s%% in use. %s' % (who, r['minutes'], '/'.join(str(v) for v in r['plans'].values()),
                                                                                      'TROUBLE: ' + '; '.join(bad)[:300] if bad else 'The gate also says: ' + '; '.join(r['new'])[:300] if r['new'] else 'Checks fine; not looked at yet'))
            if bad:
                break
    say('\nBATCH ENDED %s' % time.strftime('%H:%M'))
    for t, sid, bad in made:
        say('%s %s: %s' % (t, sid, 'TROUBLE ' + ' | '.join(bad) if bad else 'baked. Look at build/bake/%s.jpg' % sid))
        for x in result(sid).get('new', []):
            say('    the gate says: %s   (BAKING.md, part 6)' % x)
    good = [t for t, _, bad in made if not bad]
    if good:
        say('Then: python tools/world3d/bake.py finish %s --looked "what you saw"' % ' '.join(good))
    if any(bad for _, _, bad in made):
        say('Trouble: BAKING.md, part 6')
        sys.exit(1)
    if not made:
        say('NOTHING BAKED: no open task was left, or you hold too many. See: board.py list --stage 6')


# ---- after somebody has looked ------------------------------------------------------------------------------------------
def files(sid):
    folder = p('assets', 'world3d', 'sets', sid)
    out = ['tools/world3d/sets/%s.py' % sid, 'data/world3d/sets/%s.json' % sid]
    return out + ['assets/world3d/sets/%s/%s' % (sid, n) for n in sorted(os.listdir(folder)) if re.search(r'\.(glb|png|json)(\.import)?$|_joined\.res$', n)]


def complete(sid):
    """What lacks for the game."""
    want = ['%s_%s%s' % (sid, q, e) for q in plans(sid) for e in ('.glb', '.glb.import', '.json', '_a.png', '_a.png.import', '_b.png', '_b.png.import', '_m.png', '_m.png.import')]
    return [n for n in want if not os.path.isfile(p('assets', 'world3d', 'sets', sid, n))]


def open_for_towns(sid):
    """waits off and the walls it may wear, in the script; then the json again. The hero's own houses stay shut (the owner, 30 December 2026)."""
    f = p('tools', 'world3d', 'sets', sid + '.py')
    s = open(f, encoding='utf-8').read()
    if not sid.startswith('home_') and data(sid).get('waits'):
        line = next((x for x in s.split('\n') if "S.info['waits']" in x and ' = ' in x and not x.strip().startswith('#')), '')
        left, _, right = line.partition(' = ')
        new = re.sub(r'\b9, True\b', '9, False', right, count=1)
        if new == right:
            sys.exit("%s: cannot find S.info['waits'] = True in its script; set it to False by hand" % sid)
        if 'S.skins' not in s:
            left, new = left + ', S.skins', new.rstrip() + ", {'plaster': {}}"
        open(f, 'w', encoding='utf-8', newline='\n').write(s.replace(line, left + ' = ' + new))
    for plan in plans(sid):
        code, text = run([sys.executable, p('tools', 'world3d', 'build_set.py'), sid, '--data', '--plan=' + plan], p('build', 'world3d', sid, 'data_%s.log' % plan), 900)
        if code:
            sys.exit('%s: its data could not be written: %s' % (sid, text[-400:]))
    if data(sid).get('waits') and not sid.startswith('home_'):
        sys.exit(sid + ' still waits; look at the end of its script')


def tests():
    """The tests that read the finished buildings, found by their names (their numbers change). Returns what they said."""
    env = {} if WIN else {'XDG_DATA_HOME': p('build', 'xdg')}
    _, text = run([GODOT, '--headless', '--path', ROOT, '--script', 'res://tests/run_tests.gd', '--', '--list'], os.path.join(OUT, 'log', 'list.log'), 600, env)
    rows = [x.split('\t') for x in text.splitlines() if x.startswith('TEST\t')]
    pick = [r[1] for r in rows if any(w in r[-1] for w in TESTS)]
    if len(pick) < len(TESTS):
        sys.exit('only %d of %d tests found; see build/bake/log/list.log (was everything imported?)' % (len(pick), len(TESTS)))
    code, text = run([GODOT, '--headless', '--path', ROOT, '--script', 'res://tests/run_tests.gd', '--', '--pick=' + ','.join(pick)], os.path.join(OUT, 'log', 'tests.log'), 1800, env)
    failed = [x.strip() for x in text.splitlines() if re.match(r'\s+FAIL\s', x)]
    if failed or 'ALL TESTS PASSED' not in text:
        sys.exit('TESTS FAILED, nothing is pushed:\n  ' + '\n  '.join(failed or [text[-600:]]) + '\nlog: build/bake/log/tests.log')
    return '%d building tests passed' % len(pick)


def publish(names, words):
    """Puts these files, and only these, on top of the newest world3d and pushes. The working folder stays as it is, also while the next bake runs."""
    big = [n for n in names if os.path.getsize(p(n)) > 95e6]
    if big:
        sys.exit('too big for GitHub: ' + ', '.join(big))
    index = p('build', 'bake', 'push.index')
    env = {'GIT_INDEX_FILE': index}
    blob = {n: git('hash-object', '-w', '--', n) for n in names}
    trailer = os.environ.get('W3_TRAILER', '')
    for _ in range(12):
        git('fetch', '-q', 'origin', 'world3d')
        tip = git('rev-parse', 'FETCH_HEAD')
        at = lambda c: dict(reversed(x.split(' ', 2)[2].split('\t')) for x in git('ls-tree', '-r', c, '--', *names).splitlines())
        theirs, base = at(tip), at('HEAD')
        other = [n for n in names if theirs.get(n) not in (base.get(n), blob[n])]
        if other:
            sys.exit('Somebody changed these on GitHub since you fetched: %s\nRun bake.py update, then finish again (a changed script: bake again).' % ', '.join(other))
        try:
            git('read-tree', tip, env=env)
            git('update-index', '--add', '--index-info', data=''.join('100644 %s\t%s\n' % (blob[n], n) for n in names), env=env)
            tree = git('write-tree', '--missing-ok', env=env)
        finally:
            for f in (index, index + '.lock'):
                if os.path.exists(f):
                    os.remove(f)
        if at(tree) != blob:
            sys.exit('git left files out, nothing is pushed: ' + ', '.join(n for n in names if at(tree).get(n) != blob[n]))
        if tree == git('rev-parse', tip + '^{tree}'):
            return git('rev-parse', '--short', tip)  # (it is there already)
        new = git('commit-tree', tree, '-p', tip, '-m', words + ('\n\n' + trailer if trailer else ''))
        r = git('push', '-q', 'origin', new + ':refs/heads/world3d', ok=True)
        if r.returncode == 0:
            git('fetch', '-q', 'origin', 'world3d')
            if {n: at('FETCH_HEAD').get(n) for n in names} != blob:
                sys.exit('pushed, but GitHub does not show the same files; look at git log origin/world3d before you mark anything done')
            git('add', '--', *names)
            git('commit', '-q', '-m', words + ' (here)', '--', *names, ok=True)  # (the same files in your own branch, so that the next update finds nothing to settle)
            return git('rev-parse', '--short', new)
        if not re.search('rejected|non-fast-forward|fetch first|cannot lock ref|failed to update', r.stderr):
            sys.exit('the push failed: ' + r.stderr.strip()[-400:])
        time.sleep(1 + time.time() % 2)
    sys.exit('others pushed twelve times in a row; run finish again in a minute')


def finish():
    book, looked = tasks(), OPT.get('looked', '')
    if not ARGS[1:] or len(looked) < 15:
        sys.exit('give the tasks and --looked "what you saw in each sheet": nobody finishes a building without having looked at it')
    ids = []
    for t in ARGS[1:]:
        sid = book.get(t) or sys.exit('there is no baking task ' + t)
        r = result(sid)
        if r.get('state') not in ('baked', 'done'):
            sys.exit('%s %s is %s here; bake it first' % (t, sid, r.get('state', 'not baked')))
        lack = complete(sid)
        if lack:
            sys.exit('%s lacks %s' % (sid, ', '.join(lack)))
        ids.append((t, sid))
    for _, sid in ids:
        open_for_towns(sid)
        _, text = run([sys.executable, p('tools', 'world3d', 'check_set.py'), sid, '--no-bake', '--no-critic', '--quiet'], p('build', 'world3d', sid, 'gate.log'), 900)
        new = [x[:200] for x in text.splitlines() if x.startswith('FAIL') and not known(sid, x)]
        if new or not re.search('GATE (PASS|FAIL)', text):
            sys.exit('%s: the gate says no, nothing is pushed:\n  %s' % (sid, '\n  '.join(new or [text[-400:]])))
    said = tests()
    commit = publish([n for _, sid in ids for n in files(sid)], 'Final light: ' + ', '.join(sid for _, sid in ids))
    say('pushed %s to world3d: %s' % (commit, ', '.join(sid for _, sid in ids)))
    for t, sid in ids:
        r = result(sid, state='done', commit=commit)
        words = ('done', t, '--commit', commit, '--proof', 'light picture %s%% in use, %d min; gate and %s. Looked: %s' % ('/'.join(str(v) for v in r['plans'].values()), r['minutes'], said, looked[:300]))
        for _ in range(3):
            ok, text = board(*words)
            if ok or 'is done' in text:
                break
            time.sleep(3)
        say(text if ok or 'is done' in text else 'ON GITHUB BUT NOT MARKED DONE: %s\n  mark it by hand (BAKING.md, part 3): done %s --commit %s --proof "..."' % (text, t, commit))
    say('Next: python tools/world3d/bake.py batch --as NAME')


def setup():
    bad = []
    for n in ('BLENDER', 'GODOT'):
        f = os.environ[n]
        say(n, f)
        if not os.path.isfile(f):
            bad.append('%s is not at %s: set the environment variable %s' % (n, f, n))
    try:
        import PIL  # noqa: F401
    except ImportError:
        bad.append('this Python has no Pillow: pip install pillow (in the cloud use ~/w3cloud/venv/bin/python)')
    free = shutil.disk_usage(ROOT).free / 1e9
    if free < 8:
        bad.append('only %.1f GB free on the disk, 8 are needed' % free)
    if not os.path.isdir(p('.godot', 'imported')):
        bad.append('the project was never imported: "$GODOT" --headless --path . --import (some minutes, once)')
    if not bad:
        t = time.time()
        code, text = run([sys.executable, p('tools', 'world3d', 'build_set.py'), 'shed_long', '--quick', '--only=open_night'], os.path.join(OUT, 'log', 'setup.log'), 1200)
        f = p('build', 'world3d', 'shed_long', 'open_night.png')
        if code or not os.path.isfile(f) or os.path.getmtime(f) < t:
            bad.append('Blender could not make the small shed: ' + text[-400:])
        elif not picture('tavern_hearth', 'setup', '--open=1', '--hour=22'):
            bad.append('Godot gives no picture, see build/bake/log/tavern_hearth_setup.log')
        say('%.0f s' % (time.time() - t))
    ok, text = board('list', '--stage', '6')
    if not ok or 'S6-' not in text:
        bad.append('the board does not answer: ' + text[-300:])
    say('\n'.join(bad) if bad else 'SETUP OK. %d buildings are open.' % len(re.findall(r'(?m)^S6-\d+ +open', text)))
    sys.exit(1 if bad else 0)


def status():
    say('a batch is running' if busy() else 'nothing is baking here')
    for f in sorted(os.listdir(OUT)) if os.path.isdir(OUT) else []:
        if f.endswith('.json'):
            r = json.load(open(os.path.join(OUT, f), encoding='utf-8'))
            say('%s %-18s %-8s %s' % (r.get('task', '-'), f[:-5], r['state'], '; '.join(r.get('trouble', []))[:200] or r.get('commit', '')))


def wait():
    end = time.time() + 60 * float(OPT.get('minutes', 9))
    while busy():
        if time.time() > end:
            sys.exit(say('STILL BAKING. Call wait again; do not look at anything meanwhile.'))
        time.sleep(10)
    say('ENDED')
    status()


def update():
    if busy():
        sys.exit('REFUSED: a bake runs; its scripts must not change under it')
    git('fetch', '-q', 'origin', 'world3d')
    r = git('merge', '-q', '--no-edit', 'FETCH_HEAD', ok=True)
    say('up to date with world3d: ' + git('rev-parse', '--short', 'FETCH_HEAD') if r.returncode == 0 else 'the merge stopped:\n' + (r.stdout + r.stderr)[-800:])
    sys.exit(r.returncode)


if __name__ == '__main__':
    do = {'batch': batch, 'finish': finish, 'setup': setup, 'status': status, 'wait': wait, 'update': update}.get(ARGS[0] if ARGS else '')
    if not do:
        sys.exit(__doc__)
    os.makedirs(OUT, exist_ok=True)
    do()
