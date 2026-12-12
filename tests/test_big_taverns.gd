extends RefCounted
## Big taverns (layout version 7, owner 2026-12-11, the mock-up build/mockups/tavern/tavern_v1.png): every tavern lot of a
## city, town or village is at least 16 x 11 and its taproom holds at least 3 booths, 2 round tables with 4 chairs each, a bar of
## 4 cells with 4 stools, a hearth, and seats for the 8 patrons; the NPC lists name at least 8 patrons; the pieces are drawn
## from the kit; layout 6 worlds keep their small taverns. Run from tests/run_tests.gd.

var runner: Object

const SEEDS: Array[int] = [7, 12]


func _init(the_runner: Object) -> void:
	runner = the_runner


func _check(cond: bool, msg: String) -> void:
	runner.call("_check", cond, msg)


func _layout(seed_value: int, tier: String) -> SettlementLayout:
	var data := GameData.load_json("res://data/settlements.json")
	var site := SettlementSite.synthetic("plain", SettlementLayout.site_size_for(tier, data), seed_value)
	return SettlementLayout.generate(seed_value, tier, site, data)


## The ground-floor taproom of an interior layout: {cells, counts by tag, bar length, seats in the room}.
func _taproom(lay: Dictionary) -> Dictionary:
	var f0: Dictionary = (lay["floors"] as Array)[0]
	var room := -1
	var cells := 0
	for rm: Dictionary in f0["rooms"]:
		if String(rm["type"]) == "taproom":
			room = int(rm["id"])
			cells = (rm["cells"] as Array).size()
	var counts := {}
	var bar := 0
	for p: Dictionary in f0["furniture"]:
		if int(p["room"]) != room:
			continue
		counts[p["tag"]] = int(counts.get(p["tag"], 0)) + 1
		if String(p["tag"]) == "bar_counter":
			bar = maxi((p["size"] as Vector2i).x, (p["size"] as Vector2i).y)
	var seats := 0
	for s: Dictionary in lay["seats"]:
		if int(s["room"]) == room and int(s["floor"]) == 0:
			seats += 1
	return {"room": room, "cells": cells, "counts": counts, "bar": bar, "seats": seats}


func _holds(lay: Dictionary, tag: String) -> void:
	_check(not bool(lay.get("empty", true)), "%s: the tavern is laid out" % tag)
	if bool(lay.get("empty", true)):
		return
	var t := _taproom(lay)
	var c: Dictionary = t["counts"]
	_check(int(c.get("booth", 0)) >= 3, "%s: %d booths (3 wanted)" % [tag, int(c.get("booth", 0))])
	_check(int(c.get("round_table", 0)) >= 2, "%s: %d round tables (2 wanted)" % [tag, int(c.get("round_table", 0))])
	_check(int(c.get("taproom_chair", 0)) >= 4 * int(c.get("round_table", 0)), "%s: %d chairs for %d round tables" % [tag, int(c.get("taproom_chair", 0)), int(c.get("round_table", 0))])
	_check(int(c.get("bar_counter", 0)) >= 1 and int(t["bar"]) >= 4, "%s: bar of %d cells (4 wanted)" % [tag, int(t["bar"])])
	_check(int(c.get("stool", 0)) >= 4, "%s: %d stools (4 wanted)" % [tag, int(c.get("stool", 0))])
	_check(int(c.get("taproom_hearth", 0)) >= 1, "%s: a hearth" % tag)
	_check(int(t["seats"]) >= 8, "%s: %d seats in the taproom (8 patrons wanted)" % [tag, int(t["seats"])])
	_check(int(t["cells"]) >= 80, "%s: taproom of %d cells (80 wanted)" % [tag, int(t["cells"])])
	_check((lay["problems"] as Array).is_empty(), "%s: layout problems %s" % [tag, lay["problems"]])
	# The mock-up's hall: booths only against a back wall of the building (facing SW or SE), nothing but the taproom on the ground floor.
	var f0: Dictionary = (lay["floors"] as Array)[0]
	_check((f0["rooms"] as Array).size() == 1, "%s: %d rooms on the ground floor (one hall wanted)" % [tag, (f0["rooms"] as Array).size()])
	var rect: Rect2i = lay["rect"]
	for p: Dictionary in f0["furniture"]:
		if String(p["tag"]) == "booth":
			var r := Rect2i(p["cell"], p["size"])
			var back := (String(p["facing"]) == "S" and r.position.y <= rect.position.y + 1) or (String(p["facing"]) == "E" and r.position.x <= rect.position.x + 1)
			_check(back, "%s: a booth at %s facing %s is not against a back wall" % [tag, r, p["facing"]])
		_check(not ["bed", "chest"].has(String(p["tag"])), "%s: a %s on the taproom floor" % [tag, p["tag"]])


