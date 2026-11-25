extends SceneTree
const RP := preload("res://scripts/world/roof_plan.gd")
func _init() -> void:
	var cfg: Dictionary = (GameData.load_json("res://data/building_kit.json") as Dictionary).get("roofs", {})
	var parts: Array[Rect2i] = [Rect2i(0, 0, 8, 4), Rect2i(0, 4, 5, 3)]
	for door in ["+y", "+x"]:
		var t0 := Time.get_ticks_usec()
		var plan: RefCounted = RP.make(parts, "house", 1, door, cfg)
		var t1 := Time.get_ticks_usec()
		var c: Array = plan.check()
		var t2 := Time.get_ticks_usec()
		print(door, " make ms ", (t1 - t0) / 1000.0, " check ms ", (t2 - t1) / 1000.0, " sheet ", plan.sheet, " ", c)
	quit()
