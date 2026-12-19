"""KayKit Character Animations 1.1 (Kay Lousberg, CC0) retargeted onto the Meshy mixamorig bodies.

Source: the Rig_Medium clips (Rig_Medium_CombatRanged.glb, Rig_Medium_Tools.glb, Rig_Medium_CombatMelee.glb) from the KayKit
collection (CC0, https://kaylousberg.com), read here from a public GitHub mirror of the CC0 files. Not committed: set
KAYKIT_DIR to the folder that holds the Rig_Medium .glb files.

Method (no bone axes): the clip is sampled with gltf_anim (exact node frames, no Blender import). For each mapped bone the
source's world rotation delta from its rest (T-pose, both bodies face -Y) is carried over through the two rest frames built
from the limb directions (the retarget_lib.py method): Q = Dsrc * Fs * Ft^T. Hips: the source hip travel scaled by the leg
ratio, feet re-planted with rigkit's leg IK. KayKit has no clavicle or neck: the shoulders follow the chest, the neck takes half
of the head. The arms are NOT taken from the source (its chibi proportions put the hands in other places): the source's
weapon path (its handslot frames, mapped from its shoulders to ours by the arm-length ratio) is handed to our own arm solvers.
"""
import os, math
import numpy as np
from mathutils import Vector, Matrix, Quaternion
import gltf_anim as GA
import rigkit as rk
from rigkit import nrm

KAYKIT_DIR = os.environ.get('KAYKIT_DIR', '/home/claude/georgeqle/assets-kaykit-3d-characters/assets/kaykit/character-animations-1.1/Animations/gltf/Rig_Medium')
FILES = {'bow': 'Rig_Medium_CombatRanged.glb', 'tools': 'Rig_Medium_Tools.glb', 'melee': 'Rig_Medium_CombatMelee.glb'}
MAP = [('hips', 'Hips', 'spine'), ('spine', 'Spine', 'chest'), ('chest', 'Spine2', 'head'), ('head', 'Head', None),
       ('upperleg.l', 'LeftUpLeg', 'lowerleg.l'), ('lowerleg.l', 'LeftLeg', 'foot.l'), ('foot.l', 'LeftFoot', 'toes.l'),
       ('upperleg.r', 'RightUpLeg', 'lowerleg.r'), ('lowerleg.r', 'RightLeg', 'foot.r'), ('foot.r', 'RightFoot', 'toes.r'),
       ('upperarm.l', 'LeftArm', 'lowerarm.l'), ('lowerarm.l', 'LeftForeArm', 'wrist.l'), ('wrist.l', 'LeftHand', 'hand.l'),
       ('upperarm.r', 'RightArm', 'lowerarm.r'), ('lowerarm.r', 'RightForeArm', 'wrist.r'), ('wrist.r', 'RightHand', 'hand.r')]
TGT_CHILD = {'Hips': 'Spine', 'Spine': 'Spine2', 'Spine2': 'Neck', 'Head': None, 'LeftUpLeg': 'LeftLeg', 'LeftLeg': 'LeftFoot',
             'LeftFoot': 'LeftToeBase', 'RightUpLeg': 'RightLeg', 'RightLeg': 'RightFoot', 'RightFoot': 'RightToeBase',
             'LeftArm': 'LeftForeArm', 'LeftForeArm': 'LeftHand', 'LeftHand': None, 'RightArm': 'RightForeArm',
             'RightForeArm': 'RightHand', 'RightHand': None}
FWD, UP = Vector((0, -1, 0)), Vector((0, 0, 1))


def frame3(d, ref):
    d = nrm(d); p = ref - d * ref.dot(d)
    if p.length < 1e-4:
        p = Vector((1, 0, 0)) - d * d.x
    p = nrm(p)
    return Matrix((d, p, d.cross(p))).transposed()


def m3(M):
    R = Matrix([list(M[i][:3]) for i in range(3)])
    for c in range(3):
        col = R.col[c]; col.normalize(); R.col[c] = col
    return R.orthogonalized() if hasattr(R, 'orthogonalized') else R


def v3(M):
    return Vector((M[0][3], M[1][3], M[2][3]))


class Source:
    def __init__(self, kind):
        self.g = GA.Gltf(os.path.join(KAYKIT_DIR, FILES[kind]))
        W = self.g.world(None, 0)
        self.rest = W
        self.rest_rot = {n: m3(W[n]) for n in W}
        self.rest_pos = {n: v3(W[n]) for n in W}

    def duration(self, clip):
        return self.g.duration(clip)

    def sample(self, clip, t):
        W = self.g.world(clip, t)
        return {n: (m3(W[n]), v3(W[n])) for n in W}


