"""The rooms of the kit's houses in the approved finish: the old kit's shapes and colours (tools/blender/kit3_style.py, inside faces;
kit3_terrain.py, floor_piece), in the sculpted plaster, oak and stone of library_faces.json. houses.py takes these pieces last.

  <style>_in_wall, _in_window, _in_door   the far walls, z = 0 the plaster's face, + into the room, the post on the left end
  room_wall, room_door                    the low wall between two rooms and its open doorway
The floors are laid board by board in scripts/world3d/kit_house.gd (_boards, _flags, _tiles).
"""
import os, sys
from setkit.core import M, add
from setkit.build import obox
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'pieces'))
import old_pieces

G = 2.40
PLASTER = M.face_plaster.tinted(.84, .73, .54)  # int_plaster #cdb893
FRAME = M.face_timber.tinted(.310, .240, .200)  # int_timber #4a3020, a little lighter: rooms are lit by lamps
PLATE = M.face_timber.tinted(.42, .33, .275)
BOARDS = [M.face_timber.tinted(.52 * k, .415 * k, .35 * k) for k in (1.0, .86, 1.10, .93)]
INNER = [M.face_timber.tinted(.60 * k, .48 * k, .41 * k) for k in (1.0, .88, 1.08, .94)]  # the walls between rooms: they stand away from the windows
IRON = M.iron.tinted(.42, .40, .39)
HOLES = {'': None, 'window': (-.295, .295, .945, 1.795), 'door': (-.40, .40, .0, 1.92)}


def quad(p, mat, along='x', at=(0, 0)):
    """Corners anticlockwise from the front; the picture lies in cells, so that it runs on from piece to piece."""
    sp = mat.span
    u = {'x': lambda q: (q[0] / sp + at[0], q[1] / sp + at[1]), 'h': lambda q: (q[1] / sp + at[0], q[0] / sp + at[1]), 'z': lambda q: (q[0] / sp + at[0], -q[2] / sp + at[1])}[along]
    add(p, [[0, 1, 2, 3]], [u(q) for q in p], mat.pick())


def plaster(h0, h1, hole=None, z=0.0):
    def one(a, b, lo, hi):
        if b > a and hi > lo:
            quad([(a, lo, z), (b, lo, z), (b, hi, z), (a, hi, z)], PLASTER)
    if not hole:
        return one(-.5, .5, h0, h1)
    a, b, lo, hi = hole
    one(-.5, a, h0, h1), one(b, .5, h0, h1), one(a, b, h0, lo), one(a, b, hi, h1)


def lath(x0, h0, x1, h1, z, d, mat, along=None, ends='', c=.010, back=False):
    """A timber that stands d out of the wall at z: its face, the worn edges round it. ends: which of l, r, b, t are open to see.
    An edge at x = +-.5 runs on into the next piece."""
    along = along or ('x' if x1 - x0 > h1 - h0 else 'h')
    at = (.37 * (x0 + 1) + .13 * h0, .61 * h0 + .29 * x0) if along == 'h' or abs(x0) < .499 else (0, .61 * h0)
    ins = lambda s: c if s in ends else 0.0
    f = [(x0 + ins('l'), h0 + ins('b')), (x1 - ins('r'), h0 + ins('b')), (x1 - ins('r'), h1 - ins('t')), (x0 + ins('l'), h1 - ins('t'))]
    r = [(x0, h0), (x1, h0), (x1, h1), (x0, h1)]
    s = -1 if back else 1
    turn = (lambda q: q[::-1]) if back else (lambda q: q)
    quad(turn([(x, h, z + s * d) for x, h in f]), mat, along, at)
    for k, side in enumerate('brtl'):
        if side in ends:
            j = (k + 1) % 4
            quad(turn([(*r[k], z), (*r[j], z), (*f[j], z + s * d), (*f[k], z + s * d)]), mat, along, at)


def plate(h1=G, high=.17, deep=.13):
    """The beam the ceiling lay on: its front, its foot, its top, which one sees with the roof off."""
    lath(-.5, h1 - high, .5, h1, 0, deep, FRAME, 'x', 'b')
    quad([(-.5, h1, deep), (.5, h1, deep), (.5, h1, -.05), (-.5, h1, -.05)], PLATE, 'z')


def post(h0, h1, w=.13, d=.045, x=-.5):
    lath(x - w / 2, h0, x + w / 2, h1, 0, d, FRAME, 'h', 'lr')


def framed(kind):
    """Common houses: plaster between posts, a rail at the height of a chair and one at the foot."""
    hole = HOLES[kind]
    plaster(.05, G - .10, hole)
    post(.11, G - .17)
    if kind != 'door':
        lath(-.435, .86, .435, .93, 0, .035, FRAME, 'x', 'bt')
        lath(-.5, 0, .5, .11, 0, .050, FRAME, 'x', 't')
    else:
        for a, b in ((-.5, -.40), (.40, .5)):
            lath(a, 0, b, .11, 0, .050, FRAME, 'x', 't')
    plate()


