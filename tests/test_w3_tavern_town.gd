extends RefCounted
## World rebuild: the approved tavern stands in the towns of today when the 3D view is on (SetCatalogue.place_in). Run from
## tests/run_tests.gd (cases() lists the tests).

var runner: Object


func _init(the_runner: Object) -> void:
	runner = the_runner


func cases() -> Array:
	return [
		["world3d: the town's tavern is the finished one, and people and patrons find their way in it", in_town],
		["world3d: without the 3D view the town keeps its own tavern", without],
	]


func _check(cond: bool, msg: String) -> void:
	runner.call("_check", cond, msg)


func _town(seed_value: int, how: int) -> SettlementTown:
	var g := WorldCache.shared(seed_value, runner.get("_world_cfg"))
	SetCatalogue.put_in_towns(how)
	var size := SettlementLayout.site_size_for("city", GameData.load_json(Settlement.LAYOUT_DATA_PATH))
	var t := SettlementTown.new(Settlement.new(SettlementLayout.restore(g.home_layout), -size / 2), "Test", false, hash([seed_value, "city_people"]), false, g.home_relief)
	SetCatalogue.put_in_towns(-1)
	return t


func _free(t: SettlementTown, c: Vector2i) -> bool:
	return not t.kind_at(c) in [SettlementTown.Kind.BUILDING, SettlementTown.Kind.PROP, SettlementTown.Kind.WALL, SettlementTown.Kind.WATER, SettlementTown.Kind.ROCK]


func _tavern(t: SettlementTown) -> Dictionary:
	for b: Dictionary in t.buildings:
		if b.type == "tavern":
			return b
	return {}


func in_town() -> void:
	for s: int in [7, 9]:
		var t := _town(s, 1)
		var b := _tavern(t)
		_check(String(b.get("set", "")) == "tavern_hearth", "world %d: the tavern is %s" % [s, b.get("set", "from the kit")])
		if not b.has("set"):
			continue
		var r: Rect2i = b.rect
		_check(r.size == SetCatalogue.rect_for("tavern_hearth", b.door_side), "world %d: %s for a set" % [s, r])
		for o: Dictionary in t.buildings:
			_check(o == b or not (o.rect as Rect2i).grow(1).intersects(r), "world %d: it touches the %s" % [s, o.type])
		for p: Dictionary in t.props:
			_check(not r.has_point(p.cell) or (b.interior as Rect2i).has_point(p.cell), "world %d: a %s in its walls" % [s, p.kind])
		_check((b.seats as Array).size() > 30, "world %d: %d seats" % [s, (b.seats as Array).size()])
		_check(_free(t, b.door_front) and _free(t, b.door) and _free(t, b.inside), "world %d: no way in at %s" % [s, b.door])
		_check(not _free(t, r.position), "world %d: one can walk through its walls" % s)
		# From the door every seat is reached on foot.
		var seen := {b.inside: true}
		var queue: Array[Vector2i] = [b.inside]
		while not queue.is_empty():
			var c: Vector2i = queue.pop_back()
			for d: Vector2i in SettlementLayout.DIRS:
				if r.has_point(c + d) and not seen.has(c + d) and _free(t, c + d):
					seen[c + d] = true
					queue.append(c + d)
		var lost := 0
		for q: Dictionary in b.seats:
			var at: Vector2i = q.get("from", q.cell)
			lost += int(not (seen.has(at) or SettlementLayout.DIRS.any(func(d: Vector2i) -> bool: return seen.has(at + d))))
		_check(lost == 0, "world %d: %d of %d seats cannot be reached" % [s, lost, (b.seats as Array).size()])
		var staff := t.npc_specs.filter(func(n: Dictionary) -> bool: return r.has_point(n.get("home", Vector2i.ZERO)) or (n.get("routine", {}) as Dictionary).get("work", []).any(func(c: Vector2i) -> bool: return r.has_point(c)))
		_check(not staff.is_empty(), "world %d: nobody works in the tavern" % s)
		for n: Dictionary in staff:
			for c: Vector2i in (n.routine as Dictionary).get("work", []):
				_check(not r.has_point(c) or seen.has(c), "world %d: %s cannot reach %s" % [s, n.name, c])


func without() -> void:
	var b := _tavern(_town(7, 0))
	_check(not b.has("set"), "a finished tavern without the 3D view")
