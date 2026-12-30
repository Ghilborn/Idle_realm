class_name Walker
extends Node2D
## Shared movement for anything that walks the isometric grid (the hero, NPCs, later
## monsters): follows a path cell by cell at a steady speed, faces the direction of
## travel, and plays the matching 8-direction animation.
##
## Subclasses decide where to go by overriding `_on_rest_finished()` (called when a rest
## ends) and `_on_arrived()` (called when a path ends; default: rest a moment).

signal cell_changed(cell: Vector2i)

enum State { RESTING, WALKING, WORKING }

var cell: Vector2i
var state: State = State.RESTING
var move_speed_tiles := 3.0  # cells per second (diagonal grid steps count as 1.41 cells)
## Overall pace of walking and animation (1 = the original speed). Play-testing found
## everything a bit hurried, so people and monsters move and animate 30% slower.
const PACE := 0.7
var rest_time_min := 0.5
var rest_time_max := 1.5

var _world: WorldMap
var _path: Array[Vector2i] = []
var _step_t := 0.0  # progress 0..1 from `cell` toward `_path[0]`
var _rest_left := 0.0
var _work_left := 0.0
var _work_anim := "stance"
var _work_total := 1.0
var _rng := RandomNumberGenerator.new()
var _sprite: AnimatedSprite2D
var _facing := 6  # sheet row; 6 = facing south (toward the camera)
## Everything drawn for this walker (sprite, shadow, held things, mount) hangs off `visual`, which
## is lifted by the height of the ground underfoot (roadmap 14.2). The walker's own position
## stays on the level-0 grid, so Y-sorting goes by where it stands, not how high.
var visual: Node2D
var _lift := 0.0  # pixels the body is raised
## Wading (marsh, biome scale 2): knee-deep in water, so slower, sunk and ringed by ripples.
const WADE_SINK := 8.0  # pixels the body sinks
const WADE_KNEE := 24.0  # pixels above the feet where the water line cuts the legs (128-px frames)
var _wading := false
var _wade_node: Node2D
var _wade_ripple: Sprite2D


## `visual`: while wading it clips its children (the sprite, shadow, held things) at the knee: its own
## drawing is the mask (everything above the knee line), so the lower legs are hidden under the water.
class WalkerVisual extends Node2D:
	func _draw() -> void:
		if clip_children != CanvasItem.CLIP_CHILDREN_DISABLED:
			draw_rect(Rect2(-400.0, -700.0, 800.0, 700.0 - Walker.WADE_KNEE), Color.WHITE)
## False for townsfolk: night locks (Interiors) don't stop them. The hero and monsters obey them.
var obeys_locks := true


func setup_walker(world: WorldMap, start_cell: Vector2i, frames: SpriteFrames, rng_seed: int) -> void:
	_world = world
	_rng.seed = rng_seed
	add_to_group("walkers")  # (doors open for them)
	visual = WalkerVisual.new()
	visual.name = "Visual"
	visual.visible = world.draws  # (else the 3D view shows them; speech and numbers over their heads stay)
	add_child(visual)
	_sprite = AnimatedSprite2D.new()
	_sprite.sprite_frames = frames
	# Put the feet on the node's position (the centre of the cell) for correct Y-sorting.
	HeroSprites.fit(_sprite)
	visual.add_child(_sprite)
	# A soft oval shadow under the feet (the sprite sheets carry none).
	var shadow := Sprite2D.new()
	shadow.texture = shadow_texture()
	shadow.name = "Shadow"
	visual.add_child(shadow)
	visual.move_child(shadow, 0)  # under the sprite
	cell = start_cell
	position = _world.map_to_local(cell)
	_update_lift()


func _process(delta: float) -> void:
	step(delta)
	if cell != _band_cell:
		_band_cell = cell
		z_index = 1 if Building.in_front_band(cell) else 0  # just in front of a building's walls: drawn over them


var _band_cell := Vector2i(-99999, -99999)


## Advances by `delta` seconds. Called every frame, and directly by tests.
func step(delta: float) -> void:
	match state:
		State.RESTING:
			_rest_left -= delta
			if _rest_left <= 0.0:
				_on_rest_finished()
		State.WALKING:
			_walk(delta)
		State.WORKING:
			_work_left -= delta
			if _work_left <= 0.0:
				state = State.RESTING
				_rest_left = 0.0
				_on_work_finished()
	_animate()
	_update_lift()


## How far up the ground is drawn where this walker stands, in pixels (0 on level ground).
func lift() -> float:
	return _lift


