#!/usr/bin/env python3
"""Everything between a set script and files in the game, in one command.

  python tools/world3d/build_set.py <id> [--plan=front|back] [--quick] [--bake] [--data] [--only=open_night] [--res=] [--spp=64]

--quick  four pictures in build/world3d/<id>/ (look.py), with loose things on the tables as a preview. --only: just these.
--bake   the stored light of each plan the set has, into assets/world3d/sets/<id>/, then Godot's import. Logs: build/world3d/<id>/bake_<plan>.log
--data   data/world3d/sets/<id>.json
Other paths: the environment variables BLENDER and GODOT.
"""
import json, os, re, subprocess, sys, time
import one_surface

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
BLENDER = os.environ.get('BLENDER', 'A:/Tools/blender/blender.exe')
GODOT = os.environ.get('GODOT', 'C:/Godot/Godot_v4.7.2-stable_win64_console.exe')
IDS = [a for a in sys.argv[1:] if not a.startswith('--')]
OPT = dict((a[2:].split('=', 1) + ['1'])[:2] for a in sys.argv[1:] if a.startswith('--'))
IMPORT = '''[remap]

importer="texture"
type="CompressedTexture2D"

[params]

compress/mode=2
compress/high_quality=false
compress/lossy_quality=0.7
compress/hdr_compression=1
compress/normal_map=2
compress/channel_pack=0
mipmaps/generate=true
mipmaps/limit=-1
roughness/mode=0
process/fix_alpha_border=false
process/premult_alpha=false
process/normal_map_invert_y=false
process/hdr_as_srgb=false
process/hdr_clamp_exposure=false
process/size_limit=0
detect_3d/compress_to=0
'''


def blender(log, *args):
    """Runs Blender with its output in a log. Returns the log's text; stops everything when it failed."""
    os.makedirs(os.path.dirname(log), exist_ok=True)
    with open(log, 'w', encoding='utf-8') as f:
        r = subprocess.run([BLENDER, '-b', *args], stdout=f, stderr=subprocess.STDOUT)
    text = open(log, encoding='utf-8', errors='replace').read()
    if r.returncode or 'Traceback' in text:
        print(text[-1800:])
        sys.exit('FAIL see ' + log)
    return text


def shrink(sid, plans, side=1024):
    """The light is worked out at 1536 and kept at 1024: no difference in the game's pictures (stables, 2026-12-30), 5 MB less for every building there and half the files here."""
    from PIL import Image
    for plan in plans:
        for k in 'abm':
            p = os.path.join(ROOT, 'assets', 'world3d', 'sets', sid, '%s_%s_%s.png' % (sid, plan, k))
            im = Image.open(p)
            if im.width > side:
                im.resize((side, side), Image.LANCZOS).save(p, optimize=True)


