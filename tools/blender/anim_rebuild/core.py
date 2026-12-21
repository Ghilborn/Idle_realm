"""Shared machinery for the rebuilt bow / mine / pole chop clips (animation-work, 2026-12-19).

Everything poses through rigkit (tools/blender/meshy_anim/rigkit.py): world rotations on the rest pose, two-bone IK with a pole,
never bone-local axes. The quality gates are rigkit's Rig.audit (joint limits, hinges, feet, balance, hands in the body) and
strict_audit (arm / hand / weapon vertices inside the trunk, head or legs on the real posed mesh).

The two-hand shaft solver (pickaxe, bardiche): per frame the weapon's origin O, both palms' roll about the shaft and both elbow
poles are searched (scipy Powell) so that both hands sit on the shaft at their grip points, the wrists and forearms stay in
comfortable ranges, elbows hang down and out, and arms and weapon stay clear of the body (bodyproxy signed distances); a prior
keeps the designed path and a smoothness term the previous frame's solution.
"""
import bpy, sys, os, math, json, time
HERE = os.path.dirname(os.path.abspath(__file__))
MA = os.path.join(HERE, '..', 'meshy_anim')
sys.path[:0] = [HERE, MA]
import numpy as np
from mathutils import Vector, Matrix
import rigkit as rk
from rigkit import D, nrm
import voxmesh

REPO = os.path.abspath(os.path.join(HERE, '..', '..', '..'))
BODIES = {'female': os.path.join(REPO, 'art_src', 'characters', 'female', 'working', 'Rigged_Female_longarm.glb'),
          'male': os.path.join(REPO, 'reference_art', 'characters', 'Meshy', 'Outputs', 'Male Hero', 'Rigged Male with Animations.glb')}
FPS = 24


def args():
    a = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
    pos = [x for x in a if not x.startswith('--')]
    opt = {x[2:].split('=', 1)[0]: (x.split('=', 1)[1] if '=' in x else '1') for x in a if x.startswith('--')}
    return pos, opt


