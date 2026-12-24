class_name RiderPose
extends SkeletonModifier3D
## Sits the hero on a horse, on top of whatever clip plays: legs either side of the saddle with the feet in the stirrups, both
## hands at the front of it. The targets are set every frame by Hero3DSprite, in the skeleton's own space.

var feet := {"Left": Vector3.ZERO, "Right": Vector3.ZERO}  # where the ankles go
var hands := {"Left": Vector3.ZERO, "Right": Vector3.ZERO}  # and the wrists
var knee_out := 0.75  # how far the knees point outwards (0 = straight ahead)
var toe_out := 14.0  # degrees
var lean := 6.0  # degrees the back leans forward


func bone(bone_name: String) -> int:
	var i := get_skeleton().find_bone("mixamorig_" + bone_name)
	return i if i >= 0 else get_skeleton().find_bone("mixamorig:" + bone_name)


func _process_modification() -> void:
	var s := get_skeleton()
	var hips := bone("Hips")
	if hips < 0:
		return
	s.set_bone_global_pose(hips, s.get_bone_global_rest(hips))
	var spine := bone("Spine")
	var up := s.get_bone_global_rest(spine)
	s.set_bone_global_pose(spine, Transform3D(Basis(Vector3.RIGHT, deg_to_rad(lean)) * up.basis, up.origin))
	for side: String in ["Left", "Right"]:
		var out := 1.0 if side == "Left" else -1.0  # (the model faces +Z: its left is +X)
		_limb(bone(side + "UpLeg"), bone(side + "Leg"), bone(side + "Foot"), feet[side], Vector3(out * knee_out, 0.35, 1.0), Vector3.RIGHT)
		var foot := bone(side + "Foot")
		s.set_bone_global_pose(foot, Transform3D(Basis(Vector3.UP, deg_to_rad(toe_out * out)) * s.get_bone_global_rest(foot).basis, s.get_bone_global_pose(foot).origin))
		var shoulder := bone(side + "Shoulder")
		s.set_bone_pose_rotation(shoulder, s.get_bone_rest(shoulder).basis.get_rotation_quaternion())
		_limb(bone(side + "Arm"), bone(side + "ForeArm"), bone(side + "Hand"), hands[side], Vector3(out * 0.55, -1.0, -0.55), Vector3(0, -out, 0))
		var hand := bone(side + "Hand")
		s.set_bone_pose_rotation(hand, s.get_bone_rest(hand).basis.get_rotation_quaternion())


## Two bones reaching for `target`, bent towards `pole`. `hinge`: the axis the joint turns about at rest.
func _limb(a: int, b: int, c: int, target: Vector3, pole: Vector3, hinge: Vector3) -> void:
	var s := get_skeleton()
	var ra := s.get_bone_global_rest(a)
	var rb := s.get_bone_global_rest(b)
	var rc := s.get_bone_global_rest(c)
	var from := s.get_bone_global_pose(a).origin
	var l1 := ra.origin.distance_to(rb.origin)
	var l2 := rb.origin.distance_to(rc.origin)
	var bent := bend(from, target, pole, l1, l2)
	var d1 := (bent - from).normalized()
	var reach := from + (target - from).limit_length((l1 + l2) * 0.999)
	var d2 := (reach - bent).normalized()
	var axis := d1.cross(d2).normalized()
	s.set_bone_global_pose(a, Transform3D(_aim(rb.origin - ra.origin, hinge, d1, axis) * ra.basis, from))
	s.set_bone_global_pose(b, Transform3D(_aim(rc.origin - rb.origin, hinge, d2, axis) * rb.basis, s.get_bone_global_pose(b).origin))


## The knee or elbow of a limb from `from` to `target` with parts `l1` and `l2` long, on the side of `pole`.
static func bend(from: Vector3, target: Vector3, pole: Vector3, l1: float, l2: float) -> Vector3:
	var to := target - from
	var d := clampf(to.length(), absf(l1 - l2) + 0.001, (l1 + l2) * 0.999)
	var along := to.normalized()
	var x := (l1 * l1 - l2 * l2 + d * d) / (2.0 * d)
	var side := (pole - along * pole.dot(along)).normalized()
	return from + along * x + side * sqrt(maxf(l1 * l1 - x * x, 0.0))


## The turn that takes a bone lying along `d0` with its hinge at `h0` to `d1` with its hinge at `h1`.
static func _aim(d0: Vector3, h0: Vector3, d1: Vector3, h1: Vector3) -> Basis:
	return _frame(d1, h1) * _frame(d0, h0).transposed()


static func _frame(d: Vector3, h: Vector3) -> Basis:
	var x := d.normalized()
	var y := (h - x * h.dot(x)).normalized()
	return Basis(x, y, x.cross(y))
