"""Weapon-specific hero animations (and spell casting from the hands).

Poses are key tables of joint deltas over a relaxed base (degrees about X, Y, Z of the rig in
render_characters.Rig). Authoring convention: +X swings a limb forward/up, and on the chest
and neck +X leans forward / looks down (the rig itself tips those back on +X, so _upright
flips them). Each animation lists, per frame, which key (or point between keys) it shows,
so wind-ups and impacts are seen at full strength and strikes snap instead of easing.

Extras the renderer applies: TWO_HAND puts the left hand on the weapon (solved each frame),
FISH_LINE frames add the fishing line and bobber.

    ANIMS: name -> (frame count, pose function(build, i))
"""
import math

import render_characters as R


def _base(b):
    """Relaxed: a slight lean in, eyes ahead, arms loose with soft elbows, blade tip low."""
    return {
        "chest": (b.hunch + 4, 0, 0), "neck": (-b.hunch * 0.7 + 4, 0, 0),
        "shoulder_l": (6, 10, 0), "elbow_l": (22, 0, 0), "hand_l": (-60, 0, 0),
        "shoulder_r": (12, -12, 0), "elbow_r": (38, 0, 0), "hand_r": (-45, 0, 0),
        "hip_l": (3, 4, 0), "knee_l": (-6, 0, 0), "ankle_l": (3, 0, 0),
        "hip_r": (-3, -4, 0), "knee_r": (-6, 0, 0), "ankle_r": (3, 0, 0),
    }


def _mix(a, b, t):
    out = {"_abs": a.get("_abs", False)}
    for k in set(a) | set(b):
        if k == "_abs":
            continue
        va, vb = a.get(k, (0, 0, 0)), b.get(k, (0, 0, 0))
        out[k] = tuple(x + (y - x) * t for x, y in zip(va, vb))
    return out


def _at(b, keys, pos, snap=False):
    """The pose at key position `pos` (2.5 = halfway from key 2 to key 3). Root moves are
    kept short (the reach comes from the legs), so planted feet don't skate."""
    base = _base(b)
    k0 = min(int(pos), len(keys) - 2)
    t = pos - k0
    if not snap:
        t = t * t * (3 - 2 * t)
    p = _mix(keys[k0], keys[k0 + 1], t)
    absolute = p.pop("_abs")
    out = dict(base)
    for k, v in p.items():
        if k == "root_loc":
            continue
        out[k] = v if absolute else tuple(x + y for x, y in zip(base.get(k, (0, 0, 0)), v))
    loc = p.get("root_loc", (0, 0, 0))
    out["root_loc"] = (loc[0], loc[1] * 0.4, loc[2])
    return out


def _timed(keys, times, snap=False):
    return lambda b, i: _at(b, keys, times[i], snap)


def stance(b, i):
    s = math.sin(i / 4.0 * math.tau)
    p = _base(b)
    p["chest"] = (b.hunch + 4 + 1.5 * s, 0, 0)
    p["neck"] = (-b.hunch * 0.7 - 4, 0, 1.5 * s)
    p["shoulder_l"] = (6 - 3 * s, 10, 0)
    p["shoulder_r"] = (12 - 3 * s, -12, 0)
    p["elbow_l"] = (22 + 4 * s, 0, 0)
    p["elbow_r"] = (38 + 4 * s, 0, 0)
    p["root_loc"] = (0, 0, -0.006 * (1 - s))
    return p


def run(b, i):
    """Arms pump against the legs with bent elbows; the sword arm swings less, blade forward."""
    p = R.anim_run(b, i)
    s = math.sin(i / 8.0 * math.tau)
    p["shoulder_l"] = (6 - 45 * s, 12, 0)
    p["shoulder_r"] = (18 + 14 * s, -14, 0)
    p["elbow_l"] = (70 + 20 * max(0.0, -s), 0, 0)
    p["elbow_r"] = (55 + 10 * max(0.0, s), 0, 0)
    p["hand_r"] = (-40, 0, 0)
    return p


