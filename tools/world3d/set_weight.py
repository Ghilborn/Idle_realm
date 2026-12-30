"""What makes a set heavy: every model it places, triangles x how often, the heaviest first. Thin those out with models.LESS in the set's script.

  blender -b --python tools/world3d/set_weight.py -- <id> [front|back]"""
import collections, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sid, plan = (sys.argv[sys.argv.index('--') + 1:] + ['front'])[:2]
import setkit  # noqa: E402
from setkit import clutter, furniture, models, outside  # noqa: E402

total, times, was = collections.Counter(), collections.Counter(), models.place


def place(i, *a, **k):
    total[i] += sum(len(f) - 2 for f in models._load(i)[2])
    times[i] += 1
    return was(i, *a, **k)


made = []
for m in (models, setkit, furniture, clutter, outside):
    m.place = place
setkit.run = made.append
path = os.path.join(HERE, 'sets', sid + '.py')
g = {'__name__': 'set', '__file__': path}
exec(compile(open(path, encoding='utf-8').read(), path, 'exec'), g)
made[-1](plan, False)
print('WEIGHT', sum(total.values()), 'triangles in models')
for i, n in total.most_common(40):
    print('  %-26s %5d x %d = %d' % (i, n // times[i], times[i], n))
