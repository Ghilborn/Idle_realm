"""Contact sheets of grip_poses.py stills: one PNG per body and class, columns = clip frames, rows = front / her
right side / her left side.   python tools/blender/meshy_anim/grip_sheets.py <stills dir> [tile width] [--roll]
--roll: the dodge roll alone (sheet_<sex>_<class>_roll.png)"""
import os, sys, glob
from PIL import Image, ImageDraw, ImageFont

pos = [a for a in sys.argv[1:] if not a.startswith('--')]
src = pos[0]
tw = int(pos[1]) if len(pos) > 1 else 240
ROLL = '--roll' in sys.argv
CLIPS = ['Roll_Dodge'] if ROLL else ['Walking', 'Run_03', 'Combat_Stance']
VIEWS = [('front', 'front'), ('side', 'her right'), ('left', 'her left')]
try:
    font = ImageFont.truetype("arial.ttf", 18)
except OSError:
    font = ImageFont.load_default()
groups = {}
for d in sorted(glob.glob(os.path.join(src, '*_*_*'))):
    if not os.path.isdir(d):
        continue
    sex, cls, clip = os.path.basename(d).split('_', 2)
    groups.setdefault((sex, cls), {})[clip] = d
for (sex, cls), clips in groups.items():
    cols = []
    for clip in CLIPS:
        if clip not in clips:
            continue
        frames = sorted({int(os.path.basename(p)[-7:-4]) for p in glob.glob(os.path.join(clips[clip], 'front_*.png'))})
        cols += [(clip, f, clips[clip]) for f in frames]
    if not cols:
        continue
    im0 = Image.open(os.path.join(cols[0][2], 'front_%03d.png' % cols[0][1]))
    th = int(im0.height * tw / im0.width)
    head, side = 30, 90
    sheet = Image.new('RGB', (side + tw * len(cols), head + th * len(VIEWS)), (40, 44, 52))
    dr = ImageDraw.Draw(sheet)
    for i, (clip, f, d) in enumerate(cols):
        dr.text((side + i * tw + 6, 6), '%s f%d' % (clip.replace('Combat_Stance', 'Stance').replace('Roll_Dodge', 'Roll'), f), fill=(230, 230, 230), font=font)
        for j, (v, label) in enumerate(VIEWS):
            p = os.path.join(d, '%s_%03d.png' % (v, f))
            if os.path.exists(p):
                sheet.paste(Image.open(p).convert('RGB').resize((tw, th), Image.LANCZOS), (side + i * tw, head + j * th))
    for j, (v, label) in enumerate(VIEWS):
        dr.text((6, head + j * th + th // 2), label, fill=(230, 230, 230), font=font)
    out = os.path.join(src, 'sheet_%s_%s%s.png' % (sex, cls, '_roll' if ROLL else ''))
    sheet.save(out)
    print('SHEET', out, sheet.size)