class Setup:
    def __init__(self, sex, proxy=True):
        self.sex = sex
        self.rig = rk.Rig(BODIES[sex])
        p = self.rig.check()
        if p:
            raise SystemExit('rig check failed: %s' % p)
        for a in list(bpy.data.actions):           # keep the scene light: the shipped clips are read back by name if needed
            a.use_fake_user = False
        self.proxy = None
        if proxy:
            import bodyproxy
            t0 = time.time()
            self.proxy = bodyproxy.BodyProxy(self.rig)
            print('PROXY %.1f s' % (time.time() - t0), flush=True)
        r = self.rig
        self.S = r.height / 1.90                    # designs are in metres for a 1.90 m body
        self.arm_len = {s: sum(r.L[s]) for s in rk.SIDES}
        print('SETUP %s height %.3f arm %.3f/%.3f shoulders z %.3f' % (sex, r.height, self.arm_len['Right'], self.arm_len['Left'], r.RH['RightArm'].z))

    # ------------------------------------------------------------------ poses
    def copy(self, P):
        Q = self.rig.pose()
        Q.Q = dict(P.Q); Q.hip = P.hip.copy(); Q.reach = dict(P.reach); Q.grip = dict(P.grip)
        Q._bp_frames = getattr(P, '_bp_frames', None) or {}
        P._bp_frames = Q._bp_frames
        return Q

    def body(self, P, kk, feet):
        """kk: lean, yaw, side (bend), hx, hy, dip, hp (head pitch), hyaw (head yaw), rcr/rcf, lcr/lcf (clavicle raise / forward)"""
        P.torso(lean=kk.get('lean', 0), yaw=kk.get('yaw', 0), side_bend=kk.get('side', 0),
                hip_shift=(kk.get('hx', 0), kk.get('hy', 0), -kk.get('dip', 0)), head_pitch=kk.get('hp', 0), head_yaw=kk.get('hyaw', 0))
        P.clavicle('Right', raise_=kk.get('rcr', 0), forward=kk.get('rcf', 0))
        P.clavicle('Left', raise_=kk.get('lcr', 0), forward=kk.get('lcf', 0))
        for s in rk.SIDES:
            P.leg(s, feet[s][0], feet[s][1])

    # ------------------------------------------------------------------ weapon frames
    @staticmethod
    def item_matrix(O, H, F):
        """item world matrix: origin O, local +Z along the handle H (toward the head), local +X the working direction F"""
        H = nrm(H); F = nrm(Vector(F) - H * Vector(F).dot(H)); Y = H.cross(F)
        M = Matrix((F, Y, H)).transposed().to_4x4(); M.translation = Vector(O)
        return M

    # ------------------------------------------------------------------ two hands on one shaft
    def shaft_pose(self, P0, O, H, F, grips, x, angle=60.0):
        """P0 body pose; grips {side: s along the shaft from O (m)}; x = [rollR, rollL, poleR, poleL] (deg).
        Returns the posed copy."""
        P = self.copy(P0)
        H = nrm(H)
        a = nrm(Vector(F) - H * Vector(F).dot(H)); b = H.cross(a)
        for i, s in enumerate(('Right', 'Left')):
            G = Vector(O) + H * grips[s]
            ph = D(x[i])
            N = math.cos(ph) * a + math.sin(ph) * b                # palm normal (perpendicular to the shaft)
            Hh, Fh, n, d, t = rk.grip_frame(s, H, N, angle)
            W = rk.wrist_from_grip(G, d, n)
            S = P.pos(s + 'Arm')
            ax = nrm(W - S)
            out = Vector((-1 if s == 'Right' else 1, 0.25, -1.6))   # the elbow hangs down and out
            pole0 = nrm(out - ax * out.dot(ax))
            pole = Matrix.Rotation(D(x[2 + i]), 3, ax) @ pole0
            P.arm(s, W, pole)
            P.hand(s, d, t)
            P.fist(s, 70, 60)
        return P

    def shaft_cost(self, P, O, H, grips, item_pts, prior=None, w=None, strike=False):
        """cost of a posed shaft frame (lower = better) and its parts (for the log)"""
        w = w or {}
        m = P.measure()
        c, parts = 0.0, {}

        def add(k, v):
            nonlocal c
            c += v; parts[k] = parts.get(k, 0.0) + v
        for s in rk.SIDES:
            L = self.arm_len[s]
            dist = (P.pos(s + 'Hand') - P.pos(s + 'Arm')).length
            add('reach', 400 * max(0.0, dist - 0.97 * L) ** 2 * 100 + 50 * max(0.0, 0.40 * L - dist) ** 2)
            dv, fx = m['wrist_dev_' + s], m['wrist_flex_' + s]
            add('wrist', 0.004 * (max(0, dv - 15) ** 2 + max(0, -20 - dv) ** 2) + 0.003 * (max(0, fx - 35) ** 2 + max(0, -35 - fx) ** 2)
                + 0.0004 * (dv ** 2 + fx ** 2))
            ft, at = m['forearm_twist_' + s], m['arm_twist_' + s]
            add('twist', 0.003 * max(0, abs(ft) - 60) ** 2 + 0.003 * max(0, abs(at) - 70) ** 2 + 0.0001 * ft ** 2)
            eb = m['elbow_bend_' + s]
            add('elbow', 0.004 * max(0, 25 - eb) ** 2 + 0.004 * max(0, eb - 130) ** 2)
            ed = m['elbow_down_' + s]
            if ed < 98:
                add('elbow_down', 0.02 * max(0.0, 5.0 - ed) ** 2)
            if strike:
                add('strike', 0.01 * max(0.0, abs(m['forearm_pitch_' + s]) - 26) ** 2)
            if self.proxy is not None:
                cl = self.proxy.arm_clear(P, s)
                add('clear', 30000 * max(0.0, getattr(self, 'arm_margin', 0.015) - cl) ** 2)
                # the hand must not crowd the face / chest either
                hc = self.proxy.sd(P, P.pos(s + 'Hand')) - getattr(self, 'hand_margin', 0.045)
                add('clear', 30000 * max(0.0, 0.01 - hc) ** 2)
        # the two forearms must not cross through each other
        e = {s: (P.pos(s + 'ForeArm'), P.pos(s + 'Hand')) for s in rk.SIDES}
        dmin = seg_seg(e['Right'][0], e['Right'][1], e['Left'][0], e['Left'][1])
        add('forearms', 20000 * max(0.0, 0.07 - dmin) ** 2)
        if self.proxy is not None and item_pts:
            for p in item_pts:
                sd = self.proxy.sd(P, p)
                add('item', 60000 * max(0.0, getattr(self, 'item_margin', 0.035) - sd) ** 2)
        return c, parts, m