SLASH = [  # 1H sword: wind up over the right shoulder, cut diagonally down across, follow through
    {"chest": (-4, 0, -30), "neck": (4, 0, 15), "shoulder_r": (130, -60, 0), "elbow_r": (60, 0, 0), "hand_r": (10, 0, 0),
     "shoulder_l": (35, 15, 0), "elbow_l": (20, 0, 0), "hip_r": (6, 0, 0)},
    {"chest": (4, 0, -12), "neck": (4, 0, 8), "shoulder_r": (150, -35, 0), "elbow_r": (30, 0, 0), "hand_r": (0, 0, 0),
     "shoulder_l": (30, 15, 0), "hip_l": (20, 0, 0), "knee_l": (-15, 0, 0), "root_loc": (0, 0.03, -0.01)},
    {"chest": (16, 0, 25), "neck": (8, 0, -10), "shoulder_r": (70, 15, 0), "elbow_r": (5, 0, 0), "hand_r": (-40, 0, -30),
     "shoulder_l": (-20, 25, 0), "elbow_l": (40, 0, 0), "hip_l": (32, 0, 0), "knee_l": (-28, 0, 0), "hip_r": (-14, 0, 0),
     "root_loc": (0, 0.08, -0.04)},
    {"chest": (14, 0, 35), "neck": (10, 0, -15), "shoulder_r": (25, 45, 0), "elbow_r": (15, 0, 0), "hand_r": (-60, 0, -40),
     "shoulder_l": (-25, 20, 0), "elbow_l": (40, 0, 0), "hip_l": (30, 0, 0), "knee_l": (-25, 0, 0), "hip_r": (-12, 0, 0),
     "root_loc": (0, 0.08, -0.035)},
    {"chest": (4, 0, 8), "shoulder_r": (20, 0, 0), "elbow_r": (25, 0, 0), "hand_r": (5, 0, 0), "root_loc": (0, 0.02, -0.01)},
]
STAB = [  # dagger: crouch with the blade low, lunge and drive it forward, pull back
    {"chest": (12, 0, -15), "neck": (-6, 0, 10), "shoulder_r": (20, -20, 0), "elbow_r": (90, 0, 0), "hand_r": (25, 0, 0),
     "shoulder_l": (40, 20, 0), "elbow_l": (40, 0, 0), "knee_l": (-20, 0, 0), "knee_r": (-20, 0, 0), "root_loc": (0, -0.02, -0.04)},
    {"chest": (18, 0, 10), "neck": (-6, 0, -5), "shoulder_r": (85, -5, 0), "elbow_r": (5, 0, 0), "hand_r": (-35, 0, 0),
     "shoulder_l": (-20, 20, 0), "elbow_l": (50, 0, 0), "hip_l": (35, 0, 0), "knee_l": (-30, 0, 0), "hip_r": (-30, 0, 0),
     "root_loc": (0, 0.12, -0.06)},
    {"chest": (8, 0, -5), "shoulder_r": (30, -15, 0), "elbow_r": (70, 0, 0), "hand_r": (5, 0, 0), "root_loc": (0, 0.02, -0.02)},
]
HEAVY = [  # greatsword, two hands: blade laid back over the shoulders, then driven down in front
    {"chest": (-12, 0, -10), "neck": (-8, 0, 0), "shoulder_r": (170, 10, 0), "elbow_r": (40, 0, 0), "hand_r": (115, 0, 0),
     "root_loc": (0, -0.04, 0.01)},
    {"chest": (-15, 0, -5), "neck": (-10, 0, 0), "shoulder_r": (185, 10, 0), "elbow_r": (55, 0, 0), "hand_r": (115, 0, 0),
     "root_loc": (0, -0.05, 0.015)},
    {"chest": (25, 0, 5), "neck": (10, 0, 0), "shoulder_r": (95, 15, 0), "elbow_r": (10, 0, 0), "hand_r": (-40, 0, 0),
     "hip_l": (38, 0, 0), "knee_l": (-35, 0, 0), "hip_r": (-20, 0, 0), "root_loc": (0, 0.11, -0.08)},
    {"chest": (32, 0, 5), "neck": (14, 0, 0), "shoulder_r": (55, 15, 0), "elbow_r": (10, 0, 0), "hand_r": (-50, 0, 0),
     "hip_l": (38, 0, 0), "knee_l": (-38, 0, 0), "hip_r": (-20, 0, 0), "root_loc": (0, 0.11, -0.1)},
    {"chest": (8, 0, 0), "shoulder_r": (40, 5, 0), "elbow_r": (30, 0, 0), "hand_r": (-60, 0, 0), "root_loc": (0, 0.03, -0.02)},
]
CHOP = [  # hatchet / mace: raise it high behind the head, chop down with the whole body
    {"chest": (-8, 0, -8), "neck": (-6, 0, 0), "shoulder_r": (165, -15, 0), "elbow_r": (120, 0, 0), "hand_r": (25, 0, 0),
     "shoulder_l": (50, 20, 0)},
    {"chest": (-10, 0, -10), "neck": (-6, 0, 0), "shoulder_r": (175, -15, 0), "elbow_r": (125, 0, 0), "hand_r": (35, 0, 0),
     "shoulder_l": (60, 25, 0)},
    {"chest": (24, 0, 6), "neck": (12, 0, 0), "shoulder_r": (85, -5, 0), "elbow_r": (10, 0, 0), "hand_r": (-15, 0, 0),
     "shoulder_l": (-15, 20, 0), "elbow_l": (40, 0, 0), "hip_l": (24, 0, 0), "knee_l": (-22, 0, 0), "root_loc": (0, 0.07, -0.05)},
    {"chest": (30, 0, 8), "neck": (15, 0, 0), "shoulder_r": (55, 0, 0), "elbow_r": (10, 0, 0), "hand_r": (-25, 0, 0),
     "shoulder_l": (-15, 20, 0), "elbow_l": (40, 0, 0), "hip_l": (24, 0, 0), "knee_l": (-24, 0, 0), "root_loc": (0, 0.07, -0.06)},
    {"chest": (6, 0, 0), "shoulder_r": (30, -10, 0), "elbow_r": (40, 0, 0), "hand_r": (10, 0, 0), "root_loc": (0, 0.02, -0.01)},
]
MINE = [  # pickaxe, two hands: over the head, then swung down into the rock ahead
    {"chest": (-12, 0, -5), "neck": (-5, 0, 0), "shoulder_r": (175, 5, 0), "elbow_r": (60, 0, 0), "hand_r": (30, 0, 0),
     "root_loc": (0, -0.02, 0.01)},
    {"chest": (35, 0, 0), "neck": (15, 0, 0), "shoulder_r": (80, 10, 0), "elbow_r": (10, 0, 0), "hand_r": (-20, 0, 0),
     "knee_l": (-25, 0, 0), "knee_r": (-25, 0, 0), "hip_l": (20, 0, 0), "root_loc": (0, 0.04, -0.07)},
    {"chest": (42, 0, 0), "neck": (15, 0, 0), "shoulder_r": (55, 10, 0), "elbow_r": (15, 0, 0), "hand_r": (-30, 0, 0),
     "knee_l": (-30, 0, 0), "knee_r": (-30, 0, 0), "hip_l": (24, 0, 0), "root_loc": (0, 0.04, -0.09)},
    {"chest": (10, 0, 0), "shoulder_r": (100, 5, 0), "elbow_r": (50, 0, 0), "root_loc": (0, 0.0, -0.02)},
]
# Staff, two hands: raised high and back, then slammed down so the head strikes ahead. (The
# staff runs along the forearm: hand -90 with the arm level holds it upright, -180 points
# the head straight ahead.)
BASH = [
    {"chest": (-8, 0, -6), "neck": (-6, 0, 0), "shoulder_r": (138, 2, 0), "elbow_r": (-8, 0, 0), "hand_r": (-40, 0, 0)},
    {"chest": (-12, 0, -8), "neck": (-8, 0, 0), "shoulder_r": (153, 2, 0), "elbow_r": (2, 0, 0), "hand_r": (-50, 0, 0)},
    {"chest": (25, 0, 5), "neck": (10, 0, 0), "shoulder_r": (63, 2, 0), "elbow_r": (-28, 0, 0), "hand_r": (-120, 0, 0),
     "hip_l": (30, 0, 0), "knee_l": (-28, 0, 0), "hip_r": (-15, 0, 0), "root_loc": (0, 0.08, -0.05)},
    {"chest": (30, 0, 5), "neck": (14, 0, 0), "shoulder_r": (43, 2, 0), "elbow_r": (-33, 0, 0), "hand_r": (-125, 0, 0),
     "hip_l": (30, 0, 0), "knee_l": (-30, 0, 0), "hip_r": (-15, 0, 0), "root_loc": (0, 0.08, -0.06)},
    {"chest": (6, 0, 0), "shoulder_r": (13, 0, 0), "elbow_r": (-8, 0, 0), "hand_r": (-20, 0, 0), "root_loc": (0, 0.02, -0.01)},
]
# Bow: side-on, bow upright in the left hand (string toward the archer), draw to the cheek.
_BOW = {"shoulder_l": (90, 0, 0), "elbow_l": (0, 0, 0), "hand_l": (0, 180, 0)}
SHOOT = [
    dict(_abs=True, chest=(0, 0, 30), neck=(4, 0, -28), shoulder_l=(85, 0, 0), elbow_l=(8, 0, 0), hand_l=(0, 180, 0),
         shoulder_r=(80, 0, 0), elbow_r=(40, 0, 0), hand_r=(0, 0, 0)),
    dict(_abs=True, chest=(0, 0, 40), neck=(4, 0, -36), shoulder_r=(90, 0, 0), elbow_r=(110, 0, 0), hand_r=(0, 0, 0), **_BOW),
    dict(_abs=True, chest=(0, 0, 40), neck=(4, 0, -36), shoulder_r=(92, -10, 0), elbow_r=(155, 0, 0), hand_r=(0, 0, 0), **_BOW),
    dict(_abs=True, chest=(0, 0, 40), neck=(4, 0, -36), shoulder_r=(100, -30, -25), elbow_r=(115, 0, 0), hand_r=(25, 0, 0), **_BOW),
    dict(_abs=True, chest=(4, 0, 20), neck=(4, 0, -15), shoulder_l=(45, 0, 0), elbow_l=(20, 0, 0), hand_l=(0, 180, 0),
         shoulder_r=(30, -10, 0), elbow_r=(45, 0, 0), hand_r=(0, 0, 0)),
]
FISH = [  # rod: start back, load it behind the head, whip forward past level, settle
    {"chest": (-6, 0, -15), "shoulder_r": (120, -25, 0), "elbow_r": (70, 0, 0), "hand_r": (-80, 0, 0), "shoulder_l": (60, 0, 0),
     "elbow_l": (60, 0, 0)},
    {"chest": (-10, 0, -20), "neck": (-6, 0, 0), "shoulder_r": (175, -25, 0), "elbow_r": (80, 0, 0), "hand_r": (-175, 0, 0),
     "shoulder_l": (60, 0, 0), "elbow_l": (60, 0, 0)},
    {"chest": (14, 0, 12), "neck": (6, 0, 0), "shoulder_r": (75, -10, 0), "elbow_r": (5, 0, 0), "hand_r": (-90, 0, 0),
     "shoulder_l": (40, 10, 0), "hip_l": (15, 0, 0), "root_loc": (0, 0.04, -0.02)},
    {"chest": (8, 0, 5), "neck": (8, 0, 0), "shoulder_r": (70, -10, 0), "elbow_r": (15, 0, 0), "hand_r": (-110, 0, 0),
     "shoulder_l": (35, 10, 0), "root_loc": (0, 0.03, -0.015)},
]
THROW = [  # spell: draw the hand back by the ear (it forms in the palm), throw it from the palm
    {"chest": (-4, 0, -25), "neck": (0, 0, 15), "shoulder_r": (95, -50, 0), "elbow_r": (120, 0, 0), "hand_r": (40, 0, 0),
     "shoulder_l": (80, 20, 0), "elbow_l": (15, 0, 0)},
    {"chest": (-6, 0, -32), "neck": (0, 0, 20), "shoulder_r": (110, -55, 0), "elbow_r": (135, 0, 0), "hand_r": (50, 0, 0),
     "shoulder_l": (80, 25, 0), "elbow_l": (10, 0, 0)},
    {"chest": (16, 0, 35), "neck": (6, 0, -20), "shoulder_r": (95, 5, 0), "elbow_r": (0, 0, 0), "hand_r": (10, 0, 0),
     "shoulder_l": (-25, 20, 0), "elbow_l": (40, 0, 0), "hip_l": (28, 0, 0), "knee_l": (-22, 0, 0), "hip_r": (-15, 0, 0),
     "root_loc": (0, 0.08, -0.04)},
    {"chest": (12, 0, 25), "neck": (6, 0, -15), "shoulder_r": (88, 5, 0), "elbow_r": (5, 0, 0), "hand_r": (0, 0, 0),
     "shoulder_l": (-20, 20, 0), "elbow_l": (40, 0, 0), "hip_l": (26, 0, 0), "knee_l": (-20, 0, 0), "root_loc": (0, 0.07, -0.035)},
    {"chest": (4, 0, 5), "shoulder_r": (35, -10, 0), "elbow_r": (40, 0, 0), "root_loc": (0, 0.02, -0.01)},
]
CHANNEL = [  # spell: hands come up and open wide, palms up, face lifted
    {"chest": (-3, 0, 0), "shoulder_l": (60, 35, 0), "elbow_l": (60, 0, 0), "hand_l": (40, 0, 0), "shoulder_r": (60, -35, 0),
     "elbow_r": (60, 0, 0), "hand_r": (40, 0, 0)},
    {"chest": (-10, 0, 0), "neck": (-10, 0, 0), "shoulder_l": (95, 60, 0), "elbow_l": (30, 0, 0), "hand_l": (50, 0, 0),
     "shoulder_r": (95, -60, 0), "elbow_r": (30, 0, 0), "hand_r": (50, 0, 0), "root_loc": (0, 0, 0.01)},
    {"chest": (-15, 0, 0), "neck": (-15, 0, 0), "shoulder_l": (105, 70, 0), "elbow_l": (20, 0, 0), "hand_l": (60, 0, 0),
     "shoulder_r": (105, -70, 0), "elbow_r": (20, 0, 0), "hand_r": (60, 0, 0), "root_loc": (0, 0, 0.015)},
    {"chest": (-4, 0, 0), "neck": (-4, 0, 0), "shoulder_l": (60, 40, 0), "elbow_l": (40, 0, 0), "hand_l": (40, 0, 0),
     "shoulder_r": (60, -40, 0), "elbow_r": (40, 0, 0), "hand_r": (40, 0, 0)},
]
BLOCK = [  # blade up and across above the head, brace, take the blow (rock back), hold
    {},
    {"shoulder_r": (83, -5, 0), "elbow_r": (80, 0, 0), "hand_r": (55, 0, 80), "shoulder_l": (84, 25, 0), "elbow_l": (50, 0, 0),
     "chest": (-4, 0, -12), "knee_l": (-14, 0, 0), "knee_r": (-14, 0, 0), "root_loc": (0, -0.01, -0.025)},
    {"shoulder_r": (76, -5, 0), "elbow_r": (88, 0, 0), "hand_r": (52, 0, 85), "shoulder_l": (78, 25, 0), "elbow_l": (58, 0, 0),
     "chest": (-12, 0, -16), "neck": (-6, 0, 0), "knee_l": (-20, 0, 0), "knee_r": (-18, 0, 0), "hip_r": (-10, 0, 0),
     "root_loc": (0, -0.06, -0.035)},
    {"shoulder_r": (83, -5, 0), "elbow_r": (80, 0, 0), "hand_r": (55, 0, 80), "shoulder_l": (84, 25, 0), "elbow_l": (50, 0, 0),
     "chest": (-5, 0, -12), "knee_l": (-15, 0, 0), "knee_r": (-15, 0, 0), "root_loc": (0, -0.03, -0.028)},
]


