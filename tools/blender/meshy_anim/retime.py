"""Phase D0 clip re-timing (docs/plans/outfits_finish_plan.md, handoff_d0.md): every action clip starts and ends
near the class's stance pose, so the hero no longer snaps from upright to a deep crouch when a clip starts.

Pure Pose maths (no bpy calls except mathutils), used by grip_poses.py / grip_poses_x.py with --retime=1.

  blend_pose(Pa, Pb, t)  Pose between two poses (world rotations slerped, hips and fist amounts lerped)
  joint_vec(P)           the joints the sprite shows, relative to a hip origin (the sprites are centred on the first
                         frame's hips, so a clip is compared in that frame)
  Plan                   per clip: how the posed frames are re-timed to the stance
        mode 'once'  ramp from the stance into the clip and back out (the clip is sped up a little in between)
        mode 'in'    ramp in only (die: the body ends on the floor)
        mode 'loop'  walk / run: the loop keeps closed, its phase starts where the pose is nearest the stance
        mode 'none'  untouched (sit: two sprites, a state not a transition)
  The ramp lengths are searched per clip (smallest that brings the first and last sprite steps to <= RATIO x the
  clip's own normal step) from the sprite sample times (n samples, once or loop).
"""
import copy, math
from mathutils import Matrix, Quaternion, Vector

RATIO = 1.5
JOINTS = ('Hips', 'Spine', 'Spine2', 'Neck', 'Head', 'LeftArm', 'LeftForeArm', 'LeftHand', 'RightArm', 'RightForeArm',
          'RightHand', 'LeftUpLeg', 'LeftLeg', 'LeftFoot', 'RightUpLeg', 'RightLeg', 'RightFoot')


def smooth(x):
    x = max(0.0, min(1.0, x))
    return x * x * (3.0 - 2.0 * x)


def clamp_wrist(Pk, side, d, tt, lo=-22.0, hi=20.0):
    """turn the hand line d about the palm normal so the wrist deviation (forearm -> hand line, rigkit measure) stays in
    [lo, hi] degrees; a half-way arm between two very different grips otherwise bends the wrist past the audit's limit"""
    dev = Pk.measure()['wrist_dev_' + side]
    want = max(lo, min(hi, dev))
    if abs(want - dev) < 0.05:
        return d, tt
    n = Pk.hand_axes(side)[2]
    ax = -n if side == 'Right' else n
    R = Matrix.Rotation(math.radians(want - dev), 3, ax)
    d2 = (R @ d).normalized()
    t2 = tt - d2 * tt.dot(d2)
    t2 = t2.normalized() if t2.length > 1e-6 else tt
    Pk.hand(side, d2, t2)
    return d2, t2


