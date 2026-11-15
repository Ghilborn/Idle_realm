class_name Npc
extends Walker
## A townsperson: strolls around their home or workplace (or the whole town; shopkeepers
## stay inside their shop),
## pausing for a few seconds between walks. Shows their name above their head.

var npc_name := ""
var role := ""
var home: Vector2i
var wander := 4  # tiles from home; -1 = anywhere in town
var town_area: Rect2i
## Indoor workers (shopkeepers) keep to this floor area; empty = anywhere nearby.
var stay_in := Rect2i()


func setup(world: WorldMap, spec: Dictionary, rng_seed: int) -> void:
	npc_name = String(spec.get("name", ""))
	role = String(spec.get("role", ""))
	home = spec.get("home", Vector2i.ZERO)
	wander = int(spec.get("wander", 4))
	town_area = spec.get("area", world.generator.town.bounds)
	stay_in = spec.get("stay_in", Rect2i())
	move_speed_tiles = 1.7
	rest_time_min = 2.0
	rest_time_max = 7.0
	var body: Array[String] = []
	for layer in spec.get("body", ["clothes", "male_head1"]):
		body.append(String(layer))
	var frames := HeroSprites.build_cached(body, String(spec.get("weapon", "")), HeroSprites.WALK_ONLY_COLUMNS)
	setup_walker(world, home, frames, rng_seed)
	name = "Npc_%s" % npc_name.validate_node_name()
	rest(_rng.randf_range(0.0, rest_time_max))  # don't all start walking at once


func step(delta: float) -> void:
	visible = _world.is_shown(cell)  # villagers out in the wilds hide in the fog (when fog is on)
	super.step(delta)


func _on_rest_finished() -> void:
	for _attempt in 12:
		var target: Vector2i
		if wander < 0:
			target = Vector2i(
				_rng.randi_range(town_area.position.x, town_area.end.x - 1),
				_rng.randi_range(town_area.position.y, town_area.end.y - 1))
		else:
			target = home + Vector2i(_rng.randi_range(-wander, wander), _rng.randi_range(-wander, wander))
		if stay_in.has_area() and not stay_in.has_point(target):
			continue
		if not town_area.has_point(target) or not _world.generator.is_walkable(target):
			continue
		if walk_to(target, 6):
			return
	rest()


func _ready() -> void:
	queue_redraw()


func _draw() -> void:
	if npc_name == "":
		return
	var font := ThemeDB.fallback_font
	var size := 13
	var w := font.get_string_size(npc_name, HORIZONTAL_ALIGNMENT_LEFT, -1, size).x
	var pos := Vector2(-w / 2.0, -HeroSprites.ANCHOR.y + 44.0)
	draw_string_outline(font, pos, npc_name, HORIZONTAL_ALIGNMENT_LEFT, -1, size, 3, Color(0, 0, 0, 0.75))
	draw_string(font, pos, npc_name, HORIZONTAL_ALIGNMENT_LEFT, -1, size, Color("cfe0ff"))