def die(b, i, n=8):
    """Struck: a stagger with the head snapped back, the knees give and he kneels, then tips
    over backward (speeding up like a real fall) and lies still, arm thrown above the head."""
    t = i / (n - 1)
    stagger = math.sin(min(1.0, t / 0.3) * math.pi)
    buckle = min(1.0, max(0.0, (t - 0.1) / 0.3))
    buckle = buckle * buckle * (3 - 2 * buckle)
    fall = max(0.0, (t - 0.45) / 0.55)
    fall = fall * fall
    land = max(0.0, (t - 0.85) / 0.15)
    p = _base(b)
    p["chest"] = (b.hunch - 18 * stagger + 25 * buckle * (1 - fall) - 15 * fall, 0, 8 * stagger)
    p["neck"] = (-15 * stagger - 25 * fall + 10 * land, 0, 10 * fall)
    p["hip_l"] = (3 + 75 * buckle * (1 - fall), 4, 0)
    p["hip_r"] = (-3 + 65 * buckle * (1 - fall), -4, 0)
    p["knee_l"] = (-6 - 100 * buckle * (1 - fall * 0.8), 0, 0)
    p["knee_r"] = (-6 - 95 * buckle * (1 - fall * 0.8), 0, 0)
    p["ankle_l"] = (3 + 25 * buckle * (1 - fall), 0, 0)
    p["ankle_r"] = (3 + 20 * buckle * (1 - fall), 0, 0)
    flail = stagger * 0.8 + fall * (1 - land)
    p["shoulder_l"] = (6 + 50 * flail + 40 * land, 10 + 35 * flail + 30 * land, 0)
    p["shoulder_r"] = (12 + 45 * flail + 138 * land, -12 - 40 * flail - 20 * land, 0)
    p["elbow_l"] = (22 + 25 * flail - 15 * land, 0, 0)
    p["elbow_r"] = (38 + 20 * flail - 30 * land, 0, 0)
    p["hand_r"] = (-45 + 45 * land, 0, 0)
    p["root"] = (86 * fall, 0, 0)
    bounce = 0.01 if i == n - 2 else 0.0
    p["root_loc"] = (0, -0.05 * stagger + 0.72 * fall, -0.45 * buckle * (1 - fall) + 0.1 * fall + bounce)
    return p


