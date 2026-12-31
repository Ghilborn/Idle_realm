extends RefCounted
## World rebuild: trees, bushes and street things in the running game (PieceLayer, S2-37). Run from tests/run_tests.gd.

const SEED := 7

var runner: Object


func _init(the_runner: Object) -> void:
	runner = the_runner


func cases() -> Array:
	return [["world3d: things.json names pieces that there are", names], ["world3d: no pale ring round a thing: what stands solid fills its foot", feet], ["world3d: a fence runs from post to post round its corners and has one gate", fences], ["world3d: a planted island gets its trees and loses them", island],
		["world3d: the hero's stall flies its flags and shows whether it has wares", stalls],
		["world3d: the market takes its wares in for the night, one stall after another", market],
		["world3d: plants to gather stand in the open, a wreck has her chest beside her, the town's waystone is clear of houses", wild],
		["world3d: a fort has walls, towers and a gate one can walk through to the barracks", fort],
		["world3d: the hero's own house holds what he bought, clear of the door and the stairs", own_home],
		["world3d: the Sunken Maw stands in the desert, and the way in lies outside its mouth", maw],
		["world3d: a trade's sign hangs clear of a long porch", sign],
		["world3d: nothing stands before a street door: no post of a porch, horse post or tub", doorways],
		["world3d: what the camera never sees is not drawn, nor a shadow that falls outside", front_only],
		["world3d: the small flower beds of a village lie at the walls, clear of the doors", village_beds],
		["world3d: equal things are drawn together, and nothing that stands behind a closed house", behind_houses]]


func _check(cond: bool, msg: String) -> void:
	runner.call("_check", cond, msg)


## The dark round a solid foot leaves the foot itself light (contact.gdshader): the camera must not see that ground, or a pale ring lies round
## the thing. A patch with a hollow in it says so with a 0 more.
func feet() -> void:
	PieceLayer.cfg()
	var all: Dictionary = GameData.load_json(ContactShade.LIST).feet
	for id: String in all:
		var body := Pieces3D.mesh_of(id).generate_triangle_mesh()
		for p: Array in all[id]:
			var half := Vector2(p[2], p[3])
			if p.size() > 7 or minf(half.x, half.y) < 0.12:
				continue
			var bare := 0
			for i in 32:  # just inside its edge, from the camera, the thing turned four ways
				var way := Vector2.from_angle(TAU * (i + 0.5) / 32.0)
				var q := Vector2(p[0], p[1]) + (way * half if float(p[4]) > 0.6 * minf(half.x, half.y) else way * minf(half.x / absf(way.x), half.y / absf(way.y))) * 0.9
				for turn in 4:
					if body.intersect_ray(Vector3(q.x, 0.03, q.y), Vector3(0.612, 0.5, 0.612).rotated(Vector3.UP, TAU * turn / 4.0)).is_empty():
						bare += 1
			_check(bare <= 28, "%s: %d%% of the edge of its foot at %s, %s is bare ground" % [id, bare * 100 / 128, p[0], p[1]])


func market() -> void:
	var early := 0
	for i in 40:
		var c := Vector2i(i * 3, i * 7)
		_check(not PieceLayer.shut(12.0, c) and not PieceLayer.shut(19.0, c), "the stall at %s is shut by day" % c)
		_check(PieceLayer.shut(20.6, c) and PieceLayer.shut(3.0, c), "the stall at %s sells at night" % c)
		early += int(PieceLayer.shut(20.0, c))
	_check(early > 5 and early < 35, "%d of 40 stalls are shut at eight: not one after another" % early)
	for kind: String in ["stall_shut", "stall_open_shut"]:
		_check(PieceLayer.cfg().props.has(kind), "nothing stands for " + kind)


