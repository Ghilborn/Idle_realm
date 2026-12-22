extends Node
## Fast single-launch in-game screenshot capture for all crafting & trade stations:
##   Godot --path A:\IdleRealm --resolution 720x1280 -- --stations-capture=build/shots/vox168_live --seed=9 --zoom=1.3

const TARGETS: Array[Array] = [
	["forge",           "blacksmith"],
	["smelter",         "smelter"],
	["fletching_bench", "bowyer"],
	["loom",            "weaver"],
	["spinning_wheel",  "weaver"],
	["alchemist_table", "alchemist"],
	["cauldron",        "alchemist"],
	["enchanter_table", "mages_guild"],
	["scribe_table",    "scribe"],
	["training_dummy",  "warriors_guild"],
	["target",          "warriors_guild"],
	["cooking_pot",     "tavern"],
]

var out_dir := ""
var main_node: Node
var hero: Hero
var _idx := 0
var _wait := 18
var _started := false
var _base_sprite_pos := Vector2.ZERO
var _base_shadow_pos := Vector2.ZERO
var _saved_base := false


func setup(the_main: Node, the_hero: Hero, dir: String) -> void:
	main_node = the_main
	hero = the_hero
	out_dir = dir


func _ready() -> void:
	DirAccess.make_dir_recursive_absolute(out_dir)


func _process(_delta: float) -> void:
	if not _started:
		_wait -= 1
		if _wait > 0:
			return
		_started = true
		_start_job()
		return
	_wait -= 1
	if _wait > 0:
		return
	if _idx < TARGETS.size():
		var tag := String(TARGETS[_idx][0])
		var path := "%s/%s.png" % [out_dir, tag]
		get_viewport().get_texture().get_image().save_png(path)
		print("Stations capture: saved ", path)
	_idx += 1
	if _idx >= TARGETS.size():
		print("Stations capture: DONE")
		get_tree().quit()
		return
	_start_job()


func _find_station(tag: String, pref_btype: String) -> Dictionary:
	var town = main_node.generator.town
	# First pass: preferred building type
	for pass_i in 2:
		for b: Dictionary in town.buildings:
			if pass_i == 0 and String(b.get("type", "")) != pref_btype:
				continue
			if not b.has("inside"):
				continue
			var lay := Interiors.layout_of(b)
			if lay.is_empty():
				continue
			for p: Dictionary in lay["floors"][0]["furniture"]:
				if String(p["tag"]) == tag and p["use_cell"] != InteriorLayout.NONE:
					var st := Hero.piece_stand(lay, p)
					if not st.is_empty():
						return {"b": b, "lay": lay, "p": p, "stand": st}
	return {}


func _start_job() -> void:
	while _idx < TARGETS.size():
		var tag := String(TARGETS[_idx][0])
		var pref := String(TARGETS[_idx][1])
		var found := _find_station(tag, pref)
		if found.is_empty():
			print("Stations capture: SKIP ", tag, " (not found in town)")
			_idx += 1
			continue
		var stand: Dictionary = found["stand"]
		if not _saved_base:
			_base_sprite_pos = hero._sprite.position
			var sh0 := hero.visual.get_node_or_null("Shadow") as Node2D if hero.visual != null else null
			if sh0 != null:
				_base_shadow_pos = sh0.position
			_saved_base = true
		hero._sprite.position = _base_sprite_pos
		var sh := hero.visual.get_node_or_null("Shadow") as Node2D if hero.visual != null else null
		if sh != null:
			sh.position = _base_shadow_pos
		hero.teleport(stand["cell"])
		if tag == "training_dummy" or tag == "target":
			if String(hero.equipment.get("weapon", "")) == "":
				hero.bag.add("sword", 1)
				hero.equip("sword")
			hero._hold_tool("")
		else:
			hero._hold_tool("mace" if tag == "forge" or tag == "anvil" else "none")
		if stand.has("shift") and Vector2(stand["shift"]) != Vector2.ZERO:
			hero._nudge_by(stand["shift"], stand.get("ground", stand["shift"]))
		var seated := bool(stand.get("seat", false))
		for k: String in hero.priorities:
			hero.priorities[k] = 0.0
		hero.work(1.0e9, ("sit" if hero._has_sit_pose() else "stance") if seated else "swing", stand["face"])
		# Snap camera immediately to hero
		if main_node.get("camera") != null:
			main_node.camera.global_position = hero.global_position
			main_node.camera.reset_smoothing()
		# Hide any overlapping NPCs near the station so the hero & station are clearly visible
		for n in main_node.world.get_children():
			if n is Npc:
				(n as Npc).visible = Monster._chebyshev((n as Npc).cell, stand["cell"]) > 4
		print("Stations capture: positioned at ", tag, " in ", found["b"].get("type", ""), " seated=", seated)
		_wait = 14
		return
	print("Stations capture: DONE")
	get_tree().quit()
