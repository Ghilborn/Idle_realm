class_name Hero3DSprite
extends Node2D
## Production 3D-in-2D isometric Hero renderer.
## Uses a single decoupled Skeleton3D + AnimationPlayer (anim_f.glb / anim_m.glb) inside a
## transparent orthographic SubViewport, dynamically mounting modular mix-and-match outfit
## slot meshes, hair, and BoneAttachment3D weapons/offhands with full PBR normal/ORM maps
## and per-slot selective dye tinting.

const ROOT_DIR := "res://assets/hero3d/"
const LIT_SHADER := preload("res://shaders/hero3d_lit.gdshader")

## Runtime switches (changeable anytime with zero re-exporting).
static var default_resolution := 190

## Matches tools/blender/common.py: 64x32 ground diamond -> PX_PER_UNIT = 64 / sqrt(2),
## 128px virtual frame, feet at (64, 98) = 30px from bottom.
const VIRTUAL_FRAME := 128.0
const ANCHOR_FROM_BOTTOM := 30.0
const ORTHO_SIZE := VIRTUAL_FRAME / (64.0 / 1.41421356)  # 2.828427 world units
const RIG_HEIGHT_SCALE_F := 1.65 * 1.055 / 1.90
const RIG_HEIGHT_SCALE_M := 1.65 * 1.055 / 1.90

## Maps IdleRealm animation names to exported glTF action names in anim_f.glb / anim_m.glb.
const CLIP_MAP := {
	"stance": "Stand_and_Drink",
	"walk": "Walking",
	"run": "Run_03",
	"slash": "Right_Hand_Sword_Slash",
	"block": "Shield_Push_Left",
	"cast": "mage_soell_cast_3",
	"die": "Dead",
	"swing": "swing",
	"swing_axe": "swing_axe",
	"chop_2h": "chop_2h",
	"heavy_2h": "heavy_2h",
	"hammer": "hammer",
	"shoot": "shoot",
	"focus": "focus",
	"fish": "fish",
	"fish_wait": "fish_wait",
	"fish_nibble": "fish_nibble",
	"fish_fight": "fish_fight",
	"fish_hoist": "fish_hoist",
	"fish_carry": "fish_carry",
}

const LOOP_ANIMS := ["stance", "walk", "run", "fish_wait", "fish_carry"]

## Per-item local rotation (degrees) on the BoneAttachment3D hand/back socket.
const ITEM_ROTATIONS := {
	"sword": Vector3(-140.0, 0.0, -90.0),
	"dagger": Vector3(-140.0, 0.0, -90.0),
	"battle_axe": Vector3(-140.0, 0.0, -90.0),
	"mace": Vector3(-140.0, 0.0, -90.0),
	"spear": Vector3(-140.0, 0.0, -90.0),
	"bardiche": Vector3(-140.0, 0.0, -90.0),
	"quarterstaff": Vector3(-140.0, 0.0, -90.0),
	"magic_staff": Vector3(-140.0, 0.0, -90.0),
	"wand": Vector3(-140.0, 0.0, -90.0),
	"pickaxe": Vector3(-140.0, 0.0, -90.0),
	"wood_axe": Vector3(-140.0, 0.0, -90.0),
	"smith_hammer": Vector3(-140.0, 0.0, -90.0),
	"fishing_rod": Vector3(-120.0, 0.0, -90.0),
	"spell_focus": Vector3(0.0, 0.0, 0.0),
	"bow": Vector3(0.0, 90.0, 90.0),
	"torch": Vector3(-90.0, 0.0, 0.0),
	"spellbook": Vector3(0.0, 0.0, 0.0),
	"plate_shield": Vector3(0.0, -90.0, -90.0),  # its face away from the arm
	"wooden_shield": Vector3(0.0, 90.0, 90.0),
	"quiver": Vector3(0.0, 180.0, 25.0),
}

## Where an item sits off its socket (metres, in the bone's own directions).
const ITEM_OFFSETS := {
	"quiver": Vector3(0.0, 0.0, -0.19),  # on the back, not inside it
}

