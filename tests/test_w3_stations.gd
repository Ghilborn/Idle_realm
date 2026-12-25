extends RefCounted
## World rebuild, S2-42: smithies of layout version 9 have bellows, trough, coal and swords in their places, older worlds keep their rooms, and
## what the smithy and the store hang up stands in nobody's way. The runner finds cases() by itself.

const EXTRA := ["bellows", "quench_trough", "ore_bin"]
const SIDES: Array[String] = ["S", "E", "N", "W"]
## Hash of all smithies and stores of _rooms() as they were before version 9 had extras, versions 5 and 8.
const BEFORE := {7: 3427765408, 9: 1295218949}

var runner: Object


func _init(the_runner: Object) -> void:
	runner = the_runner


func cases() -> Array:
	return [
		["world3d: old smithies stay as they were", old_rooms],
		["world3d: a new smithy has its things in place", new_smithies],
		["world3d: a ladder at the shelves", ladder],
	]


func _check(cond: bool, msg: String) -> void:
	runner.call("_check", cond, msg)


## Smithies and stores of all sides and sizes, as a town asks for them.
func _rooms(world: int, type: String) -> Array:
	var out: Array = []
	for k in 12:
		var side := SIDES[k % 4]
		var b := KitHouse.sample(type, side, Vector2i(100, 100), world * 100 + k, "timber", Vector2i(8 + k % 5, 7 + (k / 3) % 4), 1 + (k / 6) % 2)
		out.append(InteriorLayout.generate({"id": b.sid, "type": type, "rect": b.rect, "door": b.door, "facing": side, "stories": b.stories}, hash([world, k])))
	return out


func old_rooms() -> void:
	var was := BuildingShape.layout_version
	for world: int in BEFORE:
		var all: Array = []
		for v in [5, 8]:
			BuildingShape.set_layout_version(v)
			for type: String in ["blacksmith", "general_store"]:
				for lay: Dictionary in _rooms(world, type):
					all.append([lay.floors, lay.seats, lay.beds, lay.workstations, lay.npc_anchors])
		_check(hash(all) == BEFORE[world], "rooms of older worlds came out differently: seed %d gives %d" % [world, hash(all)])
	BuildingShape.set_layout_version(was)


## Cells one can walk to from the street door on the ground floor.
func _reach(f: Dictionary, blocked: Dictionary) -> Dictionary:
	var room_of := {}
	var gates := {}
	for r: Dictionary in f.rooms:
		for c: Vector2i in r.cells:
			room_of[c] = r.id
	for d: Dictionary in f.doors:
		gates[[d.cell, d.to]] = true
		gates[[d.to, d.cell]] = true
	var start: Vector2i = f.doors[0].to
	var steps := {start: 0}
	var todo: Array[Vector2i] = [start]
	while not todo.is_empty():
		var c: Vector2i = todo.pop_front()
		for d in InteriorLayout.DIRS:
			var o := c + d
			if not steps.has(o) and room_of.has(o) and not blocked.has(o) and (room_of[o] == room_of[c] or gates.has([c, o])):
				steps[o] = steps[c] + 1
				todo.append(o)
	return steps


func _blocked(f: Dictionary, without: Array) -> Dictionary:
	var out := {}
	for s: Dictionary in f.stairs:
		for c: Vector2i in s.cells:
			out[c] = true
	for p: Dictionary in f.furniture:
		if p.blocks and not without.has(p.id):
			for x in p.size.x:
				for y in p.size.y:
					out[p.cell + Vector2i(x, y)] = true
	return out


