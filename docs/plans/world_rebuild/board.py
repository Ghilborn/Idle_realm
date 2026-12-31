#!/usr/bin/env python3
"""The task board of the world rebuild. Agents claim work here and report it here.

  python docs/plans/world_rebuild/board.py next [--stage 1]            tasks that can be claimed now
  python docs/plans/world_rebuild/board.py show S1-04                  the task's instructions
  python docs/plans/world_rebuild/board.py claim S1-04 --as NAME       take it (refused when it is not free)
       ... --early "the owner's words"                                 also when a task it needs is open: only when the owner asked for it
  python docs/plans/world_rebuild/board.py note S1-04 "what happened"  progress; write one at least every hour
  python docs/plans/world_rebuild/board.py done S1-04 --commit HASH --proof "commands run and their results"
  python docs/plans/world_rebuild/board.py approve S1-04 --words "what the owner wrote"   only with the owner's own yes
  python docs/plans/world_rebuild/board.py part S4-07 --commit HASH --words "what the owner wrote" --left "what is still to do"
                                                                       a part is approved and on GitHub, the task stays open
  python docs/plans/world_rebuild/board.py redo S1-04 --why "..."      the owner or a check sent it back
  python docs/plans/world_rebuild/board.py block S1-04 --why "..."     cannot go on, or set aside by the owner; it says what is needed
  python docs/plans/world_rebuild/board.py release S1-04 --why "..."   give it back
  python docs/plans/world_rebuild/board.py list [--stage 1] [--state open]
  python docs/plans/world_rebuild/board.py stale [--hours 4]           claims with no note for that long
  python docs/plans/world_rebuild/board.py check                       is the plan itself sound?

The tasks are written in stages/*.md. What happened to them is kept in board_state.json (never edit it by hand), and
BOARD.md is made from both. In a worktree this script uses the main checkout's board, so everybody sees the same one.
With W3_SHARED=1 (the command `w3` of the cloud helpers sets it) the board is the one on the branch world3d on GitHub: it is
read from there, and each change is pushed there as a small commit of its own, never forced. Your own files stay as they are.
"""
import argparse, json, os, re, subprocess, sys, time
from datetime import datetime
from fnmatch import fnmatch

for s in (sys.stdout, sys.stderr):
    s.reconfigure(encoding='utf-8', errors='replace')
HERE = os.path.dirname(os.path.abspath(__file__))
STATES = ('open', 'claimed', 'blocked', 'review', 'done')
HOURS = {'S': 0.25, 'M': 0.5, 'L': 1.0, 'XL': 2.0}  # agent time, without waiting for bakes; a planning guess


def home():
    """The board's folder in the main checkout (worktrees share it)."""
    if os.environ.get('W3_BOARD'):
        return os.environ['W3_BOARD']
    try:
        git = subprocess.run(['git', 'rev-parse', '--path-format=absolute', '--git-common-dir'], cwd=HERE, capture_output=True, text=True, check=True).stdout.strip()
        there = os.path.join(os.path.dirname(git), 'docs', 'plans', 'world_rebuild')
        if os.path.isdir(there):
            return there
    except (OSError, subprocess.CalledProcessError):
        pass
    return HERE


HOME = home()
SHARED = os.environ.get('W3_SHARED') == '1'
BRANCH, PLAN = 'world3d', 'docs/plans/world_rebuild/'
LIGHT, HOLD = 6, 6  # stage 6 is the final light: every building there is approved and waits for nothing, and a helper may hold six at once (tools/world3d/bake.py)
STATE = os.path.join(HOME, 'board_state.json')
LOCK = os.path.join(HOME, 'board.lock')


def now():
    return datetime.now().strftime('%Y-%m-%d %H:%M')


def die(msg):
    print('REFUSED: ' + msg)
    sys.exit(1)


def git(*a, data=None, env=None, ok=False):
    r = subprocess.run(['git', *a], cwd=HOME, input=data, capture_output=True, text=True, encoding='utf-8', env=dict(os.environ, **(env or {})))
    if r.returncode and not ok:
        die('git %s: %s' % (a[0], r.stderr.strip()[-400:]))
    return r if ok else r.stdout.strip()