def seg_seg(p1, q1, p2, q2):
    """closest distance between segments p1q1 and p2q2"""
    d1, d2, r = q1 - p1, q2 - p2, p1 - p2
    a, e, f = d1.dot(d1), d2.dot(d2), d2.dot(r)
    c, b = d1.dot(r), d1.dot(d2)
    den = a * e - b * b
    s = max(0.0, min(1.0, (b * f - c * e) / den)) if den > 1e-12 else 0.0
    t = (b * s + f) / e if e > 1e-12 else 0.0
    if t < 0:
        t, s = 0.0, max(0.0, min(1.0, -c / a))
    elif t > 1:
        t, s = 1.0, max(0.0, min(1.0, (b - c) / a))
    return ((p1 + d1 * s) - (p2 + d2 * t)).length


FAST = os.environ.get('ANIM_FAST') == '1'   # iteration mode: a looser solve and no strict mesh check (final runs use neither)
POWELL = dict(maxiter=1500, xtol=1e-2, ftol=1e-5) if FAST or os.environ.get('ANIM_LOOSE') == '1' else dict(maxiter=4000, xtol=1e-3, ftol=1e-7)


def solve_shaft_frames(st, frames, item_len_pts, grips, x0=(0, 180, 0, 0), angle=60.0, log=print, strike=(), order=None, cyclic=False):
    """frames: list of dicts with P (body pose), O (designed origin), H, F, wO (prior weight on O), 'free' (O search radius)
    Sequential: each frame starts from an already solved neighbour's solution. order: the frames in solving order (start at a
    slow, held frame so the fresh start's seam falls where nothing moves); cyclic: frame 0 and n-1 are neighbours.
    Returns list of (P, O, x) in frame order."""
    from scipy.optimize import minimize
    n = len(frames)
    out, state = {}, {}
    for f in (order if order is not None else range(n)):
        fr = frames[f]
        nb = [(f - 1) % n, (f + 1) % n] if cyclic else [f - 1, f + 1]
        prev = next((state[k] for k in nb if k in state), None)
        P0, H, F = fr['P'], nrm(fr['H']), fr['F']
        Od = Vector(fr['O'])
        wO = fr.get('wO', 400.0)
        guess = np.array(list(prev[1]) if prev else list(x0), float)
        dO = np.zeros(3) if prev is None else np.array(prev[2])
        z0 = np.r_[dO, guess[:4], (prev[3] if prev else [0.0, 0.0])]

        a1 = nrm(F - H * F.dot(H)); a2 = H.cross(a1)
        Hfree = fr.get('Hfree', 0.0)

        def unpack(z):
            return Od + Vector(z[:3]), z[3:7]

        def turn(z):
            if not Hfree:
                return H, F
            R = Matrix.Rotation(D(z[7]), 3, a1) @ Matrix.Rotation(D(z[8]), 3, a2)
            return R @ H, R @ F

        def pts(O, H_, F_):
            return [O + H_ * t for t in item_len_pts] + [O + H_ * t + F_ * 0.12 for t in item_len_pts[-2:]]

        def cost(z):
            O, x = unpack(z)
            H_, F_ = turn(z)
            P = st.shaft_pose(P0, O, H_, F_, grips(f) if callable(grips) else grips, x, angle)
            c, parts, m = st.shaft_cost(P, O, H_, None, pts(O, H_, F_), strike=(f in strike))
            if Hfree:
                c += Hfree * (z[7] ** 2 + z[8] ** 2)
            c += wO * float(np.dot(z[:3], z[:3]))
            if prev is not None:
                c += 0.0006 * float(np.sum((np.array(x) - np.array(prev[1])) ** 2)) + 30 * float(np.sum((z[:3] - np.array(prev[2])) ** 2))
                if Hfree:
                    c += 0.002 * float((z[7] - prev[3][0]) ** 2 + (z[8] - prev[3][1]) ** 2)
            c += 0.00005 * float(np.sum(np.array(x)[2:] ** 2))
            return c
        best = None
        starts = [z0] if prev is not None else [np.r_[np.zeros(3), [r, l, 0, 0, 0, 0]] for r in (-90, 0, 90, 180) for l in (-90, 0, 90, 180)]
        if prev is None:
            starts = sorted(starts, key=cost)[:3]
        for s0 in starts:
            res = minimize(cost, s0, method='Powell', options=POWELL)
            if best is None or res.fun < best.fun:
                best = res
        if prev is not None and best.fun > 8.0:     # stuck: try fresh starts at the designed place (rolls around the last ones)
            for dr in (-60, 0, 60):
                for dl in (-60, 0, 60):
                    s0 = np.r_[np.zeros(3), [prev[1][0] + dr, prev[1][1] + dl, 0, 0], [0.0, 0.0]]
                    res = minimize(cost, s0, method='Powell', options=POWELL)
                    if res.fun < best.fun:
                        best = res
        O, x = unpack(best.x)
        H_, F_ = turn(best.x)
        fr['H'], fr['F'] = H_, F_                 # the solved weapon direction (callers key the item from fr)
        P = st.shaft_pose(P0, O, H_, F_, grips(f) if callable(grips) else grips, x, angle)
        c, parts, m = st.shaft_cost(P, O, H_, None, pts(O, H_, F_), strike=(f in strike))
        prev = (O, list(x), list(best.x[:3]), [float(best.x[7]), float(best.x[8])])
        log('SOLVE f%02d cost %.4f dO %s x %s | %s' % (f, best.fun, tuple(round(v, 3) for v in best.x[:3]), [round(v) for v in x],
                                                      ' '.join('%s %.4f' % (k, v) for k, v in parts.items() if v > 1e-4)))
        state[f] = prev
        out[f] = (P, O, list(x))
    return [out[i] for i in range(n)]


