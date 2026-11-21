class_name MoveFx
extends Node2D
## Animations for weapon special attacks (data/specials.json "fx"), drawn in world space:
## a sweeping arc, a whirlwind, a lunge, a storm of blades, a slam, a shockwave ring, an
## earthquake, arrows in flight or raining down, a flurry of blows, a dragon strike, and the
## stars that circle a stunned foe.
##   MoveFx.spawn(world_node, "sweep", hero.position, [monster.position...], Color(...), facing_vector)

const LIFE := {"sweep": 0.45, "whirl": 0.6, "thrust": 0.4, "storm": 0.8, "slam": 0.5, "shock": 0.7, "quake": 0.9,
	"arrows": 0.55, "rain": 0.9, "flurry": 0.6, "dragon": 0.8, "stun": 2.0}

static func spawn(parent: Node, kind: String, from: Vector2, to: Array, color: Color, count: int = 1) -> MoveFx:
	if parent == null or FloatingText.muted:
		return null
	var f := MoveFx.new()
	f.z_index = 70
	f.texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS
	f._kind = kind
	f._from = from
	f._to = to
	f._color = color
	f._count = maxi(1, count)
	f._life = float(LIFE.get(kind, 0.5))
	f._seed = randf() * 100.0
	parent.add_child(f)
	return f


## Stars circling above a stunned foe for `seconds`.
static func stun_stars(parent: Node, at: Vector2, seconds: float) -> void:
	var f := spawn(parent, "stun", at, [at], Color("ffe27a"))
	if f != null:
		f._life = seconds


var _kind := "sweep"
var _from := Vector2.ZERO
var _to: Array = []
var _color := Color.WHITE
var _count := 1
var _life := 0.5
var _t := 0.0
var _seed := 0.0


func _process(delta: float) -> void:
	_t += delta
	if _t >= _life:
		queue_free()
		return
	queue_redraw()


func _aim() -> Vector2:
	if _to.is_empty():
		return Vector2.RIGHT
	return ((_to[0] as Vector2) - _from).normalized()