def fetch():
    """The newest board from GitHub: (commit, stage files, state)."""
    git('fetch', '-q', 'origin', BRANCH)
    tip = git('rev-parse', 'FETCH_HEAD')
    names = [n for n in git('ls-tree', '--name-only', '--full-tree', tip, PLAN + 'stages/').split('\n') if n.endswith('.md')]
    return tip, {n.rsplit('/', 1)[1]: git('show', '%s:%s' % (tip, n)) for n in names}, json.loads(git('show', tip + ':' + PLAN + 'board_state.json'))


def publish(tip, st, ts, words):
    """Pushes the two board files on top of `tip`. False when somebody was faster."""
    index = os.path.join(HOME, 'board.index')
    env = {'GIT_INDEX_FILE': index}
    try:
        git('read-tree', tip, env=env)
        for name, text in (('board_state.json', state_text(st)), ('BOARD.md', board_text(st, ts))):
            blob = git('hash-object', '-w', '--stdin', data=text)
            git('update-index', '--add', '--cacheinfo', '100644,%s,%s' % (blob, PLAN + name), env=env)
        tree = git('write-tree', '--missing-ok', env=env)
    finally:
        for f in (index, index + '.lock'):
            if os.path.exists(f):
                os.remove(f)
    new = git('commit-tree', tree, '-p', tip, '-m', 'Board: ' + words)
    r = git('push', '-q', 'origin', '%s:refs/heads/%s' % (new, BRANCH), ok=True)
    if r.returncode and not re.search('rejected|non-fast-forward|fetch first|cannot lock ref|failed to update', r.stderr):
        die('the push of the board failed: ' + r.stderr.strip()[-400:])
    return r.returncode == 0


class Lock:
    """One change at a time, also between processes."""
    def __enter__(self):
        for _ in range(200):
            try:
                os.close(os.open(LOCK, os.O_CREAT | os.O_EXCL))
                return self
            except (FileExistsError, PermissionError):
                try:
                    if time.time() - os.path.getmtime(LOCK) > 60:  # (its owner died)
                        os.remove(LOCK)
                except OSError:
                    pass
                time.sleep(0.05)
        die('the board is locked; if no other board.py runs, delete ' + LOCK)

    def __exit__(self, *_):
        try:
            os.remove(LOCK)
        except OSError:
            pass


def tasks(files=None):
    """Every task of stages/*.md, in order: id -> {title, stage, needs, owns, size, gate, text}."""
    out = {}
    if files is None:
        folder = os.path.join(HOME, 'stages')
        files = {f: open(os.path.join(folder, f), encoding='utf-8').read() for f in os.listdir(folder) if f.endswith('.md')}
    for f in sorted(files):
        src = files[f]
        parts = re.split(r'^### (S\d-\d\d\d?) (.+)$', src, flags=re.M)
        for i in range(1, len(parts), 3):
            tid, title, body = parts[i], parts[i + 1].strip(), re.split(r'^## ', parts[i + 2], flags=re.M)[0].strip()
            t = {'title': title, 'stage': int(tid[1]), 'file': 'stages/' + f, 'text': body, 'needs': [], 'owns': [], 'size': 'M', 'gate': ''}
            for key, val in re.findall(r'^(needs|owns|size|gate): *(.*)$', body, flags=re.M):
                val = val.strip()
                if key in ('needs', 'owns'):
                    t[key] = [v.strip().strip('`') for v in val.split(',') if v.strip() not in ('', '-')]
                else:
                    t[key] = '' if val == '-' else val
            if tid in out:
                die('two tasks are called ' + tid)
            out[tid] = t
    return out


def load():
    try:
        return json.load(open(STATE, encoding='utf-8'))
    except FileNotFoundError:
        return {}


def of(st, tid):
    return st.setdefault(tid, {'state': 'open', 'by': '', 'since': '', 'log': []})


def state_text(st):
    return json.dumps(dict(sorted((k, v) for k, v in st.items() if v['log'])), indent=1, ensure_ascii=False)


def save(st, ts):
    tmp = STATE + '.tmp'
    with open(tmp, 'w', encoding='utf-8', newline='\n') as f:
        f.write(state_text(st))
    os.replace(tmp, STATE)
    write_board(st, ts)


def ready(tid, ts, st):
    return [n for n in ts[tid]['needs'] if of(st, n)['state'] != 'done']


