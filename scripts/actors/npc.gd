class_name Npc
extends Walker
## A townsperson. Shopkeepers keep to their shop floor. Everyone else follows a routine (set by
## Town._assign_routines) through the day: townsfolk run errands to the shops, the market and the
## well, and go home in the evening; some spend their evenings at the tavern; farmers work the
## fields; guards walk a beat. At each stop they stay a while, facing what they came for. Tavern
## patrons (and evening drinkers) sit at the bar, the tables and the booths, and chat.
## Shows their name above their head.

## The part of the day ("Morning", "Midday", "Evening", "Night"), set by Main from the hero's day.
static var phase := "Midday"
## Seats in use: cell -> who sits there (Npc or the hero).
static var seat_taken: Dictionary = {}

const SIT_DROP := 9.0  # how far the sprite sinks when sitting
const NO_CELL := Vector2i(-99999, -99999)

var npc_name := ""
var role := ""
var home: Vector2i
var wander := 4  # tiles from home; -1 = anywhere in town
var town_area: Rect2i
## Indoor workers (shopkeepers) keep to this floor area; empty = anywhere nearby.
var stay_in := Rect2i()
var routine: Dictionary = {}

var _next := {}  # what to do on arriving: {kind, dwell, face}
var _seat := NO_CELL
var _patrol_i := 0
var _chat_left := 0.0


func setup(world: WorldMap, spec: Dictionary, rng_seed: int) -> void:
	obeys_locks = false  # townsfolk have keys: night locks only keep the hero (and monsters) out
	npc_name = String(spec.get("name", ""))
	role = String(spec.get("role", ""))
	home = spec.get("home", Vector2i.ZERO)
	wander = int(spec.get("wander", 4))
	town_area = spec.get("area", world.generator.town.bounds)
	stay_in = spec.get("stay_in", Rect2i())
	routine = spec.get("routine", {})
	move_speed_tiles = 1.7
	rest_time_min = 2.0
	rest_time_max = 7.0
	if stay_in.has_area():
		rest_time_min = 6.0  # behind the counter: they don't pace about
		rest_time_max = 16.0
	var body: Array[String] = []
	for layer in spec.get("body", ["clothes", "male_head1"]):
		body.append(String(layer))
	var frames := HeroSprites.build_cached(body, String(spec.get("weapon", "")), HeroSprites.WALK_ONLY_COLUMNS)
	setup_walker(world, home, frames, rng_seed)
	name = "Npc_%s" % npc_name.validate_node_name()
	_patrol_i = _rng.randi_range(0, 9)
	rest(_rng.randf_range(0.0, rest_time_max))  # don't all start walking at once


func step(delta: float) -> void:
	visible = _world.is_shown(cell)  # villagers out in the wilds hide in the fog (when fog is on)
	if _seat != NO_CELL and state == State.RESTING:
		_chat_left -= delta
		if _chat_left <= 0.0:
			_chat_left = _rng.randf_range(9.0, 22.0)
			if visible:
				var lines: Array = Life.data()["chat"].get("tavern_talk", [])
				if not lines.is_empty():
					Speech.say(self, String(lines[_rng.randi_range(0, lines.size() - 1)]), Color("cfe0ff"), 2.2)
	super.step(delta)


func _on_rest_finished() -> void:
	if _seat != NO_CELL:
		_stand_up()
	if not routine.is_empty() and _follow_routine():
		return
	_stroll()


## The old aimless stroll, for anyone without a routine (and as a fallback).
func _stroll() -> void:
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