## Shader settings of bare skin and of hair (shaders/hero3d_lit.gdshader); clothes and items keep the shader's own.
const SKIN := {"is_skin": true, "exposure": 0.20, "shadow_lift": 0.08, "rough_min": 0.62, "metal_amount": 0.0, "specular_amount": 0.3}
const HAIR := {"exposure": 0.45, "rough_min": 0.55, "metal_amount": 0.0, "specular_amount": 0.4}
const ARMOR := {"metal_amount": 0.7, "metal_lift": 0.72}  # worn pieces: their dark-painted steel is drawn as steel, not black
const TIERED := {"shadow_lift": 0.45, "bare_metal_only": true}  # the tiered weapons: steel in the shade stays steel, and an ore dyes only their bare metal
const SKIN_DYE := [0.85, 3.2]  # how much of the chosen skin colour is taken, and the gain that brings the painted skin (mean brightness 0.31) up to it
const HAIR_DYE := [1.0, 1.82]  # the hair has no picture, only a flat 0.55 grey: all of it is dyed

## Static cache of loaded PackedScenes so mix-and-match gear swaps take < 2 ms.
static var _scene_cache: Dictionary = {}
static var _uv_mask_cache: Dictionary = {}  # mask path -> its bytes
static var _uv_mask_size_cache: Dictionary = {}

var _viewport: SubViewport
var _sprite: Sprite2D
var _camera: Camera3D
var _rig_pivot: Node3D
var _anim_root: Node3D
var _anim_player: AnimationPlayer
var _gait: HeroGait  # fits the steps to the ground covered
var _skeleton: Skeleton3D

var _right_hand_socket: BoneAttachment3D
var _left_hand_socket: BoneAttachment3D
var _back_socket: BoneAttachment3D

var _mounted_slots: Dictionary = {}  # slot_key -> Array[MeshInstance3D]
var _mounted_weapon: Array[Node3D] = []
var _mounted_offhand: Array[Node3D] = []
var _weapon_meshes: Array[MeshInstance3D] = []

var _female := false
var _has_shield := false
var _off_stays := false  # the off hand is kept out on horseback (torch, quiver)
var _current_kind := ""
var _current_facing := 6
var _res_px := 190  # picture size of the hero's own 128 px frame
var _frame := VIRTUAL_FRAME  # (on horseback the frame is wider, Horses.FRAME)
var _frame_feet := ANCHOR_FROM_BOTTOM
var _horse: Horse3D  # the horse ridden, in the same picture so that the rider's legs go either side of it
var _rider_pose: RiderPose
var _ridden := ""  # what the horse ridden looks like
var _normal_maps_enabled := true
var _built := false

## Optional dev overrides (demo reel & test tinting).
var reel_active := false
var _reel_hero: Node2D = null
var _reel_t := 0.0
var _reel_label: Label = null
var _override_armor_tint := Color(0, 0, 0, 0)
var _override_weapon_tint := Color(0, 0, 0, 0)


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

	_rig_pivot = Node3D.new()
	_rig_pivot.name = "RigPivot"
	_viewport.add_child(_rig_pivot)

	_sprite = Sprite2D.new()
	_sprite.name = "Hero3DOutput"
	_sprite.texture = _viewport.get_texture()
	_sprite.texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS
	_apply_sprite_scale()
	add_child(_sprite)

	_load_rig(_female)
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


## How far a figure is turned to face a HeroSprites row.
static func yaw_of(facing: int) -> float:
	return float(6 - facing) * (PI / 4.0) + (PI / 4.0)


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


## Applies a 5-tier Settings.QUALITY_TIERS profile (0=Low .. 4=High) live to this 3D actor.
func apply_quality_tier(tier: int) -> void:
	if not _built:
		return
	var prof := Settings.quality_profile(tier)
	set_resolution(int(prof["res"]))
	set_quality(_viewport, prof)
	_normal_maps_enabled = bool(prof["normal_maps"])
	for arr in _mounted_slots.values():
		for mi: MeshInstance3D in arr:
			_sync_normal_flag(mi)
	for mi in _weapon_meshes:
		_sync_normal_flag(mi)
	if _horse != null:
		_horse.set_normal_maps(_normal_maps_enabled)


func _sync_normal_flag(mi: MeshInstance3D) -> void:
	if not is_instance_valid(mi) or mi.mesh == null:
		return
	for surf in mi.mesh.get_surface_count():
		var mat := mi.get_surface_override_material(surf)
		if mat is ShaderMaterial:
			var sm := mat as ShaderMaterial
			var has_tex: bool = sm.get_shader_parameter("normal_tex") != null
			sm.set_shader_parameter("use_normal_map", _normal_maps_enabled and has_tex)


