#!/usr/bin/env python3
"""The list of every model, and which of them furnish a building. Look here BEFORE you make anything (the owner, 2026-12-29).

  python tools/world3d/asset_list.py --find "desk"            what there is for a word, a room or a trade ("jail", "lamp", "alchemist")
  python tools/world3d/asset_list.py --check                  FAIL when a model is in the game and not in the list (test_w3_asset_list.gd asks the same)
  python tools/world3d/asset_list.py --write SCAN.json        all.csv and INTERIOR.md again, from asset_scan.py
  python tools/world3d/asset_list.py --sheets PICTURES_DIR    the picture sheets again, from decor_catalogue.gd (needs PIL)

docs/plans/world_rebuild/assets/interior.csv is written by hand: kind, id, name, rooms, status, instead, note.
status: use | same (the same model under another name: use `instead`) | instead (a plain or second one: use `instead`) | plain (nothing better yet).
A new model: first --find, and asset_scan.py --near FILE.glb for one that is shaped alike; then a row in interior.csv and --write."""
import csv, json, os, re, sys
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
OUT = os.path.join(ROOT, 'docs', 'plans', 'world_rebuild', 'assets')
FOLDERS = ('assets/world3d/kit', 'assets/world3d/pieces')
LIGHT = re.compile(r'_(lo|min|lt)$')
STATUS = {'use': '', 'same': 'same model: use %s', 'instead': 'use %s', 'plain': 'plain, nothing better yet'}


def rows(name):
    with open(os.path.join(OUT, name), encoding='utf-8') as f:
        return list(csv.DictReader(f))


def models():
    return {f + '/' + n for f in FOLDERS for n in os.listdir(os.path.join(ROOT, f)) if n.endswith('.glb')}


def group(path, i, inside):
    if i in inside or LIGHT.sub('', i) in inside:
        return 'inside: ' + inside[LIGHT.sub('', i) if i not in inside else i]
    if '/sets/' in path:
        return 'finished building'
    if 'hero3d' in path:
        return 'hero: weapons and tools'
    if '/models/' in path:
        return 'source file'
    for p, g in (('cr_', 'crypt'), ('mi_', 'mine and cave'), ('gy_', 'graveyard'), ('fw_', 'city wall and fort'), ('dr_', 'door and window'), ('tr_', 'tree and bush'), ('de_', 'desert plant'),
                 ('pl_', 'wild plant'), ('mk_', 'mountain'), ('mo_', 'mountain'), ('sign_', 'shop sign'), ('st_', 'street, yard and wild'), ('fine_', 'yard'), ('out_', 'yard'), ('yard_', 'yard')):
        if i.startswith(p):
            return g
    return 'building part' if '/kit/' in path else 'other'


def set_name(i, path):
    """What a set script calls it: place('wardrobe'...) of setkit."""
    i = {'sn_forge_m': 'st_forge_m', 'sn_smelter_m': 'st_smelter_m', 'sn_anvil_m': 'st_anvil_m', 'sn_quench_m': 'st_quench_m'}.get(i, i)  # (one model, two names)
    return "place('%s')" % (i[:-2] if i.endswith('_m') else i) if i.endswith('_m') or i.startswith('home_') else "bring('%s')" % i if '/pieces/' in path else 'kit only'


