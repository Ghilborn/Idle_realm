extends RefCounted
## Street classes, main-street riding and hitching posts (roadmap 14.8, docs/plans/14_8_streets.md),
## run from tests/run_tests.gd, e.g.
##   _run("streets: ...", preload("res://tests/test_streets.gd").new(self).classes_consistent)
## `runner` is the test runner (its _check, _combat_world and _world_cfg). All on the seed-7 city.

const SEED := 7

var runner: Object
static var _city: WorldGenerator = null  # (one generator for the layout checks: the city takes a while)


func _init(the_runner: Object) -> void:
	runner = the_runner


func _check(cond: bool, msg: String) -> void:
	runner.call("_check", cond, msg)


## The home city on the biome-scale-2 terrain it was tuned on (scale 3's lakes change the home site).
func _scale2_world() -> WorldGenerator:
	WorldGenerator.biome_scale = 2
	SettlementTown._home_cache.clear()  # (kept per seed, whatever the scale)
	var g := WorldCache.shared(SEED, runner.get("_world_cfg"))
	SettlementTown._home_cache.clear()
	WorldGenerator.biome_scale = WorldGenerator.BIOME_SCALE_CURRENT
	return g


func _gen() -> WorldGenerator:
	if _city == null:
		_city = _scale2_world()
	return _city


## Street classes agree with the layout: main = main streets, plazas, gates, bridges; side = side
## streets and quays; alley = lanes. Rideable cells are main-class open ground, and the main
## streets the layout laid are main-class along their length.
func classes_consistent() -> void:
	var g := _gen()
	var town := g.town
	var lay := town.layout
	var K := SettlementLayout.Kind
	var want := {K.MAIN: "main", K.GATE: "main", K.BRIDGE: "main", K.PLAZA: "main", K.SIDE: "side", K.DOCK: "side", K.ALLEY: "alley"}
	var bad := 0
	var bad_ride := 0
	var counts := {"main": 0, "side": 0, "alley": 0, "none": 0}
	var rideable := 0
	for i in lay.kind.size():
		var c := lay.cell(i) + town.origin
		var cls := town.street_class(c)
		counts[cls] = int(counts.get(cls, 0)) + 1
		if cls != String(want.get(int(lay.kind[i]), "none")):
			bad += 1
		if town.rideable(c):
			rideable += 1
			if cls != "main" or not g.is_walkable(c):
				bad_ride += 1
	_check(bad == 0, "every cell's street class matches its layout kind (%d off)" % bad)
	_check(bad_ride == 0 and rideable > 500, "rideable cells (%d) are walkable main-class ground (%d not)" % [rideable, bad_ride])
	_check(int(counts["main"]) > 0 and int(counts["side"]) > 0 and (int(counts["alley"]) > 0 or BuildingShape.layout_version >= 5), "the city has main and side streets (alleys before layout version 5): %s" % counts)
	_check(town.street_class(town.spawn_cell) == "main" and town.rideable(town.spawn_cell), "the spawn (market) is rideable")
	var on_main := 0
	var total := 0
	for st in lay.streets:
		if String(st.get("class", "")) != "main" or not st.has("path"):
			continue
		for p: Vector2i in st.path:
			total += 1
			if town.street_class(p + town.origin) == "main":
				on_main += 1
	_check(total > 0 and on_main >= total * 0.95, "main streets are main-class along their paths (%d of %d)" % [on_main, total])
	_check(town.street_class(town.origin - Vector2i(50, 50)) == "none" and not town.rideable(town.origin - Vector2i(50, 50)), "off the site: no class, not rideable")