func names() -> void:
	var cfg := PieceLayer.cfg()
	var trees: Dictionary = JSON.parse_string(FileAccess.get_file_as_string("res://data/world3d/pieces/trees_town.json"))
	trees.merge(JSON.parse_string(FileAccess.get_file_as_string("res://data/world3d/pieces/bushes_town.json")))
	trees.merge(JSON.parse_string(FileAccess.get_file_as_string("res://data/world3d/pieces/hedges_town.json")))
	var street: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(PieceLayer.STREET))
	street.merge(JSON.parse_string(FileAccess.get_file_as_string("res://data/world3d/pieces/desert.json")))
	for id: String in PieceLayer._ids():
		_check(trees.has(id) or street.has(id), "nobody knows the piece " + id)
		_check(ResourceLoader.exists(Pieces3D.file_of(id)), "no file for " + id)
	for size: String in ["village", "town"]:  # what people leave outside is drawn, in the city and in the towns that PoiManager shows
		for kind: String in (GameData.load_json("res://data/settlements.json") as Dictionary).dressing[size]:
			_check(cfg.props.has(kind) and kind in PoiManager.TOWN_LANDMARKS, "nobody shows a %s in a town" % kind)
	for code: String in cfg.plants:
		var all := 0.0
		for p: Array in cfg.plants[code]:
			all += float(p[1])
			_check(trees.has(p[0]) and cfg.foot.has(p[0]), "%s has no line under foot or is no plant" % p[0])
		_check(absf(all - 1.0) < 0.001, "the shares of plant %s come to %.2f" % [code, all])
	for id: String in cfg.lamps:
		_check(street.has(id), "nobody knows the lamp " + id)
	var corner: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(CornerLook.FILE))
	for t: Dictionary in corner.things:
		var there: bool = ResourceLoader.exists(Pieces3D.file_of(String(t.piece))) if t.has("piece") else cfg.props.has(t.kind)
		_check(there, "the corner has a %s that nothing stands for" % t.get("piece", t.kind))
	_check(CornerLook.make() == null and not CornerLook.leaves_out("crate"), "the corner shows without --corner=1")


func fences() -> void:
	for kind: Dictionary in [Fences3D.WOOD, Fences3D.IRON]:
		var r := Rect2i(-3, 4, 14, 11)
		var gate := Vector2i(4, r.end.y - 1)
		var cells := {}
		for y in range(r.position.y, r.end.y):
			for x in range(r.position.x, r.end.x):
				var c := Vector2i(x, y)
				if (x in [r.position.x, r.end.x - 1] or y in [r.position.y, r.end.y - 1]) and not (y == gate.y and absi(x - gate.x) <= kind.gap / 2):
					cells[c] = true
		var long := 0.0
		var gates := 0
		var laid := Fences3D.plan(cells, kind)
		for c: Vector2i in laid:
			for p: Array in laid[c]:
				if p[0] == kind.gate:
					gates += 1
					_check((Vector2(c) + Vector2(p[1], p[2])).distance_to(Vector2(gate)) < 0.01, "the gate stands beside its gap")
				else:
					long += float(p[6]) * float(kind.pitch)
					_check(float(p[6]) > 0.8 and float(p[6]) < 1.25, "a panel is drawn out by %.2f" % p[6])
					_check(absf(p[1]) <= 0.51 and absf(p[2]) <= 0.51, "a panel hangs on a cell that is not its own")
		_check(gates == 1 and is_equal_approx(long, 2.0 * (r.size.x - 1 + r.size.y - 1) - kind.gap - 1), "%d gates, %.2f of fence" % [gates, long])


func sign() -> void:
	var g := WorldCache.shared(SEED, runner.get("_world_cfg"))
	var seen := 0
	for b: Dictionary in g.town.buildings:
		if b.type != "inn" or b.has("set") or bool(b.get("plot", false)):
			continue
		var view := KitHouse.put_right(BuildingKit.assemble(b, {"mode": "full"}), b.type, [], 0)
		for p: Dictionary in view.filter(func(o: Dictionary) -> bool: return o.role == "sign"):
			for o: Dictionary in view:
				if String(o.id).begins_with("porch_long") and o.dir == p.dir:
					seen += 1
					var far: float = p.u - o.u if String(o.id).ends_with("_L") else p.v - o.v
					_check(far < -0.6 or far > int(String(o.id).trim_prefix("porch_long").left(1)) - 0.6, "the sign of %s hangs in its porch" % b.rect)
	_check(seen > 0, "no inn with a long porch and a sign")