# ---------------------------------------------------------------- outputs
def save_clip(st, name, out_dir, n, props, extra=None, planted=None, standing=True, solids=(), strike=(), strict_item=None):
    """audit the keyed action, then save it (.blend with the action) and the props' per-frame matrices (.json)"""
    rig = st.rig
    os.makedirs(out_dir, exist_ok=True)
    bad = rig.audit(planted=planted, standing=standing, solids=solids, strike=strike)
    kinds = {}
    for b in rig.last_violations:
        kinds.setdefault((b['check'], b['side']), []).append((b['f'], round(float(b['value']), 3)))
    summ = {'audit': len(bad), 'audit_kinds': {'%s %s' % k: [len(v), max(v, key=lambda x: abs(x[1]))] for k, v in kinds.items()}}
    import strict_audit as SA
    sbad, sst = ([], {}) if FAST else SA.check(rig, strict_item, range(n), '%s %s' % (st.sex, name))
    worst = {}
    for f_, d_ in sst.items():
        for part, (cnt, deep) in d_.items():
            if cnt:
                worst[part] = max(worst.get(part, 0.0), deep)
    summ['strict'] = len(sbad)
    summ['strict_cm'] = {k: round(v * 100, 1) for k, v in worst.items()}
    summ['strict_over_noise'] = sum(1 for f_ in sst for p, (cnt, deep) in sst[f_].items() if cnt and deep > 0.013)
    try:
        diagnose(rig, strict_item, sorted(f_ for f_ in sst if any(c and d > 0.013 for c, d in sst[f_].values())))
    except Exception as e:  # diagnostics only
        print('DIAG failed', e)
    print('CLIPSUMMARY %s %s %s' % (st.sex, name, json.dumps(summ)), flush=True)
    act = rig.arm.animation_data.action
    act.use_fake_user = True
    path = os.path.join(out_dir, '%s_%s.blend' % (st.sex, name))
    bpy.data.libraries.write(path, {act}, fake_user=True)
    data = {'name': name, 'sex': st.sex, 'fps': FPS, 'frames': n, 'props': {}, 'summary': summ}
    for pname, mats in props.items():
        data['props'][pname] = [[list(r) for r in M] for M in mats]
    if extra:
        data.update(extra)
    json.dump(data, open(os.path.join(out_dir, '%s_%s.json' % (st.sex, name)), 'w'))
    return summ


def bow_clear(st, P, Mb, push, thr=0.05):
    """slide the bow (translation only) along push until both limbs keep thr off the body; returns the new matrix"""
    R3 = Mb.to_3x3(); B = Mb.translation.copy()
    pts = [Vector((BOW_TIP[0], 0, -BOW_TIP[2])), Vector((0.12, 0, -0.33)), Vector((0.12, 0, 0.33)), Vector(BOW_TIP)]
    for _ in range(20):
        if min(st.proxy.sd(P, B + R3 @ p) for p in pts) > thr * st.S:
            break
        B = B + push * 0.012 * st.S
    M = Mb.copy(); M.translation = B
    return M


