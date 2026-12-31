class_name SpellFx
extends Node2D
## A short spell effect drawn in world space: a fireball flying, a lightning strike, a pillar
## of flame, lightning leaping between foes, a teleport flash.
##   SpellFx.spawn(world_node, "bolt", from_pos, [to_pos...], Color(...))

const LIFE := {
	"bolt": 0.75, "lich_bolt": 0.75, "venom_bolt": 0.75, "void_hex_bolt": 0.78,
	"corrupted_bolt": 0.72, "crimson_hex_bolt": 0.78,
	"strike": 0.4, "pillar": 0.6, "chain": 0.6, "flash": 0.6, "heal": 1.2,
	"wave": 0.6, "nova": 0.7, "smoke_puff": 0.8,
	"void_telegraph": 1.4, "void_nova": 0.95, "cursed_mire": 6.0,
	"crimson_slash_telegraph": 0.75, "crimson_wide_slash": 0.55,
	"crimson_lunge_telegraph": 0.55, "crimson_pounce": 0.52,
	"crimson_bite": 0.42, "crimson_afterimage": 0.38, "crimson_frenzy_aura": 0.85,
}
## Kinds that last as long as the spell does: the last number in `to` is how long.
const LASTING := ["bubble", "cloud", "wall", "void_telegraph", "cursed_mire", "crimson_slash_telegraph", "crimson_lunge_telegraph"]
## Ground-level AoE rings and hazard pools drawn underfoot (z_index = 2).
const GROUND_FX := ["void_telegraph", "cursed_mire", "crimson_slash_telegraph", "crimson_lunge_telegraph"]
## Screen semi-axes (px) of a 1-cell Euclidean circle in 64x32 isometric projection (32*sqrt(2), 16*sqrt(2)).
const ISO_CELL_RX := 45.254834
const ISO_CELL_RY := 22.627417

## The spells of 2026-12-31 have pictures only in the 3D world (CombatFx.SHOWS); without it an old one stands for them.
const FLAT := {"lash": "pillar", "gas": "cloud", "frost_wave": "wave", "cure": "heal", "blink": "flash"}

static func spawn(parent: Node, kind: String, from: Vector2, to: Array, color: Color) -> SpellFx:
	if parent == null or FloatingText.muted:
		return null
	if CombatFx.cast(kind, from, to, color):
		return null
	if FLAT.has(kind):
		if kind == "gas":
			from = to[0]
			to = [to[-1]]
		elif kind == "frost_wave":
			to = [3.0]
		elif kind == "blink":
			from = to[0]
			to = []
		elif kind == "lash":
			to = to.filter(func(at: Variant) -> bool: return at is Vector2)
		kind = FLAT[kind]
	from.y -= Walker.lift_at(parent, from)
	to = to.map(func(at: Variant) -> Variant: return (at as Vector2) - Vector2(0.0, Walker.lift_at(parent, at)) if at is Vector2 else at)
	var f := SpellFx.new()
	# Anchor the node at `from` and keep all draw geometry local around Vector2.ZERO so polygons
	# keep full float32 precision even in deep dungeons millions of pixels from world origin!
	f.position = from
	f.z_index = 2 if kind in GROUND_FX else 70
	f.texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS
	f._kind = kind
	f._from = Vector2.ZERO
	var local_to: Array = []
	local_to.resize(to.size())
	for i in to.size():
		var item: Variant = to[i]
		local_to[i] = (item as Vector2) - from if item is Vector2 else item
	f._to = local_to
	f._color = color
	f._life = float(LIFE.get(kind, 0.5))
	if kind in LASTING and not to.is_empty() and (to[to.size() - 1] is float or to[to.size() - 1] is int):
		f._life = float(to[to.size() - 1])
	f._seed = randf() * 100.0
	parent.add_child(f)
	return f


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
		"lich_bolt", "venom_bolt", "corrupted_bolt", "crimson_hex_bolt":
			_draw_colored_bolt(u, chest)
		"void_hex_bolt":
			_draw_void_hex_bolt(u, chest)
		"void_telegraph":
			_draw_void_telegraph(u)
		"void_nova":
			_draw_void_nova(u)
		"cursed_mire":
			_draw_cursed_mire(u)
		"crimson_slash_telegraph":
			_draw_crimson_slash_telegraph(u)
		"crimson_wide_slash":
			_draw_crimson_wide_slash(u)
		"crimson_lunge_telegraph":
			_draw_crimson_lunge_telegraph(u)
		"crimson_pounce":
			_draw_crimson_pounce(u)
		"crimson_bite":
			_draw_crimson_bite(u)
		"crimson_afterimage":
			_draw_crimson_afterimage(u)
		"crimson_frenzy_aura":
			_draw_crimson_frenzy_aura(u)
		"smoke_puff":
			# A fizzled spell: a few dark grey puffs rising from the caster's hands, thinning out.
			for i in 6:
				var ang := _seed + i * 2.1
				var rise := u * (22.0 + 6.0 * (i % 3))
				var p := _from + Vector2(-18, -30) + Vector2(sin(ang) * 7.0 * (0.4 + u), -rise)
				var g := 0.1 + 0.03 * i
				draw_circle(p, 5.0 + 6.0 * u + (i % 2) * 2.0, Color(g, g, g, fade * 0.7))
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
				var base: Vector2 = _to[j]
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