## Owner, 2026-12-26: "The inns door looks blocked by the front patio beams". The way in is a cell wide; the camera looks along (-1, -1), so a thing
## `out` before the wall hides what lies that much to its left (towards -u or -v).
func doorways() -> void:
	var porches := {}
	var houses: Array = []
	for seed_: int in [7, 11, 20260706]:
		var town := WorldCache.shared(seed_, runner.get("_world_cfg")).town
		houses.append_array(town.buildings.filter(func(b: Dictionary) -> bool: return not b.has("set") and not bool(b.get("plot", false))))
		for b: Dictionary in town.buildings:
			if not b.has("door_front") or bool(b.get("plot", false)):
				continue
			var out: Vector2i = b.door_front - b.door
			var along := Vector2i(absi(out.y), absi(out.x))
			for p: Dictionary in town.props:
				var off: Vector2i = p.cell - b.door_front
				var a := off.x * along.x + off.y * along.y
				var row := off.x * out.x + off.y * out.y
				var before := a == 0 and row in [0, 1] or out.x + out.y > 0 and (row == 0 and a == 1 or row == 1 and a in [1, 2])
				_check(not before or not (p.kind == "hitching_post" or p.kind in TownDressing.KINDS), "seed %d: a %s before the door of the %s at %s" % [seed_, p.kind, b.type, b.rect])
		for b: Dictionary in town.buildings:  # nor does a horse post stand among the posts of a porch
			for o: Dictionary in BuildingKit.assemble(b, {"mode": "full"}) if b.has("door_front") and not b.has("set") else []:
				if String(o.id).begins_with("porch_long"):
					var long := String(o.id).ends_with("_L")
					for p: Dictionary in town.props.filter(func(q: Dictionary) -> bool: return q.kind == "hitching_post" and (q.cell - b.door_front).length_squared() < 40):
						var a: float = p.cell.x + p.get("x", 0.0) - o.u if long else p.cell.y + p.get("z", 0.0) - o.v
						var off: float = p.cell.y - o.v if long else p.cell.x - o.u
						_check(absf(off) > 1.4 or a < -1.2 or a > int(String(o.id).trim_prefix("porch_long").left(1)) + 0.2, "seed %d: the horse post at %s stands in the porch of the %s at %s" % [seed_, p.cell, b.type, b.rect])
	for style: String in ["timber", "fieldstone", "log"]:
		for facing: String in ["S", "E"]:
			for k in 24:
				houses.append(KitHouse.sample(["inn", "house", "store"][k % 3], facing, Vector2i(40, 40), k, style, Vector2i(5 + k % 5, 5 + k % 3)))
	for b: Dictionary in houses:
		var view := KitHouse.put_right(BuildingKit.assemble(b, {"mode": "full"}), b.type, [], 0)
		var doors := view.filter(func(o: Dictionary) -> bool: return o.role == "door" and o.z < 1.0)
		for o: Dictionary in view:
			if not String(o.id).begins_with("porch_long") or doors.is_empty():
				continue
			var far := func(p: Dictionary) -> float: return p.u - doors[0].u if String(o.id).ends_with("_L") else p.v - doors[0].v
			var many := int(String(o.id).trim_prefix("porch_long").left(1))
			var posts := view.filter(func(p: Dictionary) -> bool: return String(p.id).begins_with("porch_post")).map(far)
			var name_ := "%s %s, porch of %d, posts %s" % [KitHouse.style_of(b), b.type, many, posts]
			porches[KitHouse.style_of(b)] = int(porches.get(KitHouse.style_of(b), 0)) + 1
			_check(posts.size() >= 2 and posts.has(far.call(o) - 0.5) and posts.has(far.call(o) + many - 0.5), name_ + ": an end without a post")
			for a: float in posts:
				_check(absf(a) > 0.45, name_ + ": one stands in the way in")
				_check(absf(a - 0.5) > 0.45, name_ + ": one hides the door")
	_check(porches.has("timber") and porches.has("fieldstone") and porches.has("log"), "porches of %s" % porches)


