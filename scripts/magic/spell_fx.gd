class_name SpellFx
extends Node2D
## A short spell effect drawn in world space: a fireball flying, a lightning strike, a pillar
## of flame, lightning leaping between foes, a teleport flash.
##   SpellFx.spawn(world_node, "bolt", from_pos, [to_pos...], Color(...))

const LIFE := {"bolt": 0.75, "lich_bolt": 0.75, "venom_bolt": 0.75, "strike": 0.4, "pillar": 0.6, "chain": 0.6, "flash": 0.6, "heal": 1.2, "wave": 0.6, "nova": 0.7}
## Kinds that last as long as the spell does: the last number in `to` is how long (bubble, cloud, wall).
const LASTING := ["bubble", "cloud", "wall"]

static func spawn(parent: Node, kind: String, from: Vector2, to: Array, color: Color) -> void:
	if parent == null or FloatingText.muted:
		return
	var f := SpellFx.new()
	f.z_index = 70
	f.texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS
	f._kind = kind
	f._from = from
	f._to = to
	f._color = color
	f._life = float(LIFE.get(kind, 0.5))
	if kind in LASTING and not to.is_empty() and (to[to.size() - 1] is float or to[to.size() - 1] is int):
		f._life = float(to[to.size() - 1])
	f._seed = randf() * 100.0
	parent.add_child(f)


var _kind := "bolt"
var _from := Vector2.ZERO
var _to: Array = []
var _color := Color.WHITE
var _life := 0.5
var _t := 0.0
var _seed := 0.0


func _process(delta: float) -> void:
	_t += delta
	if _t >= _life:
		queue_free()
		return
	queue_redraw()


