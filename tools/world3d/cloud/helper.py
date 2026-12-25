"""The parts of `w3` that are easier in Python: guide sections, set rows, push."""
import os, re, subprocess, sys
from fnmatch import fnmatch
PLAN = 'docs/plans/world_rebuild/'
# Files that several tasks may touch; a rebase puts small changes together.
SHARED = ['*.uid', 'project.godot', 'tests/test_times.txt', PLAN + 'measurements.md']


def git(*a, ok=False):
    r = subprocess.run(['git', *a], capture_output=True, text=True)
    if r.returncode and not ok:
        sys.exit('git %s: %s' % (' '.join(a), r.stderr.strip()[-600:]))
    return r if ok else r.stdout.strip()


def guide(nums):
    text = open(PLAN + 'GUIDE.md', encoding='utf-8').read()
    parts = re.split(r'(?m)^(?=#{2,3} \d)', text)
    for n in nums:
        hits = [p for p in parts if re.match(r'#{2,3} %s[. ]' % re.escape(n.rstrip('.')), p)]
        if '.' not in n:  # (a whole chapter: its parts too)
            hits += [p for p in parts if re.match(r'### %s\.\d' % re.escape(n), p)]
        print(''.join(hits).strip() or 'GUIDE.md has no section ' + n, '\n')


def rows(ids):
    for line in open(PLAN + 'SETS.md', encoding='utf-8'):
        if any('`%s`' % i in line for i in ids):
            print(line.strip())


def push(task, words):
    sys.path.insert(0, PLAN)
    text = ''.join(open(PLAN + 'stages/' + f, encoding='utf-8').read() for f in sorted(os.listdir(PLAN + 'stages')))
    m = re.search(r'^### %s .*?^owns: *(.*?)$' % re.escape(task), text, re.M | re.S)
    if not m:
        sys.exit('there is no task ' + task)
    owns = [x.strip().strip('`') for x in m[1].split(',')]
    git('add', '-A', '--', '.', ':!' + PLAN + 'BOARD.md', ':!' + PLAN + 'board_state.json')
    git('checkout', '-q', 'HEAD', '--', PLAN + 'BOARD.md', PLAN + 'board_state.json')
    git('fetch', '-q', 'origin', 'world3d')
    mine = set(git('diff', '--cached', '--name-only').split('\n')) | set(git('diff', '--name-only', git('merge-base', 'HEAD', 'FETCH_HEAD'), 'HEAD').split('\n'))
    also = [a[7:] for a in sys.argv if a.startswith('--also=')]
    strange = [f for f in sorted(mine - {''}) if not any(fnmatch(f, p) or f == p + '.import' or f == p + '.uid' for p in owns + SHARED + also)
               and not fnmatch(f, 'tests/test_w3_*')]
    if strange:
        git('reset', '-q')
        sys.exit('REFUSED: %s does not own\n  %s\nPut them back, or add --also=PATH for each one that is really needed and say why in the proof.' % (task, '\n  '.join(strange)))
    words = re.sub(r'^%s:? *' % re.escape(task), '', words)
    if git('diff', '--cached', '--name-only'):
        git('commit', '-q', '-m', '%s: %s' % (task, words) + (os.environ.get('W3_TRAILER') and '\n\n' + os.environ['W3_TRAILER'] or ''))
    for _ in range(8):
        git('fetch', '-q', 'origin', 'world3d')
        r = git('rebase', 'FETCH_HEAD', ok=True)
        if r.returncode:
            names = git('diff', '--name-only', '--diff-filter=U')
            git('rebase', '--abort', ok=True)
            sys.exit('Someone changed the same lines in: %s\nRun `git rebase FETCH_HEAD`, settle it by hand, test again, then w3 push.' % names)
        if git('push', '-q', 'origin', 'HEAD:refs/heads/world3d', ok=True).returncode == 0:
            print('pushed %s to world3d. Next: w3 done %s --proof "..."' % (git('rev-parse', '--short', 'HEAD'), task))
            return
    sys.exit('the push was refused eight times; try again in a minute')


if __name__ == '__main__':
    what, rest = sys.argv[1], [a for a in sys.argv[2:] if not a.startswith('--also=')]
    if what == 'push':
        if len(rest) < 2:
            sys.exit('w3 push TASK "what was done"')
        push(rest[0], rest[1])
    else:
        {'guide': guide, 'set': rows}[what](rest)
