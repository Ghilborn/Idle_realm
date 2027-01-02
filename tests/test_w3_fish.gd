extends RefCounted
## The fish that swim in the waters (FishLife, FishLayer, data/world3d/fish.json).


var runner: Object


func _init(the_runner: Object) -> void:
	runner = the_runner


func cases() -> Array:
	return [["world3d: every fish has a body and a water", _say.bind(_bodies)], ["world3d: fish keep to deep enough water and flee", _say.bind(_life)], ["world3d: fish hold against the current", _say.bind(_current)]]


func _say(what: Callable) -> void:
	var wrong: String = what.call()
	runner.call("_check", wrong == "", wrong)


func _bodies() -> String:
	var a := FishLife.about()
	for kind: String in ["river", "lake", "oasis", "marsh"]:  # (the sea waits for the owner's yes)
		if not a.waters.has(kind):
			return "no fish in " + kind
		var ids: Array = Fishing.data().kinds[kind].fish.map(func(f: Dictionary) -> String: return f.id)
		for id: String in ids:
			if not a.species.has(id) or not a.waters[kind].kinds.has(id):
				return "%s is missing from %s" % [id, kind]
			var light := FishLayer.mesh_of(id)
			if light == null:
				return "no body for " + id
			var n: int = (light.surface_get_arrays(0)[Mesh.ARRAY_INDEX] as PackedInt32Array).size() / 3
			if n * 3 > FishLayer.CORNERS:
				return "%s has %d triangles" % [id, n]
			for small: String in ["", "_small"]:
				if not ResourceLoader.exists("res://assets/world3d/fish/items/%s%s.png" % [id, small]):
					return "no picture of a caught " + id
			if absf(light.get_aabb().size.z - 1.0) > 0.03:
				return "%s is %.2f long, not 1" % [id, light.get_aabb().size.z]
	for water: String in a.waters:
		for id: String in a.waters[water].kinds:
			if not a.species.has(id):
				return "nothing known of " + id
	return ""


## A round lake of 9 cells, 0.9 deep in the middle, with a stone in it.
func _lake(p: Vector2) -> Array:
	var deep := 0.9 * (1.0 - p.length() / 9.0)
	return [] if deep < 0.12 else [0.0, deep, Vector2.ZERO, "lake"]


func _life() -> String:
	var l := FishLife.new()
	l.rng.seed = 5
	l.sound = _lake
	l.in_the_way = func(p: Vector2) -> bool: return p.distance_to(Vector2(3, 3)) < 0.8
	var t := Time.get_ticks_usec()
	for i in 1200:
		l.step(1.0 / 20.0, Vector2.ZERO, [])
		for f in l.fish:
			var w := l.water_at(f.at)
			if w.is_empty():
				return "a %s swims on land at %s" % [f.kind, f.at]
			if f.leap <= 0.0 and f.up > float(w[0]) - 0.02 or f.up < float(w[0]) - float(w[1]) - 0.05:
				return "a %s swims at %.2f in water from %.2f down %.2f" % [f.kind, f.up, w[0], w[1]]
	print("    fish: %.3f ms a step" % ((Time.get_ticks_usec() - t) / 1200000.0))
	var sum := 0
	for seed_ in 40:  # how many there are at a place: never more than six, often two or three
		var m := FishLife.new()
		m.rng.seed = seed_
		m.sound = _lake
		for i in 60:
			m.step(0.1, Vector2.ZERO, [])
			if m.fish.size() > 6:
				return "%d fish in view" % m.fish.size()
		sum += m.fish.size()
	if sum < 40 * 2 or sum > 40 * 4:
		return "%.1f fish at a place on average" % (sum / 40.0)
	for edge: Vector2 in [Vector2(8.4, 0), Vector2(0, 29)]:  # a phone's picture ends here (across it, up and down it): inside it none may vanish
		if FishLife.off_picture(Vector2(edge.x + edge.y, edge.y - edge.x) * 0.7071) > 1.25:
			return "fish vanish inside the picture"
	var f := l.fish[0]
	f.leap = 0.001  # it jumps and comes down in the water
	f.fly = 2.5
	f.speed = 0.3
	var top := -INF
	for i in 40:
		l.step(1.0 / 20.0, Vector2.ZERO, [])
		top = maxf(top, f.up)
	if top < 0.05 or f.leap > 0.0 or f.up > -0.02:
		return "its leap goes wrong: up to %.2f, then %.2f" % [top, f.up]
	var from := f.at + Vector2(0.6, 0.0)
	for i in 30:
		l.step(1.0 / 20.0, Vector2.ZERO, [[from, 2.6, 1.0]])
	if f.at.distance_to(from) < 1.6 and not f.gone:
		return "it does not flee: %.2f" % f.at.distance_to(from)
	return ""


func _current() -> String:
	var l := FishLife.new()
	l.rng.seed = 8
	l.sound = func(p: Vector2) -> Array: return [0.0, 0.7, Vector2(0.0, 0.5), "river"] if absf(p.x) < 4.0 else []
	for i in 400:
		l.step(1.0 / 20.0, Vector2.ZERO, [])
	var ids := l.fish.duplicate()
	var was := ids.map(func(f: FishLife.Fish) -> Vector2: return f.at)
	var up := 0
	for i in 200:
		l.step(1.0 / 20.0, Vector2.ZERO, [])
	for i in ids.size():
		if ids[i].at.distance_to(was[i]) > 4.5:
			return "the river takes a %s along: %.1f" % [ids[i].kind, ids[i].at.distance_to(was[i])]
		up += int(Vector2.from_angle(ids[i].head).dot(Vector2(0, -1)) > 0.0)
	if ids.is_empty() or up < ids.size() * 0.75:
		return "%d of %d look up the river" % [up, ids.size()]
	return ""
