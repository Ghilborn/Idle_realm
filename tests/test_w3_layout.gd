extends RefCounted
## World rebuild, stage 3: layout version 9 (S3-01, S3-02). Run from tests/run_tests.gd (cases() lists the tests).
## Version 9 stays behind BuildingShape.set_layout_version(9) and the option --layout=9 until S3-07; the towns of today must not change by it.

## Settlement of version 8 -> its layout_hash() before version 9 was begun (world3d 9a52039b).
const TODAY := {"city 7": 1027566203, "city 9": 1260167443, "crossroads 7": 2483384316, "crossroads 9": 3547207223, "home 7": 3761612084, "home 9": 2596789666, "lakefront 7": 941324412, "lakefront 9": 1853525218, "mining 7": 3053320446, "mining 9": 3932785643, "tjunction 7": 775007693, "tjunction 9": 4045242587, "trader 7": 929664293, "trader 9": 3723344811, "village 7": 1408945275, "village 9": 1254433144, "yjunction 7": 3144244411, "yjunction 9": 3548941855}

var runner: Object


func _init(the_runner: Object) -> void:
	runner = the_runner


func cases() -> Array:
	return [["world3d: old layouts stay the same", old_ones_stay], ["world3d: lots are big enough", big_enough], ["world3d: what stands where in the new towns", who_stands], ["world3d: the new city holds all it needs", all_there], ["world3d: new and old worlds are cached apart", cached_apart], ["world3d: the castle of a new city has its gate in a straight stretch of wall", castle_gate_is_straight], ["world3d: an arch spans every gate of a new city", every_gate_has_an_arch], ["world3d: a new city gets a finished castle with its gate to the south", castle_is_finished]]


func _check(cond: bool, msg: String) -> void:
	runner.call("_check", cond, msg)


static func _made(tier: String, kind: String, seed_value: int, shape := "") -> SettlementLayout:
	var data := GameData.load_json("res://data/settlements.json")
	if tier == "town":
		data = SettlementLayout.town_data(data, {"axis": "x" if seed_value % 2 == 0 else "y", "shape": shape, "side": 1, "fwd": 1})
	return SettlementLayout.generate(seed_value, tier, SettlementSite.synthetic(kind, SettlementLayout.site_size_for(tier, data), seed_value), data)


func old_ones_stay() -> void:
	var got := {}
	for s: int in [7, 9]:
		var gen: WorldGenerator = WorldCache.shared(s, runner.get("_world_cfg"))
		got["home %d" % s] = gen.town.settlement.layout.layout_hash() if gen.town.get("settlement") != null else gen.town.layout.layout_hash()
		got["city %d" % s] = _made("city", "river", s).layout_hash()
		got["village %d" % s] = _made("village", "plain", s).layout_hash()
		for shape: String in ["trader", "crossroads", "tjunction", "yjunction", "lakefront", "mining"]:
			got["%s %d" % [shape, s]] = _made("town", "plain", s, shape).layout_hash()
	if TODAY.is_empty():
		print("TODAY ", JSON.stringify(got))
	for k: String in TODAY:
		_check(int(got.get(k, 0)) == int(TODAY[k]), "version 8 has changed: %s is %d, was %d" % [k, int(got.get(k, 0)), int(TODAY[k])])


