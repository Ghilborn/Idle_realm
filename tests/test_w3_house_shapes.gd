extends RefCounted
## World rebuild: the timber houses with a shape (HouseShapes, S2-34). Found by tests/run_tests.gd.

const SEEDS := [7, 9]  # (warm worlds)
const SHEET := "shapes4_timber/"
const PIECES := ["bay_L", "bay_R", "chimney_L", "chimney_R", "jetty_L", "jetty_R", "jetty_corner", "jetty_end", "bracket_L", "bracket_R", "brace_a_L", "brace_a_R", "brace_b_L", "brace_b_R",
	"rafters_L", "rafters_R", "rafters_in_L", "gable_window_L", "gable_window_R", "wall_door_L", "wall_door_R", "pad_L", "pad_R"]  # what the game asks for

static var _towns := {}  # seed -> _town()

var runner: Object


func _init(the_runner: Object) -> void:
	runner = the_runner


func _check(cond: bool, msg: String) -> void:
	runner.call("_check", cond, msg)


func cases() -> Array:
	return [["world3d: house shapes: every piece has its model", models], ["world3d: house shapes: the same house gets the same shapes twice", twice],
		["world3d: house shapes: none before a door, on a street or in a narrow lane", places.bind(SEEDS[0])], ["world3d: house shapes: none before a door, on a street or in a narrow lane, another world", places.bind(SEEDS[1])],
		["world3d: house shapes: the ground beside stays connected", open_ground.bind(SEEDS[0])], ["world3d: house shapes: the ground beside stays connected, another world", open_ground.bind(SEEDS[1])],
		["world3d: house shapes: a house wears them and none is made without the 3D view", worn], ["world3d: house shapes: the steps of a door lift who walks over them", steps]]


## [world, its home city made once more with the shapes on, the shared one, which has none in a test].
func _town(seed_value: int) -> Array:
	if not _towns.has(seed_value):
		var g := WorldCache.shared(seed_value, runner.get("_world_cfg"))
		HouseShapes.put(1)
		_towns[seed_value] = [g, _lay_out(g), g.town]
		HouseShapes.put(-1)
	return _towns[seed_value]


func _lay_out(g: WorldGenerator) -> SettlementTown:
	var lay := SettlementLayout.restore(g.town.layout_snapshot)
	return SettlementTown.new(Settlement.new(lay, g.town.origin), "Home", false, 1, false, g.town._relief)


func _timber(t: SettlementTown) -> Array:
	return t.buildings.filter(func(b: Dictionary) -> bool: return not b.has("set") and not bool(b.get("plot", false)) and KitHouse.style_of(b) == "timber")


func models() -> void:
	KitHouse.warm()
	for id: String in PIECES:
		var row := KitHouse.find("shapes4_timber", id)
		_check(not row.is_empty() and KitHouse._numbers.has(row.get("mesh", "")) and ResourceLoader.exists(KitHouse.FILES % row.get("mesh", "")), "no model for " + id)
	for k: String in KitHouse.kit().pieces:
		if k.begins_with(SHEET):
			_check(KitHouse._numbers.has(KitHouse.kit().pieces[k].mesh), "the row %s names no model" % k)


func twice() -> void:
	var t: SettlementTown = _town(SEEDS[0])[1]
	HouseShapes.put(1)
	var again := _lay_out(_town(SEEDS[0])[0])
	HouseShapes.put(-1)
	var many := {}
	for i in t.buildings.size():
		_check(t.buildings[i].get("shapes") == again.buildings[i].get("shapes"), "other shapes the second time: the %s at %s" % [t.buildings[i].type, t.buildings[i].rect])
		for k: String in t.buildings[i].get("shapes", {}):
			many[k] = int(many.get(k, 0)) + 1
	var n := _timber(t).size()
	_check(many.get("jetty", 0) >= 3 and many.get("bay", 0) >= 3 and many.get("chimney", 0) >= 1 and many.get("steps", 0) >= 2, "hardly any house has a shape: %s of %d" % [many, n])
	_check(int(many.get("sheet", 0)) < n and int(many.get("jetty", 0)) < n * 0.7 and int(many.get("bay", 0)) < n * 0.5, "all houses have the same shapes: %s of %d" % [many, n])


