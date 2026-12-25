extends RefCounted
## World rebuild: the people and animals of the 3D view (ActorLayer, ActorCard). Run from tests/run_tests.gd (cases() lists the tests).

const SEED := 7
const MANY := 30

var runner: Object


func _init(the_runner: Object) -> void:
	runner = the_runner


func cases() -> Array:
	return [
		["world3d: every walker gets a body and loses it", come_and_go],
		["world3d: a card covers its sprite to the pixel", card_covers],
	]


func _check(cond: bool, msg: String) -> void:
	runner.call("_check", cond, msg)


func come_and_go() -> void:
	var root: Node = runner.get("root")
	var g := WorldCache.shared(SEED, runner.get("_world_cfg"))
	var world := WorldMap.new()
	world.draws = false
	world.setup(g, runner.get("_world_cfg"))
	root.add_child(world)
	var hero := Hero.new()
	world.add_child(hero)
	hero.setup(world, g.town.spawn_cell, (runner.get("_hero_cfg") as Dictionary).duplicate(true), 5, Personality.from_ids([]))
	var cam := Camera2D.new()
	hero.add_child(cam)
	var origin := Iso3D.origin
	var view := World3DView.new()
	view.setup(world, hero, cam)
	root.add_child(view)
	var layer: ActorLayer
	for l in view.layers:
		if l is ActorLayer:
			layer = l
	_check(layer != null, "the view has no ActorLayer")
	layer.step(0.1)
	_check(layer.bodies.size() == 1 and layer.bodies[hero] != null, "the hero has a body")
	# Animals and monsters of every sort come after the view.
	var beasts := ["cow", "sheep", "horse", "mule", "chicken"]
	var foes := ["wolf", "draugr", "skeleton"]
	var all: Array[Node2D] = []
	for i in MANY:
		var n: Node2D
		if i % 2 == 0:
			n = Animal.new()
			world.add_child(n)
			(n as Animal).setup(world, beasts[i / 2 % beasts.size()], Rect2i(hero.cell, Vector2i(3, 3)), i + 1)
		else:
			n = Monster.new()
			world.add_child(n)
			(n as Monster).setup(world, foes[i / 2 % foes.size()], hero.cell + Vector2i(i % 5, i / 5), hero, i)
		world.child_entered_tree.emit(n)  # (the test runner has no window yet: nothing is in the tree, nobody says it)
		all.append(n)
	layer.step(0.1)
	_check(layer.bodies.size() == MANY + 1, "%d bodies for %d" % [layer.bodies.size(), MANY + 1])
	for n in all:
		var a: Actor3D = layer.bodies[n]
		_check(a != null, "%s has no body" % n.name)
		if a == null:
			continue
		var at := Iso3D.from_px(n.position, view.zero, Iso3D.up_of_px((n as Walker).lift()) if n is Walker else 0.0)
		_check(a.position.distance_to(at) < 0.001, "%s stands %s off" % [n.name, a.position - at])
		_check(a.card.quads.size() > 0 and a.card.quads[0].visible, "%s shows nothing" % n.name)
		for s in ActorCard.sprites_of((n as Walker).visual if n is Walker else n):
			_check(not s.visible, "%s is still drawn in 2D" % n.name)
	# Hidden walkers are hidden; upstairs they show only to who is on that floor.
	all[1].visible = false
	(all[3] as Monster).cell = Upstairs.on_floor(hero.cell, 1)
	layer.step(0.1)
	_check(not layer.bodies[all[1]].visible, "a hidden walker shows")
	_check(not layer.bodies[all[3]].visible, "somebody upstairs shows from below")
	_check(layer.bodies[all[5]].visible, "the others show")
	for n in all:
		world.child_exiting_tree.emit(n)
		n.free()
	_check(layer.bodies.size() == 1, "%d bodies are left" % (layer.bodies.size() - 1))
	layer.step(0.1)
	world.view_3d = null
	view.free()
	world.free()
	Iso3D.origin = origin
	Grey3D.drop_material()


## The corners of the upright picture, seen by the camera, lie on the corners of the 2D sprite.
func card_covers() -> void:
	var s := Sprite2D.new()
	var img := Image.create(40, 60, false, Image.FORMAT_RGBA8)
	s.texture = ImageTexture.create_from_image(img)
	s.offset = Vector2(3, -20)
	s.scale = Vector2(0.8, 0.8)
	s.position = Vector2(2, 9)
	var r := ActorCard.rect_of(s, s.texture)
	var card := ActorCard.new()
	var quad := card.basis * ActorCard.place(s.transform, r).basis
	var mid := card.basis * ActorCard.place(s.transform, r).origin
	var view := Basis.from_euler(Iso3D.TILT * PI / 180.0)
	for c: Vector2 in [Vector2(-0.5, 0.5), Vector2(0.5, 0.5), Vector2(0.5, -0.5), Vector2(-0.5, -0.5)]:
		var seen := (mid + quad * Vector3(c.x, c.y, 0.0)) * view * Iso3D.PX
		var want := s.transform * (r.get_center() + Vector2(c.x, -c.y) * r.size)
		_check(Vector2(seen.x, -seen.y).distance_to(want) < 0.01, "a corner is at %s, not %s" % [Vector2(seen.x, -seen.y), want])
	card.free()
	s.free()