func _load_rig(is_female: bool) -> void:
	_female = is_female
	_clear_mounted()
	if _anim_root != null:
		_anim_root.queue_free()
		_anim_root = null
	_anim_player = null
	_skeleton = null
	_rider_pose = null
	_gait = null
	_right_hand_socket = null
	_left_hand_socket = null
	_back_socket = null

	var sc := RIG_HEIGHT_SCALE_F if is_female else RIG_HEIGHT_SCALE_M
	_rig_pivot.scale = Vector3.ONE * sc

	var anim_path := ROOT_DIR + ("anim_f.glb" if is_female else "anim_m.glb")
	var anim_scene := _cached_scene(anim_path)
	if anim_scene == null:
		return
	_anim_root = anim_scene.instantiate() as Node3D
	_rig_pivot.add_child(_anim_root)

	for node in _walk_tree(_anim_root):
		if node is AnimationPlayer:
			_anim_player = node as AnimationPlayer
			_configure_loops()
		elif node is Skeleton3D:
			_skeleton = node as Skeleton3D

	if _skeleton != null:
		_gait = HeroGait.new()
		_gait.active = false
		_skeleton.add_child(_gait)
		_right_hand_socket = _make_socket("RightHandSocket", "mixamorig_RightHand")
		_left_hand_socket = _make_socket("LeftHandSocket", "mixamorig_LeftHand")
		_back_socket = _make_socket("BackSocket", "mixamorig_Spine2")


func _make_socket(sock_name: String, bone_name: String) -> BoneAttachment3D:
	if _skeleton == null:
		return null
	var bn := bone_name
	if _skeleton.find_bone(bn) < 0:
		bn = bone_name.replace("_", ":")
	if _skeleton.find_bone(bn) < 0:
		return null
	var sock := BoneAttachment3D.new()
	sock.name = sock_name
	sock.bone_name = bn
	_skeleton.add_child(sock)
	return sock


func _configure_loops() -> void:
	if _anim_player == null:
		return
	for kind: String in LOOP_ANIMS:
		var clip := String(CLIP_MAP.get(kind, ""))
		if _anim_player.has_animation(clip):
			_anim_player.get_animation(clip).loop_mode = Animation.LOOP_LINEAR
	for extra: String in ["shield_stance", "shield_walk", "shield_run"]:
		if _anim_player.has_animation(extra):
			_anim_player.get_animation(extra).loop_mode = Animation.LOOP_LINEAR


func _clear_mounted() -> void:
	for arr in _mounted_slots.values():
		for mi: MeshInstance3D in arr:
			if is_instance_valid(mi):
				mi.queue_free()
	_mounted_slots.clear()
	for n: Node3D in _mounted_weapon:
		if is_instance_valid(n):
			n.queue_free()
	_mounted_weapon.clear()
	_weapon_meshes.clear()
	for n: Node3D in _mounted_offhand:
		if is_instance_valid(n):
			n.queue_free()
	_mounted_offhand.clear()