def boarded(kind):
    """Houses of stone: boards to the height of a chair, plaster over them."""
    hole = HOLES[kind]
    plaster(.84, G - .10, hole and (*hole[:2], max(hole[2], .84), hole[3]))
    if kind != 'door':
        for i in range(4):
            lath(-.5 + i * .25, .09, -.25 + i * .25, .88, 0, .022, BOARDS[i], 'h', 'lr', .007)
        lath(-.5, .87, .5, .94, 0, .042, FRAME, 'x', 'bt')
        lath(-.5, 0, .5, .10, 0, .040, FRAME, 'x', 't')
    else:
        for a, b in ((-.5, -.40), (.40, .5)):
            lath(a, .0, b, .88, 0, .022, BOARDS[0], 'h')
    plate()


def smooth(kind):
    """Houses of clay: nothing but the coat, and the ends of the roof's poles."""
    hole = HOLES[kind]
    plaster(.0, G, hole)
    quad([(-.5, G, 0), (.5, G, 0), (.5, G, -.05), (-.5, G, -.05)], PLASTER, 'z')
    for x in (-.25, .25):
        obox((x, G - .13, .07), (.11, .11, .16), PLATE, grain='z')


WALLS = {'timber': framed, 'log': framed, 'fieldstone': boarded, 'sandstone': boarded, 'castlestone': boarded, 'adobe': smooth}


def window(style):
    import doors_kit3 as D
    WALLS[style]('window')
    m = D.Set('faces')
    old_pieces.shifted(lambda: (D.pane_in if style == 'timber' else D.plank_window_in)(m), (0, .98, 0))


def door(style):
    """The way out to the street, seen from the room: posts as deep as the wall, a lintel, a sill to step over."""
    import doors_kit3 as D
    WALLS[style]('door')
    m = D.Set('faces')
    for a, b, k in ((-.47, -.385, 1.0), (.385, .47, .96)):
        D.bar(a, 0, b, 1.90, -.17, .040, m.timber, k, c=.007)
    D.bar(-.50, 1.89, .50, 1.99, -.17, .050, m.timber, 1.05, c=.008)
    D.bar(-.39, 0, .39, .035, -.17, .020, m.timber, .9, c=.006)


def room_wall():
    """Boards on both sides under a rail to lean on, a post on the left end."""
    for back in (False, True):
        z = -.030 if back else .030
        for i in range(4):
            lath(-.5 + i * .25, .0, -.25 + i * .25, .93, z, .012, INNER[(i + 2 * back) % 4], 'h', 'lr', .006, back)
        lath(-.5, .0, .5, .10, z, .026, FRAME, 'x', 't', back=back)
        lath(-.5, .86, .5, .96, z, .032, FRAME, 'x', 'b', back=back)
    quad([(-.5, .96, .062), (.5, .96, .062), (.5, .96, -.062), (-.5, .96, -.062)], PLATE, 'z')
    stake(-.5, 1.06)


def stake(x, h, w=.125):
    obox((x, h / 2, 0), (w, h, w), FRAME, grain='h')
    obox((x, h + .008, 0), (w - .02, .016, w - .02), PLATE)


def room_door():
    """The doorway between two rooms, its door ajar to the height of the wall beside it."""
    for x in (-.5, .5):
        stake(x, 2.02)
    for back in (False, True):
        z = -.018 if back else .018
        for i in range(4):
            lath(-.43 + i * .215, .05, -.215 + i * .215, 1.30, z, .006, INNER[(i + back) % 4], 'h', 'lr', .005, back)
        for h in (.30, 1.02):
            lath(-.43, h, .36, h + .055, z + (-.006 if back else .006), .010, IRON, 'x', 'brt', .004, back)
    quad([(-.43, 1.30, .024), (.43, 1.30, .024), (.43, 1.30, -.024), (-.43, 1.30, -.024)], INNER[1], 'z')
    obox((.34, .72, 0), (.045, .06, .11), IRON)


def dress(pieces):
    """Puts the rooms behind the names of the kit. -> the names (boards end under rails: houses.py bakes these with inset)"""
    before = dict(pieces)
    for style in WALLS:
        pieces[style + '_in_wall'] = lambda style=style: WALLS[style]('')
        pieces[style + '_in_window'] = lambda style=style: window(style)
        pieces[style + '_in_door'] = lambda style=style: door(style)
    pieces['room_wall'], pieces['room_door'] = room_wall, room_door
    return {k: 'inside' for k in pieces if pieces[k] is not before.get(k)}
