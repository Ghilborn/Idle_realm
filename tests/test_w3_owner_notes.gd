extends RefCounted
## The owner's notes of 28 December: bedrooms with all their walls, tidy shops, a village square of bare earth with its board and windmills.
## The runner finds cases() by itself.

var runner: Object


func _init(the_runner: Object) -> void:
	runner = the_runner


func _check(cond: bool, msg: String) -> void:
	runner.call("_check", cond, msg)


func cases() -> Array:
	return [["world3d: nothing leans on a wall that is not there", walls], ["world3d: a village has a bare square, a board and windmills outside", village],
		["world3d: skulls and stones lie only between the dunes", debris],
		["world3d: a house that opens round the hero keeps low walls all round", low_walls]]


func low_walls() -> void:
	var was := BuildingShape.layout_version
	BuildingShape.set_layout_version(9)
	var styles := {}
	for b: Dictionary in WorldCache.shared(7, GameData.load_json("res://data/world_gen.json")).town.buildings:
		var style := KitHouse.style_of(b)
		if styles.has(style) or not KitHouse.has_style(style) or not Interiors.handles(b) or b.get("plot", false) or not KitHouse.rim_ready(b):
			continue
		styles[style] = true
		var parts: Dictionary = KitHouse.rim_made(b).parts
		_check(parts.has(KitHouse.RIM), "%s in %s has no low walls" % [b.type, style])
		if not parts.has(KitHouse.RIM):
			continue
		var box: AABB = (parts[KitHouse.RIM][0] as Mesh).get_aabb()
		var size := Vector2((b.rect as Rect2i).size)
		_check(box.end.y > 0.4 and box.end.y < 0.8, "%s in %s: its low walls are %.2f high" % [b.type, style, box.end.y])
		_check(absf(box.size.x - size.x) < 0.9 and absf(box.size.z - size.y) < 0.9,
			"%s in %s: low walls %s round a house of %s" % [b.type, style, box.size, size])
	_check(styles.size() >= 3, "only the styles %s were looked at" % [styles.keys()])
	BuildingShape.set_layout_version(was)


func walls() -> void:
	var was := BuildingShape.layout_version
	BuildingShape.set_layout_version(9)
	var sum := {"homes": 0, "open": 0, "stores": 0, "rows": 0, "swords": 0, "smithies": 0, "ends": 0}
	for s: int in [7, 9]:
		for b: Dictionary in WorldCache.shared(s, GameData.load_json("res://data/world_gen.json")).town.buildings:
			if not b.type in ["house", "blacksmith", "general_store"] or b.get("plot", false) or not Interiors.handles(b):
				continue
			var f: Dictionary = Interiors.layout_of(b).floors[0]
			_one(b, f, "%s %d of world %d" % [b.type, b.sid, s], sum)
	BuildingShape.set_layout_version(was)
	print("    ", sum)
	# (From layout 9 on the homes of both cities are finished houses, whose rooms come from their own plans: tests/test_w3_set_plans.gd looks at those. The count holds
	# again wherever homes are still made in the game.)
	_check(sum.stores > 0 and sum.smithies > 0, "no store or no smithy to look at")
	_check(sum.open * 4 <= sum.homes, "%d of %d homes have no walls round the bed" % [sum.open, sum.homes])
	_check(sum.rows >= sum.stores, "a store without three tables in a row")
	_check(sum.ends * 10 >= sum.stores * 8, "%d of %d counters run up to a wall with one end" % [sum.ends, sum.stores])
	_check(sum.swords == sum.smithies * 2, "a smithy does not show its arms")


func _one(b: Dictionary, f: Dictionary, name_: String, sum: Dictionary) -> void:
	var room_of := {}
	for r: Dictionary in f.rooms:
		for c: Vector2i in r.cells:
			room_of[c] = r.id
	var open_ := {}
	for d: Dictionary in f.doors:
		if d.get("open", false):
			open_[[d.cell, d.to]] = true
			open_[[d.to, d.cell]] = true
	for p: Dictionary in f.furniture:
		if not p.tag in ["shelf", "bookshelf", "hutch", "wardrobe", "weapon_rack", "armour_figure", "keg_stack", "crate_stack"]:
			continue
		var back: Vector2i = {"N": Vector2i(0, 1), "E": Vector2i(-1, 0), "S": Vector2i(0, -1), "W": Vector2i(1, 0)}[p.facing]
		for c: Vector2i in Interiors.piece_cells(p):
			if room_of.has(c):
				_check(room_of.get(c + back, -1) != room_of[c] and not open_.has([c, c + back]), "%s: %s at %s has no wall behind it" % [name_, p.tag, c - b.rect.position])
	if b.type == "house":
		for r: Dictionary in f.rooms:
			if r.type == "bedroom":
				sum.homes += 1
				sum.open += int((f.doors as Array).any(func(d: Dictionary) -> bool: return d.get("open", false) and r.id in d.between))
	elif b.type == "general_store":
		var t: Array = f.furniture.filter(func(p: Dictionary) -> bool: return p.tag == "goods_table")
		sum.stores += 1
		sum.rows += int(t.size() == 3 and t.all(func(p: Dictionary) -> bool: return p.size == t[0].size and (p.cell.x == t[0].cell.x or p.cell.y == t[0].cell.y)))
		for p: Dictionary in f.furniture:
			if p.tag == "counter":
				var on := Vector2i(1, 0) if p.facing in ["S", "N"] else Vector2i(0, 1)
				sum.ends += int(room_of.has(p.cell - on) != room_of.has(p.cell + (p.size as Vector2i) * on))
	else:
		sum.smithies += 1
		sum.swords += f.furniture.filter(func(p: Dictionary) -> bool: return p.tag in ["display_swords", "display_armour"]).size()


func debris() -> void:
	var g: WorldGenerator = WorldCache.shared(7, GameData.load_json("res://data/world_gen.json"))
	var was := g.hills
	g.hills = RollingHills.new(g)
	var n := 0
	for y in range(-250, -200):
		for x in range(-350, -300):
			if ScatterLayer.debris_at(g, Vector2i(x, y)):
				n += 1
				_check(g.desert_dunes.dune_height(Vector2(x, y)) < 0.6, "something lies up on a dune at %d, %d" % [x, y])
	_check(n > 3 and n < 35, "%d things on 2500 cells of desert" % n)
	g.hills = was


func village() -> void:
	BuildingShape.set_layout_version(9)
	var g := WorldGenerator.new(1, runner.get("_world_cfg"))
	var p := g.pois.poi_at(Vector2i(336, 144))
	_check(p.get("type") == "village", "the village is gone")
	if p.get("type") == "village":
		var town: SettlementTown = p.town
		var n := {}
		for q: Dictionary in town.props:
			n[q.kind] = int(n.get(q.kind, 0)) + 1
			if q.kind == "windmill":
				_check(not town.plaza.grow(10).has_point(q.cell) and not g.is_walkable(q.cell), "a windmill in the middle, or one to walk through: %s" % q.cell)
		_check(n.get("windmill", 0) >= 1 and n.get("notice_board", 0) >= 1, "what stands there: %s" % n)
		for y in range(town.plaza.position.y, town.plaza.end.y):
			for x in range(town.plaza.position.x, town.plaza.end.x):
				_check(town.kind_at(Vector2i(x, y)) != SettlementTown.Kind.CLEARING, "grass in the square at %d, %d" % [x, y])
		_check(VillageTracks.lines(town).size() >= 3, "no tracks")
	BuildingShape.set_layout_version(BuildingShape.CURRENT)