## Applies a full Hero equipment + appearance loadout (supports mix-and-match across all outfits).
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
	if is_female != _female or _skeleton == null:
		_load_rig(is_female)
	if _skeleton == null:
		return

	_clear_mounted()

	var sex_ch := "f" if is_female else "m"

	# 1. Mount base body
	var body_path := ROOT_DIR + ("body_f.glb" if is_female else "body_m.glb")
	var body_meshes := _mount_glb_meshes(body_path, "", false)
	_mounted_slots["body"] = body_meshes
	_set_params(body_meshes, SKIN)
	if skin_color != "":
		_tint_meshes(body_meshes, Color(skin_color), SKIN_DYE[0], SKIN_DYE[1])

	# 2. Compute covered slots (robes covering legs, etc.)
	var covered := {}
	for slot: String in equipment:
		for c in Gear.def_of(String(equipment[slot])).get("meshy_covers", []):
			covered[String(c)] = true

	# 3. Mount each worn armor/clothing slot from its outfit's GLB (true mix-and-match!)
	var head_outfit := ""
	var stems: Array[String] = []
	var masks: Array[String] = []  # body masks of the worn pieces that have one
	for slot: String in equipment:
		var id := String(equipment[slot])
		if id == "":
			continue
		var def := Gear.def_of(id)
		if def.has("class") or String(Gear.parse(id).get("slot", "")) in ["weapon", "offhand"]:
			continue
		var stem := Gear.meshy_of(id, is_female)
		if stem == "":
			continue
		var piece_slot := stem.get_slice("_", stem.get_slice_count("_") - 1)
		if covered.has(piece_slot) or _mounted_slots.has(piece_slot):
			continue
		stems.append(stem)
		var outfit_name := stem.substr(0, stem.length() - piece_slot.length() - 1)
		if piece_slot == "head":
			head_outfit = outfit_name
		var outfit_path := "%soutfits/%s_%s.glb" % [ROOT_DIR, sex_ch, outfit_name]
		# Match meshes named <f|m>_<piece_slot>_<outfit> (including _L / _R for feet, hands, ring)
		var mesh_prefix := "%s_%s_%s" % [sex_ch, piece_slot, outfit_name]
		var meshes := _mount_glb_meshes(outfit_path, mesh_prefix, true)
		if not meshes.is_empty():
			_mounted_slots[piece_slot] = meshes
			if def.has("body_sheets"):
				_swap_body_sheets(body_meshes, sex_ch, String(def["body_sheets"]))
			var mask_path := "%smasks/%s_%s_%s.png" % [ROOT_DIR, sex_ch, outfit_name, piece_slot]
			if piece_slot != "head" and _has_uv_mask(mask_path):
				masks.append(mask_path)
			_set_params(meshes, ARMOR)
			var ore := Hero.ore_colors(id)
			if _override_armor_tint.a > 0.0:
				_tint_meshes(meshes, _override_armor_tint, 0.88, 1.65)
			elif ore[0].a > 0.0:
				_tint_meshes(meshes, ore[0], 0.75, _ore_gain(id, ore[0]))

	# 4. Hide the skin under close-fitting clothes (the masks made by the installer; loose clothes hide nothing)
	var mask_tex := _combine_uv_masks(masks)
	for bmi: MeshInstance3D in body_meshes:
		if mask_tex != null and bmi.mesh != null:
			for surf in bmi.mesh.get_surface_count():
				var body_mat := bmi.get_surface_override_material(surf) as ShaderMaterial
				if body_mat != null:
					body_mat.set_shader_parameter("body_mask_tex", mask_tex)
					body_mat.set_shader_parameter("use_body_mask", true)

	# 5. Mount hair unless hidden by a full helmet; prefer exact per-hat `_on_<outfit>.glb`!
	var hidden_heads: Array = (HeroLook.hero_data().get("hair_hidden_by", {}) as Dictionary).get(sex_ch, [])
	var hide_hair := covered.has("hair") or (head_outfit != "" and hidden_heads.has(head_outfit)) \
		or stems.any(func(p: String) -> bool: return hidden_heads.has(p))  # (a raised hood on another slot: "healer_back")
	if not hide_hair:
		var h_id := hair_style
		if h_id == "":
			h_id = "loose_ponytail" if is_female else "short"
		var candidates: Array[String] = []
		if head_outfit != "":
			candidates.append("%shair/%s_%s_on_%s.glb" % [ROOT_DIR, sex_ch, h_id, head_outfit])
			candidates.append("%shair/%s_%s_hat.glb" % [ROOT_DIR, sex_ch, h_id])
			candidates.append("%shair/%s_%s_helm.glb" % [ROOT_DIR, sex_ch, h_id])
		candidates.append("%shair/%s_%s.glb" % [ROOT_DIR, sex_ch, h_id])
		var fallback_base := "f_loose_ponytail" if is_female else "m_short"
		if head_outfit != "":
			candidates.append("%shair/%s_on_%s.glb" % [ROOT_DIR, fallback_base, head_outfit])
			candidates.append("%shair/%s_hat.glb" % [ROOT_DIR, fallback_base])
		candidates.append("%shair/%s.glb" % [ROOT_DIR, fallback_base])
		var hair_path := ""
		for cand in candidates:
			if ResourceLoader.exists(cand):
				hair_path = cand
				break
		var hair_meshes := _mount_glb_meshes(hair_path, "", false)
		_mounted_slots["hair"] = hair_meshes
		var hc := Color(hair_color) if hair_color != "" else Color(0.34, 0.22, 0.14)
		_set_params(hair_meshes, HAIR)
		_tint_meshes(hair_meshes, hc, HAIR_DYE[0], HAIR_DYE[1])

	# 5. Mount main-hand weapon or active gathering tool
	var weapon_id := String(equipment.get("weapon", ""))
	var weapon_item := _resolve_item_name(weapon_id, held_tool)
	if weapon_item != "":
		var sock := _left_hand_socket if weapon_item == "bow" else _right_hand_socket
		var w_nodes := _mount_item(weapon_item, sock, true)
		_mounted_weapon.append_array(w_nodes)
		if _override_weapon_tint.a > 0.0:
			_tint_meshes(_weapon_meshes, _override_weapon_tint, 0.90, 1.95)
		elif held_tool == "" and weapon_id != "":
			var wore := Hero.ore_colors(weapon_id)
			if wore[0].a > 0.0:
				_dye_item(_weapon_meshes, weapon_item, weapon_id, wore[0], 0.85, 1.75)

	# 6. Mount off-hand (shield, torch, spellbook, quiver, offhand dagger)
	var off_id := String(equipment.get("offhand", ""))
	_has_shield = off_id != "" and Gear.is_shield(off_id)
	var show_off := off_id != "" and (held_tool == "" or (Gear.is_torch(off_id) and not held_tool in ["fishing_rod", "none"]))
	if show_off:
		var off_item := _resolve_item_name(off_id, "")
		if off_item != "":
			_off_stays = off_item == "quiver" or Gear.is_torch(off_id)
			var sock := _back_socket if off_item == "quiver" else _left_hand_socket
			var off_nodes := _mount_item(off_item, sock, false)
			_mounted_offhand.append_array(off_nodes)
			var oore := Hero.ore_colors(off_id)
			if oore[0].a > 0.0:
				var o_meshes: Array[MeshInstance3D] = []
				for nd in off_nodes:
					for c in _walk_tree(nd):
						if c is MeshInstance3D:
							o_meshes.append(c as MeshInstance3D)
				_dye_item(o_meshes, off_item, off_id, oore[0], 0.65, 1.10)

	_stow()

	# Refresh current animation (e.g. if shield state changed)
	var prev := _current_kind if _current_kind != "" else "stance"
	_current_kind = ""
	play_anim(prev)


