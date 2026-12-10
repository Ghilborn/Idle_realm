class_name FishingShow
extends Node2D
## The fishing performance around the hero: idle behaviours while waiting for a bite (ale most
## often, see data/fishing_chat.json), the fight strain/sweat, and the rod-tip sockets (data/fishing_show.json).
## Standalone: hero.gd feeds it the phase each frame and plays what it announces.
##   show.step(delta, hero.fish_phase)           # waiting -> may start a behaviour
##   signal behaviour_started(b: Dictionary)     # b: id, text, anim, effect, seconds, toast, sips
##   signal behaviour_ended(id: String, interrupted: bool)
##   signal request_move_spot()                  # walk to a nearby water cell
##   show.strain                                 # 0..1 during "fighting": wobble the visual by wobble(t)
##   FishingShow.rod_tip(facing_index, "stance"|"cast")   # tip socket for FishingLine
## Add as a child of the hero's visual (feet at the origin); text goes through Speech.say if given a speaker.

signal behaviour_started(b: Dictionary)
signal behaviour_ended(id: String, interrupted: bool)
signal request_move_spot()

static var _show_cache: Dictionary = {}
static var _chat_cache: Dictionary = {}

var auto_step := true
var speaker: Node2D  # the hero, for Speech.say (optional)
var rng := RandomNumberGenerator.new()
var ctx: Dictionary = {}  # caught, weather, ...
var current: Dictionary = {}  # the behaviour playing now ({} = none)
var strain := 0.0  # 0..1, set by step() while fighting
var phase := "idle"
var _next_in := -1.0
var _left := 0.0
var _t := 0.0
var _last_id := ""


static func show_data() -> Dictionary:
	if _show_cache.is_empty():
		_show_cache = _load("res://data/fishing_show.json")
	return _show_cache


static func chat_data() -> Dictionary:
	if _chat_cache.is_empty():
		_chat_cache = _load("res://data/fishing_chat.json")
	return _chat_cache


static func _load(path: String) -> Dictionary:
	var f := FileAccess.open(path, FileAccess.READ)
	if f == null:
		return {}
	var d: Variant = JSON.parse_string(f.get_as_text())
	return d if d is Dictionary else {}


static var _tips_cache: Dictionary = {}
const TIP_SOURCE := {"stance": "stance", "run": "run", "cast": "throw", "swing": "fish", "block": "block", "die": "die",
	"fish_wait": "fish_wait", "fish_nibble": "fish_nibble", "fish_fight": "fish_fight", "fish_hoist": "fish_hoist", "fish_carry": "fish_carry"}


## The rod tip as drawn right now: read from the hero's sprite (its animation, direction and frame)
## in the visual's space, so the line starts at the rod's end in every pose. (Vector2.INF = unknown.)
static func rod_tip_of(sprite: AnimatedSprite2D) -> Vector2:
	if sprite == null or not is_instance_valid(sprite):
		return Vector2.INF
	if _tips_cache.is_empty():
		_tips_cache = _load("res://data/fishing_rod_tips.json")
	var name := String(sprite.animation)
	var cut := name.rfind("_")
	if cut < 0:
		return Vector2.INF
	var dir := HeroSprites.DIR_NAMES.find(name.substr(cut + 1))
	var female_rod := sprite.sprite_frames != null and String(sprite.sprite_frames.get_meta("rod", "")) == "fishing_rod_f"
	var set_name := "tips_f" if female_rod and _tips_cache.has("tips_f") else "tips"
	var rows: Array = (_tips_cache.get(set_name, {}) as Dictionary).get(TIP_SOURCE.get(name.substr(0, cut), "stance"), [])
	if dir < 0 or dir >= rows.size():
		return Vector2.INF
	var frames: Array = rows[dir]
	if frames.is_empty():
		return Vector2.INF
	var p: Array = frames[mini(sprite.frame, frames.size() - 1)]
	return sprite.transform * Vector2(float(p[0]), float(p[1]))


