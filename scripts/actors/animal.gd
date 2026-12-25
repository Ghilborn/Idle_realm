class_name Animal
extends Node2D
## A farm animal (cow, sheep, horse, chicken) ambling about its pasture or yard: drawn in
## code as a placeholder until there's proper art. Walks in straight lines to random
## spots in its area (pastures are open and fenced), grazes, and Y-sorts with everything.

const TIED_BACK := 0.3  # cells between the middle of its cell and where a tied horse stands
const SPEED := {"cow": 9.0, "sheep": 10.0, "horse": 14.0, "chicken": 16.0}  # pixels per second

var kind := "cow"
var area: Rect2i
var _world: WorldMap
var _rng := RandomNumberGenerator.new()
var _target := Vector2.ZERO
var _wait := 0.0
var _facing := 1.0
var _t := 0.0
var _coat := Color.WHITE
var follow: Node2D = null  # a pack mule trots after its owner
var _sprite: AnimatedSprite2D  # voxel art when its sheet is there (else drawn in code)
var _dir := 6  # HeroSprites row
var going := false  # walking now, not standing
var _horse3d: Horse3DSprite
var _breed := "riding_horse"
var horse_look: Dictionary = {}  # a particular horse ({coat_name, breed}): the hero's own


func setup(world: WorldMap, animal_kind: String, pasture: Rect2i, rng_seed: int) -> void:
	_world = world
	kind = animal_kind
	area = pasture
	_rng.seed = rng_seed
	if not kind in ["horse", "mule"]:  # (mounts and pack animals stay solid: no circle of transparency)
		material = WorldMap.see_through
	position = _random_spot()
	_target = position
	_wait = _rng.randf_range(0.0, 6.0)
	_coat = {
		"cow": [Color("f0ece4"), Color("6a4630"), Color("2a2420")][_rng.randi_range(0, 2)],
		"sheep": Color("e8e2d2"),
		"mule": Color("7a6a58"),
		"horse": [Color("6a4026"), Color("3a2a1e"), Color("a07a4a"), Color("d8d0c0")][_rng.randi_range(0, 3)],
		"chicken": [Color("f4efe4"), Color("b8743a")][_rng.randi_range(0, 1)],
	}.get(kind, Color.WHITE)
	name = "Animal_%s_%d" % [kind, rng_seed]
	if not world.draws and not horse_look.is_empty():
		_dir = _rng.randi_range(0, 7)
		return  # (it ambles on; the 3D view shows it)
	if not horse_look.is_empty() and DisplayServer.get_name() != "headless":
		_horse3d = Horse3DSprite.new()  # the hero's own horse, live as when it is ridden
		add_child(_horse3d)
		_dir = _rng.randi_range(0, 7)
		_breed = String(horse_look.get("breed", _breed))
		_horse3d.show_horse(horse_look, _dir, "stand")
		return
	var sheet := _sheet_name()
	if HeroSprites.has_layer(sheet):
		_sprite = AnimatedSprite2D.new()
		_sprite.sprite_frames = HeroSprites.build_cached([sheet] as Array[String], "")
		HeroSprites.fit(_sprite)
		if kind == "horse":
			var coats: Array = (Horses.data()["model"]["dyes"] as Dictionary).keys()
			var breeds: Array = ["pony", "riding_horse", "riding_horse", "destrier"]
			var coat := String(coats[_rng.randi_range(0, coats.size() - 1)])
			_breed = String(breeds[_rng.randi_range(0, breeds.size() - 1)])
			Horses.dress(_sprite, coat, _breed)
		else:
			_sprite.use_parent_material = true
		add_child(_sprite)
		_dir = _rng.randi_range(0, 7)
		_sprite.play("stand_%s" % HeroSprites.DIR_NAMES[_dir])
		_sprite.visible = world.draws  # (else only the 3D view looks at it: ActorCard)


## Ties a horse to the post on the cell beside its own: it stands still, the head over the rail (else its head came through the wall next to it).
func tie(post: Vector2i) -> void:
	var at := _world.map_to_local(area.position)
	var way := _world.map_to_local(post) - at
	position = at - way * TIED_BACK
	_target = position
	_wait = INF
	_dir = HeroSprites.dir_for(way)
	_animate(Vector2.ZERO, false)