func _resolve_item_name(gear_id: String, held_tool: String) -> String:
	if held_tool != "" and held_tool != "none":
		var map := {"woodaxe": "wood_axe", "hatchet": "wood_axe", "hammer": "smith_hammer"}
		return String(map.get(held_tool, held_tool))
	if gear_id == "":
		return ""
	var def := Gear.def_of(gear_id)
	var m := String(def.get("meshy", ""))
	if m != "":
		return m
	return String(Gear.parse(gear_id).get("base", ""))


func _mount_glb_meshes(glb_path: String, name_prefix: String, selective_metal: bool) -> Array[MeshInstance3D]:
	var out: Array[MeshInstance3D] = []
	var sc := _cached_scene(glb_path)
	if sc == null or _skeleton == null:
		return out
	var inst := sc.instantiate()
	for node in _walk_tree(inst):
		if node is MeshInstance3D:
			var src := node as MeshInstance3D
			if name_prefix != "" and not src.name.begins_with(name_prefix):
				continue
			var mi := MeshInstance3D.new()
			mi.name = src.name
			mi.mesh = src.mesh
			mi.skin = src.skin
			mi.transform = Transform3D.IDENTITY
			_skeleton.add_child(mi)
			mi.skeleton = NodePath("..")
			_apply_lit_material(mi, src, selective_metal)
			out.append(mi)
	inst.free()
	return out


func _mount_item(item_name: String, socket: BoneAttachment3D, is_main_weapon: bool) -> Array[Node3D]:
	var out: Array[Node3D] = []
	if socket == null:
		return out
	var tier := Gear.weapon_tier_shown(item_name)
	var path := "%sitems/%s%s.glb" % [ROOT_DIR, item_name, "_t%d" % tier if tier > 0 else ""]
	var sc := _cached_scene(path)
	if sc == null:
		return out
	var inst := sc.instantiate() as Node3D
	inst.rotation_degrees = Vector3(ITEM_ROTATIONS.get(item_name, Vector3(-140.0, 0.0, -90.0)))
	inst.position += Vector3(ITEM_OFFSETS.get(item_name, Vector3.ZERO))
	socket.add_child(inst)
	out.append(inst)
	for node in _walk_tree(inst):
		if node is MeshInstance3D:
			var mi := node as MeshInstance3D
			_apply_lit_material(mi, mi, false)
			if tier > 0:
				_set_params([mi], TIERED)
			if is_main_weapon:
				_weapon_meshes.append(mi)
	return out