func _draw_void_hex_bolt(u: float, chest: Vector2) -> void:
	if _to.is_empty():
		return
	var a: Vector2 = _from + Vector2(0, -84)
	var b: Vector2 = (_to[0] as Vector2) + chest
	var fly := minf(1.0, u / 0.58)
	var p := a.lerp(b, fly)
	if fly < 1.0:
		# Glowing white halo streak + trailing dark void smoke puffs.
		var tail_start := a.lerp(b, maxf(0.0, fly - 0.38))
		draw_line(tail_start, p, Color(0.03, 0.03, 0.04, 0.82), 11.0, true)
		draw_line(tail_start, p, Color(1.0, 1.0, 1.0, 0.92), 4.0, true)
		for i in 11:
			var back := clampf(fly - i * 0.04, 0.0, 1.0)
			var sway := Vector2(sin(_t * 34.0 + i * 1.1 + _seed) * 4.0, cos(_t * 28.0 + i * 0.9 + _seed) * 3.0)
			var tp := a.lerp(b, back) + sway
			var alpha := 0.78 - i * 0.065
			draw_circle(tp, 10.5 - i * 0.72, Color(0.02, 0.02, 0.03, alpha * 0.75))
			if i % 2 == 0:
				draw_circle(tp, 4.2 - i * 0.3, Color(1.0, 1.0, 1.0, alpha * 0.8))
		var flick := 1.0 + 0.14 * sin(_t * 46.0)
		draw_circle(p, 18.0 * flick, Color(1.0, 1.0, 1.0, 0.32))
		draw_circle(p, 12.0 * flick, Color(1.0, 1.0, 1.0, 0.96))
		draw_circle(p, 7.6 * flick, Color(0.02, 0.02, 0.03, 1.0))
		draw_circle(p, 2.5, Color(1.0, 1.0, 1.0, 0.98))
		# Spinning monochrome diamond shards orbiting the void core.
		for k in 4:
			var ang := _t * 11.0 + k * (TAU / 4.0) + _seed
			var sp := p + Vector2(cos(ang), sin(ang) * 0.85) * (13.0 + 3.0 * sin(_t * 22.0 + k))
			if k % 2 == 0:
				draw_colored_polygon(_diamond(sp, 5.0, 3.0, ang), Color(1.0, 1.0, 1.0, 0.95))
				draw_colored_polygon(_diamond(sp, 2.5, 1.5, ang), Color(0.02, 0.02, 0.03, 1.0))
			else:
				draw_colored_polygon(_diamond(sp, 5.2, 3.2, ang), Color(0.02, 0.02, 0.03, 0.95))
				draw_polyline(_diamond(sp, 5.2, 3.2, ang), Color(1.0, 1.0, 1.0, 0.9), 1.2, true)
	else:
		var burst := (u - 0.58) / 0.42
		var alpha := 1.0 - burst
		draw_circle(b, 14.0 + 34.0 * burst, Color(0.02, 0.02, 0.03, alpha * 0.82))
		draw_arc(b, 14.0 + 34.0 * burst, 0.0, TAU, 36, Color(1.0, 1.0, 1.0, alpha * 0.96), 3.0)
		draw_circle(b, 6.0 + 14.0 * burst, Color(1.0, 1.0, 1.0, alpha * 0.9))
		for i in 8:
			var ang := TAU * i / 8.0 + _seed + burst * 1.4
			var sp := b + Vector2(cos(ang), sin(ang) * 0.75) * (10.0 + 40.0 * burst)
			var col := Color(1.0, 1.0, 1.0, alpha) if i % 2 == 0 else Color(0.02, 0.02, 0.03, alpha)
			draw_colored_polygon(_diamond(sp, 5.5 * alpha + 1.0, 3.0 * alpha + 0.6, ang), col)


