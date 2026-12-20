extends RefCounted
## Save version 4 (open cities, layout 5): old saves (versions 2 and 3, older city layouts) load into
## the new city. Run from tests/run_tests.gd, e.g.
##   _run("saves v4: ...", preload("res://tests/test_saves_v4.gd").new(self).house_moves_to_the_new_plot)

const SEED := 7
## (one file per test process: check.ps1 runs groups side by side, and these tests could read each other's save)
var PATH := "user://test_save_v4_%d.dat" % OS.get_process_id()
var BACKUP := (SaveGame.BACKUP_DIR % SaveGame.VERSION) + "/test_save_v4_%d.dat" % OS.get_process_id()

var runner: Object


func _init(the_runner: Object) -> void:
	runner = the_runner


func _check(cond: bool, msg: String) -> void:
	runner.call("_check", cond, msg)


func _world() -> Array:
	var g := WorldCache.shared(SEED, runner.get("_world_cfg"))
	return runner.call("_combat_world", SEED, g.town.spawn_cell, [], false)


func _write_raw(data: Dictionary) -> void:
	var f := FileAccess.open(PATH, FileAccess.WRITE)
	f.store_var(data)
	f.close()


func _clean() -> void:
	SaveGame.delete(PATH)
	if FileAccess.file_exists(BACKUP):
		DirAccess.remove_absolute(BACKUP)


## A building of the new city that is not the plot, with its footprint.
func _building(g: WorldGenerator, min_area: int = 16) -> Dictionary:
	for b in g.town.buildings:
		if not bool(b.get("plot", false)) and (b["rect"] as Rect2i).get_area() >= min_area:
			return b
	return {}


## An old-layout save of version `version` (2 or 3): the hero with a house of `deed` on an "old city plot"
## that now lies where a building of the new city stands, with contents, a stall, an order, a horse tied at
## a post that no longer exists, a bookmark and quests.
func _fixture(world: WorldMap, hero: Hero, version: int, deed: String, cell_in_house: bool = false) -> Dictionary:
	var g := world.generator
	var b := _building(g)
	var at: Rect2i = b["rect"]
	var size := Housing.size_of(deed)
	var house_rect := Rect2i(at.position, size)
	hero.skills.values["mining"] = 61.5
	hero.gold = 111
	hero.bank_gold = 2222
	hero.bag.add("iron_ore", 5)
	hero.bag.add("quest_package")
	hero.stall = {"items": {"hatchet:iron_ore": 3}, "sold": 4, "earned": 99}
	hero.horse = {"name": "Bramble", "where": "post", "post": Vector2i(-77, -77), "stable": Vector2i(1, 1)}
	hero.orders.career = "blacksmithing"
	hero.orders.focus = "career"
	hero.bookmarks = [{"name": "Old market", "cell": [at.get_center().x, at.get_center().y]}]
	var alive: String = String(g.town.npc_specs[0]["name"])
	hero.life.friends = {alive: {"score": 30.0, "last": 5.0, "role": "x"}, "Gone the Baker": {"score": 40.0, "last": 5.0, "role": "baker"}}
	hero.quests.npc_seen = {alive: 10.0, "Gone the Baker": 12.0}
	var data := SaveGame.capture(world, hero, 1000.0)
	data["version"] = version
	data["layout_version"] = 3
	var h: Dictionary = data["hero"]
	h["cell"] = house_rect.get_center() if not cell_in_house else Upstairs.on_floor(house_rect.get_center(), 1)
	h["city_plot"] = {"sid": 9, "rect": house_rect.grow(2), "price": 330}
	h["plot_cache"] = {"deed_keep": {"rect": house_rect, "sid": 9}}
	h["house"] = {"deed": deed, "rect": house_rect, "storage": {"silver_ore": 7}, "furniture": {"bed": 1, "rug": 2, "storage_chest": 1}, "built_at": 50.0}
	h["quests"] = {"quests": [
		{"id": "q1", "state": "active", "kind": "message", "title": "A letter", "stage": "go", "dest_name": "Nobody Atall", "turn_in_name": g.town.town_name,
			"turn_in": Vector2i(3, 3), "site": Vector2i(4, 4), "item": "quest_package", "rarity": 0},
		{"id": "q2", "state": "active", "kind": "gather", "title": "Herbs", "stage": "return", "turn_in_name": g.town.town_name,
			"turn_in": Vector2i(3, 3), "site": Quests.NONE, "item": "", "rarity": 0},
	], "priority": "q1", "next_id": 3, "npc_seen": hero.quests.npc_seen.duplicate()}
	var w: Dictionary = data["world"]
	var st: Dictionary = w["structures"]
	for y in range(house_rect.position.y, house_rect.end.y):
		for x in range(house_rect.position.x, house_rect.end.x):
			st[Vector2i(x, y)] = WorldGenerator.Tile.BUILDING
	(w["safe_rects"] as Array).append(house_rect.grow(2))
	data["_house_rect"] = house_rect
	return data