def _upright(fn):
    """Poses are written with +X on the chest and neck meaning lean forward / look down;
    those rig joints point up, so +X tips them back. Flip it."""
    def posed(b, i):
        p = fn(b, i)
        for j in ("chest", "neck"):
            if j in p:
                p[j] = (-p[j][0], p[j][1], p[j][2])
        return p
    return posed


def _double(times):
    """Twice the frames: an in-between before each next key time, the last pose held."""
    out = []
    for a, b in zip(times, times[1:]):
        out += [a, (a + b) / 2.0]
    return out + [times[-1], times[-1]]


# Key time shown by each frame (doubled from the key-per-frame plan for smoother motion).
TIMES = {name: _double(t) for name, t in {
    "slash": [0, 1, 2, 3, 3.5, 4], "stab": [0, 0.5, 1, 1, 2], "heavy": [0, 1, 2, 3, 3.5, 4],
    "chop": [0, 1, 2, 3, 3.5, 4], "mine": [0, 0.6, 1, 2, 2, 3], "bash": [0, 1, 2, 3, 3.5, 4],
    "shoot": [0, 1, 2, 2, 3, 4], "fish": [0, 0.5, 1, 2, 2.5, 3], "throw": [0, 1, 2, 3, 4],
    "channel": [0, 1, 2, 2, 3], "block": [0, 1, 2, 3]}.items()}
