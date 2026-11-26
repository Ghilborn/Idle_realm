extends RefCounted
## Wall runs (roadmap 14.11): every wall cell picks the fort piece that matches the way its wall runs.
## Run: Godot --headless --path . --script res://tests/run_tests.gd -- --only="wall"

var runner: Object


func _init(the_runner: Object) -> void:
	runner = the_runner


func _check(cond: bool, msg: String) -> void:
	runner.call("_check", cond, msg)


static func town_of(seed_value: int, layout_version: int) -> SettlementTown:
	var was := BuildingShape.layout_version
	BuildingShape.set_layout_version(layout_version)
	var data := GameData.load_json("res://data/settlements.json")
	var site := SettlementSite.synthetic("plain", SettlementLayout.site_size_for("city", data), seed_value)
	var lay := SettlementLayout.generate(hash([seed_value, "city"]), "city", site, data)
	var town := SettlementTown.new(Settlement.new(lay, -lay.size / 2), "Test", false, 1)
	BuildingShape.set_layout_version(was)
	return town


## Counts of wall cells by (piece id suffix) and the problems found, for one town.
static func scan(town: SettlementTown, verbose: bool = false) -> Dictionary:
	var K := SettlementLayout.Kind
	var res := {"walls": 0, "bad": [], "ids": {}}
	for p: Dictionary in town.wall_pieces:
		if String(p["kind"]) != "wall":
			continue
		var q := p.duplicate()
		q.merge(WallBlock.kit_info(town, q))
		var c: Vector2i = (p["rect"] as Rect2i).position
		var isw := func(d: Vector2i) -> bool:
			var lc: Vector2i = c + d - town.origin
			if not town.layout.has(lc):
				return false
			var k := int(town.layout.kind[town.layout.idx(lc)])
			return k == K.WALL or k == K.TOWER or k == K.GATE or k == K.WATER_GATE
		var ax: bool = isw.call(Vector2i(1, 0)) or isw.call(Vector2i(-1, 0))
		var ay: bool = isw.call(Vector2i(0, 1)) or isw.call(Vector2i(0, -1))
		var pcs := WallBlock.kit_pieces(q)
		var id := String(pcs[0]["id"])
		res["walls"] += 1
		var tail := id.substr(id.length() - 1) if not id.ends_with("corner") else "C"
		res["ids"][tail] = int(res["ids"].get(tail, 0)) + 1
		var want := "C" if ax and ay else ("R" if ay else ("L" if ax else "?"))
		if want == "?" or want != tail:
			(res["bad"] as Array).append("%s nb=%d want %s got %s" % [c, int(q["nb"]), want, id])
	return res


func runs() -> void:
	for args: Array in [[7, 5], [1, 5], [42, 5], [7, 4]]:
		var town := town_of(args[0], args[1])
		var r := scan(town)
		var bad: Array = r["bad"]
		_check(int(r["walls"]) > 20, "seed %d layout %d: %d wall cells" % [args[0], args[1], int(r["walls"])])
		_check(bad.is_empty(), "seed %d layout %d: %d of %d wall cells off their run: %s" % [args[0], args[1], bad.size(), int(r["walls"]), str(bad.slice(0, 6))])
		print("WALLS seed=%d v=%d ids=%s bad=%d %s" % [args[0], args[1], str(r["ids"]), bad.size(), str(bad.slice(0, 8))])
