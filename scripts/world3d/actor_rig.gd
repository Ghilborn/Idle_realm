class_name ActorRig
extends Node3D
## The body of a person: skeleton, clips, outfit pieces, hair and held items, mixed and matched, with their dyes. It stands in the
## 3D world by itself (Actor3D) or inside the picture that the 2D view draws of the hero (Hero3DSprite). Moved here unchanged from
## Hero3DSprite (world rebuild, S1-12).

const ROOT_DIR := "res://assets/hero3d/"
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
	"fish": "fish_cast",  # (the clip "fish", retimed: CAST)
	"fish_wait": "fish_wait",
	"fish_nibble": "fish_nibble",
	"fish_fight": "fish_fight",
	"fish_hoist": "fish_hoist",
	"fish_carry": "fish_carry",
}

const LOOP_ANIMS := ["stance", "walk", "run", "fish_wait", "fish_carry"]

## The throw of the fishing line is the clip "fish" with its back swing slowed down: [seconds in the clip, seconds in the throw], the rod highest at the second.
const CAST := [[0.0, 0.0], [0.083, 0.42], [0.10, 0.56], [0.29, 0.78], [0.5833, 1.25]]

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

## The rod in the fishing poses, whose wrist lies the other way than standing or walking: out over the water. By body, m and f.
const ROD_OUT := [Vector3(-19.6, -144.4, -21.5), Vector3(-29.5, -138.1, -0.7)]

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

var lit_shader: Shader = preload("res://shaders/hero3d_lit.gdshader")

var _anim_root: Node3D
var _anim_player: AnimationPlayer
var _gait: HeroGait  # fits the steps to the ground covered (the flat picture only: the 3D view paces its people itself, ActorLayer._step_by_pace)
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
var _end_of: Node3D  # the off-hand piece that _end was measured on
var _end := Vector3.ZERO
var _off_stays := false  # the off hand is kept out on horseback (torch, quiver)
var riding := false:  # on horseback weapons, tools, shield and book are put away
	set(v):
		riding = v
		_stow()
var _current_kind := ""
var _current_facing := 6
var _normal_maps_enabled := true
var _rider_pose: RiderPose
var _lute_pose: LutePose  # a musician at work
var _diner: DinerPose  # a guest at a table
var at_table := {}  # ... {seat: how high they sit, top: how high the table is, ahead, dice}, set before play_anim("dine")
var _override_armor_tint := Color(0, 0, 0, 0)
var _override_weapon_tint := Color(0, 0, 0, 0)


func set_facing(dir_idx: int) -> void:
	_current_facing = posmod(dir_idx, 8)
	rotation.y = yaw_of(_current_facing)


func set_normal_maps(on: bool) -> void:
	_normal_maps_enabled = on
	for arr in _mounted_slots.values():
		for mi: MeshInstance3D in arr:
			_sync_normal_flag(mi)
	for mi in _weapon_meshes:
		_sync_normal_flag(mi)


## How far a figure is turned to face a HeroSprites row.
static func yaw_of(facing: int) -> float:
	return float(6 - facing) * (PI / 4.0) + (PI / 4.0)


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
	_lute_pose = null
	_diner = null
	_gait = null
	_right_hand_socket = null
	_left_hand_socket = null
	_back_socket = null

	var sc := RIG_HEIGHT_SCALE_F if is_female else RIG_HEIGHT_SCALE_M
	scale = Vector3.ONE * sc

	var anim_path := ROOT_DIR + ("anim_f.glb" if is_female else "anim_m.glb")
	var anim_scene := _cached_scene(anim_path)
	if anim_scene == null:
		return
	_anim_root = anim_scene.instantiate() as Node3D
	add_child(_anim_root)

	for node in _walk_tree(_anim_root):
		if node is AnimationPlayer:
			_anim_player = node as AnimationPlayer
			_configure_loops()
		elif node is Skeleton3D:
			_skeleton = node as Skeleton3D

	if _skeleton != null:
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
	_slow_cast()
	for extra: String in ["shield_stance", "shield_walk", "shield_run"]:
		if _anim_player.has_animation(extra):
			_anim_player.get_animation(extra).loop_mode = Animation.LOOP_LINEAR


func _slow_cast() -> void:
	if not _anim_player.has_animation("fish") or _anim_player.has_animation("fish_cast"):
		return
	var clip: Animation = _anim_player.get_animation("fish").duplicate()
	clip.length = CAST[-1][1]
	clip.loop_mode = Animation.LOOP_NONE
	for t in clip.get_track_count():
		for k in range(clip.track_get_key_count(t) - 1, -1, -1):
			var at := clip.track_get_key_time(t, k)
			for i in range(1, CAST.size()):
				if at <= CAST[i][0] or i == CAST.size() - 1:
					clip.track_set_key_time(t, k, remap(minf(at, CAST[-1][0]), CAST[i - 1][0], CAST[i][0], CAST[i - 1][1], CAST[i][1]))
					break
	_anim_player.get_animation_library("").add_animation("fish_cast", clip)


func _clear_mounted() -> void:
	for arr in _mounted_slots.values():
		for mi: MeshInstance3D in arr:
			if is_instance_valid(mi):
				mi.name = "Gone"  # (it is there until the frame ends, and the next to wear its name must get it)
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


