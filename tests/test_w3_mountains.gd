extends RefCounted
## World rebuild: caves and mines open in a mountainside, and the mountain that is built round them (S5-07). Found by tests/run_tests.gd.

const SEEDS := [7]  # (11, 99 and 4242 were looked through once: no exception)

var runner: Object


func _init(the_runner: Object) -> void:
	runner = the_runner


func _check(cond: bool, msg: String) -> void:
	runner.call("_check", cond, msg)


func cases() -> Array:
	return [
		["world3d: every cave and mine opens in a mountainside", mouths],
		["world3d: the mountains' rock hides no open ground and stands on none", rocks_hide_nothing],
		["world3d: the rocks of the mountains exist and keep their triangle limits", section_pieces],
	]


## All mouths of a world: [cell, kind, region's type].
static func mouths_of(gen: WorldGenerator) -> Array:
	var out: Array = []
	var bounds := gen.world_bounds()
	var a := gen.pois.region_of(bounds.position)
	var b := gen.pois.region_of(bounds.end)
	for y in range(a.y, b.y + 1):
		for x in range(a.x, b.x + 1):
			var p := gen.pois.poi_in_region(Vector2i(x, y))
			for prop: Dictionary in p.get("props", []):
				if prop.kind == "cave_mouth" or prop.kind == "mine_entrance":
					out.append([prop.cell, prop.kind, p.type])
	return out


func mouths() -> void:
	var seen := {}
	for s: int in SEEDS:
		var gen: WorldGenerator = runner.call("_gen", s)
		for m: Array in mouths_of(gen):
			if m[2] == "swamp_grotto" or m[2] == "corrupted_oasis":
				continue  # (a mound in the bog and a crater: no mountain, on purpose)
			seen[m[1]] = int(seen.get(m[1], 0)) + 1
			var c: Vector2i = m[0]
			for x in range(-2, 3):
				_check(gen.tile_at(c + Vector2i(x, -1)) == WorldGenerator.Tile.ROCK, "seed %d: rock beside and behind the %s at %s (%d)" % [s, m[1], c, x])
			var deep := 0
			while deep < 12 and gen.tile_at(c + Vector2i(0, -1 - deep)) == WorldGenerator.Tile.ROCK:
				deep += 1
			_check(deep >= 4, "seed %d: only %d cells of rock behind the %s at %s" % [s, deep, m[1], c])
			_check(gen.is_walkable(c) and gen.is_walkable(c + Vector2i(0, 1)), "seed %d: the way into the %s at %s is open" % [s, m[1], c])
	_check(int(seen.get("cave_mouth", 0)) > 1 and int(seen.get("mine_entrance", 0)) > 1, "too few to tell: %s" % seen)


## The crags, spurs and stones of Mountains3D stand on rock and never rise over the camera's line from the far edge of the mountain.
func rocks_hide_nothing() -> void:
	_check(Mountains3D.wanted(), "the mountains of the 3D view are off")
	var gen: WorldGenerator = runner.call("_gen", SEEDS[0])
	var places: Array[Vector2i] = []
	var bounds := gen.world_bounds()
	for y in range(bounds.position.y + 40, bounds.end.y - 40, 8):  # places in mountains that end towards the camera and also, not far, behind
		for x in range(bounds.position.x + 40, bounds.end.x - 40, 8):
			var c := Vector2i(x, y)
			if places.size() < 4 and gen.is_walkable(c + Vector2i(5, 5)) and gen.is_walkable(c - Vector2i(15, 15)) \
				and [0, 3, 6, 9].all(func(k: int) -> bool: return gen.tile_at(c - Vector2i(k, k)) == WorldGenerator.Tile.ROCK) \
				and places.all(func(p: Vector2i) -> bool: return p.distance_squared_to(c) > 1600):
				places.append(c)
	var world := WorldMap.new()
	world.generator = gen
	var m := Mountains3D.new()
	m.world = world
	m.ready_noise()
	var pieces := 0
	var kinds := {}
	for from in places:
		for grid: int in 3:
			var a := m._site_of(Vector2(from), grid)
			for y in range(a.y - 12, a.y + 8):
				for x in range(a.x - 8, a.x + 9):
					var site := m._site(x, y, grid)
					for e: Array in site.get("list", []):
						var id: String = (e[0] as String).trim_suffix(Mountains3D.MIRROR)
						var t: Transform3D = e[1]
						if not id.begins_with("mk_") or not m.is_rock(Vector2i((site.at as Vector2).floor())):
							continue
						pieces += 1
						kinds[id] = true
						_check(absf(wrapf(t.basis.get_euler().y - PI * 0.25, -PI, PI)) < 0.35, "%s is turned too far: its back is open" % id)
						var flip := -1.0 if (e[0] as String).ends_with(Mountains3D.MIRROR) else 1.0
						for f: Vector3 in Mountains3D.kit()[id].feet:  # (within its outline: a stone's own toes may touch the grass)
							var on := t * Vector3(f.x * flip * 0.8, 0.0, f.z * 0.8)
							var stands := Vector2i(floori(on.x), floori(on.z))
							_check(m.is_rock(stands) or m._in_niche(stands), "%s at %s stands on open ground at %s" % [id, t.origin, stands])
						for h: Vector3 in Mountains3D.kit()[id].hides:
							var q := t * Vector3(h.x * flip, h.y, h.z)
							var up: float = q.y - (m._ground(Vector2(t.origin.x, t.origin.z)) - m.rise(Vector2(t.origin.x, t.origin.z))) - 0.6  # (the land's own swell between two places)
							if up <= 0.0:
								continue
							var hidden := Vector2(q.x, q.z) - Vector2.ONE * up * Mountains3D.DOWN
							_check(m.is_rock(Vector2i(hidden.floor())), "%s at %s hides open ground at %s" % [id, t.origin, hidden])
	_check(pieces > 20 and kinds.size() > 4, "too few to tell: %d pieces, %s" % [pieces, kinds.keys()])
	m.free()
	world.free()


## The rocks are there, and none is heavier than its limit.
func section_pieces() -> void:
	var kit := Mountains3D.kit()
	for k: Array in (Mountains3D.cfg().crags.pieces as Array) + (Mountains3D.cfg().foot.pieces as Array):
		_check(ResourceLoader.exists(Pieces3D.FILES % k[0]), "a piece of the mountains is missing: " + k[0])
	for id: String in kit:
		var near := Mountains3D.mesh_of(id).get_faces().size() / 3
		var far := Mountains3D.mesh_of(id, true).get_faces().size() / 3
		_check(near > 0 and near <= int(kit[id].limit[0]), "%s has %d triangles, not over %d" % [id, near, kit[id].limit[0]])
		_check(far > 0 and far <= int(kit[id].limit[1]) and far < near, "%s far has %d triangles, not over %d" % [id, far, kit[id].limit[1]])