func _draw() -> void:
	var u := clampf(_t / _life, 0.0, 1.0)
	var fade := 1.0 - u
	var chest := Vector2(0, -34)
	if _draw_sheets(u):
		return
	match _kind:
		"bolt":
			if _to.is_empty():
				return
			var a: Vector2 = _from + chest
			var b: Vector2 = (_to[0] as Vector2) + chest
			var fly := minf(1.0, u / 0.6)  # the fireball flies for the first 60% of its life
			var p := a.lerp(b, fly)
			if fly < 1.0:
				# A trail of embers behind it, then the flickering ball itself.
				for i in 9:
					var back := clampf(fly - i * 0.045, 0.0, 1.0)
					var tp := a.lerp(b, back) + Vector2(sin(_t * 30.0 + i) * 3.0, cos(_t * 26.0 + i) * 3.0)
					draw_circle(tp, 9.0 - i * 0.8, Color(1.0, 0.5 - i * 0.04, 0.1, 0.5 - i * 0.05))
				var flick := 1.0 + 0.15 * sin(_t * 40.0)
				draw_circle(p, 15.0 * flick, Color(_color.r, _color.g, _color.b, 0.45))
				draw_circle(p, 10.0 * flick, Color(1.0, 0.65, 0.2, 0.9))
				draw_circle(p, 5.0, Color(1.0, 0.95, 0.7, 1.0))
			else:
				var burst := (u - 0.6) / 0.4
				draw_circle(b, 10.0 + 30.0 * burst, Color(1.0, 0.55, 0.15, (1.0 - burst) * 0.65))
				draw_circle(b, 5.0 + 16.0 * burst, Color(1.0, 0.95, 0.6, (1.0 - burst) * 0.9))
				for i in 8:
					var ang := TAU * i / 8.0 + _seed
					draw_circle(b + Vector2(cos(ang), sin(ang) * 0.8) * (8.0 + 36.0 * burst), 3.0 * (1.0 - burst), Color(1.0, 0.8, 0.3, 1.0 - burst))
		"lich_bolt", "venom_bolt":
			_draw_colored_bolt(u, chest)
		"strike":
			for t: Vector2 in _to:
				_zigzag(t + Vector2(0, -190), t + Vector2(0, -10), 5.0 * fade + 1.0, Color(1, 1, 1, fade))
				_zigzag(t + Vector2(0, -190), t + Vector2(0, -10), 9.0 * fade + 2.0, Color(_color.r, _color.g, _color.b, fade * 0.5))
				draw_circle(t, 10.0 + 18.0 * u, Color(_color.r, _color.g, _color.b, fade * 0.5))
		"pillar":
			for t: Vector2 in _to:
				var h := 120.0 * sin(minf(1.0, u * 2.5) * PI / 2.0)
				var w := 22.0 * (1.0 - u * 0.5)
				draw_colored_polygon(PackedVector2Array([t + Vector2(-w, 0), t + Vector2(-w * 0.5, -h), t + Vector2(w * 0.5, -h), t + Vector2(w, 0)]),
					Color(_color.r, _color.g, _color.b, fade * 0.65))
				draw_colored_polygon(PackedVector2Array([t + Vector2(-w * 0.5, 0), t + Vector2(0, -h * 0.9), t + Vector2(w * 0.5, 0)]), Color(1, 0.9, 0.5, fade * 0.8))
		"chain":
			var prev: Vector2 = _from + chest
			for t: Vector2 in _to:
				var nxt := t + chest
				_zigzag(prev, nxt, 6.0 * fade + 1.0, Color(_color.r, _color.g, _color.b, fade))
				_zigzag(prev, nxt, 2.5, Color(1, 1, 1, fade))
				draw_circle(nxt, 8.0 + 8.0 * u, Color(_color.r, _color.g, _color.b, fade * 0.5))
				prev = nxt
		"heal":
			# White (or pink, for Cure) smoke round the caster, little crosses drifting up.
			var c0 := _from + Vector2(0, -20)
			for k in 4:
				draw_colored_polygon(_oval(c0 + Vector2(sin(_seed + k * 1.7) * 10.0, -u * 14.0 - k * 4.0), 16.0 + 8.0 * u, 7.0 + 3.0 * u),
					Color(1.0, 1.0, 1.0, fade * 0.18) if _color.g > _color.r else Color(1.0, 0.75, 0.85, fade * 0.22))
			for i in 7:
				var p := c0 + Vector2(cos(_seed * 3.0 + i * 0.9) * 18.0, -u * 38.0 - fposmod(i * 7.0, 16.0))
				var cc := Color(_color.r, _color.g, _color.b, fade)
				var s := 3.5 if _color.g > 0.8 else 2.5
				draw_line(p + Vector2(-s, 0), p + Vector2(s, 0), cc, 2.0)
				draw_line(p + Vector2(0, -s), p + Vector2(0, s), cc, 2.0)
		"bubble":
			# A clear blue bubble round the caster, softly shimmering; it fades in its last seconds.
			var end := clampf((_life - _t) / 2.0, 0.0, 1.0)
			var shimmer := 0.85 + 0.15 * sin(_t * 3.0)
			draw_colored_polygon(_oval(Vector2(0, -26), 30.0, 38.0), Color(_color.r, _color.g, _color.b, 0.13 * end * shimmer))
			draw_arc(Vector2(0, -26), 30.0, 0.0, TAU, 40, Color(_color.r, _color.g, _color.b, 0.45 * end * shimmer), 1.5)
			draw_arc(Vector2(-8, -42), 10.0, PI * 1.1, PI * 1.6, 8, Color(1, 1, 1, 0.5 * end), 2.0)
		"cloud":
			# A cloud that hangs round the foe for the spell's length (black for Hex, green for Poison).
			var end2 := clampf((_life - _t) / 1.5, 0.0, 1.0) * clampf(_t / 0.3, 0.0, 1.0)
			for k in 6:
				var a := _seed + k * 1.05 + _t * 0.6
				draw_colored_polygon(_oval(_from + Vector2(cos(a) * 12.0, -24.0 + sin(a) * 6.0), 15.0, 9.0), Color(_color.r, _color.g, _color.b, 0.32 * end2))
		"wave":
			# A blue ring rushing outward from the caster.
			var r: float = (float(_to[0]) if not _to.is_empty() else 3.0) * 32.0 * u
			for k in 3:
				draw_arc(_from, r - k * 6.0, 0.0, TAU, 48, Color(_color.r, _color.g, _color.b, fade * (0.8 - k * 0.25)), 4.0 - k)
		"nova":
			# A ring of ice bursting out: shards along the rim.
			var rr: float = (float(_to[0]) if not _to.is_empty() else 4.0) * 32.0 * minf(1.0, u * 1.6)
			draw_arc(_from, rr, 0.0, TAU, 56, Color(_color.r, _color.g, _color.b, fade), 3.0)
			for i in 16:
				var ang := TAU * i / 16.0 + _seed
				var p := _from + Vector2(cos(ang) * rr, sin(ang) * rr * 0.5)
				draw_colored_polygon(PackedVector2Array([p + Vector2(0, -12), p + Vector2(4, 0), p + Vector2(0, 3), p + Vector2(-4, 0)]), Color(0.85, 0.97, 1.0, fade))
		"wall":
			# Flames standing on the wall's cells for as long as it burns.
			var end3 := clampf((_life - _t) / 1.0, 0.0, 1.0) * clampf(_t / 0.25, 0.0, 1.0)
			for j in _to.size() - 1:
				var base: Vector2 = _to[j] - position
				for i in 4:
					var x := -18.0 + i * 12.0
					var h := 26.0 + 10.0 * sin(_t * 9.0 + i * 1.9 + j)
					draw_colored_polygon(PackedVector2Array([base + Vector2(x - 6, 0), base + Vector2(x, -h), base + Vector2(x + 6, 0)]), Color(1.0, 0.45, 0.1, 0.75 * end3))
					draw_colored_polygon(PackedVector2Array([base + Vector2(x - 3, 0), base + Vector2(x, -h * 0.6), base + Vector2(x + 3, 0)]), Color(1.0, 0.9, 0.4, 0.85 * end3))
		"flash":
			var c := _from + chest
			for k in 3:
				draw_circle(c, (14.0 + 30.0 * u) * (1.0 + k * 0.35), Color(_color.r, _color.g, _color.b, fade * (0.4 - k * 0.1)))
			for i in 8:
				var ang := TAU * i / 8.0 + u * 3.0 + _seed
				draw_line(c + Vector2(cos(ang), sin(ang)) * 10.0, c + Vector2(cos(ang), sin(ang)) * (24.0 + 40.0 * u), Color(1, 1, 1, fade), 2.0)


