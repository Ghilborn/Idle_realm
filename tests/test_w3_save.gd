extends RefCounted
## World rebuild S3-07: characters of today's city (layout version 8) wake up in the new one (version 9) with everything they own.
## The runner finds cases() by itself.

const SEED := 7
const LAND := Vector2i(18, 18)

var runner: Object
static var _new: WorldGenerator = null  # (one new city for all these tests)


func _init(the_runner: Object) -> void:
	runner = the_runner


func cases() -> Array:
	if OS.has_environment("W3_SAVES"):  # (a folder with copies of real saves)
		return [["world3d: real saves wake in the new city", real_saves]]
	return [
		["world3d: an old save's land under the new city moves with house, goods and crops", land_moves],
		["world3d: an old save's land away from the new city stays as it is", land_stays],
		["world3d: old heroes in town, upstairs and in a dungeon wake in the new city", heroes_wake],
	]


func _check(cond: bool, msg: String) -> void:
	runner.call("_check", cond, msg)


func _city() -> WorldGenerator:
	if _new == null:
		BuildingShape.set_layout_version(SaveGame.NEW_CITY)
		_new = WorldGenerator.new(SEED, runner.get("_world_cfg"))
		_new.tile_at(_new.town.spawn_cell)
		BuildingShape.set_layout_version(BuildingShape.CURRENT)
	return _new


## A hero of today with goods, on `land` (none: no land) with a house and crops -> his save.
func _old_save(land: Rect2i, at: Callable = Callable()) -> Dictionary:
	BuildingShape.set_layout_version(BuildingShape.CURRENT)
	var g := WorldCache.shared(SEED, runner.get("_world_cfg"))
	var wh: Array = runner.call("_combat_world", SEED, g.town.spawn_cell, [], false)
	var world: WorldMap = wh[0]
	var hero: Hero = wh[1]
	hero.skills.values["mining"] = 61.5
	hero.gold = 111
	hero.bank_gold = 2222
	hero.bag.add("iron_ore", 5)
	hero.bank.add("silver_ore", 9)
	hero.horse = {"name": "Bramble", "where": "post", "post": g.town.post_for(g.town.spawn_cell)}
	if land.has_area():
		Land.buy(hero, land, true)
		hero.land["paid"] = 640
		hero.bag.add("deed_cottage", 1)
		var h := Housing.place(hero, "deed_cottage", Land.house_rect(land, Housing.size_of("deed_cottage")))
		h.furniture = {"bed": 1, "rug": 2, "storage_chest": 1}
		h.storage.items = {"silver_ore": 7}
		h.built_at = 50.0
		hero.bag.add("deed_cottage", 1)  # (a second deed in the bag stays there)
		for plant: Dictionary in Farming.plants().slice(0, 2):
			var spot := Farming.free_spot(hero, Farming.cells_of(plant))
			hero.farm[spot] = {"id": String(plant["id"]), "at": 1234.0 + hero.farm.size(), "last": 0.0}
	if at.is_valid():
		hero.teleport(at.call(world, hero))
	var data := SaveGame.capture(world, hero, 1000.0)
	world.free()
	return bytes_to_var(var_to_bytes(data))


## The save in the new city -> [world, hero].
func _wake(data: Dictionary) -> Array:
	var g := _city()
	BuildingShape.set_layout_version(SaveGame.NEW_CITY)
	SaveGame.move_to_layout(data, SaveGame.NEW_CITY)
	g.structures.clear()
	g.safe_rects.clear()
	var world: WorldMap = runner.call("_make_world", g)
	SaveGame.restore_world(world, data["world"])
	var hero := Hero.new()
	world.add_child(hero)
	hero.setup(world, (data["hero"] as Dictionary)["cell"], (runner.get("_hero_cfg") as Dictionary).duplicate(true), SEED)
	SaveGame.restore_hero(hero, data["hero"])
	return [world, hero]


func _same(hero: Hero, old: Dictionary, tag: String) -> void:
	_check(hero.gold == int(old["gold"]) and hero.bank_gold == int(old["bank_gold"]), "%s: gold %d and %d" % [tag, hero.gold, hero.bank_gold])
	_check(hero.bag.items == old["bag"], "%s: the bag is %s, was %s" % [tag, hero.bag.items, old["bag"]])
	_check(hero.bank.items == old["bank"], "%s: the bank is %s" % [tag, hero.bank.items])
	_check(hero.equipment == old["equipment"], "%s: the gear is %s" % [tag, hero.equipment])
	_check(is_equal_approx(hero.skills.value("mining"), 61.5), "%s: skills" % tag)
	var where := String(hero.horse.get("where", ""))
	_check(where == "stables" or where == "post" and hero.world().generator.town.is_post(hero.horse["post"]), "%s: the horse is nowhere" % tag)


