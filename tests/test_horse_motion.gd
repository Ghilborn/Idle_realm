extends RefCounted
## Horse turning and tail (HorseMotion), numbers from data/horses.json.

var _t: Variant


func _init(runner: Variant) -> void:
	_t = runner


func all() -> void:
	var m: Dictionary = Horses.data()["model"]
	var h := HorseMotion.new()
	h.aim(0.0)
	for i in 30:
		h.step(1.0 / 30.0, 1.0, m["turning"], m["tail"])
	h.aim(PI / 2.0)  # a quarter turn to the left, at a run
	for i in 4:
		h.step(1.0 / 30.0, 1.0, m["turning"], m["tail"])
	_t._check(h.yaw > 0.0 and h.yaw < PI / 2.0, "horse turning: the body takes a moment to come round (%.2f)" % h.yaw)
	_t._check(h.bend > deg_to_rad(10.0), "horse turning: the head turns into the turn (%.2f)" % h.bend)
	_t._check(h.roll < 0.0, "horse turning: it leans into the turn (%.2f)" % h.roll)
	_t._check(h.side[0] > h.side[HorseMotion.JOINTS - 1], "horse turning: the tail's tip trails its root (%.2f, %.2f)" % [h.side[0], h.side[HorseMotion.JOINTS - 1]])
	var far := 0.0
	for i in 300:
		h.step(1.0 / 30.0, 0.0, m["turning"], m["tail"])
		far = maxf(far, absf(h.side[HorseMotion.JOINTS - 1]))
	_t._check(absf(angle_difference(h.yaw, PI / 2.0)) < 0.01 and absf(h.bend) < 0.02 and absf(h.roll) < 0.01, "horse turning: standing again it is straight")
	_t._check(far < 2.0 and absf(h.side[0]) < 0.1, "horse turning: the tail settles (%.2f)" % far)
