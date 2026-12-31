extends RefCounted
## World rebuild: what outlaws build round their fire (Pois.CAMP_LARGE, CAMP_SMALL, S5-16). Found by tests/run_tests.gd.

var runner: Object


func _init(the_runner: Object) -> void:
	runner = the_runner


func _check(cond: bool, msg: String) -> void:
	runner.call("_check", cond, msg)


func cases() -> Array:
	return [["world3d: camps: furnished only with the switch, the fire, tents, chest and bandits unchanged", same], ["world3d: camps: chest, tents and fire can be reached from outside", ways],
		["world3d: camps: a model for every thing in them", models],
		["world3d: camps: tents stand apart, each turned its own way", apart]]


## [camps without, the same with what they build].
func _camps() -> Array:
	var had := Pois.camps_on
	var out := []
	var gen := WorldCache.shared(31415, runner.get("_world_cfg"))
	var spec := {"small_chance": 0.5}
	for how: int in [0, 1]:
		Pois.camps_on = how
		var list: Array[Dictionary] = []
		for i in 24:
			var rng := RandomNumberGenerator.new()
			rng.seed = 100 + i
			var p := {"center": Vector2i(50, 60), "cells": {}, "props": [] as Array[Dictionary], "chests": [] as Array[Dictionary], "buildings": [] as Array[Dictionary]}
			gen.pois._layout_camp(p, rng, spec)
			p["dice"] = rng.state
			list.append(p)
		out.append(list)
	Pois.camps_on = had
	return out


func same() -> void:
	var both := _camps()
	var sizes := {}
	for i: int in both[0].size():
		var bare: Dictionary = both[0][i]
		var full: Dictionary = both[1][i]
		sizes[full.radius] = true
		_check(not bare.props.any(func(q: Dictionary) -> bool: return String(q.kind).begins_with("camp_")), "a camp is furnished though it is switched off")
		var what := func(p: Dictionary) -> Array: return p.props.slice(0, bare.props.size()).map(func(q: Dictionary) -> Array: return [q.kind, q.cell] if not String(q.kind).ends_with("tent") else ["tent"])
		_check(full.props.size() > bare.props.size() + 5 and what.call(full) == what.call(bare), "camp %d lost or changed what it had" % i)
		_check(full.dice == bare.dice and full.monster_list == bare.monster_list and full.chests == bare.chests and full.rect == bare.rect, "camp %d: other dice, bandits, chest or size" % i)
		var taken := {}
		for q: Dictionary in full.props:
			if q.kind != "camp_pot":  # (it hangs over the fire)
				_check(not taken.has(q.cell), "camp %d: two things on %s" % [i, q.cell])
				taken[q.cell] = true
	_check(sizes.size() == 2, "only one size of camp was looked at")


func ways() -> void:
	for p: Dictionary in _camps()[1]:
		var r: Rect2i = p.rect.grow(1)
		var seen := {r.position: true}
		var todo: Array[Vector2i] = [r.position]
		while not todo.is_empty():
			var c: Vector2i = todo.pop_back()
			for d: Vector2i in [Vector2i.UP, Vector2i.DOWN, Vector2i.LEFT, Vector2i.RIGHT]:
				if r.has_point(c + d) and not seen.has(c + d) and int(p.cells.get(c + d, WorldGenerator.Tile.GRASS)) != WorldGenerator.Tile.BUILDING:
					seen[c + d] = true
					todo.append(c + d)
		for q: Dictionary in p.props:
			if q.kind in ["chest", "campfire"]:
				_check([Vector2i.UP, Vector2i.DOWN, Vector2i.LEFT, Vector2i.RIGHT].any(func(d: Vector2i) -> bool: return seen.has(q.cell + d)), "no way to the %s" % q.kind)
		var front: Dictionary = {"tent_SE": Vector2i(2, 0), "tent_SW": Vector2i(0, 2)}
		for t: Dictionary in p.camp_kit.tents:
			var at: Vector2i = t.rect.position + front[t.kind]
			_check(seen.has(at) or seen.has(at + Vector2i(1, 0) * int(t.kind == "tent_SW") + Vector2i(0, 1) * int(t.kind == "tent_SE")), "no way into the %s of a camp of radius %d" % [t.kind, p.radius])


func models() -> void:
	var props: Dictionary = PieceLayer.cfg().props
	for p: Dictionary in _camps()[1]:
		for q: Dictionary in p.props:
			_check(props.has(q.kind) or q.kind == "chest", "no model for %s" % q.kind)


## The owner, 30 December: "Tents overlapping, all facing same way."
func apart() -> void:
	for p: Dictionary in _camps()[1]:
		var list: Array = p.props.filter(func(q: Dictionary) -> bool: return q.kind == "camp_tent")
		_check(list.size() == p.camp_kit.tents.size(), "%d tents are drawn of %d" % [list.size(), p.camp_kit.tents.size()])
		for i in list.size():
			for j in i:
				var way: Vector2 = Vector2(list[i].cell - list[j].cell)
				_check(absf(way.x - way.y) * 0.7071 > 2.9, "one tent hides behind the other: %s" % way)  # (across the screen)
				_check(absf(angle_difference(deg_to_rad(list[i].turn), deg_to_rad(list[j].turn))) > 0.9, "two tents look the same way")