func _same_home(hero: Hero, old: Dictionary, shift: Vector2i, tag: String) -> void:
	var g := hero.world().generator
	var was := SaveGame._land_rect(old)
	var land := Land.rect_of(hero)
	_check(land == Rect2i(was.position + shift, was.size) and int(hero.land["paid"]) == 640, "%s: the land is %s (paid %s), was %s" % [tag, land, hero.land.get("paid"), was])
	_check(not land.grow(2).intersects(g.town.clearing), "%s: the land lies in the city" % tag)
	_check(hero.house != null and hero.house.rect.position == (old["house"]["rect"] as Rect2i).position + shift and hero.house.deed_id == "deed_cottage", "%s: the house stands elsewhere on the land" % tag)
	_check(hero.house.storage.items == {"silver_ore": 7} and hero.house.furniture == old["house"]["furniture"] and is_equal_approx(hero.house.built_at, 50.0),
		"%s: in the house are %s and %s" % [tag, hero.house.storage.items, hero.house.furniture])
	_check(hero.farm.size() == (old["farm"] as Array).size(), "%s: %d crops" % [tag, hero.farm.size()])
	for crop: Dictionary in old["farm"]:
		var now: Dictionary = hero.farm.get(Vector2i(int(crop["x"]), int(crop["y"])) + shift, {})
		_check(now.get("id", "") == crop["id"] and is_equal_approx(float(now.get("at", 0.0)), float(crop["at"])), "%s: the %s is gone or younger" % [tag, crop["id"]])
	_check(g.is_walkable(hero.house.door_front()) and g.is_walkable(Land.gate(hero)) and not g.is_walkable(land.position), "%s: door and gate are open, the fence is not" % tag)
	_check(not GridPathfinder.find_path(g, hero.house.door_front(), Land.gate(hero) + Vector2i(0, 1), 24).is_empty(), "%s: no way out of the land" % tag)


## The hero's way over the city is found in stretches, as he walks it.
static func _walks(g: WorldGenerator, from: Vector2i, to: Vector2i) -> bool:
	var at := from
	for k in 60:
		if at == to:
			return true
		var way := GridPathfinder.find_path(g, at, to, 24)
		if way.is_empty():
			return false
		at = way[-1]
	return at == to


func land_moves() -> void:
	var g := WorldCache.shared(SEED, runner.get("_world_cfg"))
	var inside := _city().town.clearing
	var under := func(r: Rect2i) -> bool: return inside.intersects(r.grow(2))
	var land := Rect2i()
	for way: Vector2i in [Vector2i(1, 0), Vector2i(0, 1), Vector2i(-1, 0), Vector2i(0, -1)]:  # (beside today's city, where the new one stands)
		if not land.has_area():
			land = Housing.find_plot_near(g, LAND, g.town.clearing.get_center() + way * (g.town.clearing.size / 2 + LAND), 40, under)
	_check(land.has_area(), "no open land beside today's city %s that the new city %s covers" % [g.town.clearing, inside])
	if not land.has_area():
		return
	var data := _old_save(land, func(_w: WorldMap, h: Hero) -> Vector2i: return h.house.door_front())
	var old: Dictionary = (data["hero"] as Dictionary).duplicate(true)
	var wh := _wake(data)
	var world: WorldMap = wh[0]
	var hero: Hero = wh[1]
	var shift := Land.rect_of(hero).position - land.position
	_check(shift != Vector2i.ZERO, "the land stayed in the city")
	print("  the land went %s" % shift)
	_same(hero, old, "moved")
	_same_home(hero, old, shift, "moved")
	_check(not world.generator.structures.has(land.position), "the old fence still stands in the city")
	_check(Land.rect_of(hero).has_point(hero.cell) and world.generator.is_walkable(hero.cell), "he was at home and wakes at %s" % hero.cell)
	# Saved and loaded again nothing moves any more.
	var again: Dictionary = bytes_to_var(var_to_bytes(SaveGame.capture(world, hero, 2000.0)))
	_check(int(again["layout_version"]) == SaveGame.NEW_CITY and not (again["hero"] as Dictionary).has("layout_from"), "the new save is not marked as moved in")
	var at := hero.cell
	var second: Dictionary = (again["hero"] as Dictionary).duplicate(true)
	world.free()
	wh = _wake(again)
	_same(wh[1], second, "second time")
	_same_home(wh[1], second, Vector2i.ZERO, "second time")
	_check((wh[1] as Hero).cell == at, "he stands elsewhere the second time")
	(wh[0] as WorldMap).free()
	_done()


func land_stays() -> void:
	var g := WorldCache.shared(SEED, runner.get("_world_cfg"))
	var far := _city().town.clearing
	var land := Housing.find_plot_near(g, LAND, far.get_center() + Vector2i(0, far.size.y / 2 + 60), 200, func(r: Rect2i) -> bool: return not r.grow(20).intersects(far))
	_check(land.has_area(), "no open land south of the new city")
	var data := _old_save(land, func(_w: WorldMap, h: Hero) -> Vector2i: return h.house.inside())
	var old: Dictionary = (data["hero"] as Dictionary).duplicate(true)
	var wh := _wake(data)
	_same(wh[1], old, "stayed")
	_same_home(wh[1], old, Vector2i.ZERO, "stayed")
	_check((wh[1] as Hero).cell == old["cell"], "he was at home and wakes at %s" % (wh[1] as Hero).cell)
	(wh[0] as WorldMap).free()
	_done()


