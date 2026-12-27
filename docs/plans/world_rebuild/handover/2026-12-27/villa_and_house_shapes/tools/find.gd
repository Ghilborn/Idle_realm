extends "res://tools/world3d/shot_game.gd"
func _shoot(m: Node, hero: Hero, path: String, hour: String) -> void:
	var seen := {}
	var hit: Variant = null
	for b: Dictionary in m.generator.town.buildings:
		if String(b.get("type", "")) == "villa":
			print("VILLA ", b.rect, " set ", b.get("set", "-"), " side ", b.get("door_side", "?"), " front ", b.get("door_front", "?"))
			if b.get("set", "") == "villa_terrace" and hit == null:
				hit = b
	if hit != null:
		hero.teleport(hit.door_front)
	await super._shoot(m, hero, path, hour)