## Picks the next thing to do from the routine. Returns false to fall back to a stroll.
func _follow_routine() -> bool:
	var evening := phase == "Evening"
	var night := phase == "Night"
	# A seat at the tavern: patrons always, evening drinkers in the evening (some stay late).
	var seats: Array = routine.get("seats", [])
	if seats.is_empty() and (evening or (night and _rng.randf() < 0.3)):
		seats = routine.get("evening_seats", [])
	if not seats.is_empty() and _rng.randf() < 0.85 and _go_sit(seats):
		return true
	var inside: Vector2i = routine.get("inside", home)
	if (night or (evening and role != "guard")) and routine.has("inside"):
		return _go(inside, "home", _rng.randf_range(40.0, 90.0), inside)
	match role:
		"guard":
			var beat: Array = routine.get("patrol", [])
			if beat.is_empty():
				return false
			_patrol_i = (_patrol_i + 1) % beat.size()
			var post: Vector2i = beat[_patrol_i]
			return _go(post, "post", _rng.randf_range(5.0, 14.0), post + Vector2i(1, 1))
		"farmer":
			var fields: Array = routine.get("fields", [])
			if fields.is_empty():
				return false
			var crop: Vector2i = fields[_rng.randi_range(0, fields.size() - 1)]
			var spot := _beside(crop)
			return spot != NO_CELL and _go(spot, "work", _rng.randf_range(18.0, 40.0), crop)
	# Townsfolk: an errand, or a while at home.
	var errands: Array = routine.get("errands", [])
	if not errands.is_empty() and _rng.randf() < 0.75:
		var to: Vector2i = errands[_rng.randi_range(0, errands.size() - 1)]
		return _go(to, "errand", _rng.randf_range(10.0, 26.0), to + Vector2i(-1, -1))
	return _go(inside, "home", _rng.randf_range(15.0, 35.0), inside)


## A free walkable cell next to `c` (fields: stand beside the crop), or NO_CELL.
func _beside(c: Vector2i) -> Vector2i:
	for d in WorldMap.NEIGHBOURS:
		var n: Vector2i = c + d
		if _world.generator.is_walkable(n):
			return n
	return NO_CELL


## Walks to `to`, then stays `dwell` seconds facing `face`. False if there's no way.
func _go(to: Vector2i, kind: String, dwell: float, face: Vector2i) -> bool:
	_next = {"kind": kind, "dwell": dwell, "face": face}
	if to == cell:
		_arrive()
		return true
	if walk_to(to, 24):
		return true
	_next = {}
	return false


func _go_sit(seats: Array) -> bool:
	var free: Array = seats.filter(func(s: Dictionary) -> bool: return not seat_taken.has(s["cell"]))
	if free.is_empty():
		return false
	var s: Dictionary = free[_rng.randi_range(0, free.size() - 1)]
	seat_taken[s["cell"]] = self
	_next = {"kind": "sit", "dwell": _rng.randf_range(35.0, 90.0), "face": s["face"], "seat": s["cell"]}
	if s["cell"] == cell:
		_arrive()
		return true
	if walk_to(s["cell"], 24):
		return true
	seat_taken.erase(s["cell"])
	_next = {}
	return false


func _on_arrived() -> void:
	if _next.is_empty():
		rest()
		return
	_arrive()


func _arrive() -> void:
	var n := _next
	_next = {}
	if String(n["kind"]) == "sit":
		if cell != n["seat"]:
			seat_taken.erase(n["seat"])
			rest()
			return
		_seat = cell
		_sprite.position.y += SIT_DROP
		_chat_left = _rng.randf_range(2.0, 10.0)
		queue_redraw()
	# Face what they came for, and stay a while.
	var face: Vector2i = n["face"]
	if face != cell:
		_facing = HeroSprites.dir_for(_world.map_to_local(face) - _world.map_to_local(cell))
	rest(float(n["dwell"]))


func _stand_up() -> void:
	if seat_taken.get(_seat) == self:
		seat_taken.erase(_seat)
	_seat = NO_CELL
	_sprite.position.y -= SIT_DROP
	queue_redraw()


func _exit_tree() -> void:
	if _seat != NO_CELL and seat_taken.get(_seat) == self:
		seat_taken.erase(_seat)


func _ready() -> void:
	queue_redraw()


func _draw() -> void:
	if npc_name == "":
		return
	var font := ThemeDB.fallback_font
	var size := 13
	var w := font.get_string_size(npc_name, HORIZONTAL_ALIGNMENT_LEFT, -1, size).x
	var pos := Vector2(-w / 2.0, -HeroSprites.ANCHOR.y + 18.0 + (SIT_DROP if _seat != NO_CELL else 0.0))
	draw_string_outline(font, pos, npc_name, HORIZONTAL_ALIGNMENT_LEFT, -1, size, 3, Color(0, 0, 0, 0.75))
	draw_string(font, pos, npc_name, HORIZONTAL_ALIGNMENT_LEFT, -1, size, Color("cfe0ff"))
	if _seat != NO_CELL:  # a mug in hand
		draw_rect(Rect2(Vector2(9, -30), Vector2(6, 7)), Color("c9a24a"))
		draw_rect(Rect2(Vector2(9, -32), Vector2(6, 2.5)), Color("f4f0e0"))