## All houses of a home city: where a bay and a chimney stand, and how the plan was before.
func places(s: int) -> void:
	var t: SettlementTown = _town(s)[1]
	var bare: SettlementTown = _town(s)[2]
	var g: WorldGenerator = _town(s)[0]
	var kerb := KerbLines.of_world(g, func(c: Vector2i) -> int: return Ground3D.MAIN_STREET if bare.is_street(c) else GroundBlend.TURF)
	var ways := {}
	for b: Dictionary in t.buildings:
		if b.has("door_front"):
			for c in SettlementLayout.way_to_door(b.door_front, b.door_front - b.door):
				ways[c] = true
	for b: Dictionary in t.buildings:
		var has: Dictionary = b.get("shapes", {})
		if has.is_empty():
			continue
		var name_ := "the %s at %s of world %d" % [b.type, b.rect.position, s]
		for q: Array in HouseShapes.look(b).hung:
			_check(not HouseShapes.solid(b).has(Vector2i((q[1] + Vector2(0.5, 0.5)).floor())), "something of the yard stands in a shape of " + name_)
		_check(KitHouse.style_of(b) == "timber" and not String(b.type).begins_with("home_"), "a shape on " + name_)
		if has.has("steps"):
			_check(bare.tile_kind(b.door_front) == WorldGenerator.Tile.ROAD and HouseShapes.walks(bare, b.door_front * 2 - b.door), "steps where grass grows or in a narrow lane: " + name_)
		for what: String in ["bay", "chimney"]:
			if not has.has(what):
				continue
			var way := Vector2i(HouseShapes.SIDES[has[what].f])
			for c: Vector2i in has[what].cells:
				_check(t.building_at(c).is_empty() and not t.building_at(c - way).is_empty(), "the %s of %s stands in no free cell beside its wall" % [what, name_])
				_check(HouseShapes.walks(bare, c) and not bare.is_street(c) and not ways.has(c) and not bare.props.any(func(p: Dictionary) -> bool: return p.cell == c), "the %s of %s stands in the way at %s" % [what, name_, c])
				_check(HouseShapes.walks(t, c + way), "the %s of %s closes a lane one cell wide" % [what, name_])
				_check(t.tile_kind(c) == WorldGenerator.Tile.BUILDING, "one can walk through the %s of %s" % [what, name_])
			var big: Vector2 = HouseShapes.BAY if what == "bay" else HouseShapes.STACK
			var foot: Vector2 = has[what].at + Vector2(0.5, 0.5)
			var along := Vector2(way.y, way.x)
			_check(not HouseShapes._hides_door(t, foot, Vector2(way), along, big), "the %s of %s stands before a door" % [what, name_])
			for u: float in [-big.x, 0.0, big.x]:
				var p := foot + along * u + Vector2(way) * big.y
				var far := KerbLines.nearest(kerb, p)
				_check(far.x > float(KerbLines.cfg().wide) * 0.5 - 0.06, "the %s of %s stands %.2f from the middle of a kerb" % [what, name_, far.x])


## Every cell beside a house that could be reached before still can.
func open_ground(s: int) -> void:
	var t: SettlementTown = _town(s)[1]
	var bare: SettlementTown = _town(s)[2]
	var from := t.spawn_cell
	var now := _reach(t, from)
	var before := _reach(bare, from)
	var solid := {}
	for b: Dictionary in t.buildings:
		for c: Vector2i in HouseShapes.solid(b):
			solid[c] = true
	_check(solid.size() > 4, "nothing is solid in world %d" % s)
	var lost := before.keys().filter(func(c: Vector2i) -> bool: return not now.has(c) and not solid.has(c))
	_check(lost.is_empty(), "shut in by a shape in world %d: %s" % [s, lost.slice(0, 5)])
	var posts: Array[Vector2i] = []
	for n: Dictionary in t.npc_specs:
		SettlementStreamer._cells_in(n, posts, 0)
	_check(posts.size() > 50, "nobody lives in world %d" % s)
	for c in posts:
		_check(not solid.has(c), "somebody's place lies under a shape, at %s" % c)