def diagnose(rig, item, frames):
    """for each clipping frame: which body region is entered, by which hand / which part of the item (item-local z, x)"""
    import strict_audit as SA
    from mathutils.kdtree import KDTree
    cls = SA._classes(rig); polys = SA._core_polys(rig, cls)
    vg = {g.index: g.name.split(':')[-1] for g in rig.body.vertex_groups}
    dom = []
    for v in rig.body.data.vertices:
        dom.append(vg[max(v.groups, key=lambda g: g.weight).group] if v.groups else '-')
    core_idx = [i for i, c in enumerate(cls) if c == 'core']
    ipts = SA._item_points(item) if item is not None else []
    for f in frames:
        r = SA.measure(rig, item, f, cls, polys, None, None, None)
        dg = bpy.context.evaluated_depsgraph_get()
        em = rig.body.evaluated_get(dg).to_mesh()
        kd = KDTree(len(core_idx))
        for j, i in enumerate(core_idx):
            kd.insert(em.vertices[i].co, j)
        kd.balance()
        bodyco = [em.vertices[i].co.copy() for i in range(len(em.vertices))]
        rig.body.evaluated_get(dg).to_mesh_clear()
        M = item.matrix_world if item is not None else None
        for part, (n, deep, hits) in r.items():
            if not n or deep <= 0.013:
                continue
            region, who = {}, {}
            for i, d in hits:
                q = (M @ ipts[i]) if part == 'weapon' else bodyco[i]
                _, j, _ = kd.find(q)
                reg = dom[core_idx[j]]
                region[reg] = region.get(reg, 0) + 1
                if part == 'weapon':
                    z = round(ipts[i].z, 1)
                    who[z] = who.get(z, 0) + 1
                else:
                    who[dom[i]] = who.get(dom[i], 0) + 1
            top = lambda dd: ', '.join('%s:%d' % kv for kv in sorted(dd.items(), key=lambda kv: -kv[1])[:4])
            print('DIAG f%02d %s %.1f cm  into [%s]  by [%s]' % (f, part, deep * 100, top(region), top(who)), flush=True)


def views(kind):
    if kind == 'bow':
        return {'front': (Vector((0, -1, 0.1)), 2.4, Vector((0, -0.2, 1.05))), 'side': (Vector((-1, 0, 0.1)), 2.4, Vector((0, -0.2, 1.05))),
                'left': (Vector((1, 0.15, 0.1)), 2.4, Vector((0, -0.2, 1.05))), 'top': (Vector((0.2, 0.3, 1)), 2.4, Vector((0, -0.2, 1.0)))}
    return {'front': (Vector((-0.35, -1, 0.15)), 2.8, Vector((0, -0.3, 1.0))), 'side': (Vector((-1, 0, 0.1)), 2.8, Vector((0, -0.3, 1.0))),
            'left': (Vector((1, 0.15, 0.1)), 2.8, Vector((0, -0.3, 1.0)))}


def render_sheet(st, out_png, frames, vws, cols=None, res=(360, 420)):
    """render frames from each view and tile them (rows = views)"""
    from PIL import Image, ImageDraw
    tmp = out_png + '_tmp'
    os.makedirs(tmp, exist_ok=True)
    rig = st.rig
    cam_ = rig.camera
    for vn, (dv, scl, tgt) in vws.items():
        rig.camera(dv, scl, tgt, res=res)
        for f in frames:
            rig.sc.frame_set(f)
            rig.sc.render.filepath = os.path.join(tmp, '%s_%03d.png' % (vn, f))
            bpy.ops.render.render(write_still=True)
    W, H = res
    sheet = Image.new('RGB', (W * len(frames), H * len(vws)), (40, 40, 40))
    dr = ImageDraw.Draw(sheet)
    for r, vn in enumerate(vws):
        for c, f in enumerate(frames):
            im = Image.open(os.path.join(tmp, '%s_%03d.png' % (vn, f)))
            sheet.paste(im, (c * W, r * H))
            dr.text((c * W + 6, r * H + 4), '%s f%d' % (vn, f), fill=(255, 255, 0))
    sheet.save(out_png)
    print('SHEET', out_png, flush=True)