def write(scan):
    d = json.load(open(scan))
    inside = {r['id']: r['kind'] for r in rows('interior.csv')}
    book, lines = {}, []
    for p, o in sorted(d.items(), key=lambda q: (group(q[0], q[1]['id'], inside), q[0])):
        if 'error' in o:
            continue
        book.setdefault(o['id'], (p, o))
        w, h, z = o['size']
        lines.append([group(p, o['id'], inside), o['id'], w, z, h, o['tris'], p, 'world3d' if o['here'] else 'main', len(o['used'])])
    with open(os.path.join(OUT, 'all.csv'), 'w', newline='', encoding='utf-8') as f:
        w = csv.writer(f, lineterminator='\n')
        w.writerow('group,id,width,depth,height,triangles,path,branch,files that name it'.split(','))
        w.writerows(lines)
    out, kind = [], None
    use = [r for r in rows('interior.csv') if r['status'] in ('use', 'plain')]
    out.append(HEAD % (len(use), sum(r['status'] == 'plain' for r in use), len(lines)))
    for r in use:
        if r['kind'] != kind:
            kind = r['kind']
            out.append('\n## %s\n\n| Id | What it is | Rooms | Width x depth x height | Triangles (light copy) | In a set script | Note |\n|---|---|---|---|---|---|---|' % kind)
        p, o = book[r['id']]
        light = [book[r['id'] + e][1]['tris'] for e in ('_lt', '_min', '_lo') if r['id'] + e in book] or ([book['st_' + r['id'][r['id'].index('_') + 1:] + '_lo'][1]['tris']] if r['id'].startswith(('fine_', 'out_')) and 'st_' + r['id'][r['id'].index('_') + 1:] + '_lo' in book else [])
        out.append('| `%s` | %s | %s | %.1f x %.1f x %.1f | %d%s | `%s` | %s |' % (r['id'], r['name'], r['rooms'] or '-', o['size'][0], o['size'][2], o['size'][1], o['tris'], ' (%d)' % min(light) if light else '', set_name(r['id'], p),
                                                                              '. '.join(q for q in (STATUS['plain'].capitalize() if r['status'] == 'plain' else '', r['note']) if q)))
    out.append('\n## Do not use: the same model again, or a plain one that has a better\n\n| Id | What it is | Use | Why | Note |\n|---|---|---|---|---|')
    for r in rows('interior.csv'):
        if r['status'] in ('same', 'instead'):
            out.append('| `%s` | %s | `%s` | %s | %s |' % (r['id'], r['name'], r['instead'], 'the same model' if r['status'] == 'same' else 'better or finer', r['note']))
    out.append(TAIL)
    open(os.path.join(OUT, 'INTERIOR.md'), 'w', newline='\n', encoding='utf-8').write('\n'.join(out) + '\n')
    print(len(lines), 'models in all.csv,', len(use), 'to use indoors')


HEAD = """# What there is to furnish a building

%d pieces for inside a building (%d of them plain, with nothing better yet), from every place in the game: houses, shops, streets, forts, crypts and mines. All %d models: `all.csv`. Pictures: `sheet_*.jpg`.

**The owner's rule (2026-12-29): a new building takes its pieces from this list first. Make a new model only when nothing here fits; recolour and resize before you make.**

1. `python tools/world3d/asset_list.py --find "bed"` (a thing, a room or a trade).
2. Nothing fits? Say so with what you looked at, make ONE sample and show it to the owner.
3. After the yes: a row in `interior.csv`, then `asset_scan.py` and `asset_list.py --write`. The test `asset list` fails while a model is not in the list.

Sizes are in tiles. "In a set script" is the call in `tools/world3d/sets/*.py`; houses of the kit name the id in `data/world3d/kit.json`. Take the light copy for rooms with many things.
"""
TAIL = """
## Made in the script, not a file

Finished buildings also have pieces that Python draws. Call them, don't write them again.

| Where | What |
|---|---|
| `setkit/furniture.py` | bar counter in one piece with its swinging gate, booth, round and long tables, benches, kegs, barrels, crates, sacks, shelves, chest, plank door |
| `setkit/clutter.py` | bottles, jars, candles, candle ring, mug row, hanging herbs, coat, picture, hanging lantern, string of lights, any rug, fire, smoke, dog |
| `setkit/outside.py` | wall lantern with its light, chimney, tub, vine, steps |
| `sets/tavern_garden.py` | domed bread oven, stew on a hearth, blue painted dresser and boards, copper bar lamps, blue rug, loaves, bread basket, climbing vines, grapes, flower pots, orange tree, arched glass doors |
| `sets/tavern_hearth.py` | great hearth, L-shaped corner stair with a cupboard under it, bar with lit bottles, guest rooms with timber walls |
| `sets/villa_terrace.py` | dining chairs, china, brass candlesticks, chandelier, curtains, panelled walls, carved sideboard, kitchen worktable and cupboard, stair with newel posts, urns, roses, garden table (waits for the owner's yes) |
"""