func heroes_wake() -> void:
	var g := WorldCache.shared(SEED, runner.get("_world_cfg"))
	var inn: Dictionary = g.town.buildings.filter(func(b: Dictionary) -> bool: return int(b.get("box_stories", 1)) > 1)[0]
	var caves := g.pois.pois_in_rect(Rect2i(g.town.spawn_cell, Vector2i.ZERO).grow(500)).filter(func(p: Dictionary) -> bool: return not (p.get("dungeon", {}) as Dictionary).is_empty())
	_check(not caves.is_empty(), "no cave near the city")
	for spot: Array in [["in the street", g.town.spawn_cell], ["in a house", (inn.rect as Rect2i).get_center()], ["upstairs", Upstairs.on_floor((inn.rect as Rect2i).get_center(), 1)]]:
		var data := _old_save(Rect2i(), func(_w: WorldMap, _h: Hero) -> Vector2i: return spot[1])
		(data["hero"] as Dictionary)["cell"] = spot[1]
		var old: Dictionary = (data["hero"] as Dictionary).duplicate(true)
		var wh := _wake(data)
		var hero: Hero = wh[1]
		var gen := (wh[0] as WorldMap).generator
		_same(hero, old, spot[0])
		_check(gen.is_walkable(hero.cell) and gen.town.building_at(hero.cell).is_empty(), "%s: he wakes in a wall at %s" % [spot[0], hero.cell])
		var bank := hero.service_building("bank")
		_check(not bank.is_empty() and _walks(gen, hero.cell, bank.door_front), "%s: no way to the bank" % spot[0])
		(wh[0] as WorldMap).free()
	if not caves.is_empty():
		var at := g.dungeons.start_cell(caves[0].id, 1)
		var data := _old_save(Rect2i())
		(data["hero"] as Dictionary)["cell"] = at
		var wh := _wake(data)
		_check((wh[1] as Hero).cell == at and (wh[0] as WorldMap).generator.is_walkable(at), "in a cave: he woke at %s, was at %s" % [(wh[1] as Hero).cell, at])
		(wh[0] as WorldMap).free()
	_done()


func _done() -> void:
	_city().structures.clear()
	_city().safe_rects.clear()
	BuildingShape.set_layout_version(BuildingShape.CURRENT)


## Real characters (copies of their files) are the same people afterwards.
func real_saves() -> void:
	var dir := OS.get_environment("W3_SAVES")
	for f in DirAccess.get_files_at(dir):
		var data := SaveGame.migrate(FileAccess.open(dir.path_join(f), FileAccess.READ).get_var())  # (not SaveGame.read: it would write a backup beside the player's own saves)
		WorldGenerator.biome_scale = int(data.get("biome_scale", 1))
		WorldGenerator.continent_version = int(data.get("continent_version", 0))
		WorldGenerator.world_size = int(data.get("world_size", 0))
		var old: Dictionary = (data["hero"] as Dictionary).duplicate(true)
		var from := int(data["layout_version"])
		SaveGame.move_to_layout(data, SaveGame.NEW_CITY)
		BuildingShape.set_layout_version(SaveGame.NEW_CITY)
		var g := WorldGenerator.new(int(data["seed"]), runner.get("_world_cfg"))
		var world: WorldMap = runner.call("_make_world", g)
		SaveGame.restore_world(world, data["world"])
		var hero := Hero.new()
		world.add_child(hero)
		hero.setup(world, old["cell"], (runner.get("_hero_cfg") as Dictionary).duplicate(true), int(data["seed"]))
		SaveGame.restore_hero(hero, data["hero"])
		for what: Array in [["gold", hero.gold, old["gold"]], ["bank gold", hero.bank_gold, old["bank_gold"]], ["bag", hero.bag.items, old["bag"]], ["bank", hero.bank.items, old["bank"]],
				["gear", hero.equipment, old["equipment"]], ["crops", hero.farm.size(), (old.get("farm", []) as Array).size()],
				["land", Land.rect_of(hero).size, SaveGame._land_rect(old).size], ["house", hero.house != null, old.has("house")],
				["stored goods", hero.house.storage.items if hero.house != null else {}, (old.get("house", {}) as Dictionary).get("storage", {})]]:
			_check(what[1] == what[2], "%s: %s is %s, was %s" % [f, what[0], what[1], what[2]])
		_check(g.is_walkable(hero.cell), "%s: wakes in a wall" % f)
		var bank := hero.service_building("bank")
		_check(not bank.is_empty(), "%s: no bank" % f)
		print("  %s: layout %d, seed %d, from %s to %s, land %s to %s, bank gold %d" % [f, from, int(data["seed"]), old["cell"], hero.cell, SaveGame._land_rect(old), Land.rect_of(hero), hero.bank_gold])
		world.free()
	WorldGenerator.biome_scale = WorldGenerator.BIOME_SCALE_CURRENT
	WorldGenerator.continent_version = WorldGenerator.CONTINENT_VERSION_CURRENT
	WorldGenerator.world_size = WorldGenerator.WORLD_SIZE_DEFAULT
	BuildingShape.set_layout_version(BuildingShape.CURRENT)