func _draw_colored_bolt(u: float, chest: Vector2) -> void:
	if _to.is_empty():
		return
	var a: Vector2 = _from + chest
	var b: Vector2 = (_to[0] as Vector2) + chest
	var fly := minf(1.0, u / 0.6)
	var p := a.lerp(b, fly)
	var mid := _color
	var dark := _color.darkened(0.32)
	var hot := _color.lightened(0.68)
	if fly < 1.0:
		# Glowing necrotic/venom trail behind the bolt, purely tinted by _color (no orange fireball).
		for i in 10:
			var back := clampf(fly - i * 0.042, 0.0, 1.0)
			var sway := Vector2(sin(_t * 32.0 + i * 0.9 + _seed) * 3.2, cos(_t * 28.0 + i * 0.9 + _seed) * 2.8)
			var tp := a.lerp(b, back) + sway
			var t_col := mid.lerp(dark, float(i) / 10.0)
			draw_circle(tp, 8.8 - i * 0.72, Color(t_col.r, t_col.g, t_col.b, 0.58 - i * 0.052))
		var flick := 1.0 + 0.16 * sin(_t * 44.0)
		draw_circle(p, 16.5 * flick, Color(mid.r, mid.g, mid.b, 0.32))
		draw_circle(p, 10.5 * flick, Color(mid.r, mid.g, mid.b, 0.92))
		draw_circle(p, 5.2, Color(hot.r, hot.g, hot.b, 1.0))
		for k in 4:
			var ang := _t * 10.0 + k * (TAU / 4.0) + _seed
			var sp := p + Vector2(cos(ang), sin(ang)) * (11.0 + 3.0 * sin(_t * 24.0 + k))
			draw_circle(sp, 2.2, Color(hot.r, hot.g, hot.b, 0.85))
	else:
		var burst := (u - 0.6) / 0.4
		var alpha := 1.0 - burst
		draw_circle(b, 11.0 + 32.0 * burst, Color(mid.r, mid.g, mid.b, alpha * 0.55))
		draw_arc(b, 12.0 + 28.0 * burst, 0.0, TAU, 32, Color(hot.r, hot.g, hot.b, alpha * 0.75), 2.5)
		draw_circle(b, 5.0 + 15.0 * burst, Color(hot.r, hot.g, hot.b, alpha * 0.92))
		for i in 8:
			var ang := TAU * i / 8.0 + _seed
			var sp := b + Vector2(cos(ang), sin(ang) * 0.8) * (9.0 + 36.0 * burst)
			draw_circle(sp, 3.2 * alpha, Color(mid.r, mid.g, mid.b, alpha))


func _zigzag(a: Vector2, b: Vector2, width: float, col: Color) -> void:
	var pts := PackedVector2Array([a])
	var n := 7
	var rng := RandomNumberGenerator.new()
	rng.seed = int(_seed * 100.0) + int(_t * 24.0)
	for i in range(1, n):
		var p := a.lerp(b, float(i) / n)
		pts.append(p + Vector2(rng.randf_range(-9.0, 9.0), rng.randf_range(-4.0, 4.0)))
	pts.append(b)
	draw_polyline(pts, col, width)


func _oval(c: Vector2, rx: float, ry: float) -> PackedVector2Array:
	var pts := PackedVector2Array()
	for i in 16:
		var a := TAU * i / 16.0
		pts.append(c + Vector2(cos(a) * rx, sin(a) * ry))
	return pts


# --- Voxel flipbooks (tools/blender/voxel_fx.py -> assets/rendered/fx) --------------------------
# Each effect is a strip of 256 px frames (512 px for the rings), 2x world size, the ground point
# at (128, 196) ((256, 296) for rings). Without a sheet the effects fall back to the code drawing.