def find(word):
    size = {}
    for r in rows('all.csv'):
        size.setdefault(r['id'], r)
    w, n = word.lower(), 0
    for r in rows('interior.csv'):
        if w in ' '.join(r.values()).lower():
            n += 1
            s = size.get(r['id'], {})
            print('%-20s %-34s %s x %s x %s  %5s tri  %s%s' % (r['id'], r['name'], s.get('width'), s.get('depth'), s.get('height'), s.get('triangles'), STATUS[r['status']] % r['instead'] if '%' in STATUS[r['status']] else STATUS[r['status']] or r['rooms'], '  (%s)' % r['note'] if r['note'] else ''))
    print(n, 'found')


def check():
    known, bad = {r['path'] for r in rows('all.csv')}, []
    bad += ['not in the list: ' + p for p in sorted(models() - known)]
    ids = {os.path.basename(p)[:-4] for p in models()} | {r['id'] for r in rows('all.csv')}
    for r in rows('interior.csv'):
        bad += ['no such model: ' + i for i in (r['id'], r['instead']) if i and i not in ids]
    for b in bad:
        print('FAIL', b)
    print('ASSET LIST ' + ('FAIL (%d): look for one that is there (--find), then see the top of tools/world3d/asset_list.py' % len(bad) if bad else 'PASS'))
    sys.exit(bool(bad))


def sheets(where):
    import glob
    from PIL import Image, ImageDraw, ImageFont
    pic = {os.path.basename(p)[:-4]: p for p in glob.glob(os.path.join(where, '**', '*.png'), recursive=True)}
    try:
        big, small = (ImageFont.truetype('arial.ttf', k) for k in (24, 13))
    except OSError:
        big = small = ImageFont.load_default()
    for old in glob.glob(os.path.join(OUT, 'sheet_*.jpg')):
        os.remove(old)
    kinds = {}
    for r in rows('interior.csv'):
        if r['status'] in ('use', 'plain') and r['id'] in pic:
            kinds.setdefault(r['kind'], []).append(r)
    pages, page = [], []
    for k, l in kinds.items():
        if page and sum(-(-len(q[1]) // 8) + .3 for q in page) + -(-len(l) // 8) > 9:
            pages.append(page)
            page = []
        page.append((k, l))
    for n, page in enumerate(pages + [page], 1):
        im = Image.new('RGB', (1080, sum(-(-len(l) // 8) * 160 + 44 for _, l in page)), (22, 24, 29))
        d, y = ImageDraw.Draw(im), 0
        for k, l in page:
            d.text((10, y + 9), k, font=big, fill=(240, 224, 188))
            y += 44
            for i, r in enumerate(l):
                x, z = i % 8 * 135, y + i // 8 * 160
                im.paste(Image.open(pic[r['id']]).convert('RGB').resize((131, 131)), (x + 2, z))
                d.text((x + 5, z + 135), r['id'], font=small, fill=(255, 255, 255))
            y += -(-len(l) // 8) * 160
        im.save(os.path.join(OUT, 'sheet_%d.jpg' % n), quality=86)
        print('sheet_%d.jpg' % n, im.size, [k for k, _ in page])


if __name__ == '__main__':
    a = sys.argv[1:]
    if a[:1] == ['--find'] and len(a) > 1:
        find(a[1])
    elif a[:1] == ['--check']:
        check()
    elif a[:1] == ['--write'] and len(a) > 1:
        write(a[1])
    elif a[:1] == ['--sheets'] and len(a) > 1:
        sheets(a[1])
    else:
        sys.exit(__doc__)