_KEYS = {"slash": (SLASH, True), "stab": (STAB, True), "heavy": (HEAVY, True), "chop": (CHOP, True), "mine": (MINE, True),
         "bash": (BASH, True), "shoot": (SHOOT, False), "fish": (FISH, True), "throw": (THROW, True),
         "channel": (CHANNEL, False), "block": (BLOCK, False)}

def sit(b, i):
    """Seated at a bench or loom: thighs level, shins down, back straight, hands resting forward on the work
    (2 frames: a slow breath). root_loc lowers the pelvis so the feet stay on the floor."""
    s = (i % 2)
    p = _base(b)
    p["chest"] = (b.hunch + 6 + 1.0 * s, 0, 0)
    p["neck"] = (-b.hunch * 0.7 - 2, 0, 0)
    p["hip_l"] = (88, 4, 0)
    p["hip_r"] = (88, -4, 0)
    p["knee_l"] = (-88, 0, 0)
    p["knee_r"] = (-88, 0, 0)
    p["ankle_l"] = (3, 0, 0)
    p["ankle_r"] = (3, 0, 0)
    p["shoulder_l"] = (38, 8, 0)
    p["shoulder_r"] = (42, -8, 0)
    p["elbow_l"] = (60 + 2 * s, 0, 0)
    p["elbow_r"] = (64 + 2 * s, 0, 0)
    p["root_loc"] = (0, 0.06, -0.30)
    return p


