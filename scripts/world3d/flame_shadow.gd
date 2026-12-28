class_name FlameShadow
extends RefCounted
## The shadow somebody throws on the ground from the strongest flame near them: their own outline, arms, legs and what they hold, moving as they
## move (owner, 2026-12-27). LightGrid gives everybody else a soft one; the nearest MOST have this instead.

const MOST := 8  # the hero and the nearest seven
const HAND := 0.75  # units: a flame nearer than this is the one they carry
const LEAST := 0.10  # the share of the light that must come from the flame
const LONGEST := 3.4  # units a shadow reaches at most
const STEEP := 0.45  # a flame counts as at least so much higher than their head, or its shadows had no end
const IN := 0.25  # seconds to come and go
const BODY := preload("res://shaders/world3d/flame_shadow.gdshader")
const CARD := preload("res://shaders/world3d/flame_shadow_card.gdshader")

var _of: Actor3D
var _mats := {}  # MeshInstance3D -> ShaderMaterial
var _flame := {}  # what it was reckoned from last
var _shown := 0.0


func _init(of: Actor3D) -> void:
	_of = of


## The lamp that lights this place most, {} when none does enough against `other`, the light of the sky.
static func strongest(grid: LightGrid, at: Vector2, other: float) -> Dictionary:
	var best := {}
	var most := 0.0
	var all := other
	for l: Dictionary in grid.lamps():
		var d := at.distance_to(l.at)
		if d >= float(l.reach) or d < HAND:
			continue
		var k := d / float(l.reach)
		var c: Vector3 = l.colour
		var here := (c.x + c.y + c.z) / 3.0 * (1.0 - k * k) * (1.0 - k * k) * exp(-d / (float(l.flame) * 1.10))
		all += here
		if here > most and not _shut(grid, l.at, at):
			most = here
			best = l
	return best if most > LEAST * all else {}


static func _shut(grid: LightGrid, from: Vector2, to: Vector2) -> bool:
	var steps := int(from.distance_to(to) / 0.3)
	for i in range(2, steps - 1):
		if grid.wall_at(from.lerp(to, float(i) / steps)):
			return true
	return false


## How high the flame counts so that the shadow of somebody `tall` at `far` from it ends within LONGEST.
static func height_of(tall: float, far: float, high: float) -> float:
	return maxf(high, tall * (1.0 + maxf(STEEP, far / LONGEST)))


## Lays the shadow anew; `l`: a lamp of LightGrid or {}. False when there is none to be seen.
func step(delta: float, l: Dictionary, ground: Vector3) -> bool:
	if not l.is_empty():
		_flame = l
	_shown = move_toward(_shown, 0.0 if l.is_empty() else 1.0, delta / IN)
	if _shown <= 0.0 or _flame.is_empty():
		clear()
		return false
	var tall := _of.bulk().y
	var at := _of.position
	var l_at: Vector2 = _flame.at
	var c: Vector3 = _flame.colour
	var far := l_at.distance_to(Vector2(at.x, at.z))
	var sway := Vector2(floorf(float(_flame.shake)) / 254.0, fposmod(float(_flame.shake), 1.0) / 0.99) * 2.0 - Vector2.ONE
	var from := l_at + sway * 0.05  # (the flame lives, so its shadows do)
	var wide := float(_flame.size)
	for gi in _of._lit:
		if not is_instance_valid(gi) or not gi is MeshInstance3D:
			continue
		var m: ShaderMaterial = _mats.get(gi)
		if m == null:
			m = ShaderMaterial.new()
			m.shader = CARD if _of.card != null else BODY
			_mats[gi] = m
			gi.material_overlay = m
			gi.extra_cull_margin = maxf(gi.extra_cull_margin, LONGEST + 1.5)
		if _of.card != null:
			var own := gi.material_override as ShaderMaterial
			m.set_shader_parameter("pic", own.get_shader_parameter("pic"))
			m.set_shader_parameter("part", own.get_shader_parameter("part"))
			var fold: Variant = gi.get_instance_shader_parameter("fold")
			m.set_shader_parameter("fold", 1.0 if fold == null else fold)
		m.set_shader_parameter("feet", at)
		m.set_shader_parameter("lean", ground)
		m.set_shader_parameter("flame", Vector3(from.x, from.y, height_of(tall, far, float(_flame.high))))
		m.set_shader_parameter("burn", Vector4((c.x + c.y + c.z) / 3.0 * float(_flame.lit), float(_flame.reach) * wide, float(_flame.flame) * wide, _shown))
		m.set_shader_parameter("tall", tall)
	return true


func clear() -> void:
	for gi: Variant in _mats:
		if is_instance_valid(gi):
			(gi as MeshInstance3D).material_overlay = null
	_mats.clear()
	_flame = {}
	_shown = 0.0