def clash(tid, ts, st):
    """A claimed task that owns some of the same files."""
    for other, o in ts.items():
        if other != tid and of(st, other)['state'] == 'claimed':
            for a in ts[tid]['owns']:
                for b in o['owns']:
                    if a == b or fnmatch(a, b) or fnmatch(b, a):
                        return other, a
    return None


def board_text(st, ts):
    mark = {'open': ' ', 'claimed': '~', 'blocked': '!', 'review': '?', 'done': 'x'}
    n = {s: sum(of(st, t)['state'] == s for t in ts) for s in STATES}
    part = {k for k in ts if of(st, k)['state'] != 'done' and of(st, k).get('part')}
    new = [t for k, t in ts.items() if of(st, k)['state'] != 'done' and k not in part]
    rows = ['# World rebuild: task board', '', 'Made by `board.py`; do not edit by hand. The instructions are in `GUIDE.md` and `stages/`.', '',
            '**%d of %d done.** Of the other %d, %d have a part that the owner approved and that is on GitHub (`+`), and %d have no such mark (a guess: %d hours). Claimed now: %d. Waiting for the owner: %d. Blocked or set aside: %d.'
            % (n['done'], len(ts), len(ts) - n['done'], len(part), len(new), round(sum(HOURS[t['size']] for t in new)), n['claimed'], n['review'], n['blocked']), '',
            '`[x]` done: on GitHub and approved. `[+]` a part is approved and in, the last column says what is LEFT. `[~]` claimed (`[~+]` with a part in), `[?]` waiting for the owner, `[!]` blocked or set aside, `[ ]` open (ready when everything it needs is done).',
            '']
    for name in ('BOARD_NOTE.md', 'PAUSED.md'):    # written by hand: what the table cannot say; PAUSED.md only while work is paused
        if os.path.exists(os.path.join(HOME, name)):
            with open(os.path.join(HOME, name), encoding='utf-8') as f:
                rows[4:4] = [f.read().strip(), '']
    stage = 0
    for k, t in ts.items():
        if t['stage'] != stage:
            stage = t['stage']
            own = [x for x in ts if ts[x]['stage'] == stage]
            rows += ['', '## Stage %d (%d of %d done%s)' % (stage, sum(of(st, x)['state'] == 'done' for x in own), len(own), ', %d more in part' % len(part & set(own)) if part & set(own) else ''), '',
                     '| | Task | What | Size | Needs | Who | Last word |', '|---|---|---|---|---|---|---|']
        s = of(st, k)
        last = s['log'][-1][1].replace('|', '/').replace('\n', ' ')[:110 if s['state'] == 'done' else 220] if s['log'] else ''
        if k in part:
            last = 'LEFT: ' + s['part']['left'].replace('|', '/').replace('\n', ' ')
        sign = mark[s['state']] if k not in part else '+' if s['state'] == 'open' else mark[s['state']] + '+'
        free = ' **ready**' if s['state'] == 'open' and not ready(k, ts, st) else ''
        rows.append('| [%s] | %s | %s%s%s | %s | %s | %s | %s |' % (sign, k, t['title'], ' (owner approves)' if t['gate'] == 'owner' else '', free, t['size'],
                                                                    (', '.join(t['needs']) if len(t['needs']) < 30 else '%d tasks, %s to %s' % (len(t['needs']), t['needs'][0], t['needs'][-1])) or '-', s['by'] or '-', last))
    return '\n'.join(rows) + '\n'


def write_board(st, ts):
    with open(os.path.join(HOME, 'BOARD.md'), 'w', encoding='utf-8', newline='\n') as f:
        f.write(board_text(st, ts))


