class_name HeroGait
extends SkeletonModifier3D
## Fits the hero's steps to the ground covered, so that a planted foot stays where it was put. The run is a sprint and the
## game's hero jogs: pace() shares the difference between slower and shorter steps, and this modifier shortens them (each
## ball of the foot is drawn in towards the body and the leg bent to reach it). Tuned in data/hero.json `gait`.

## The gait whose legs a clip moves (the angler walks about with the run's legs).
const LEGS := {"walk": "walk", "run": "run", "fish_carry": "run"}
const EASE := 8.0  # how fast the step's length changes (1/s), in step with the clips' blending

var stride := 1.0  # step length wanted, of the clip's own
var _now := 1.0


static var _data := {}


static func data() -> Dictionary:
	if _data.is_empty():
		_data = GameData.load_json("res://data/hero.json")["gait"]
	return _data


## "walk" or "run" for someone covering `speed` tiles a second on foot.
static func kind_for(speed: float) -> String:
	return "run" if speed >= float(data()["run_from"]) else "walk"


## [clip pace, step length] for `kind` at `speed` tiles a second, by a figure drawn at `size`. [1, 1] for anything but a gait.
static func pace(kind: String, female: bool, speed: float, size: float) -> Vector2:
	if not LEGS.has(kind) or speed <= 0.0:
		return Vector2.ONE
	var g: Dictionary = data()[LEGS[kind]]
	var share := speed / (float(g["speed_f" if female else "speed_m"]) * size)
	if share >= 1.0:
		return Vector2(share, 1.0)
	var rate := pow(share, float(g["cadence"]))
	return Vector2(rate, share / rate)


func step(delta: float) -> void:
	_now = move_toward(_now, stride, EASE * delta)
	active = _now < 0.999


## Goes straight to the wanted step (pictures and tests).
func settle() -> void:
	_now = stride
	active = _now < 0.999


static func bone(s: Skeleton3D, bone_name: String) -> int:
	var i := s.find_bone("mixamorig_" + bone_name)
	return i if i >= 0 else s.find_bone("mixamorig:" + bone_name)


func _process_modification() -> void:
	shorten(get_skeleton(), _now)


## Draws the steps of the pose in to `share` of their length.
static func shorten(s: Skeleton3D, share: float) -> void:
	var hips := bone(s, "Hips")
	if hips < 0:
		return
	var middle := s.get_bone_global_rest(hips).origin.z
	for side: String in ["Left", "Right"]:
		var up := bone(s, side + "UpLeg")
		var low := bone(s, side + "Leg")
		var foot := bone(s, side + "Foot")
		var toe := bone(s, side + "ToeBase")
		if mini(mini(up, low), mini(foot, toe)) < 0:
			return
		var hip := s.get_bone_global_pose(up)
		var knee := s.get_bone_global_pose(low)
		var ankle := s.get_bone_global_pose(foot)
		var ball := s.get_bone_global_pose(toe).origin
		var floor_y := s.get_bone_global_rest(toe).origin.y
		var target := ankle.origin + drawn_in(ball, middle, floor_y, share) - ball
		var l1 := hip.origin.distance_to(knee.origin)
		var l2 := knee.origin.distance_to(ankle.origin)
		var line := (ankle.origin - hip.origin).normalized()
		var pole := (knee.origin - hip.origin).slide(line) + Vector3(0.0, 0.0, 0.02)
		var bent := RiderPose.bend(hip.origin, target, pole, l1, l2)
		var reach := hip.origin + (target - hip.origin).limit_length((l1 + l2) * 0.999)
		s.set_bone_global_pose(up, Transform3D(_swing(knee.origin - hip.origin, bent - hip.origin) * hip.basis, hip.origin))
		s.set_bone_global_pose(low, Transform3D(_swing(ankle.origin - knee.origin, reach - bent) * knee.basis, bent))
		s.set_bone_global_pose(foot, Transform3D(ankle.basis, reach))


## Where the ball of a foot goes in a step of `share` the length: in towards the body's `middle`, and lifted less.
static func drawn_in(ball: Vector3, middle: float, floor_y: float, share: float) -> Vector3:
	var y := floor_y + (ball.y - floor_y) * lerpf(1.0, share, 0.7) if ball.y > floor_y else ball.y
	return Vector3(ball.x, y, middle + (ball.z - middle) * share)


static func _swing(from: Vector3, to: Vector3) -> Basis:
	return Basis(Quaternion(from.normalized(), to.normalized()))