# ---------------------------------------------------------------- key tracks with impacts
class Track:
    """Piecewise cubic Hermite through keyed values with monotone (no overshoot) tangents (Fritsch-Carlson, per component).
    keys: {frame: {name: value}}; flags {frame: 'hold' | 'impact'}: hold = zero tangent (ease in and out); impact = arrive at
    full speed (the incoming segment's slope) and stop dead (zero outgoing tangent): a blow that lands.
    cyclic: frame n == frame 0 (a loop)."""

    def __init__(self, keys, n, flags=None, cyclic=False):
        self.K, self.n, self.flags, self.cyclic = keys, n, flags or {}, cyclic
        fr = sorted(keys)
        if cyclic and fr[0] == 0:
            self.K = dict(keys); self.K[n] = keys[0]
            if 0 in self.flags:
                self.flags = dict(self.flags); self.flags[n] = self.flags[0]
            fr = fr + [n]
        self.fr = fr

    def _vals(self, name):
        return [np.array(self.K[f][name], float).reshape(-1) for f in self.fr]

    def get(self, f, name):
        fr = self.fr
        if self.cyclic:
            f = f % self.n
        f = max(fr[0], min(fr[-1], f))
        V = self._vals(name)
        k = max(i for i in range(len(fr)) if fr[i] <= f)
        if k == len(fr) - 1:
            return self._out(V[k], name)
        sec = [(V[i + 1] - V[i]) / (fr[i + 1] - fr[i]) for i in range(len(fr) - 1)]

        def tan(i, side):            # side 'in' (arriving) / 'out' (leaving)
            fl = self.flags.get(fr[i])
            if fl == 'hold':
                return V[i] * 0
            if fl == 'impact':
                return (sec[i - 1] if i > 0 else V[i] * 0) if side == 'in' else V[i] * 0
            if i == 0 or i == len(fr) - 1:
                if self.cyclic:
                    a, b = sec[-1], sec[0]
                else:
                    return V[i] * 0
            else:
                a, b = sec[i - 1], sec[i]
            m = np.where(a * b <= 0, 0.0, 2 * a * b / np.where(np.abs(a + b) < 1e-12, 1e-12, a + b))
            return m
        h = fr[k + 1] - fr[k]
        s = (f - fr[k]) / h
        m0, m1 = tan(k, 'out'), tan(k + 1, 'in')
        h00, h10, h01, h11 = 2 * s**3 - 3 * s**2 + 1, s**3 - 2 * s**2 + s, -2 * s**3 + 3 * s**2, s**3 - s**2
        v = V[k] * h00 + m0 * h * h10 + V[k + 1] * h01 + m1 * h * h11
        return self._out(v, name)

    def _out(self, v, name):
        x = self.K[self.fr[0]][name]
        if isinstance(x, (tuple, list, Vector)):
            return Vector(v.tolist())
        return float(v[0])

    def all(self, f):
        return {k: self.get(f, k) for k in self.K[self.fr[0]]}


# ---------------------------------------------------------------- bow parts
BOW_TIP = (0.250, 0.0, 0.585)          # string ends on the voxel bow (local, mirrored in z for the lower tip)
BOW_NOCK = (0.250, 0.0, 0.035)         # nocking point on the braced string (a little above the grip)


def bow_no_string():
    return voxmesh.build('bow', 'bow', keep=lambda i: ~((i[:, 0] >= 34) & (i[:, 0] <= 38) & (np.abs(i[:, 1]) <= 1) & (np.abs(i[:, 2]) <= 84)))


def rod(name, radius, rgba):
    """unit-length rod along local +Z from the origin (scale z = length)"""
    bpy.ops.mesh.primitive_cylinder_add(vertices=6, radius=radius, depth=1.0, location=(0, 0, 0.5))
    o = bpy.context.object; o.name = name
    bpy.ops.object.transform_apply(location=True)
    rk.material(o, rgba); o.rotation_mode = 'QUATERNION'
    return o