## The rod's tip relative to the hero's feet: facing 0..7 in sheet order (W,NW,N,NE,E,SE,S,SW);
## anim "stance" (held) or "cast" (flick / hoist).
static func rod_tip(facing: int, anim: String = "stance") -> Vector2:
	var tips: Dictionary = show_data().get("tip", {})
	var list: Array = tips.get("cast" if anim == "cast" else "stance", [])
	if list.is_empty():
		return Vector2(0, -66)
	var p: Array = list[posmod(facing, list.size())]
	return Vector2(float(p[0]), float(p[1]))


## Pick the next behaviour: weighted by `weight`, never the same twice (ctx["last"]), skipping
## those whose `needs` isn't met. Returns a copy with `text` chosen and `seconds` rolled.
static func next_behaviour(r: RandomNumberGenerator, context: Dictionary = {}) -> Dictionary:
	var all: Array = chat_data().get("behaviours", [])
	var last := String(context.get("last", ""))
	var pool: Array = []
	var total := 0.0
	for b: Dictionary in all:
		if String(b["id"]) == last or not _allowed(b, context):
			continue
		pool.append(b)
		total += float(b["weight"])
	if pool.is_empty():
		return {}
	var roll := r.randf() * total
	var pick: Dictionary = pool[pool.size() - 1]
	for b: Dictionary in pool:
		roll -= float(b["weight"])
		if roll <= 0.0:
			pick = b
			break
	var out: Dictionary = pick.duplicate(true)
	var lines: Array = pick.get("lines", [""])
	var text := String(lines[r.randi() % lines.size()]) if not lines.is_empty() else ""
	out["text"] = text.replace("{caught}", str(int(context.get("caught", 0))))
	var sec: Array = pick.get("seconds", [3, 4])
	out["seconds"] = r.randf_range(float(sec[0]), float(sec[1]))
	if String(pick["effect"]) == "ale":
		var sips: Array = chat_data().get("sip_count", [2, 3])
		out["sips"] = r.randi_range(int(sips[0]), int(sips[1]))
	return out


static func _allowed(b: Dictionary, context: Dictionary) -> bool:
	match String(b.get("needs", "")):
		"caught": return int(context.get("caught", 0)) > 0
	return true


## Wobble offset for the hero's visual while fighting (strain 0..1).
func wobble(time: float) -> Vector2:
	return Vector2(sin(time * 31.0), cos(time * 23.0) * 0.5) * 2.5 * strain


func is_busy() -> bool:
	return not current.is_empty()


func _roll_wait() -> void:
	var g: Array = chat_data().get("gap_seconds", [8, 20])
	_next_in = rng.randf_range(float(g[0]), float(g[1]))


## Advance by delta with the cast's phase ("waiting" lets behaviours run; anything else stops them).
func step(delta: float, fish_phase: String = "waiting") -> void:
	phase = fish_phase
	_t += delta
	if fish_phase == "fighting":
		strain = move_toward(strain, 1.0, delta * 3.0)
	else:
		strain = move_toward(strain, 0.0, delta * 3.0)
	if fish_phase != "waiting":
		if is_busy():
			_end(true)
		queue_redraw()  # (the gap to the next behaviour only counts down while waiting, and survives the bites)
		return
	if is_busy():
		_left -= delta
		if _left <= 0.0:
			_end(false)
	else:
		if _next_in < 0.0:
			_roll_wait()
		_next_in -= delta
		if _next_in <= 0.0:
			_start()
			_next_in = -1.0
	queue_redraw()


func _start() -> void:
	ctx["last"] = _last_id
	var b := next_behaviour(rng, ctx)
	if b.is_empty():
		return
	current = b
	_left = float(b["seconds"])
	_last_id = String(b["id"])
	if speaker != null and String(b["text"]) != "" and is_instance_valid(speaker):
		Speech.say(speaker, String(b["text"]), Color("f4e9c8"), minf(_left, 3.5))
	behaviour_started.emit(b)
	if String(b["effect"]) == "move":
		request_move_spot.emit()


func _end(interrupted: bool) -> void:
	var id := String(current.get("id", ""))
	current = {}
	if not interrupted:
		_next_in = -1.0
	behaviour_ended.emit(id, interrupted)


