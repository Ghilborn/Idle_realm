extends Node2D
## Sets up the world, starting town, NPCs, hero, camera and HUD, and keeps chunks
## loaded around the hero.

## World seed. 0 picks a random seed each launch (saving arrives in a later milestone).
@export var world_seed: int = 0

var generator: WorldGenerator
var world: WorldMap
var hero: Hero
var camera: Camera2D
var hud: Hud
var npcs: Array[Npc] = []


func _ready() -> void:
	var world_cfg := GameData.load_json("res://data/world_gen.json")
	var town_cfg := GameData.load_json("res://data/town.json")
	var hero_cfg := GameData.load_json("res://data/hero.json")

	var seed_arg := _user_arg("seed")
	if seed_arg != "":
		world_seed = int(seed_arg)
	if world_seed == 0:
		world_seed = randi_range(1, 2_000_000_000)
	print("Idle Realm: world seed ", world_seed)

	generator = WorldGenerator.new(world_seed, world_cfg, town_cfg)

	world = WorldMap.new()
	world.name = "WorldMap"
	world.setup(generator, world_cfg)
	add_child(world)
	world.add_buildings(generator.town)

	# The hero starts in the town plaza (or in a chosen biome, for testing).
	hero = Hero.new()
	hero.name = "Hero"
	world.add_child(hero)  # inside the world so it Y-sorts with trees, buildings and NPCs
	hero.setup(world, _start_cell(), hero_cfg, world_seed)

	for i in generator.town.npc_specs.size():
		var npc := Npc.new()
		world.add_child(npc)
		npc.setup(world, generator.town.npc_specs[i], world_seed + 101 * (i + 1))
		npcs.append(npc)

	camera = Camera2D.new()
	camera.name = "Camera"
	var zoom := GameData.num(hero_cfg, "camera_zoom", 1.0)
	camera.zoom = Vector2(zoom, zoom)
	camera.position_smoothing_enabled = true
	camera.position_smoothing_speed = 6.0
	hero.add_child(camera)
	camera.make_current()

	hud = Hud.new()
	hud.name = "Hud"
	add_child(hud)
	hud.set_priorities(hero.priorities, hero.direction_priorities)
	hud.show_character(hero.hero_name, hero.personality.traits)
	print("Idle Realm: hero %s — %s" % [hero.hero_name, ", ".join(hero.personality.traits.map(func(t: Dictionary) -> String: return "%s (%s)" % [t["name"], t["intensity"]]))])

	hero.activity_changed.connect(hud.set_activity)
	hero.cell_changed.connect(_on_hero_cell_changed)
	hud.direction_priority_changed.connect(hero.set_direction_priority)
	hud.priority_changed.connect(hero.set_priority)
	hero.plan_changed.connect(_on_plan_changed)
	get_viewport().size_changed.connect(_frame_camera)

	# The hero knows their home town from the start.
	world.update_around(hero.cell)
	world.reveal_rect(generator.town.clearing)
	world.on_hero_moved(hero.cell, hero.reveal_radius())
	_frame_camera()
	if _user_arg("tab") != "":
		hud.open_tab(_user_arg("tab").capitalize())
	hud.set_activity(hero.activity)
	_update_info()


## Developer options after `--` on the command line:
##   --seed=12345          fixed world seed
##   --start-biome=swamp   start the hero in a walkable cell well inside that biome
##   --tab=character       open a HUD tab at start (for screenshots)
func _user_arg(key: String) -> String:
	for a in OS.get_cmdline_user_args():
		if a.begins_with("--%s=" % key):
			return a.get_slice("=", 1)
	return ""


func _start_cell() -> Vector2i:
	var biome_name := _user_arg("start-biome").to_lower()
	var biome := WorldGenerator.BIOME_KEYS.find(biome_name)
	if biome < 0:
		return generator.town.spawn_cell
	# Search outward in rings for a walkable cell well inside the requested biome.
	var depth := 8 if WorldGenerator.RARE_BIOMES.has(biome) else 20
	for r in range(60, 4000, 8):
		for i in 64:
			var a := TAU * i / 64.0
			var c := Vector2i(roundi(cos(a) * r), roundi(sin(a) * r))
			var deep := true
			for d: Vector2i in [Vector2i(depth, 0), Vector2i(-depth, 0), Vector2i(0, depth), Vector2i(0, -depth)]:
				if generator.biome_at(c + d) != biome:
					deep = false
					break
			if deep and generator.biome_at(c) == biome and generator.is_walkable(c):
				print("Idle Realm: starting in %s at %s" % [biome_name, c])
				return c
	return generator.town.spawn_cell


func _on_hero_cell_changed(cell: Vector2i) -> void:
	world.on_hero_moved(cell, hero.reveal_radius())
	_update_info()


## Shift the camera so the hero sits in the middle of the world view (the top part of
## the screen above the HUD panel), not the middle of the whole screen.
func _frame_camera() -> void:
	var h := get_viewport().get_visible_rect().size.y
	var hero_screen_y := h * Hud.WORLD_VIEW_FRACTION * 0.5
	camera.offset = Vector2(0, (h * 0.5 - hero_screen_y) / camera.zoom.y)


func _update_info() -> void:
	var c := hero.cell
	var place: String
	var danger := generator.danger_at(c)
	if generator.town.contains(c):
		place = "Town (safe)"
	else:
		place = "%s  %s" % [WorldGenerator.BIOME_NAMES[generator.biome_at(c)], "●".repeat(danger) + "○".repeat(5 - danger)]
	hud.set_info("%s   ·   Explored %s tiles   ·   (%d, %d)" % [
		place, _thousands(world.exploration.explored_count), c.x, c.y])


static func _thousands(n: int) -> String:
	var s := str(n)
	var out := ""
	while s.length() > 3:
		out = "," + s.right(3) + out
		s = s.left(s.length() - 3)
	return s + out


## Shows why the hero chose their current plan, e.g. "Mining · Born Miner, 12 tiles away".
func _on_plan_changed(plan: Dictionary) -> void:
	var reasons: Array = plan.get("reasons", [])
	var why := String(plan.get("label", ""))
	if not reasons.is_empty():
		why += "  ·  " + ", ".join(reasons.map(func(r: Variant) -> String: return String(r)))
	hud.set_why(why)


func _process(_delta: float) -> void:
	if hud and hero:
		hud.set_task_progress(hero.task_progress())