## Colours a held item after its ore. The tiered weapons are pictures of finished pieces: plain iron leaves them as they
## are, another metal dyes their bare metal, and leather or cloth nothing.
func _dye_item(meshes: Array[MeshInstance3D], item_name: String, id: String, color: Color, mix_amount: float, gain: float) -> void:
	if Gear.weapon_tier_shown(item_name) == 0:
		_tint_meshes(meshes, color, mix_amount, gain)
		return
	var material := String(Gear.parse(id).get("material", ""))
	if material != "iron_ore" and String(Gear.material_def(material).get("family", "")) == "metal":
		_tint_meshes(meshes, color, 0.75, _ore_gain(id, color))


func _apply_lit_material(dst: MeshInstance3D, src: MeshInstance3D, selective_metal: bool) -> void:
	if dst.mesh == null:
		return
	for surf in dst.mesh.get_surface_count():
		var orig := src.get_active_material(surf)
		var smat := ShaderMaterial.new()
		smat.shader = LIT_SHADER
		smat.set_shader_parameter("selective_metal", selective_metal)
		if orig is BaseMaterial3D:
			var bm := orig as BaseMaterial3D
			if bm.albedo_texture != null:
				smat.set_shader_parameter("albedo_tex", bm.albedo_texture)
				smat.set_shader_parameter("use_albedo_tex", true)
			else:
				smat.set_shader_parameter("use_albedo_tex", false)
			if bm.normal_texture != null:
				smat.set_shader_parameter("normal_tex", bm.normal_texture)
				smat.set_shader_parameter("use_normal_map", _normal_maps_enabled)
			else:
				smat.set_shader_parameter("use_normal_map", false)
			var orm_tex: Texture2D = bm.roughness_texture if bm.roughness_texture != null else bm.metallic_texture
			if orm_tex != null:
				smat.set_shader_parameter("orm_tex", orm_tex)
				smat.set_shader_parameter("use_orm_map", true)
			else:
				smat.set_shader_parameter("use_orm_map", false)
			if bm.emission_enabled and bm.emission_texture != null:
				smat.set_shader_parameter("glow_tex", bm.emission_texture)
				smat.set_shader_parameter("use_glow", true)
		dst.set_surface_override_material(surf, smat)


## Draws the body with its own set of sheets while a piece is worn (gear.json "body_sheets"): bare_shoulders has no
## painted bra straps, for a strapless top.
func _swap_body_sheets(meshes: Array[MeshInstance3D], sex_ch: String, sheets: String) -> void:
	var params := {}
	for key: String in ["albedo:col", "normal:nrm", "orm:orm"]:
		var path := "%sbody_%s_%s_%s.webp" % [ROOT_DIR, sex_ch, sheets, key.get_slice(":", 1)]
		if ResourceLoader.exists(path):
			params[key.get_slice(":", 0) + "_tex"] = load(path)
	_set_params(meshes, params)


## How strongly an ore's colour dyes a worn piece. A metal keeps most of the steel's brightness (a dark ore such as iron
## would turn it black); leather and cloth dyes stay as they are.
static func _ore_gain(id: String, color: Color) -> float:
	if String(Gear.material_def(String(Gear.parse(id).get("material", ""))).get("family", "")) != "metal":
		return 1.25
	var c := color.srgb_to_linear()
	return 1.25 * pow(1.0 / maxf(0.299 * c.r + 0.587 * c.g + 0.114 * c.b, 0.02), 0.55)


func _set_params(meshes: Array[MeshInstance3D], params: Dictionary) -> void:
	for mi in meshes:
		if mi.mesh == null:
			continue
		for surf in mi.mesh.get_surface_count():
			var mat := mi.get_surface_override_material(surf) as ShaderMaterial
			if mat != null:
				for key: String in params:
					mat.set_shader_parameter(key, params[key])


func _tint_meshes(meshes: Array[MeshInstance3D], color: Color, mix_amount: float, gain: float) -> void:
	for mi in meshes:
		if not is_instance_valid(mi) or mi.mesh == null:
			continue
		for surf in mi.mesh.get_surface_count():
			var mat := mi.get_surface_override_material(surf)
			if mat is ShaderMaterial:
				(mat as ShaderMaterial).set_shader_parameter("tint_color", color)
				(mat as ShaderMaterial).set_shader_parameter("tint_mix", mix_amount)
				(mat as ShaderMaterial).set_shader_parameter("tint_gain", gain)


func set_armor_tint(color: Color, mix_amount: float = 0.88, gain: float = 1.75) -> void:
	_override_armor_tint = color
	for slot_key: String in _mounted_slots.keys():
		if slot_key != "body" and slot_key != "hair":
			_tint_meshes(_mounted_slots[slot_key], color, mix_amount, gain)


