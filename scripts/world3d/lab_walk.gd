class_name LabWalk
extends Node3D
## The lab's people: a hero who walks where you tap, guests and a barmaid, and the 25-second show (docs/plans/world_rebuild, S1-16).
## Works for every house that has cell, size, state, open(), door(), inside(), outside(), swing() and floors(): SetNode and KitHouse.

const RUN := 4.0  # cells a second
const STROLL := 1.6
const ROUND := 12  # cells of street and grass round the house that can be walked on
const SHUT_AFTER := 0.4  # seconds outside before the house closes
const SHOW := 25.0  # seconds
const CLIMB := 1.6  # steps of the stair, cells a second
const GUESTS := ["m_farmer", "m_common_2", "f_common_2", "m_fisherman", "m_blacksmith", "f_tailor"]
const SKINS := ["e5c4a1", "d8a87e", "c08a5e", "edd0b0"]
const HAIRS := ["4a3120", "2a1d14", "8a5a30", "b08a50", "6e6a66"]
const FREE := ["carpet", "chandelier"]  # furniture that is no obstacle
const SEATS := ["taproom_chair", "chair", "stool"]


class Mover:
	var body: Actor3D
	var path: Array[Vector2i] = []
	var speed := RUN
	var gait := "run"
	var level := 0
	var sit_at := {}  # {at: Vector2, facing: int}: sits down there at the end
	var wait := 0.0
	var climbing: Array[Vector2] = []  # stair cells still ahead
	var climb_to := 0


var house: Node3D
var clock: SkyClock
var hero: Mover
var maid: Mover
var alone := false  # only the hero is seen (the test of what costs most)
var guests: Array[Mover] = []
var showing := -1.0  # seconds into the show, or -1

var _grids: Array[AStarGrid2D] = []
var _floors: Array = []
var _rng := RandomNumberGenerator.new()
var _out_for := 9.0
var _door := 0.0
var _led := false  # walk_along moves the hero


## New people for a house. `seed_` decides who sits where.
func setup(to: Node3D, by: SkyClock, seed_ := 7) -> void:
	house = to
	clock = by
	_rng.seed = seed_
	_floors = house.floors()
	_grids.clear()
	for i in _floors.size():
		_grids.append(_grid(i))
	hero = _person("hero", false, HeroLook.dress({"weapon": "sword:iron_ore"}, "plate", false), "short")
	place_hero(house.outside() + (house.outside() - house.door()) * 3)
	var free := _seats()
	var looks: Dictionary = PeopleLook.data()["sheets"]
	for i in GUESTS.size():
		if free.is_empty():
			break
		var w := _townsman(GUESTS[i], looks)
		var pick := _rng.randi_range(0, free.size() - 1)
		_sit(w, free.pop_at(pick))
		guests.append(w)
	maid = _townsman("f_common", looks)
	maid.speed = STROLL
	maid.gait = "walk"
	maid.body.cell_pos = Vector2(house.inside())


func place_hero(c: Vector2i) -> void:
	hero.path.clear()
	hero.climbing.clear()
	hero.sit_at = {}
	hero.level = 0
	hero.body.height = 0.0
	hero.body.cell_pos = Vector2(c)
	hero.body.play("stance")


## The hero goes to a cell; false if there is no way.
func go(c: Vector2i, level := 0) -> bool:
	if hero.level != level or not hero.climbing.is_empty():
		return false
	var stair := _stair(level)
	if not stair.is_empty() and c in stair.cells:
		if not _send(hero, stair.foot):
			return false
		hero.climbing.assign(stair.way)
		hero.climb_to = stair.to
		return true
	hero.climbing.clear()
	return _send(hero, c)


## Where a tap on the 2D view lands, on the floor the hero is on.
func tap(px: Vector2) -> void:
	var up := hero.body.height
	var p := Iso3D.from_px(px + Vector2(0.0, up * Iso3D.PX_UP), Vector2.ZERO)
	var c := Vector2i(floori(p.x), floori(p.z)) + Iso3D.origin
	hero.sit_at = {}
	for s: Dictionary in _seats(true):
		if Vector2i((s.at as Vector2).round()) == c and hero.level == 0:
			var beside := _beside(c)
			if beside != c and _send(hero, beside):
				hero.sit_at = s
			return
	go(c, hero.level)


func start_show() -> void:
	showing = 0.0
	place_hero(house.outside() + (house.outside() - house.door()) * 9)


## The hour the show wants, or -1.
func show_hour() -> float:
	if showing < 0.0:
		return -1.0
	if showing < 12.0:
		return lerpf(19.6, 21.6, showing / 12.0)
	return 21.6 + 10.2 * smoothstep(14.0, SHOW - 1.0, showing)  # the night passes, morning comes through the windows


