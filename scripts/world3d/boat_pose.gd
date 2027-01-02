class_name BoatPose
extends RiderPose
## The hero aboard (Boat3D): he stands at two long oars and pushes them, looking where he goes, or stands at the stern with a hand on the tiller; on top of the clip of standing
## about, which goes on moving the chest and the head. Hands and feet are given in the world every frame; `row` and `steer` say how much of each he does (0 to 1).

const PALM := 0.085  # from the wrist to the middle of the hand

var row := 0.0
var steer := 0.0
var grips := {"Left": Vector3.ZERO, "Right": Vector3.ZERO}  # the oars' ends, in the world
var along := {"Left": Vector3.RIGHT, "Right": Vector3.RIGHT}  # which way each lies, outwards
var soles := {"Left": Vector3.ZERO, "Right": Vector3.ZERO}
var tiller := Vector3.ZERO
var tiller_side := "Left"  # the hand that holds it
var rocks := 0.0  # -1 .. 1: how far he leans into the stroke
var size := 1.0  # units of the world to one of the skeleton


func _process_modification() -> void:
	var s := get_skeleton()
	var hips := bone("Hips")
	var does := maxf(row, steer)
	if hips < 0 or does < 0.01 or not s.is_visible_in_tree():
		return
	var into := s.global_transform.affine_inverse()
	var turn := into.basis.orthonormalized()
	size = s.global_transform.basis.get_scale().x
	var k := 1.0 / size
	var clip := s.get_bone_global_pose(hips)
	var rest := s.get_bone_global_rest(hips)
	var shift := Vector3(0.0, -0.045 - 0.025 * absf(rocks) * row, 0.10 * rocks * row) * k
	s.set_bone_global_pose(hips, Transform3D(clip.basis.orthonormalized().slerp(rest.basis.orthonormalized(), does).scaled(clip.basis.get_scale()), clip.origin.lerp(rest.origin + shift, does)))
	var spine := bone("Spine")
	var bent := lerpf(3.0, 9.0 + 15.0 * rocks, row)
	var up := s.get_bone_global_pose(spine)
	s.set_bone_global_pose(spine, Transform3D(Basis(Vector3.RIGHT, deg_to_rad(bent) * does) * up.basis, up.origin))
	var head := bone("Head")  # (he keeps looking ahead)
	s.set_bone_pose_rotation(head, s.get_bone_pose_rotation(head) * Quaternion(Vector3.RIGHT, -deg_to_rad(bent) * 0.7 * does))
	for side: String in ["Left", "Right"]:
		var out := 1.0 if side == "Left" else -1.0
		var foot := bone(side + "Foot")
		var ankle: Vector3 = into * (soles[side] as Vector3) + Vector3(0.0, 0.104 * 1.0, 0.0)
		_limb(bone(side + "UpLeg"), bone(side + "Leg"), foot, s.get_bone_global_pose(foot).origin.lerp(ankle, does), Vector3(out * 0.30, 0.1, 1.0), Vector3.RIGHT)
		s.set_bone_global_pose(foot, Transform3D(Basis(Vector3.UP, deg_to_rad(toe_out * out)) * s.get_bone_global_rest(foot).basis, s.get_bone_global_pose(foot).origin))
		var holds := row > 0.01 or side == tiller_side
		if not holds:
			continue
		var shoulder := bone(side + "Shoulder")
		s.set_bone_pose_rotation(shoulder, s.get_bone_pose_rotation(shoulder).slerp(s.get_bone_rest(shoulder).basis.get_rotation_quaternion(), does))
		var hand := bone(side + "Hand")
		var fingers := Vector3(0.0, -0.25, 1.0).normalized()
		var palm := Vector3.DOWN
		var goal: Vector3
		if row > 0.01:
			goal = into * (grips[side] as Vector3)
			var bar: Vector3 = (turn * (along[side] as Vector3)).normalized()
			fingers = (Vector3(0.0, -0.45, 1.0) - bar * bar.dot(Vector3(0.0, -0.45, 1.0))).normalized()  # across the loom, over its top
			palm = bar.cross(fingers) * (1.0 if bar.cross(fingers).y < 0.0 else -1.0)
		else:
			goal = into * tiller
			fingers = Vector3(-out * 0.55, -0.35, 0.75).normalized()
			palm = (Vector3.DOWN - fingers * fingers.dot(Vector3.DOWN)).normalized()
		var wrist := goal - fingers * PALM * k - palm * 0.030 * k
		var was := s.get_bone_global_pose(hand).origin
		_limb(bone(side + "Arm"), bone(side + "ForeArm"), hand, was.lerp(wrist, does), Vector3(out * 0.75, -1.0, -0.45), Vector3(0, -out, 0))
		var to := _aim(Vector3.RIGHT * out, Vector3.DOWN, fingers, palm) * s.get_bone_global_rest(hand).basis
		var held := s.get_bone_global_pose(hand)
		s.set_bone_global_pose(hand, Transform3D(held.basis.orthonormalized().slerp(to.orthonormalized(), does).scaled(held.basis.get_scale()), held.origin))
