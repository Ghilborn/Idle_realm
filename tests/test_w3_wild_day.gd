extends RefCounted
## World rebuild: the day's life in the country (WildDay, S4-10) and the ages of the trees (WoodLayer.aged, S4-02). Found by tests/run_tests.gd.

var runner: Object


func _init(the_runner: Object) -> void:
	runner = the_runner


func _check(cond: bool, msg: String) -> void:
	runner.call("_check", cond, msg)


func cases() -> Array:
	return [["world3d: wild day: butterflies over the meadows, none in a wood", places],
		["world3d: tree ages: every young and old tree has its piece, and a tree keeps its kind", ages]]


func places() -> void:
	_check(not ResourceLoader.exists("res://shaders/world3d/fx_sun_shaft.gdshader"), "there are no shafts of sun in this game (the owner)")
	var mesh := WildDay._wings()
	_check(mesh.get_surface_count() == 1 and mesh.surface_get_array_len(0) == 12, "a butterfly is two wings")
	_check(int(WildDay.cfg().butterflies.most) <= 20 and not WildDay.cfg().has("shafts"), "a few butterflies, no shafts")


func ages() -> void:
	var was := WoodLayer.ages
	WoodLayer.ages = 1
	var gen := WorldCache.shared(7, runner.get("_world_cfg"))
	for id in WoodLayer.aged_ones():
		_check(Pieces3D.about().has(id) and FelledTrees.can(id), id + " is there and can be felled")
	var seen := {}
	var wrong := 0
	for i in 3000:
		var c := Vector2i(-390 + i % 80, 180 + i / 80)
		for id: String in ["tr_oak_a", "tr_birch_b", "tr_pine_a", "tr_willow_b"]:
			var got := WoodLayer.aged(gen, c, id)
			wrong += int(got.get_slice("_", 1) != id.get_slice("_", 1))
			seen[got] = true
	_check(wrong == 0 and seen.size() == 12, "each kind in its three ages (%d looks, %d wrong)" % [seen.size(), wrong])
	WoodLayer.ages = 0
	_check(WoodLayer.aged(gen, Vector2i(-350, 210), "tr_oak_a") == "tr_oak_a", "switched off: as before")
	WoodLayer.ages = was