## Raises `visual` to the height of the ground underfoot: the level of the cell, blended
## toward the next cell's while stepping (ramps and stairs sit half way between their levels).
func _update_lift() -> void:
	if visual == null or _world == null:
		return
	var gen := _world.generator
	var h := 0.0
	var smooth_dune := gen.desert_dunes != null and gen.desert_dunes.is_smooth()
	if gen.height_provider != null or gen.interiors.has_lifts() or smooth_dune:
		if smooth_dune and state == State.WALKING and not _path.is_empty() and _step_t > 0.0 \
				and gen.relief_at(cell) == 0 and gen.relief_at(_path[0]) == 0 \
				and not gen.interiors.has_lifts() \
				and not Dungeons.is_dungeon(cell) and not Upstairs.is_upstairs(cell):
			var p := Vector2(cell).lerp(Vector2(_path[0]), _step_t)
			h = gen.desert_dunes.dune_height(p) + (gen.hills.height(p) if gen.hills != null else 0.0)
		else:
			h = gen.surface_level(cell)
			if state == State.WALKING and not _path.is_empty() and _step_t > 0.0:
				h = lerpf(h, gen.surface_level(_path[0]), _step_t)
		h *= Heights.level_px()
	h += _deck_px()
	var wade := _is_wading()
	if h != _lift or wade != _wading:
		_lift = h
		_set_wading(wade)
		visual.position.y = -h - over + (WADE_SINK if wade else 0.0)
		queue_redraw()
	_animate_wade()


## With the 3D view: pixels that the floor stands higher under this walker than the one the camera goes by, which is the hero's (the floor
## of a house, a kerb, ground that dips at a path or a shore: ActorLayer sets it). What hangs over the head goes up with the 3D body; the game itself never asks for this.
var over := 0.0:
	set(px):
		if absf(px - over) < 0.2 or visual == null:
			return
		visual.position.y += over - px
		over = px
		queue_redraw()


## How far over its own place what belongs to its head is drawn (name, bars, words).
func head_lift() -> float:
	return _lift + over


## The one who stands at `at` (or whose head `at` was reckoned from, up to 60 pixels above): how much higher its picture is drawn. Else
## what the ground there is raised.
static func lift_at(world: Node, at: Vector2) -> float:
	if world is Walker:
		return (world as Walker).head_lift()
	if not world is WorldMap:
		return 0.0
	for n in world.get_tree().get_nodes_in_group("walkers") if world.is_inside_tree() else world.get_children():
		var w := n as Walker
		if w != null and w._world == world and absf(w.position.x - at.x) < 0.6 and w.position.y >= at.y - 0.6 and w.position.y - at.y <= 60.0:
			return w.head_lift()
	var map := world as WorldMap
	return map.generator.surface_level(map.local_to_map(at)) * Heights.level_px()


var boat_lift := 0.0  # px the visual is raised while aboard a boat (0 = not)
var _deck_cell := Vector2i(1 << 30, 0)
var _deck_on := false


## How far up a pier's deck lifts the walker here (DockView.DECK_PX on a pier cell, blended while stepping on or off).
func _deck_px() -> float:
	if boat_lift > 0.0:
		return boat_lift  # (standing in a boat: Sailing sets it, bobbing)
	var on := _on_deck(cell)
	if state == State.WALKING and not _path.is_empty() and _step_t > 0.0:
		var nxt := _on_deck(_path[0])
		if nxt != on:
			return DockView.DECK_PX * lerpf(1.0 if on else 0.0, 1.0 if nxt else 0.0, _step_t)
	return DockView.DECK_PX if on else 0.0


func _on_deck(c: Vector2i) -> bool:
	if c == _deck_cell:
		return _deck_on
	var on := _world.tile_cached(c) == WorldGenerator.Tile.FLOOR and _world.generator.is_deck(c)
	if c == cell:
		_deck_cell = c
		_deck_on = on
	return on


## True while standing in marsh (or past the middle of a step into it).
func _is_wading() -> bool:
	var gen := _world.generator
	var t := gen.tile_at(cell)
	if state == State.WALKING and not _path.is_empty() and _step_t > 0.5:
		t = gen.tile_at(_path[0])
	return t == WorldGenerator.Tile.MARSH


func is_wading() -> bool:
	return _wading


## The slow-down of the ground underfoot: marsh costs `marsh_cost` (world_gen.json), so speed / cost.
func _wade_scale() -> float:
	return 1.0 / _world.generator.marsh_cost() if _wading else 1.0


