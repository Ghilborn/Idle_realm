"""rigkit: pose, animate and check a Meshy (mixamorig) rigged .glb in Blender, without ever touching
bone-local axes.  Used by the create_body_animation skill; example: blacksmith_hammering.py.

Why it is built this way (each point was a real failure before):
- Blender's glTF import points bone axes anywhere (median 87 deg off the limb, feet ~155 deg), so
  "rotate the bone's Y axis toward X" twists limbs and tips the feet onto the toes. Here every bone gets a
  WORLD rotation delta Q applied to its rest pose; the limb direction is taken from the joint positions.
- pose_bone.matrix read back mid-script can be stale, so nothing reads Blender's pose while building:
  our own forward kinematics (Pose.pos / Pose.q) is the truth while building; Rig.check() proves it matches Blender.
  Basis written to Blender: B = Rrest^T (Qparent^T Q) Rrest; root location = Rrest^T (hip - rest head).
- Arms and legs use a two-bone IK with a pole (where the elbow/knee points) and a hinge frame, so the elbow
  and knee bend on their real hinge; the hand's twist is shared half with the forearm (no twist bones).
- Feet are set flat (absolute yaw only) and planted at fixed ankle targets.
- Rig.audit() is the quality gate: every frame it rebuilds the pose from BLENDER'S OWN evaluated bones and
  mesh (so it holds however the spec posed them) and fails on: joint limits (head, trunk, elbows, knees, wrists,
  arm and thigh roll), joints bent backward or sideways off their hinge, standing feet on the toes or heels,
  feet sinking or sliding, hands/elbows inside the head or trunk, body through props, loss of balance, and
  bones stretched off their joints.

Model axes after import: character faces -Y, its right hand is -X, Z up, floor z = 0.
Run inside Blender:  blender -b --python <spec.py> -- <out dir> [stills|gif]
"""
import bpy, math, os
from mathutils.bvhtree import BVHTree
from mathutils import Vector, Matrix, Quaternion

D = math.radians
I3 = Matrix.Identity(3)
SIDES = ('Left', 'Right')
REQUIRED_BONES = ['Hips', 'Spine', 'Spine1', 'Spine2', 'Neck', 'Head'] + [s + b for s in ('Left', 'Right') for b in (
    'Shoulder', 'Arm', 'ForeArm', 'Hand', 'UpLeg', 'Leg', 'Foot', 'ToeBase')]
# finger bones are optional: the Meshy male (2026-12-12) has only Hand + HandMiddle4 (a fingertip end). Without them
# the hand line runs along the Hand bone and fist() only records how closed the hand is (Pose.grip): the caller
# closes the mesh with a shape key.

# Anatomical limits used by audit() (degrees).  Wrist: radial (toward the thumb) +, ulnar (toward the
# little finger) -; flex: palm side +.  Elbow/knee bend: 0 = straight.
LIMITS = {
    # arms
    'reach': (-9.0, 0.0),            # metres short of full reach; > 0 means the IK target was out of reach
    'elbow_bend': (0.0, 145.0),
    'elbow_plane': (-12.0, 12.0),    # forearm off the elbow's hinge plane (a ball-joint "broken" elbow)
    'arm_twist': (-95.0, 95.0),      # upper arm roll vs the collarbone (from the T-pose); past it = candy wrapper
    'forearm_twist': (-90.0, 90.0),
    'wrist_dev': (-30.0, 25.0),      # radial (toward the thumb) +, ulnar -
    'wrist_flex': (-45.0, 50.0),     # palm side +
    'elbow_down': (2.0, 99.0),       # cm the elbow sits BELOW the shoulder-wrist line (perpendicular to it) while the
                                     # hand is below the shoulder and out from under it (owner 2026-12-16, mining: the
                                     # upper arm hangs, the elbow is the arm's lowest point). A straight arm (bend under
                                     # STRAIGHT_BEND) may sit at most 1 cm above the line instead.
    # strike / hold frames only (audit(strike=frames)): the owner's L shape of a two-handed tool swing
    'strike_elbow': (4.0, 99.0),     # elbow at least 4 cm below the shoulder-wrist line
    'forearm_pitch': (-30.0, 30.0),  # forearm (elbow -> wrist) within 30 deg of horizontal
    # legs and feet
    'knee_bend': (0.0, 130.0),
    'knee_plane': (-12.0, 12.0),
    'leg_twist': (-50.0, 50.0),      # thigh roll vs the pelvis; knee pointing backward shows here
    'foot_tilt': (0.0, 5.0),         # standing feet only: tilt of the foot bone from flat
    # trunk and head
    'torso_lean': (-20.0, 75.0),     # hips->neck vs upright, in the pelvis' own facing; forward +
    'torso_side': (-25.0, 25.0),
    'torso_twist': (-45.0, 45.0),    # chest yaw vs pelvis yaw
    'head_pitch': (-40.0, 55.0),     # head vs chest: nod forward +, thrown back -
    'head_roll': (-30.0, 30.0),      # ear toward the shoulder
    'head_yaw': (-70.0, 70.0),
}
STRAIGHT_BEND = 12.0      # deg: an elbow bent less than this counts as a straight arm for 'elbow_down'
VERTICAL_LINE = 30.0      # deg: a shoulder-wrist line closer than this to vertical (hand hanging under the shoulder) has
                          # no above/below; 'elbow_down' is not judged there
STRIKE_CHECKS = ('strike_elbow', 'forearm_pitch')
CHECK_ORDER = ['reach', 'elbow_bend', 'elbow_plane', 'elbow_down', 'strike_elbow', 'forearm_pitch', 'arm_twist', 'forearm_twist', 'wrist_dev', 'wrist_flex',
               'knee_bend', 'knee_plane', 'leg_twist', 'foot_tilt', 'torso_lean', 'torso_side', 'torso_twist',
               'head_pitch', 'head_roll', 'head_yaw']
SIDED = {'reach', 'elbow_bend', 'elbow_plane', 'elbow_down', 'strike_elbow', 'forearm_pitch', 'arm_twist', 'forearm_twist', 'wrist_dev', 'wrist_flex',
         'knee_bend', 'knee_plane', 'leg_twist', 'foot_tilt'}