func _draw() -> void:
	var u := clampf(_t / _life, 0.0, 1.0)
	if _draw_sheets(u):
		return
	var fade := 1.0 - u
	var chest := Vector2(0, -34)
	var c := _from + chest
	var col := Color(_color.r, _color.g, _color.b, fade)
	var aim := _aim()
	match _kind:
		"sweep":
			# A wide crescent swung through the foes' side.
			var base := aim.angle()
			var a0 := base - 1.3
			var sweep := 2.6 * minf(1.0, u * 2.0)
			for k in 4:
				draw_arc(c, 46.0 + k * 5.0, a0, a0 + sweep, 24, Color(col.r, col.g, col.b, fade * (0.9 - k * 0.2)), 7.0 - k * 1.5)
		"whirl":
			for k in 3:
				var rad := 40.0 + k * 12.0 + 14.0 * u
				var start := _t * 14.0 + k * 2.1
				draw_arc(c, rad, start, start + 3.6, 24, Color(col.r, col.g, col.b, fade * 0.85), 6.0 - k)
		"thrust":
			var reach := 90.0 * minf(1.0, u * 3.0)
			var tip := c + aim * reach
			draw_line(c + aim * 10.0, tip, Color(1, 1, 1, fade), 5.0)
			draw_line(c + aim * 10.0, tip, Color(col.r, col.g, col.b, fade * 0.6), 11.0)
			draw_circle(tip, 8.0 + 8.0 * u, Color(1, 1, 1, fade * 0.7))
		"storm":
			for i in 10:
				var ang := TAU * i / 10.0 + _t * 9.0 + _seed
				var r1 := 20.0 + 60.0 * u
				var p1 := c + Vector2(cos(ang), sin(ang) * 0.8) * r1
				var p2 := c + Vector2(cos(ang + 0.5), sin(ang + 0.5) * 0.8) * (r1 + 24.0)
				draw_line(p1, p2, Color(col.r, col.g, col.b, fade), 4.0)
			draw_arc(c, 30.0 + 80.0 * u, 0.0, TAU, 40, Color(1, 1, 1, fade * 0.5), 3.0)
		"slam":
			for t: Vector2 in _to:
				var drop := clampf(u / 0.3, 0.0, 1.0)
				if u < 0.3:
					# The weapon comes down from above.
					draw_line(t + Vector2(0, -150 * (1.0 - drop)), t + Vector2(0, -30 * (1.0 - drop)), Color(col.r, col.g, col.b, 0.9), 12.0)
				else:
					var s := (u - 0.3) / 0.7
					draw_arc(t, 12.0 + 40.0 * s, 0.0, TAU, 28, Color(1, 0.95, 0.8, (1.0 - s) * 0.9), 5.0)
					for i in 6:
						var ang := TAU * i / 6.0 + _seed
						draw_line(t + Vector2(cos(ang), sin(ang) * 0.5) * 10.0, t + Vector2(cos(ang), sin(ang) * 0.5) * (22.0 + 30.0 * s), Color(col.r, col.g, col.b, 1.0 - s), 3.0)
		"shock":
			for k in 3:
				var s := clampf(u * 1.4 - k * 0.15, 0.0, 1.0)
				draw_arc(_from, 14.0 + 120.0 * s, 0.0, TAU, 36, Color(col.r, col.g, col.b, (1.0 - s) * 0.9), 6.0 * (1.0 - s) + 1.0)
		"quake":
			var s := u
			for k in 4:
				var ss := clampf(u * 1.3 - k * 0.12, 0.0, 1.0)
				draw_arc(_from, 18.0 + 150.0 * ss, 0.0, TAU, 40, Color(col.r, col.g, col.b, (1.0 - ss) * 0.9), 7.0 * (1.0 - ss) + 1.0)
			for i in 9:  # cracks racing out across the ground
				var ang := TAU * i / 9.0 + _seed
				var len := 130.0 * minf(1.0, u * 2.0)
				var mid := _from + Vector2(cos(ang), sin(ang) * 0.6) * len * 0.5 + Vector2(sin(i * 3.1) * 6.0, 0)
				draw_polyline(PackedVector2Array([_from, mid, _from + Vector2(cos(ang), sin(ang) * 0.6) * len]), Color(0.2, 0.12, 0.05, fade), 3.0)
			draw_circle(_from, 24.0 * (1.0 - s), Color(1, 0.8, 0.4, fade * 0.6))
		"arrows":
			if _to.is_empty():
				return
			var tgt: Vector2 = (_to[0] as Vector2) + chest
			for i in _count:
				var off := (float(i) - (_count - 1) / 2.0) * 9.0
				var perp := Vector2(-aim.y, aim.x) * off
				var fly := clampf((u - i * 0.08) / 0.55, 0.0, 1.0)
				var head := (c + perp).lerp(tgt + perp * 0.3, fly)
				var tail := head - aim * 26.0
				if fly < 1.0:
					draw_line(tail, head, Color(0.95, 0.9, 0.75, 1.0), 3.0)
					draw_line(head, head - aim * 7.0 + Vector2(-aim.y, aim.x) * 4.0, Color(0.95, 0.9, 0.75, 1.0), 2.0)
					draw_line(head, head - aim * 7.0 - Vector2(-aim.y, aim.x) * 4.0, Color(0.95, 0.9, 0.75, 1.0), 2.0)
					draw_line(tail - aim * 3.0, tail + aim * 4.0, Color(col.r, col.g, col.b, 0.9), 5.0)
				else:
					draw_circle(tgt, 10.0 * (1.0 - (u - 0.55) / 0.45) + 2.0, Color(1, 1, 1, 0.5 * (1.0 - u)))
		"rain":
			var pts: Array = _to if not _to.is_empty() else [_from]
			var rng := RandomNumberGenerator.new()
			for k in 26:
				rng.seed = int(_seed * 10.0) + k * 7919
				var centre: Vector2 = pts[k % pts.size()]
				var spot := centre + Vector2(rng.randf_range(-70, 70), rng.randf_range(-40, 40))
				var born := rng.randf_range(0.0, 0.5)
				var f := clampf((u - born) / 0.28, 0.0, 1.0)
				if f <= 0.0 or f >= 1.0:
					continue
				var head := spot + Vector2(0, -170.0 * (1.0 - f))
				draw_line(head + Vector2(-5, -26), head, Color(0.95, 0.9, 0.75, 1.0), 2.5)
				if f > 0.85:
					draw_circle(spot, 6.0, Color(1, 1, 1, 0.5))
		"flurry":
			if _to.is_empty():
				return
			var tgt2: Vector2 = (_to[0] as Vector2) + chest
			for i in 7:
				var born := i * 0.07
				var age := (u * _life) - born
				if age < 0.0 or age > 0.18:
					continue
				var ang := _seed + i * 2.4
				var p := tgt2 + Vector2(cos(ang), sin(ang)) * 12.0
				draw_circle(p, 9.0 * (1.0 - age / 0.18) + 3.0, Color(col.r, col.g, col.b, 0.9))
				draw_line(p - Vector2(cos(ang), sin(ang)) * 16.0, p + Vector2(cos(ang), sin(ang)) * 16.0, Color(1, 1, 1, 0.9), 3.0)
		"dragon":
			# A dragon of flame lunges out of the hero and bites the foe.
			var reach := 100.0 * sin(minf(1.0, u * 1.6) * PI / 2.0)
			var head2 := c + aim * reach
			for k in 8:
				var bp := c + aim * (reach * float(k) / 8.0) + Vector2(-aim.y, aim.x) * sin(_t * 18.0 + k) * 10.0
				draw_circle(bp, 14.0 - k * 1.2, Color(1.0, 0.45 + k * 0.05, 0.1, 0.6 * fade + 0.2))
			draw_circle(head2, 17.0, Color(1.0, 0.7, 0.2, fade))
			draw_circle(head2 + aim * 6.0 + Vector2(-aim.y, aim.x) * 5.0, 2.5, Color(1, 1, 1, fade))
			if u > 0.5:
				draw_circle(head2, 14.0 + 40.0 * (u - 0.5), Color(1.0, 0.5, 0.15, (1.0 - u) * 0.8))
		"stun":
			var head3 := _from + Vector2(0, -62)
			for i in 3:
				var ang := _t * 5.0 + TAU * i / 3.0
				var p := head3 + Vector2(cos(ang) * 16.0, sin(ang) * 6.0)
				_star(p, 4.0, Color(1.0, 0.9, 0.4, 0.95 if _life - _t > 0.3 else (_life - _t) / 0.3))