func _draw_void_telegraph(u: float) -> void:
	var radius_cells := float(_to[0]) if not _to.is_empty() else 4.0
	var rx := radius_cells * ISO_CELL_RX
	var ry := radius_cells * ISO_CELL_RY
	var pulse := 0.72 + 0.28 * sin(_t * (10.0 + 18.0 * u))
	var flash := 1.0 if u > 0.85 else pulse
	# Subtle void shading across the danger zone.
	draw_colored_polygon(_oval(_from, rx, ry, 40), Color(0.02, 0.02, 0.03, 0.14 + 0.18 * u))
	# Outer obsidian shadow ring + crisp pulsing lunar-white perimeter ring.
	draw_polyline(_iso_ring(_from, rx + 2.5, ry + 1.25, 56), Color(0.02, 0.02, 0.03, 0.88), 6.0, true)
	draw_polyline(_iso_ring(_from, rx, ry, 56), Color(1.0, 1.0, 1.0, 0.95 * flash), 2.6, true)
	# Expanding countdown ring that reaches the outer rim right at detonation (u == 1).
	var fill_rx := maxf(4.0, rx * u)
	var fill_ry := maxf(2.0, ry * u)
	draw_polyline(_iso_ring(_from, fill_rx, fill_ry, 48), Color(0.02, 0.02, 0.03, 0.65), 4.2, true)
	draw_polyline(_iso_ring(_from, fill_rx, fill_ry, 48), Color(1.0, 1.0, 1.0, 0.78 * flash), 1.8, true)
	# Rotating arcane hexagram inside the telegraph circle.
	var rot := _t * 0.9 + _seed
	for tri in 2:
		var pts := PackedVector2Array()
		var base_ang := rot + tri * PI / 3.0
		for v in 4:
			var a := base_ang + (v % 3) * (TAU / 3.0)
			pts.append(_from + Vector2(cos(a) * rx * 0.76, sin(a) * ry * 0.76))
		draw_polyline(pts, Color(0.02, 0.02, 0.03, 0.55), 3.2, true)
		draw_polyline(pts, Color(1.0, 1.0, 1.0, 0.52 * flash), 1.4, true)
	# Radial perimeter tick marks and monochrome diamond sigils.
	for i in 16:
		var a := TAU * i / 16.0
		var outer := _from + Vector2(cos(a) * rx, sin(a) * ry)
		var inset := 0.86 if i % 2 == 0 else 0.92
		var inner := _from + Vector2(cos(a) * rx * inset, sin(a) * ry * inset)
		draw_line(outer, inner, Color(0.02, 0.02, 0.03, 0.85), 3.5, true)
		draw_line(outer, inner, Color(1.0, 1.0, 1.0, 0.92 * flash), 1.6, true)
	for i in 8:
		var a := TAU * i / 8.0 - _t * 0.65
		var p := _from + Vector2(cos(a) * rx, sin(a) * ry)
		draw_colored_polygon(_diamond(p, 5.5, 3.0, a), Color(0.02, 0.02, 0.03, 0.9))
		draw_colored_polygon(_diamond(p, 3.2, 1.8, a), Color(1.0, 1.0, 1.0, 0.95 * flash))


