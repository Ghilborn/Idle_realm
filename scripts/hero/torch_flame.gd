class_name TorchFlameFx
extends Node2D
## The flame of a held torch (the model is only the stick): a 6-frame strip that flickers on its own clock, a few
## sparks rising off it and one soft glow, all unshaded so they stay bright at night. It always rises straight up
## (world up) from the rag head of the torch in the 3D figure's hand, whatever the facing or pose; the strip and tuning
## are in data/torch_flame.json. Three draw calls: flame, glow, sparks. The light is the hero's own torch light.
## (With the 3D view the torch burns there: Actor3D.)

static var enabled := true  # the player's switch (and data "enabled")
const HEAD := Vector2(14, -62)  # the rag head's place with no 3D figure to ask (no screen)

var _hero: Hero
var _cfg: Dictionary
var _flame: Sprite2D
var _glow: Sprite2D
var _sparks: Node2D
var _t := 0.0
var _flicker := 1.0


func setup(hero: Hero) -> void:
	_hero = hero
	_cfg = GameData.load_json("res://data/torch_flame.json")
	z_index = 0
	_flame = Sprite2D.new()
	_flame.texture = load(String(_cfg["strip"])) as Texture2D
	_flame.hframes = int(_cfg["frames"])
	_flame.centered = false
	var base := _cfg["base"] as Array
	_flame.offset = -Vector2(float(base[0]), float(base[1]))
	_flame.scale = Vector2.ONE * float(_cfg["px_world"])
	_flame.material = SpellAura._unshaded(CanvasItemMaterial.BLEND_MODE_MIX)
	_glow = Sprite2D.new()
	_glow.texture = SpellAura._soft()
	_glow.modulate = Color(String(_cfg["glow_color"]), float(_cfg["glow_alpha"]))
	_glow.scale = Vector2.ONE * float(_cfg["glow_radius"]) * 2.0 / 64.0
	_glow.position = Vector2(0, -4.0)
	_glow.material = SpellAura._unshaded(CanvasItemMaterial.BLEND_MODE_ADD)
	_sparks = Node2D.new()
	_sparks.material = SpellAura._unshaded(CanvasItemMaterial.BLEND_MODE_ADD)
	_sparks.draw.connect(_draw_sparks)
	add_child(_glow)
	add_child(_flame)
	add_child(_sparks)
	visible = false


func step(delta: float) -> void:
	_t += delta
	var sprite := _hero._sprite
	var shown := false
	if enabled and _hero._world.draws and bool(_cfg.get("enabled", true)) and sprite != null and Gear.is_torch(String(_hero.equipment.get("offhand", ""))) \
			and not _hero._held_tool in ["fishing_rod", "none"] and not _hero.is_mounted() and is_zero_approx(sprite.rotation) and not String(sprite.animation).begins_with("die"):
		var at := _hero._hero3d.held_point(false, true) if _hero._hero3d != null else sprite.position + HEAD
		if at != Vector2.INF:
			position = at
			shown = true
	visible = shown
	if not shown:
		return
	var n := int(_cfg["frames"])
	_flame.frame = int(_t * float(_cfg["fps"])) % n
	_flicker = 1.0 + float(_cfg["glow_flicker"]) * sin(_t * 17.0) * sin(_t * 7.3 + 1.0)
	_glow.modulate.a = float(_cfg["glow_alpha"]) * _flicker
	_sparks.queue_redraw()


func _process(delta: float) -> void:
	step(delta)


## Sparks rising straight up from the flame's heart: each one loops over spark_seconds, fading as it climbs.
func _draw_sparks() -> void:
	var n := int(_cfg["sparks"])
	var life := float(_cfg["spark_seconds"])
	var size := float(_cfg["spark_size"])
	for i in n:
		var age := fposmod(_t / life + float(i) / n, 1.0)
		var seed := float(i) * 2.399 + floorf(_t / life + float(i) / n) * 1.7
		var x := sin(seed) * 2.2 + sin(age * 5.0 + seed) * float(_cfg["spark_sway"]) * age
		var y := -float(_cfg["spark_start"]) - age * float(_cfg["spark_rise"])
		var s := size * (1.0 if age < 0.6 else 0.6)
		_sparks.draw_rect(Rect2(Vector2(x, y) - Vector2(s, s) * 0.5, Vector2(s, s)), Color(1.0, lerpf(0.85, 0.35, age), lerpf(0.4, 0.1, age), 1.0 - age * age))