## Which voxel animal sheet matches this animal's coat.
func _sheet_name() -> String:
	match kind:
		"cow":
			return "animal_cow_brown" if _coat == Color("6a4630") else "animal_cow"
		"sheep":
			return "animal_sheep_black" if _rng.randf() < 0.15 else "animal_sheep"
		"horse", "mule":
			if kind == "horse":
				return Horses.sheet(area.size == Vector2i.ONE)  # (saddled where it is tied, bare in a field)
			return "animal_horse_grey" if _coat == Color("d8d0c0") else "animal_horse"
		"chicken":
			return "animal_rooster" if _coat == Color("b8743a") else "animal_hen"
	return "animal_" + kind


## Plays walk / graze / stand facing the way it's going.
func _animate(to: Vector2, walking: bool) -> void:
	going = walking
	if _sprite == null and _horse3d == null and _world.draws:
		return
	if walking and to.length() > 0.5:
		_dir = HeroSprites.dir_for(to)
	if _horse3d != null:
		_horse3d.show_horse(horse_look, _dir, "walk" if walking else "stand")
		return
	if _sprite == null:
		return
	var frames := _sprite.sprite_frames
	var a := "walk" if walking else ("graze" if kind != "horse" and _rng.randf() < 0.6 else "stand")
	if not walking and _sprite.animation.begins_with("graze") or not walking and _sprite.animation.begins_with("stand"):
		a = _sprite.animation.get_slice("_", 0)  # keep whatever it settled into
	var anim := "%s_%s" % [a, HeroSprites.DIR_NAMES[_dir]]
	if not frames.has_animation(anim):
		anim = "stand_%s" % HeroSprites.DIR_NAMES[_dir]
	if _sprite.animation != anim:
		_sprite.play(anim)


func _random_spot() -> Vector2:
	var c := Vector2i(_rng.randi_range(area.position.x, area.end.x - 1), _rng.randi_range(area.position.y, area.end.y - 1))
	return _world.map_to_local(c) + Vector2(_rng.randf_range(-10, 10), _rng.randf_range(-5, 5))


func _process(delta: float) -> void:
	_t += delta
	if follow != null:
		_follow_step(delta)
		return
	if _wait > 0.0:
		_wait -= delta  # grazing
		_animate(Vector2.ZERO, false)
		if _sprite == null and int(_t * 2.0) % 2 == 0:
			queue_redraw()
		return
	var to := _target - position
	var step := float(SPEED.get(kind, 10.0)) * Walker.PACE * delta
	if to.length() <= step:
		position = _target
		_wait = _rng.randf_range(3.0, 12.0) if kind != "chicken" else _rng.randf_range(0.5, 3.0)
		_target = _random_spot()
	else:
		position += to.normalized() * step
		if absf(to.x) > 1.0:
			_facing = signf(to.x)
	_animate(to, to.length() > step)
	queue_redraw()