func _draw_void_nova(u: float) -> void:
	var radius_cells := float(_to[0]) if not _to.is_empty() else 4.5
	var fade := clampf(1.0 - u, 0.0, 1.0)
	var expand := 1.0 - pow(1.0 - minf(1.0, u * 1.35), 2.4)
	var rx := maxf(8.0, radius_cells * ISO_CELL_RX * expand)
	var ry := maxf(4.0, radius_cells * ISO_CELL_RY * expand)
	# Central black void crater + early blinding white flash.
	draw_colored_polygon(_oval(_from, rx * 0.42, ry * 0.42, 32), Color(0.02, 0.02, 0.03, fade * 0.65))
	if u < 0.35:
		var f0 := 1.0 - u / 0.35
		draw_colored_polygon(_oval(_from, rx * 0.32, ry * 0.32, 28), Color(1.0, 1.0, 1.0, f0 * 0.88))
	# Thick jet-black shockwave edged in blinding lunar-white runes.
	var wave_w := 16.0 * (1.0 - u * 0.45)
	draw_polyline(_iso_ring(_from, rx, ry, 64), Color(0.02, 0.02, 0.03, fade * 0.94), wave_w, true)
	draw_polyline(_iso_ring(_from, rx + wave_w * 0.38, ry + wave_w * 0.19, 64), Color(1.0, 1.0, 1.0, fade * 0.98), 3.2, true)
	draw_polyline(_iso_ring(_from, maxf(4.0, rx - wave_w * 0.38), maxf(2.0, ry - wave_w * 0.19), 64), Color(1.0, 1.0, 1.0, fade * 0.72), 1.8, true)
	# Radiating white-and-black lightning tendrils.
	for i in 10:
		var ang := TAU * i / 10.0 + _seed + u * 0.25
		var p0 := _from + Vector2(cos(ang) * rx * 0.24, sin(ang) * ry * 0.24)
		var p1 := _from + Vector2(cos(ang) * rx * 1.06, sin(ang) * ry * 1.06)
		_zigzag(p0, p1, 5.2 * fade + 1.2, Color(0.02, 0.02, 0.03, fade * 0.9))
		_zigzag(p0, p1, 2.2 * fade + 0.6, Color(1.0, 1.0, 1.0, fade * 0.95))
	# Monochrome runes and trailing dark smoke motes along the expanding rim.
	for i in 16:
		var ang := TAU * i / 16.0 + _seed + u * 0.9
		var rim := _from + Vector2(cos(ang) * rx, sin(ang) * ry)
		var smoke := _from + Vector2(cos(ang) * rx * 0.86, sin(ang) * ry * 0.86 - 10.0 * u)
		draw_circle(smoke, 7.5 * fade + 2.0, Color(0.03, 0.03, 0.05, fade * 0.58))
		draw_colored_polygon(_diamond(rim, 6.5 * fade + 1.5, 3.8 * fade + 0.9, ang), Color(1.0, 1.0, 1.0, fade * 0.95))
		draw_colored_polygon(_diamond(rim, 3.2 * fade + 0.8, 1.8 * fade + 0.4, ang), Color(0.02, 0.02, 0.03, fade * 0.95))