# what to change when a check fails (printed with the violation)
HINTS = {
    'reach': "target further than the arm is long: move the target or the prop closer, lean, or step in",
    'elbow_bend': "elbow folded past its limit: move the wrist target away from the shoulder",
    'elbow_plane': "forearm bent sideways off the elbow hinge: pose arms only with Pose.arm/arm_by_forearm, never set Q['*ForeArm'] by hand",
    'elbow_down': "elbow on or above the shoulder-wrist line with the hand below the shoulder (the arm bows up, or the forearm folds back down over the upper arm): let the upper arm hang, elbow the arm's lowest point, forearm forward to the hand (solve with rigkit.elbow_drop in the cost)",
    'strike_elbow': "strike/hold frame without the L shape: upper arm hanging down, elbow at least 4 cm below the shoulder-wrist line; bring the hands in to elbow height, lean the shoulders over them",
    'forearm_pitch': "strike/hold frame with the forearm steeper than 30 deg: forearms about level from the elbow to the hands on the shaft; set the tool angle with the wrists (ulnar at impact), not the forearms",
    'arm_twist': "upper arm rolled too far (elbow pointing the wrong way): change the IK pole so the elbow points down/out/back",
    'forearm_twist': "hand turned too far on the forearm: change the thumb direction t given to Pose.hand",
    'wrist_dev': "wrist bent sideways too far: change dev / the prop angle / the grip point (forearm_line)",
    'wrist_flex': "wrist bent up/down too far: give Pose.hand a hand line d closer to the forearm",
    'knee_bend': "knee folded too far: raise the hips (less dip) or move the ankle target",
    'knee_plane': "shin bent sideways off the knee hinge: pose legs only with Pose.leg",
    'leg_twist': "thigh rolled too far (knee pointing back or inward): fix the foot yaw / knee_out in Pose.leg",
    'foot_tilt': "standing foot not flat (on the toes or heel): use Pose.leg, which keeps the foot flat",
    'torso_lean': "trunk bent too far forward/back: lower lean in Pose.torso",
    'torso_side': "trunk bent sideways too far: lower side_bend",
    'torso_twist': "chest turned too far against the hips: lower yaw (Pose.torso puts 35 % in the hips)",
    'head_pitch': "head bent too far against the chest: lower head_pitch (or lean); never set Q['Head']/Q['Neck'] by hand",
    'head_roll': "head tilted toward a shoulder too far: Pose.torso keeps the head level; don't add roll",
    'head_yaw': "head turned too far: lower head_yaw",
    'heel_up': "standing foot on its toes: the heel must stay on the floor (Pose.leg, ankle target at rest height)",
    'toe_up': "standing foot on its heel: the toes must stay on the floor (Pose.leg)",
    'sink': "foot below the floor: raise the ankle target / hips",
    'drift': "planted foot slides: keep its ankle target fixed in every frame",
    'balance': "centre of mass outside the feet: she would fall; bring the hips over the feet or lean less",
    'inside_body': "hand or elbow inside the head, trunk or a thigh: move the target out in front, or the elbow out to the side; solve with Pose.clearance in the cost",
    'solid': "body passes through a prop: move the prop or the body (place props FROM the pose)",
    'stretch': "a bone left its joint: never key location on any bone but the root",
}


def nrm(v):
    return Vector(v).normalized()


def frame(a, b):
    """orthonormal 3x3 with columns a, (b made perpendicular to a), a x b"""
    a = nrm(a)
    b = Vector(b) - a * Vector(b).dot(a)
    b.normalize()
    return Matrix((a, b, a.cross(b))).transposed()


def map2(a0, b0, a1, b1):
    """rotation taking direction a0 to a1 and b0 (its part perpendicular to a0) to b1"""
    return frame(a1, b1) @ frame(a0, b0).transposed()


def rot(axis, ang):
    return Matrix.Rotation(ang, 3, Vector(axis))


def twist_deg(R, axis):
    """roll (degrees, -180..180) of the 3x3 rotation R about axis (swing-twist split)"""
    q = R.to_quaternion()
    a = 2 * math.degrees(math.atan2(Vector((q.x, q.y, q.z)).dot(nrm(axis)), q.w))
    return (a + 180) % 360 - 180


def facing_deg(R):
    """yaw of the rest-forward (-Y) direction under R, degrees, + = toward her left (+X)"""
    f = R @ Vector((0, -1, 0))
    return math.degrees(math.atan2(f.x, -f.y))


def Rx(a):
    return Matrix.Rotation(a, 3, 'X')   # +a pitches a vertical bone FORWARD (toward -Y)


def Ry(a):
    return Matrix.Rotation(a, 3, 'Y')


def Rz(a):
    return Matrix.Rotation(a, 3, 'Z')   # +a turns the body to its left (right shoulder comes forward)


def swing_dir(angle_deg, x=0.0):
    """a direction in the sagittal plane: angle above forward-horizontal (90 = up, 180 = straight back)"""
    return nrm((x, -math.cos(D(angle_deg)), math.sin(D(angle_deg))))


def elbow_drop(S, E, W):
    """how far (m) the elbow E sits BELOW the shoulder-wrist line S-W, measured perpendicular to the line in the
    vertical plane through it (positive: below). None when the line is within VERTICAL_LINE deg of vertical
    (a hand hanging under the shoulder: no above/below)."""
    a = nrm(Vector(W) - Vector(S))
    if abs(a.z) > math.cos(math.radians(VERTICAL_LINE)):
        return None
    down = nrm(Vector((0, 0, -1)) - a * -a.z)
    off = Vector(E) - Vector(S)
    off -= a * off.dot(a)
    return off.dot(down)


def forearm_pitch(E, W):
    """degrees the forearm (elbow -> wrist) points above the horizontal"""
    return math.degrees(math.asin(max(-1.0, min(1.0, nrm(Vector(W) - Vector(E)).z))))


def elbow_rise(S, E, W):
    """height (m) of the elbow E above the straight line from the shoulder S to the wrist W (negative: below)"""
    a = Vector(W) - Vector(S)
    t = (Vector(E) - Vector(S)).dot(a) / max(a.dot(a), 1e-12)
    return (Vector(E) - (Vector(S) + a * t)).z


def seg_dist(p, line):
    """distance from point p to the polyline through the points of line"""
    best = 1e9
    for a, b in zip(line, line[1:]):
        ab = b - a
        t = max(0.0, min(1.0, (p - a).dot(ab) / max(ab.dot(ab), 1e-12)))
        best = min(best, (p - (a + ab * t)).length)
    return best


# ---------------------------------------------------------------- grips (held props)
GRIP_ANGLE = 65.0          # handle vs the hand's wrist->knuckle line in a power grip
GRIP_D, GRIP_N = 0.075, 0.03  # grip centre from the wrist: along the hand, and toward the palm


def grip_frame(side, H, palm_normal, angle=GRIP_ANGLE):
    """For a handle pointing along H (out of the thumb side of the fist) held with the palm facing
    palm_normal: returns H, F (the prop's working direction, e.g. hammer face), n, d (hand line), t (thumb)."""
    H = nrm(H)
    N = nrm(Vector(palm_normal) - H * Vector(palm_normal).dot(H))
    F = nrm(N.cross(H)) if side == 'Right' else nrm(H.cross(N))
    c, s = math.cos(D(angle)), math.sin(D(angle))
    d = nrm(c * H + s * F)
    t = nrm(s * H - c * F)
    return H, F, N, d, t


def wrist_from_grip(G, d, n):
    return Vector(G) - GRIP_D * d - GRIP_N * n


def forearm_line(d, t, dev_deg, flex_deg=0.0, n=None):
    """forearm direction that gives the hand line d a wrist deviation of dev_deg (radial +) and a wrist
    flexion of flex_deg (palm side +).  Both come back out of Pose.measure() exactly as asked.
    Deviation alone keeps the forearm in the hand's own plane (d, t), which is where a held prop's handle
    lies, so a two-handed grip would force BOTH forearms into the prop's plane; flexion is how the rear
    arm leaves it to reach its shoulder.  n (the palm normal, as returned by grip_frame) is needed for it."""
    a = D(dev_deg)
    L = math.cos(a) * Vector(d) - math.sin(a) * Vector(t)
    if not flex_deg:
        return nrm(L)
    if n is None:
        raise ValueError("forearm_line: flex_deg needs the palm normal n (from grip_frame)")
    b = D(flex_deg)
    return nrm(math.cos(b) * L - math.sin(b) * Vector(n))


