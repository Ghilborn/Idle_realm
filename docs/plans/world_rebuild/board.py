#!/usr/bin/env python3
"""The task board of the world rebuild. Agents claim work here and report it here.

  python docs/plans/world_rebuild/board.py next [--stage 1]            tasks that can be claimed now
  python docs/plans/world_rebuild/board.py show S1-04                  the task's instructions
  python docs/plans/world_rebuild/board.py claim S1-04 --as NAME       take it (refused when it is not free)
  python docs/plans/world_rebuild/board.py note S1-04 "what happened"  progress; write one at least every hour
  python docs/plans/world_rebuild/board.py done S1-04 --commit HASH --proof "commands run and their results"
  python docs/plans/world_rebuild/board.py approve S1-04 --words "what the owner wrote"   only with the owner's own yes
  python docs/plans/world_rebuild/board.py redo S1-04 --why "..."      the owner or a check sent it back
  python docs/plans/world_rebuild/board.py block S1-04 --why "..."     cannot go on; it says what is needed
  python docs/plans/world_rebuild/board.py release S1-04 --why "..."   give it back
  python docs/plans/world_rebuild/board.py list [--stage 1] [--state open]
  python docs/plans/world_rebuild/board.py stale [--hours 4]           claims with no note for that long
  python docs/plans/world_rebuild/board.py check                       is the plan itself sound?

The tasks are written in stages/*.md. What happened to them is kept in board_state.json (never edit it by hand), and
BOARD.md is made from both. In a worktree this script uses the main checkout's board, so everybody sees the same one.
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
STATE = os.path.join(HOME, 'board_state.json')
LOCK = os.path.join(HOME, 'board.lock')


def now():
    return datetime.now().strftime('%Y-%m-%d %H:%M')


def die(msg):
    print('REFUSED: ' + msg)
    sys.exit(1)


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


def tasks():
    """Every task of stages/*.md, in order: id -> {title, stage, needs, owns, size, gate, text}."""
    out = {}
    folder = os.path.join(HOME, 'stages')
    for f in sorted(os.listdir(folder)):
        if not f.endswith('.md'):
            continue
        src = open(os.path.join(folder, f), encoding='utf-8').read()
        parts = re.split(r'^### (S\d-\d\d) (.+)$', src, flags=re.M)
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


def save(st, ts):
    tmp = STATE + '.tmp'
    with open(tmp, 'w', encoding='utf-8', newline='\n') as f:
        json.dump(dict(sorted((k, v) for k, v in st.items() if v['log'])), f, indent=1, ensure_ascii=False)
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


def write_board(st, ts):
    mark = {'open': ' ', 'claimed': '~', 'blocked': '!', 'review': '?', 'done': 'x'}
    n = {s: sum(of(st, t)['state'] == s for t in ts) for s in STATES}
    left = sum(HOURS[t['size']] for k, t in ts.items() if of(st, k)['state'] != 'done')
    rows = ['# World rebuild: task board', '', 'Made by `board.py`; do not edit by hand. The instructions are in `GUIDE.md` and `stages/`.', '',
            '**%d of %d done**, %d claimed, %d waiting for the owner, %d blocked. About %d hours of work left.' % (n['done'], len(ts), n['claimed'], n['review'], n['blocked'], round(left)), '',
            '`[x]` done, `[~]` claimed, `[?]` waiting for the owner, `[!]` blocked, `[ ]` open (ready when everything it needs is done)', '']
    stage = 0
    for k, t in ts.items():
        if t['stage'] != stage:
            stage = t['stage']
            own = [x for x in ts if ts[x]['stage'] == stage]
            rows += ['', '## Stage %d (%d of %d done)' % (stage, sum(of(st, x)['state'] == 'done' for x in own), len(own)), '',
                     '| | Task | What | Size | Needs | Who | Last word |', '|---|---|---|---|---|---|---|']
        s = of(st, k)
        last = s['log'][-1][1].replace('|', '/').replace('\n', ' ')[:110] if s['log'] else ''
        free = ' **ready**' if s['state'] == 'open' and not ready(k, ts, st) else ''
        rows.append('| [%s] | %s | %s%s%s | %s | %s | %s | %s |' % (mark[s['state']], k, t['title'], ' (owner approves)' if t['gate'] == 'owner' else '', free, t['size'],
                                                                    ', '.join(t['needs']) or '-', s['by'] or '-', last))
    with open(os.path.join(HOME, 'BOARD.md'), 'w', encoding='utf-8', newline='\n') as f:
        f.write('\n'.join(rows) + '\n')


def check(ts):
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
            if g and g not in under(k, set()):
                bad.append('%s could start before the owner has approved stage %d (%s)' % (k, t['stage'] - 1, g))
    return bad


def main():
    p = argparse.ArgumentParser(description='The task board of the world rebuild.')
    p.add_argument('do', choices=['next', 'list', 'show', 'claim', 'note', 'done', 'approve', 'redo', 'block', 'release', 'stale', 'check', 'board'])
    p.add_argument('task', nargs='?', default='')
    p.add_argument('text', nargs='?', default='')
    p.add_argument('--as', dest='who', default='')
    p.add_argument('--stage', type=int, default=0)
    p.add_argument('--state', default='')
    p.add_argument('--commit', default='')
    p.add_argument('--proof', default='')
    p.add_argument('--words', default='')
    p.add_argument('--why', default='')
    p.add_argument('--hours', type=float, default=4.0)
    a = p.parse_args()
    ts = tasks()
    if a.do == 'check':
        bad = check(ts)
        print('\n'.join(bad) if bad else 'SOUND: %d tasks, %d hours' % (len(ts), sum(HOURS[t['size']] for t in ts.values())))
        for s in sorted({t['stage'] for t in ts.values()}):
            own = [t for t in ts.values() if t['stage'] == s]
            print('  stage %d: %2d tasks, %3d hours' % (s, len(own), sum(HOURS.get(t['size'], 0) for t in own)))
        sys.exit(1 if bad else 0)
    if a.do in ('next', 'list', 'stale', 'board', 'show'):
        st = load()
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
    with Lock():
        st = load()
        t, s = ts[a.task], of(st, a.task)

        def log(line):
            s['log'].append([now(), line])
        if a.do == 'claim':
            if not a.who:
                die('say who you are: --as NAME')
            if s['state'] != 'open':
                die('%s is %s%s' % (a.task, s['state'], ' by ' + s['by'] if s['by'] else ''))
            wait = ready(a.task, ts, st)
            if wait:
                die('%s needs %s first' % (a.task, ', '.join(wait)))
            c = clash(a.task, ts, st)
            if c:
                die('%s is being worked on and owns %s too' % c)
            mine = [k for k in ts if of(st, k)['state'] == 'claimed' and of(st, k)['by'] == a.who]
            if mine:
                die('you already hold %s: finish, block or release it first' % mine[0])
            s.update(state='claimed', by=a.who, since=now())
            log('claimed by ' + a.who)
            print('%s is yours. Its instructions:\n\n%s %s\n\n%s' % (a.task, a.task, t['title'], t['text']))
        elif a.do == 'note':
            if s['state'] not in ('claimed', 'blocked', 'review'):
                die('%s is %s; claim it first' % (a.task, s['state']))
            if not a.text:
                die('say something: note %s "..."' % a.task)
            log(a.text)
        elif a.do == 'done':
            if s['state'] != 'claimed':
                die('%s is %s, not claimed' % (a.task, s['state']))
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
        elif a.do in ('redo', 'block', 'release'):
            if not a.why:
                die('say why: --why "..."')
            fits = {'redo': ('review', 'done'), 'block': ('claimed',), 'release': ('claimed', 'blocked')}[a.do]
            if s['state'] not in fits:
                die('%s is %s' % (a.task, s['state']))
            s['state'] = {'redo': 'open', 'block': 'blocked', 'release': 'open'}[a.do]
            log('%s: %s' % ({'redo': 'sent back', 'block': 'BLOCKED', 'release': 'given back'}[a.do], a.why))
            if a.do != 'block':
                s['by'] = ''
        save(st, ts)
        if a.do != 'claim':
            print('%s is now %s' % (a.task, s['state']))


main()