func _draw_cursed_mire(u: float) -> void:
	var radius_cells := float(_to[0]) if not _to.is_empty() else 3.5
	var rx := radius_cells * ISO_CELL_RX
	var ry := radius_cells * ISO_CELL_RY
	var env := clampf(_t / 0.35, 0.0, 1.0) * clampf((_life - _t) / 0.9, 0.0, 1.0)
	var pulse := 0.72 + 0.28 * sin(_t * 4.5)
	# Swirling pitch-black void mire pool with organic outer sludge lobes.
	draw_colored_polygon(_oval(_from, rx, ry, 44), Color(0.02, 0.02, 0.03, 0.62 * env))
	draw_colored_polygon(_oval(_from, rx * 0.74, ry * 0.74, 36), Color(0.01, 0.01, 0.02, 0.72 * env))
	for k in 6:
		var ang := _seed + k * (TAU / 6.0) + _t * 0.35
		var lobe := _from + Vector2(cos(ang) * rx * 0.78, sin(ang) * ry * 0.78)
		draw_colored_polygon(_oval(lobe, rx * 0.24, ry * 0.24, 16), Color(0.02, 0.02, 0.03, 0.52 * env))
	# Pulsing stark white arcane hex runes & concentric rings.
	draw_polyline(_iso_ring(_from, rx, ry, 52), Color(1.0, 1.0, 1.0, 0.85 * pulse * env), 2.4, true)
	draw_polyline(_iso_ring(_from, rx * 0.62, ry * 0.62, 40), Color(1.0, 1.0, 1.0, 0.52 * pulse * env), 1.5, true)
	var rot := -_t * 0.5 + _seed
	for tri in 2:
		var pts := PackedVector2Array()
		var base_ang := rot + tri * PI / 3.0
		for v in 4:
			var a := base_ang + (v % 3) * (TAU / 3.0)
			pts.append(_from + Vector2(cos(a) * rx * 0.86, sin(a) * ry * 0.86))
		draw_polyline(pts, Color(1.0, 1.0, 1.0, 0.56 * pulse * env), 1.6, true)
	# Bubbling black void smoke + crisp white bubble rims cycling across the mire.
	for i in 10:
		var phase := fposmod(_t * 0.85 + float(i) * 0.37 + _seed * 0.13, 1.0)
		var ba := _seed * 1.7 + float(i) * 2.39996
		var dist_f := 0.18 + 0.68 * fposmod(float(i) * 0.61803 + floorf(_t * 0.85 + float(i) * 0.37) * 0.29, 1.0)
		var bp := _from + Vector2(cos(ba) * rx * dist_f, sin(ba) * ry * dist_f - phase * 10.0)
		var br := 3.0 + 7.0 * sin(phase * PI)
		var balpha := sin(phase * PI) * env
		draw_circle(bp, br, Color(0.02, 0.02, 0.03, 0.85 * balpha))
		draw_arc(bp, br, 0.0, TAU, 16, Color(1.0, 1.0, 1.0, 0.85 * balpha), 1.3)
	# Rising stark white wisps drifting up out of the mire.
	for i in 8:
		var wphase := fposmod(_t * 0.72 + float(i) * 0.29 + _seed * 0.07, 1.0)
		var wa := _seed + float(i) * (TAU / 8.0) + wphase * 0.8
		var wr := 0.28 + 0.54 * fposmod(float(i) * 0.43, 1.0)
		var wp := _from + Vector2(cos(wa) * rx * wr + sin(_t * 5.0 + i) * 5.0, sin(wa) * ry * wr - wphase * 34.0)
		var walpha := sin(wphase * PI) * env
		draw_colored_polygon(_diamond(wp, 3.2, 5.2, 0.0), Color(1.0, 1.0, 1.0, 0.9 * walpha))
		draw_circle(wp + Vector2(0, 4.0), 3.0, Color(0.02, 0.02, 0.03, 0.5 * walpha))
	# Occasional brief white-and-black micro-lightning crackles across the mire surface.
	if sin(_t * 17.0 + _seed) > 0.72:
		var la := _seed + floorf(_t * 6.0) * 1.9
		var lp0 := _from + Vector2(cos(la) * rx * 0.65, sin(la) * ry * 0.65)
		var lp1 := _from + Vector2(cos(la + 2.3) * rx * 0.65, sin(la + 2.3) * ry * 0.65)
		_zigzag(lp0, lp1, 3.6, Color(0.02, 0.02, 0.03, 0.8 * env))
		_zigzag(lp0, lp1, 1.5, Color(1.0, 1.0, 1.0, 0.92 * env))