func all() -> void:
	var was := BuildingShape.layout_version
	BuildingShape.set_layout_version(BuildingShape.CURRENT)
	_check(BuildingShape.CURRENT >= 7, "new games use layout version 7 or later")
	# 1. A tavern on every lot size the layouts give (either way round, one or two storeys, every facing).
	for sz: Vector2i in [Vector2i(16, 11), Vector2i(11, 16), Vector2i(18, 12), Vector2i(12, 18)]:
		for f in ["S", "E", "N", "W"]:
			var b := {"id": 900 + sz.x, "sid": 1, "type": "tavern", "rect": Rect2i(10, 10, sz.x, sz.y), "door": Vector2i(10 + sz.x / 2, 10 + sz.y / 2),
				"facing": f, "stories": 2}
			_holds(InteriorLayout.generate(b, sz.x * 7 + sz.y), "lot %s facing %s" % [sz, f])
	# 2. The taverns the layouts actually place: lot size, and the same on the interior.
	var seen := 0
	for seed_value in SEEDS:
		for tier in ["city", "village"]:
			var lay := _layout(seed_value, tier)
			for b: Dictionary in lay.buildings:
				if String(b.type) != "tavern":
					continue
				seen += 1
				var s: Vector2i = Rect2i(b.rect).size
				_check((s.x >= 16 and s.y >= 11) or (s.x >= 11 and s.y >= 16), "%s seed %d: tavern lot %s is smaller than 16 x 11" % [tier, seed_value, s])
	_check(seen >= 3, "the layouts hold taverns (%d)" % seen)
	# 3. The people: patrons of the city extras and of the village tavern.
	var rc: Dictionary = GameData.load_json("res://data/settlement/roles.json")
	var patrons := 0
	for ex: Dictionary in (rc.get("extras", {}) as Dictionary).get("tavern", []):
		if String(ex["role"]) == "patron":
			patrons += int(ex.get("count_v7", ex.get("count", 0)))
	_check(patrons >= 8, "the city tavern extras name %d patrons (8 wanted)" % patrons)
	var vt: Array = (GameData.load_json("res://data/settlement/townsfolk.json").get("village", {}) as Dictionary).get("tavern_npcs_v7", [])
	_check(vt.count("patron") >= 8 and vt.has("innkeeper") and vt.has("barmaid"), "the village tavern has an innkeeper, a barmaid and 8 patrons")
	# 4. The kit draws the pieces (booth in every facing, the round table, the stool, the chair).
	for tag in ["booth", "round_table", "stool", "taproom_chair"]:
		for fi in 4:
			_check(InteriorView.sprite_id(tag, fi) != "", "no sprite for %s facing %d" % [tag, fi])
	# 5. Layout 6 worlds keep their small taverns.
	BuildingShape.set_layout_version(6)
	var old := InteriorLayout.generate({"id": 901, "sid": 1, "type": "tavern", "rect": Rect2i(10, 10, 11, 8), "door": Vector2i(15, 14), "facing": "S", "stories": 2}, 5)
	if not bool(old.get("empty", true)):
		_check(int(_taproom(old)["counts"].get("booth", 0)) == 0, "a layout 6 tavern has no booths")
	for b: Dictionary in _layout(7, "village").buildings:
		if String(b.type) == "tavern":
			var s6: Vector2i = Rect2i(b.rect).size
			_check(s6.x * s6.y < 16 * 11, "layout 6: the village tavern keeps its small lot (%s)" % s6)
	BuildingShape.set_layout_version(was)