func _star(p: Vector2, r: float, col: Color) -> void:
	draw_colored_polygon(PackedVector2Array([p + Vector2(0, -r * 2.0), p + Vector2(r * 0.5, -r * 0.5), p + Vector2(r * 2.0, 0), p + Vector2(r * 0.5, r * 0.5),
		p + Vector2(0, r * 2.0), p + Vector2(-r * 0.5, r * 0.5), p + Vector2(-r * 2.0, 0), p + Vector2(-r * 0.5, -r * 0.5)]), col)


# --- Voxel flipbooks (tools/blender/voxel_fx2.py -> assets/rendered/fx), see SpellFx ----------
# Directional moves are rendered facing down-right ("_se") and up-right ("_ne"); the game
# mirrors them for the left. Without a sheet the code drawing is used.

func _sheet_frame(sheet_name: String, index: int, at: Vector2, flip := false) -> void:
	var tex := SpellFx._sheet(sheet_name)
	if tex == null:
		return
	var big := sheet_name in SpellFx.BIG_FX
	var fs := 512 if big else 256
	var anchor := Vector2(256, 296) if big else Vector2(128, 196)
	var sfs := roundi(fs * SpellFx.fx_scale(sheet_name))  # frame size in sheet pixels (ART_SCALE)
	var frames := maxi(1, tex.get_width() / sfs)
	draw_set_transform(at, 0.0, Vector2(-1.0 if flip else 1.0, 1.0))
	draw_texture_rect_region(tex, Rect2(-anchor / 2.0, Vector2(fs, fs) / 2.0), Rect2(clampi(index, 0, frames - 1) * sfs, 0, sfs, sfs))
	draw_set_transform(Vector2.ZERO)


func _draw_sheets(u: float) -> bool:
	var sheet := _kind
	var at := _from
	var flip := false
	match _kind:
		"sweep", "thrust", "dragon":
			var aim := _aim()
			sheet = "%s_%s" % [_kind, "ne" if aim.y < 0.0 else "se"]
			flip = aim.x < 0.0
		"whirl", "storm", "shock", "quake", "stun":
			pass
		"slam", "rain", "flurry":
			if _to.is_empty():
				return false
		_:
			return false
	var tex := SpellFx._sheet(sheet)
	if tex == null:
		return false
	var n := maxi(1, tex.get_width() / (512 if sheet in SpellFx.BIG_FX else 256))
	var idx := int(u * n)
	if _kind in ["slam", "rain", "flurry"]:
		for t: Vector2 in _to:
			_sheet_frame(sheet, idx, t)
	elif _kind == "stun":
		_sheet_frame(sheet, int(_t * 8.0) % n, at, false)
	else:
		_sheet_frame(sheet, idx, at, flip)
	return true
