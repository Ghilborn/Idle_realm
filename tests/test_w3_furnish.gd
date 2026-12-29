extends RefCounted
## World rebuild: how a room is furnished from layout version 9 on (S3-37): InteriorLayout._compose_room, Furnish. Found by tests/run_tests.gd.

const WORLDS := [7, 9]
const TYPES := {"house": "hearth", "general_store": "counter", "blacksmith": "forge"}  # what holds the light
const BEFORE := {7: 4254606516, 9: 2784420147}  # all rooms of these cities in layout version 8, taken before S3-37
const DICE := 10

var runner: Object


func _init(the_runner: Object) -> void:
	runner = the_runner


func _check(cond: bool, msg: String) -> void:
	runner.call("_check", cond, msg)


func cases() -> Array:
	return [["world3d: homes show who lives in them, and neighbours differ", ways], ["world3d: older worlds keep their rooms", unchanged], ["world3d: a composed room has its light, its corners and its ways", composed], ["world3d: clutter is only seen", clutter], ["world3d: an opened house leaves out what nobody sees", unseen], ["world3d: older worlds keep their lamps", lamps], ["world3d: a new smithy of any shape has its three stations", smithies]]


func _at(version: int, what: Callable) -> void:
	var was := BuildingShape.layout_version
	BuildingShape.set_layout_version(version)
	for s: int in WORLDS:
		what.call(s, WorldCache.shared(s, GameData.load_json("res://data/world_gen.json")).town.buildings)
	BuildingShape.set_layout_version(was)


func unchanged() -> void:
	_at(8, func(s: int, all: Array) -> void:
		var out := []
		for b: Dictionary in all:
			if Interiors.handles(b):
				var l := Interiors.layout_of(b).duplicate(true)
				l.erase("ms")
				out.append(hash(var_to_str(l)))
		_check(hash(out) == BEFORE[s], "the rooms of world %d changed: %d" % [s, hash(out)]))


func ways() -> void:
	_at(9, func(s: int, all: Array) -> void:
		var told := 0
		var asked := 0
		var kinds := {}
		for b: Dictionary in all.filter(func(q: Dictionary) -> bool: return q.type == "house" and not q.get("plot", false) and Interiors.handles(q)):
			var lay := Interiors.layout_of(b)
			var way := String(lay.get("way", ""))
			kinds[way] = true
			var signs: Array = []
			for w: Dictionary in InteriorLayout.furnish_plan("house").ways:
				if w.way == way:
					signs = w.get("signs", [])
			if signs.is_empty():
				continue
			asked += 1
			told += int((lay.floors as Array).any(func(f: Dictionary) -> bool: return (f.furniture as Array).any(func(q: Dictionary) -> bool: return q.tag in signs)))
		_check(kinds.size() >= 6, "world %d has only these households: %s" % [s, kinds.keys()])
		_check(told * 10 >= asked * 8, "world %d: only %d of %d homes show who lives there" % [s, told, asked]))


func composed() -> void:
	var sum := {"houses": 0, "corners": 0, "bare": 0, "problems": 0}
	_at(9, func(s: int, all: Array) -> void:
		for type: String in TYPES:
			var some := all.filter(func(b: Dictionary) -> bool: return b.type == type and not b.get("plot", false) and Interiors.handles(b))
			for k in DICE:
				if some.is_empty():
					continue
				var b: Dictionary = (some[k % some.size()] as Dictionary).duplicate()
				b["sid"] = int(b.sid) + 1000 * k  # (other dice)
				_one(b, "%s %d/%d" % [type, s, k], TYPES[type], sum))
	print("    composed rooms: ", sum)
	_check(sum.houses >= 50, "only %d buildings looked at" % sum.houses)
	_check(sum.bare * 10 <= sum.corners, "%d of %d corners are bare" % [sum.bare, sum.corners])
	_check(int(sum.get("before_fire", 0)) * 20 <= sum.houses, "%d beds stand before the fire" % sum.get("before_fire", 0))
	_check(sum.problems * 20 <= sum.houses, "%d of %d buildings lack something" % [sum.problems, sum.houses])


