class_name TorchFlameFx
extends Node2D
## The flame of a held torch (the sheets draw only the stick): a 6-frame strip that flickers on its own clock, a few
## sparks rising off it and one soft glow, all unshaded so they stay bright at night. It always rises straight up
## (world up) from the rag head, whatever the facing or pose. The rag head's place per animation, direction and
## frame is data (data/torch_flame_anchors.json, tools/torch_flame_anchors.py); the strip and tuning are in
## data/torch_flame.json. Three draw calls: flame, glow, sparks. The light is the hero's own torch light.

static var enabled := true  # the player's switch (and data "enabled")
static var _anchors: Dictionary = {}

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


static func anchors() -> Dictionary:
	if _anchors.is_empty():
		_anchors = GameData.load_json("res://data/torch_flame_anchors.json")
	return _anchors


## The rag head's place (world pixels from the sprite origin) in frame `frame` of the game animation `anim`
## ("walk_se", "lead_in_cast_se") for the torch sheet `layer`; Vector2.INF when the sheet has no such clip.
static func anchor_at(layer: String, anim: String, frame: int, weapon: String = "", offhand: String = "") -> Vector2:
	var cut := anim.rfind("_")
	var row := HeroSprites.DIR_NAMES.find(anim.substr(cut + 1))
	if cut < 0 or row < 0:
		return Vector2.INF
	var game_anim := anim.left(cut)
	if game_anim.begins_with("lead_"):
		game_anim = game_anim.trim_prefix("lead_in_").trim_prefix("lead_out_")
		frame = 0
	var m := SpellAura._sheet(layer)
	if m.is_empty():
		return Vector2.INF
	var src := HeroSprites._source(m, game_anim, weapon if weapon != "" else layer, "", offhand)
	var sheet: Dictionary = (anchors().get("layers", {}) as Dictionary).get(layer, {})
	if src == "" or not sheet.has(src):
		return Vector2.INF
	var frames: Array = sheet[src][row]
	if frames.is_empty():
		return Vector2.INF
	# (the data holds the clip as the newest art draws it: with another frame count the same moment of the cycle is taken)
	var drawn := ((m["anims"][src] as Array)[row] as Array).size()
	var i := frame if drawn == frames.size() or drawn <= 0 else frame * frames.size() / drawn
	var p: Array = frames[clampi(i, 0, frames.size() - 1)]
	return Vector2(float(p[0]), float(p[1]))


func step(delta: float) -> void:
	_t += delta
	var sprite := _hero._sprite
	var layer := _hero._offhand_layer()
	var shown := false
	if enabled and bool(_cfg.get("enabled", true)) and sprite != null and layer.ends_with("torch") and Gear.is_torch(String(_hero.equipment.get("offhand", ""))) \
			and not _hero.is_mounted() and is_zero_approx(sprite.rotation) and not String(sprite.animation).begins_with("die"):
		var at := anchor_at(layer, String(sprite.animation), sprite.frame, _hero._weapon_layer(), layer)
		if at != Vector2.INF:
			position = sprite.position + at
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
