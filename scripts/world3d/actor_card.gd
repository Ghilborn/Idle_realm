class_name ActorCard
extends Node3D
## The body of a walker that has no 3D model: its 2D sprites as upright pictures that face the camera, which never turns
## (docs/plans/world_rebuild/GUIDE.md 5.6). It only reads the sprites: whatever the game shows on them, in whatever dye, is shown
## here in the same place of the screen. The origin of the card is where the walker's `visual` has its origin.

const APART := 0.01  # units between two pictures of one body, towards the camera
const SHADER := preload("res://shaders/world3d/card.gdshader")
const DYES := {"res://shaders/ore_tint.gdshader": 1, "res://shaders/corrupted_monster.gdshader": 2}
const DYE_WORDS := ["tint", "tint2", "on", "two_tone", "dark_tint", "accent_tint", "intensity"]

static var _quad: QuadMesh

var quads: Array[MeshInstance3D] = []
var _sprites: Array[Node2D] = []
var _seen: Array = []  # per sprite [texture, position, rotation, scale, material, colour]


func _init() -> void:
	rotation_degrees.y = 45.0  # upright and square to the camera


## The body pictures of a walker: every Sprite2D and AnimatedSprite2D right under `holder` but its shadow, in their order.
static func sprites_of(holder: Node) -> Array[Node2D]:
	var out: Array[Node2D] = []
	for n in holder.get_children():
		if (n is AnimatedSprite2D or n is Sprite2D) and n.name != &"Shadow":
			out.append(n)
	return out


func wear(sprites: Array[Node2D]) -> void:
	for q in quads:
		q.queue_free()
	quads.clear()
	_seen.clear()
	_sprites = sprites
	if _quad == null:
		_quad = QuadMesh.new()
		_quad.subdivide_depth = 1  # (the shader folds it at the feet)
	for i in sprites.size():
		var mi := MeshInstance3D.new()
		mi.mesh = _quad
		mi.extra_cull_margin = 1.5  # (folded, it reaches out of its flat box)
		mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		var m := ShaderMaterial.new()
		m.shader = SHADER
		mi.material_override = m
		add_child(mi)
		quads.append(mi)
		_seen.append([])


static func texture_of(sprite: Node2D) -> Texture2D:
	if sprite is Sprite2D:
		return (sprite as Sprite2D).texture
	var a := sprite as AnimatedSprite2D
	if a.sprite_frames == null or not a.sprite_frames.has_animation(a.animation) or a.frame >= a.sprite_frames.get_frame_count(a.animation):
		return null
	return a.sprite_frames.get_frame_texture(a.animation, a.frame)


## The frame's rectangle in the sprite's own pixels, without the empty margin that an AtlasTexture leaves out.
static func rect_of(sprite: Node2D, tex: Texture2D) -> Rect2:
	var size := tex.get_size()
	var at: Vector2 = sprite.get("offset")
	if sprite.get("centered"):
		at -= size / 2.0
	var atlas := tex as AtlasTexture
	if atlas != null:
		return Rect2(at + atlas.margin.position, atlas.region.size)
	return Rect2(at, size)


## Takes over what the sprites show now. `colour`: the walker's own modulate (a corpse fades with its alpha).
func follow(colour := Color.WHITE) -> void:
	for i in _sprites.size():
		var s := _sprites[i]
		if not is_instance_valid(s):
			quads[i].visible = false
			continue
		var tex := texture_of(s)
		quads[i].visible = tex != null
		if tex == null:
			continue
		var tone := s.modulate * s.self_modulate * colour
		var now := [tex, s.position, s.rotation, s.scale, s.material, tone]
		if now == _seen[i]:
			continue
		var m := quads[i].material_override as ShaderMaterial
		if _seen[i].is_empty() or _seen[i][0] != tex:
			var atlas := tex as AtlasTexture
			var sheet: Texture2D = atlas.atlas if atlas != null else tex
			var whole := sheet.get_size()
			var part := atlas.region if atlas != null else Rect2(Vector2.ZERO, whole)
			m.set_shader_parameter("pic", sheet)
			m.set_shader_parameter("part", Vector4(part.position.x / whole.x, part.position.y / whole.y, part.size.x / whole.x, part.size.y / whole.y))
		if _seen[i].is_empty() or _seen[i][4] != s.material:
			_dye(m, s.material as ShaderMaterial)
		if _seen[i].is_empty() or _seen[i][5] != tone:
			var plain := tone.srgb_to_linear()
			m.set_shader_parameter("tone", Vector3(plain.r, plain.g, plain.b))
			quads[i].set_instance_shader_parameter("gone", 1.0 - tone.a)
		var r := rect_of(s, tex)
		quads[i].transform = place(s.transform, r, APART * i)
		var top := s.position.y + r.position.y * s.scale.y
		quads[i].set_instance_shader_parameter("fold", clampf(-top / maxf(r.size.y * s.scale.y, 0.001), 0.0, 1.0) if s.rotation == 0.0 else 1.0)
		_seen[i] = now


## Where a unit square must stand to cover `r` (pixels of a sprite with the transform `t`) on the screen: a pixel sideways is
## 1 / PX units, a pixel up 1 / PX_UP, because the camera looks down on what stands upright.
static func place(t: Transform2D, r: Rect2, forward := 0.0) -> Transform3D:
	var mid := t * r.get_center()
	var x := t.x * r.size.x
	var y := t.y * r.size.y
	return Transform3D(Basis(Vector3(x.x / Iso3D.PX, -x.y / Iso3D.PX_UP, 0.0), Vector3(-y.x / Iso3D.PX, y.y / Iso3D.PX_UP, 0.0), Vector3.BACK),
		Vector3(mid.x / Iso3D.PX, -mid.y / Iso3D.PX_UP, forward))


func _dye(m: ShaderMaterial, from: ShaderMaterial) -> void:
	var how: int = DYES.get(from.shader.resource_path, 0) if from != null and from.shader != null else 0
	m.set_shader_parameter("dye", how)
	if how > 0:
		for word: String in DYE_WORDS:
			var v: Variant = from.get_shader_parameter(word)
			if v != null:
				m.set_shader_parameter(word, v)
