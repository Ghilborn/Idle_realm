"""Furniture and things of trades from fine/home.py as pieces for any room, their picture array, and the full walls between two rooms (S3-19).

  w3 blender tools/world3d/fine/bake.py -- home;  ... -- trade          (their two tiles, build/world3d/models)
  w3 blender tools/world3d/pieces/home_in.py                            (assets/world3d/library/models_home_*.png, build/world3d/pieces/home_in.blend)
  eval "$(w3 env)"; "$BLENDER" -b build/world3d/pieces/home_in.blend --python tools/world3d/bake_piece.py -- assets/world3d/kit --spp=48
  w3 import; w3 godot --headless --script res://tools/world3d/kit_numbers.gd

Names: home_<id> wears models_home (layer 0: home, 1: trade; kit.json "own"); room_full, room_full_door the library. --walls: only the walls and their posts.
"""
import bpy, json, math, os, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.join(HERE, '..', 'fine'), os.path.join(HERE, '..')]
import home
sys.modules.pop('shapes')  # (the kit has a shapes.py of its own)
sys.path.insert(0, os.path.join(HERE, '..', 'kit'))
from setkit.core import BUILD, PARTS, build, part
from setkit.build import obox
import insides as I

LIB = os.path.join(HERE, '..', '..', '..', 'assets', 'world3d', 'library', 'models_home')
D = os.path.join(BUILD, 'models')
H = 2.12  # a little under the outer walls


def pictures():
    for end, alpha in (('col', False), ('nrm', True)):
        row = []
        for t in ('home', 'trade'):
            im = bpy.data.images.load(os.path.join(D, '%s_%s.png' % (t, end)))
            im.colorspace_settings.name, im.alpha_mode = 'Non-Color', 'CHANNEL_PACKED'
            a = np.empty(1024 * 1024 * 4, np.float32)
            im.pixels.foreach_get(a)
            row.append(a.reshape(1024, 1024, 4))
        p = np.concatenate(row, 1)
        im = bpy.data.images.new(end, 2048, 1024, alpha=alpha)
        im.colorspace_settings.name, im.alpha_mode = 'Non-Color', 'CHANNEL_PACKED'
        im.pixels.foreach_set(p.ravel())
        im.filepath_raw, im.file_format = LIB + ('_nrm.png' if alpha else '_albedo.png'), 'PNG'
        im.save()
    json.dump({i: {'layer': k, 'uv': [0.0, 0.0, 1.0]} for k, l in enumerate((home.HOME, home.TRADE)) for i in l}, open(LIB + '.json', 'w'), indent=1)


def side(hole):
    """One face of the wall: boards to the height of a chair, plaster between posts, the beam above."""
    for back in (False, True):
        z = -.045 if back else .045
        s = -1 if back else 1
        flip = (lambda q: q[::-1]) if back else (lambda q: q)
        a = [(-.5, .5)] if not hole else [(-.5, -.42), (.42, .5)]
        for x0, x1 in a:
            I.quad(flip([(x0, .84, z), (x1, .84, z), (x1, H - .10, z), (x0, H - .10, z)]), I.PLASTER)
            n = 4 if not hole else 1
            for i in range(n):
                w = (x1 - x0) / n
                I.lath(x0 + i * w, .09, x0 + (i + 1) * w, .88, z, .016, I.BOARDS[(i + 2 * back) % 4], 'h', 'lr' if n > 1 else '', .006, back)
            I.lath(x0, .87, x1, .94, z, .034, I.FRAME, 'x', 'bt', back=back)
            I.lath(x0, 0, x1, .10, z, .030, I.FRAME, 'x', 't', back=back)
        if hole:
            I.quad(flip([(-.42, 1.90, z), (.42, 1.90, z), (.42, H - .10, z), (-.42, H - .10, z)]), I.PLASTER)
        I.lath(-.5, H - .15, .5, H, z, .040, I.FRAME, 'x', 'b', back=back)
    I.quad([(-.5, H, .085), (.5, H, .085), (.5, H, -.085), (-.5, H, -.085)], I.PLATE, 'z')