## Hitching posts stand on walkable main-street frontage (a building, yard or wall beside them),
## are reached from the gates by main streets alone, and every service building has one within a
## short walk.
func posts_on_frontage() -> void:
	var g := _gen()
	var town := g.town
	var lay := town.layout
	var K := SettlementLayout.Kind
	town.post_for(town.spawn_cell)
	var posts := town.hitching_posts
	_check(posts.size() >= 15, "the city has many usable posts (%d of %d laid)" % [posts.size(), lay.hitching_posts.size()])
	var bad := 0
	for p in posts:
		var curb := false
		for d in SettlementLayout.DIRS:
			var q := p + d - town.origin
			if lay.has(q) and int(lay.kind[lay.idx(q)]) in [K.YARD, K.BUILDING, K.WALL, K.GRASS, K.WATER, K.PORCH, K.MUD, K.GARDEN]:
				curb = true
		if not (g.is_walkable(p) and town.rideable(p) and town.street_class(p) == "main" and curb and town.is_post(p)):
			bad += 1
	_check(bad == 0, "posts are walkable main-street frontage (%d not)" % bad)
	# Reached from each town gate by main streets alone, every step allowed by the movement rules.
	var gate_ok := 0
	var gates := 0
	var steps_bad := 0
	for gt in town.gates:
		if not town.rideable(gt):
			continue
		gates += 1
		var reached := 0
		for p in posts:
			var path := town.ride_path(gt, p)
			if path.is_empty():
				continue
			reached += 1
			var at := gt
			for c in path:
				if not town.rideable(c) or not g.can_step(at, c):
					steps_bad += 1
				at = c
		if reached == posts.size():
			gate_ok += 1
	_check(gates >= 2 and gate_ok == gates, "every post is ridden to from every gate (%d of %d gates reach all)" % [gate_ok, gates])
	_check(steps_bad == 0, "ride paths keep to rideable cells and legal steps (%d bad)" % steps_bad)
	# Every service building inside the wall has a post it can walk to, and no much longer a walk
	# than from its door to the nearest main street (some trades stand deep in the wards).
	var seeds := PackedInt32Array()
	var owners := PackedInt32Array()
	for i in lay.kind.size():
		if town.rideable(lay.cell(i) + town.origin):
			seeds.append(i)
			owners.append(0)
	if town._walk_open.is_empty():
		town._make_walk_open()
	var to_main := town._flood(seeds, owners, town._walk_open)
	var slack := 26 if lay.open_city else 20  # (open cities: curved streets, wider block spacing)
	var worst := 0
	var none := 0
	var far := 0
	var near := 0
	var doors := 0
	for s: String in (SettlementTown.services_data()["services"] as Dictionary):
		for b in town.service_all(s):
			if not town.inside_walls(b["door_front"]):
				continue
			doors += 1
			var st := town.post_steps(b["door_front"])
			var m := town._field_steps(to_main, b["door_front"])
			if st < 0 or m < 0:
				none += 1
				continue
			if st > m + slack:
				far += 1
			if st <= 30:
				near += 1
			worst = maxi(worst, st - m)
	_check(doors > 10 and none == 0, "every service door (%d) has a post it can walk to (%d without)" % [doors, none])
	_check(far == 0, "posts stand where the walk from a door meets the main street (%d more than %d steps further; worst +%d; %d of %d doors within 30 steps)" % [far, slack, worst, near, doors])


## A rider coming in at a gate keeps to the main streets, ties the horse at a post, walks to the
## bank, then walks back, unties and rides out by main streets again. The horse is never led off
## the main streets inside the wall.
func ride_tie_and_remount() -> void:
	var g := _scale2_world()
	var town := g.town
	var outside := _outside_gate(g)
	var cw: Array = runner.call("_combat_world", SEED, outside, [], false)
	var world: WorldMap = cw[0]
	var hero: Hero = cw[1]
	town = world.generator.town
	hero.buy_horse("riding_horse")
	hero.horse["where"] = "hero"
	_check(hero.is_mounted(), "mounted outside the wall")
	var bank := town.service_nearest("bank", town.spawn_cell)
	var spot := Hero.stop_spot(bank)
	var trip := _drive(hero, {"act": Brain.Act.BANK, "dest": spot, "node": spot, "work": 3.0, "anim": "stance", "label": "Banking", "reasons": [], "score": 1.0},
		func() -> bool: return hero.cell == spot, 9000)
	_check(hero.cell == spot, "the hero reached the bank (%s, wanted %s)" % [hero.cell, spot])
	_check(int(trip["off_main"]) == 0, "riding in, the horse never left the main streets inside the wall (%d cells off)" % trip["off_main"])
	_check(int(trip["ridden"]) > 5, "the hero rode in through the streets (%d cells mounted)" % trip["ridden"])
	_check(hero.horse_where() == "post" and town.is_post(hero.tied_at()), "the horse is tied at a hitching post (%s)" % hero.horse_where())
	_check(town.post_for(spot) == hero.tied_at(), "the post nearest the bank by the walk")
	_check(not hero.is_mounted(), "on foot at the bank")
	_check(hero.horse_where() != "stables" and int(trip["stables"]) == 0, "no Stables trip for an errand")
	# Out again: back to the post, untie, ride out by main streets.
	var wild := _wild_beyond(hero, outside)
	var post := hero.tied_at()
	var out := _drive(hero, {"act": Brain.Act.EXPLORE, "dest": wild, "node": wild, "work": 1.0, "anim": "stance", "label": "Explore", "reasons": [], "score": 1.0},
		func() -> bool: return not town.inside_walls(hero.cell) and not town.is_gate(hero.cell) and hero.horse_where() == "hero" and Vector2(hero.cell - post).length() > 12.0, 9000)
	_check(hero.horse_where() == "hero" and int(out["untied_at"].x) != -1, "the hero went back for the horse and untied it")
	_check(Vector2i(out["untied_at"]).distance_to(post) <= 1.5, "untied at the post it was tied to (%s / %s)" % [out["untied_at"], post])
	_check(int(out["off_main"]) == 0, "riding out, the horse kept to the main streets (%d cells off)" % out["off_main"])
	_check(not town.inside_walls(hero.cell) and hero.is_mounted(), "out of the wall on horseback")
	world.queue_free()


