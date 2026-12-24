extends RefCounted
## The torch's drawn flame (TorchFlameFx): it shows while a torch is held, and not without one.

var runner: Object


func _init(the_runner: Object) -> void:
	runner = the_runner


func _check(cond: bool, msg: String) -> void:
	runner.call("_check", cond, msg)


func flame_anchors() -> void:
	var made: Array = runner.call("_spawn_hero", 7, Vector2i.ZERO, {}, [])
	var hero: Hero = made[1]
	var fx := TorchFlameFx.new()
	hero.visual.add_child(fx)
	fx.setup(hero)
	hero.equipment["offhand"] = ""
	fx.step(0.1)
	_check(not fx.visible, "no flame without a torch")
	hero.equipment["offhand"] = "torch:logs"
	fx.step(0.1)
	_check(fx.visible, "a held torch burns")
	hero._held_tool = "fishing_rod"
	fx.step(0.1)
	_check(not fx.visible, "the torch is away while fishing")
	(made[0] as WorldMap).free()