func _process(delta: float) -> void:
	if auto_step:
		step(delta, phase)


func _draw() -> void:
	var eff := String(current.get("effect", "none"))
	var prog := 0.0
	if is_busy():
		prog = 1.0 - _left / maxf(0.1, float(current["seconds"]))
	if eff == "ale":
		_draw_ale(prog)
	if eff == "notes" or eff == "notes_rising":
		for i in 3:
			var age := fposmod(_t * 0.8 + i / 3.0, 1.0)
			var rise := age * (30.0 if eff == "notes" else 30.0 + 22.0 * prog)
			_note(Vector2(12 + i * 9 + sin(_t * 3.0 + i) * 3.0, -92.0 - rise), Color(1, 0.95, 0.7, 1.0 - age))
	if eff == "zzz":
		for i in 3:
			var age := fposmod(_t * 0.5 + i / 3.0, 1.0)
			draw_string(ThemeDB.fallback_font, Vector2(10 + age * 14.0, -86.0 - age * 28.0), "z", HORIZONTAL_ALIGNMENT_LEFT, -1, 12 + i * 3, Color(1, 1, 1, 1.0 - age))
	if eff == "sweat" or strain > 0.05:
		var k := maxf(strain, 0.5 if eff == "sweat" else 0.0)
		for i in 3:
			var age := fposmod(_t * 1.8 + i * 0.33, 1.0)
			draw_circle(Vector2(-10 + i * 10.0, -84.0 + age * 14.0), 1.8 * k, Color(0.6, 0.85, 1.0, (1.0 - age) * k))
	if eff == "sparkle" or eff == "bait":
		draw_circle(Vector2(18, -60), 1.5 + sin(_t * 8.0), Color(1, 1, 0.7, 0.8))
	if eff == "crumbs":
		for i in 4:
			draw_circle(Vector2(8 + i * 3.0, -50.0 + fposmod(_t * 20.0 + i * 7.0, 14.0)), 1.0, Color(0.85, 0.7, 0.4, 0.8))
	if eff == "burp":
		draw_circle(Vector2(8, -82.0 - prog * 12.0), 3.0 + prog * 5.0, Color(0.9, 0.95, 0.8, 0.5 * (1.0 - prog)))


## The tankard: lifted to the mouth for each sip (bobbing), foam on top; a toast holds it up high.
func _draw_ale(prog: float) -> void:
	var sips := int(current.get("sips", 2))
	var cyc := fposmod(prog * sips, 1.0)
	var lift := sin(clampf(cyc, 0.0, 1.0) * PI)  # up to the lips and back
	var toast := bool(current.get("toast", false))
	var at := Vector2(14, -48.0 - lift * 26.0)
	if toast:
		at = Vector2(16, -50.0 - sin(clampf(prog * 2.0, 0.0, 1.0) * PI) * 46.0)
	at.y += sin(_t * 9.0) * (1.0 if lift > 0.5 else 0.3)  # bob
	draw_colored_polygon(PackedVector2Array([at + Vector2(-5, -6), at + Vector2(5, -6), at + Vector2(4, 6), at + Vector2(-4, 6)]), Color(0.55, 0.36, 0.16))
	draw_rect(Rect2(at + Vector2(-4, -5), Vector2(8, 3)), Color(0.98, 0.95, 0.85))  # foam
	draw_arc(at + Vector2(6, 0), 3.0, -PI / 2.0, PI / 2.0, 8, Color(0.4, 0.26, 0.1), 1.5)  # handle
	if lift > 0.7:
		draw_circle(at + Vector2(-2 + sin(_t * 5.0) * 2.0, -9.0 - lift * 3.0), 1.3, Color(1, 1, 1, 0.8))  # a foam bubble


func _note(p: Vector2, c: Color) -> void:
	draw_circle(p, 2.4, c)
	draw_line(p + Vector2(2.2, 0), p + Vector2(2.2, -9), c, 1.2)
	draw_line(p + Vector2(2.2, -9), p + Vector2(5.5, -6), c, 1.2)