func _draw_crimson_slash_telegraph(u: float) -> void:
	var radius_cells := float(_to[0]) if not _to.is_empty() else 3.4
	var rx := radius_cells * ISO_CELL_RX
	var ry := radius_cells * ISO_CELL_RY
	var pulse := 0.72 + 0.28 * sin(_t * (14.0 + 20.0 * u))
	draw_colored_polygon(_oval(_from, rx, ry, 40), Color(0.45, 0.02, 0.05, 0.16 + 0.20 * u))
	draw_polyline(_iso_ring(_from, rx + 2.5, ry + 1.25, 52), Color(0.18, 0.01, 0.02, 0.85), 5.5, true)
	draw_polyline(_iso_ring(_from, rx, ry, 52), Color(1.0, 0.14, 0.20, 0.95 * pulse), 2.8, true)
	# Sweeping expanding crimson crescent filling toward the rim.
	var fill_rx := maxf(6.0, rx * u)
	var fill_ry := maxf(3.0, ry * u)
	draw_polyline(_iso_ring(_from, fill_rx, fill_ry, 44), Color(1.0, 0.34, 0.28, 0.82 * pulse), 2.4, true)
	# Dual opposing crescent arcs spinning around the telegraph rim.
	var rot := _t * 3.8 + _seed
	for side in 2:
		var pts := PackedVector2Array()
		var a0 := rot + float(side) * PI
		for k in 15:
			var a := a0 + (float(k) / 14.0) * 1.45
			pts.append(_from + Vector2(cos(a) * rx * 0.92, sin(a) * ry * 0.92))
		draw_polyline(pts, Color(1.0, 0.45, 0.38, 0.88 * pulse), 3.6, true)


func _draw_crimson_wide_slash(u: float) -> void:
	var radius_cells := float(_to[0]) if not _to.is_empty() else 3.4
	var base_ang := float(_to[1]) if _to.size() > 1 else 0.0
	var fade := clampf(1.0 - u, 0.0, 1.0)
	var sweep := minf(1.0, u * 1.9)
	var rx := radius_cells * ISO_CELL_RX * (0.78 + 0.28 * sweep)
	var ry := radius_cells * ISO_CELL_RY * (0.78 + 0.28 * sweep)
	var ctr := _from + Vector2(0.0, -26.0)
	# Huge blazing crimson double-arc sweeping claw ribbons!
	for arc_i in 2:
		var offset_a := base_ang + float(arc_i) * PI + u * 2.8
		var span := 4.4 * sweep
		for claw in 3:
			var r_scale := 0.80 + float(claw) * 0.11
			var pts := PackedVector2Array()
			for k in 24:
				var a := offset_a + (float(k) / 23.0 - 0.5) * span
				pts.append(ctr + Vector2(cos(a) * rx * r_scale, sin(a) * ry * r_scale))
			var col := Color(0.28, 0.01, 0.03, fade * 0.85) if claw == 0 else (Color(1.0, 0.12, 0.18, fade * 0.95) if claw == 1 else Color(1.0, 0.62, 0.54, fade * 0.92))
			draw_polyline(pts, col, (13.0 - float(claw) * 3.5) * (0.45 + 0.55 * fade), true)
	# Ground shock ring & flying crimson blood sparks.
	draw_polyline(_iso_ring(_from, rx * 0.95, ry * 0.95, 48), Color(1.0, 0.16, 0.22, fade * 0.72), 4.0 * fade + 1.0, true)
	for i in 12:
		var ang := TAU * float(i) / 12.0 + _seed + u * 1.4
		var p0 := ctr + Vector2(cos(ang) * rx * 0.55, sin(ang) * ry * 0.55)
		var p1 := ctr + Vector2(cos(ang) * rx * (0.95 + 0.22 * u), sin(ang) * ry * (0.95 + 0.22 * u))
		draw_line(p0, p1, Color(1.0, 0.30, 0.32, fade * 0.9), 2.2, true)


