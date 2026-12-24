class_name SpellAura
extends Node2D
## The shimmer over the casting hand while a Spell Focus is held (brighter while a spell is spoken): the
## model carries no glow. It sits on the focus in the 3D figure's hand. Tuned in data/spell_aura.json.

const CHEST := Vector2(0, -40)  # its place with no 3D figure to ask (no screen)

var _hero: Hero
var _shine: Node2D  # the added (bright) part, over the mixed one
static var _soft_tex: Texture2D
var _cfg: Dictionary
var _t := 0.0
var behind := false  # facing away: the orb is in front of the hero, so it is drawn under the body
var strength := 0.0  # 0 hidden, else the alpha it is drawn at


func setup(hero: Hero) -> void:
	_hero = hero
	_cfg = GameData.load_json("res://data/spell_aura.json")
	material = _unshaded(CanvasItemMaterial.BLEND_MODE_MIX)
	_shine = Node2D.new()
	_shine.material = _unshaded(CanvasItemMaterial.BLEND_MODE_ADD)
	_shine.draw.connect(_draw_shine)
	add_child(_shine)
	Lighting.add(self, float(_cfg["light_radius"]), Color(String(_cfg["glow_color"])), Vector2.ZERO, 0.1, float(_cfg["light_energy"]))
	visible = false


static func _unshaded(blend: CanvasItemMaterial.BlendMode) -> CanvasItemMaterial:
	var mat := CanvasItemMaterial.new()
	mat.blend_mode = blend
	mat.light_mode = CanvasItemMaterial.LIGHT_MODE_UNSHADED
	return mat


## A soft round spot, white in the middle and clear at the rim (64 px across), shared.
static func _soft() -> Texture2D:
	if _soft_tex == null:
		var g := Gradient.new()
		g.offsets = PackedFloat32Array([0.0, 0.35, 0.7, 1.0])
		g.colors = PackedColorArray([Color(1, 1, 1, 1), Color(1, 1, 1, 0.75), Color(1, 1, 1, 0.22), Color(1, 1, 1, 0)])
		var t := GradientTexture2D.new()
		t.gradient = g
		t.fill = GradientTexture2D.FILL_RADIAL
		t.fill_from = Vector2(0.5, 0.5)
		t.fill_to = Vector2(1.0, 0.5)
		t.width = 64
		t.height = 64
		_soft_tex = t
	return _soft_tex


func step(delta: float) -> void:
	_t += delta
	strength = 0.0
	var sprite := _hero._sprite
	if sprite != null and _hero._held_tool == "" and Gear.weapon_base(String(_hero.equipment.get("weapon", ""))) == String(_cfg["weapon"]) \
			and not _hero.is_mounted() and is_zero_approx(sprite.rotation) and not String(sprite.animation).begins_with("die"):
		var at := _hero._hero3d.held_point(true, false) if _hero._hero3d != null else sprite.position + CHEST
		if at != Vector2.INF:
			position = at + Vector2(0, -float(_cfg["lift"]))
			strength = float(_cfg["alpha_idle"] if _hero._casting.is_empty() else _cfg["alpha_cast"])
	visible = strength > 0.0
	if visible:
		_layer()
		queue_redraw()
		_shine.queue_redraw()


func _process(delta: float) -> void:
	step(delta)


## Under the hero's figure when they face away, over it otherwise.
func _layer() -> void:
	behind = _hero.facing_name() in ["n", "nw", "ne"]
	var body: Node2D = _hero._hero3d if _hero._hero3d != null else _hero._sprite
	var parent := get_parent()
	if body.get_parent() != parent:
		return
	if behind and get_index() > body.get_index():
		parent.move_child(self, body.get_index())
	elif not behind and get_index() < body.get_index():
		parent.move_child(self, -1)


## The outer reach (halo, wave, sparks) is drawn in a little while casting or facing away.
func _outer() -> float:
	return float(_cfg["outer_trim"]) if behind or not _hero._casting.is_empty() else 1.0


func _size() -> float:
	var pulse := 1.0 + float(_cfg["pulse_amount"]) * sin(_t * float(_cfg["pulse_speed"]))
	return pulse * (1.0 if _hero._casting.is_empty() else float(_cfg["cast_scale"]))


static func _spot(on: CanvasItem, at: Vector2, r: float, col: Color) -> void:
	on.draw_texture_rect(_soft(), Rect2(at - Vector2(r, r), Vector2(r, r) * 2.0), false, col)


## Laid over the ground: the blue halo, the orb, its ring and a wave going out from it.
func _draw() -> void:
	var k := _size()
	var r := float(_cfg["radius"]) * k
	var col := Color(String(_cfg["color"]))
	_spot(self, Vector2.ZERO, float(_cfg["halo_radius"]) * k * _outer(), Color(col, strength * float(_cfg["halo_alpha"])))
	_spot(self, Vector2.ZERO, r * 1.5, Color(col, strength))
	draw_arc(Vector2.ZERO, r, 0.0, TAU, 32, Color(String(_cfg["glow_color"]), strength), float(_cfg["ring_width"]), true)
	var w := fposmod(_t / float(_cfg["wave_seconds"]), 1.0)
	draw_arc(Vector2.ZERO, lerpf(r, float(_cfg["halo_radius"]) * k * _outer(), w), 0.0, TAU, 40, Color(col, strength * (1.0 - w)), float(_cfg["wave_width"]), true)


## Added on top: the white-hot middle, the circling sparks and the ones rising off it.
func _draw_shine() -> void:
	var k := _size()
	var r := float(_cfg["radius"]) * k
	var glow := Color(String(_cfg["glow_color"]))
	var core := Color(String(_cfg["core_color"]))
	var size := float(_cfg["spark_size"])
	_spot(_shine, Vector2.ZERO, r * 1.7, Color(glow, strength * 0.7))
	_spot(_shine, Vector2.ZERO, r * 0.8, Color(core, strength))
	var n := int(_cfg["sparks"])
	var orbit := float(_cfg["spark_orbit"]) * k * _outer()
	for i in n:
		for tail in 3:
			var a := _t * float(_cfg["spark_speed"]) + TAU * i / n - tail * 0.2
			var p := Vector2(cos(a), sin(a) * 0.55) * orbit
			_spot(_shine, p, size * 2.0 * (1.0 - tail * 0.25), Color(core if tail == 0 else glow, strength * (1.0 - tail * 0.3)))
	var m := int(_cfg["risers"])
	for i in m:
		var age := fposmod(_t * 0.8 + float(i) / m, 1.0)
		var p := Vector2(sin(i * 2.4 + age * 4.0) * r, -age * float(_cfg["riser_height"]) * k * _outer())
		_spot(_shine, p, size * 1.8 * (1.0 - age * 0.5), Color(core, strength * (1.0 - age)))