func _one(b: Dictionary, name_: String, light: String, sum: Dictionary) -> void:
	var lay := Interiors.layout_of(b)
	sum.houses += 1
	if not (lay.problems as Array).is_empty():
		sum.problems += 1
		print("    ", name_, " ", lay.problems)
	var lights := 0
	for level in (lay.floors as Array).size():
		var f: Dictionary = lay.floors[level]
		var room_of := {}
		var gates := {}
		var open_ := {}  # cells that must stay open: doors, stairs
		var full := {}
		var solid := {}
		for r: Dictionary in f.rooms:
			for c: Vector2i in r.cells:
				room_of[c] = r.id
			open_[r.entry] = true
		for d: Dictionary in f.doors:
			gates[[d.cell, d.to]] = true
			gates[[d.to, d.cell]] = true
			open_[d.cell] = true
			open_[d.to] = true
		for st: Dictionary in f.stairs:
			for c: Vector2i in st.cells:
				full[c] = true
				solid[c] = true
		for p: Dictionary in f.furniture:
			lights += 1 if p.tag == light else 0
			for c: Vector2i in Interiors.piece_cells(p):
				full[c] = true
				if Interiors.blocks(p):
					_check(not solid.has(c), "%s: two things on %s" % [name_, c])
					solid[c] = true
		for r: Dictionary in f.rooms:
			var R := Rect2i(r.cells[0], Vector2i.ONE)
			for c: Vector2i in r.cells:
				R = R.merge(Rect2i(c, Vector2i.ONE))
			for c: Vector2i in [R.position, Vector2i(R.end.x - 1, R.position.y), Vector2i(R.position.x, R.end.y - 1)]:
				if room_of.get(c, -1) != r.id:
					continue
				var near := [c, c + Vector2i.UP, c + Vector2i.LEFT, c + Vector2i.RIGHT, c + Vector2i.DOWN]
				if near.any(func(o: Vector2i) -> bool: return open_.has(o)):
					continue  # (a door by it: the way comes first)
				sum.corners += 1
				sum.bare += 0 if full.has(c) or full.has(c + Vector2i.UP) or full.has(c + Vector2i.LEFT) else 1
		var stair: Dictionary = {} if (lay.floors[0].stairs as Array).is_empty() else lay.floors[0].stairs[0]
		var start: Vector2i = b.inside if level == 0 else stair.get("landing_in", stair.get("landing", b.inside))
		var seen := {start: true}
		var todo: Array[Vector2i] = [start]
		while not todo.is_empty():
			var c: Vector2i = todo.pop_back()
			for d in Interiors.DIRS:
				var o: Vector2i = c + d
				if not seen.has(o) and room_of.has(o) and not solid.has(o) and (room_of[o] == room_of.get(c) or gates.has([c, o])):
					seen[o] = true
					todo.append(o)
		for p: Dictionary in f.furniture:
			if p.role_anchor in ["seat", "bed", "workstation", "counter"]:
				_check(Interiors.piece_cells(p).any(func(c: Vector2i) -> bool: return seen.has(c) or Interiors.DIRS.any(func(d: Vector2i) -> bool: return seen.has(c + d) and room_of.get(c + d) == p.room)), "%s: nobody gets to the %s at %s" % [name_, p.tag, p.cell])
		for r: Dictionary in f.rooms:
			_check((r.cells as Array).any(func(c: Vector2i) -> bool: return seen.has(c)), "%s: nobody gets into the %s" % [name_, r.type])
	if b.type == "blacksmith":  # (the owner: every smithy has all three)
		for tag: String in ["anvil", "smelter"]:
			_check((lay.floors[0].furniture as Array).any(func(p: Dictionary) -> bool: return p.tag == tag), "%s has no %s" % [name_, tag])
	for fire: Dictionary in lay.floors[0].furniture:
		if fire.tag == "hearth":
			for bed: Dictionary in lay.floors[0].furniture:
				for k in 4:
					if bed.tag == "bed" and Rect2i(fire.cell + KitHouse.WAYS[fire.facing] * k, fire.size).intersects(Rect2i(bed.cell, bed.size)):
						sum.before_fire = int(sum.get("before_fire", 0)) + 1
						break
	_check(lights == 1, "%s has %d of %s" % [name_, lights, light])


