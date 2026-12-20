"""Results table of the rebuilt clips from their saved audit summaries.
  python3 tools/blender/anim_rebuild/report.py <clips dir> <out .md>
"""
import json, glob, os, sys
src, out = sys.argv[1], sys.argv[2]
rows = []
NAMES = {'bow': 'bow shot', 'mine': 'pickaxe mining', 'pole': 'bardiche chop'}
for js in sorted(glob.glob(os.path.join(src, '*_*.json'))):
    d = json.load(open(js))
    if 'summary' not in d:
        continue
    s = d['summary']
    anim, ver = d['name'].split('_', 1)
    deep = max(s['strict_cm'].values(), default=0.0)
    kinds = ', '.join('%s %s' % (k.strip(), v[0]) for k, v in sorted(s['audit_kinds'].items(), key=lambda kv: -kv[1][0])[:4])
    rows.append((NAMES.get(anim, anim), ver, d['sex'], d['frames'], s['audit'], s['strict_over_noise'], deep, kinds))
rows.sort()
with open(out, 'w') as f:
    f.write('# Rebuilt clips: audit results\n\n')
    f.write('Joint-limit faults = `Rig.audit` violations (frame x check); clipping frames = frames with arm, hand or weapon more than '
            '1.3 cm inside the trunk, head or legs (`strict_audit`); deepest = worst overlap of any part in any frame.\n\n')
    f.write('| clip | version | body | frames | joint-limit faults | clipping frames (>1.3 cm) | deepest (cm) | main fault kinds |\n|---|---|---|---|---|---|---|---|\n')
    for r in rows:
        f.write('| %s | %s | %s | %d | %d | %d | %.1f | %s |\n' % r)
print(open(out).read())
