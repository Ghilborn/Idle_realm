extends RefCounted
## Housing, D4: saving up for a city plot, doors facing the street, the Keep, raised plots.
## Run from tests/run_tests.gd: _run("...", preload("res://tests/test_housing_d4.gd").new(self).doors_face_the_street)

const SEED := 7

var runner: Object


func _init(the_runner: Object) -> void:
	runner = the_runner


func _check(cond: bool, msg: String) -> void:
	runner.call("_check", cond, msg)


func _world(traits: Array = []) -> Array:
	var g := WorldCache.shared(SEED, runner.get("_world_cfg"))
	return runner.call("_combat_world", SEED, g.town.spawn_cell, traits, false)


## The cheapest plot the deed's house fits on.
func _cheapest(hero: Hero, deed: String) -> int:
	return CityPlots.cheapest_fitting(hero, Housing.size_of(deed))


func _fresh(hero: Hero, gold: int, deed: String) -> Dictionary:
	hero.plot_cache.clear()
	hero.plot_retry_at = -1.0
	hero.gold = 0
	hero.bank_gold = gold
	if not hero.bag.has(deed):
		hero.bag.add(deed)
	return hero.brain.build_plan(deed)


## A house on a city plot has its door in the visible wall nearer the street, reachable from
## the street front, on every plot that fits one, including raised plots.
func doors_face_the_street() -> void:
	var wh := _world()
	var world: WorldMap = wh[0]
	var hero: Hero = wh[1]
	var g := world.generator
	var sides := {}
	var raised := 0
	for deed in ["deed_cottage", "deed_stone_house", "deed_tower"]:
		var size := Housing.size_of(deed)
		for p in CityPlots.plots(g):
			var r := CityPlots.house_rect(g, p, size)
			if not r.has_area():
				continue
			var side := CityPlots.door_side(p, r)
			sides[side] = true
			var front: Vector2i = p["door_front"]
			var other := "+x" if side == "+y" else "+y"
			_check(CityPlots._door_front(r, side).distance_squared_to(front) <= CityPlots._door_front(r, other).distance_squared_to(front),
				"plot %d %s: the door is on the wall nearer the street (%s)" % [p["sid"], deed, side])
			var df := CityPlots._door_front(r, side)
			var door := df - (Vector2i(1, 0) if side == "+x" else Vector2i(0, 1))
			_check(g.relief_allows(df, door) and g.height_at(df) == int(p["level"]), "plot %d: the door has no step or cliff (level %d)" % [p["sid"], p["level"]])
			if int(p["level"]) > 0:
				raised += 1
				for y in range(r.position.y, r.end.y):
					for x in range(r.position.x, r.end.x):
						if g.height_at(Vector2i(x, y)) != int(p["level"]):
							_check(false, "plot %d: house cell %s is not on the plot's level" % [p["sid"], Vector2i(x, y)])
	_check(raised > 0 or g.town.layout.open_city,  # (an open city has one plot, on whatever level it lies)
		 "seed 7 has raised plots that take a house (%d)" % raised)
	_check(sides.has("+x") or sides.has("+y"), "plots get a valid street-facing door side (%s)" % [sides.keys()])
	# Placed for real: the house carries the side, its door cell and inside are walkable.
	hero.priorities["build"] = 60.0
	for p in CityPlots.plots(g):
		var r := CityPlots.house_rect(g, p, Housing.size_of("deed_cottage"))
		if not r.has_area():
			continue
		var want_side := CityPlots.door_side(p, r)
		hero.bank_gold = 5000
		hero.bag.add("deed_cottage")
		_check(CityPlots.buy(hero, p), "bought plot %d" % p["sid"])
		var h := Housing.place(hero, "deed_cottage", r)
		_check(h.side == want_side and String(h.building_info("x")["door_side"]) == want_side, "the %s house says so" % want_side)
		if want_side == "+x":
			_check(h.door().x == r.end.x - 1 and h.door_front() == h.door() + Vector2i(1, 0) and h.inside() == h.door() - Vector2i(1, 0), "door geometry")
		else:
			_check(h.door().y == r.end.y - 1 and h.door_front() == h.door() + Vector2i(0, 1) and h.inside() == h.door() - Vector2i(0, 1), "door geometry")
		_check(g.is_walkable(h.door()) and g.is_walkable(h.inside()) and g.is_walkable(h.door_front()), "door, inside and front walkable")
		Housing.sync_props(hero)
		_check(not hero.brain._home_plan(["test"]).is_empty(), "the hero can plan a trip home")
		# Restoring (a loaded save) derives the same side from the plot.
		var h2 := Housing.restore(hero, "deed_cottage", r, {}, {}, 0.0)
		_check(h2.side == want_side, "a restored house keeps its door side")
		break
	world.free()


## The Keep (9x8): fits on a few plots or none; either way the choice is clean (a plot that
## fits, or the wilds), never a house that overhangs a lot.
func keep_fits_or_is_ruled_out() -> void:
	var wh := _world()
	var world: WorldMap = wh[0]
	var hero: Hero = wh[1]
	var g := world.generator
	var size := Housing.size_of("deed_keep")
	var fitting := 0
	for p in CityPlots.plots(g):
		var r := CityPlots.house_rect(g, p, size)
		var lot: Rect2i = p["rect"]
		if lot.size.x < size.x or lot.size.y < size.y:
			_check(not r.has_area(), "plot %d (%s) is too small for a Keep" % [p["sid"], lot.size])
		if r.has_area():
			fitting += 1
			_check(lot.encloses(r) and r.size == size, "plot %d: the Keep stays on the lot" % p["sid"])
	_check(fitting > 0 and CityPlots.fits_any(g, size), "the Keep fits %d plots on seed 7" % fitting)
	_check(not CityPlots.fits_any(g, Vector2i(30, 30)), "a 30x30 house fits no plot")
	# A house that fits nowhere goes to the wilds at once, however rich or patient the hero.
	hero.priorities["build"] = 60.0
	hero.bank_gold = 100
	_check(not CityPlots.should_save_up(hero, Vector2i(30, 30)), "no plot fits: not saving up")
	hero.bag.add("deed_keep")
	hero.plot_cache.clear()
	hero.plot_retry_at = -1.0
	var site := Housing.choose_site(hero, "deed_keep")
	_check(site.is_empty() or int(site["sid"]) < 0 or Housing.site_ok(hero, site["rect"], int(site["sid"])), "the Keep site is usable")
	world.free()