## Rugs and loose things are for the picture: they come from the building alone, always the same, inside the rooms, and none in older worlds.
func clutter() -> void:
	var n := [0, 0]
	for version: int in [8, 9]:
		_at(version, func(_s: int, all: Array) -> void:
			for b: Dictionary in all:
				if not b.type in TYPES or b.get("plot", false) or not Interiors.handles(b):
					continue
				for f: Dictionary in Interiors.layout_of(b).floors:
					var before := var_to_str(f)
					var rugs := Furnish.rugs(b, f, b.rect.position)
					var slots := Furnish.slots(b, f, b.rect.position, 0.0)
					n[version - 8] += rugs.size() + slots.size()
					_check(str(rugs) == str(Furnish.rugs(b, f, b.rect.position)) and var_to_str(f) == before, "the rugs of %s are not the same twice" % b.rect)
					for r: Dictionary in rugs:
						_check(Rect2(Vector2.ZERO, b.rect.size).encloses(Rect2(r.at - r.big * 0.5, r.big)), "a rug of %s lies through a wall" % b.rect))
	_check(n[0] == 0 and n[1] > 0, "clutter in old worlds %d, in new ones %d" % n)


## What each model hides of itself (tools/world3d/kit_unseen.py) and what faces away is left out of an opened house, but its shadow stays whole.
func unseen() -> void:
	KitHouse.read_sheets()
	KitHouse._book()
	var book := GameData.load_json(KitHouse.UNSEEN)
	var old := []
	for mesh: String in book:
		var one: Dictionary = KitHouse._numbers.get(mesh, {})
		if one.is_empty() or one.md5 != book[mesh].md5:
			old.append(mesh)
			continue
		var n: int = (one.arrays[Mesh.ARRAY_INDEX] as PackedInt32Array).size() / 3
		for way in 4:
			var hidden: Array = book[mesh][str(way)]
			var left: int = (KitHouse._without(mesh, one, way).arrays[Mesh.ARRAY_INDEX] as PackedInt32Array).size() / 3
			if left != n and left != n - hidden.size():
				_check(false, "%s, way %d: %d triangles of %d with %d hidden" % [mesh, way, left, n, hidden.size()])
	if not old.is_empty():
		print("    drawn whole until tools/world3d/kit_unseen.py runs again: ", old.size(), " models")
	var spot := {"mesh": "sn_shelf_jars", "at": Transform3D.IDENTITY}
	var all: int = (KitHouse._numbers.sn_shelf_jars.arrays[Mesh.ARRAY_INDEX] as PackedInt32Array).size()
	var front: int = (KitHouse.melt([spot], null, true)[Mesh.ARRAY_INDEX] as PackedInt32Array).size()
	var bare: int = (KitHouse.melt([spot], null, true, true)[Mesh.ARRAY_INDEX] as PackedInt32Array).size()
	_check(bare < front and front < all, "a shelf: %d, front %d, bare %d" % [all, front, bare])
	_check((KitHouse._solid([spot]).surface_get_arrays(0)[Mesh.ARRAY_INDEX] as PackedInt32Array).size() == all, "its shadow lacks something")


## The lamps of a room stand where its things say (KitLight): today's worlds keep theirs, whatever new things new worlds have.
const LAMPS := {7: 2449285615, 9: 3226661882}  # taken with the code from before S3-37

func lamps() -> void:
	_at(8, func(s: int, all: Array) -> void:
		var out := []
		for b: Dictionary in all:
			if b.get("plot", false) or not Interiors.handles(b) or not KitHouse.lacks(b).is_empty():
				continue
			var j := KitHouse._take(b, true)
			if j.problem == "":
				for l: Dictionary in j.made.lights[0] + j.made.lights[1]:
					out.append("%s %s %s %.1f %.1f %.1f %.1f" % [b.type, l.by, l.tag, l.at.x + 0.003, l.at.y + 0.003, l.at.z + 0.003, l.power + 0.003])
		_check(hash(out) == LAMPS[s], "the lamps of world %d moved: %d" % [s, hash(out)]))


func smithies() -> void:
	var was := BuildingShape.layout_version
	BuildingShape.set_layout_version(9)
	var some: Array = preload("res://tests/test_forge_rules.gd").buildings()
	for i in range(0, some.size(), 11):
		var lay := InteriorLayout.generate(some[i], 7)
		if lay.get("empty", true):
			continue  # (a shape whose door is not in its wall)
		var tags: Array = (lay.floors[0].furniture as Array).map(func(p: Dictionary) -> String: return p.tag)
		for tag: String in ["forge", "anvil", "smelter"]:
			_check(tags.count(tag) == 1, "%s %s, %d parts: %d of %s" % [some[i].rect.size, some[i].facing, (some[i].get("parts", []) as Array).size(), tags.count(tag), tag])
	BuildingShape.set_layout_version(was)