def blend_pose(Pa, Pb, t, arms_ik=False):
    """t = 0 -> Pa, 1 -> Pb. Absolute (world) bone rotations are slerped, so the chain stays a valid skeleton."""
    if t <= 0.0:
        return copy.copy(Pa)
    if t >= 1.0:
        return copy.copy(Pb)
    P = copy.copy(Pa)
    P.Q = {}
    for n, Ra in Pa.Q.items():
        Rb = Pb.Q.get(n, Ra)
        qa, qb = Ra.to_quaternion(), Rb.to_quaternion()
        if qa.dot(qb) < 0.0:
            qb = -qb
        P.Q[n] = qa.slerp(qb, t).to_matrix()
    for n, Rb in Pb.Q.items():
        if n not in P.Q:
            P.Q[n] = Rb.copy()
    P.hip = Pa.hip.lerp(Pb.hip, t)
    # arms: re-solve the two-bone chain from the blended wrist / elbow / hand line, so a half-way arm stays on its
    # elbow hinge and keeps the forearm twist inside the limits (slerping the world rotations alone left both off);
    # mixed in with sin(pi t), so the pure clip and the pure stance are untouched
    k = math.sin(math.pi * t)
    r = Pa.r
    for side in (('Right', 'Left') if arms_ik else ()):
        Sa, Sb, Sn = Pa.pos(side + 'Arm'), Pb.pos(side + 'Arm'), P.pos(side + 'Arm')
        Wr = (Pa.pos(side + 'Hand') - Sa).lerp(Pb.pos(side + 'Hand') - Sb, t)
        Ua = (Pa.pos(side + 'ForeArm') - Sa).normalized().lerp((Pb.pos(side + 'ForeArm') - Sb).normalized(), t)
        Pk = copy.copy(P)
        Pk.Q = dict(P.Q); Pk.reach = dict(P.reach)
        Pk.arm(side, Sn + Wr, Ua)
        da, ta = Pa.hand_axes(side)[:2]
        db, tb = Pb.hand_axes(side)[:2]
        d = da.lerp(db, t).normalized()
        tt = ta.lerp(tb, t)
        tt = (tt - d * tt.dot(d)).normalized()
        Pk.hand(side, d, tt)
        d, tt = clamp_wrist(Pk, side, d, tt)
        Qh_old = P.Q[side + 'Hand']
        for b in (side + 'Arm', side + 'ForeArm', side + 'Hand'):
            qa, qb = P.Q[b].to_quaternion(), Pk.Q[b].to_quaternion()
            if qa.dot(qb) < 0.0:
                qb = -qb
            P.Q[b] = qa.slerp(qb, k).to_matrix()
        if r.fingers:        # fingers follow the hand: blend them relative to it
            for n in list(P.Q):
                if n.startswith(side + 'Hand') and n != side + 'Hand':
                    ra = Pa.Q[side + 'Hand'].transposed() @ Pa.Q[n]
                    rb = Pb.Q[side + 'Hand'].transposed() @ Pb.Q[n]
                    qa, qb = ra.to_quaternion(), rb.to_quaternion()
                    if qa.dot(qb) < 0.0:
                        qb = -qb
                    P.Q[n] = P.Q[side + 'Hand'] @ qa.slerp(qb, t).to_matrix()
    # feet: the slerped legs do not keep the soles on the floor; carry the ankles' height over from the two poses
    tz = [min(Pa.pos(f + 'Foot').z, 1e9) * (1 - t) + Pb.pos(f + 'Foot').z * t for f in ('Left', 'Right')]
    az = [P.pos(f + 'Foot').z for f in ('Left', 'Right')]
    d = max(tz[0] - az[0], tz[1] - az[1])
    P.hip = P.hip + Vector((0.0, 0.0, d))
    P.reach = {s: max(Pa.reach.get(s, -1.0), Pb.reach.get(s, -1.0)) for s in Pa.reach}
    P.grip = {s: Pa.grip.get(s, 0.0) * (1 - t) + Pb.grip.get(s, 0.0) * t for s in set(Pa.grip) | set(Pb.grip)}
    for a in ('_lv', 'guard', 'idle', 'field'):      # solver caches of the source poses do not carry over
        if hasattr(P, a):
            try:
                delattr(P, a)
            except AttributeError:
                pass
    return P


def joint_vec(P, origin):
    return [P.pos(j) - origin for j in JOINTS]


def dist(a, b):
    return sum((x - y).length for x, y in zip(a, b)) / len(a)


def origin_of(P):
    return Vector((P.hip.x, P.hip.y, 0.0))


def sample_frames(n_frames, n_samples, mode):
    """fractional action frames the sprites sample (sprite_vox.py): once i/(n-1), loop i/n over frame 0 .. n_frames-1"""
    span = n_frames - 1
    return [span * (i / n_samples if mode == 'loop' else i / max(n_samples - 1, 1)) for i in range(n_samples)]