func new_smithies() -> void:
	var was := BuildingShape.layout_version
	BuildingShape.set_layout_version(9)
	var many := {}
	var n := 0
	for world in [7, 9, 1, 2, 3, 4, 5, 6, 8, 12]:
		var all := _rooms(world, "blacksmith")
		for k in all.size():
			var f: Dictionary = all[k].floors[0]
			var name_ := "seed %d, smithy %d" % [world, k]
			n += 1
			var at := {}
			for p: Dictionary in f.furniture:
				if p.tag in ["forge", "anvil", "smelter"]:
					at[p.tag] = p
			_check(at.size() == 3, name_ + " lacks a station")
			var extra: Array = f.furniture.filter(func(p: Dictionary) -> bool: return p.tag in EXTRA)
			var ids: Array = extra.map(func(p: Dictionary) -> int: return p.id)
			var before := _reach(f, _blocked(f, ids))
			var after := _reach(f, _blocked(f, []))
			for p: Dictionary in f.furniture:
				if p.blocks and p.use_cell != InteriorLayout.NONE:
					_check(after.has(p.use_cell), "%s: nobody gets to the %s" % [name_, p.tag])
					if not p.tag in EXTRA and before.has(p.use_cell) and after.has(p.use_cell):
						_check(after[p.use_cell] <= before[p.use_cell] + 1, "%s: a long way round to the %s" % [name_, p.tag])
			for p: Dictionary in extra:
				many[p.tag] = int(many.get(p.tag, 0)) + 1
				_check(p.use_cell != InteriorLayout.NONE, "%s: nobody gets to the %s" % [name_, p.tag])
				var r := Rect2i(p.cell, p.size)
				if p.tag == "bellows":
					_check(p.facing == at.forge.facing and Rect2i(at.forge.cell, at.forge.size).grow(1).intersects(r), name_ + ": the bellows stand away from the forge")
				if p.tag == "quench_trough":
					var off: Vector2i = at.anvil.cell - p.cell
					_check(absi(off.x) + absi(off.y) <= 2, name_ + ": the trough is too far from the anvil")
				var back: Vector2i = p.cell - InteriorLayout.DIRS[InteriorLayout.DIR_NAMES.find(p.facing)]
				_check(p.has("loose") or not f.rooms.any(func(q: Dictionary) -> bool: return q.id == p.room and q.cells.has(back)), "%s: the %s has no wall behind it" % [name_, p.tag])
	print("     extras in %d smithies: %s" % [n, many])
	for tag: String in EXTRA:
		_check(int(many.get(tag, 0)) >= n * 0.75, "only %d of %d smithies have the %s" % [many.get(tag, 0), n, tag])
	BuildingShape.set_layout_version(was)


## The ladder leans inside the shelves' own cells and there is one in a room at most.
func ladder() -> void:
	var seen := 0
	for k in 8:
		var b := KitHouse.sample("general_store", SIDES[k % 4], Vector2i(100, 100), 40 + k, "timber", Vector2i(10, 8))
		var out := {}
		var m := KitHouse.Made.new()
		KitHouse.warm()
		var f: Dictionary = Interiors.layout_of(b).floors[0]
		for p: Dictionary in f.furniture:
			if p.tag == "shelf":
				KitHouse._furnish(out, m, p, b.rect.position, "x", 0.0, {}, 0, "general_store/shop_floor")
		var hung: Array = out.get("x", []).filter(func(q: Dictionary) -> bool: return q.id == "on_shelves")
		for q: Dictionary in hung:
			var at := Vector2i(floori(q.at.origin.x), floori(q.at.origin.z)) + (b.rect.position as Vector2i)
			_check(f.furniture.any(func(p: Dictionary) -> bool: return p.tag == "shelf" and Rect2i(p.cell, p.size).has_point(at)), "store %d: the rail is not on a shelf" % k)
		var by_mesh: Array = hung.filter(func(q: Dictionary) -> bool: return q.mesh == "sn_ladder")
		_check(by_mesh.size() == m.laddered.size(), "store %d: %d ladders in %d rooms with long shelves" % [k, by_mesh.size(), m.laddered.size()])
		seen += by_mesh.size()
	_check(seen > 0, "no store has a ladder")
