class_name Horse3D
extends Node3D
## The horse as a live 3D model (assets/hero3d/horse), dressed the way the hero is: the bare horse carries the skeleton and the
## clips (Stand, Walk, Run), a saddle is a mesh put on that skeleton, and the coat and the mane are dyed. It only stands in
## a scene: Hero3DSprite shows it under a riding hero, Horse3DSprite shows it alone. Numbers: data/horses.json "model".

const DIR := "res://assets/hero3d/horse/"

var lit_shader: Shader = Hero3DSprite.LIT_SHADER
var _pivot: Node3D  # turned to the facing, scaled to the breed
var _anim: AnimationPlayer
var _skeleton: Skeleton3D
var _meshes: Array[MeshInstance3D] = []
var _saddle: Array[MeshInstance3D] = []
var _saddle_id := ""
var _look := ""
var _kind := ""
var _normal_maps := true
var motion := HorseMotion.new()
var _size := 1.0
var _posed: Array[int] = []  # bones the turning and the tail move, put back before each step of the clip


static func model() -> Dictionary:
	return Horses.data()["model"]


## `lit`: the shader it is lit with (the 3D world's own, or null for the studio of the 2D view).
func _init(lit: Shader = null) -> void:
	name = "Horse3D"
	if lit != null:
		lit_shader = lit
	_pivot = Node3D.new()
	add_child(_pivot)
	var scene := ActorRig._cached_scene(DIR + "horse.glb")
	if scene == null:
		return
	var root := scene.instantiate() as Node3D
	_pivot.add_child(root)
	for node in ActorRig._walk_tree(root):
		if node is AnimationPlayer:
			_anim = node as AnimationPlayer
		elif node is Skeleton3D:
			_skeleton = node as Skeleton3D
		elif node is MeshInstance3D:
			_meshes.append(node as MeshInstance3D)
	for mi in _meshes:
		_light(mi, mi, float(model()["exposure"]))
	if _anim != null:
		# Stepped by step(), so that a rider placed from the saddle straight after never trails a frame behind.
		_anim.callback_mode_process = AnimationMixer.ANIMATION_CALLBACK_MODE_PROCESS_MANUAL
		for clip in _anim.get_animation_list():
			_anim.get_animation(clip).loop_mode = Animation.LOOP_LINEAR


## Bone -> its share of the head's turn (neck and head), or of the curve of the spine (chest into the turn, hips against).
const BENDS := {"chest": 0.18, "pelvis": -0.12, "neck1": 0.28, "neck2": 0.3, "neck3": 0.24, "head": 0.18}
const TAIL := ["d", "m", "u", "w"]


## Dresses it as `horse` ({breed, coat_name, saddle}); `saddled` false leaves the saddle off.
func apply_look(horse: Dictionary, saddled: bool = true) -> void:
	var coat := String(horse.get("coat_name", "Bay"))
	var saddle := String(horse.get("saddle", model()["saddle"])) if saddled else ""
	_size = Horses.size_of(String(horse.get("breed", "")))
	_stand_pivot()
	if saddle != _saddle_id:
		_put_on(saddle)
	if coat == _look:
		return
	_look = coat
	var coats: Dictionary = model()["dyes"]
	var dye: Dictionary = coats.get(coat, coats["Bay"])
	for mi in _meshes:
		if mi.name.contains("eye"):
			_dye(mi, Color("0b0705"), 1.0, 1.8, 1.0)
		elif is_hair(mi):
			_dye(mi, Color(String(dye["mane"])), 1.0, float(model()["mane_gain"]), float(model()["mane_contrast"]))
		else:
			_dye(mi, Color(String(dye["coat"])), float(dye["mix"]), float(dye["gain"]), float(dye["contrast"]))


static func is_hair(mi: MeshInstance3D) -> bool:
	return mi.name.contains("mane") or mi.name.contains("tail") or mi.name.contains("forelock")


func _put_on(saddle: String) -> void:
	for mi in _saddle:
		mi.queue_free()
	_saddle.clear()
	_saddle_id = saddle
	if saddle == "" or _skeleton == null:
		return
	var scene := ActorRig._cached_scene("%ssaddles/%s.glb" % [DIR, saddle])
	if scene == null:
		return
	var from := scene.instantiate()
	for node in ActorRig._walk_tree(from):
		if node is MeshInstance3D:
			var src := node as MeshInstance3D
			var mi := MeshInstance3D.new()
			mi.name = src.name
			mi.mesh = src.mesh
			mi.skin = src.skin
			_skeleton.add_child(mi)
			mi.skeleton = NodePath("..")
			_light(mi, src, float(model()["saddle_exposure"]))
			_saddle.append(mi)
	from.free()


## The hero's lit material, set for hide, hair and leather (no metal but the brass).
func _light(dst: MeshInstance3D, src: MeshInstance3D, exposure: float) -> void:
	for surf in dst.mesh.get_surface_count():
		var was := src.get_active_material(surf) as BaseMaterial3D
		var mat := ShaderMaterial.new()
		mat.shader = lit_shader
		mat.set_shader_parameter("selective_metal", false)
		mat.set_shader_parameter("use_orm_map", false)
		var brass := was != null and was.resource_name.contains("brass")
		mat.set_shader_parameter("metal_amount", 1.6 if brass else 0.0)
		mat.set_shader_parameter("rough_min", 0.45 if brass else 0.85)
		mat.set_shader_parameter("specular_amount", 0.5 if brass else 0.12)
		mat.set_shader_parameter("exposure", exposure)
		mat.set_shader_parameter("shadow_lift", float(model()["shadow_lift"]))
		mat.set_shader_parameter("use_albedo_tex", was != null and was.albedo_texture != null)
		if was != null:
			mat.set_shader_parameter("albedo_tex", was.albedo_texture)
			mat.set_shader_parameter("normal_tex", was.normal_texture)
		mat.set_shader_parameter("use_normal_map", _normal_maps and was != null and was.normal_texture != null)
		dst.set_surface_override_material(surf, mat)