class Plan:
    def __init__(self, mode, a=0.0, b=0.0, shift=0, cycle=None):
        self.mode, self.a, self.b, self.shift, self.cycle = mode, a, b, shift, cycle

    def tau_to_src(self, tau):
        """action time 0..1 -> (source time 0..1, weight of the clip against the stance)"""
        a, b = self.a, self.b
        s = (tau - a * 0.5) / max(1e-6, 1.0 - a * 0.5 - b * 0.5)
        s = max(0.0, min(1.0, s))
        w = smooth(tau / a) if a > 0 else 1.0
        if b > 0:
            w *= smooth((1.0 - tau) / b)
        return s, w

    def pose_at(self, posed, Pi, off, tau):
        """the retimed pose at action time tau (0..1). posed: list of the class-posed integer frames; Pi: the stance
        pose; off: the hips' xy offset that puts the clip's first frame on the stance's"""
        n = len(posed)
        if self.mode == 'none':
            f = tau * (n - 1)
            return self._lerp_frames(posed, f)
        if self.mode == 'loop':
            L = self.cycle
            f = tau * (n - 1) + self.shift
            i0 = int(math.floor(f)); fr = f - i0
            Pa, Pb = posed[i0 % L], posed[(i0 + 1) % L]
            return blend_pose(Pa, Pb, fr) if fr > 1e-9 else copy.copy(Pa)
        s, w = self.tau_to_src(tau)
        Pc = self._lerp_frames(posed, s * (n - 1))
        Pc.hip = Pc.hip + off
        return blend_pose(Pi, Pc, w, arms_ik=True)

    @staticmethod
    def _lerp_frames(posed, f):
        n = len(posed)
        f = max(0.0, min(n - 1.0, f))
        i0 = int(math.floor(f)); fr = f - i0
        if fr < 1e-9 or i0 + 1 >= n:
            return copy.copy(posed[min(i0, n - 1)])
        P = blend_pose(posed[i0], posed[i0 + 1], fr)
        for side in ('Right', 'Left'):          # between two keyed frames the slerped hand can leave the wrist's range
            d_, t_ = P.hand_axes(side)[:2]
            clamp_wrist(P, side, d_, t_, -26.0, 22.0)
        return P


def sprite_poses(plan, posed, Pi, off, n_samples, mode):
    n = len(posed)
    return [plan.pose_at(posed, Pi, off, f / (n - 1)) for f in sample_frames(n, n_samples, mode)]