func step(delta: float) -> void:
	if showing >= 0.0:
		var before := showing
		showing += delta
		if before < 2.0 and showing >= 2.0:
			var by_fire := _fireside()
			if not by_fire.is_empty() and _send(hero, _beside(Vector2i((by_fire.at as Vector2).round()))):
				hero.sit_at = by_fire
			else:
				_send(hero, house.inside())
		if showing >= SHOW:
			showing = -1.0
	_walk(hero, delta)
	_serve(delta)
	_walk(maid, delta)
	_doors(delta)
	for w: Mover in [hero, maid] + guests:
		var c := w.body.cell_pos
		var inside := Rect2(Vector2(house.cell), Vector2(house.size)).has_point(c + Vector2(0.5, 0.5))
		w.body.house = house if inside else null
		if w.level == 0 and w.climbing.is_empty():
			w.body.height = 0.0 if inside else -0.1  # (the ground of GroundPatch)
		if w != hero:
			w.body.visible = house.state == "in" and not alone
		w.body.step(delta)


func _doors(delta: float) -> void:
	var c := Vector2i(hero.body.cell_pos.round())
	var within: bool = Rect2i(house.cell, house.size).has_point(c)
	if within:
		_out_for = 0.0
		house.open("up_in" if hero.level > 0 else "in")
	else:
		_out_for += delta
		if _out_for > SHUT_AFTER:
			house.open("closed")
	var near: bool = hero.level == 0 and hero.body.cell_pos.distance_to(Vector2(house.door())) < 1.6
	_door = move_toward(_door, 1.0 if near else 0.0, delta / 0.35)
	house.swing(smoothstep(0.0, 1.0, _door))


func _serve(delta: float) -> void:
	if not maid.path.is_empty():
		return
	maid.wait -= delta
	if maid.wait > 0.0:
		return
	maid.wait = _rng.randf_range(1.5, 3.5)
	var spots: Array[Vector2i] = []
	for f: Dictionary in _floors[0].furniture:
		if String(f.tag) in ["bar_counter", "round_table", "booth", "table"]:
			var b := _beside(_mid_cell(f))
			if b != _mid_cell(f):
				spots.append(b)
	if not spots.is_empty():
		_send(maid, spots[_rng.randi_range(0, spots.size() - 1)])


func _walk(w: Mover, delta: float) -> void:
	var left := delta * (w.speed if w.climbing.is_empty() or not w.path.is_empty() else CLIMB)
	var moved := false
	while left > 0.0:
		var goal: Vector2
		var high := w.body.height
		var stair := w.path.is_empty() and not w.climbing.is_empty()
		if stair:
			goal = w.climbing[0]
		elif not w.path.is_empty():
			goal = Vector2(w.path[0])
		else:
			break
		moved = true
		var way := goal - w.body.cell_pos
		var far := way.length()
		if far > 0.001:
			w.body.facing = facing_of(way)
		if stair:
			var storey := _storey() * maxi(w.climb_to, w.level)
			var from := storey if w.climb_to < w.level else 0.0
			var to := 0.0 if w.climb_to < w.level else storey
			var all := float(_stair(w.level).way.size())
			var done := (all - w.climbing.size() + 1.0 - clampf(far, 0.0, 1.0)) / all
			high = lerpf(from, to, clampf(done, 0.0, 1.0))
		if far <= left:
			w.body.cell_pos = goal
			left -= far
			if stair:
				w.climbing.pop_front()
				if w.climbing.is_empty():
					w.level = w.climb_to
					high = _storey() * w.level
			else:
				w.path.pop_front()
		else:
			w.body.cell_pos += way / far * left
			left = 0.0
		w.body.height = high
	if not moved and w.path.size() + w.climbing.size() > 0:
		return  # (no time has passed)
	if moved:
		w.body.play(w.gait if w.path.size() + w.climbing.size() > 0 or left <= 0.0 else "stance")
	elif not w.sit_at.is_empty():
		_sit(w, w.sit_at)
		w.sit_at = {}
	elif w.body.body._current_kind in ["run", "walk"] and not (_led and w == hero):
		w.body.play("stance")


func _sit(w: Mover, s: Dictionary) -> void:
	w.body.cell_pos = s.at
	w.body.facing = s.facing
	w.body.play("sit")


func _send(w: Mover, c: Vector2i) -> bool:
	var g := _grids[w.level]
	var from := Vector2i(w.body.cell_pos.round())
	if not g.region.has_point(c) or g.is_point_solid(c):
		return false
	var was := g.is_point_solid(from)
	g.set_point_solid(from, false)  # (somebody who gets up from a chair)
	w.path.assign(g.get_id_path(from, c))
	g.set_point_solid(from, was)
	if w.path.size() > 1:
		w.path.pop_front()
	return not w.path.is_empty()


## Puts the hero at a share of a way, running (for measuring).
func walk_along(way: Array[Vector2i], share: float) -> void:
	var at := clampf(share, 0.0, 1.0) * (way.size() - 1)
	var i := mini(int(at), way.size() - 2)
	var to := Vector2(way[i]).lerp(Vector2(way[i + 1]), at - i)
	var moved := to - hero.body.cell_pos
	if moved.length() > 0.01:
		hero.body.facing = facing_of(moved)
	_led = true
	hero.path.clear()
	hero.body.cell_pos = to
	hero.body.play("run")