func _draw_crimson_lunge_telegraph(u: float) -> void:
	var target: Vector2 = _to[0] if (not _to.is_empty() and _to[0] is Vector2) else (_from + Vector2(96.0, 0.0))
	var d := target - _from
	var dlen := d.length()
	var dir := d / dlen if dlen > 1.0 else Vector2(1.0, 0.0)
	var dist := maxf(24.0, dlen)
	if dlen < 4.0:
		target = _from + dir * dist
	var perp := Vector2(-dir.y, dir.x)
	var half_w := 24.0
	var pulse := 0.70 + 0.30 * sin(_t * 24.0)
	# Crimson directional dash lane from boss toward hero (strictly convex quad in local space).
	var lane := PackedVector2Array([
		_from - perp * half_w, target - perp * (half_w * 0.85),
		target + perp * (half_w * 0.85), _from + perp * half_w,
	])
	draw_colored_polygon(lane, Color(0.65, 0.04, 0.08, 0.22 + 0.24 * u))
	draw_polyline(PackedVector2Array([lane[0], lane[1], lane[2], lane[3], lane[0]]), Color(1.0, 0.16, 0.22, 0.95 * pulse), 2.6, true)
	# Sweeping chevron progress indicator rushing down the lane.
	var tip := _from.lerp(target, clampf(u, 0.0, 1.0))
	var back := tip - dir * minf(26.0, dist * 0.35)
	draw_polyline(PackedVector2Array([back - perp * (half_w * 0.8), tip, back + perp * (half_w * 0.8)]), Color(1.0, 0.52, 0.48, 0.96), 4.0, true)


func _draw_crimson_pounce(u: float) -> void:
	var radius_cells := float(_to[0]) if not _to.is_empty() else 1.75
	var fade := clampf(1.0 - u, 0.0, 1.0)
	var expand := 0.35 + 0.85 * minf(1.0, u * 1.5)
	var rx := radius_cells * ISO_CELL_RX * expand
	var ry := radius_cells * ISO_CELL_RY * expand
	draw_colored_polygon(_oval(_from, rx * 0.65, ry * 0.65, 24), Color(0.42, 0.02, 0.05, fade * 0.55))
	draw_polyline(_iso_ring(_from, rx, ry, 40), Color(1.0, 0.14, 0.20, fade * 0.96), 8.0 * fade + 1.5, true)
	draw_polyline(_iso_ring(_from, rx * 0.72, ry * 0.72, 32), Color(1.0, 0.65, 0.58, fade * 0.85), 3.0 * fade + 1.0, true)
	for i in 8:
		var ang := TAU * float(i) / 8.0 + _seed
		var p := _from + Vector2(cos(ang) * rx * 0.8, sin(ang) * ry * 0.8 - 18.0 * u)
		draw_circle(p, 4.0 * fade + 1.0, Color(1.0, 0.22, 0.26, fade))


func _draw_crimson_bite(u: float) -> void:
	var fade := clampf(1.0 - u, 0.0, 1.0)
	var snap := sin(minf(1.0, u * 2.2) * PI * 0.5)
	var c := _from + Vector2(0.0, -32.0)
	var gap := lerpf(26.0, 3.0, snap)
	# Upper & lower crimson snapping fang arcs closing on the victim.
	for jaw: float in [-1.0, 1.0]:
		var pts := PackedVector2Array()
		for k in 9:
			var f := (float(k) / 8.0 - 0.5) * 2.0
			var x := f * 26.0
			var y: float = jaw * (gap + (1.0 - f * f) * 10.0)
			pts.append(c + Vector2(x, y))
		draw_polyline(pts, Color(0.25, 0.01, 0.03, fade * 0.9), 7.5 * fade + 1.5, true)
		draw_polyline(pts, Color(1.0, 0.18, 0.24, fade * 0.98), 3.5 * fade + 1.0, true)
		for f_i: float in [-12.0, 0.0, 12.0]:
			var base := c + Vector2(f_i, jaw * (gap + 5.0))
			var tip := c + Vector2(f_i * 0.85, jaw * maxf(1.0, gap - 9.0))
			draw_line(base, tip, Color(1.0, 0.78, 0.74, fade), 2.4, true)