def stats(poses, stance_vecs):
    """joint-space distances (metres, mean over the joints), every pose against the origin of its own first frame
    (what the sprites do): first/last step into/out of the stance, the clip's normal step"""
    org = origin_of(poses[0])
    V = [joint_vec(P, org) for P in poses]
    steps = [dist(V[i], V[i + 1]) for i in range(len(V) - 1)]
    mid = sorted(steps)[len(steps) // 2] if steps else 0.0
    pop_in = sum(dist(sv, V[0]) for sv in stance_vecs) / len(stance_vecs)
    pop_out = sum(dist(sv, V[-1]) for sv in stance_vecs) / len(stance_vecs)
    return {'pop_in': pop_in, 'pop_out': pop_out, 'step': mid, 'first_step': steps[0] if steps else 0.0,
            'last_step': steps[-1] if steps else 0.0, 'max_step': max(steps) if steps else 0.0}


def stance_vectors(Pi_frames):
    org = origin_of(Pi_frames[0])
    return [joint_vec(P, org) for P in Pi_frames]


def choose_plan(mode, posed, Pi, Pi_frames, n_samples, smode, log=print, clip='', valid=None):
    """search the plan for one clip. Returns (plan, stats before, stats after)"""
    n = len(posed)
    org0 = origin_of(Pi)
    off = Vector((Pi.hip.x - posed[0].hip.x, Pi.hip.y - posed[0].hip.y, 0.0))
    sv = stance_vectors(Pi_frames)
    base_plan = Plan('none')
    base = stats(sprite_poses(base_plan, posed, Pi, off, n_samples, smode), sv)
    if mode == 'none':
        return base_plan, off, base, base
    if mode == 'loop':
        # a closed cycle: the last frame repeats the first when they coincide
        d_fl = dist(joint_vec(posed[0], origin_of(posed[0])), joint_vec(posed[-1], origin_of(posed[-1])))
        steps = [dist(joint_vec(posed[i], origin_of(posed[i])), joint_vec(posed[i + 1], origin_of(posed[i + 1]))) for i in range(n - 1)]
        cyc = n - 1 if d_fl < 0.5 * (sorted(steps)[len(steps) // 2] or 1.0) else n
        best = None
        for k in range(cyc):
            pl = Plan('loop', shift=k, cycle=cyc)
            P0 = pl.pose_at(posed, Pi, off, 0.0)
            c = dist(joint_vec(P0, origin_of(P0)), [v + Vector((0, 0, 0)) for v in sv[0]])
            # the sprites are centred on their own first frame: compare in that frame (stance_vecs are too)
            if best is None or c < best[0]:
                best = (c, pl)
        pl = best[1]
        pl.shift = best[1].shift
        after = stats(sprite_poses(pl, posed, Pi, off, n_samples, smode), sv)
        return pl, off, base, after
    cands = []
    outs = (0.0,) if mode == 'in' else (0.0, 0.1, 0.15, 0.2, 0.25, 0.3, 0.35, 0.4)
    for a in (0.1, 0.15, 0.2, 0.25, 0.3, 0.35, 0.4, 0.45):
        for b in outs:
            pl = Plan(mode, a, b)
            st = stats(sprite_poses(pl, posed, Pi, off, n_samples, smode), sv)
            ref = base['step']
            ok_in = max(st['pop_in'], st['first_step']) <= RATIO * ref
            ok_out = mode == 'in' or max(st['pop_out'], st['last_step']) <= RATIO * ref
            cands.append((0 if (ok_in and ok_out) else 1, a + b, a, b, pl, st))
    cands.sort(key=lambda c: (c[0], c[1] if c[0] == 0 else max(c[5]['first_step'], c[5]['last_step'] if mode != 'in' else 0)))
    if valid is not None:
        # of the candidates that bring the steps inside the target (the shortest ramps first), take the first whose
        # blended frames keep both arms inside rigkit's limits (frames the clip itself holds outside them don't count)
        n_ok = n
        own = sum(1 for P in posed if not valid(P))
        for c in cands[:10]:
            pl = c[4]
            bad = 0
            for f in range(n):
                tau = f / max(n - 1, 1)
                if 0.0 < pl.tau_to_src(tau)[1] < 1.0 and not valid(pl.pose_at(posed, Pi, off, tau)):
                    bad += 1
            c_bad = (c[0], bad, c[1])
            if bad == 0:
                return pl, off, base, c[5]
            if not hasattr(choose_plan, '_best') or c_bad < choose_plan._best[0]:
                pass
        # none clean: the least bad of the target-meeting ones
        best = None
        for c in cands[:10]:
            pl = c[4]
            bad = sum(1 for f in range(n) if 0.0 < pl.tau_to_src(f / max(n - 1, 1))[1] < 1.0
                      and not valid(pl.pose_at(posed, Pi, off, f / max(n - 1, 1))))
            key = (c[0], bad, c[1])
            if best is None or key < best[0]:
                best = (key, c)
        log("RETIME   (no ramp keeps every blended frame inside the limits: %d frame(s) outside)" % best[0][1])
        return best[1][4], off, base, best[1][5]
    best = cands[0]
    return best[4], off, base, best[5]


def fmt(st, ref=None):
    s = ref or st['step'] or 1e-9
    return "step_ref %.3f | pop_in %.2fx pop_out %.2fx first_step %.2fx last_step %.2fx max_step %.2fx" % (
        s, st['pop_in'] / s, st['pop_out'] / s, st['first_step'] / s, st['last_step'] / s, st['max_step'] / s)