# ---------------------------------------------------------------- key tracks
class Keys:
    """Cyclic (or one-shot) cubic Hermite through keyed values. keys: {frame: {name: value}}.
    Values may be floats or tuples. Frames in `holds` get a zero tangent (holds, impacts: no overshoot)."""

    def __init__(self, keys, n_frames, holds=(), cyclic=True):
        self.K, self.N, self.holds, self.cyclic = keys, n_frames, set(holds), cyclic
        self.frames = sorted(keys)

    def get(self, f, name):
        K, M, N = self.K, len(self.frames), self.N
        fr = self.frames
        vec = isinstance(K[fr[0]][name], (tuple, list, Vector))
        conv = (lambda x: Vector(x)) if vec else (lambda x: float(x))
        if self.cyclic:
            val = lambda j: conv(K[fr[j % M]][name])
            tim = lambda j: fr[j % M] + N * (j // M)
            f = f % N
        else:
            val = lambda j: conv(K[fr[max(0, min(M - 1, j))]][name])
            tim = lambda j: fr[j] if 0 <= j < M else (fr[0] - 1 if j < 0 else fr[-1] + 1)
            f = max(fr[0], min(fr[-1], f))
        i = max(j for j in range(M) if fr[j] <= f)
        if not self.cyclic and i == M - 1:
            return val(i)

        def tan(j):
            if fr[j % M] in self.holds or (not self.cyclic and (j <= 0 or j >= M - 1)):
                return val(j) * 0
            return (val(j + 1) - val(j - 1)) / (tim(j + 1) - tim(j - 1))

        t0, t1 = tim(i), tim(i + 1)
        h = t1 - t0
        s = (f - t0) / h
        h00, h10, h01, h11 = 2 * s**3 - 3 * s**2 + 1, s**3 - 2 * s**2 + s, -2 * s**3 + 3 * s**2, s**3 - s**2
        return val(i) * h00 + tan(i) * (h10 * h) + val(i + 1) * h01 + tan(i + 1) * (h11 * h)

    def all(self, f):
        return {n: self.get(f, n) for n in self.K[self.frames[0]]}


# ---------------------------------------------------------------- the rig
class Rig:
    def __init__(self, glb):
        bpy.ops.wm.read_factory_settings(use_empty=True)
        bpy.ops.import_scene.gltf(filepath=glb)
        self.arm = [o for o in bpy.data.objects if o.type == 'ARMATURE'][0]
        skinned = [o for o in bpy.data.objects if o.type == 'MESH' and any(m.type == 'ARMATURE' for m in o.modifiers)]
        self.body = max(skinned, key=lambda o: len(o.data.vertices))
        for o in bpy.data.objects:   # the importer's bone-display shape (Icosphere) etc.
            if o.type == 'MESH' and o not in skinned:
                o.hide_render = True
                o.hide_viewport = True
        if self.arm.animation_data:
            self.arm.animation_data.action = None
        for pb in self.arm.pose.bones:
            pb.rotation_mode = 'QUATERNION'
        self.full = {}
        BN = {}
        for b in self.arm.data.bones:
            short = b.name.split(':')[-1]
            BN[short] = b
            self.full[short] = b.name
        self.BN = BN
        self.RR = {n: b.matrix_local.to_3x3().normalized() for n, b in BN.items()}
        self.RH = {n: b.head_local.copy() for n, b in BN.items()}
        self.PAR = {n: (b.parent.name.split(':')[-1] if b.parent else None) for n, b in BN.items()}
        self.root = [n for n, p in self.PAR.items() if p is None][0]
        RH = self.RH
        d0 = lambda a, b: nrm(RH[b] - RH[a])
        self.DIR0 = {}
        for s in SIDES:
            self.DIR0[s + 'Arm'] = d0(s + 'Arm', s + 'ForeArm')
            self.DIR0[s + 'ForeArm'] = d0(s + 'ForeArm', s + 'Hand')
            self.DIR0[s + 'UpLeg'] = d0(s + 'UpLeg', s + 'Leg')
            self.DIR0[s + 'Leg'] = d0(s + 'Leg', s + 'Foot')
        self.fingers = all(s + 'HandMiddle1' in RH for s in SIDES)
        self.HAND0 = ({s: d0(s + 'Hand', s + 'HandMiddle1') for s in SIDES} if self.fingers else
                      {s: nrm(BN[s + 'Hand'].tail_local - RH[s + 'Hand']) for s in SIDES})
        fwd = Vector((0, -1, 0))
        self.THUMB0 = {s: nrm(fwd - self.HAND0[s] * fwd.dot(self.HAND0[s])) for s in SIDES}
        self.PALM0 = Vector((0, 0, -1))   # T-pose, palms down (checked in check())
        self.L = {s: ((RH[s + 'ForeArm'] - RH[s + 'Arm']).length, (RH[s + 'Hand'] - RH[s + 'ForeArm']).length) for s in SIDES}
        self.LEG = {s: ((RH[s + 'Leg'] - RH[s + 'UpLeg']).length, (RH[s + 'Foot'] - RH[s + 'Leg']).length) for s in SIDES}
        self.sc = bpy.context.scene
        self.height = max((self.body.matrix_world @ v.co).z for v in self.body.data.vertices)
        # The joint-weighted centre of mass is an estimate: on the Meshy Outputs female it lands 5.5 cm behind
        # the heels in her own bind pose, which stands. The bind pose is taken as balanced: the estimate is moved
        # (front-back only) so it sits over the middle of the rest feet, and audit() uses the moved value.
        co = [self.body.matrix_world @ v.co for v in self.body.data.vertices]
        z0 = min(c.z for c in co); ty = [c.y for c in co if c.z < z0 + 0.02]
        self.COM_FIX = Vector((0.0, 0.5 * (min(ty) + max(ty)) - Pose(self).centre_of_mass().y, 0.0))
        self.n_frames = 1

    def pb(self, n):
        return self.arm.pose.bones[self.full[n]]

    def pose(self):
        return Pose(self)

    # ------------------------------------------------------------ rig checks
    def check(self, marker_png=None):
        """Is the .glb rigged correctly? Prints a report; returns a list of problems (empty = fine)."""
        probs = []
        me, arm = self.body, self.arm
        names = {b.name for b in arm.data.bones}
        vg = {g.index: g.name for g in me.vertex_groups}
        if set(vg.values()) - names:
            probs.append("vertex groups without a bone: %s" % sorted(set(vg.values()) - names))
        unw, maxinf, badsum = 0, 0, 0
        for v in me.data.vertices:
            ws = [g.weight for g in v.groups if g.weight > 1e-4]
            unw += not ws
            maxinf = max(maxinf, len(ws))
            badsum += bool(ws) and abs(sum(ws) - 1) > 0.02
        print("RIG mesh %s: %d verts, unweighted %d, max influences %d, weights not summing to 1: %d"
              % (me.name, len(me.data.vertices), unw, maxinf, badsum))
        if unw:
            probs.append("%d unweighted vertices" % unw)
        for pb in arm.pose.bones:
            pb.rotation_quaternion = (1, 0, 0, 0); pb.location = (0, 0, 0)
        dg = bpy.context.evaluated_depsgraph_get(); dg.update()
        ev = me.evaluated_get(dg).to_mesh()
        shift = max((a.co - b.co).length for a, b in zip(ev.vertices, me.data.vertices))
        me.evaluated_get(dg).to_mesh_clear()
        print("RIG rest pose == bind pose: max vertex shift %.5f m" % shift)
        if shift > 1e-3:
            probs.append("rest pose is not the bind pose (shift %.3f m)" % shift)
        zmin = min((me.matrix_world @ v.co).z for v in me.data.vertices)
        zmax = max((me.matrix_world @ v.co).z for v in me.data.vertices)
        print("RIG height %.3f m (floor %.3f)" % (zmax - zmin, zmin))
        if abs(zmin) > 0.01:
            probs.append("feet not on z = 0 (%.3f)" % zmin)
        for o in (arm, me):
            if max(abs(x) for row in (o.matrix_world - Matrix.Identity(4)) for x in row) > 1e-4:
                probs.append("%s has an object transform; apply it first (rigkit works in armature space)" % o.name)
        missing = [n for n in REQUIRED_BONES if n not in self.BN]
        if missing:
            probs.append("bones missing (not a mixamo-named humanoid?): %s" % missing)
        toe, foot = self.RH['RightToeBase'], self.RH['RightFoot']
        if toe.y > foot.y:
            probs.append("character does not face -Y")
        for s in SIDES:
            print("RIG %s arm %.3f + %.3f m, leg %.3f + %.3f m" % ((s,) + self.L[s] + self.LEG[s]))
        # our FK vs Blender on a random pose
        import random
        rng = random.Random(1)
        P = self.pose()
        for n in self.BN:
            P.Q[n] = rot((rng.uniform(-1, 1), rng.uniform(-1, 1), rng.uniform(-1, 1)), rng.uniform(-0.6, 0.6))
        P.hip = self.RH[self.root] + Vector((0.05, -0.03, -0.1))
        P.apply()
        dg.update()
        ae = arm.evaluated_get(dg)
        err = max((ae.pose.bones[self.full[n]].matrix.translation - P.pos(n)).length for n in self.BN)
        print("RIG our FK vs Blender on a random pose: max joint error %.6f m" % err)
        if err > 1e-4:
            probs.append("FK mismatch %.5f m: Pose maths does not match this rig" % err)
        for pb in arm.pose.bones:
            pb.rotation_quaternion = (1, 0, 0, 0); pb.location = (0, 0, 0)
        if marker_png:
            self._markers(marker_png)
        print("RIG problems: %s" % (probs or "none"))
        return probs

    def _markers(self, png):
        """front view of the rest pose with a red dot on every joint (judge joint placement by eye)"""
        mat = bpy.data.materials.new('joint'); mat.diffuse_color = (1, 0.1, 0.1, 1)
        made = []
        for n, h in self.RH.items():
            if 'Hand' in n and not n.endswith('Hand'):
                continue
            bpy.ops.mesh.primitive_uv_sphere_add(radius=0.018, location=h + Vector((0, -0.3, 0)))
            bpy.context.object.data.materials.append(mat); made.append(bpy.context.object)
        top = max(h.z for h in self.RH.values())
        cam = self.camera((0, -1, 0), top * 1.15, (0, 0, top * 0.55), res=(1100, 1300), engine_color='MATERIAL')
        self.sc.render.filepath = png
        bpy.ops.render.render(write_still=True)
        for o in made + [cam]:
            bpy.data.objects.remove(o, do_unlink=True)

    # ------------------------------------------------------------ animation
    def new_action(self, name, n_frames, fps=24):
        act = bpy.data.actions.new(name)
        self.arm.animation_data_create()
        self.arm.animation_data.action = act
        self.sc.frame_start, self.sc.frame_end = 0, n_frames - 1
        self.sc.render.fps = fps
        self.log = []
        self.n_frames = n_frames
        return act

    def key(self, P, f):
        P.apply()
        for pb in self.arm.pose.bones:
            pb.keyframe_insert('rotation_quaternion', frame=f)
            if pb.parent is None:
                pb.keyframe_insert('location', frame=f)
        m = P.measure()
        m['f'] = f
        self.log.append(m)
        return m

    # ------------------------------------------------------------ the audit (the quality gate)
    def shapes(self):
        """body volumes measured from the rest mesh: a head sphere and capsules round the trunk and thighs
        (their thin-side radius), the heel / toe vertices of each foot and the hand vertices"""
        if getattr(self, '_shapes', None):
            return self._shapes
        vg = {g.index: g.name.split(':')[-1] for g in self.body.vertex_groups}
        head, trunk, feet = [], [], {s: {'heel': [], 'toe': []} for s in SIDES}
        thigh, hands = {s: [] for s in SIDES}, []
        for v in self.body.data.vertices:
            if not v.groups:
                continue
            n = vg[max(v.groups, key=lambda g: g.weight).group]
            if n.startswith('Head') and 'Hand' not in n:
                head.append(v.co.copy())
            elif n in ('Spine', 'Spine1', 'Spine2'):
                trunk.append(v.co.copy())
            elif n.endswith('UpLeg'):
                thigh[n[:-5]].append(v.co.copy())
            if 'Hand' in n:
                hands.append(v.index)
            if v.co.z < 0.13 * self.height:
                s = 'Right' if v.co.x < 0 else 'Left'
                if v.co.y > self.RH[s + 'Foot'].y:
                    feet[s]['heel'].append(v.index)
                elif v.co.y < self.RH[s + 'ToeBase'].y:
                    feet[s]['toe'].append(v.index)
        hc = sum(head, Vector()) / len(head)
        hr = sorted((p - hc).length for p in head)[len(head) // 2]
        line = [self.RH[n] for n in ('Spine', 'Spine1', 'Spine2', 'Neck')]
        tr = sorted(seg_dist(p, line) for p in trunk)[len(trunk) // 5]   # the trunk's thin (front-back) side
        caps = [('trunk', ('Hips', 'Spine', 'Spine1', 'Spine2', 'Neck'), tr)]
        for sd in SIDES:
            seg = [self.RH[sd + 'UpLeg'], self.RH[sd + 'Leg']]
            caps.append(('thigh_' + sd, (sd + 'UpLeg', sd + 'Leg'),
                         sorted(seg_dist(p, seg) for p in thigh[sd])[len(thigh[sd]) // 5]))
        part_of = {}
        for v in self.body.data.vertices:
            if v.groups:
                part_of[v.index] = vg[max(v.groups, key=lambda g: g.weight).group]
        self._shapes = dict(head_off=hc - self.RH['Head'], head_r=hr, trunk_r=tr, feet=feet, caps=caps,
                            hands=hands, part_of=part_of)
        print("SHAPES head radius %.3f m, trunk %.3f m, thighs %.3f m, heel/toe vertices R %d/%d L %d/%d"
              % (hr, tr, caps[1][2], len(feet['Right']['heel']), len(feet['Right']['toe']),
                 len(feet['Left']['heel']), len(feet['Left']['toe'])))
        return self._shapes

    def evaluated_pose(self, dg):
        """a Pose rebuilt from Blender's evaluated bones (however the spec posed them), and the bone stretch"""
        ae = self.arm.evaluated_get(dg)
        P = self.pose()
        for n in self.BN:
            P.Q[n] = ae.pose.bones[self.full[n]].matrix.to_3x3().normalized() @ self.RR[n].transposed()
        P.hip = ae.pose.bones[self.full[self.root]].matrix.translation.copy()
        stretch = max((ae.pose.bones[self.full[n]].matrix.translation - P.pos(n)).length for n in self.BN)
        return P, stretch

    def audit(self, planted=None, standing=True, solids=(), frames=None, strike=()):
        """THE QUALITY GATE. Measures every frame from Blender's own evaluated pose and mesh, so it holds
        whatever way the spec posed the bones. planted: {side: ankle position} for feet that must not move;
        standing: both feet flat on the floor + balance; solids: prop objects the body must not pass through;
        strike: frames of a two-handed strike / hold, which must show the L arm (strike_elbow, forearm_pitch).
        Prints a per-frame table and the violations (with what to change); returns them (empty = PASS)."""
        import numpy as np
        dg = bpy.context.evaluated_depsgraph_get()
        sh = self.shapes()
        reach = {m['f']: m for m in getattr(self, 'log', [])}
        frames = frames if frames is not None else sorted(f for f in reach if f < self.n_frames)
        not_hand = np.ones(len(self.body.data.vertices), dtype=bool)
        not_hand[sh['hands']] = False      # a hand may touch or grip a prop
        bad, rows = [], []
        cols = [c for c in CHECK_ORDER]
        solid_bvh = {}
        for f in frames:
            self.sc.frame_set(f); dg.update()
            P, stretch = self.evaluated_pose(dg)
            if f in reach:
                P.reach = {s: reach[f]['reach_' + s] for s in SIDES}
            m = P.measure()
            em = self.body.evaluated_get(dg).to_mesh()
            co = np.empty(len(em.vertices) * 3, dtype=np.float64)
            em.vertices.foreach_get('co', co)
            self.body.evaluated_get(dg).to_mesh_clear()
            co = co.reshape(-1, 3)

            def flag(check, side, value, text):
                bad.append(dict(f=f, check=check, side=side, value=value, text=text))
            for c in cols:
                lo, hi = LIMITS[c]
                for s in (SIDES if c in SIDED else ('',)):
                    v = m.get(c + ('_' + s if s else ''))
                    if v is None or (c == 'foot_tilt' and not standing):
                        continue
                    if c in STRIKE_CHECKS and f not in strike:
                        continue
                    if c in ('elbow_down', 'strike_elbow') and v >= 98.0:
                        continue                  # hand at or above the shoulder, or under it: not judged
                    if c == 'elbow_down' and m['elbow_bend_' + s] < STRAIGHT_BEND:
                        lo = -1.0                 # a straight arm: on the line, at most 1 cm above it
                    if c == 'reach':
                        if v > 0.002:
                            flag(c, s, v, "target out of reach by %.3f m" % v)
                    elif c in ('elbow_down', 'strike_elbow') and v < lo:
                        flag(c, s, v, "%s %+.1f cm (must be >= %g cm below the shoulder-wrist line)" % (c, v, lo))
                    elif c not in ('elbow_down', 'strike_elbow') and not (lo - 0.5 <= v <= hi + 0.5):
                        flag(c, s, v, "%s %.0f (limit %g..%g)" % (c, v, lo, hi))
                    lo, hi = LIMITS[c]
            if stretch > 0.002:
                flag('stretch', '', stretch, "bones %.3f m off their joints" % stretch)
            zmin = co[:, 2].min()
            for s in SIDES:
                fz = co[sh['feet'][s]['heel'] + sh['feet'][s]['toe'], 2].min()
                if fz < -0.015:
                    flag('sink', s, fz, "foot %.3f m below the floor" % fz)
                if standing:
                    hz, tz = co[sh['feet'][s]['heel'], 2].min(), co[sh['feet'][s]['toe'], 2].min()
                    m['heel_' + s], m['toe_' + s] = hz, tz
                    if hz > 0.02:
                        flag('heel_up', s, hz, "heel %.3f m off the floor" % hz)
                    if tz > 0.02:
                        flag('toe_up', s, tz, "toes %.3f m off the floor" % tz)
                if planted and s in planted:
                    dr = (P.pos(s + 'Foot') - Vector(planted[s])).length
                    if dr > 0.005:
                        flag('drift', s, dr, "planted foot moved %.3f m" % dr)
            m['clear'] = 9.0
            for s in SIDES:
                for j in ('ForeArm', 'Hand', 'HandMiddle2'):
                    if s + j not in self.BN:
                        continue
                    c, part = P.clearance(P.pos(s + j))
                    m['clear'] = min(m['clear'], c)
                    if c < 0:
                        flag('inside_body', s, c, "%s %s %.0f cm inside the %s" % (s, j, -100 * c, part))
            for o in solids:
                Mi = np.array(o.matrix_world.inverted())
                loc = co @ Mi[:3, :3].T + Mi[:3, 3]
                bb = np.array([tuple(b) for b in o.bound_box])
                lo, hi = bb.min(0) + 0.004, bb.max(0) - 0.004
                hit = np.nonzero(np.all((loc > lo) & (loc < hi), axis=1) & not_hand)[0]
                if len(hit) > 25:
                    # the box only pre-selects: a vertex counts when it is inside the prop's own surface (nearest
                    # surface point, its outward normal). A sword's box is a 29 cm slab round the whole wrist
                    # (crossguard width); the box alone called the hand's own grip a collision (2026-12-12).
                    bvh = solid_bvh.get(o.name)
                    if bvh is None:
                        bvh = solid_bvh[o.name] = BVHTree.FromObject(o, dg)
                    keep = []
                    for i in hit:
                        q = Vector(loc[i])
                        nl, nn, _, _ = bvh.find_nearest(q)
                        if nl is not None and (q - nl).dot(nn) < 0:
                            keep.append(i)
                    hit = np.array(keep, dtype=int)
                if len(hit) > 25:
                    parts = {}
                    for i in hit:
                        n = sh['part_of'].get(int(i), '?')
                        parts[n] = parts.get(n, 0) + 1
                    worst = sorted(parts.items(), key=lambda kv: -kv[1])[:3]
                    flag('solid', o.name, len(hit), "%d body vertices inside %s (%s)"
                         % (len(hit), o.name, ", ".join("%s %d" % kv for kv in worst)))
            if standing:
                com = P.centre_of_mass() + self.COM_FIX
                touch = co[co[:, 2] < zmin + 0.02]
                x0, y0 = touch[:, 0].min() - 0.03, touch[:, 1].min() - 0.03
                x1, y1 = touch[:, 0].max() + 0.03, touch[:, 1].max() + 0.03
                m['balance'] = min(com.x - x0, x1 - com.x, com.y - y0, y1 - com.y)
                if m['balance'] < 0:
                    flag('balance', '', m['balance'], "centre of mass %.2f m outside the feet" % -m['balance'])
            m['f'] = f
            rows.append(m)
        # table
        two = lambda c, m: "%+5.0f%+5.0f" % (m[c + '_Right'] * (100 if c == 'reach' else 1),
                                              m[c + '_Left'] * (100 if c == 'reach' else 1))
        arm_c = ['reach', 'elbow_bend', 'elbow_plane', 'elbow_down', 'forearm_pitch', 'arm_twist', 'forearm_twist', 'wrist_dev', 'wrist_flex']
        leg_c = ['knee_bend', 'knee_plane', 'leg_twist', 'foot_tilt']
        print("AUDIT arms R/L: " + " | ".join(arm_c) + "   (reach in cm)")
        for m in rows:
            print("AUDIT f%02d arms %s" % (m['f'], " | ".join(two(c, m) for c in arm_c)))
        print("AUDIT legs R/L: " + " | ".join(leg_c) + " ; trunk: lean side twist ; head: pitch roll yaw ; balance cm ; clearance of hands/elbows from the body cm")
        for m in rows:
            print("AUDIT f%02d legs %s ; trunk %+4.0f %+4.0f %+4.0f ; head %+4.0f %+4.0f %+4.0f ; bal %s ; clear %+3.0f"
                  % (m['f'], " | ".join(two(c, m) for c in leg_c), m['torso_lean'], m['torso_side'],
                     m['torso_twist'], m['head_pitch'], m['head_roll'], m['head_yaw'],
                     "%+.0f" % (100 * m['balance']) if 'balance' in m else '-',
                     100 * m['clear']))
        # violations, grouped
        groups = {}
        for b in bad:
            groups.setdefault((b['check'], b['side']), []).append(b)
        print("AUDIT VIOLATIONS: %d on %d checks" % (len(bad), len(groups)))
        for (c, s), bs in groups.items():
            worst = max(bs, key=lambda b: abs(b['value']))
            fr = sorted({b['f'] for b in bs})
            print("  VIOLATION %s %s on %d frame(s) f%02d..f%02d, worst f%02d: %s\n      -> %s"
                  % (s or '-', c, len(fr), fr[0], fr[-1], worst['f'], worst['text'], HINTS.get(c, '')))
        self.audit_rows = rows
        self.last_violations = bad          # the records (f, check, side, value, text), for callers that compare runs
        return ["f%02d %s %s: %s" % (b['f'], b['side'] or '-', b['check'], b['text']) for b in bad]

    # ------------------------------------------------------------ render / export
    def camera(self, direction, ortho_scale, target, res=(720, 800), engine_color='TEXTURE', bg=(0.36, 0.43, 0.52)):
        sc = self.sc
        sc.render.engine = 'BLENDER_WORKBENCH'
        sh = sc.display.shading
        sh.light = 'STUDIO'; sh.color_type = engine_color
        sh.show_shadows = True; sh.shadow_intensity = 0.35; sh.show_cavity = True
        sc.display.light_direction = (0.45, -0.35, 0.82)
        sc.render.resolution_x, sc.render.resolution_y = res
        if sc.world is None:
            sc.world = bpy.data.worlds.new('w')
        sc.world.color = bg
        cam = sc.camera
        if cam is None:
            cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam'))
            sc.collection.objects.link(cam)
            sc.camera = cam
        cam.data.type = 'ORTHO'
        dv = nrm(direction)
        cam.location = Vector(target) + dv * 10
        cam.rotation_euler = (-dv).to_track_quat('-Z', 'Y').to_euler()
        cam.data.ortho_scale = ortho_scale
        return cam

    def render(self, out_dir, frames, views):
        """views: {name: (direction, ortho_scale, target)}; writes <name>_<frame>.png"""
        os.makedirs(out_dir, exist_ok=True)
        for vname, (dv, scl, tgt) in views.items():
            self.camera(dv, scl, tgt)
            for f in frames:
                self.sc.frame_set(f)
                self.sc.render.filepath = os.path.join(out_dir, '%s_%03d.png' % (vname, f))
                bpy.ops.render.render(write_still=True)

    def export(self, path):
        """armature + skinned mesh with EVERY action (the .glb's own animations and the new ones)"""
        bpy.ops.object.select_all(action='DESELECT')
        self.arm.select_set(True); self.body.select_set(True)
        bpy.context.view_layer.objects.active = self.arm
        bpy.ops.export_scene.gltf(filepath=path, use_selection=True, export_animations=True,
                                  export_animation_mode='ACTIONS', export_force_sampling=True)
        print("EXPORTED %s" % path)


# ---------------------------------------------------------------- one pose
class Pose:
    def __init__(self, rig):
        self.r = rig
        self.Q = {}
        self.hip = rig.RH[rig.root].copy()
        self.reach = {s: -1.0 for s in SIDES}
        self.grip = {}         # how closed each hand is (0..1) on a body without finger bones (see fist)

    def q(self, n):
        while n is not None and n not in self.Q:
            n = self.r.PAR[n]
        return self.Q[n] if n is not None else I3

    def pos(self, n):
        p = self.r.PAR[n]
        if p is None:
            return self.hip.copy()
        return self.pos(p) + self.q(p) @ (self.r.RH[n] - self.r.RH[p])

    @classmethod
    def from_frame(cls, rig, action, frame):
        """the pose of an existing clip (the model's own Walking, Run_03, ...) at a frame, as a Pose: the exact
        inverse of apply(). Use it to re-pose only some limbs of a clip (grip poses: the arms change, the legs and
        trunk stay the clip's own). selftest.py checks the round trip against Blender."""
        P = cls(rig)
        arm = rig.arm
        if arm.animation_data is None:
            arm.animation_data_create()
        keep, keep_f = arm.animation_data.action, rig.sc.frame_current
        arm.animation_data.action = bpy.data.actions[action] if isinstance(action, str) else action
        rig.sc.frame_set(int(frame))
        order = sorted(rig.BN, key=lambda n: len(rig.BN[n].parent_recursive))
        for n in order:
            pb, p = rig.pb(n), rig.PAR[n]
            rq = pb.rotation_quaternion.to_matrix() if pb.rotation_mode == 'QUATERNION' else pb.rotation_euler.to_matrix()
            Qp = P.q(p) if p else I3
            P.Q[n] = Qp @ (rig.RR[n] @ rq @ rig.RR[n].transposed())
            if p is None:
                P.hip = rig.RH[n] + rig.RR[n] @ pb.location
        arm.animation_data.action = keep
        for pb in arm.pose.bones:          # channels the clip moved and the restored action does not key
            pb.rotation_quaternion = (1, 0, 0, 0); pb.location = (0, 0, 0); pb.scale = (1, 1, 1)
        rig.sc.frame_set(keep_f)
        return P

    def apply(self):
        r = self.r
        for n in r.BN:
            pb = r.pb(n)
            Qn, p = self.q(n), r.PAR[n]
            Qp = self.q(p) if p else I3
            pb.rotation_quaternion = (r.RR[n].transposed() @ (Qp.transposed() @ Qn) @ r.RR[n]).to_quaternion()
            pb.location = r.RR[n].transposed() @ (self.hip - r.RH[n]) if p is None else Vector()

    # -------------------------------------------------------- body
    def torso(self, lean=0.0, yaw=0.0, side_bend=0.0, hip_shift=(0, 0, 0), head_pitch=0.0, head_yaw=0.0):
        """degrees. lean +: forward; yaw +: turn left (right shoulder forward); side_bend +: lean to her left.
        The spine shares the bend (hips 12 %, spine 45/75/100 %); the head looks down by head_pitch."""
        L, Y, S = D(lean), D(yaw), D(side_bend)
        self.hip = self.r.RH[self.r.root] + Vector(hip_shift)
        B = lambda k_y, k_l, k_s: Rz(Y * k_y) @ Rx(L * k_l) @ Ry(-S * k_s)
        self.Q['Hips'] = B(0.35, 0.12, 0.1)
        self.Q['Spine'] = B(0.55, 0.45, 0.45)
        self.Q['Spine1'] = B(0.8, 0.75, 0.75)
        self.Q['Spine2'] = B(1.0, 1.0, 1.0)
        self.Q['Neck'] = Rz(Y * 0.75 + D(head_yaw) * 0.4) @ Rx(L * 0.8 + D(head_pitch) * 0.35) @ Ry(-S * 0.8)
        self.Q['Head'] = Rz(Y * 0.45 + D(head_yaw)) @ Rx(L * 0.55 + D(head_pitch)) @ Ry(-S * 0.5)

    def nod(self, up_deg):
        """raise (+) or lower (-) the head of a pose (often Pose.from_frame of a clip) by up_deg about the chest's
        side axis, shared like torso(): the neck 35 %, the head the whole angle. Used to lift bowed faces of the
        Meshy clips for the head sprite (char_pipeline/head_rules.json, 2026-12-17)."""
        ax = nrm(self.q('Spine2') @ Vector((1, 0, 0)))
        neck, head = self.q('Neck'), self.q('Head')
        self.Q['Neck'] = rot(ax, D(-up_deg * 0.35)) @ neck
        self.Q['Head'] = rot(ax, D(-up_deg)) @ head

    def clavicle(self, side, raise_=0.0, forward=0.0):
        """shrug (raise_) and protraction (forward), radians, on top of the chest"""
        sg = 1 if side == 'Right' else -1
        self.Q[side + 'Shoulder'] = self.q('Spine2') @ Rz(sg * forward) @ Ry(sg * raise_)

    def leg(self, side, ankle, foot_yaw_deg=0.0, knee_out=0.15):
        """ankle target (planted), foot flat on the floor turned by foot_yaw_deg (+ = toes to her left)"""
        fy = D(foot_yaw_deg)
        pole = Rz(fy) @ Vector((0, -1, 0)) + Vector((knee_out if side == 'Left' else -knee_out, 0, 0))
        self._ik(side + 'UpLeg', side + 'Leg', side + 'Foot', ankle, pole, Vector((0, -1, 0)), self.r.LEG[side])
        self.Q[side + 'Foot'] = Rz(fy)

    def _ik(self, up, lo, end, target, pole, rest_pole, lengths):
        r = self.r
        s = self.pos(up)
        l1, l2 = lengths
        v = Vector(target) - s
        want = v.length
        d = min(want, l1 + l2 - 1e-4)
        u = v.normalized()
        a = (l1 * l1 - l2 * l2 + d * d) / (2 * d)
        h = math.sqrt(max(l1 * l1 - a * a, 0.0))
        p = Vector(pole) - u * Vector(pole).dot(u)
        p.normalize()
        e = s + u * a + p * h
        w = s + u * d
        ud, fd = nrm(e - s), nrm(w - e)
        hinge = ud.cross(p)
        self.Q[up] = map2(r.DIR0[up], r.DIR0[up].cross(rest_pole), ud, hinge)
        self.Q[lo] = map2(r.DIR0[lo], r.DIR0[lo].cross(rest_pole), fd, hinge)
        return want - (l1 + l2)

    # -------------------------------------------------------- arms and hands
    def arm(self, side, wrist, pole):
        """two-bone IK: wrist target, pole = direction the elbow points. Elbow hinge from the T-pose."""
        self.reach[side] = self._ik(side + 'Arm', side + 'ForeArm', side + 'Hand', wrist, pole,
                                    Vector((0, 1, 0)), self.r.L[side])
        return self.reach[side]

    def arm_by_forearm(self, side, wrist, forearm_dir):
        """place the elbow so the forearm runs along forearm_dir (wrist angle control); the IK pole is
        taken from that elbow, so the result is exact when the arm lengths allow it."""
        e = Vector(wrist) - self.r.L[side][1] * nrm(forearm_dir)
        return self.arm(side, wrist, e - self.pos(side + 'Arm'))

    def elbow_error(self, side, wrist, forearm_dir):
        """how far (m) the shoulder-to-elbow distance is from the upper arm length for this forearm line"""
        e = Vector(wrist) - self.r.L[side][1] * nrm(forearm_dir)
        return (e - self.pos(side + 'Arm')).length - self.r.L[side][0]

    def hand(self, side, d, t, twist_share=0.5):
        """hand line d (wrist->knuckles), thumb side t; the forearm takes twist_share of the twist"""
        r = self.r
        fa = side + 'ForeArm'
        Qh = map2(r.HAND0[side], r.THUMB0[side], d, t)
        Qf = self.Q[fa]
        rel = (Qf.transposed() @ Qh).to_quaternion()
        a0 = r.DIR0[fa]
        tau = 2 * math.atan2(Vector((rel.x, rel.y, rel.z)).dot(a0), rel.w)
        if tau > math.pi:
            tau -= 2 * math.pi
        self.Q[fa] = Qf @ rot(a0, twist_share * tau)
        self.Q[side + 'Hand'] = Qh

    def fist(self, side, curl_deg=62.0, thumb_deg=60.0, open_deg=None):
        """curl fingers toward the palm (a grip); open_deg instead gives a relaxed open hand"""
        r = self.r
        if not r.fingers:          # no finger bones: remember how closed the hand is; the caller keys a shape key
            self.grip[side] = 0.0 if open_deg is not None else min(1.0, curl_deg / 62.0)
            return
        Qh = self.Q.get(side + 'Hand', self.q(side + 'Hand'))
        k0 = r.HAND0[side].cross(r.PALM0)
        amt = D(open_deg if open_deg is not None else curl_deg)
        seg = (0.85, 1.0, 0.6)
        for f, sp in (('Index', 0.9), ('Middle', 1.0), ('Ring', 1.05), ('Pinky', 1.1)):
            cum = 0.0
            for j in (1, 2, 3):
                cum += amt * seg[j - 1] * sp
                self.Q['%sHand%s%d' % (side, f, j)] = Qh @ rot(k0, cum)
        sg = -1 if side == 'Right' else 1
        th = D(thumb_deg if open_deg is None else open_deg * 0.5)
        cum = 0.0
        for j, k in ((1, 0.35), (2, 0.5), (3, 0.5)):
            cum += th * k
            self.Q['%sHandThumb%d' % (side, j)] = Qh @ rot(r.HAND0[side], sg * cum * 0.8) @ rot(k0, cum * 0.5)

    def hand_axes(self, side):
        """actual (d, t, n, wrist position) of a hand in this pose"""
        Qh = self.q(side + 'Hand')
        d, t = Qh @ self.r.HAND0[side], Qh @ self.r.THUMB0[side]
        n = t.cross(d) if side == 'Right' else d.cross(t)
        return d, t, n, self.pos(side + 'Hand')

    def held(self, side, angle=GRIP_ANGLE):
        """world matrix of a prop gripped in this hand. Model props with the grip at the origin, +Y along the
        handle (out of the thumb side), +Z the working direction (hammer face, blade edge)."""
        d, t, n, W = self.hand_axes(side)
        c, s = math.cos(D(angle)), math.sin(D(angle))
        H, F = nrm(c * d + s * t), nrm(s * d - c * t)
        X = H.cross(F)
        M = Matrix((X, H, F)).transposed().to_4x4()
        M.translation = W + GRIP_D * d + GRIP_N * n
        return M

    # -------------------------------------------------------- measurements
    def volumes(self):
        """the posed body volumes (head sphere, trunk and thigh capsules) for clearance(); compute once per
        body pose and pass to clearance(..., vols) inside solver loops"""
        sh = self.r.shapes()
        vols = [('head', [self.pos('Head') + self.q('Head') @ sh['head_off']], sh['head_r'])]
        for name, bones, rad in sh['caps']:
            vols.append((name, [self.pos(b) for b in bones], rad))
        return vols

    def clearance(self, p, vols=None):
        """how far (m) point p is outside the body (head sphere, trunk and thigh capsules, at 80 % of their
        thin-side radius); negative = inside. Returns (clearance, part). Use it in solver costs to keep
        elbows, hands and props out of the body (see solve_tongs in blacksmith_hammering.py)."""
        best = (9.0, '')
        for name, pts, rad in vols or self.volumes():
            c = (seg_dist(Vector(p), pts) if len(pts) > 1 else (Vector(p) - pts[0]).length) - 0.8 * rad
            if c < best[0]:
                best = (c, name)
        return best

    def centre_of_mass(self):
        """segment-weighted centre of mass (Dempster proportions)"""
        p = self.pos
        mid = lambda a, b: (p(a) + p(b)) * 0.5
        c = mid('Hips', 'Neck') * 0.50 + p('Head') * 0.08
        for s in SIDES:
            c += mid(s + 'Arm', s + 'ForeArm') * 0.028 + mid(s + 'ForeArm', s + 'Hand') * 0.022
            c += mid(s + 'UpLeg', s + 'Leg') * 0.10 + mid(s + 'Leg', s + 'Foot') * 0.06
        return c

    def measure(self):
        """every joint angle LIMITS knows, in degrees (reach in metres)"""
        r = self.r
        m = {}
        for s in SIDES:
            d, t, n, W = self.hand_axes(s)
            m['wrist_' + s] = W
            for up, lo, pole, key in ((s + 'Arm', s + 'ForeArm', (0, 1, 0), 'elbow'),
                                      (s + 'UpLeg', s + 'Leg', (0, -1, 0), 'knee')):
                a0 = r.DIR0[up]
                rp = nrm(Vector(pole) - a0 * Vector(pole).dot(a0))
                Qu = self.q(up)
                ud, ld = nrm(Qu @ a0), nrm(self.q(lo) @ r.DIR0[lo])
                pn = Qu @ rp                                  # where the elbow / knee points
                m[key + '_bend_' + s] = math.degrees(ud.angle(ld))
                m[key + '_plane_' + s] = math.degrees(math.asin(max(-1, min(1, ld.dot(nrm(ud.cross(pn)))))))
                if m[key + '_bend_' + s] > 8 and ld.dot(pn) > 0.09:   # folds toward where the joint points
                    m[key + '_bend_' + s] = -m[key + '_bend_' + s]   # negative = bent backward (flagged)
            fd = nrm(self.q(s + 'ForeArm') @ r.DIR0[s + 'ForeArm'])
            # how high the elbow sits above the shoulder-wrist line (cm); judged only with the hand below the
            # shoulder (an overhead hand may raise the elbow). Continuous: a straight arm gives 0
            Sh, E = self.pos(s + 'Arm'), self.pos(s + 'ForeArm')
            dr = elbow_drop(Sh, E, W) if W.z < Sh.z else None
            m['elbow_down_' + s] = 100.0 * dr if dr is not None else 99.0     # 99: not judged
            m['strike_elbow_' + s] = m['elbow_down_' + s]
            m['forearm_pitch_' + s] = forearm_pitch(E, W)
            m['wrist_dev_' + s] = math.degrees(math.atan2(fd.cross(d).dot(-n if s == 'Right' else n), fd.dot(d)))
            m['wrist_flex_' + s] = math.degrees(math.asin(max(-1, min(1, -fd.dot(n)))))
            m['reach_' + s] = self.reach[s]
            m['forearm_twist_' + s] = twist_deg(self.q(s + 'ForeArm').transposed() @ self.q(s + 'Hand'), r.DIR0[s + 'ForeArm'])
            m['arm_twist_' + s] = twist_deg(self.q(s + 'Shoulder').transposed() @ self.q(s + 'Arm'), r.DIR0[s + 'Arm'])
            m['leg_twist_' + s] = twist_deg(self.q('Hips').transposed() @ self.q(s + 'UpLeg'), r.DIR0[s + 'UpLeg'])
            up = self.q(s + 'Foot') @ Vector((0, 0, 1))
            m['foot_tilt_' + s] = math.degrees(up.angle(Vector((0, 0, 1))))
        hy = facing_deg(self.q('Hips'))
        v = Rz(-D(hy)) @ (self.pos('Neck') - self.pos('Hips'))
        v0 = r.RH['Neck'] - r.RH['Hips']
        m['torso_lean'] = math.degrees(math.atan2(-v.y, v.z) - math.atan2(-v0.y, v0.z))
        m['torso_side'] = math.degrees(math.atan2(v.x, v.z) - math.atan2(v0.x, v0.z))
        m['torso_twist'] = (facing_deg(self.q('Spine2')) - hy + 180) % 360 - 180
        R = self.q('Spine2').transposed() @ self.q('Head')
        u, fw = R @ Vector((0, 0, 1)), R @ Vector((0, -1, 0))
        m['head_pitch'] = math.degrees(math.atan2(-u.y, u.z))
        m['head_roll'] = math.degrees(math.atan2(u.x, u.z))
        m['head_yaw'] = math.degrees(math.atan2(fw.x, -fw.y))
        return m


# ---------------------------------------------------------------- simple props
def material(o, rgba):
    m = bpy.data.materials.new(o.name)
    m.diffuse_color = rgba
    o.data.materials.append(m)


def box(name, half, loc, rgba):
    bpy.ops.mesh.primitive_cube_add(location=loc)
    o = bpy.context.object
    o.name, o.scale = name, half
    material(o, rgba)
    return o


def join(objs, name):
    bpy.ops.object.select_all(action='DESELECT')
    for o in objs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    bpy.ops.object.join()
    o = bpy.context.object
    o.name = name
    o.rotation_mode = 'QUATERNION'
    return o


def key_matrix(obj, M, f):
    """key a prop's world matrix at frame f: location, rotation AND scale (a matrix carrying a size factor was
    drawn and audited at the object's stored scale, 11 % off for the female shield, 2026-12-12)"""
    obj.rotation_mode = 'QUATERNION'
    loc, rot, scl = M.decompose()
    obj.location = loc
    obj.rotation_quaternion = rot
    obj.scale = scl
    obj.keyframe_insert('location', frame=f)
    obj.keyframe_insert('rotation_quaternion', frame=f)
    obj.keyframe_insert('scale', frame=f)
