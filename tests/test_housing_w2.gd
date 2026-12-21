extends RefCounted
## Open cities wave 2, task 6: the one hero plot per city (sized for the Keep), upgrades in place.
## Run from tests/run_tests.gd, e.g. _run("housing w2: ...", preload("res://tests/test_housing_w2.gd").new(self).plot_fits_every_tier)

const SEED := 7
const TIERS: Array[String] = ["deed_cottage", "deed_stone_house", "deed_villa", "deed_tower", "deed_keep"]

var runner: Object


func _init(the_runner: Object) -> void:
	runner = the_runner


func _check(cond: bool, msg: String) -> void:
	runner.call("_check", cond, msg)


func _world(traits: Array = []) -> Array:
	var g := WorldCache.shared(SEED, runner.get("_world_cfg"))
	return runner.call("_combat_world", SEED, g.town.spawn_cell, traits, false)


## Every house tier fits the city's one plot with its door reaching the street front; the rest is garden.
func plot_fits_every_tier() -> void:
	for s in [7, 11]:
		var g := WorldCache.shared(s, runner.get("_world_cfg"))
		var plots := CityPlots.plots(g)
		_check(plots.size() == 1, "seed %d: exactly one plot for sale (%d)" % [s, plots.size()])
		for p in plots:
			for d in TIERS:
				var r := CityPlots.house_rect(g, p, Housing.size_of(d))
				_check(r.has_area() and CityPlots.rect_ok(g, p, r), "seed %d: %s fits the plot with a door to the street" % [s, d])
			var keep := CityPlots.house_rect(g, p, Housing.size_of("deed_keep"))
			var lot: Rect2i = p["rect"]
			var garden := 0
			for y in range(lot.position.y, lot.end.y):
				for x in range(lot.position.x, lot.end.x):
					if not keep.has_point(Vector2i(x, y)) and g.is_walkable(Vector2i(x, y)):
						garden += 1
			_check(garden > 0, "seed %d: the unbuilt part of the plot is walkable garden (%d cells)" % [s, garden])

