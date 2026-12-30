extends RefCounted
## World rebuild: the traces the hero leaves (HeroFx, S5-23). Found by tests/run_tests.gd.

const SAND := 10
const GRASS := 0
const STONE := 1
const MUD := 5

var runner: Object


## A flat ground of one kind.
class OneGround extends Ground3D:
	var kind := SAND

	func kind_drawn(_cell: Vector2i) -> int:
		return kind

	func height_at(_place: Vector2) -> float:
		return 0.0


func _init(the_runner: Object) -> void:
	runner = the_runner


func _check(cond: bool, msg: String) -> void:
	runner.call("_check", cond, msg)


func cases() -> Array:
	return [["world3d: hero traces: nothing without the switch", off], ["world3d: hero traces: prints on soft ground only, dust only where it is dry", grounds],
		["world3d: hero traces: wet feet mark stone for a few steps", wet], ["world3d: hero traces: never more prints than one draw holds", many]]


func _fx(how: int) -> HeroFx:
	HeroFx.on = how
	var view := World3DView.new()
	view.ground = OneGround.new()
	var fx := HeroFx.new()
	fx.setup(view)
	HeroFx.on = -1
	return fx


func _done(fx: HeroFx) -> void:
	fx.view.ground.free()
	fx.view.free()
	fx.free()


func off() -> void:
	var fx := _fx(0)
	fx.step(0.1)
	_check(fx.get_child_count() == 0 and fx.prints == null, "something is drawn though it is switched off")
	_done(fx)


func grounds() -> void:
	var fx := _fx(1)
	var g: OneGround = fx.view.ground
	for t: Array in [[SAND, 1.0, 1, 0], [SAND, 3.8, 1, 3], [MUD, 3.8, 1, 0], [GRASS, 3.8, 0, 0], [STONE, 3.8, 0, 0]]:  # kind, pace, prints, puffs
		g.kind = t[0]
		var had := [fx.laid, fx.puffs.visible_instance_count]
		fx._print(Vector2(5, 5), Vector2(0, 1), 0.0, t[1])
		_check(fx.laid - had[0] == t[2], "%d prints on ground %d" % [fx.laid - had[0], t[0]])
		_check(fx.puffs.visible_instance_count - had[1] == t[3], "%d puffs on ground %d at pace %.1f" % [fx.puffs.visible_instance_count - had[1], t[0], t[1]])
	_done(fx)


func wet() -> void:
	var fx := _fx(1)
	(fx.view.ground as OneGround).kind = STONE
	fx._wet = int(HeroFx.book().wet.steps)
	for i in 40:
		fx._print(Vector2(5, 5 + i), Vector2(0, 1), 0.0, 2.0)
	_check(fx.laid == int(HeroFx.book().wet.steps), "%d wet prints" % fx.laid)
	_done(fx)


func many() -> void:
	var fx := _fx(1)
	for i in HeroFx.PRINTS * 2 + 5:
		fx._print(Vector2(5, 5 + i), Vector2(0, 1), 0.0, 3.8)
	_check(fx.prints.visible_instance_count == HeroFx.PRINTS and fx.puffs.visible_instance_count == HeroFx.PUFFS, "%d prints, %d puffs" % [fx.prints.visible_instance_count, fx.puffs.visible_instance_count])
	_done(fx)