## Version 9: every building has at least the smallest size of its set or of sizes_v9, on ground of its own with the yard of yards_v9, and its door is reached.
func big_enough() -> void:
	BuildingShape.set_layout_version(SettlementLayout.NEW_LOTS)
	var seen := {}
	for want: Array in [["city", "river", 7, ""], ["village", "plain", 7, ""], ["village", "plain", 9, ""], ["town", "plain", 7, "trader"], ["town", "plain", 9, "lakefront"], ["town", "plain", 12, "mining"]]:
		var lay := _made(want[0], want[1], want[2], want[3])
		var tag := "%s %s %d" % [want[0], want[3], want[2]]
		var lots: Array[Rect2i] = []
		for b in lay.buildings:
			var type := String(b.type)
			var sizes := lay._size_of(type)
			if sizes[0].x == 0 or type == "castle":
				continue  # (types that are no longer built: S3-02 leaves them out)
			seen[type] = true
			var f := SettlementLayout.DIR_NAMES.find(String(b.facing))
			var size := BuildingShape.local_size(b.rect, f)
			var own := Vector2i.ZERO  # a finished building has a size of its own, and there are several of a type
			if String(b.get("set", "")) != "":
				own = BuildingShape.local_size(Rect2i(Vector2i.ZERO, SetCatalogue.rect_for(b.set, b.facing)), f) - Vector2i(sizes[0].x, sizes[1].x)
				sizes = [sizes[0] + Vector2i.ONE * own.x, sizes[1] + Vector2i.ONE * own.y]
			_check(size.x >= sizes[0].x and size.x <= sizes[0].y and size.y >= sizes[1].x, "%s: %s is %s, wants %s" % [tag, type, size, sizes])
			if not b.has("lot"):
				_check(type in ["farmhouse", "barn"], "%s: %s has no ground of its own" % [tag, type])  # (a farmstead by the road has the open country)
				continue
			var lot := BuildingShape.local_size(b.lot, f)
			var least := lay.min_footprint(type) + own
			_check(lot.x >= least.x and lot.y >= least.y and (b.lot as Rect2i).encloses(b.rect), "%s: the lot of %s is %s, wants %s" % [tag, type, lot, least])
			for other in lots:
				_check(not other.intersects(b.lot), "%s: two lots share ground (%s)" % [tag, type])
			lots.append(b.lot)
			var front := lay.street_front(b)
			_check(lay.has(front) and SettlementLayout.is_street_kind(lay.kind[lay.idx(front)]), "%s: no way from the street to the door of %s" % [tag, type])
		for p in lay.problems:
			_check(p.begins_with("no room") or p.begins_with("no shore") or p.begins_with("no rock"), "%s: %s" % [tag, p])
	BuildingShape.set_layout_version(BuildingShape.CURRENT)
	_check(seen.size() >= 20, "only %d types seen" % seen.size())


## Version 9: no trade that the owner dropped, a finished building where there is one, with its door on the street and none like it near by; the
## kit has all pieces for the others; nothing of timber or logs in the desert.
const OWN_WAY := ["castle", "farmhouse", "barn"]  # their wards still place these without a drawn layout (to do, once the owner has approved the layouts)


func who_stands() -> void:
	BuildingShape.set_layout_version(SettlementLayout.NEW_LOTS)
	var gone: Array = GameData.load_json("res://data/settlements.json").not_placed_v9
	for want: Array in [["city", "river", 7, ""], ["city", "plain", 9, ""], ["village", "plain", 12, ""], ["town", "plain", 7, "crossroads"], ["town", "plain", 9, "lakefront"], ["town", "plain", 12, "mining"]]:
		var lay := _made(want[0], want[1], want[2], want[3])
		var tag := "%s %s %d" % [want[0], want[3], want[2]]
		for type: String in ["tavern"] + ([] if want[0] == "village" else ["blacksmith"]):  # (room for all of them comes with S3-03 and S3-04)
			_check(lay.count_type(type) >= 1 or lay.problems.has("no room for " + type), "%s: no %s, and nobody says so" % [tag, type])
		for b in lay.buildings:
			var type := String(b.type)
			_check(not type in gone, "%s: a %s stands there" % [tag, type])
			var id := String(b.get("set", ""))
			if id == "" and SetCatalogue.has(type):
				_check(type in OWN_WAY, "%s: a %s without its drawn layout" % [tag, type])
			elif SetCatalogue.has(type):
				_check(id in SetCatalogue.ids_for(type) and (b.rect as Rect2i).size == SetCatalogue.rect_for(id, b.facing), "%s: %s is no finished building (%s)" % [tag, type, id])
				_check(b.door == SetCatalogue.door_at(id, b.facing, b.rect), "%s: the door of %s" % [tag, id])
				_check(SetCatalogue.from_kit(id) or b.skin in SetCatalogue.info(id).skins and b.dress in SetCatalogue.info(id).dress, "%s: %s wears %s, %s" % [tag, id, b.get("skin", ""), b.get("dress", "")])
			if b.has("lot"):
				_check(not lay.yard_cells(b).is_empty() and b.yard_kind in ["garden", "work", "storage"], "%s: %s has no yard" % [tag, type])
	var gen: WorldGenerator = WorldCache.shared(7, runner.get("_world_cfg"))
	var bad := {}
	var flat := 0
	for b: Dictionary in gen.town.buildings:
		if bool(b.get("placeholder", false)) and not bool(b.get("plot", false)) and String(b.type) != "castle":
			for lack in KitHouse.lacks(b):
				bad[lack] = true
	_check(bad.is_empty(), "the kit lacks %s" % [bad.keys()])
	var styles := DesertCity.styles({"timber": 0.4, "log": 0.3, "fieldstone": 0.3})
	_check(DesertCity.wanted() and not styles.has("timber") and not styles.has("log"), "timber or logs in the desert: %s" % styles)
	BuildingShape.set_layout_version(BuildingShape.CURRENT)