## Reads like main.gd does; `pre` may change the fresh world between restore_world and restore_hero.
func _load(pre: Callable = Callable()) -> Array:
	var data := SaveGame.read(PATH)
	_check(not data.is_empty(), "the old save reads")
	if data.is_empty():
		return []
	var g2 := WorldCache.shared(int(data["seed"]), runner.get("_world_cfg"))
	var world2: WorldMap = runner.call("_make_world", g2)
	SaveGame.restore_world(world2, data["world"])
	var hero2 := Hero.new()
	world2.add_child(hero2)
	hero2.setup(world2, (data["hero"] as Dictionary)["cell"], (runner.get("_hero_cfg") as Dictionary).duplicate(true), int(data["seed"]))
	if pre.is_valid():
		pre.call(g2)
	SaveGame.restore_hero(hero2, data["hero"])
	return [world2, hero2, data]


func _open(g: WorldGenerator, c: Vector2i) -> bool:
	return g.is_walkable(c) and (not g.town.contains(c) or g.town.building_at(c).is_empty())


## Versions 2 and 3, a house of each tier on the old plot: it moves to the new plot with everything in it.
func house_moves_to_the_new_plot() -> void:
	var versions: Array[int] = [2, 3, 3, 2, 3]
	var deeds: Array[String] = ["deed_cottage", "deed_stone_house", "deed_villa", "deed_tower", "deed_keep"]
	for i in deeds.size():
		_clean()
		var wh := _world()
		var world: WorldMap = wh[0]
		var hero: Hero = wh[1]
		var fixture := _fixture(world, hero, versions[i], deeds[i])
		var old_rect: Rect2i = fixture["_house_rect"]
		fixture.erase("_house_rect")
		_write_raw(fixture)
		var loaded := _load()
		if loaded.is_empty():
			world.free()
			continue
		var world2: WorldMap = loaded[0]
		var hero2: Hero = loaded[1]
		var data: Dictionary = loaded[2]
		var g2 := world2.generator
		var tag := "v%d %s" % [versions[i], deeds[i]]
		_check(int(data["version"]) == SaveGame.VERSION and int(data["migrated_from"]) == versions[i] and int(data["layout_version"]) == BuildingShape.CURRENT, "%s: migrated to version %d, layout %d" % [tag, SaveGame.VERSION, BuildingShape.CURRENT])
		_check(is_equal_approx(hero2.skills.value("mining"), 61.5) and hero2.gold == 111, "%s: progress kept" % tag)
		var plot := CityPlots.plots(g2)[0]
		_check(hero2.house != null and hero2.house.deed_id == deeds[i], "%s: the house is back" % tag)
		if hero2.house == null:
			world.free()
			world2.free()
			continue
		var land := Land.rect_of(hero2)
		_check(land.encloses(hero2.house.rect) and not land.intersects(g2.town.clearing) and not (plot["rect"] as Rect2i).intersects(hero2.house.rect) and hero2.city_plot.is_empty(),
			"%s: moved out of the city onto the hero's own land (v16; land %s, house %s)" % [tag, land, hero2.house.rect])
		_check(Land.fits(land, hero2.house.rect.size) and int(hero2.land.get("paid", -1)) == 0 and hero2.bank_gold == 2222, "%s: the land is free, nothing else paid or refunded (bank %d)" % [tag, hero2.bank_gold])
		_check(hero2.house.furniture_count("bed") == 1 and hero2.house.furniture_count("rug") == 2 and hero2.house.furniture_count("storage_chest") == 1, "%s: furniture kept" % tag)
		_check(int(hero2.house.storage.items.get("silver_ore", 0)) == 7 and is_equal_approx(hero2.house.built_at, 50.0), "%s: stored goods and age kept" % tag)
		_check(int(hero2.stall["items"].get("battle_axe:iron_ore", 0)) == 3 and int(hero2.stall["earned"]) == 99, "%s: the stall kept" % tag)
		_check(g2.is_walkable(hero2.house.door_front()) and g2.is_walkable(Land.gate(hero2)) and not g2.is_walkable(land.position), "%s: the door is open, the gate open, the fence closed" % tag)
		_check(not g2.structures.has(old_rect.get_center()) or old_rect.intersects(hero2.house.rect), "%s: the old house's walls are gone" % tag)
		_check(not g2.safe_rects.has(old_rect.grow(2)), "%s: the old safe zone is gone" % tag)
		# The hero stood inside the old house: now at the new one's floor, on open ground.
		_check(hero2.house.rect.has_point(hero2.cell) and g2.is_walkable(hero2.cell), "%s: wakes in the house (%s, house %s)" % [tag, hero2.cell, hero2.house.rect])
		# Orders, horse, bookmark, quests.
		_check(hero2.orders.career == "blacksmithing" and not hero2.service_building("blacksmith").is_empty(), "%s: the order stays and its service resolves in the new city" % tag)
		var where := String(hero2.horse.get("where", ""))
		_check(where == "stables" or (where == "post" and g2.town.is_post(hero2.horse["post"])), "%s: the horse is at a real post or the Stables (%s)" % [tag, where])
		_check(not hero2.horse.has("stable"), "%s: old stable dropped" % tag)
		var bm: Array = hero2.bookmarks[0]["cell"]
		_check(_open(g2, Vector2i(int(bm[0]), int(bm[1]))), "%s: the bookmark is on open ground" % tag)
		var q1 := hero2.quests.get_quest("q1")
		var q2 := hero2.quests.get_quest("q2")
		_check(String(q1["state"]) == "failed" and not hero2.bag.has("quest_package"), "%s: the letter for someone who is gone ends, its parcel dropped" % tag)
		_check(String(q2["state"]) == "active" and q2["turn_in"] == g2.town.plaza.get_center(), "%s: the other quest turns in at the new plaza" % tag)
		_check(hero2.quests.priority_id == "", "%s: the failed quest is no longer the priority" % tag)
		# Saving again writes the current version.
		var again := SaveGame.capture(world2, hero2, 2000.0)
		_check(int(again["version"]) == SaveGame.VERSION and int(again["layout_version"]) == BuildingShape.CURRENT and not (again["hero"] as Dictionary).has("layout_from"), "%s: saved again as version 4" % tag)
		world.free()
		world2.free()
	_clean()