func island() -> void:
	var g := WorldCache.shared(SEED, runner.get("_world_cfg"))
	var chunk := Vector2i(1 << 30, 0)
	var trees := {}  # chunk -> how many
	for y in range(g.town.bounds.position.y, g.town.bounds.end.y):
		for x in range(g.town.bounds.position.x, g.town.bounds.end.x):
			var c := Vector2i(x, y)
			if SettlementPlanting.is_blocking(g.town.plant_at(c)):
				_check(PieceLayer.plant_of(g, c) != "", "no tree on %s" % c)
				var at := Vector2i(floori(x / 16.0), floori(y / 16.0))
				trees[at] = int(trees.get(at, 0)) + 1
				if g.town.is_island(c):
					chunk = at
	_check(trees.has(chunk), "no island of the town has a tree")
	var world := WorldMap.new()
	world.draws = false
	world.setup(g, runner.get("_world_cfg"))
	var view := World3DView.new()
	view.world = world
	var layer := PieceLayer.new()
	layer.setup(view)
	var goes := 0
	while not layer.load_chunk(chunk) and goes < 6000:
		goes += 1
		if goes > 200:  # (the green at the walls waits for the houses, which are made on other threads)
			OS.delay_msec(10)
	_check(layer._plants.has(chunk) and goes > 0, "nothing grows there, or all of it came in one go")
	if layer._plants.has(chunk):
		var n := 0
		for kind: String in ["tr_oak", "tr_birch", "tr_pine", "tr_willow"]:
			n += layer._plants.count(chunk, kind)
		_check(n == trees[chunk], "%d trees stand, %d are planted" % [n, trees[chunk]])
		_drawn(layer._plants, chunk)
		_beds(g, view, chunk)
	var made: Variant = layer.add_item(world.item_3d("prop", Vector2i(3, 3), {"kind": "lantern", "cell": Vector2i(3, 3)}))
	_check(made is Node3D and (made as Node3D).get_child_count() == 1 and (made as Node3D).get_child(0).get_child_count() == 3, "a street lamp needs its foot, its shine and its shadow")
	layer.free_chunk(chunk)
	_check(not layer._plants.has(chunk), "the trees stay when their chunk goes")
	layer.free()
	view.rig.free()  # (never in the tree)
	view.free()
	world.free()


## Only what the camera sees is drawn, one thing for each kind and mesh, and all of it when the camera is over it.
func _drawn(plants: Plants3D, chunk: Vector2i) -> void:
	var cam := Camera3D.new()
	var over := Iso3D.place(chunk * 16 + Vector2i(8, 8), 0.0)
	Iso3D.aim(cam, over, 40.0 * Iso3D.PX)
	plants.look(cam, 1.0, Vector3(0.5, -0.6, 0.6))
	var feet: MultiMeshInstance3D = plants._kinds.get(Plants3D.FEET)
	_check(feet != null and feet.visible and feet.multimesh.visible_instance_count == plants.count(chunk, "tr_"), "not all that grows is drawn under the camera")
	_check(plants._kinds.size() <= 12, "%d things to draw for the plants" % plants._kinds.size())
	Iso3D.aim(cam, over + Vector3(60.0, 0.0, 0.0), 20.0 * Iso3D.PX)
	plants.look(cam, 0.5, Vector3(0.5, -0.6, 0.6))
	_check(plants._kinds.values().all(func(mi: MultiMeshInstance3D) -> bool: return not mi.visible), "plants far outside the picture are drawn")
	cam.free()


## The flowers of a town: the same twice, on loose land only, never in a trunk; fewer at the lowest quality step.
func _beds(g: WorldGenerator, view: World3DView, chunk: Vector2i) -> void:
	var kerb := KerbLines.of_world(g, func(_c: Vector2i) -> int: return GroundBlend.COBBLE)
	view.ground = Ground3D.new()
	view.ground.kerb = kerb
	var was := Quality3D.now
	var many := []
	for grass: float in [1.0, 1.0, 0.0]:
		Quality3D.now = was.merged({"grass": grass}, true)
		var into := {}
		var job := FlowerBeds.begin(view, chunk)
		var goes := 0
		while not FlowerBeds.go_on(view, job, into) and goes < 2000:
			goes += 1
		_check(goes > 0 and goes < 2000, "the beds of a chunk take %d goes" % goes)
		var all := 0
		for id: String in into:
			for t: Transform3D in into[id]:
				all += 1
				var p := Vector2(chunk * 16) + Vector2(t.origin.x + 0.5, t.origin.z + 0.5)
				_check(FlowerBeds.grows(g, Vector2i(p.floor()), p), "%s stands on %s, which is no island or a trunk" % [id, p])
		many.append([all, into])
	_check(many[0][0] > 10 and many[0][1] == many[1][1], "%d flowers on the island, or other ones the second time" % many[0][0])
	_check(many[2][0] < many[0][0] * 0.6, "%d flowers at the lowest step, %d at the highest" % [many[2][0], many[0][0]])
	Quality3D.now = was
	view.ground.free()
	view.ground = null


