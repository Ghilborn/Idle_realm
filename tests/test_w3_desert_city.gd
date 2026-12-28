extends RefCounted
## World rebuild: the sample of a desert city (DesertCity, S5-36). Found by tests/run_tests.gd.

const SEED := 7
const CITY := Vector2i(-116, -631)

var runner: Object


func _init(the_runner: Object) -> void:
	runner = the_runner


func _check(cond: bool, msg: String) -> void:
	runner.call("_check", cond, msg)


func cases() -> Array:
	return [
		["world3d: a desert city wears sand, clay tiles and flat roofs", all],
	]


func all() -> void:
	DesertCity.on = -1
	_check(DesertCity.wanted(), "a desert city does not wear its own look")
	DesertCity.on = 0
	BuildingKit.forget_looks()
	var g := WorldCache.shared(SEED, runner.get("_world_cfg"))
	var town := TerrainArt.town_at(g, CITY)
	var before := _looks(town)
	_check(before.styles.has("timber") and before.styles.has("log"), "the city stands as in green country: %s" % before.styles)
	DesertCity.on = 1
	DesertCity.begin(g)
	var now := _looks(town)
	_check(not now.styles.has("timber") and not now.styles.has("log"), "houses of timber or logs in the desert: %s" % now.styles)
	for s: String in ["adobe", "sandstone", "fieldstone", "castlestone"]:
		_check(now.styles.has(s), "no house of %s: %s" % [s, now.styles])
	for sheet: String in now.roofs:
		_check(sheet.ends_with("_clay"), "a pitched roof of %s" % sheet)
	_check(not DesertCity.is_house({"rect": Rect2i(g.town.spawn_cell, Vector2i(8, 8))}), "the home city lies in no desert")
	var kinds := {}
	for k: Dictionary in Ground3D.kinds():
		kinds[int(k.number)] = k
	for from: String in (DesertCity.cfg().ground as Dictionary):
		var to: Dictionary = kinds[DesertCity.ground(int(from))]
		_check(float(to.grass) == 0.0, "%s becomes %s, where grass grows" % [kinds[int(from)].name, to.name])
	for list: Array in (DesertCity.cfg().plants as Dictionary).values():
		for p: Array in list:
			_check(ResourceLoader.exists(Pieces3D.FILES % p[0]) and Pieces3D.about().has(p[0]), "no piece %s" % p[0])
			_check(Plants3D.is_solid(p[0]) and not Plants3D.is_tree(p[0]), "%s is drawn with leaves" % p[0])
	for code: String in (PieceLayer.cfg().plants as Dictionary):
		_check((DesertCity.cfg().plants as Dictionary).has(code), "nothing grows in the desert for planting %s" % code)
	DesertCity.on = 0
	BuildingKit.forget_looks()
	_check(_looks(town).styles == before.styles, "the city keeps something of the desert")
	DesertCity.on = -1
	DesertCity._gen = null
	BuildingKit.forget_looks()


func _looks(town: SettlementTown) -> Dictionary:
	var styles := {}
	var roofs := {}
	for b: Dictionary in town.buildings:
		if b.has("set") or bool(b.get("plot", false)):
			continue
		var lk := BuildingKit.look(b)
		var s := String(lk.get("k4", "none"))
		styles[s] = int(styles.get(s, 0)) + 1
		if s != "none" and not lk.get("k4_flat", false):
			roofs[String(BuildingKit.steep_plan(b, lk, BuildingShape.parts_of(b)).sheet)] = true
	return {"styles": styles, "roofs": roofs}
