class_name CatchBanner
extends Node2D
## The catch moment (Stardew-style): the hero hoists the rod, the fish leaps out of the water
## in an arc, hangs above the head with a sparkle burst and a bright pop, a banner shows its
## name, weight and rarity, then it shrinks into the bag with a small whoosh. Also the fish that
## escapes ("It got away!"). Tween-free: a timeline driven by step(delta), so tests are exact.
##   var b := CatchBanner.new(); parent.add_child(b)
##   b.play("trout", hero.position, "normal", {"weight_kg": 1.2})   # world_pos = hero's feet
##   b.play_escape(water_world_pos)
## Hero code: `hoist` (0..1) says how far the rod is raised while phase == "hoist"/"leap".

signal phase_changed(phase: String)
signal finished()
signal popped()   # the bright pop when the fish reaches the top (play a sound / flash)
signal whoosh()   # the fish drops into the bag

const PHASES := ["hoist", "leap", "hang", "drop", "done"]

var auto_step := true
var phase := "done"
var t := 0.0  # seconds in the whole timeline
var hoist := 0.0
var item_id := ""
var rarity := "normal"
var escaped := false
var fish_pos := Vector2.ZERO  # the fish, relative to the node's position (the hero's feet)
var fish_scale := 1.0
var banner_alpha := 0.0
var history: Array[String] = []  # phases in the order entered (tests)
var _water := Vector2.ZERO  # where the fish left the water, relative to the feet
var _name := ""
var _weight := ""
var _tex: Texture2D
var _cfg: Dictionary = {}
var _seed := 0.0
var _popped := false
var _whooshed := false


## world_pos: the hero's feet; info: {name, weight_kg, water_offset: Vector2}.
func play(id: String, world_pos: Vector2, the_rarity: String = "normal", info: Dictionary = {}) -> void:
	_cfg = FishingShow.show_data().get("catch", {})
	position = world_pos
	z_index = 90
	item_id = id
	rarity = the_rarity
	escaped = false
	_name = String(info.get("name", Inventory.item_name(id)))
	var wk := float(info.get("weight_kg", 0.0))
	_weight = "%.1f kg" % wk if wk > 0.0 else ""
	_water = info.get("water_offset", Vector2(0, 40))
	_tex = _load_tex(id)
	_seed = 0.0 if not auto_step else randf() * 100.0
	_start()


func play_escape(water_pos_rel: Vector2 = Vector2(0, 40)) -> void:
	_cfg = FishingShow.show_data().get("catch", {})
	escaped = true
	item_id = ""
	rarity = "normal"
	_water = water_pos_rel
	_name = "It got away!"
	_weight = ""
	_tex = null
	_seed = 0.0 if not auto_step else randf() * 100.0
	_start()


func _start() -> void:
	t = 0.0
	hoist = 0.0
	banner_alpha = 0.0
	fish_scale = 1.0
	fish_pos = _water
	history.clear()
	_popped = false
	_whooshed = false
	phase = ""
	_enter("leap" if escaped else "hoist")


func _enter(p: String) -> void:
	phase = p
	history.append(p)
	phase_changed.emit(p)


func hold_seconds() -> float:
	return float(_cfg.get("hold_" + rarity, _cfg.get("hold", 1.4)))


func _t_hoist() -> float: return float(_cfg.get("hoist", 0.4))
func _t_leap() -> float: return float(_cfg.get("leap", 0.6))
func _t_drop() -> float: return float(_cfg.get("drop", 0.5))
func _t_in() -> float: return float(_cfg.get("banner_in", 0.3))


## Total length of the timeline in seconds.
func duration() -> float:
	if escaped:
		return float(_cfg.get("escape", 1.1))
	return _t_hoist() + _t_leap() + hold_seconds() + _t_drop()


func is_done() -> bool:
	return phase == "done"


func step(delta: float) -> void:
	if phase == "done" or phase == "":
		return
	t += delta
	if escaped:
		var u := clampf(t / duration(), 0.0, 1.0)
		var h := float(_cfg.get("leap_height", 90.0)) * 0.5
		fish_pos = _water + Vector2(u * 26.0, -4.0 * h * u * (1.0 - u))
		banner_alpha = clampf(1.0 - absf(u - 0.5) * 2.0 + 0.5, 0.0, 1.0)
		if t >= duration():
			_finish()
		queue_redraw()
		return
	var a := _t_hoist()
	var b := a + _t_leap()
	var c := b + hold_seconds()
	var d := c + _t_drop()
	var hang := Vector2(0, -float(_cfg.get("hang_height", 150.0)))
	if t < a:
		hoist = t / a
		fish_pos = _water
	elif t < b:
		if phase != "leap":
			_enter("leap")
		hoist = 1.0
		var u := (t - a) / (b - a)
		var arc := Vector2(0, -float(_cfg.get("leap_height", 90.0)) * 4.0 * u * (1.0 - u))  # an arc up and over
		fish_pos = _water.lerp(hang, u) + arc * (1.0 - u * 0.4)
		fish_scale = lerpf(0.7, 1.0, u)
	elif t < c:
		if phase != "hang":
			_enter("hang")
			fish_pos = hang
			fish_scale = 1.0
			if not _popped:
				_popped = true
				popped.emit()
		hoist = 1.0
		var h := t - b
		fish_pos = hang + Vector2(0, sin(h * 3.2) * 3.0)
		fish_scale = 1.0 + 0.25 * maxf(0.0, 1.0 - h / 0.2)  # the pop
		banner_alpha = clampf(h / _t_in(), 0.0, 1.0)
	elif t < d:
		if phase != "drop":
			_enter("drop")
			if not _whooshed:
				_whooshed = true
				whoosh.emit()
		var u := (t - c) / (d - c)
		hoist = 1.0 - u
		fish_pos = hang.lerp(Vector2(0, -34), u * u)  # into the bag at the hero's side
		fish_scale = lerpf(1.0, 0.1, u)
		banner_alpha = 1.0 - u
	else:
		_finish()
	queue_redraw()