func stalls() -> void:
	var made: Array = runner.call("_spawn_hero", SEED, Vector2i.ZERO, {}, [])
	var world: WorldMap = made[0]
	var hero: Hero = made[1]
	var layer := PieceLayer.new()
	layer.world = world
	PieceLayer.cfg()
	PieceLayer._spots()
	var kinds := {}
	for x in 40:
		var kind := layer._stall_now(Vector2i(x + 500, 3))
		kinds[kind] = true
		_check(PieceLayer.cfg().props.has(kind), "nothing stands for " + kind)
	_check(kinds.has("stall") and kinds.has("stall_open") and kinds.size() == 2, "merchants have stalls with and without a roof: %s" % [kinds.keys()])
	var cell := hero.cell + Vector2i(1, 0)
	var node: Node3D = layer.add_item({"kind": "prop", "cell": cell, "data": {"kind": "stall"}})
	var shown := func() -> Array:
		var out := []
		for n: Node in node.get_children():
			if n is MeshInstance3D and not n.is_queued_for_deletion():
				out.append(String(n.name))
		return out
	_check(not "st_stall_flags" in shown.call(), "a merchant's stall flies the hero's flags")
	hero.stall = {"cell": hero.cell, "face": cell, "paid_until": hero.clock + 100.0}
	layer._look_at_stalls(2.0)
	_check(layer._stalls[node][1] == "stall_hero_empty", "the rented stall is the hero's, and empty")
	hero.stall["items"] = {"sword:iron_ore": 1}
	layer._look_at_stalls(2.0)
	_check(layer._stalls[node][1] == "stall_hero", "wares lie on it")
	hero.stall["paid_until"] = hero.clock - 1.0
	layer._look_at_stalls(2.0)
	_check(not String(layer._stalls[node][1]).begins_with("stall_hero"), "the rent has run out")
	_check(layer._stall_now(cell, true) == "stall_hero_empty", "the stall for hire flies no flags")
	for look: String in TownMarket.book().kinds:
		_check(PieceLayer.cfg().props.has(look) and (look == "stall_hero" or PieceLayer.cfg().props.has(look + "_shut")), "nothing stands for " + look)
	var one := TownMarket.kind_of("stall_wagon", 1.0)
	var big := TownMarket.kind_of("stall_wagon", 1.4)
	_check(big.size[2] - big.size[0] >= 5.55 and big.size[3] == one.size[3] and big.size[1] < one.size[1] - 0.5, "a bigger wagon gets no more room: %s" % [big.size])
	_check(big.stand[0] < one.stand[0] - 0.5 and big.stand[1] > big.size[3], "its merchant stands in it: %s" % [big.stand])
	var long := 4.0 * TownMarket.times("stall_wagon")
	var drawn: Array = GameData.load_json(TownMarket.PIECES).st_market_wagon.size
	_check(absf(float(drawn[0]) - long) < 0.1, "the market's wagon is %s long and should be %s: run tools/world3d/pieces/stalls_more.py and bake it" % [drawn[0], long])
	for dye: String in TownMarket.book().dyes:
		_check(PieceLayer.DYES.has(dye), "no such colour: " + dye)
	layer.free()


## What faces away from the camera goes, all else stays as it was; a shadow counts while it falls into the picture.
func front_only() -> void:
	var box := BoxMesh.new()
	var a := box.surface_get_arrays(0) if DisplayServer.get_name() != "headless" else box.get_mesh_arrays()
	var out := FrontOnly.keep(a, Basis.IDENTITY)
	var idx: PackedInt32Array = out[Mesh.ARRAY_INDEX]
	_check(idx.size() == 18, "%d corners of a box stay, its three seen sides have 18" % idx.size())
	_check((out[Mesh.ARRAY_VERTEX] as PackedVector3Array).size() == 12 and (out[Mesh.ARRAY_TANGENT] as PackedFloat32Array).size() == 48, "the corners of the hidden sides stay")
	for n: Vector3 in out[Mesh.ARRAY_NORMAL]:
		_check(n.dot(FrontOnly.TO_CAMERA) > 0.0, "a side that faces %s stays" % n)
	var turned := FrontOnly.keep(a, Basis(Vector3.UP, PI))
	for n: Vector3 in turned[Mesh.ARRAY_NORMAL]:
		_check((Basis(Vector3.UP, PI) * n).dot(FrontOnly.TO_CAMERA) > 0.0, "turned round, the wrong sides stay")
	var cam := Camera3D.new()
	Iso3D.aim(cam, Vector3.ZERO, 20.0 * Iso3D.PX)
	var to_camera := cam.transform.affine_inverse()
	var half := Vector2(6.0, 10.0)
	var tower := AABB(Vector3(-14.0, 0.0, 6.0), Vector3(2.0, 6.0, 2.0))
	_check(ShadowKeeper.falls_in(to_camera, half, tower, Vector3(0.8, -0.45, -0.4)), "a shadow that falls into the picture is left out")
	_check(not ShadowKeeper.falls_in(to_camera, half, tower, Vector3(-0.8, -0.45, 0.4)), "a shadow that falls the other way is drawn")
	var slim := PackedVector3Array([Vector3(0, 0, 0), Vector3(4, 0, 4), Vector3(0, 3, 0), Vector3(4, 3, 4)])  # a wall that runs across its box
	var corners := ShadowKeeper.outermost(slim)
	_check(slim.has(corners[0]) and Array(slim).all(func(p: Vector3) -> bool: return corners.has(p)), "a corner of the wall is forgotten: %s" % corners)
	for way: Vector3 in [Vector3(0.8, -0.45, -0.4), Vector3(-0.8, -0.45, 0.4), Vector3(0.1, -1.0, 0.1)]:
		for off in range(-24, 25, 4):
			var there := Transform3D(Basis.IDENTITY, Vector3(off, 0, -off)) * slim
			if ShadowKeeper.touches(to_camera, half, there, way):
				_check(ShadowKeeper.falls_in(to_camera, half, AABB(there[0], Vector3(4, 3, 4)), way), "the corners reach further than their box")
	cam.free()