func set_weapon_tint(color: Color, mix_amount: float = 0.90, gain: float = 1.95) -> void:
	_override_weapon_tint = color
	_tint_meshes(_weapon_meshes, color, mix_amount, gain)


func set_facing(dir_idx: int) -> void:
	_current_facing = posmod(dir_idx, 8)
	if _horse != null:
		_horse.set_facing(_current_facing)  # (the rider goes round with the horse, _seat_rider)
	elif _rig_pivot != null:
		_rig_pivot.rotation.y = yaw_of(_current_facing)


## `speed`: the ground covered, in tiles a second (a walk or run is paced to it).
func play_anim(kind: String, speed: float = 0.0) -> void:
	if _anim_player == null:
		return
	var pace := HeroGait.pace(kind, _female, speed, RIG_HEIGHT_SCALE_F if _female else RIG_HEIGHT_SCALE_M)
	_anim_player.speed_scale = pace.x
	if _gait != null:
		_gait.stride = pace.y
	if kind == "sit":
		if _current_kind == "sit":
			return
		_current_kind = "sit"
		_anim_player.stop()
		_apply_sit_pose()
		return
	if _current_kind == "sit" and _skeleton != null:
		_skeleton.reset_bone_poses()
	var mapped := String(CLIP_MAP.get(kind, CLIP_MAP["stance"]))
	if _female and _has_shield:
		var shield_clip := "shield_" + kind
		if _anim_player.has_animation(shield_clip):
			mapped = shield_clip
	if not _anim_player.has_animation(mapped):
		mapped = String(CLIP_MAP["stance"])
	if _current_kind == kind and _anim_player.is_playing():
		return
	_current_kind = kind
	_anim_player.play(mapped, 0.12)


## Holds the stance and draws one picture of it (Hero.portrait_texture).
func draw_still() -> void:
	if _anim_player == null:
		return
	_viewport.render_target_update_mode = SubViewport.UPDATE_ALWAYS
	set_facing(6)
	_anim_player.play(String(CLIP_MAP["stance"]), 0.0)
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
	for node in _walk_tree(held[0]):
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


func _find_bone(bone_name: String) -> int:
	if _skeleton == null:
		return -1
	var idx := _skeleton.find_bone(bone_name)
	if idx < 0:
		idx = _skeleton.find_bone(bone_name.replace("_", ":"))
	return idx


func _apply_sit_pose() -> void:
	if _skeleton == null:
		return
	# Start from idle upper-body pose so shoulders/arms hang naturally instead of T-posing
	var idle_clip := String(CLIP_MAP.get("stance", "Stand_and_Drink"))
	if _anim_player != null and _anim_player.has_animation(idle_clip):
		_anim_player.play(idle_clip, 0.0)
		_anim_player.advance(0.0)
		_anim_player.pause()
	else:
		_skeleton.reset_bone_poses()
	var hips := _find_bone("mixamorig_Hips")
	if hips >= 0:
		var hp := _skeleton.get_bone_rest(hips).origin
		_skeleton.set_bone_pose_position(hips, hp + Vector3(0.0, -0.30, 0.0))
	for bname: String in ["mixamorig_LeftUpLeg", "mixamorig_RightUpLeg"]:
		var bi := _find_bone(bname)
		if bi >= 0:
			_skeleton.set_bone_pose_rotation(bi, Quaternion.from_euler(Vector3(deg_to_rad(85.0), 0.0, 0.0)))
	for bname: String in ["mixamorig_LeftLeg", "mixamorig_RightLeg"]:
		var bi := _find_bone(bname)
		if bi >= 0:
			_skeleton.set_bone_pose_rotation(bi, Quaternion.from_euler(Vector3(deg_to_rad(85.0), 0.0, 0.0)))


func set_slot_visible(slot_key: String, is_visible: bool) -> void:
	if _mounted_slots.has(slot_key):
		for mi: MeshInstance3D in _mounted_slots[slot_key]:
			if is_instance_valid(mi):
				mi.visible = is_visible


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
		_rig_pivot.rotation = Vector3(0.0, yaw_of(_current_facing), 0.0)
		_set_frame(VIRTUAL_FRAME, ANCHOR_FROM_BOTTOM)
		_stow()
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
	_stow()


## On horseback weapons, tools, shield and book are put away. A torch stays lit in the hand and the quiver on the back.
func _stow() -> void:
	var riding := _horse != null
	for n in _mounted_weapon:
		n.visible = not riding
	for n in _mounted_offhand:
		n.visible = not riding or _off_stays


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