def main():
    if not IDS:
        sys.exit(__doc__)
    sid = IDS[0]
    script = os.path.join(HERE, 'sets', sid + '.py')
    work = os.path.join(ROOT, 'build', 'world3d', sid)
    text = open(script, encoding='utf-8').read()
    has_back = 'front_only' not in text and re.search(r"plan\s*==\s*'back'|\bnorth=\d", text)
    if OPT.get('plan') == 'back' and 'front_only' in text:
        sys.exit(print('FRONT ONLY', sid))
    lamps = set()  # --lamps: plans of which only the lamps were baked
    plans = [OPT['plan']] if 'plan' in OPT else ['front', 'back'] if has_back and 'quick' not in OPT else ['front']
    ok = True
    for plan in plans:
        blend = os.path.join(work, '%s_%s.blend' % (sid, plan))
        flags = ['--plan=' + plan, '--out=' + blend] + (['--data'] if 'data' in OPT else [])
        t = time.time()
        if 'quick' in OPT or 'bake' not in OPT:
            quick = blend.replace('.blend', '_look.blend')
            text = blender(os.path.join(work, 'make_%s.log' % plan), '--python', script, '--', *flags[:1], '--out=' + quick, '--preview', *flags[2:])
            print('\n'.join(re.findall(r'^(?:COUNT|DATA|NOTE).*$', text, re.M)))
            if 'quick' in OPT:
                more = ['--%s=%s' % (k, OPT[k]) for k in ('only', 'spp', 'wide', 'at', 'size', 'name', 'bare') if k in OPT]
                text = blender(os.path.join(work, 'look_%s.log' % plan), quick, '--python', os.path.join(HERE, 'look.py'), '--', work, *([] if 'name' in OPT or plan == 'front' else ['--name=back_']), *more)
                print('\n'.join(re.findall(r'^LOOK.*$', text, re.M)), '%.0f s together' % (time.time() - t))
        if 'bake' in OPT:
            text = blender(os.path.join(work, 'make_%s.log' % plan), '--python', script, '--', *flags, '--plain')
            print('\n'.join(re.findall(r'^(?:COUNT|DATA|NOTE).*$', text, re.M)), flush=True)
            info = {}
            p = os.path.join(ROOT, 'data', 'world3d', 'sets', sid + '.json')
            if os.path.isfile(p):
                info = json.load(open(p, encoding='utf-8'))
            out = os.path.join(ROOT, 'assets', 'world3d', 'sets', sid)
            name = '%s_%s' % (sid, plan)
            text = blender(os.path.join(work, 'bake_%s.log' % plan), blend, '--python', os.path.join(HERE, 'bake_set.py'), '--', out, name,
                           '--res=%s' % OPT.get('res', info.get('res', 512)), '--spp=%s' % OPT.get('spp', 64), *(['--lamps'] if 'lamps' in OPT else []))
            if 'LAMPS ONLY' in text:
                print(plan, re.findall(r'LAMPS ONLY.*', text)[0], flush=True)
            lamps |= {plan} if 'LAMPS ONLY: ' in text else set()
            last = re.findall(r'^BAKE.*$', text, re.M)
            print(plan, last[-1] if last else 'NO RESULT', re.findall(r'light map in use: \d+%', text), '%.0f s' % (time.time() - t), flush=True)
            ok = ok and bool(last) and last[-1] == 'BAKE OK'
            for k in 'abm':
                q = os.path.join(out, '%s_%s.png.import' % (name, k))
                if not os.path.isfile(q):
                    open(q, 'w', encoding='utf-8', newline='\n').write(IMPORT)
    sunny = [q for q in plans if q not in lamps]
    if 'bake' in OPT and sunny:  # (also when the light map is a little under its share: BAKE POOR) the rooms keep the sun they were approved with
        text = blender(os.path.join(work, 'room_sun.log'), '--python', os.path.join(HERE, 'room_sun.py'), '--', sid, *sunny)
        print('\n'.join(re.findall(r'^\S+: \d+ pixels.*$', text, re.M)) or 'NO SUN IN THE ROOMS', flush=True)
    if 'bake' in OPT and 'clean' in OPT:  # --clean: no light of the rooms on the outside of the dark house (not for a set whose fire burns outside)
        for some, more in ((sunny, []), (sorted(lamps), ['--lamps'])):
            if some:
                text = blender(os.path.join(work, 'clean.log'), '--python', os.path.join(HERE, 'clean_bake.py'), '--', sid, *some, *more)
                print('\n'.join(re.findall(r'^\S+ \S+ (?:CLEAN|SPECKS).*$', text, re.M)) or 'NOT CLEANED', flush=True)
    if 'bake' in OPT:
        for plan in plans:
            print(one_surface.join(os.path.join(ROOT, 'assets', 'world3d', 'sets', sid, '%s_%s.glb' % (sid, plan))), flush=True)
    if 'bake' in OPT:
        shrink(sid, plans)
    if 'bake' in OPT and 'no-import' not in OPT:
        r = subprocess.run([GODOT, '--headless', '--path', ROOT, '--import'], capture_output=True, text=True, encoding='utf-8', errors='replace')
        bad = [l for l in (r.stdout + r.stderr).splitlines() if re.search(r'SCRIPT ERROR|^ERROR:|Failed', l)]
        print('IMPORT', 'OK' if not bad else 'errors: %s' % bad[:5])
        ok = ok and not bad
    sys.exit(0 if ok else 1)


if __name__ == '__main__':
    main()