func village_beds() -> void:
	var g := WorldCache.shared(7, runner.get("_world_cfg"))
	var town := TerrainArt.town_at(g, Vector2i(-157, -476))
	_check(town != null and town.is_village, "there is no village in this world")
	if town == null:
		return
	_check(DesertCity.at(g, Vector2i(-157, -476)), "this village lies in green country now")
	DesertCity.on = 0  # (it lies in the desert, where no such flowers grow: this is about where the beds lie)
	var many := 0
	var beds := {}
	for y in range(floori(town.bounds.position.y / 16.0), ceili(town.bounds.end.y / 16.0)):
		for x in range(floori(town.bounds.position.x / 16.0), ceili(town.bounds.end.x / 16.0)):
			var into := {}
			var again := {}
			var rect := Rect2i(x * 16, y * 16, 16, 16)
			FlowerBeds.at_doors(g, rect, into)
			FlowerBeds.at_doors(g, rect, again)
			_check(into == again, "other flowers the second time")
			for id: String in into:
				for t: Transform3D in into[id]:
					many += 1
					var p := Vector2(rect.position) + Vector2(t.origin.x + 0.5, t.origin.z + 0.5)
					var near := INF
					for b: Dictionary in town.buildings:
						var r := Rect2(b.rect)
						_check(not r.has_point(p), "%s grows in a house at %s" % [id, p])
						_check(b.door_front != Vector2i(p.floor()), "%s grows before a door at %s" % [id, p])
						var off := p.distance_to(p.clamp(r.position, r.end))
						if off < near:
							near = off
							if off < 0.5:
								beds[b.door] = true
					_check(near < 0.5, "%s grows %s from the next wall" % [id, near])
	_check(many > 15 and many < 200 and beds.size() >= 3, "%d flowers at %d houses" % [many, beds.size()])
	DesertCity.on = -1


