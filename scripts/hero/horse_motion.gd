class_name HorseMotion
extends RefCounted
## How a horse carries itself (logic only, Horse3D puts it on the bones): the body comes round to a new facing over a moment,
## the neck and head lead it into the turn, the whole horse leans in at speed, and the tail swings like hair: each strand's
## joints follow the one above on springs, so it trails, swings out of a turn and settles late. Angles in radians, positive
## to the horse's left (tail `side` positive to its right, the outside of a left turn). Numbers: data/horses.json "model".

const STRANDS := 4
const JOINTS := 5

var yaw := 0.0  # where the body faces now
var target := 0.0
var rate := 0.0  # turn rate, radians a second (smoothed)
var bend := 0.0  # how far the neck and head are turned into the turn
var roll := 0.0  # lean, about the forward axis
var time := 0.0
var side := PackedFloat32Array()  # tail, [strand * JOINTS + joint]
var lift := PackedFloat32Array()
var _side_v := PackedFloat32Array()
var _lift_v := PackedFloat32Array()
var _aimed := false


func _init() -> void:
	side.resize(STRANDS * JOINTS)
	lift.resize(STRANDS * JOINTS)
	_side_v.resize(STRANDS * JOINTS)
	_lift_v.resize(STRANDS * JOINTS)


## Turn to face `to`. The first time, it simply faces there.
func aim(to: float) -> void:
	target = to
	if not _aimed:
		_aimed = true
		yaw = to


## `pace`: 0 standing, about 0.35 walking, 1 running.
func step(delta: float, pace: float, turning: Dictionary, tail: Dictionary) -> void:
	var dt := clampf(delta, 0.0, 0.05)
	if dt <= 0.0:
		return
	time += dt
	var left := angle_difference(yaw, target)
	var turned := left * (1.0 - exp(-float(turning["follow"]) * dt))
	yaw = wrapf(yaw + turned, -PI, PI)
	rate = lerpf(rate, turned / dt, 1.0 - exp(-10.0 * dt))
	var max_head := deg_to_rad(float(turning["max_head_deg"]))
	var want := clampf(left * float(turning["head_lead"]) + rate * float(turning["head_rate"]), -max_head, max_head)
	bend = lerpf(bend, want, 1.0 - exp(-float(turning["head_speed"]) * dt))
	var max_lean := deg_to_rad(float(turning["max_lean_deg"]))
	var lean := clampf(-rate * float(turning["lean_per_rate"]) * pace, -max_lean, max_lean)
	roll = lerpf(roll, lean, 1.0 - exp(-6.0 * dt))

	var max_swing := deg_to_rad(float(tail["max_swing_deg"]))
	var swing := clampf(rate * float(tail["swing_per_rate"]), -max_swing, max_swing)
	var stream := deg_to_rad(float(tail["stream_deg"])) * pace
	var flutter := deg_to_rad(float(tail["flutter_deg"])) * (0.15 + pace)
	var beat := time * float(tail["flutter_speed"]) * (0.3 + 0.7 * pace)
	for s in STRANDS:
		var stiff := float(tail["stiffness"]) * (1.0 - 0.14 * s)  # (strands differ, so the hair parts and closes)
		var damp := float(tail["damping"])
		for j in JOINTS:
			var i := s * JOINTS + j
			var wave := beat - 0.9 * j + 1.7 * s
			var want_side := swing + flutter * sin(wave) if j == 0 else side[i - 1]
			var want_lift := stream * (1.0 + 0.12 * s) + flutter * 0.7 * cos(wave * 1.3) if j == 0 else lift[i - 1]
			_side_v[i] += (stiff * (want_side - side[i]) - damp * _side_v[i]) * dt
			_lift_v[i] += (stiff * (want_lift - lift[i]) - damp * _lift_v[i]) * dt
			side[i] += _side_v[i] * dt
			lift[i] += _lift_v[i] * dt