func _reach(t: SettlementTown, from: Vector2i) -> Dictionary:
	var seen := {from: true}
	var next: Array[Vector2i] = [from]
	while not next.is_empty():
		var c: Vector2i = next.pop_back()
		for d: Vector2i in SettlementLayout.DIRS:
			if not seen.has(c + d) and HouseShapes.walks(t, c + d):
				seen[c + d] = true
				next.append(c + d)
	return seen


func worn() -> void:
	SetCatalogue.put_in_towns(0)
	_check(not HouseShapes.on(), "the old view draws no bay, so there must not be one that blocks")
	SetCatalogue.put_in_towns(-1)
	var t: SettlementTown = _town(SEEDS[0])[1]
	KitHouse.warm()
	var left := {"bay": true, "chimney": true, "steps": true}
	for b: Dictionary in t.buildings:
		var has: Dictionary = b.get("shapes", {})
		if not left.keys().any(func(k: String) -> bool: return has.has(k)):
			continue
		_check(KitHouse.problem_of(b) == "", "it cannot stand: " + KitHouse.problem_of(b))
		var view := KitHouse.pieces_of(b)
		var ids := view.map(func(p: Dictionary) -> String: return p.id)
		for what: String in ["bay", "chimney"]:
			if has.has(what):
				_check(ids.has("%s_%s" % [what, has[what].f]), "no %s on the %s" % [what, b.type])
				for r: Dictionary in WallGreen.runs(view):  # (plants keep clear)
					var a: float = ((has[what].at + Vector2(0.5, 0.5) - r.at) as Vector2).dot(r.along)
					if (r.out as Vector2) == HouseShapes.SIDES[has[what].f] and absf(((has[what].at + Vector2(0.5, 0.5) - r.at) as Vector2).dot(r.out)) < 0.1:
						_check(a <= -0.5 or a >= r.long + 0.5, "plants would grow in a " + what)
		if has.has("chimney"):
			_check(not view.any(func(p: Dictionary) -> bool: return p.role == "chimney"), "a chimney on the ridge as well")
			_check(KitHouse._take(b, false).made.smoke != Vector3.INF, "no smoke from the pots")
		if has.has("steps"):
			_check(not KitHouse._take(b, false).made.leaf.is_empty(), "a door with steps does not swing")
		for k: String in left.keys():
			if has.has(k):
				left.erase(k)
		var plain := b.duplicate()
		plain.erase("shapes")
		_check(KitHouse._take(plain, false).made != KitHouse._take(b, false).made, "the same mesh with shapes and without")
	_check(left.is_empty(), "no house with %s" % [left.keys()])
	KitHouse.forget()


func steps() -> void:
	var b := {"shapes": {"steps": true}, "door": Vector2i(3, 5), "door_front": Vector2i(3, 6)}
	HouseShapes.stand(b)
	var was := 0.0
	var most := 0.0
	for i in 60:
		var h := HouseShapes.step_up(Vector2i(3, 6) if i < 30 else Vector2i(3, 5), Vector2(3.5, 7.1 - i * 0.03))
		_check(absf(h - was) < 0.09, "a jump of %.2f on the steps" % (h - was))
		was = h
		most = maxf(most, h)
	_check(most > 0.25 and was == 0.0, "nobody climbs the steps (%.2f), or he floats inside (%.2f)" % [most, was])
	_check(HouseShapes.step_up(Vector2i(5, 6), Vector2(5.5, 6.2)) == 0.0, "lifted beside the steps")
	HouseShapes.forget()