## Staying the night (or long) uses the Stables: a rider bound for a long stay stables the horse
## instead of tying it; a horse already tied stays at its post; at night a drink at
## the tavern counts as staying; leaving fetches it from the Stables. Never post <-> Stables twice.
func overnight_stables() -> void:
	var g := _scale2_world()
	var outside := _outside_gate(g)
	var cw: Array = runner.call("_combat_world", SEED, outside, [], false)
	var world: WorldMap = cw[0]
	var hero: Hero = cw[1]
	var town := world.generator.town
	hero.buy_horse("pony")
	hero.horse["where"] = "hero"
	var bank := town.service_nearest("bank", town.spawn_cell)
	var spot := Hero.stop_spot(bank)
	var stables := town.service_nearest("stables", outside, {"reachable": false})
	_check(not stables.is_empty(), "the city has Stables")
	var st_door: Vector2i = stables["door_front"]
	# A short errand: tie up. A long stay: the Stables.
	hero.plan = {"act": Brain.Act.BANK, "dest": spot, "work": 3.0}
	_check(not hero.staying_in_town() and String(hero._horse_stop(spot).get("do", "")) == "tie", "an errand: tie at a post")
	var long_stay: float = float(Horses.data()["hitching"]["stay_seconds"]) + 30.0
	hero.plan = {"act": Brain.Act.BANK, "dest": spot, "work": long_stay}
	var hs := hero._horse_stop(spot)
	_check(hero.staying_in_town() and String(hs.get("do", "")) == "stable" and hs["cell"] == st_door, "a long stay: the Stables (%s)" % hs)
	# At night, a drink at the tavern is staying the night; by day it isn't.
	var tavern := town.service_nearest("tavern", town.spawn_cell)
	var tspot := Hero.stop_spot(tavern)
	hero.plan = {"act": Brain.Act.SOCIAL, "dest": tspot, "work": 10.0}
	var day := float(Life.data()["day_seconds"])
	hero.life.day_offset = 0.0
	hero.clock = day * 0.4 - fposmod(hero.clock, day)
	_check(String(hero.life.phase()["name"]) == "Midday" and not hero.staying_in_town(), "a drink by day: not staying")
	hero.clock += day * 0.5  # (0.9 of the day: night)
	_check(String(hero.life.phase()["name"]) == "Night" and hero.staying_in_town(), "a drink at night: staying the night")
	# Walk it: ride in for the long stay; the horse goes to the Stables, never to a post.
	hero.clock -= day * 0.5
	var trip := _drive(hero, {"act": Brain.Act.BANK, "dest": spot, "node": spot, "work": long_stay, "anim": "stance", "label": "Banking", "reasons": [], "score": 1.0},
		func() -> bool: return hero.horse_where() == "stables", 9000)
	_check(hero.horse_where() == "stables" and int(trip["ties"]) == 0, "staying long: stabled, not tied (%s, %d ties)" % [hero.horse_where(), trip["ties"]])
	# Tied at a post, then staying the night: it stays tied (a post is safe), no Stables trip.
	var stabled_at := hero.stabled_at()
	hero.teleport(town.spawn_cell)
	var post := town.post_for(spot)
	hero.horse["where"] = "post"
	hero.horse["post"] = post
	hero.horse.erase("stable")
	var night := _drive(hero, {"act": Brain.Act.BANK, "dest": spot, "node": spot, "work": long_stay, "anim": "stance", "label": "Banking", "reasons": [], "score": 1.0},
		func() -> bool: return hero.cell == spot, 9000)
	_check(hero.cell == spot and hero.horse_where() == "post" and hero.tied_at() == post and int(night["unties"]) == 0, "a tied horse stays at its post for the night (%s, %d unties)" % [hero.horse_where(), night["unties"]])
	hero.horse["where"] = "stables"
	hero.horse["stable"] = stabled_at
	hero.horse.erase("post")
	# Leaving: fetched from the Stables once, and ridden out.
	var wild := _wild_beyond(hero, outside)
	var out := _drive(hero, {"act": Brain.Act.EXPLORE, "dest": wild, "node": wild, "work": 1.0, "anim": "stance", "label": "Explore", "reasons": [], "score": 1.0},
		func() -> bool: return hero.horse_where() == "hero" and not town.inside_walls(hero.cell) and Vector2(hero.cell - st_door).length() > 8.0, 9000)
	_check(hero.horse_where() == "hero" and int(out["fetches"]) == 1 and int(out["ties"]) == 0, "leaving: fetched from the Stables once (%d), no post (%d ties)" % [out["fetches"], out["ties"]])
	world.queue_free()