def check(ts, st):
    bad = []
    seen = {}

    def walk(k, trail):
        if k in trail:
            bad.append('a ring of needs: ' + ' > '.join(trail + [k]))
            return
        if seen.get(k):
            return
        for n in ts[k]['needs']:
            if n not in ts:
                bad.append('%s needs %s, which does not exist' % (k, n))
            else:
                walk(n, trail + [k])
        seen[k] = True
    for k, t in ts.items():
        walk(k, [])
        if t['size'] not in HOURS:
            bad.append('%s has no proper size' % k)
        if not t['owns']:
            bad.append('%s owns no files' % k)
        for word in ('**Steps**', '**Checks**'):
            if word not in t['text']:
                bad.append('%s has no %s' % (k, word))
    gates = {}  # the last owner's gate of each stage: everything in the next stage has to wait for it
    for k, t in ts.items():
        if t['gate'] == 'owner':
            gates[t['stage']] = k

    def under(k, seen_):
        for n in ts[k]['needs']:
            if n in ts and n not in seen_:
                seen_.add(n)
                under(n, seen_)
        return seen_
    if not bad:
        for k, t in ts.items():
            g = gates.get(t['stage'] - 1)
            if g and t['stage'] != LIGHT and of(st, g)['state'] != 'done' and g not in under(k, set()):
                bad.append('%s could start before the owner has approved stage %d (%s)' % (k, t['stage'] - 1, g))
    return bad


def change(a, ts, st):
    """Does claim, note, done and the others to the state, or refuses. Returns what to print."""
    t, s = ts[a.task], of(st, a.task)
    say = ''

    def log(line):
        s['log'].append([now(), line])
    if a.do == 'claim':
        if not a.who:
            die('say who you are: --as NAME')
        if s['state'] != 'open':
            die('%s is %s%s' % (a.task, s['state'], ' by ' + s['by'] if s['by'] else ''))
        wait = ready(a.task, ts, st)
        if wait and len(a.early) < 2:
            die('%s needs %s first (--early "..." only with the owner\'s own words)' % (a.task, ', '.join(wait)))
        c = clash(a.task, ts, st)
        if c:
            die('%s is being worked on and owns %s too' % c)
        mine = [k for k in ts if of(st, k)['state'] == 'claimed' and of(st, k)['by'] == a.who]
        light = [k for k in mine if ts[k]['stage'] == LIGHT]
        if len(mine) > len(light) or mine and t['stage'] != LIGHT:
            die('you already hold %s: finish, block or release it first' % mine[0])
        if len(light) >= HOLD:
            die('you already hold %d buildings: look at them and finish them first (BAKING.md)' % len(light))
        s.update(state='claimed', by=a.who, since=now())
        log('claimed by ' + a.who + (', ahead of its turn; the owner: "%s"' % a.early if wait else ''))
        say = ('%s is yours. Its instructions:\n\n%s %s\n\n%s' % (a.task, a.task, t['title'], t['text']))
    elif a.do == 'note':
        if s['state'] not in ('claimed', 'blocked', 'review'):
            die('%s is %s; claim it first' % (a.task, s['state']))
        if not a.text:
            die('say something: note %s "..."' % a.task)
        log(a.text)
    elif a.do == 'done':
        if s['state'] != 'claimed':
            die('%s is %s, not claimed' % (a.task, s['state']))
        if SHARED and not a.commit:
            a.commit = git('rev-parse', '--short', 'HEAD')
        if len(a.proof) < 15 or not a.commit:
            die('give --commit HASH and --proof "the commands you ran and what they printed"')
        s['state'] = 'review' if t['gate'] == 'owner' else 'done'
        log('%s, commit %s: %s' % ('ready for the owner' if t['gate'] == 'owner' else 'done', a.commit, a.proof))
    elif a.do == 'approve':
        if s['state'] != 'review':
            die('%s is %s, not waiting for the owner' % (a.task, s['state']))
        if len(a.words) < 2:
            die('quote the owner: --words "..."')
        s['state'] = 'done'
        log('approved by the owner: "%s"' % a.words)
    elif a.do == 'part':
        if s['state'] == 'done':
            die('%s is done' % a.task)
        if not a.commit or len(a.words) < 2 or len(a.left) < 5:
            die('give --commit HASH, --words "the owner\'s yes" and --left "what is still to do"')
        s['part'] = {'commit': a.commit, 'words': a.words, 'left': a.left}
        log('a part is approved and in, commit %s: "%s". LEFT: %s' % (a.commit, a.words, a.left))
        say = '%s: a part is approved and in; the task stays %s' % (a.task, s['state'])
    elif a.do in ('redo', 'block', 'release'):
        if not a.why:
            die('say why: --why "..."')
        fits = {'redo': ('review', 'done'), 'block': ('claimed', 'open'), 'release': ('claimed', 'blocked')}[a.do]
        if s['state'] not in fits:
            die('%s is %s' % (a.task, s['state']))
        s['state'] = {'redo': 'open', 'block': 'blocked', 'release': 'open'}[a.do]
        log('%s: %s' % ({'redo': 'sent back', 'block': 'BLOCKED', 'release': 'given back'}[a.do], a.why))
        if a.do != 'block':
            s['by'] = ''
    return say or '%s is now %s' % (a.task, s['state'])


