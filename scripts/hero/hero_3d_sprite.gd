class_name Hero3DSprite
extends Node2D
## Production 3D-in-2D isometric Hero renderer.
## Uses a single decoupled Skeleton3D + AnimationPlayer (anim_f.glb / anim_m.glb) inside a
## transparent orthographic SubViewport, dynamically mounting modular mix-and-match outfit
## slot meshes, hair, and BoneAttachment3D weapons/offhands with full PBR normal/ORM maps
## and per-slot selective dye tinting.

const LIT_SHADER := preload("res://shaders/hero3d_lit.gdshader")

## Runtime switches (changeable anytime with zero re-exporting).
static var default_resolution := 190

## Matches tools/blender/common.py: 64x32 ground diamond -> PX_PER_UNIT = 64 / sqrt(2),
## 128px virtual frame, feet at (64, 98) = 30px from bottom.
const VIRTUAL_FRAME := 128.0
const ANCHOR_FROM_BOTTOM := 30.0
const ORTHO_SIZE := VIRTUAL_FRAME / (64.0 / 1.41421356)  # 2.828427 world units

var _viewport: SubViewport
var _sprite: Sprite2D
var _camera: Camera3D
var _current_facing := 6
var _res_px := 190  # picture size of the hero's own 128 px frame
var _frame := VIRTUAL_FRAME  # (on horseback the frame is wider, Horses.FRAME)
var _frame_feet := ANCHOR_FROM_BOTTOM
var _horse: Horse3D  # the horse ridden, in the same picture so that the rider's legs go either side of it
var _ridden := ""  # what the horse ridden looks like
var _built := false

## Optional dev overrides (demo reel & test tinting).
var reel_active := false
var _reel_hero: Node2D = null
var _reel_t := 0.0
var _reel_label: Label = null

## What the rest of the game and its tools may still ask of the body, handed on to it.
var _rig_pivot := ActorRig.new()
var _skeleton: Skeleton3D:
	get: return _rig_pivot._skeleton
var _anim_player: AnimationPlayer:
	get: return _rig_pivot._anim_player
var _mounted_weapon: Array[Node3D]:
	get: return _rig_pivot._mounted_weapon
var _mounted_offhand: Array[Node3D]:
	get: return _rig_pivot._mounted_offhand
var _current_kind: String:
	get: return _rig_pivot._current_kind
	set(v): _rig_pivot._current_kind = v
var _rider_pose: RiderPose:  # (gone when the skeleton is changed)
	get: return _rig_pivot._rider_pose
	set(v): _rig_pivot._rider_pose = v
var _normal_maps_enabled: bool:
	get: return _rig_pivot._normal_maps_enabled


func _notification(what: int) -> void:
	if what == NOTIFICATION_PREDELETE and not _built and is_instance_valid(_rig_pivot):
		_rig_pivot.free()  # (never put into the picture)


func _ready() -> void:
	add_to_group("quality_3d_actors")
	if not _built:
		_build(int(Settings.quality_profile()["res"]))
	apply_quality_tier(Settings.quality_tier())


func _build(res_px: int) -> void:
	_built = true
	_res_px = res_px

	_viewport = SubViewport.new()
	_viewport.name = "Hero3DViewport"
	_viewport.size = Vector2i(res_px, res_px)
	_viewport.transparent_bg = true
	_viewport.own_world_3d = true
	_viewport.msaa_3d = Viewport.MSAA_4X
	_viewport.render_target_update_mode = SubViewport.UPDATE_ALWAYS
	add_child(_viewport)

	light_stage(_viewport)
	_camera = make_camera()
	_viewport.add_child(_camera)

	_rig_pivot.name = "RigPivot"
	_viewport.add_child(_rig_pivot)

	_sprite = Sprite2D.new()
	_sprite.name = "Hero3DOutput"
	_sprite.texture = _viewport.get_texture()
	_sprite.texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS
	_apply_sprite_scale()
	add_child(_sprite)

	_rig_pivot._load_rig(_rig_pivot._female)
	set_facing(_current_facing)
	play_anim("stance")


