extends RefCounted
## World rebuild: no small roof stands by itself beside the main one (JoinedRoof, for the styles in KitHouse.JOINED). Run from tests/run_tests.gd.

const PLAIN := preload("res://scripts/world/roof_plan.gd")
const TURNED := preload("res://scripts/world3d/turned_roof.gd")
## The footprints of sandstone houses that had one, in the cities and towns of the worlds 1, 7, 9 and 12.
const HOUSES := [[[0, 2, 9, 4], [2, 0, 7, 2]], [[0, 0, 9, 4], [2, 4, 7, 2]], [[3, 0, 4, 12], [0, 2, 3, 10]], [[2, 0, 4, 8], [0, 0, 2, 6]], [[0, 0, 7, 3], [2, 3, 5, 2]],
	[[0, 0, 4, 9], [4, 2, 2, 7]], [[3, 0, 5, 10], [0, 0, 3, 8]], [[3, 0, 5, 12], [0, 0, 3, 10]], [[0, 0, 12, 4], [0, 4, 9, 4]], [[0, 0, 4, 8], [4, 2, 2, 6]],
	[[0, 0, 4, 9], [4, 0, 3, 7]], [[0, 3, 12, 5], [2, 0, 8, 3]], [[3, 0, 4, 10], [0, 0, 3, 7]], [[3, 0, 4, 11], [0, 2, 3, 7]], [[0, 3, 12, 4], [0, 0, 7, 3]]]

var runner: Object


func _init(the_runner: Object) -> void:
	runner = the_runner


func cases() -> Array:
	return [["world3d: no roof stands by itself beside the main one", no_lone_roof], ["world3d: only a house with a lone roof is planned anew", turned_roof], ["world3d: adobe keeps its own clay roof", adobe_roof]]


func _check(cond: bool, msg: String) -> void:
	runner.call("_check", cond, msg)


func no_lone_roof() -> void:
	var cfg: Dictionary = (GameData.load_json("res://data/building_kit.json") as Dictionary).roofs
	var before := 0
	for i in HOUSES.size() * 2:
		var parts: Array[Rect2i] = []
		for q: Array in HOUSES[i / 2]:
			parts.append(Rect2i(q[0] - 20, q[1] + 30, q[2], q[3]))
		var side := "+x" if i % 2 == 0 else "+y"  # (a square main part turns its ridge to the door)
		before += JoinedRoof.lone(PLAIN.make(parts, "house", i, side, cfg)).size()
		var plan := JoinedRoof.make(parts, "house", i, side, cfg)
		_check(JoinedRoof.lone(plan).is_empty(), "%s: a roof by itself" % [parts])
		_check(plan.supported and plan.check().is_empty(), "%s: %s %s" % [parts, plan.unsupported, plan.check()])  # (all is covered, one main ridge, the others square to it)
		for k: int in plan.prims.size():  # a wing's ridge has its tiles all the way to where the main slope is as high
			if k == plan.dominant:
				continue
			var caps: Array = plan.pieces.filter(func(p: Dictionary) -> bool: return String(p.id).begins_with("r%s_cap" % "xy"[int(plan.prims[k].axis)]))
			var own: Rect2i = plan.prims[k].own
			_check(caps.size() >= own.size[int(plan.prims[k].axis)] + 1, "%s: the ridge of a wing stops short" % [parts])
	_check(before >= HOUSES.size(), "RoofPlan has changed: only %d roofs by themselves" % before)
	_check(KitHouse.planner("sandstone") == JoinedRoof and KitHouse.planner("timber") == TURNED and KitHouse.planner("castlestone") == PLAIN, "who plans which roofs")


## The styles approved earlier (things.json "turned_roofs"): a house with a roof by itself is planned anew and says so, every other one stays as it was.
func turned_roof() -> void:
	var cfg: Dictionary = (GameData.load_json("res://data/building_kit.json") as Dictionary).roofs
	var anew := 0
	var kept := 0
	var more: Array = HOUSES + [[[0, 0, 7, 3]], [[0, 0, 4, 8], [4, 5, 5, 3]], [[0, 0, 9, 4], [0, 4, 3, 6]], [[0, 0, 10, 4], [3, 4, 4, 4]]]
	for i in more.size() * 2:
		var parts: Array[Rect2i] = []
		for q: Array in more[i / 2]:
			parts.append(Rect2i(q[0] - 20, q[1] + 30, q[2], q[3]))
		var side := "+x" if i % 2 == 0 else "+y"
		var old := PLAIN.make(parts, "house", i, side, cfg)
		var plan: RefCounted = TURNED.make(parts, "house", i, side, cfg)
		if JoinedRoof.lone(old).is_empty():
			kept += 1
			_check(plan.pieces == old.pieces and plan.sheet == old.sheet and not plan.has_meta("cover_of"), "%s: a good roof has changed" % [parts])
		else:
			anew += 1
			_check(JoinedRoof.lone(plan).is_empty() and plan.check().is_empty(), "%s: a roof by itself, %s" % [parts, plan.check()])
			_check(plan.get_meta("cover_of", "") == old.sheet, "%s: the covering is lost" % [parts])
	_check(anew >= HOUSES.size() and kept >= 6, "%d planned anew, %d kept" % [anew, kept])
	var on: Array = PieceLayer.cfg().turned_roofs
	PieceLayer.cfg()["turned_roofs"] = []
	_check(KitHouse.planner("timber") == PLAIN and KitHouse.planner("adobe") == PLAIN and KitHouse.planner("sandstone") == JoinedRoof, "the old roofs do not come back with an empty list")
	PieceLayer.cfg()["turned_roofs"] = on


## The clay tiles made for sandstone (2026-12-27) are not put on adobe houses.
func adobe_roof() -> void:
	for style: String in ["adobe", "sandstone"]:
		var view: Array = [{"id": "wall_plain_L", "sheet": "kit4/walls4_" + style, "u": 0.0, "v": 0.0, "z": 0.0, "role": "wall", "dir": Vector2i(0, 1)},
			{"id": "rx_mid", "sheet": "kit4/roofs_steep_clay", "u": 0.0, "v": 0.0, "z": 5.0, "role": "roof"}]
		for p: Dictionary in KitHouse.put_right(view, "house", [], 0):
			if p.role == "roof":
				var mesh := String(KitHouse.find(p.sheet, p.id).mesh[0])
				_check(mesh.begins_with("pantile_" if style == "adobe" else "clay_"), "%s has the roof %s" % [style, mesh])