class Retarget:
    def __init__(self, st, src):
        self.st, self.src = st, src
        r = st.rig
        RH = r.RH
        self.TF, self.SF = {}, {}
        rp = src.rest_pos
        for sb, tb, sc in MAP:
            tc = TGT_CHILD[tb]
            if tc is None:
                d = UP if tb == 'Head' else (r.HAND0[tb[:-4]] if tb.endswith('Hand') else FWD)
            else:
                d = RH[tc] - RH[tb]
            ref = UP if tb.endswith(('Foot', 'ToeBase')) else FWD
            self.TF[tb] = frame3(d, ref)
            ds = UP if sc is None else rp[sc] - rp[sb]
            self.SF[sb] = frame3(ds, ref)
        # proportions: leg (hip height) and arm ratio, shoulder centres
        self.leg_k = RH['Hips'].z / rp['hips'].z
        sarm = (rp['lowerarm.r'] - rp['upperarm.r']).length + (rp['wrist.r'] - rp['lowerarm.r']).length
        self.arm_k = st.arm_len['Right'] / sarm
        self.sh_src = (rp['upperarm.r'] + rp['upperarm.l']) / 2
        self.sh_tgt = (RH['RightArm'] + RH['LeftArm']) / 2

    def body(self, fr, feet=None):
        """a Pose with the source's trunk, head and legs (arms left at rest for the arm solvers)"""
        st, r = self.st, self.st.rig
        P = r.pose()
        for sb, tb, sc in MAP:
            if 'arm' in sb or 'wrist' in sb:
                continue
            Rs, _ = fr[sb]
            P.Q[tb] = (Rs @ self.src.rest_rot[sb].inverted()) @ self.SF[sb] @ self.TF[tb].transposed()
        # spine1 between spine and chest, neck half the head, shoulders with the chest
        P.Q['Spine1'] = P.Q['Spine'].to_quaternion().slerp(P.Q['Spine2'].to_quaternion(), 0.5).to_matrix()
        P.Q['Neck'] = P.Q['Spine2'].to_quaternion().slerp(P.Q['Head'].to_quaternion(), 0.5).to_matrix()
        for s in rk.SIDES:
            P.Q[s + 'Shoulder'] = P.Q['Spine2']
        hip = fr['hips'][1]
        h0 = self.src.rest_pos['hips']
        k = min(self.leg_k, 1.3)     # the chibi source's hip travel is large for its short legs: carry it at near real size
        P.hip = r.RH['Hips'] + Vector(((hip.x - h0.x) * k, (hip.y - h0.y) * k, (hip.z - h0.z) * self.leg_k))
        if feet:
            for s in rk.SIDES:
                P.leg(s, feet[s][0], feet[s][1])
        return P

    def feet_from(self, fr):
        """ankle targets and foot yaws of a source frame, mapped (for planting)"""
        out = {}
        for s, a in (('Left', 'l'), ('Right', 'r')):
            p = fr['foot.' + a][1]
            rel = (p - self.src.rest_pos["foot." + a]) * min(self.leg_k, 1.4)
            tgt = self.st.rig.RH[s + 'Foot'] + Vector((rel.x, rel.y, 0.0))
            d = fr['toes.' + a][1] - p
            yaw = math.degrees(math.atan2(d.x, -d.y))
            out[s] = (Vector((tgt.x, tgt.y, self.st.rig.RH[s + 'Foot'].z)), yaw)
        return out

    def point(self, p_src, P=None, fr=None):
        """a source point (e.g. a handslot) mapped to our body: relative to the shoulder centre, scaled by the arm ratio. With P and
        fr given, relative to the posed shoulder centres (the clip's own lean carried over)."""
        if P is not None and fr is not None:
            s_src = (fr['upperarm.r'][1] + fr['upperarm.l'][1]) / 2
            s_tgt = (P.pos('RightArm') + P.pos('LeftArm')) / 2
            return s_tgt + (Vector(p_src) - s_src) * self.arm_k
        return self.sh_tgt + (Vector(p_src) - self.sh_src) * self.arm_k


def lean_more(P, deg, hip_back=0.0):
    """bend the retargeted trunk further forward by deg (the whole spine chain turns about her side axis at the spine base),
    with the hips pushed back by hip_back metres to stay over the feet"""
    R = rk.Rx(math.radians(deg))
    for n in ('Spine', 'Spine1', 'Spine2', 'Neck', 'Head', 'LeftShoulder', 'RightShoulder'):
        if n in P.Q:
            P.Q[n] = R @ P.Q[n]
    P.hip = P.hip + Vector((0, hip_back, -abs(hip_back) * 0.6))
