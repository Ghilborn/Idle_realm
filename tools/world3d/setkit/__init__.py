"""The set kit: the words every set script uses. from setkit import *"""
from .core import (BUILD, CANDLE, LAMPS, M, PARTS, R, ROOT, WARM, P, Set, add, glow, hexcol, lamp, part, sun, trim_unseen)
from .build import *
from .models import place, size
from . import furniture, clutter, outside, craft


def run(make):
    """The last line of every set script: run(make). make(plan, preview) builds the set and returns it.
    build_set.py calls the script with --plan=front|back --out=<file.blend> [--data] [--plain] [--preview]."""
    import sys
    from . import eaves
    a = dict((x[2:].split('=', 1) + ['1'])[:2] for x in sys.argv[sys.argv.index('--') + 1:] if x.startswith('--'))
    s = make(a.get('plan', 'front'), 'preview' in a)
    eaves.tuck(s)
    if 'data' in a:
        s.write()
    s.finish(a.get('out'))