## A free cell beside the first piece of furniture of that name.
func beside_tag(tag: String) -> Vector2i:
	for f: Dictionary in _floors[0].furniture:
		if f.tag == tag:
			var mid := _mid_cell(f)
			for away in range(1, 4):
				var q: Vector2i = mid + (f.way as Vector2i) * away
				if not _grids[0].is_point_solid(q):
					return q
			return _beside(mid)
	return house.inside()


func way_to(from: Vector2i, to: Vector2i) -> Array[Vector2i]:
	return _grids[0].get_id_path(from, to)


## HeroSprites row of a direction in cells.
static func facing_of(way: Vector2) -> int:
	return posmod(5 + roundi(way.angle() / (PI / 4.0)), 8)


func _person(kind: String, female: bool, worn: Dictionary, hair: String, tool := "") -> Mover:
	var w := Mover.new()
	w.body = Actor3D.new(kind)
	add_child(w.body)
	w.body.clock = clock
	var plain := kind == "hero"
	w.body.dress(female, worn, hair, SKINS[0 if plain else _rng.randi_range(0, 3)], HAIRS[0 if plain else _rng.randi_range(0, 4)], tool)
	w.body.play("stance")
	return w


func _townsman(id: String, looks: Dictionary) -> Mover:
	var d: Dictionary = looks[id]
	var female := id.begins_with("f_")
	return _person("townsfolk", female, HeroLook.dress({}, String(d.outfit), female), String(d.get("hair", "")))


func _storey() -> float:
	return house.storey()


func _mid_cell(f: Dictionary) -> Vector2i:
	return f.cell + (f.size as Vector2i) / 2


## A free cell next to `c`, the nearest to the door; `c` itself if there is none.
func _beside(c: Vector2i) -> Vector2i:
	var best := c
	var near := INF
	for y in range(-2, 3):
		for x in range(-2, 3):
			var q := c + Vector2i(x, y)
			if q == c or not Rect2i(house.cell, house.size).has_point(q) or _grids[0].is_point_solid(q):
				continue
			if _grids[0].get_id_path(house.inside(), q).is_empty():
				continue
			var d := Vector2(x, y).length() * 10.0 + Vector2(q - house.inside()).length() * 0.1
			if d < near:
				near = d
				best = q
	return best


## Chairs on the ground floor that nobody sits on: [{at, facing}].
func _seats(all := false) -> Array:
	var out: Array = []
	for f: Dictionary in _floors[0].furniture:
		if String(f.tag) in SEATS and (all or String(f.tag) != "stool"):
			var way := Vector2(f.way)
			var pull := 0.24 if f.tag == "chair" else 0.05
			out.append({"at": f.at if f.has("at") else Vector2(f.cell as Vector2i) + way * pull, "facing": facing_of(way)})
	return out


## The chair nearest to the hearth.
func _fireside() -> Dictionary:
	var fire := Vector2.INF
	for f: Dictionary in _floors[0].furniture:
		if String(f.tag) in ["cooking_pot", "hearth", "fireplace"]:
			fire = Vector2(_mid_cell(f))
	var best := {}
	for s: Dictionary in _seats():
		var taken := false
		for g in guests:
			taken = taken or g.body.cell_pos.distance_to(s.at) < 0.3
		if not taken and (best.is_empty() or fire.distance_to(s.at) < fire.distance_to(best.at)):
			best = s
	return best


## The stair one can take from a floor: {cells, foot, way, to}.
func _stair(level: int) -> Dictionary:
	for i in _floors.size():
		for s: Dictionary in _floors[i].stairs:
			if i == level:
				return {"cells": s.cells, "foot": s.foot, "to": i + 1, "way": s.cells.map(func(c: Vector2i) -> Vector2: return Vector2(c)) + [Vector2(s.landing)]}
			if i + 1 == level:
				var back: Array = s.cells.map(func(c: Vector2i) -> Vector2: return Vector2(c))
				back.reverse()
				return {"cells": s.cells, "foot": s.landing, "to": i, "way": back + [Vector2(s.foot)]}
	return {}


func _grid(level: int) -> AStarGrid2D:
	var g := AStarGrid2D.new()
	g.region = Rect2i(house.cell - Vector2i.ONE * ROUND, house.size + Vector2i.ONE * ROUND * 2)
	g.diagonal_mode = AStarGrid2D.DIAGONAL_MODE_ONLY_IF_NO_OBSTACLES
	g.update()
	if level > 0:
		g.fill_solid_region(g.region, true)
		g.fill_solid_region(Rect2i(house.cell, house.size), false)
	for c: Vector2i in _floors[level].solid:
		g.set_point_solid(c, true)
	for f: Dictionary in _floors[level].furniture:
		if not String(f.tag) in FREE:
			g.fill_solid_region(Rect2i(f.cell, f.size), true)
	for s: Dictionary in _floors[level].stairs:
		for c: Vector2i in s.cells:
			g.set_point_solid(c, true)
	if level > 0:
		for s: Dictionary in _floors[level - 1].stairs:
			for c: Vector2i in s.cells:
				g.set_point_solid(c, true)
	g.set_point_solid(house.door(), level > 0)
	return g
