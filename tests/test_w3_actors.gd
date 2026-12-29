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
		["world3d: names, words and numbers follow the 3D head up a pier, into a house and onto a kerb", heads],
		["world3d: names stay on the heads on hills and where the ground dips to the shore", heads_on_hills],
		["world3d: a card covers its sprite to the pixel", card_covers],
	]


func _check(cond: bool, msg: String) -> void:
	runner.call("_check", cond, msg)


## A house whose floor lies 0.4 over the ground, on some cells.
class HighHouse extends Node3D:
	var fire := {"A": Vector3.ZERO, "B": Vector3.ZERO, "C": Vector3.ZERO}

	func raised() -> float:
		return 0.4

	func storey() -> float:
		return Iso3D.STOREY

	func air(_p: Vector3, _tones: Array[Vector3]) -> Array[Vector3]:
		return [Vector3.ONE, Vector3.ONE, Vector3.ONE, Vector3.ONE, Vector3.ONE, Vector3.ONE]


class HighLayer extends WorldLayer3D:
	var rect := Rect2i()
	var house := HighHouse.new()

	func house_at(cell: Vector2i) -> Node3D:
		return house if rect.has_point(cell) else null


func heads() -> void:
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
	var view := World3DView.new()
	view.setup(world, hero, cam)
	root.add_child(view)
	var actors: ActorLayer
	for l in view.layers:
		if l is ActorLayer:
			actors = l
	var high := HighLayer.new()
	high.rect = Rect2i(hero.cell + Vector2i(3, 0), Vector2i(3, 3))
	view.layers.append(high)
	var others: Array[Monster] = []
	for off: Vector2i in [Vector2i(-2, 1), Vector2i(0, 3), Vector2i(4, 1)]:  # on the ground, on a boat, in the house
		var m := Monster.new()
		world.add_child(m)
		m.setup(world, "wolf", hero.cell + off, hero, 3)
		world.child_entered_tree.emit(m)
		others.append(m)
	others[1].boat_lift = 30.0
	actors.step(0.0)  # (no time passed: all bodies are made at once, not a few a frame)
	for turn in 2:  # the hero outside, then in the house: he is always the one who stands right
		if turn == 1:
			hero.cell = high.rect.position
			hero.position = world.map_to_local(hero.cell)
		for m in others:
			m._update_lift()
		actors.step(0.1)
		_check(hero.over == 0.0, "the hero's own things move by %.1f" % hero.over)
		for i in others.size():
			var m := others[i]
			var d: Vector3 = actors.bodies[m].position - actors.bodies[hero].position
			var seen := (d.x + d.z) * 16.0 - d.y * Iso3D.PX_UP
			var drawn := m.position.y - hero.position.y - m.head_lift() + hero.head_lift()
			_check(absf(seen - drawn) < 0.6, "turn %d, no. %d: the head is at %.1f, its name's place at %.1f" % [turn, i, seen, drawn])
			_check(absf(m.visual.position.y + m.head_lift()) < 0.6, "no. %d: what hangs on the body is %.1f off" % [i, m.visual.position.y + m.head_lift()])
	_check(absf(others[0].over + 0.4 * Iso3D.PX_UP) < 0.6, "from inside, the street lies lower: %.1f" % others[0].over)
	# Numbers and spells start where the picture of the one hit is.
	_check(is_equal_approx(Walker.lift_at(world, others[1].position), others[1].head_lift()), "a number over the boat: %.1f" % Walker.lift_at(world, others[1].position))
	_check(is_equal_approx(Walker.lift_at(world, others[1].position + Vector2(0, -34)), others[1].head_lift()), "one over the head on the boat")
	_check(absf(Walker.lift_at(world, others[0].position) - others[0].head_lift()) < 0.01, "one in the street")
	_check(Walker.lift_at(root, others[1].position) == 0.0, "elsewhere nothing is lifted")
	high.house.free()
	view.layers.erase(high)
	high.free()
	for m in others:
		world.child_exiting_tree.emit(m)
		m.free()
	world.view_3d = null
	view.free()
	world.free()


func heads_on_hills() -> void:
	var root: Node = runner.get("root")
	var g := WorldCache.shared(SEED, runner.get("_world_cfg"))
	var had := g.hills
	var base := g._base_cache
	var origin := Iso3D.origin
	g._base_cache = {}
	g.hills = RollingHills.new(g)
	var world := WorldMap.new()
	world.draws = false
	var cfg: Dictionary = (runner.get("_world_cfg") as Dictionary).duplicate()
	cfg["load_radius_chunks"] = 1
	world.setup(g, cfg)
	root.add_child(world)
	var dips := 0
	for at: Vector2i in [Vector2i(56, 280), Vector2i(-32, -159)]:  # a hill, a shore
		var hero := Hero.new()
		world.add_child(hero)
		hero.setup(world, at, (runner.get("_hero_cfg") as Dictionary).duplicate(true), 5, Personality.from_ids([]))
		var cam := Camera2D.new()
		hero.add_child(cam)
		var view := World3DView.new()
		view.setup(world, hero, cam)
		root.add_child(view)
		view.grid._make_views()  # (the runner has nothing in the tree)
		world.update_around(at)
		for i in 2000:
			view.work(20000)
			view.ground.step(0.0)
			if view.ground.is_ready(world.cell_to_chunk(at)) and view.ground.is_ready(world.cell_to_chunk(at + Vector2i(4, 4))) and view.ground.is_ready(world.cell_to_chunk(at - Vector2i(4, 4))):
				break
		var actors: ActorLayer = view.get_node("ActorLayer")
		var wolf := Monster.new()
		world.add_child(wolf)
		wolf.setup(world, "wolf", at, hero, 3)
		world.child_entered_tree.emit(wolf)
		for i in 40:
			for w: Walker in [hero, wolf]:
				w.cell = at + (Vector2i(i % 8 - 4, i / 8 * 2 - 4) if w == hero else Vector2i(4 - i / 5, i % 5 * 2 - 4))
				w.position = world.map_to_local(w.cell)
				w._update_lift()
			actors.step(0.1)
			var stands := view.place_of(hero)
			var floor_ := stands.y - Iso3D.up_of_px(hero.lift()) - view.settle(stands, hero)  # (what World3DView._aim looks at)
			dips += int(absf(view.settle(stands, hero)) > 0.05)
			for w: Walker in [hero, wolf]:
				var d: Vector3 = view.place_of(w) - Vector3(stands.x, floor_, stands.z)
				var seen := (d.x + d.z) * 16.0 - d.y * Iso3D.PX_UP
				var drawn := w.position.y - hero.position.y - w.head_lift()
				_check(absf(seen - drawn) < 0.6, "%s at %s: the body is at %.1f, its name's place at %.1f" % ["the hero" if w == hero else "a wolf", w.cell, seen, drawn])
		world.child_exiting_tree.emit(wolf)
		wolf.free()
		world.view_3d = null
		for l in view.layers:
			l.finish()
		view.free()
		hero.free()
	_check(dips > 5, "the ground dipped under the hero only %d times" % dips)
	world.free()
	g.hills = had
	g._base_cache = base
	Iso3D.origin = origin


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
	for i in MANY:  # (new bodies come a few a frame: ActorLayer.MAKE_USEC)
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