## A hero standing in a cell that is a building (or upstairs in a building) of the new city ends on open ground nearby.
func hero_in_a_blocked_cell() -> void:
	for upstairs in [false, true]:
		_clean()
		var wh := _world()
		var world: WorldMap = wh[0]
		var hero: Hero = wh[1]
		var data := _fixture(world, hero, 3, "deed_cottage")
		data.erase("_house_rect")
		(data["hero"] as Dictionary).erase("house")
		(data["hero"] as Dictionary).erase("city_plot")
		var b := _building(world.generator)
		var inside: Vector2i = (b["rect"] as Rect2i).get_center()
		(data["hero"] as Dictionary)["cell"] = Upstairs.on_floor(inside, 1) if upstairs else inside
		_write_raw(data)
		var loaded := _load()
		if loaded.is_empty():
			world.free()
			continue
		var hero2: Hero = loaded[1]
		var g2: WorldGenerator = (loaded[0] as WorldMap).generator
		var tag := "upstairs" if upstairs else "in a building"
		_check(_open(g2, hero2.cell) and not Upstairs.is_upstairs(hero2.cell), "%s: moved to open ground (%s)" % [tag, hero2.cell])
		_check(Vector2(hero2.cell - inside).length() <= float(SaveGame.SAFE_CELL_RADIUS) + 1.0, "%s: and close by (%s from %s)" % [tag, hero2.cell, inside])
		_check(hero2.house == null and hero2.city_plot.is_empty(), "%s: no house, no plot" % tag)
		var alive_name: String = String(g2.town.npc_specs[0]["name"])
		_check(hero2.life.friends.has(alive_name) and hero2.life.friends.has("Gone the Baker"), "%s: friends (townsfolk and villagers) are all kept (%s)" % [tag, hero2.life.friends.keys()])
		_check(hero2.quests.npc_seen.has(alive_name) and hero2.quests.npc_seen.has("Gone the Baker"), "%s: same for the offered-something record" % tag)
		world.free()
		(loaded[0] as WorldMap).free()
	_clean()