func _dye(mi: MeshInstance3D, color: Color, mix_amount: float, gain: float, contrast: float) -> void:
	for surf in mi.mesh.get_surface_count():
		var mat := mi.get_surface_override_material(surf) as ShaderMaterial
		mat.set_shader_parameter("tint_color", color)
		mat.set_shader_parameter("tint_mix", mix_amount)
		mat.set_shader_parameter("tint_gain", gain)
		mat.set_shader_parameter("tint_contrast", contrast)
		mat.set_shader_parameter("studio", clampf(color.get_luminance() * 1.8, 0.2, 1.0))  # (actor_lit only: pale coats burnt out under the sun, black ones had no shape)


func set_normal_maps(on: bool) -> void:
	_normal_maps = on
	for mi: MeshInstance3D in _meshes + _saddle:
		for surf in mi.mesh.get_surface_count():
			var mat := mi.get_surface_override_material(surf) as ShaderMaterial
			mat.set_shader_parameter("use_normal_map", on and mat.get_shader_parameter("normal_tex") != null)


## `facing`: a HeroSprites row, as for the hero.
func set_facing(facing: int) -> void:
	motion.aim(ActorRig.yaw_of(facing))
	_stand_pivot()


## The model turned to where its body faces, leaning into a turn, at the breed's size.
func _stand_pivot() -> void:
	_pivot.basis = (Basis(Vector3.UP, motion.yaw) * Basis(Vector3.BACK, motion.roll)).scaled_local(Vector3.ONE * _size)


## The way the horse is standing (turn and lean), without its size.
func stance_basis() -> Basis:
	return _pivot.basis.orthonormalized()


## "stand", "walk" or "run", at the pace set in data/horses.json.
func play(kind: String) -> void:
	if _anim == null or kind == _kind:
		return
	_kind = kind
	var clip: Array = model()["clips"][kind]
	_anim.play(String(clip[0]), 0.25, float(clip[1]))


func step(delta: float) -> void:
	if _anim == null:
		return
	for i in _posed:
		_skeleton.reset_bone_pose(i)
	_anim.advance(delta)
	motion.step(delta, float({"walk": 0.35, "run": 1.0}.get(_kind, 0.0)), model()["turning"], model()["tail"])
	_stand_pivot()
	_posed.clear()
	for bone: String in BENDS:
		_twist(bone, Basis(Vector3.UP, motion.bend * float(BENDS[bone])))
	for s in TAIL.size():
		for j in HorseMotion.JOINTS:
			var k := s * HorseMotion.JOINTS + j
			var side := motion.side[k] / HorseMotion.JOINTS
			# (about the upright for the hair lying back, about the spine for the hair hanging down)
			_twist("tail_%s%d" % [TAIL[s], j + 1], Basis(Vector3.UP, side) * Basis(Vector3.BACK, -side)
				* Basis(Vector3.RIGHT, motion.lift[k] / HorseMotion.JOINTS))


## Turns `bone` further by `turn`, given in the skeleton's space (x its left, y up, z ahead).
func _twist(bone: String, turn: Basis) -> void:
	var i := _skeleton.find_bone(bone)
	if i < 0:
		return
	var parent := _skeleton.get_bone_parent(i)
	var frame := _skeleton.get_bone_global_pose(parent).basis.orthonormalized() if parent >= 0 else Basis.IDENTITY
	var local := frame.inverse() * turn * frame
	_skeleton.set_bone_pose_rotation(i, local.get_rotation_quaternion() * _skeleton.get_bone_pose_rotation(i))
	_posed.append(i)


## Holds a clip at a share of its length (for baking and pictures).
func hold(clip: String, share: float) -> void:
	_kind = ""
	_anim.play(clip, 0.0)
	_anim.seek(_anim.get_animation(clip).length * share, true)


## Where a point of the resting horse (metres, before the breed's size) is now, moved by `bone`: in the space this node stands in.
func carried(bone: String, point: Vector3) -> Vector3:
	var i := _skeleton.find_bone(bone)
	var moved := _skeleton.get_bone_global_pose(i) * _skeleton.get_bone_global_rest(i).affine_inverse()
	return _pivot.transform * (_skeleton_place() * (moved * point))


## How far `bone` is turned from rest, seen from this node.
func turned(bone: String) -> Basis:
	var i := _skeleton.find_bone(bone)
	var place := (_pivot.basis.orthonormalized() * _skeleton_place().basis.orthonormalized())
	return place * (_skeleton.get_bone_global_pose(i).basis * _skeleton.get_bone_global_rest(i).basis.inverse()) * place.inverse()


func _skeleton_place() -> Transform3D:
	var t := Transform3D.IDENTITY
	var n: Node3D = _skeleton
	while n != null and n != _pivot:
		t = n.transform * t
		n = n.get_parent() as Node3D
	return t
