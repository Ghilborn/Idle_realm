#!/usr/bin/env python3
"""Quick looks at a building while it is being made, and the one picture the owner gets.

  python tools/world3d/show_set.py <id>                       makes it and renders street, ground floor and upstairs (draft)
  python tools/world3d/show_set.py <id> --send                the same, finer, under each other: build/world3d/<id>/send.png (1080 x 1920)
  --plan=back  --views=open_day,upstairs_day  --wide=30 (tiles across)  --at=x,h,z (what the camera looks at)  --keep (don't make it again)

Views: closed_day open_day upstairs_day closed_night open_night upstairs_night. Needs Blender (environment variable BLENDER) and Pillow for --send."""
import os, subprocess, sys, json, re

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
BLENDER = os.environ.get('BLENDER', 'A:/Tools/blender/blender.exe')
ARGS = [a for a in sys.argv[1:] if not a.startswith('--')]
OPT = dict((a[2:].split('=', 1) + ['1'])[:2] for a in sys.argv[1:] if a.startswith('--'))
TITLES = {'closed': 'From the street', 'open': 'Ground floor', 'upstairs': 'Upstairs'}


def main():
    sid, plan, send = ARGS[0], OPT.get('plan', 'front'), 'send' in OPT
    work = os.path.join(ROOT, 'build', 'world3d', sid)
    os.makedirs(work, exist_ok=True)
    script, blend = os.path.join(HERE, 'sets', sid + '.py'), os.path.join(work, 'show_%s.blend' % plan)
    if 'keep' not in OPT:
        p = subprocess.run([BLENDER, '-b', '--python', script, '--', '--plan=' + plan, '--out=' + blend, '--preview'], capture_output=True, text=True, errors='replace')
        said = [q[:700] for q in (p.stdout + p.stderr).splitlines() if re.match(r'COUNT|NOTE|\w*Error|  File', q)]
        print('\n'.join(said))
        if not any(q.startswith('COUNT') for q in said):
            sys.exit(1)
    text = open(script, encoding='utf-8').read()
    size = re.search(r'\bW, D(?:, \w+)*\s*=\s*(\d+), (\d+)', text)
    W, D = (int(size.group(1)), int(size.group(2))) if size else (18, 12)
    views = OPT.get('views', 'closed_day,open_day,upstairs_day').split(',')
    high = {1: (1000,), 2: (900, 1020), 3: (640, 660, 620)}.get(len(views), (640,) * len(views))
    jobs = []
    for v, h in zip(views, high):
        kind = v.split('_')[0]
        at = OPT.get('at') or '%.1f,%.1f,%.1f' % (W / 2, {'closed': 2.8, 'open': .6, 'upstairs': 3.2}[kind], D * .47)
        wide = float(OPT.get('wide', (W + D) * {'closed': .76, 'open': .72, 'upstairs': .74}[kind]))
        out = '1080x%d' % h if send else '900x%d' % round(h * .83)
        jobs.append([BLENDER, '-b', blend, '--python', os.path.join(HERE, 'look.py'), '--', work, '--only=' + v, '--name=show_', '--size=' + out, '--wide=%.1f' % wide, '--at=' + at, '--spp=%s' % OPT.get('spp', 12 if send else 6), '--bare'])
    while jobs:                                      # two at a time: more only fight over the card
        for p in [subprocess.Popen(j, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL) for j in jobs[:2]]:
            p.wait()
        jobs = jobs[2:]
    files = [os.path.join(work, 'show_%s.png' % v) for v in views]
    if send:
        from PIL import Image, ImageDraw, ImageFont
        ims = [Image.open(f).convert('RGB') for f in files]
        im, y = Image.new('RGB', (1080, sum(q.height for q in ims))), 0
        try:
            font = ImageFont.truetype('C:/Windows/Fonts/georgiab.ttf', 30)
        except OSError:
            font = ImageFont.load_default()
        for q, v in zip(ims, views):
            im.paste(q, (0, y))
            ImageDraw.Draw(im).text((24, y + 16), TITLES[v.split('_')[0]], font=font, fill='white', stroke_width=3, stroke_fill='black')
            y += q.height
        files = [os.path.join(work, 'send.png')]
        im.save(files[0])
    print('\n'.join(files))


main()