func _set_wading(on: bool) -> void:
	_wading = on
	visual.clip_children = CanvasItem.CLIP_CHILDREN_ONLY if on and _world.draws else CanvasItem.CLIP_CHILDREN_DISABLED  # (a clip pass only while wading)
	visual.queue_redraw()
	if on and _wade_node == null:
		_wade_node = Node2D.new()
		_wade_node.name = "Wade"
		add_child(_wade_node)  # (after `visual`: drawn over the legs)
		var band := Sprite2D.new()  # the murky water line where the legs go in
		band.texture = wade_texture(false)
		_wade_node.add_child(band)
		_wade_ripple = Sprite2D.new()  # a small soft ring that spreads
		_wade_ripple.texture = wade_texture(true)
		_wade_node.add_child(_wade_ripple)
	if _wade_node != null:
		_wade_node.visible = on and _world.draws


## Ripples: the ring spreads and fades, faint at rest, stronger while walking. Water line follows the body.
func _animate_wade() -> void:
	if _wade_node == null or not _wading:
		return
	_wade_node.position = Vector2(0, visual.position.y - WADE_KNEE)
	var phase := fmod(Time.get_ticks_msec() / (700.0 if state == State.WALKING else 1800.0), 1.0)
	_wade_ripple.scale = Vector2.ONE * (0.8 + 0.7 * phase)
	_wade_ripple.modulate.a = (0.55 if state == State.WALKING else 0.22) * (1.0 - phase)


static var _wade_tex: Array[Texture2D] = [null, null]

## The water line (a murky 44x14 band, soft at its rim) or the ripple ring (40x14, soft, low alpha).
static func wade_texture(ring: bool) -> Texture2D:
	var k := 1 if ring else 0
	if _wade_tex[k] == null:
		var w := 44
		var h := 16
		var img := Image.create(w, h, false, Image.FORMAT_RGBA8)
		for y in h:
			for x in w:
				var dx := (x + 0.5 - w / 2.0) / (w / 2.0)
				var dy := (y + 0.5 - h / 2.0) / (h / 2.0)
				var d := sqrt(dx * dx + dy * dy)
				if d > 1.0:
					continue
				if ring:
					var a := smoothstep(0.55, 0.85, d) * (1.0 - smoothstep(0.88, 1.0, d))
					img.set_pixel(x, y, Color(0.75, 0.9, 0.86, 0.9 * a))
				else:
					var a := 0.8 * (1.0 - smoothstep(0.7, 1.0, d))  # (a murky filled lens, clear at the rim)
					var col := Color(0.18, 0.3, 0.29, a)
					if d > 0.78:
						col = col.lerp(Color(0.55, 0.7, 0.66, a), smoothstep(0.78, 0.95, d))
					img.set_pixel(x, y, col)
		_wade_tex[k] = ImageTexture.create_from_image(img)
	return _wade_tex[k]


## Starts walking along `path` (cells to visit, not including the current one).
## A new path given part-way across a tile carries on smoothly from where the walker is (it
## used to snap back to the tile it was leaving, so a chaser re-pathing every half second
## never got anywhere and just slid back and forth on one tile).
## The cell being stepped into next (its own cell when standing).
func next_cell() -> Vector2i:
	return _path[0] if not _path.is_empty() else cell


## Where this walker is headed (its cell when standing).
func goal() -> Vector2i:
	return _path[_path.size() - 1] if not _path.is_empty() else cell


func follow(path: Array[Vector2i]) -> void:
	if path.is_empty():
		return
	var mid_step := state == State.WALKING and not _path.is_empty() and _step_t > 0.0
	if mid_step:
		var going: Vector2i = _path[0]
		if path[0] == going:
			pass  # same next tile: keep going
		elif maxi(absi(path[0].x - going.x), absi(path[0].y - going.y)) == 1 and _world.generator.is_walkable(going) \
				and _allows(going, path[0]):
			path.push_front(going)  # finish this step, then on from there
		else:
			# Turn round: walk back to the tile we left, from where we are now.
			var back := cell
			cell = going
			_step_t = 1.0 - _step_t
			if path[0] != back:
				path.push_front(back)
	else:
		_step_t = 0.0
	_path = path
	state = State.WALKING


## Stops and stands still for a random time between rest_time_min and rest_time_max.
## Stands in place doing something for `seconds`, playing `anim` ("swing", "cast",
## "stance"...) toward `face_cell`. Calls _on_work_finished() when done.
func work(seconds: float, anim: String, face_cell: Vector2i) -> void:
	state = State.WORKING
	_work_left = seconds
	_work_total = maxf(seconds, 0.01)
	_work_anim = anim
	if face_cell != cell:
		_facing = HeroSprites.dir_for(_world.map_to_local(face_cell) - _world.map_to_local(cell))


func _on_work_finished() -> void:
	rest()


func rest(seconds: float = -1.0) -> void:
	state = State.RESTING
	_rest_left = seconds if seconds >= 0.0 else _rng.randf_range(rest_time_min, rest_time_max)