ANIMS = {"sit": (2, _upright(sit)), "stance": (8, _upright(lambda b, i: stance(b, i / 2.0))), "run": (16, _upright(lambda b, i: run(b, i / 2.0))),
         "die": (16, _upright(lambda b, i: die(b, i, 16)))}
for _name, (_keys_, _snap) in _KEYS.items():
    ANIMS[_name] = (len(TIMES[_name]), _upright(_timed(_keys_, TIMES[_name], _snap)))

# --- Fishing pose: the angler holds the rod up and out over the water with both hands -----------
# (owner-approved mock-up build/mockups/fish/rod_pose_mockup.png; tools/blender/rod_pose_mockup.py).
# Right arm: shoulder 34, elbow 72, hand -56 degrees, so the rod rises ~55 degrees over the water; the left hand is
# solved onto the rod above the right (TWO_HAND). The rod itself is bent per frame (FISH_BEND, radians of tip droop).
FISH_POSE_ANIMS = ["fish_wait", "fish_nibble", "fish_fight", "fish_hoist", "fish_carry"]
# name: [(shoulder x, shoulder y, elbow, hand, chest lean, chest twist, drop) per frame]
_FP = {
    "fish_wait": [(34 + 1.5 * math.sin(i / 4.0 * math.tau), -6, 72 + 2 * math.sin(i / 4.0 * math.tau), -56, -3 + 0.8 * math.sin(i / 4.0 * math.tau), 0,
                   0.004 * math.sin(i / 4.0 * math.tau)) for i in range(4)],
    "fish_nibble": [(34, -6, 72, -52, -2, 0, 0.0), (35, -6, 73, -46, -2, 0, 0.0), (34, -6, 72, -52, -2, 0, 0.0), (36, -6, 74, -44, -3, 0, 0.004)],
    "fish_fight": [(40, -6, 80, -52, -10, 4, 0.01), (45, -6, 84, -50, -14, 0, 0.02), (40, -6, 80, -52, -10, -4, 0.01), (38, -6, 78, -54, -8, 0, 0.0)],
    "fish_hoist": [(40, -6, 80, -52, -10, 0, 0.01), (58, -6, 76, -48, -14, 0, 0.0), (75, -6, 70, -40, -14, 0, -0.01),
                   (80, -6, 68, -38, -10, 0, -0.01), (70, -6, 70, -40, -8, 0, 0.0)],
}
FISH_BEND = {
    "fish_wait": [0.30, 0.33, 0.30, 0.27],
    "fish_nibble": [0.50, 0.85, 0.50, 0.95],
    "fish_fight": [1.00, 1.15, 1.00, 0.90],
    "fish_hoist": [1.00, 1.10, 0.80, 0.50, 0.40],
    "fish_carry": [0.15] * 8,
}


