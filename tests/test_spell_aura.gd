extends RefCounted
## The Spell Focus's drawn glow, and the market stall's reading of the hero (PropArt).

var runner: Object


func _init(the_runner: Object) -> void:
	runner = the_runner


func _check(cond: bool, msg: String) -> void:
	runner.call("_check", cond, msg)


func glow_and_stall() -> void:
	var made: Array = runner.call("_spawn_hero", 7, Vector2i.ZERO, {}, [])
	var world: WorldMap = made[0]
	var hero: Hero = made[1]
	_check(world.hero == hero, "the world knows its hero")
	var stall := PropArt.new()
	world.add_child(stall)
	stall.setup(world, hero.cell, "stall")
	_check(not stall._is_hero_stall(), "a stall that is not rented is a merchant's")
	hero.stall = {"cell": hero.cell, "face": hero.cell, "paid_until": hero.clock + 100.0}
	_check(stall._is_hero_stall(), "the rented stall is the hero's")

	var aura := SpellAura.new()
	hero.visual.add_child(aura)
	aura.setup(hero)
	hero.equipment["weapon"] = "sword:iron_ore"
	aura.step(0.1)
	_check(not aura.visible, "no glow without the focus")
	hero.equipment["weapon"] = "spell_focus:iron_ore"
	hero._refresh_look()
	if hero._sprite != null and hero._sprite.sprite_frames != null:
		aura.step(0.1)
		_check(aura.visible and aura.strength > 0.0, "the held focus glows")
		var idle := aura.strength
		hero._casting = {"id": "fireball", "left": 1.0}
		aura.step(0.1)
		_check(aura.strength > idle, "brighter while a spell is spoken")
	else:
		_check(false, "the test hero has a sprite")