## Tries to path to `target`; returns true if a path was found and walking started.
func walk_to(target: Vector2i, margin: int = 10) -> bool:
	var ins := _world.generator.interiors
	ins.ignore_locks = not obeys_locks
	var path := GridPathfinder.find_path(_world.generator, cell, target, margin)
	ins.ignore_locks = false
	if path.is_empty():
		return false
	follow(path)
	return true


## relief_allows for this walker: townsfolk (obeys_locks false) pass night locks.
func _allows(a: Vector2i, b: Vector2i) -> bool:
	if obeys_locks:
		return _world.generator.relief_allows(a, b)
	var ins := _world.generator.interiors
	ins.ignore_locks = true
	var ok := _world.generator.relief_allows(a, b)
	ins.ignore_locks = false
	return ok


## Current facing as a direction name ("w", "nw", ... "sw").
func facing_name() -> String:
	return HeroSprites.DIR_NAMES[_facing]


## The animation for walking ("run"; a rider sits still: "stance").
func _walk_anim() -> String:
	return "run"


## A multiplier on walking speed right now (subclasses slow down for their own reasons).
func _speed_scale() -> float:
	return 1.0


## Cells a second when walking now.
func ground_speed() -> float:
	return move_speed_tiles * PACE * _speed_scale() * _wade_scale()


func _on_rest_finished() -> void:
	rest()


func _on_arrived() -> void:
	rest()


## The next step of the path was closed after the path was made (a room wall laid out, a door locked).
func _on_path_blocked() -> void:
	rest(0.25)


func _walk(delta: float) -> void:
	_update_lift()  # (the ground underfoot: marsh slows the walk and sinks the body)
	var budget := ground_speed() * delta  # in cells
	var gen_hills: RollingHills = _world.generator.hills if _world.generator.height_provider == null or _world.generator.relief_at(cell) == 0 else null
	var slowed := false
	while budget > 0.0 and not _path.is_empty():
		var next: Vector2i = _path[0]
		if gen_hills != null and not slowed:
			budget *= gen_hills.pace(cell, next)
			slowed = true
		if _step_t <= 0.0 and not _allows(cell, next):
			# A cliff in the way (the path was made before the ground changed, or by hand):
			# stop here and think again.
			_path.clear()
			_on_path_blocked()
			return
		var step_len := 1.41421 if (next.x != cell.x and next.y != cell.y) else 1.0
		var from_pos := _world.map_to_local(cell)
		var to_pos := _world.map_to_local(next)
		_facing = HeroSprites.dir_for(to_pos - from_pos)
		var left := (1.0 - _step_t) * step_len
		if budget >= left:
			budget -= left
			_step_t = 0.0
			cell = _path.pop_front()
			position = to_pos
			cell_changed.emit(cell)
		else:
			_step_t += budget / step_len
			budget = 0.0
			position = from_pos.lerp(to_pos, _step_t)
	if _path.is_empty():
		_on_arrived()


func _animate() -> void:
	if _sprite == null:
		return
	var kind := "stance"
	if state == State.WALKING:
		kind = _walk_anim()
	elif state == State.WORKING and _sprite.sprite_frames.has_animation("%s_s" % _work_anim):
		kind = _work_anim
	var anim := "%s_%s" % [kind, HeroSprites.DIR_NAMES[_facing]]
	if state == State.WORKING and _sprite.animation == anim and not _sprite.is_playing():
		_sprite.play(anim)  # one-shot animations (swing) repeat while working
		return
	if _sprite.animation != anim:
		# Keep the run cycle in step when only the direction changes.
		var frame := _sprite.frame if _sprite.animation.begins_with(anim.get_slice("_", 0)) else 0
		_sprite.play(anim)
		_sprite.frame = frame


static var _shadow_tex: Texture2D

## A soft dark oval (36x16), shared by every walker.
static func shadow_texture() -> Texture2D:
	if _shadow_tex == null:
		var w := 36
		var h := 16
		var img := Image.create(w, h, false, Image.FORMAT_RGBA8)
		for y in h:
			for x in w:
				var dx := (x + 0.5 - w / 2.0) / (w / 2.0)
				var dy := (y + 0.5 - h / 2.0) / (h / 2.0)
				var d := sqrt(dx * dx + dy * dy)
				img.set_pixel(x, y, Color(0.02, 0.03, 0.02, 0.42 * (1.0 - smoothstep(0.35, 1.0, d))))
		_shadow_tex = ImageTexture.create_from_image(img)
	return _shadow_tex


## Where the current walk ends (the current cell when standing still).
func path_end() -> Vector2i:
	return _path[_path.size() - 1] if not _path.is_empty() else cell