## A world made in version 9 is cached as one, also when the switch is back at today's version by the time it is saved.
func cached_apart() -> void:
	BuildingShape.set_layout_version(SettlementLayout.NEW_LOTS)
	var gen := WorldGenerator.new(7, runner.get("_world_cfg"))
	BuildingShape.set_layout_version(BuildingShape.CURRENT)
	_check(int(WorldCache.key_for(7, gen)["layout"]) == SettlementLayout.NEW_LOTS, "a version 9 world is cached as version %s" % WorldCache.key_for(7, gen)["layout"])
	_check(WorldCache.test_file(7, gen) != WorldCache.test_file(7), "worlds of two layout versions share one cache file")
	var now := WorldGenerator.new(7, runner.get("_world_cfg"))
	_check(now.town != gen.town, "a world of today is handed the version 9 city kept in memory")
	_check(int(now.town.settlement.layout.layout_hash()) == int(TODAY["home 7"]), "today's home city differs after a version 9 world was made")


## Version 9: every trade, guild and landmark has its place in a city, with homes enough and some lots left green; towns have their core.
func all_there() -> void:
	BuildingShape.set_layout_version(SettlementLayout.NEW_LOTS)
	var real: SettlementLayout = WorldGenerator.new(3, runner.get("_world_cfg")).town.settlement.layout  # (its one shore slants: the pier that needs a second look)
	_check(real.size.x == SettlementLayout.site_size_for("city", GameData.load_json("res://data/settlements.json")).x and real.size.x > 240, "the city of version 9 has the old site")
	_check(real.problems.is_empty() and not real.docks.is_empty(), "world 3: %s, %d piers" % [real.problems, real.docks.size()])
	for want: Array in [["city", "river", 9, ""], ["city", "coast", 7, ""], ["town", "plain", 7, "crossroads"], ["town", "plain", 9, "trader"], ["town", "plain", 12, "tjunction"]]:
		var lay := _made(want[0], want[1], want[2], want[3])
		var tag := "%s %s %d" % [want[0], want[3], want[2]]
		_check(lay.problems.is_empty(), "%s: %s" % [tag, lay.problems])
		if want[0] == "city":
			for type: String in ["castle", "temple", "bank", "warriors_guild", "mages_guild", "rangers_guild", "tavern", "blacksmith", "hospital", "jail", "stables"]:
				_check(lay.count_type(type) == 1, "%s: %d of %s" % [tag, lay.count_type(type), type])
			var homes := lay.count_type("house") + lay.count_type("villa") + lay.count_type("shack")
			_check(homes >= 28, "%s: only %d homes" % [tag, homes])
			_check(lay.greens.size() >= 4, "%s: only %d lots left green" % [tag, lay.greens.size()])
	BuildingShape.set_layout_version(BuildingShape.CURRENT)


## The street to the castle broke through the corner of its wall in this city, where no arch can stand.
func castle_gate_is_straight() -> void:
	BuildingShape.set_layout_version(SettlementLayout.NEW_LOTS)
	var lay := _made("city", "river", 11)
	BuildingShape.set_layout_version(BuildingShape.CURRENT)
	var gates: Array = lay.gates.filter(func(g: Dictionary) -> bool: return g.type == "castle_gate")
	_check(gates.size() == 1, "%d castle gates" % gates.size())
	for g: Dictionary in gates:
		var r := Rect2i(lay.cell(int(g.members[0])), Vector2i.ONE)
		for j in g.members:
			r = r.merge(Rect2i(lay.cell(int(j)), Vector2i.ONE))
		_check(mini(r.size.x, r.size.y) == 1 and maxi(r.size.x, r.size.y) in range(5, 10), "a castle gate of %s cells" % r.size)
	_check(lay.problems.is_empty(), "problems: %s" % [lay.problems])