## Keeps the rider in the saddle: the hips on its seat, half of the horse's rocking taken up, feet in the stirrups.
func _seat_rider() -> void:
	var m: Dictionary = Horse3D.model()
	var seat := _horse.carried("body", _vec(m["seat"]))
	var rock := Basis.IDENTITY.slerp(_horse.turned("body").orthonormalized(), 0.5)
	var hips := _skeleton.get_bone_global_rest(_find_bone("mixamorig_Hips")).origin
	var turn := rock * _horse.stance_basis()
	var size := _rig_pivot.scale.x
	_rig_pivot.basis = turn.scaled_local(Vector3.ONE * size)
	_rig_pivot.position = seat + Vector3(0.0, float(m["hips_over_seat"]), 0.0) - _rig_pivot.basis * (_skeleton_place() * hips)
	var into := (_rig_pivot.transform * _skeleton_place()).affine_inverse()
	for side: String in ["Left", "Right"]:
		var out := 1.0 if side == "Left" else -1.0
		var tread := _vec(m["stirrup"]) * Vector3(out, 1.0, 1.0)
		var hand := _vec(m["hands"]) * Vector3(out, 1.0, 1.0)
		_rider_pose.feet[side] = into * (_horse.carried("stirrup.L" if side == "Left" else "stirrup.R", tread))
		_rider_pose.hands[side] = into * _horse.carried("body", hand)
	_rider_pose.lean = float(m["lean"])


func _skeleton_place() -> Transform3D:
	var t := Transform3D.IDENTITY
	var n: Node3D = _skeleton
	while n != null and n != _rig_pivot:
		t = n.transform * t
		n = n.get_parent() as Node3D
	return t


static func _vec(v: Array) -> Vector3:
	return Vector3(float(v[0]), float(v[1]), float(v[2]))


func _process(delta: float) -> void:
	if _gait != null:
		_gait.step(delta)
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


static func _cached_scene(path: String) -> PackedScene:
	if _scene_cache.has(path):
		return _scene_cache[path] as PackedScene
	if not ResourceLoader.exists(path):
		return null
	var sc := load(path) as PackedScene
	_scene_cache[path] = sc
	return sc


static func _has_uv_mask(path: String) -> bool:
	if _uv_mask_cache.has(path):
		return true
	if ResourceLoader.exists(path):
		return true
	return FileAccess.file_exists(path)


static func _load_uv_mask_bytes(path: String) -> PackedByteArray:
	if _uv_mask_cache.has(path):
		return _uv_mask_cache[path] as PackedByteArray
	var img: Image = null
	if ResourceLoader.exists(path):
		var tex := load(path) as Texture2D
		if tex != null:
			img = tex.get_image()
	if img == null and FileAccess.file_exists(path):
		img = Image.new()
		if img.load(ProjectSettings.globalize_path(path)) != OK:
			img = null
	if img == null or img.is_empty():
		return PackedByteArray()
	if img.is_compressed():
		img.decompress()
	if img.get_format() != Image.FORMAT_L8:
		img.convert(Image.FORMAT_L8)
	var bytes := img.get_data()
	_uv_mask_cache[path] = bytes
	_uv_mask_size_cache[path] = Vector2i(img.get_width(), img.get_height())
	return bytes


static func _combine_uv_masks(paths: Array[String]) -> ImageTexture:
	if paths.is_empty():
		return null
	var first_bytes := PackedByteArray()
	var sz := Vector2i.ZERO
	var layers: Array[PackedByteArray] = []
	for p in paths:
		var b := _load_uv_mask_bytes(p)
		if b.is_empty():
			continue
		if first_bytes.is_empty():
			first_bytes = b
			sz = _uv_mask_size_cache[p]
		elif _uv_mask_size_cache[p] == sz:
			layers.append(b)
	if first_bytes.is_empty():
		return null
	var out := first_bytes.duplicate()
	var n := out.size()
	for layer in layers:
		for i in range(n):
			if layer[i] > out[i]:
				out[i] = layer[i]
	var combined_img := Image.create_from_data(sz.x, sz.y, false, Image.FORMAT_L8, out)
	return ImageTexture.create_from_image(combined_img)


static func _walk_tree(node: Node) -> Array[Node]:
	var out: Array[Node] = [node]
	for child in node.get_children():
		out.append_array(_walk_tree(child))
	return out