func behind_houses() -> void:
	# where a place lies on the screen is what the camera says
	var cam := Camera3D.new()
	Iso3D.aim(cam, Vector3(4.0, 0.0, -7.0), 20.0 * Iso3D.PX)
	for p: Vector3 in [Vector3.ZERO, Vector3(5.0, 2.0, 1.0), Vector3(-3.0, 0.5, 8.0)]:
		var by_camera := cam.transform.affine_inverse() * p
		var here := ScreenSieve.on_screen(p) - ScreenSieve.on_screen(cam.position)
		_check(here.distance_to(Vector2(by_camera.x, by_camera.y)) < 0.001, "%s lies at %s, the camera says %s" % [p, here, by_camera])
	cam.free()
	var house := FakeHouse.new()
	var cover := ScreenSieve.Cover.new()
	cover.lot = house
	cover.boxes.append(AABB(Vector3(0.0, 0.0, 0.0), Vector3(8.0, 5.0, 6.0)))
	var covers: Array[ScreenSieve.Cover] = [cover]
	var close := AABB(Vector3(3.0, 0.0, -1.5), Vector3(1.0, 0.8, 1.0))
	_check(ScreenSieve.behind(close, covers).size() == 1, "a flower close behind the house is seen")
	for seen: AABB in [AABB(Vector3(3.0, 0.0, 7.0), Vector3(1.0, 0.8, 1.0)), AABB(Vector3(3.0, 0.0, -9.0), Vector3(1.0, 0.8, 1.0)), AABB(Vector3(3.0, 0.0, -1.5), Vector3(1.0, 9.0, 1.0)), AABB(Vector3(-1.5, 0.0, 5.0), Vector3(1.0, 0.8, 3.0))]:
		_check(ScreenSieve.behind(seen, covers).is_empty(), "%s counts as hidden" % seen)
	# two posts of one kind are one thing to draw; the one behind the house only while it is closed
	var layer := Node3D.new()
	var still := Still3D.new()
	layer.add_child(still)
	var mesh := BoxMesh.new()
	var skin := StandardMaterial3D.new()
	var before := Iso3D.origin
	Iso3D.origin = Vector2i.ZERO
	var posts: Array[MeshInstance3D] = []
	for at: Vector3 in [Vector3(3.5, 0.5, -1.0), Vector3(3.5, 0.5, 8.0)]:
		var mi := MeshInstance3D.new()
		mi.mesh = mesh
		mi.material_override = skin
		mi.position = at
		mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		layer.add_child(mi)
		still.add(mi, layer)
		posts.append(mi)
	still.look(Vector2.ZERO, Vector2(30.0, 30.0), Vector3.ZERO, covers, 1)
	_check(still.count() == 1 and still._drawn.values()[0].multimesh.visible_instance_count == 1, "the post behind the closed house is drawn, or the other is not")
	house.node.state = "in"
	still.look(Vector2.ZERO, Vector2(30.0, 30.0), Vector3.ZERO, covers, 1)
	_check(still.count() == 1 and still._drawn.values()[0].multimesh.visible_instance_count == 2, "two posts are not one thing to draw")
	still.look(Vector2(200.0, 0.0), Vector2(30.0, 30.0), Vector3.ZERO, covers, 1)
	_check(still.count() == 0, "posts far outside the picture are drawn")
	Iso3D.origin = before
	layer.free()


class FakeHouse:
	extends RefCounted
	var node := FakeNode.new()
	var veil := 0.0
	var hole := 0.0


class FakeNode:
	extends RefCounted
	var state := "closed"

	func busy() -> bool:
		return false


## Wild plants (ForageLayer), the shipwreck and the waystone by the town, as layout 9 has them.
func wild() -> void:
	var list: Dictionary = PieceLayer.cfg().forage
	for id: String in list:
		_check(id == "_comment" or ((PieceLayer.knows(list[id][0]) or Pieces3D.about().has(list[id][0])) and ResourceLoader.exists(Pieces3D.file_of(list[id][0])) and not Foraging.plant_def(id).is_empty()), "the plant %s has a piece" % id)
	for def: Dictionary in Foraging.all_plants():
		_check(list.has(def["id"]), "%s is to be seen in the 3D world" % def["id"])
	var was := BuildingShape.layout_version
	BuildingShape.set_layout_version(9)
	var gen := WorldCache.shared(12, GameData.load_json("res://data/world_gen.json"))
	var ring: Dictionary = gen.waystones.at_grid(Vector2i.ZERO)
	_check(not gen.town.buildings.any(func(b: Dictionary) -> bool: return (b["rect"] as Rect2i).intersects(ring["rect"])), "no house stands in the town's ring of stones")
	var p := gen.pois.poi_at(Vector2i(208, -496))
	_check(String(p.get("type", "")) == "shipwreck", "a wreck lies at 208, -496 of world 12")
	if not p.is_empty():
		var kinds: Array = p["props"].map(func(q: Dictionary) -> String: return q["kind"])
		_check("boat_wreck" in kinds and "chest" in kinds, "she has her hull and her chest: %s" % [kinds])
		for chest: Dictionary in p["chests"]:
			var free := [Vector2i.LEFT, Vector2i.RIGHT, Vector2i.UP, Vector2i.DOWN].filter(func(w: Vector2i) -> bool: return gen.is_walkable(chest["cell"] + w))
			_check(free.size() >= 3, "the chest is easy to come to")
	BuildingShape.set_layout_version(was)