def main():
    p = argparse.ArgumentParser(description='The task board of the world rebuild.')
    p.add_argument('do', choices=['next', 'list', 'show', 'claim', 'note', 'done', 'approve', 'redo', 'block', 'release', 'part', 'stale', 'check', 'board'])
    p.add_argument('task', nargs='?', default='')
    p.add_argument('text', nargs='?', default='')
    p.add_argument('--as', dest='who', default='')
    p.add_argument('--stage', type=int, default=0)
    p.add_argument('--state', default='')
    p.add_argument('--commit', default='')
    p.add_argument('--proof', default='')
    p.add_argument('--words', default='')
    p.add_argument('--why', default='')
    p.add_argument('--left', default='')
    p.add_argument('--early', default='')
    p.add_argument('--hours', type=float, default=4.0)
    a = p.parse_args()
    tip, st0 = '', None
    if SHARED and a.do not in ('check', 'board'):
        tip, files, st0 = fetch()
        ts = tasks(files)
    else:
        ts = tasks()
    if a.do == 'check':
        bad = check(ts, load())
        print('\n'.join(bad) if bad else 'SOUND: %d tasks, %d hours' % (len(ts), sum(HOURS[t['size']] for t in ts.values())))
        for s in sorted({t['stage'] for t in ts.values()}):
            own = [t for t in ts.values() if t['stage'] == s]
            print('  stage %d: %2d tasks, %3d hours' % (s, len(own), sum(HOURS.get(t['size'], 0) for t in own)))
        sys.exit(1 if bad else 0)
    if a.do in ('next', 'list', 'stale', 'board', 'show'):
        st = st0 if SHARED and st0 is not None else load()
        if a.do == 'board':
            with Lock():
                write_board(st, ts)
            print('BOARD.md written')
        elif a.do == 'show':
            if a.task not in ts:
                die('there is no task ' + a.task)
            t, s = ts[a.task], of(st, a.task)
            print('%s %s   [%s%s]   %s\n\n%s\n' % (a.task, t['title'], s['state'], ' by ' + s['by'] if s['by'] else '', t['file'], t['text']))
            for w, line in s['log']:
                print('  %s  %s' % (w, line))
        else:
            any_ = False
            for k, t in ts.items():
                s = of(st, k)
                if a.stage and t['stage'] != a.stage or a.state and s['state'] != a.state:
                    continue
                if a.do == 'next':
                    if s['state'] != 'open' or ready(k, ts, st):
                        continue
                    c = clash(k, ts, st)
                    print('%s  %-2s %s%s' % (k, t['size'], t['title'], '   (wait: %s holds %s)' % c if c else ''))
                elif a.do == 'stale':
                    if s['state'] != 'claimed' or time.time() - datetime.strptime(s['log'][-1][0], '%Y-%m-%d %H:%M').timestamp() < a.hours * 3600:
                        continue
                    print('%s  %s  last word %s: %s' % (k, s['by'], s['log'][-1][0], s['log'][-1][1]))
                else:
                    print('%s  %-8s %-2s %-12s %s' % (k, s['state'], t['size'], s['by'][:12], t['title']))
                any_ = True
            if not any_:
                print('nothing')
        return
    if a.task not in ts:
        die('there is no task ' + (a.task or '(none given)'))
    if SHARED:
        for _ in range(12):  # (somebody else's change came first: look again, and decide again)
            say = change(a, ts, st0)
            if publish(tip, st0, ts, '%s %s%s' % (a.task, a.do, ' by ' + a.who if a.who else '')):
                print(say)
                return
            time.sleep(0.5 + time.time() % 1.5)
            tip, files, st0 = fetch()
            ts = tasks(files)
        die('the board was changed by others twelve times in a row; try again')
    with Lock():
        st = load()
        say = change(a, ts, st)
        save(st, ts)
    print(say)


main()