def post(x, h=H + .02, w=.13, d=.19):
    obox((x, h / 2, 0), (w, h, d), I.FRAME, grain='h')
    obox((x, h + .004, 0), (w - .012, .008, d - .012), I.PLATE)


def room_full():
    side(False), post(-.5)


def room_full_door():
    side(True), post(-.5)
    for x in (-.385, .385):
        obox((x, .95, 0), (.075, 1.90, .17), I.FRAME, grain='h')
    obox((0, 1.92, 0), (.90, .085, .18), I.PLATE, grain='x')
    obox((0, .012, 0), (.70, .024, .15), I.PLATE, grain='x')


def room_frame():
    """The wall before a side room at the back, as in the approved tavern: boards to the hip, open timber above, so that the room behind is seen."""
    for back in (False, True):
        z = -.045 if back else .045
        for i in range(4):
            I.lath(-.5 + i * .25, .09, -.25 + i * .25, .70, z, .016, I.BOARDS[(i + 2 * back) % 4], 'h', 'lr', .006, back)
        I.lath(-.5, 0, .5, .10, z, .030, I.FRAME, 'x', 't', back=back)
    obox((0, .735, 0), (1.0, .075, .20), I.PLATE, grain='x')
    frame_top()


def frame_top():
    obox((0, H - .06, 0), (1.0, .13, .15), I.FRAME, grain='x')
    post(-.5)


def room_frame_door():
    frame_top()
    for x in (-.40, .40):
        obox((x, (H - .12) / 2, 0), (.08, H - .12, .15), I.FRAME, grain='h')
    obox((0, .012, 0), (.72, .024, .15), I.PLATE, grain='x')


def room_post(h=H + .07, w=.215):
    """Where a wall inside ends, turns or meets another: a squared post on a foot, with a cap, that both walls run into."""
    obox((0, .07, 0), (w + .045, .14, w + .045), I.FRAME, grain='h')
    obox((0, .155, 0), (w + .020, .030, w + .020), I.PLATE)
    obox((0, h / 2, 0), (w, h, w), I.FRAME, grain='h')
    obox((0, h - .115, 0), (w + .018, .022, w + .018), I.PLATE)
    obox((0, h - .030, 0), (w + .045, .060, w + .045), I.PLATE)
    obox((0, h + .012, 0), (w - .02, .024, w - .02), I.PLATE)


def wall_post():
    """The same as high as the outer walls: it stands in the opened house where outside logs cross."""
    room_post(2.44, .25)


DARK, WOOD = I.M.face_timber.tinted(.36, .27, .20), [I.M.face_timber.tinted(.80 * k, .56 * k, .38 * k) for k in (1.0, .86, 1.12, .93, 1.05)]