func _draw() -> void:
	if _world != null and not _world.draws:
		return
	if kind == "horse":
		draw_set_transform_matrix(Horses.shadow_place(_dir, _breed, Vector2.ONE * 2.0))
		draw_colored_polygon(_ellipse(Vector2.ZERO, 1.0, 1.0), Color(0, 0, 0, 0.22))
		draw_set_transform(Vector2.ZERO)
		if _sprite != null or _horse3d != null:
			return
	draw_colored_polygon(_ellipse(Vector2(0, 2), 16 if kind != "chicken" else 6, 6 if kind != "chicken" else 3), Color(0, 0, 0, 0.22))
	if _sprite != null:
		return
	draw_set_transform(Vector2.ZERO, 0.0, Vector2(_facing, 1.0))
	var grazing := _wait > 0.0
	var step := sin(_t * 9.0) * (0.0 if grazing else 2.0)
	match kind:
		"cow", "horse", "mule":
			var tall := 1.25 if kind == "horse" else (1.1 if kind == "mule" else 1.0)
			var leg := Color(_coat).darkened(0.35)
			for x in [-9.0, -5.0, 6.0, 10.0]:
				draw_line(Vector2(x, -12 * tall), Vector2(x + (step if int(x) % 2 == 0 else -step), 0), leg, 2.5)
			draw_colored_polygon(_ellipse(Vector2(0, -15 * tall), 14, 7), _coat)
			if kind == "cow" and _coat == Color("f0ece4"):
				draw_circle(Vector2(-4, -16), 3.5, Color("2a2420"))
				draw_circle(Vector2(5, -14), 2.5, Color("2a2420"))
			var head := Vector2(15, -8 * tall) if grazing else Vector2(15, -20 * tall)
			draw_line(Vector2(10, -16 * tall), head, _coat, 5.0)
			draw_colored_polygon(_ellipse(head, 4.5, 3.5), Color(_coat).darkened(0.1))
			if kind == "mule":
				# Long ears, and packs slung either side.
				draw_line(head + Vector2(-1, -2), head + Vector2(-3, -10), Color(_coat).darkened(0.2), 2.0)
				draw_line(head + Vector2(1, -2), head + Vector2(1, -10), Color(_coat).darkened(0.2), 2.0)
				draw_colored_polygon(_ellipse(Vector2(-3, -12 * tall), 7, 6), Color("8a6a3a"))
				draw_colored_polygon(_ellipse(Vector2(-3, -21 * tall), 9, 3), Color("6b5030"))
				draw_line(Vector2(-14, -16 * tall), Vector2(-16, -7 * tall), Color("3a2e22"), 2.0)  # tail
			elif kind == "horse":
				draw_line(Vector2(9, -21 * tall), Vector2(13, -24 * tall), Color("1e1610"), 2.0)  # mane
				draw_line(Vector2(-14, -16 * tall), Vector2(-17, -6 * tall), Color("1e1610"), 2.0)  # tail
			else:
				draw_line(Vector2(head.x - 1, head.y - 3), Vector2(head.x - 3, head.y - 6), Color("d8d0b8"), 1.5)  # horn
		"sheep":
			for x in [-6.0, -3.0, 4.0, 7.0]:
				draw_line(Vector2(x, -7), Vector2(x, 0), Color("2a2420"), 2.0)
			for p in [Vector2(-5, -11), Vector2(0, -13), Vector2(5, -11), Vector2(-2, -9), Vector2(3, -9)]:
				draw_circle(p, 5.0, _coat)
			draw_colored_polygon(_ellipse(Vector2(10, -6 if grazing else -12), 3.0, 2.5), Color("2a2420"))
		"chicken":
			var bob := 2.0 if grazing and int(_t * 3.0) % 2 == 0 else 0.0
			draw_colored_polygon(_ellipse(Vector2(0, -5), 4.5, 3.5), _coat)
			draw_circle(Vector2(4, -8 + bob), 2.2, _coat)
			draw_circle(Vector2(4, -10 + bob), 1.0, Color("c83a2a"))
			draw_line(Vector2(6, -8 + bob), Vector2(7.5, -7.5 + bob), Color("e0a030"), 1.5)
	draw_set_transform(Vector2.ZERO)


func _ellipse(c: Vector2, rx: float, ry: float) -> PackedVector2Array:
	var pts := PackedVector2Array()
	for i in 14:
		var a := TAU * i / 14.0
		pts.append(c + Vector2(cos(a) * rx, sin(a) * ry))
	return pts


## A mule on a lead: keeps a couple of steps behind its owner (and simply catches up after a
## portal, stairs or a teleport).
func _follow_step(delta: float) -> void:
	if not is_instance_valid(follow):
		follow = null
		return
	var behind := follow.position + Vector2(-26.0 * _facing, 6.0)
	var to := behind - position
	if to.length() > 260.0:
		position = behind  # (it was left on the other side of a portal: it catches up)
		to = Vector2.ZERO
	var walking := to.length() > 6.0
	if walking:
		position += to.normalized() * minf(to.length(), maxf(60.0, to.length() * 3.0) * delta)
		if absf(to.x) > 2.0:
			_facing = signf(to.x)
	_wait = 0.0 if walking else 1.0
	_animate(to, walking)
	queue_redraw()
