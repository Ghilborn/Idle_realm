class_name DinerPose
extends RiderPose
## A guest at a table of a tavern (the owner, 30 December: they sit together, eat and drink): sits on a seat of any height with the feet down, the arms on the table, and
## now and then lifts a mug, bites off a loaf or talks to whoever sits beside or across, on top of the clip of standing about, which moves the chest and the head. Mug and
## loaf are the pieces of the table goods. All lengths in units of the world; `size` is the skeleton's own.

const HIP := 0.215  # the hips over a seat
const PALM := 0.095  # from the wrist to the middle of the hand
const DRINK := 3.4  # seconds
const BITE := 3.0

var seat := 0.45
var top := 0.78
var ahead := 0.33  # how far before the hips the hands lie on the table
var dice := 0.0  # 0..1: who they are
var size := 1.0

var air: Array[Vector3] = []  # the light about them, as Actor3D reads it

var _mug: MultiMeshInstance3D
var _loaf: MultiMeshInstance3D


func _ready() -> void:
	_mug = _thing("mug_full")
	if dice < 0.65:
		_loaf = _thing("bread")


## One piece as a set of one: that is how the things on the tables carry the light of their place (Pieces3D).
func _thing(id: String) -> MultiMeshInstance3D:
	var it := MultiMeshInstance3D.new()
	it.multimesh = MultiMesh.new()
	it.multimesh.transform_format = MultiMesh.TRANSFORM_3D
	it.multimesh.use_custom_data = true
	it.multimesh.mesh = Pieces3D.mesh_of(id)
	it.multimesh.instance_count = 1
	it.multimesh.set_instance_transform(0, Transform3D.IDENTITY)
	it.material_override = SetLibrary.piece_material("models_home")
	it.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	it.custom_aabb = AABB(Vector3.ONE * -0.4, Vector3.ONE * 0.8)
	it.multimesh.set_instance_custom_data(0, Pieces3D.pack(air) if air.size() == 6 else Color(0.22, 0.13, 0.07, 0.0))
	get_parent().add_child.call_deferred(it)
	return it


func light(cube: Array[Vector3]) -> void:
	air = cube.duplicate()
	for it: MultiMeshInstance3D in [_mug, _loaf]:
		if is_instance_valid(it):
			it.multimesh.set_instance_custom_data(0, Pieces3D.pack(cube))


func _exit_tree() -> void:
	for it: MultiMeshInstance3D in [_mug, _loaf]:
		if is_instance_valid(it):
			it.queue_free()


## 0 on the table, 1 at the mouth: up, a while there, down.
static func lift(t: float, long: float) -> float:
	return smoothstep(0.0, 0.30, t / long) * (1.0 - smoothstep(0.70, 1.0, t / long)) if t > 0.0 and t < long else 0.0


