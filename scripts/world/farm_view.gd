class_name FarmView
extends Node2D
## The hero's farm drawn (Farming, owner 2026-12-20): a tilled field tile under every annual crop and grape vine (the
## desert field on desert land), and each plant's voxel sprite for its stage (PlantArt), its fruit sprite over it once
## ripe. The field tiles lie under the walkers; the plants are y-sorted children of the WorldMap, like trees. Re-made
## when the farm changes and every few seconds (plants grow in real time).

const REFRESH_SECONDS := 5.0

var _world: WorldMap
var _hero: Hero
var _ground: Node2D  # field tiles (z -1, under the walkers)
var _plants: Array[Node] = []
var _key := ""
var _timer := 0.0
## Headless runs (tests) draw nothing unless a test turns this on.
var active := DisplayServer.get_name() != "headless"


func setup(world: WorldMap, hero: Hero) -> void:
	_world = world
	_hero = hero
	name = "FarmView"
	_ground = Node2D.new()
	_ground.name = "FarmFields"
	_ground.z_index = -1
	_ground.y_sort_enabled = false
	world.add_child(_ground)
	set_process(active)
	rebuild()


func _process(delta: float) -> void:
	_timer += delta
	if _timer >= REFRESH_SECONDS:
		_timer = 0.0
		rebuild()


## What the farm shows now (plant, stage and anchor per entry): unchanged means nothing to redraw.
func _state_key() -> String:
	var t := Farming.now()
	var parts: Array[String] = []
	for at: Vector2i in _hero.farm:
		var sp := Farming.sprites(_hero.farm[at], t)
		parts.append("%d,%d:%s:%s" % [at.x, at.y, sp[0], sp[1]])
	parts.sort()
	return Farming.land_biome(_hero) + "|" + "|".join(parts)


func rebuild(force: bool = false) -> void:
	if _world == null or _hero == null or not active:
		return
	var key := _state_key()
	if key == _key and not force:
		return
	_key = key
	for n in _plants:
		n.queue_free()
	_plants.clear()
	for c in _ground.get_children():
		c.queue_free()
	var t := Farming.now()
	var field := "desert_field" if Farming.land_biome(_hero) == "desert" else "field"
	var shadows: Array[Sprite2D] = []
	for at: Vector2i in _hero.farm:
		var e: Dictionary = _hero.farm[at]
		var p := Farming.plant_def(String(e["id"]))
		var n := Farming.cells_of(p)
		if not Farming.is_tree(p):
			var f := PlantArt.sprite(_world, field, at, 1)
			if f != null:
				_ground.add_child(f)
		var sp := Farming.sprites(e, t)
		var sh := PlantArt.shadow(_world, sp[0], at, n)
		if sh != null:
			shadows.append(sh)
		for i in 2:
			if sp[i] == "":
				continue
			var s := PlantArt.sprite(_world, sp[i], at, n)
			if s == null:
				continue
			if i == 1:
				s.position.y += 0.1  # (the fruit over its plant)
			_world.add_child(s)
			_plants.append(s)
	for sh in shadows:
		_ground.add_child(sh)  # (after the field tiles: drawn over them, still under the walkers)


func _exit_tree() -> void:
	for n in _plants:
		if is_instance_valid(n):
			n.queue_free()
	_plants.clear()
	if is_instance_valid(_ground):
		_ground.queue_free()