## A walkable cell off the city's land, straight out from `outside` (a cell by a gate).
func _wild_beyond(hero: Hero, outside: Vector2i) -> Vector2i:
	var town := hero.world().generator.town
	var dir := (outside - town.gate_waypoint(outside, town.spawn_cell)).sign()
	if dir == Vector2i.ZERO:  # (the new city: the waypoint is the cell outside itself)
		dir = Vector2i((Vector2(outside) - Vector2(town.gates[0])).sign())
	var c := outside
	while dir != Vector2i.ZERO and town.contains(c):
		c += dir
	return hero.nearest_walkable(c + dir * 8, 6)


## A walkable cell a few steps outside the city's main gate.
func _outside_gate(g: WorldGenerator) -> Vector2i:
	var town := g.town
	var gate := town.gates[0]
	for r in range(3, 12):
		for d in SettlementLayout.DIRS:
			var q := gate + d * r
			if g.is_walkable(q) and not town.inside_walls(q) and not town.is_gate(q) and town.contains(q) and town.rideable(q) == false:
				return q
	for r in range(3, 12):
		for d in SettlementLayout.DIRS:
			var q := gate + d * r
			if g.is_walkable(q) and not town.inside_walls(q) and not town.is_gate(q):
				return q
	return gate


## Runs the hero on `p` (brain switches held off) until `done` or `max_steps` steps of 0.1 s, and
## counts what the horse did: cells inside the wall where the horse was with the hero off the
## main streets, cells ridden, ties, unties, Stables visits.
func _drive(hero: Hero, p: Dictionary, done: Callable, max_steps: int) -> Dictionary:
	var town := hero.world().generator.town
	var res := {"off_main": 0, "ridden": 0, "ties": 0, "unties": 0, "stables": 0, "fetches": 0, "untied_at": Vector2i(-1, -1)}
	var was := hero.horse_where()
	var last := hero.cell
	hero._start(p)
	for i in max_steps:
		hero._reeval_left = 999.0
		if hero.state == Walker.State.RESTING or hero.state == Walker.State.WORKING:
			if hero.plan.is_empty() or hero.plan.get("dest", Vector2i.ZERO) != p["dest"] or hero.cell == p["dest"]:
				if done.call():
					break
				if hero.cell == p["dest"]:
					break
				hero._start(p.duplicate())
		hero.step(0.1)
		var now := hero.horse_where()
		if hero.cell != last:
			last = hero.cell
			if now == "hero" and town.inside_walls(hero.cell) and not town.rideable(hero.cell) and hero.horse_where() == "hero" \
					and not hero.staying_in_town():
				res["off_main"] = int(res["off_main"]) + 1
			if hero.is_mounted():
				res["ridden"] = int(res["ridden"]) + 1
		if now != was:
			if now == "post":
				res["ties"] = int(res["ties"]) + 1
			elif was == "post" and now == "hero":
				res["unties"] = int(res["unties"]) + 1
				res["untied_at"] = hero.cell
			elif now == "stables":
				res["stables"] = int(res["stables"]) + 1
			elif was == "stables" and now == "hero":
				res["fetches"] = int(res["fetches"]) + 1
			was = now
		if done.call():
			break
	return res