def _fish_pose(name):
    keys = _FP[name]

    def pose(b, i):
        sr0, sr1, er, hr, lean, twist, drop = keys[i]
        p = _base(b)
        p.update(shoulder_r=(sr0, sr1, 0), elbow_r=(er, 0, 0), hand_r=(hr, 0, 0), chest=(b.hunch + lean, 0, twist),
                 root_loc=(0, 0, -drop))
        return p
    return pose


def _fish_carry(b, i):
    """Walking with the rod held up and forward in the right hand (the run, with that arm fixed); the left arm swings."""
    p = run(b, float(i))
    p["shoulder_r"] = (22, -10, 0)
    p["elbow_r"] = (85, 0, 0)
    p["hand_r"] = (-38, 0, 0)
    return p


for _n in _FP:
    ANIMS[_n] = (len(_FP[_n]), _upright(_fish_pose(_n)))
ANIMS["fish_carry"] = (8, _upright(_fish_carry))

# The left hand's place on the weapon, in the right grip's frame (sword grips run along +Y;
# the staff runs along +Z).
TWO_HAND = {"heavy": (0, -0.1, 0), "mine": (0, 0.28, 0), "bash": (0, 0, 0.35),
            "fish_wait": (0, 0.24, 0), "fish_nibble": (0, 0.24, 0), "fish_fight": (0, 0.24, 0), "fish_hoist": (0, 0.24, 0)}
