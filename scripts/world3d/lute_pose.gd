class_name LutePose
extends RiderPose
## Sits a musician on a crate with the lute (the owner's own model) in the arms, on top of the clip of standing about, which goes on moving
## the back and the head: the left hand on the neck, the right one over the strings. All places are in the skeleton's own space.

const SIZE := 1.27  # (the model was made for a wall and a table)
const HIPS := Vector3(0.0, 0.67, -0.02)  # over a crate 0.45 high
const FEET := {"Left": Vector3(0.23, 0.104, 0.57), "Right": Vector3(-0.15, 0.104, 0.33)}
const PALM := 0.10  # from the wrist to the middle of the hand
const BEAT := 2.9  # strokes a second

var lute: MeshInstance3D
var hold := Transform3D(Basis.IDENTITY, Vector3(-0.09, 0.90, 0.25))
var neck := Vector3(0.88, 0.42, 0.10)  # which way the neck of the lute points
var front := Vector3(-0.10, 0.34, 1.0)  # and its strings
var fret := Vector3(0.335, -0.02, 0.0)  # where the left hand holds it, in the lute's own space
var pluck := Vector3(0.05, 0.045, 0.0)  # and where the right one plays
var skeleton_size := 1.0  # of the skeleton in the world, so that the lute stays as large as it is


func _ready() -> void:
	lean = 7.0
	lute = MeshInstance3D.new()
	lute.name = "Lute"
	lute.mesh = Pieces3D.mesh_of("lute")
	lute.material_override = PieceLayer.skin("models_home")
	get_parent().add_child.call_deferred(lute)


func _exit_tree() -> void:
	if is_instance_valid(lute):
		lute.queue_free()


func _process_modification() -> void:
	var s := get_skeleton()
	var hips := bone("Hips")
	if hips < 0 or lute == null:
		return
	var t := Time.get_ticks_msec() / 1000.0
	var sway := sin(t * BEAT * PI * 0.25) * 0.5 + sin(t * BEAT * PI * 0.5 + 1.0) * 0.25
	s.set_bone_global_pose(hips, Transform3D(Basis(Vector3.FORWARD, sway * 0.03) * s.get_bone_global_rest(hips).basis, HIPS))
	var spine := bone("Spine")
	s.set_bone_global_pose(spine, Transform3D(Basis(Vector3.RIGHT, deg_to_rad(lean)) * Basis(Vector3.FORWARD, sway * 0.05) * s.get_bone_global_rest(spine).basis, s.get_bone_global_pose(spine).origin))
	var x := neck.normalized()
	var y := (front - x * front.dot(x)).normalized()
	var size := SIZE / skeleton_size
	var at := Transform3D(Basis(x, y, x.cross(y)).rotated(Vector3.BACK, -sway * 0.03).scaled(Vector3.ONE * size), hold.origin + Vector3(sway * 0.012, 0.0, 0.0))
	lute.transform = at
	var stroke := sin(t * BEAT * TAU * 0.5)
	var on_frets := at.basis * Vector3(0.15, 0.45, -1.0) / size
	var on_strings := at.basis * Vector3(0.62, -0.30, 0.75) / size
	hands.Left = at * (fret + Vector3(roundf(sin(t * 0.7) * 1.4) * 0.03, 0.0, 0.0)) - on_frets.normalized() * PALM
	hands.Right = at * (pluck + Vector3(0.0, absf(stroke) * 0.01, stroke * 0.035)) - on_strings.normalized() * PALM
	for side: String in ["Left", "Right"]:
		var out := 1.0 if side == "Left" else -1.0
		_limb(bone(side + "UpLeg"), bone(side + "Leg"), bone(side + "Foot"), FEET[side], Vector3(out * 0.35, 1.0, 0.6), Vector3.RIGHT)
		var foot := bone(side + "Foot")
		s.set_bone_global_pose(foot, Transform3D(Basis(Vector3.UP, deg_to_rad(toe_out * out)) * s.get_bone_global_rest(foot).basis, s.get_bone_global_pose(foot).origin))
		var shoulder := bone(side + "Shoulder")
		s.set_bone_pose_rotation(shoulder, s.get_bone_rest(shoulder).basis.get_rotation_quaternion())
	_limb(bone("LeftArm"), bone("LeftForeArm"), bone("LeftHand"), hands.Left, Vector3(0.7, -1.0, -0.1), Vector3(0, -1, 0))
	_limb(bone("RightArm"), bone("RightForeArm"), bone("RightHand"), hands.Right, Vector3(-1.0, -0.1, 0.35), Vector3(0, 1, 0))
	_hand("LeftHand", Vector3.RIGHT, on_frets, at.basis * Vector3(0.0, 1.0, 0.45))
	_hand("RightHand", Vector3.LEFT, on_strings, at.basis * Vector3(0.0, -1.0, -0.4))


## Turns a hand so that its fingers (`out` at rest, the palm down) point along `fingers` and its palm looks along `palm`.
func _hand(which: String, out: Vector3, fingers: Vector3, palm: Vector3) -> void:
	var s := get_skeleton()
	var b := bone(which)
	s.set_bone_global_pose(b, Transform3D(_aim(out, Vector3.DOWN, fingers.normalized(), palm.normalized()) * s.get_bone_global_rest(b).basis, s.get_bone_global_pose(b).origin))