const FX_DIR := "res://assets/rendered/fx/"
const BIG_FX := ["wave", "nova", "shock", "quake", "rain", "dragon_se", "dragon_ne"]
static var _sheets: Dictionary = {}


static var _fx_scales: Dictionary = {}


## ART_SCALE of an FX flipbook: the optional "scale" key of <name>.json beside its PNG (default 1).
## A denser sheet has bigger frames (256 * scale), drawn into the same world rectangle.
static func fx_scale(sheet_name: String) -> float:
	if not _fx_scales.has(sheet_name):
		_fx_scales[sheet_name] = ArtScale.sheet_scale(FX_DIR + sheet_name + ".json")
	return _fx_scales[sheet_name]


static func _sheet(sheet_name: String) -> Texture2D:
	if not _sheets.has(sheet_name):
		var path := FX_DIR + sheet_name + ".png"
		_sheets[sheet_name] = load(path) as Texture2D if ResourceLoader.exists(path) else null
	return _sheets[sheet_name]


func _frame(sheet_name: String, index: int, at: Vector2, tint := Color.WHITE, scale := 1.0, rot := 0.0) -> bool:
	var tex := _sheet(sheet_name)
	if tex == null:
		return false
	var big := sheet_name in BIG_FX
	var fs := 512 if big else 256
	var anchor := Vector2(256, 296) if big else Vector2(128, 196)
	var sfs := roundi(fs * fx_scale(sheet_name))  # frame size in sheet pixels
	var frames := maxi(1, tex.get_width() / sfs)
	draw_set_transform(at, rot, Vector2(scale, scale))
	draw_texture_rect_region(tex, Rect2(-anchor / 2.0, Vector2(fs, fs) / 2.0), Rect2(clampi(index, 0, frames - 1) * sfs, 0, sfs, sfs), tint)
	draw_set_transform(Vector2.ZERO)
	return true


func _frames_of(sheet_name: String) -> int:
	var tex := _sheet(sheet_name)
	return 1 if tex == null else maxi(1, tex.get_width() / (512 if sheet_name in BIG_FX else 256))


## Draws this effect from its sheet; false when there is none (the code drawing is used).
func _draw_sheets(u: float) -> bool:
	if _sheet(_kind) == null:
		return false
	var n := _frames_of(_kind)
	var fade := 1.0 - u
	match _kind:
		"bolt":
			if _to.is_empty():
				return false
			var a: Vector2 = _from + Vector2(0, -34)
			var b: Vector2 = (_to[0] as Vector2) + Vector2(0, -34)
			var fly := minf(1.0, u / 0.6)
			if fly < 1.0:
				# The sheet's comet trails straight up the screen; turn it to trail toward the caster.
				var rot := (a - b).angle() - Vector2.UP.angle()
				return _frame_about_centre("bolt", int(_t * 24.0) % 4, a.lerp(b, fly), rot)
			return _frame("bolt", 4 + mini(3, int((u - 0.6) / 0.4 * 4.0)), _to[0])
		"strike", "pillar":
			for t: Vector2 in _to:
				_frame(_kind, int(u * n), t)
			return true
		"heal", "flash":
			return _frame(_kind, int(u * n), _from)
		"bubble":
			return _frame("bubble", int(_t * 8.0) % n, _from, Color(1, 1, 1, clampf((_life - _t) / 2.0, 0.0, 1.0)))
		"cloud":
			var end := clampf((_life - _t) / 1.5, 0.0, 1.0) * clampf(_t / 0.3, 0.0, 1.0)
			return _frame("cloud", int(_t * 6.0) % n, _from, Color(_color.r, _color.g, _color.b, end))
		"wave", "nova":
			var radius := (float(_to[0]) if not _to.is_empty() else 3.0)
			return _frame(_kind, int(u * n), _from, Color.WHITE, radius / 2.2)
		"wall":
			var end := clampf((_life - _t) / 1.0, 0.0, 1.0) * clampf(_t / 0.25, 0.0, 1.0)
			for j in _to.size() - 1:
				_frame("wall", int(_t * 8.0 + j) % n, _to[j] - position, Color(1, 1, 1, end))
			return true
	return false


## A frame turned by `rot` about its glowing centre (31 px above the foot, as rendered), with
## that centre at `centre`.
func _frame_about_centre(sheet_name: String, index: int, centre: Vector2, rot: float) -> bool:
	var tex := _sheet(sheet_name)
	if tex == null:
		return false
	draw_set_transform(centre, rot, Vector2.ONE)
	var sfs := roundi(256 * fx_scale(sheet_name))
	draw_texture_rect_region(tex, Rect2(Vector2(-64, -98 + 31), Vector2(128, 128)), Rect2(index * sfs, 0, sfs, sfs))
	draw_set_transform(Vector2.ZERO)
	return true