## No plot in the city any more: the house goes to the wilds nearest, the plot's price comes back.
## A wilds house that is still on open land stays where it is.
func no_plot_goes_to_the_wilds() -> void:
	_clean()
	var wh := _world()
	var world: WorldMap = wh[0]
	var hero: Hero = wh[1]
	var fixture := _fixture(world, hero, 3, "deed_stone_house")
	var old_rect: Rect2i = fixture["_house_rect"]
	fixture.erase("_house_rect")
	_write_raw(fixture)
	var loaded := _load(func(g: WorldGenerator) -> void:
		for b in g.town.buildings:
			b["plot"] = false  # (the city has no plot for sale)
		CityPlots._cache_town = null)
	if loaded.is_empty():
		world.free()
		return
	var hero2: Hero = loaded[1]
	var g2: WorldGenerator = (loaded[0] as WorldMap).generator
	_check(hero2.house != null and hero2.city_plot.is_empty(), "the house stands, with no plot")
	if hero2.house != null:
		_check(not hero2.house.rect.grow(2).intersects(g2.town.bounds) and Housing.plot_ok(g2, hero2.house.rect, hero2.house.rect), "out in the wilds, just outside the city (%s)" % hero2.house.rect)
		_check(hero2.house.furniture_count("rug") == 2 and int(hero2.house.storage.items.get("silver_ore", 0)) == 7, "contents kept")
		_check(hero2.bank_gold == 2222 + 330, "the plot's price came back (bank %d)" % hero2.bank_gold)
		_check(hero2.house.rect.has_point(hero2.cell), "the hero wakes in the moved house")
		_check(Vector2(hero2.house.center() - old_rect.get_center()).length() < 400.0, "reasonably near where it stood")
	CityPlots._cache_town = null
	_clean()
	world.free()
	(loaded[0] as WorldMap).free()

	# A wilds house far from the city is left alone.
	var wh2 := _world()
	var w3: WorldMap = wh2[0]
	var h3: Hero = wh2[1]
	h3.priorities["build"] = 60.0
	var wild := Housing.find_plot(h3, Housing.size_of("deed_cottage"))
	_check(wild.has_area(), "a wilds spot")
	var f2 := _fixture(w3, h3, 3, "deed_cottage")
	f2.erase("_house_rect")
	var hd: Dictionary = (f2["hero"] as Dictionary)["house"]
	hd["rect"] = wild
	(f2["hero"] as Dictionary)["city_plot"] = {}
	(f2["hero"] as Dictionary)["cell"] = wild.get_center()
	for y in range(wild.position.y, wild.end.y):
		for x in range(wild.position.x, wild.end.x):
			(f2["world"]["structures"] as Dictionary)[Vector2i(x, y)] = WorldGenerator.Tile.BUILDING
	_write_raw(f2)
	var l2 := _load()
	if not l2.is_empty():
		var h4: Hero = l2[1]
		_check(h4.house != null and h4.house.rect == wild, "the wilds house stays")
		_check(h4.city_plot.is_empty(), "no plot owned")
		(l2[0] as WorldMap).free()
	_clean()
	w3.free()


## The save file and the characters folder are copied once, before the first migration.
func backup_once() -> void:
	_clean()
	var chars_file := "user://characters/__backup_test.dat"
	DirAccess.make_dir_recursive_absolute("user://characters")
	var cf := FileAccess.open(chars_file, FileAccess.WRITE)
	cf.store_string("character")
	cf.close()
	var chars_backup := (SaveGame.BACKUP_DIR % SaveGame.VERSION) + "/characters/__backup_test.dat"
	if FileAccess.file_exists(chars_backup):
		DirAccess.remove_absolute(chars_backup)
	if DirAccess.dir_exists_absolute((SaveGame.BACKUP_DIR % SaveGame.VERSION) + "/characters"):
		DirAccess.remove_absolute((SaveGame.BACKUP_DIR % SaveGame.VERSION) + "/characters")  # (only if empty; else it already holds a real backup)
	_write_raw({"version": 3, "layout_version": 3, "seed": 7, "hero": {"cell": Vector2i(1, 2)}, "world": {}})
	var d := SaveGame.read(PATH)
	_check(int(d.get("version", 0)) == SaveGame.VERSION and int(d.get("layout_version", 0)) == BuildingShape.CURRENT, "the old save migrates")
	_check(FileAccess.file_exists(BACKUP), "the save file was backed up")
	var bf := FileAccess.open(BACKUP, FileAccess.READ)
	var bv: Variant = bf.get_var()
	bf.close()
	_check(bv is Dictionary and int((bv as Dictionary)["version"]) == 3, "the backup is the untouched old save")
	_check(DirAccess.dir_exists_absolute((SaveGame.BACKUP_DIR % SaveGame.VERSION) + "/characters"), "the characters folder was backed up")
	# A second read (another old file under the same name) does not overwrite the first backup.
	_write_raw({"version": 2, "seed": 7, "hero": {}, "world": {}})
	SaveGame.read(PATH)
	var bf2 := FileAccess.open(BACKUP, FileAccess.READ)
	var bv2: Variant = bf2.get_var()
	bf2.close()
	_check(bv2 is Dictionary and int((bv2 as Dictionary)["version"]) == 3, "backed up once: the first copy is kept")
	# A current save is not backed up again or changed.
	_write_raw({"version": SaveGame.VERSION, "layout_version": BuildingShape.CURRENT, "seed": 7, "hero": {}, "world": {}})
	var cur := SaveGame.read(PATH)
	_check(not cur.has("migrated_from") and not cur.has("layout_from"), "a current save reads as is")
	if FileAccess.file_exists(chars_file):
		DirAccess.remove_absolute(chars_file)
	if FileAccess.file_exists(chars_backup):
		DirAccess.remove_absolute(chars_backup)
	_clean()