## The sky and the lamps every live 3D figure stands in (the hero, horses).
static func light_stage(viewport: SubViewport) -> void:
	# Procedural sky dome provides rich metallic PBR reflections along armor bevels
	# while BG_CLEAR_COLOR keeps the viewport background 100% transparent.
	var sky_mat := ProceduralSkyMaterial.new()
	sky_mat.sky_top_color = Color(0.55, 0.68, 0.88)
	sky_mat.sky_horizon_color = Color(0.82, 0.85, 0.90)
	sky_mat.ground_bottom_color = Color(0.22, 0.24, 0.26)
	sky_mat.ground_horizon_color = Color(0.45, 0.48, 0.52)
	var sky := Sky.new()
	sky.sky_material = sky_mat
	var env_res := Environment.new()
	env_res.background_mode = Environment.BG_CLEAR_COLOR
	env_res.sky = sky
	env_res.ambient_light_source = Environment.AMBIENT_SOURCE_SKY
	env_res.ambient_light_energy = 0.75
	env_res.reflected_light_source = Environment.REFLECTION_SOURCE_SKY
	env_res.tonemap_mode = Environment.TONE_MAPPER_ACES
	var world_env := WorldEnvironment.new()
	world_env.environment = env_res
	viewport.add_child(world_env)

	# Upper-left isometric key sun + cool fill + subtle rim matching tools/blender/common.py
	var sun := DirectionalLight3D.new()
	sun.name = "KeySun"
	sun.light_color = Color(1.0, 0.95, 0.86)
	sun.light_energy = 2.4
	sun.shadow_enabled = false
	sun.look_at_from_position(Vector3(-0.75, 1.05, 0.55), Vector3.ZERO, Vector3.UP)
	viewport.add_child(sun)

	var fill := DirectionalLight3D.new()
	fill.name = "CoolFill"
	fill.light_color = Color(0.68, 0.78, 1.0)
	fill.light_energy = 0.55
	fill.shadow_enabled = false
	fill.look_at_from_position(Vector3(0.65, 0.35, 0.75), Vector3.ZERO, Vector3.UP)
	viewport.add_child(fill)

	var rim := DirectionalLight3D.new()
	rim.name = "RimLight"
	rim.light_color = Color(0.90, 0.94, 1.0)
	rim.light_energy = 0.75
	rim.shadow_enabled = false
	rim.look_at_from_position(Vector3(-0.4, 0.7, -1.0), Vector3.ZERO, Vector3.UP)
	viewport.add_child(rim)


## Orthographic 2:1 dimetric camera matching tools/blender/common.py (-30 deg pitch, +45 deg yaw).
static func make_camera() -> Camera3D:
	var cam := Camera3D.new()
	cam.name = "IsoCamera"
	cam.projection = Camera3D.PROJECTION_ORTHOGONAL
	cam.near = 0.5
	cam.far = 40.0
	cam.rotation_degrees = Vector3(-30.0, 45.0, 0.0)
	cam.position = cam.transform.basis.z * 12.0
	frame_camera(cam, VIRTUAL_FRAME, ANCHOR_FROM_BOTTOM)
	return cam


## Shows a square of `frame` game pixels with the feet `feet` above its lower edge.
static func frame_camera(cam: Camera3D, frame: float, feet: float) -> void:
	cam.size = frame / VIRTUAL_FRAME * ORTHO_SIZE
	cam.v_offset = (frame * 0.5 - feet) / frame * cam.size


## Draws a picture `res_px` wide of that square at game size, the feet on the sprite's own place.
static func frame_sprite(sprite: Sprite2D, res_px: int, frame: float, feet: float) -> void:
	var px := float(res_px) / frame
	sprite.scale = Vector2.ONE / px
	sprite.offset = Vector2(0.0, -(float(res_px) * 0.5 - feet * px))


## The picture size that draws a wider frame as finely as `res` does the hero's own.
static func frame_res(res: int, frame: float) -> int:
	return roundi(float(res) * frame / VIRTUAL_FRAME)


static func set_quality(viewport: SubViewport, prof: Dictionary) -> void:
	var msaa_idx := int(prof["msaa"])
	viewport.msaa_3d = Viewport.MSAA_DISABLED if msaa_idx == 0 else (Viewport.MSAA_2X if msaa_idx == 1 else Viewport.MSAA_4X)
	viewport.mesh_lod_threshold = float(prof["lod_bias"])


func _apply_sprite_scale() -> void:
	frame_sprite(_sprite, _viewport.size.x, _frame, _frame_feet)


func set_resolution(res_px: int) -> void:
	_res_px = maxi(res_px, 64)
	if not _built:
		return
	var px := frame_res(_res_px, _frame)
	_viewport.size = Vector2i(px, px)
	if _res_px >= 256:
		_viewport.msaa_3d = Viewport.MSAA_4X
		_viewport.mesh_lod_threshold = 0.5
	_apply_sprite_scale()


