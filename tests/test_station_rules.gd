extends RefCounted
## Owner rules for trade stations (2026-12-07):
## - no station twice in one building;
## - the hero stands at every bench and table; only the loom and the spinning wheel get a seat;
## - (hands: Hero._hold_hammer shows the hammer at the forge only, nothing at any other station.)
## 2026-12-08: the cells in front of a bench stay open (its own chair only); one free cell at least between the cauldron
## and the alchemist table; the oven stands on a back wall of the building, facing SW or SE (S or E), its back on the wall.
## Run from tests/run_tests.gd.

var runner: Object

const DIRS: Array[Vector2i] = [Vector2i(0, -1), Vector2i(1, 0), Vector2i(0, 1), Vector2i(-1, 0)]
const NAMES: Array[String] = ["N", "E", "S", "W"]
const STATIONS := ["alchemist_table", "anvil", "cauldron", "cooking_pot", "drying_rack", "enchanter_table", "fletching_bench",
	"forge", "leather_bench", "loom", "oven", "scribe_table", "smelter", "spinning_wheel", "training_dummy", "workbench"]


func _init(the_runner: Object) -> void:
	runner = the_runner


func _check(cond: bool, msg: String) -> void:
	runner.call("_check", cond, msg)


func all() -> void:
	var pieces: Dictionary = InteriorLayout.rules().get("pieces", {})
	var seated: Array = []
	for tag: String in STATIONS:
		if bool((pieces.get(tag, {}) as Dictionary).get("seat_front", false)):
			seated.append(tag)
	seated.sort()
	_check(seated == ["loom", "spinning_wheel"], "station rules: only the loom and the spinning wheel are worked seated (%s)" % [seated])
	var types: Dictionary = GameData.load_json("res://data/settlement/building_types.json").get("types", {})
	var total := 0
	var dup := 0
	var sample := ""
	var blocked := 0
	var bsample := ""
	var close := 0
	var ovens := 0
	var bad_ovens := 0
	var osample := ""
	var nw := 0
	var nwsample := ""
	var lost := 0
	var loose := 0
	var loosesample := ""
	var lsample := ""
	for type: String in types:
		var has := false
		for room_tags: Variant in (types[type].get("furniture", {}) as Dictionary).values():
			for t: Variant in room_tags:
				has = has or STATIONS.has(String(t))
		if not has:
			continue
		for w in [7, 9, 11]:
			for h in [7, 10]:
				for f in ["S", "E"]:
					for st in [1, 2]:
						var b := {"id": 500 + w * 10 + h, "sid": 1, "type": type, "rect": Rect2i(10, 10, w, h), "door": Vector2i(10 + w / 2, 10 + h / 2),
							"facing": f, "stories": st}
						var lay := InteriorLayout.generate(b, w * 7 + h)
						if bool(lay.get("empty", true)):
							continue
						total += 1
						var seen := {}
						for fl: Dictionary in lay["floors"]:
							var furn: Array = fl["furniture"]
							for p: Dictionary in furn:
								var tg := String(p["tag"])
								var r := Rect2i(p["cell"], p["size"])
								var pf := NAMES.find(String(p["facing"]))
								if bool((pieces.get(tg, {}) as Dictionary).get("front_clear", false)):
									for c: Vector2i in InteriorLayout._front_row(r, pf):
										for q: Dictionary in furn:
											if q != p and bool(q.get("blocks", true)) and Rect2i(q["cell"], q["size"]).has_point(c) \
													and not (String(q["tag"]) == "chair" and String(q["role_anchor"]) == "seat"):
												blocked += 1
												if bsample.length() < 300:
													bsample += " %s %dx%d: %s before the %s;" % [type, w, h, q["tag"], tg]
								if tg == "cauldron":
									for q: Dictionary in furn:
										if String(q["tag"]) == "alchemist_table" and r.grow(1).intersects(Rect2i(q["cell"], q["size"])):
											close += 1
								if String((pieces.get(tg, {}) as Dictionary).get("place", "")) == "wall" and STATIONS.has(tg) and pf >= 0:
									for c: Vector2i in InteriorLayout._front_row(r, (pf + 2) % 4):
										if Rect2i(b["rect"]).has_point(c):
											loose += 1  # (room walls are not drawn: a wall station stands on the building's own back wall)
											if loosesample.length() < 300:
												loosesample += " %s %dx%d: %s at %s facing %s;" % [type, w, h, tg, r, p["facing"]]
											break
								if String((pieces.get(tg, {}) as Dictionary).get("place", "")) == "wall" and STATIONS.has(tg) and (pf == 0 or pf == 3):
									nw += 1  # (owner 2026-12-08: no station against a wall facing NE or NW)
									if nwsample.length() < 300:
										nwsample += " %s %dx%d: %s facing %s;" % [type, w, h, tg, p["facing"]]
								if tg == "oven":
									ovens += 1
									var back_out := pf == 1 or pf == 2  # (its back on a wall: the free-standing check above)
									if not back_out:
										bad_ovens += 1
										if osample.length() < 200:
											osample += " %dx%d: %s facing %s;" % [w, h, r, p["facing"]]
							for p: Dictionary in furn:
								var tag := String(p["tag"])
								if STATIONS.has(tag):
									if seen.has(tag):
										dup += 1
										if sample.length() < 300:
											sample += " %s %dx%d: two %s;" % [type, w, h, tag]
									seen[tag] = true
						for room_tags: Variant in (types[type].get("furniture", {}) as Dictionary).values():
							for t: Variant in room_tags:
								var rq := String(t)
								if STATIONS.has(rq) and bool((pieces.get(rq, {}) as Dictionary).get("required", false)) and not seen.has(rq):
									lost += 1
									if lsample.length() < 300:
										lsample += " %s %dx%d s%d: no %s;" % [type, w, h, st, rq]
	_check(total > 100, "station rules: enough buildings with stations tried (%d)" % total)
	_check(dup == 0, "station rules: no station twice in a building (%d found:%s)" % [dup, sample])
	_check(blocked == 0, "station rules: nothing stands in front of a bench (%d found:%s)" % [blocked, bsample])
	_check(close == 0, "station rules: a free cell between the cauldron and the alchemist table (%d too close)" % close)
	_check(nw == 0, "station rules: no wall station faces NE or NW (%d found:%s)" % [nw, nwsample])
	_check(loose == 0, "station rules: every wall station has its back on the building's back wall (%d not:%s)" % [loose, loosesample])
	_check(lost == 0, "station rules: every required station placed (%d missing:%s)" % [lost, lsample])
	_check(ovens > 0 and bad_ovens == 0, "station rules: every oven on a wall facing SW or SE (%d of %d not:%s)" % [bad_ovens, ovens, osample])