## A fort in the wild (FortShape): WallLayer gets its walls, and the way in is open.
func fort() -> void:
	var was := BuildingShape.layout_version
	BuildingShape.set_layout_version(9)
	var gen := WorldCache.shared(12, GameData.load_json("res://data/world_gen.json"))
	for c: Vector2i in [Vector2i(233, -44), Vector2i(441, 28)]:
		var p := gen.pois.poi_at(c)
		_check(String(p.get("type", "")) == "fort" and p.has("fort_3d"), "a fort stands at %s" % c)
		if not p.has("fort_3d"):
			continue
		var town := FortShape.of(gen, p)
		var kinds := {}
		for w: Dictionary in town.wall_pieces:
			kinds[w.kind] = kinds.get(w.kind, 0) + 1
			for i in (w.rect as Rect2i).get_area():
				var cell: Vector2i = w.rect.position + Vector2i(i % w.rect.size.x, i / w.rect.size.x)
				_check(not gen.is_walkable(cell), "nobody walks through the wall at %s" % cell)
		_check(kinds.get("tower") == 4 and kinds.get("gatehouse") == 2, "four towers and two gatehouses: %s" % kinds)
		_check(WallLayer.plan(town).gates.size() == 1, "one arch spans the gate")
		_check(FortShape.at(gen, c + Vector2i(0, p["radius"])) == town, "a cell of the wall finds its fort")
		var door: Vector2i = p["buildings"][0]["door_front"]
		var out: Vector2i = p["center"] + Vector2i(0, int(p["radius"]) + 1)
		_check(not GridPathfinder.find_path(gen, out, door, 24).is_empty(), "from the gate to the barracks' door")
	BuildingShape.set_layout_version(was)


## The sinkhole into the Corrupted Oasis (Maw3D).
func maw() -> void:
	var gen := WorldCache.shared(12, GameData.load_json("res://data/world_gen.json"))
	var c := Vector2i(-156, -418)
	var p := gen.pois.poi_at(c)
	_check(p.has("corrupted_oasis_kit"), "a Corrupted Oasis lies at %s" % c)
	if not p.has("corrupted_oasis_kit"):
		return
	var rect: Rect2i = p.corrupted_oasis_kit.crater.rect
	var off := Vector2(c) + Vector2(0.5, 0.5) - Vector2(rect.position) - Vector2(rect.size) * 0.5
	for dice in 6:
		_check(off.length() > Maw3D.mouth_at(off.angle(), dice) + 0.2, "the way in lies on firm ground")
	var made := Maw3D.build(p, c, func(_q: Vector2) -> float: return 0.0)
	_check((made.node as Node3D).get_child_count() > 8 and made.lamps.size() == 5, "rocks, floor, roots, plants and red light")
	var plants := 0
	for l: Array in made.loose:
		plants += l[1].size()
	_check(plants > 30, "a grove stands round it: %d plants" % plants)
	(made.node as Node3D).free()


## Every deed with all its furniture: each piece in the house, none in another, the door cell and the stairs free, a bed to lie in.
func own_home() -> void:
	for d: Dictionary in Housing.deeds():
		var h := House.new(String(d.id), Rect2i(Vector2i(10, 20), Housing.size_of(String(d.id))))
		for f: Dictionary in Housing.furniture_list():
			for i in int(f.get("max", 1)):
				h.add_furniture(String(f.id))
		var b := h.building_info("Nobody")
		var lay := HomeRooms.layout_of(b)
		_check(lay.floors.size() == (2 if h.stories() >= 2 else 1), "%s: its floors" % d.id)
		_check(HomeRooms.bed_of(b) != HomeRooms.NO_BED, "%s: a bed" % d.id)
		for f: Dictionary in lay.floors:
			var gone := {b.inside: true}
			for st: Dictionary in lay.floors[0].stairs:
				for c: Vector2i in st.cells + [st.foot_in, st.landing_in]:
					gone[c] = true
			var tags := {}
			for p: Dictionary in f.furniture:
				tags[p.tag] = true
				for i in p.size.x * p.size.y:
					var c: Vector2i = p.cell + Vector2i(i % p.size.x, i / p.size.x)
					_check(h.rect.has_point(c) and not gone.has(c), "%s: %s stands free at %s" % [d.id, p.tag, c])
					gone[c] = true
			if f.level == 0:
				_check((tags.has("hearth") != tags.has("forge")) and tags.has("table"), "%s: one fire and a table: %s" % [d.id, tags.keys()])