## Applies a 6-tier Settings.QUALITY_TIERS profile (0=Low .. 5=Ultra) live to this 3D actor.
func apply_quality_tier(tier: int) -> void:
	if not _built:
		return
	var prof := Settings.quality_profile(tier)
	set_resolution(int(prof["res"]))
	set_quality(_viewport, prof)
	_rig_pivot.set_normal_maps(bool(prof["normal_maps"]))
	if _horse != null:
		_horse.set_normal_maps(_normal_maps_enabled)


func set_facing(dir_idx: int) -> void:
	_current_facing = posmod(dir_idx, 8)
	if _horse != null:
		_horse.set_facing(_current_facing)  # (the rider goes round with the horse, _seat_rider)
	else:
		_rig_pivot.set_facing(_current_facing)


## Holds the stance and draws one picture of it (Hero.portrait_texture).
func draw_still() -> void:
	if _anim_player == null:
		return
	_viewport.render_target_update_mode = SubViewport.UPDATE_ALWAYS
	set_facing(6)
	_anim_player.play(String(ActorRig.CLIP_MAP["stance"]), 0.0)
	_anim_player.seek(0.0, true)
	_anim_player.pause()
	await get_tree().process_frame  # (the figure being swapped out is gone, and the held item is in the hand)
	await get_tree().process_frame
	if is_inside_tree():
		_viewport.render_target_update_mode = SubViewport.UPDATE_ONCE


## Where the held item is drawn, in the space this node stands in: its middle, or its far end (the head of a torch, the tip
## of a rod). `main`: the weapon or tool, else the off hand. Vector2.INF with nothing held.
func held_point(main: bool, far_end: bool) -> Vector2:
	var held := _mounted_weapon if main else _mounted_offhand
	if held.is_empty() or not is_instance_valid(held[0]) or not is_inside_tree():
		return Vector2.INF
	var hand := (held[0].get_parent() as Node3D).global_position
	var best := Vector3.INF
	for node in ActorRig._walk_tree(held[0]):
		if not (node is MeshInstance3D) or (node as MeshInstance3D).mesh == null:
			continue
		var mi := node as MeshInstance3D
		var box := mi.mesh.get_aabb()
		var spots := [box.get_center()]
		if far_end:
			var half := Vector3.ZERO
			half[box.size.max_axis_index()] = box.size[box.size.max_axis_index()] * 0.5
			spots = [box.get_center() - half, box.get_center() + half]
		for spot: Vector3 in spots:
			var at := mi.global_transform * spot
			if best == Vector3.INF or at.distance_to(hand) > best.distance_to(hand):
				best = at
	if best == Vector3.INF:
		return Vector2.INF
	return transform * (_sprite.transform * (_camera.unproject_position(best) - Vector2(_viewport.size) * 0.5 + _sprite.offset))


## Drives a 4.8s in-game demo reel (Run -> Slash -> Cast) for recording verification GIFs.
func start_demo_reel(hero_node: Node2D) -> void:
	reel_active = true
	_reel_hero = hero_node
	_reel_t = 0.0
	var layer := CanvasLayer.new()
	layer.layer = 100
	add_child(layer)
	_reel_label = Label.new()
	_reel_label.position = Vector2(12, 40)
	_reel_label.add_theme_font_size_override("font_size", 22)
	_reel_label.add_theme_color_override("font_outline_color", Color.BLACK)
	_reel_label.add_theme_constant_override("outline_size", 4)
	layer.add_child(_reel_label)


## The hero's equipment and appearance, any piece with any other (ActorRig.apply_look).
func apply_look(
	is_female: bool,
	equipment: Dictionary,
	hair_style: String,
	skin_color: String,
	hair_color: String,
	held_tool: String = ""
) -> void:
	if not _built:
		_build(default_resolution)
	_rig_pivot.apply_look(is_female, equipment, hair_style, skin_color, hair_color, held_tool)


## `speed`: the ground covered, in tiles a second (a walk or run is paced to it).
func play_anim(kind: String, speed: float = 0.0) -> void:
	_rig_pivot.play_anim(kind, speed)


func set_armor_tint(color: Color, mix_amount: float = 0.88, gain: float = 1.75) -> void:
	_rig_pivot.set_armor_tint(color, mix_amount, gain)


func set_weapon_tint(color: Color, mix_amount: float = 0.90, gain: float = 1.95) -> void:
	_rig_pivot.set_weapon_tint(color, mix_amount, gain)


func set_slot_visible(slot_key: String, is_visible: bool) -> void:
	_rig_pivot.set_slot_visible(slot_key, is_visible)