## Where the off-hand piece ends (a torch's rag head), in the place of this rig's parent's world; INF without one in sight.
func off_hand_end() -> Vector3:
	if _mounted_offhand.is_empty() or not is_instance_valid(_mounted_offhand[0]) or not _mounted_offhand[0].is_visible_in_tree():
		return Vector3.INF
	return _tip_of(_mounted_offhand[0])


## Where the rod in the hand ends, in the 3D world (INF: he holds none).
func rod_end() -> Vector3:
	if _mounted_weapon.is_empty() or not is_instance_valid(_mounted_weapon[0]) or not _mounted_weapon[0].has_meta("rod") or not _mounted_weapon[0].is_visible_in_tree():
		return Vector3.INF
	return _tip_of(_mounted_weapon[0])


func _tip_of(held: Node3D) -> Vector3:
	if _end_of != held:
		_end_of = held
		_end = Vector3.ZERO
		for node in _walk_tree(held):
			if node is MeshInstance3D and (node as MeshInstance3D).mesh != null:
				var mi := node as MeshInstance3D
				var box := mi.mesh.get_aabb()
				var axis := box.size.max_axis_index()
				var half := Vector3.ZERO
				half[axis] = box.size[axis] * 0.5
				var to_held := held.global_transform.affine_inverse() * mi.global_transform
				for spot: Vector3 in [to_held * (box.get_center() - half), to_held * (box.get_center() + half)]:
					if spot.length() > _end.length():  # (the hand holds it near its own origin)
						_end = spot
	return held.global_transform * _end


## A torch stays lit in the hand and the quiver on the back.
func _stow() -> void:
	for n in _mounted_weapon:
		n.visible = not riding
	for n in _mounted_offhand:
		n.visible = not riding or _off_stays


func _resolve_item_name(gear_id: String, held_tool: String) -> String:
	if held_tool == "none":  # bare hands: in bed, at a workbench
		return ""
	if held_tool != "":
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
	if item_name == "fishing_rod":
		inst.set_meta("rod", true)
		_turn_rod(inst)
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
		smat.shader = lit_shader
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


func _turn_rod(rod: Node3D) -> void:
	rod.rotation_degrees = ROD_OUT[int(_female)] if _current_kind.begins_with("fish") else ITEM_ROTATIONS["fishing_rod"]


## `speed`: the ground covered, in tiles a second; the walk or run is paced to it. Below 0 the clip's pace is left to the caller.
func play_anim(kind: String, speed: float = -1.0) -> void:
	if _anim_player == null:
		return
	if speed >= 0.0:
		var pace := HeroGait.pace(kind, _female, speed, RIG_HEIGHT_SCALE_F if _female else RIG_HEIGHT_SCALE_M)
		_anim_player.speed_scale = pace.x
		if _gait == null and pace.y < 1.0 and _skeleton != null:
			_gait = HeroGait.new()
			_gait.active = false
			_skeleton.add_child(_gait)
		if _gait != null:
			_gait.stride = pace.y
	if kind.begins_with("fish") != _current_kind.begins_with("fish"):
		(func() -> void:
			for n: Node3D in _mounted_weapon:
				if is_instance_valid(n) and n.has_meta("rod"):
					_turn_rod(n)).call_deferred()
	if (kind == "lute") != (_lute_pose != null):
		_take_lute(kind == "lute")
	if (kind == "dine") != (_diner != null):
		_dine(kind == "dine")
	if kind == "lute" or kind == "dine":
		kind = "stance"  # (the clip under it)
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
	_anim_player.play(mapped, 0.25 if kind == "fish" else 0.12)


func _find_bone(bone_name: String) -> int:
	if _skeleton == null:
		return -1
	var idx := _skeleton.find_bone(bone_name)
	if idx < 0:
		idx = _skeleton.find_bone(bone_name.replace("_", ":"))
	return idx


## Sits down with the lute, or puts it away.
func _take_lute(on: bool) -> void:
	if _skeleton == null:
		return
	if on:
		_lute_pose = LutePose.new()
		_lute_pose.skeleton_size = (global_transform.basis if is_inside_tree() else transform.basis).get_scale().x * _skeleton_place().basis.get_scale().x
		_skeleton.add_child(_lute_pose)
	else:
		_lute_pose.queue_free()
		_lute_pose = null
		_skeleton.reset_bone_poses()


## Sits down at a table, or gets up.
func _dine(on: bool) -> void:
	if _skeleton == null:
		return
	if on:
		_diner = DinerPose.new()
		_diner.size = (global_transform.basis if is_inside_tree() else transform.basis).get_scale().x * _skeleton_place().basis.get_scale().x
		for k: String in at_table:
			_diner.set(k, at_table[k])
		_skeleton.add_child(_diner)
	else:
		_diner.queue_free()
		_diner = null
		_skeleton.reset_bone_poses()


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


func _skeleton_place() -> Transform3D:
	var t := Transform3D.IDENTITY
	var n: Node3D = _skeleton
	while n != null and n != self:
		t = n.transform * t
		n = n.get_parent() as Node3D
	return t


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