## By the shore a road broke through a corner of the town's wall that has no tower (coast 4), and a street that swings past the castle's gate left no
## room for one of its two towers (coast 3 and 18). Every gate lies straight, wide enough for a street, with a tower at both ends: then WallLayer.plan spans it.
func every_gate_has_an_arch() -> void:
	for want: Array in [["city", "coast", 4], ["city", "coast", 3], ["city", "coast", 18]]:
		BuildingShape.set_layout_version(SettlementLayout.NEW_LOTS)
		var lay := _made(want[0], want[1], want[2])
		BuildingShape.set_layout_version(BuildingShape.CURRENT)
		var at := "%s %s %d" % want
		var towers: Array = lay.towers.map(func(t: Dictionary) -> Rect2i: return t.rect)
		var gates: Array = lay.gates.filter(func(g: Dictionary) -> bool: return g.type in ["gate", "castle_gate"])
		_check(gates.size() >= 3 and gates.filter(func(g: Dictionary) -> bool: return g.type == "castle_gate").size() == 1, "%s: %d gates" % [at, gates.size()])
		for g: Dictionary in gates:
			var r := Rect2i(lay.cell(int(g.members[0])), Vector2i.ONE)
			for j in g.members:
				r = r.merge(Rect2i(lay.cell(int(j)), Vector2i.ONE))
			var way := Vector2i(1, 0) if r.size.x > r.size.y else Vector2i(0, 1)
			_check(mini(r.size.x, r.size.y) == 1 and maxi(r.size.x, r.size.y) in range(5, 10), "%s: a %s of %s cells" % [at, g.type, r.size])
			for end: Vector2i in [r.position - way, r.end - Vector2i.ONE + way]:
				_check(towers.any(func(t: Rect2i) -> bool: return t.has_point(end)), "%s: no tower at %s beside the %s" % [at, end, g.type])
		_check(lay.problems.is_empty() and lay.castle_reachable_by_main_street() and lay.validate().is_empty(), "%s: %s %s" % [at, lay.problems, lay.validate()])


func castle_is_finished() -> void:
	var seen := {}
	for want: Array in [["city", "river", 1], ["city", "plain", 2], ["city", "coast", 7]]:
		BuildingShape.set_layout_version(SettlementLayout.NEW_LOTS)
		var lay := _made(want[0], want[1], want[2])
		BuildingShape.set_layout_version(BuildingShape.CURRENT)
		var b: Dictionary = lay.buildings[0]
		var at := "%s %s %d" % want
		seen[b.get("set", "")] = true
		_check(b.type == "castle" and String(b.get("set", "")).begins_with("castle_") and b.facing == "S", "%s: %s %s facing %s" % [at, b.type, b.get("set", "no set"), b.facing])
		_check(b.has("set") and SetCatalogue.rect_for(b.set, "S") == (b.rect as Rect2i).size and SetCatalogue.door_at(b.set, "S", b.rect) == b.door, at + ": the castle does not fill its ground")
		_check(lay.castle_reachable_by_main_street() and lay.validate().is_empty(), "%s: %s" % [at, lay.validate()])
		_check(not Settlement._door_in_court(b) or Settlement.new(lay).buildings[0].get("set", "") == b.get("set", ""), at + ": the town does not know which castle it has, so it has no rooms")
	for set_id: String in ["castle_stepped", "castle_towers", "castle_court"]:  # (one wrong entry stops the whole view)
		for f: Dictionary in GameData.load_json("res://data/world3d/sets/%s.json" % set_id)["front"]["floors"]:
			for e: Dictionary in f["furniture"]:
				_check(e["facing"] is String and String(e["facing"]) in InteriorLayout.DIR_NAMES, "%s: %s faces %s" % [set_id, e["tag"], e["facing"]])
	_check(seen.size() > 1, "every city has the same castle: %s" % [seen.keys()])