def fish_line(i):
    """The fishing line for fish frame i, as points in the right grip's frame (the rod runs
    along +Y to its tip at Y 1.74), or None. It streams out behind the tip on the whip and
    flies out ahead to the bobber (the last point) as the cast settles."""
    pos = TIMES["fish"][i]
    if pos < 1.9:
        return None
    u = max(0.0, min(1.0, pos - 2.0))
    a = ((0.0, 1.95, 0.18), (0.0, 2.1, 0.32))
    c = ((0.0, 2.05, -0.12), (0.0, 2.4, -0.38))
    mid = tuple(x + (y - x) * u for x, y in zip(a[0], c[0]))
    end = tuple(x + (y - x) * u for x, y in zip(a[1], c[1]))
    return [(0.0, 1.74, 0.0), mid, end]

WEAPON_ANIM = {
    "dagger": "stab", "dagger_offhand": "stab",
    "sword": "slash", "shortsword": "slash", "longsword": "slash", "greatsword": "heavy",
    "battle_axe": "chop", "hatchet": "chop",
    "mace": "slash", "pickaxe": "mine",
    "spear": "stab", "bardiche": "heavy",
    "quarterstaff": "bash", "staff": "bash",
    "mage_staff": "bash", "greatstaff": "bash",
    "bow": "shoot", "longbow": "shoot",
    "spell_focus": "throw", "fishing_rod": "fish",
}
PREVIEW_WEAPON = {"stance": "longsword", "run": "longsword", "slash": "longsword", "stab": "dagger", "heavy": "greatsword",
                  "chop": "hatchet", "mine": "pickaxe", "bash": "greatstaff", "shoot": "longbow", "fish": "fishing_rod",
                  "throw": None, "channel": None, "block": "longsword", "die": "longsword"}


def solve_left_hand(rig, target):
    """Two-bone IK: turn shoulder_l and elbow_l so the left grip lands on `target` (a world
    point), the elbow bending down and out. Call after posing and a view-layer update."""
    import bpy
    import mathutils
    V = mathutils.Vector
    bpy.context.view_layer.update()
    b = rig.b
    l1, l2 = b.upper_arm, b.forearm + 0.035
    sh = rig.j["shoulder_l"]
    S = sh.matrix_world.translation.copy()
    T = V(target)
    d_vec = T - S
    d = min(d_vec.length, l1 + l2 - 1e-3)
    dirv = d_vec.normalized()
    chest = rig.j["chest"].matrix_world.to_3x3().normalized()
    pole = chest @ V((-0.6, 0.2, -1.0))  # elbow out to the left and down
    perp = (pole - dirv * pole.dot(dirv)).normalized()
    ca = max(-1.0, min(1.0, (l1 * l1 + d * d - l2 * l2) / (2 * l1 * d)))
    a = math.acos(ca)
    E = S + l1 * (math.cos(a) * dirv + math.sin(a) * perp)
    u = (E - S).normalized()
    f = (S + dirv * d - E).normalized()
    z = -u
    y = (f - u * f.dot(u)).normalized()
    x = y.cross(z)
    world = mathutils.Matrix((x, y, z)).transposed()
    local = chest.transposed() @ world
    sh.rotation_euler = local.to_euler("XYZ")
    rig.j["elbow_l"].rotation_euler = (math.atan2(f.dot(y), f.dot(u)), 0.0, 0.0)
    rig.j["hand_l"].rotation_euler = (0.0, 0.0, 0.0)