def make_arrow(length):
    """arrow along local +Z: nock at the origin, point at z = length"""
    shaft = rod('arrow_shaft', 0.0045, (0.55, 0.42, 0.25, 1))
    shaft.scale = (1, 1, length); bpy.ops.object.select_all(action='DESELECT'); shaft.select_set(True)
    bpy.context.view_layer.objects.active = shaft; bpy.ops.object.transform_apply(scale=True)
    bpy.ops.mesh.primitive_cone_add(vertices=6, radius1=0.011, radius2=0.0, depth=0.05, location=(0, 0, length + 0.02))
    head = bpy.context.object; rk.material(head, (0.55, 0.55, 0.6, 1))
    fl = []
    for k in range(3):
        a = k * 2 * math.pi / 3
        fl.append(rk.box('fl%d' % k, (0.0008, 0.012, 0.05), (0.012 * math.sin(a), 0.012 * math.cos(a), 0.07), (0.85, 0.2, 0.15, 1)))
        fl[-1].rotation_euler = (0, 0, -a)
    o = rk.join([shaft, head] + fl, 'arrow')
    return o


def seg_matrix(a, b):
    """matrix that maps a unit rod (origin -> +Z) onto the segment a -> b"""
    a, b = Vector(a), Vector(b)
    d = b - a
    q = Vector((0, 0, 1)).rotation_difference(d.normalized())
    M = Matrix.LocRotScale(a, q, Vector((1, 1, max(d.length, 1e-4))))
    return M


def rotate_pose(P, yaw_deg, names=None):
    """turn the posed trunk (every bone whose Q is set) about the vertical through the hips by yaw (+: to her left)"""
    R = rk.Rz(D(yaw_deg))
    for n in list(P.Q):
        P.Q[n] = R @ P.Q[n]


def fit_arm(st, P, side, G, H, N0, angle, roll=40, dev=(-18, 14), flex=(-30, 30), w_dev=1.0, pref=None):
    """one hand on a handle: search the palm roll about H (+-roll deg) and the wrist deviation / flexion so the elbow lands at
    the upper-arm length from the shoulder (exact fit, straight-ish wrist); then pose the arm and hand. Returns the fit error."""
    best = None
    H = nrm(H)
    for r in range(-roll, roll + 1, 10):
        N = Matrix.Rotation(D(r), 3, H) @ Vector(N0)
        Hh, Fh, n, d, t = rk.grip_frame(side, H, N, angle)
        W = rk.wrist_from_grip(G, d, n)
        for dv in range(dev[0], dev[1] + 1, 4):
            for fx in range(flex[0], flex[1] + 1, 6):
                fd = rk.forearm_line(d, t, dv, fx, n)
                e = abs(P.elbow_error(side, W, fd))
                E = W - st.rig.L[side][1] * fd
                cl = st.proxy.sd(P, E) if st.proxy else 1.0
                c = e + 0.0006 * w_dev * (dv * dv + fx * fx) / 10 + 0.0004 * abs(r) / 10 + 2.0 * max(0.0, 0.06 - cl)
                if pref is not None:          # the elbow points this way off the shoulder-wrist line (down and out)
                    S_ = P.pos(side + 'Arm'); a_ = nrm(W - S_); off = (E - S_) - a_ * (E - S_).dot(a_)
                    if off.length > 1e-4:
                        c += 0.03 * (1.0 - nrm(off).dot(nrm(pref)))
                if best is None or c < best[0]:
                    best = (c, W, fd, d, t, e)
    c, W, fd, d, t, e = best
    P.arm_by_forearm(side, W, fd)
    P.hand(side, d, t)
    return e


def arm_clear_pole(st, P, side, W, pole0, d=None, t=None, span=100, step=10, margin=0.012, up_cost=0.0):
    """two-bone IK to wrist W with the elbow pole turned about the shoulder-wrist line (within +-span deg of pole0) to the
    first direction that keeps the arm's skin out of the body (bodyproxy), the least turn winning; then the hand (d, t)"""
    S = P.pos(side + 'Arm')
    ax = nrm(Vector(W) - S)
    best = None
    for k in range(0, span + 1, step):
        for sg in ((1,) if k == 0 else (1, -1)):
            pole = Matrix.Rotation(D(sg * k), 3, ax) @ Vector(pole0)
            P.arm(side, W, pole)
            cl = st.proxy.arm_clear(P, side) if st.proxy else 1.0
            c = 50.0 * max(0.0, margin - cl) + 0.0004 * k + up_cost * max(0.0, nrm(pole).z)     # up_cost: rather out than up
            if best is None or c < best[0]:
                best = (c, pole)
        if best[0] < 0.0004 * k + up_cost + 1e-9 and k > 0:
            break
    P.arm(side, W, best[1])
    if d is not None:
        P.hand(side, d, t)
    return best[0]