func _draw_crimson_afterimage(u: float) -> void:
	var fade := clampf(1.0 - u, 0.0, 1.0)
	var prev: Vector2 = _to[0] if (not _to.is_empty() and _to[0] is Vector2) else _from
	var body := _from + Vector2(0.0, -34.0)
	var prev_body := prev + Vector2(0.0, -34.0)
	# Fading crimson spirit-ribbon ghost trail & gaunt horned silhouette.
	if prev_body.distance_to(body) > 2.0:
		for k in 3:
			var oy := float(k - 1) * 14.0
			var col := Color(1.0, 0.12, 0.20, fade * (0.58 - absf(float(k - 1)) * 0.14))
			draw_line(prev_body + Vector2(0.0, oy), body + Vector2(0.0, oy), col, (8.0 - absf(float(k - 1)) * 2.5) * fade + 1.0, true)
	draw_colored_polygon(_oval(body, 14.0 * (0.75 + 0.25 * fade), 28.0 * (0.8 + 0.2 * fade), 12), Color(0.85, 0.08, 0.16, fade * 0.44))
	draw_colored_polygon(_oval(body + Vector2(0.0, -6.0), 8.0, 16.0, 10), Color(1.0, 0.34, 0.36, fade * 0.38))


func _draw_crimson_frenzy_aura(u: float) -> void:
	var radius_cells := float(_to[0]) if not _to.is_empty() else 2.6
	var fade := clampf(1.0 - u, 0.0, 1.0)
	var rx := radius_cells * ISO_CELL_RX * (0.45 + 0.70 * u)
	var ry := radius_cells * ISO_CELL_RY * (0.45 + 0.70 * u)
	draw_polyline(_iso_ring(_from, rx, ry, 44), Color(1.0, 0.12, 0.20, fade * 0.85), 5.0 * fade + 1.0, true)
	draw_polyline(_iso_ring(_from, rx * 0.75, ry * 0.75, 36), Color(1.0, 0.46, 0.42, fade * 0.55), 2.2 * fade + 0.8, true)
	for i in 6:
		var a := TAU * float(i) / 6.0 + _seed + u * 1.8
		var p := _from + Vector2(cos(a) * rx * 0.55, sin(a) * ry * 0.55 - u * 48.0)
		draw_circle(p, 4.0 * fade + 1.0, Color(1.0, 0.20, 0.26, fade * 0.72))


func _iso_ring(c: Vector2, rx: float, ry: float, segments: int = 48) -> PackedVector2Array:
	var pts := PackedVector2Array()
	for i in range(segments + 1):
		var a := TAU * i / float(segments)
		pts.append(c + Vector2(cos(a) * rx, sin(a) * ry))
	return pts


func _diamond(c: Vector2, rx: float, ry: float, rot: float = 0.0) -> PackedVector2Array:
	var ca := cos(rot)
	var sa := sin(rot)
	var raw := [Vector2(rx, 0.0), Vector2(0.0, ry), Vector2(-rx, 0.0), Vector2(0.0, -ry)]
	var pts := PackedVector2Array()
	for v: Vector2 in raw:
		pts.append(c + Vector2(v.x * ca - v.y * sa, v.x * sa + v.y * ca))
	return pts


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


func _oval(c: Vector2, rx: float, ry: float, segments: int = 16) -> PackedVector2Array:
	var sr := maxf(rx, 1.0)
	var sy := maxf(ry, 1.0)
	var n := maxi(segments, 6)
	var pts := PackedVector2Array()
	pts.resize(n)
	for i in n:
		var a := TAU * float(i) / float(n)
		pts[i] = c + Vector2(cos(a) * sr, sin(a) * sy)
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
				_frame("wall", int(_t * 8.0 + j) % n, _to[j], Color(1, 1, 1, end))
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