func _finish() -> void:
	banner_alpha = 0.0
	hoist = 0.0
	_enter("done")
	finished.emit()
	if auto_step and is_inside_tree():
		queue_free()


func _process(delta: float) -> void:
	if auto_step:
		step(delta)


static func _load_tex(id: String) -> Texture2D:
	for path in [FishLayer.picture(id), "res://assets/rendered/items/fish_large/%s.png" % id, "res://assets/rendered/items/%s.png" % id]:
		if ResourceLoader.exists(path):
			return load(path) as Texture2D
	return ItemIcons.icon(id) if id != "" else null


func rarity_color() -> Color:
	var cols: Dictionary = FishingShow.show_data().get("rarity_colors", {})
	return Color(String(cols.get(rarity, "e8eef2")))


func _draw() -> void:
	if phase == "done" or phase == "":
		return
	var col := rarity_color()
	var px := float(_cfg.get("fish_px", 84.0)) * fish_scale
	if escaped:
		_ring(_water, 10.0 + t * 30.0, Color(0.9, 0.97, 1, 0.6 * (1.0 - t / duration())))
		draw_circle(fish_pos, 5.0, Color(0.7, 0.8, 0.9, 0.8))
		_text("It got away!", _water + Vector2(0, -44 - t * 14.0), Color(1, 1, 1, banner_alpha), 17)
		return
	# Sparkle burst and glow at the pop; more for the super rare.
	if phase == "hang" or phase == "drop":
		var since := t - (_t_hoist() + _t_leap())
		var n := 14 if rarity == "super_rare" else 8
		for i in n:
			var ang := _seed + i * 2.399
			var age := since - (i % 4) * 0.06
			if age < 0.0 or age > 1.2:
				if rarity != "super_rare" or age < 0.0:
					continue
				age = fposmod(age, 1.2)
			var dist := 30.0 + 40.0 * (1.0 - pow(1.0 - clampf(age / 0.7, 0.0, 1.0), 2.0))
			var p := fish_pos + Vector2(cos(ang), sin(ang) * 0.8) * dist
			var sc := Color(1.0, 0.85, 0.3, 1.0 - age / 1.2) if rarity == "super_rare" else Color(1, 1, 0.9, 1.0 - age / 1.2)
			_star(p, 3.0 * (1.0 - age / 1.2), sc)
		if since < 0.2:
			draw_circle(fish_pos, 70.0 * (1.0 - since / 0.2), Color(1, 1, 1, 0.55 * (1.0 - since / 0.2)))
	# The fish with a rarity border behind it.
	var rect := Rect2(fish_pos - Vector2(px, px) * 0.5, Vector2(px, px))
	if phase != "hoist":
		draw_circle(fish_pos, px * 0.62, Color(col.r, col.g, col.b, 0.22))
		draw_arc(fish_pos, px * 0.62, 0.0, TAU, 40, Color(col.r, col.g, col.b, 0.9), 2.5)
		if _tex != null:
			draw_texture_rect(_tex, rect, false)
		else:
			draw_circle(fish_pos, px * 0.3, Color(0.75, 0.55, 0.3))  # placeholder
	if banner_alpha > 0.01:
		var by := fish_pos.y - px * 0.62 - 36.0
		var w := 190.0
		var r := Rect2(Vector2(-w * 0.5, by - 8.0), Vector2(w, 46.0))
		draw_rect(r, Color(0.08, 0.08, 0.1, 0.78 * banner_alpha))
		draw_rect(r, Color(col.r, col.g, col.b, banner_alpha), false, 2.0)
		_text(_name, Vector2(0, by + 10.0), Color(col.lightened(0.3), banner_alpha), 17)
		var sub := _weight
		if rarity != "normal":
			sub = (sub + "  " if sub != "" else "") + rarity.replace("_", " ").capitalize()
		if sub != "":
			_text(sub, Vector2(0, by + 28.0), Color(0.9, 0.9, 0.85, banner_alpha), 13)


func _text(s: String, at: Vector2, c: Color, size: int) -> void:
	var font := ThemeDB.fallback_font
	var w := font.get_string_size(s, HORIZONTAL_ALIGNMENT_LEFT, -1, size).x
	draw_string_outline(font, at + Vector2(-w * 0.5, 0), s, HORIZONTAL_ALIGNMENT_LEFT, -1, size, 4, Color(0, 0, 0, 0.8 * c.a))
	draw_string(font, at + Vector2(-w * 0.5, 0), s, HORIZONTAL_ALIGNMENT_LEFT, -1, size, c)


func _ring(p: Vector2, r: float, c: Color) -> void:
	draw_set_transform(p, 0.0, Vector2(1, 0.5))
	draw_arc(Vector2.ZERO, r, 0.0, TAU, 24, c, 1.5)
	draw_set_transform(Vector2.ZERO)


func _star(p: Vector2, r: float, c: Color) -> void:
	if r <= 0.3:
		return
	draw_colored_polygon(PackedVector2Array([p + Vector2(0, -r * 2.0), p + Vector2(r * 0.4, -r * 0.4), p + Vector2(r * 2.0, 0), p + Vector2(r * 0.4, r * 0.4),
		p + Vector2(0, r * 2.0), p + Vector2(-r * 0.4, r * 0.4), p + Vector2(-r * 2.0, 0), p + Vector2(-r * 0.4, -r * 0.4)]), c)