def leaf(x0, x1, z, hinge):
    """One leaf of a barn door from x0 to x1: seven boards, three ledges, two braces, iron straps from the hinge's side, a ring."""
    n, w = 7, (x1 - x0) / 7
    for i in range(n):
        obox((x0 + (i + .5) * w, 1.04 + .006 * (i % 3), z), (w - .012, 1.98 + .012 * (i % 2), .050 + .006 * (i * 3 % 4)), WOOD[(i * 2) % 5], grain='h')
    m = (x0 + x1) / 2
    for h in (.22, 1.04, 1.86):
        obox((m, h, z + .045), (x1 - x0 - .03, .135, .045), DARK, grain='x')
    for x in (x0 + .065, x1 - .065):
        obox((x, 1.04, z + .043), (.12, 1.86, .042), DARK, grain='h')
    for lo, hi in ((.29, .97), (1.11, 1.79)):  # the braces: from the hinge up
        a, b = (x0 + .14, x1 - .14) if hinge < 0 else (x1 - .14, x0 + .14)
        d = math.hypot(b - a, hi - lo)
        k = 9
        ux, uy = (b - a) / d, (hi - lo) / d
        nx, ny = -uy * .055, ux * .055
        q = [(a - nx, lo - ny), (b - nx, hi - ny), (b + nx, hi + ny), (a + nx, lo + ny)]
        if (q[1][0] - q[0][0]) * (q[2][1] - q[1][1]) - (q[1][1] - q[0][1]) * (q[2][0] - q[1][0]) < 0:
            q = q[::-1]
        I.quad([(x, y, z + .062) for x, y in q], DARK)
        for i in range(4):
            (xa, ya), (xb, yb) = q[i], q[(i + 1) % 4]
            I.quad([(xa, ya, z + .02), (xb, yb, z + .02), (xb, yb, z + .062), (xa, ya, z + .062)], DARK)
    s = x0 if hinge < 0 else x1
    for h in (.22, 1.86):
        obox((s - hinge * .36, h, z + .072), (.74, .055, .012), I.IRON, grain='x')
        obox((s, h, z + .060), (.06, .13, .06), I.IRON)
    f = x1 if hinge < 0 else x0
    obox((f + hinge * .10, 1.04, z + .078), (.05, .22, .025), I.IRON)


def barn_frame(top=2.45):
    for x in (-1.39, 1.39):
        obox((x, top / 2, .03), (.22, top, .30), DARK, grain='h')
    obox((0, 2.15, .04), (3.0, .20, .32), DARK, grain='x')
    for i in range(12):
        obox((-1.375 + i * .25, 2.35, .04), (.24, .22, .13 + .012 * (i % 2)), WOOD[(i * 3) % 5], grain='h')
    obox((0, .03, .04), (2.6, .06, .30), DARK, grain='x')


def barn_doors():
    barn_frame()
    leaf(-1.28, -.006, .20, -1), leaf(.006, 1.28, .20, 1)


def barn_doors_open():
    """The leaves folded right back against the wall on both sides."""
    barn_frame()
    leaf(-2.62, -1.40, .23, 1), leaf(1.40, 2.62, .23, -1)


def barn_doors_in():
    barn_frame()


def barn_doors_low():
    for x in (-1.39, 1.39):
        obox((x, .20, 0), (.22, .40, .28), DARK, grain='h')
        obox((x, .41, 0), (.25, .03, .31), I.PLATE)
    obox((0, .03, .0), (2.6, .06, .28), DARK, grain='x')


def main():
    walls = '--walls' in sys.argv
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o)
    for n, f in (('room_full', room_full), ('room_full_door', room_full_door), ('room_frame', room_frame), ('room_frame_door', room_frame_door), ('room_post', room_post), ('wall_post', wall_post), ('barn_doors', barn_doors), ('barn_doors_open', barn_doors_open), ('barn_doors_in', barn_doors_in), ('barn_doors_low', barn_doors_low)):
        with part('in_' + n):
            f()
    for n, p in list(PARTS.items()):
        o = build(p)
        if o is not None:
            o.users_collection[0].name = 'piece_' + n[3:]
    if not walls:
        pictures()
        for k, l in enumerate((home.HOME, home.TRADE)):
            for i in l:
                with bpy.data.libraries.load(os.path.join(D, i + '.blend')) as (_, b):
                    b.objects = [i]
                o = b.objects[0]
                m = o.data.materials[0]
                m['layer'], m['tint'], m['shade'] = k, (1.0, 1.0, 1.0), .25
                c = bpy.data.collections.new('piece_home_' + i)
                bpy.context.scene.collection.children.link(c)
                c.objects.link(o)
    out = os.path.join(BUILD, 'pieces', 'home_in.blend')
    os.makedirs(os.path.dirname(out), exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=out)
    print('HOME OK', flush=True)


main()
