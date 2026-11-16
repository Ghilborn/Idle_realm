class_name SpellFx
extends Node2D
## A short spell effect drawn in world space: a fireball flying, a lightning strike, a pillar
## of flame, lightning leaping between foes, a teleport flash.
##   SpellFx.spawn(world_node, "bolt", from_pos, [to_pos...], Color(...))

const LIFE := {"bolt": 0.75, "strike": 0.4, "pillar": 0.6, "chain": 0.6, "flash": 0.6}

static func spawn(parent: Node, kind: String, from: Vector2, to: Array, color: Color) -> void:
	if parent == null or FloatingText.muted:
		return
	var f := SpellFx.new()
	f.z_index = 70
	f._kind = kind
	f._from = from
	f._to = to
	f._color = color
	f._life = float(LIFE.get(kind, 0.5))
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
		"flash":
			var c := _from + chest
			for k in 3:
				draw_circle(c, (14.0 + 30.0 * u) * (1.0 + k * 0.35), Color(_color.r, _color.g, _color.b, fade * (0.4 - k * 0.1)))
			for i in 8:
				var ang := TAU * i / 8.0 + u * 3.0 + _seed
				draw_line(c + Vector2(cos(ang), sin(ang)) * 10.0, c + Vector2(cos(ang), sin(ang)) * (24.0 + 40.0 * u), Color(1, 1, 1, fade), 2.0)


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