## Puts the hero on `horse` (Hero.horse), or on their own feet with {}.
func ride(horse: Dictionary) -> void:
	if not _built or _skeleton == null:
		return
	var ridden := str([horse.get("breed"), horse.get("coat_name"), horse.get("saddle")]) if not horse.is_empty() else ""
	if ridden == _ridden and (ridden == "" or _rider_pose != null):
		return
	_ridden = ridden
	if horse.is_empty():
		if _horse == null:
			return
		_horse.queue_free()
		_horse = null
		_rider_pose.queue_free()
		_rider_pose = null
		_rig_pivot.position = Vector3.ZERO
		_rig_pivot.rotation = Vector3(0.0, ActorRig.yaw_of(_current_facing), 0.0)
		_set_frame(VIRTUAL_FRAME, ANCHOR_FROM_BOTTOM)
		_rig_pivot.riding = false
		return
	if _horse == null:
		_horse = Horse3D.new()
		_viewport.add_child(_horse)
		_horse.set_facing(_current_facing)
		_horse.set_normal_maps(_normal_maps_enabled)
		_set_frame(Horses.FRAME, Horses.FRAME_FEET)
	if _rider_pose == null:  # (also after the hero's skeleton was changed)
		_rider_pose = RiderPose.new()
		_skeleton.add_child(_rider_pose)
	_horse.apply_look(horse)
	_seat_rider()
	_rig_pivot.riding = true


func is_riding() -> bool:
	return _horse != null


## "stand", "walk" or "run" for the horse ridden.
func play_horse(kind: String) -> void:
	if _horse != null:
		_horse.play(kind)


func _set_frame(frame: float, feet: float) -> void:
	_frame = frame
	_frame_feet = feet
	frame_camera(_camera, frame, feet)
	set_resolution(_res_px)


func _seat_rider() -> void:
	seat(_rig_pivot, _horse, _rider_pose)


## Keeps the rider in the saddle: the hips on its seat, half of the horse's rocking taken up, feet in the stirrups. (Also for
## the 3D world, Actor3D: rig and horse are children of the same node.)
static func seat(rig: ActorRig, horse: Horse3D, pose: RiderPose) -> void:
	var m: Dictionary = Horse3D.model()
	var place := horse.carried("body", _vec(m["seat"]))
	var rock := Basis.IDENTITY.slerp(horse.turned("body").orthonormalized(), 0.5)
	var hips := rig._skeleton.get_bone_global_rest(rig._find_bone("mixamorig_Hips")).origin
	var turn := rock * horse.stance_basis()
	var size := rig.scale.x
	rig.basis = turn.scaled_local(Vector3.ONE * size)
	rig.position = place + Vector3(0.0, float(m["hips_over_seat"]), 0.0) - rig.basis * (rig._skeleton_place() * hips)
	var into := (rig.transform * rig._skeleton_place()).affine_inverse()
	for side: String in ["Left", "Right"]:
		var out := 1.0 if side == "Left" else -1.0
		var tread := _vec(m["stirrup"]) * Vector3(out, 1.0, 1.0)
		var hand := _vec(m["hands"]) * Vector3(out, 1.0, 1.0)
		pose.feet[side] = into * (horse.carried("stirrup.L" if side == "Left" else "stirrup.R", tread))
		pose.hands[side] = into * horse.carried("body", hand)
	pose.lean = float(m["lean"])


static func _vec(v: Array) -> Vector3:
	return Vector3(float(v[0]), float(v[1]), float(v[2]))


func _process(delta: float) -> void:
	if _rig_pivot._gait != null:
		_rig_pivot._gait.step(delta)
	if _horse != null:
		_horse.step(delta)
		_seat_rider()
	if not reel_active or _reel_hero == null:
		return
	_reel_t += delta
	if _reel_hero.has_method("rest"):
		_reel_hero.call("rest", 5.0)
	if _reel_t < 1.6:
		set_facing(5)
		play_anim("run")
		_reel_hero.position += Vector2(56.0, 28.0) * delta
		if _reel_label != null:
			_reel_label.text = "Hero3D — RUN"
	elif _reel_t < 3.2:
		set_facing(6)
		play_anim("slash")
		if _anim_player != null and not _anim_player.is_playing():
			_current_kind = ""
			play_anim("slash")
		if _reel_label != null:
			_reel_label.text = "Hero3D — SLASH"
	else:
		set_facing(6)
		play_anim("cast")
		if _anim_player != null and not _anim_player.is_playing():
			_current_kind = ""
			play_anim("cast")
		if _reel_label != null:
			_reel_label.text = "Hero3D — CAST"