func _process_modification() -> void:
	var s := get_skeleton()
	var hips := bone("Hips")
	if hips < 0 or _mug == null or not s.is_visible_in_tree():
		return
	var t := Time.get_ticks_msec() / 1000.0 + dice * 97.0
	var round_ := 13.0 + dice * 7.0
	var u := fmod(t, round_)
	var up := lift(u - round_ * 0.35, DRINK)
	var bite := lift(u - round_ * 0.78, BITE) if _loaf != null else 0.0
	var talk := (1.0 - up) * (1.0 - bite) * smoothstep(0.15, 0.6, sin(t * 0.37 + dice * 5.0))
	var k := 1.0 / size
	var sway := sin(t * 0.8) * 0.5 + sin(t * 0.47 + 2.0) * 0.5

	s.set_bone_global_pose(hips, Transform3D(s.get_bone_global_rest(hips).basis, Vector3(0.0, (seat + HIP) * k, -0.03 * k)))
	var spine := bone("Spine")
	var leans := 9.0 + sway * 2.0 - up * 7.0 + bite * 3.0
	s.set_bone_global_pose(spine, Transform3D(Basis(Vector3.RIGHT, deg_to_rad(leans)) * Basis(Vector3.UP, sway * 0.06) * s.get_bone_global_rest(spine).basis, s.get_bone_global_pose(spine).origin))
	var head := bone("Head")
	var turned := (sin(t * 0.31 + dice * 11.0) * 0.55) * (1.0 - maxf(up, bite))  # (to the neighbours, and back)
	s.set_bone_pose_rotation(head, Quaternion(Vector3.UP, turned) * Quaternion(Vector3.RIGHT, 0.10 - up * 0.42 + talk * sin(t * 5.0) * 0.05) * s.get_bone_rest(head).basis.get_rotation_quaternion())
	var face := s.get_bone_global_pose(head)
	var mouth := face.origin + (face.basis.orthonormalized() * s.get_bone_global_rest(head).basis.orthonormalized().transposed()) * (Vector3(0.0, 0.055, 0.125) * k)

	# The mug: on the table before the right hand, or at the mouth, the rim tipped to it.
	var tip := up * up * 0.95
	var held := Basis(Vector3.RIGHT, -tip)
	var rest := Vector3(-0.17, top, ahead + 0.10) * k
	var drink := mouth - held * (Vector3(0.0, 0.165, -0.070) * k)
	var at := rest.lerp(drink, up) + Vector3(-0.05, 0.02, 0.06) * k * sin(up * PI)
	_mug.transform = Transform3D(held.rotated(held.y, 0.6 * (1.0 - up)).scaled(Vector3.ONE * k), at)
	hands.Right = at + held * (Vector3(-0.105, 0.075, -0.055) * k)
	# The left hand: flat on the table, about the loaf, or waving a little while they talk.
	var idle := Vector3(0.20, top + 0.045, ahead) * k
	var waves := Vector3(0.24 + sin(t * 3.1) * 0.05, top + 0.20 + sin(t * 4.3) * 0.05, ahead - 0.02) * k
	hands.Left = idle.lerp(waves, talk).lerp(mouth + Vector3(0.10, -0.075, 0.05) * k, bite)
	if _loaf != null:
		var on_table := Vector3(0.12, top, ahead + 0.13) * k
		var reach := smoothstep(0.0, 0.25, bite)
		_loaf.transform = Transform3D(Basis(Vector3.UP, 0.5 + bite).rotated(Vector3.RIGHT, -bite * 0.6).scaled(Vector3.ONE * k * 0.9), on_table.lerp(mouth + Vector3(0.012, -0.035, 0.045) * k, reach))
	for side: String in ["Left", "Right"]:
		var out := 1.0 if side == "Left" else -1.0
		var foot_at := Vector3(out * (0.13 + dice * 0.04), 0.104, (0.34 if side == "Left" else 0.20) + dice * 0.08) * k
		if seat > 0.6:  # (on a stool at the bar: the feet on its ring)
			foot_at = Vector3(out * 0.12, 0.34, 0.20) * k
		_limb(bone(side + "UpLeg"), bone(side + "Leg"), bone(side + "Foot"), foot_at, Vector3(out * 0.25, 1.0, 0.7), Vector3.RIGHT)
		var foot := bone(side + "Foot")
		s.set_bone_global_pose(foot, Transform3D(Basis(Vector3.UP, deg_to_rad(toe_out * out)) * s.get_bone_global_rest(foot).basis, s.get_bone_global_pose(foot).origin))
		var shoulder := bone(side + "Shoulder")
		s.set_bone_pose_rotation(shoulder, s.get_bone_rest(shoulder).basis.get_rotation_quaternion())
		_limb(bone(side + "Arm"), bone(side + "ForeArm"), bone(side + "Hand"), hands[side], Vector3(out * 0.85, -0.55, -0.45), Vector3(0, -out, 0))
	_hand("RightHand", Vector3.LEFT, held * Vector3(0.35, 0.0, 1.0), held * Vector3(1.0, 0.0, -0.35))
	_hand("LeftHand", Vector3.RIGHT, Vector3(-0.35, 0.1 + bite * 0.5, 1.0).lerp(Vector3(-0.8, 0.5, -0.1), bite), Vector3(-0.1, -1.0, 0.0).lerp(Vector3(-0.3, -0.2, -1.0), maxf(bite, talk * 0.4)))


## Turns a hand so that its fingers (`out` at rest, the palm down) point along `fingers` and its palm looks along `palm`.
func _hand(which: String, out: Vector3, fingers: Vector3, palm: Vector3) -> void:
	var s := get_skeleton()
	var b := bone(which)
	s.set_bone_global_pose(b, Transform3D(_aim(out, Vector3.DOWN, fingers.normalized(), palm.normalized()) * s.get_bone_global_rest(b).basis, s.get_bone_global_pose(b).origin))
