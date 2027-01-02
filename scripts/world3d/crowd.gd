class_name Crowd
extends RefCounted
## The townsfolk's 3D bodies: a look of data/looks.json as one light mesh (assets/world3d/crowd, made from the owner's outfits by
## tools/world3d/lod_actor.py) on the same bones and clips as the hero. Skin and hair are coloured per person.

const DIR := "res://assets/world3d/crowd/"
const MIDDLE := DIR + "middle.res"
const AFAR := DIR + "afar/"  # the bodies from NEAR on, and two middle ones (crowd_middle.gd: the far ones of the glb are torn to rags on 16 of the 43)

static var _made := {}  # look id -> {near: ArrayMesh, middle: ArrayMesh, far: ArrayMesh, thrown: ArrayMesh, skin: Skin, pictures: {}}
static var _pages: Resource  # MIDDLE, kept


const NEAR := 8.0  # units from the hero: the finer body, moving with every frame, with a real shadow
const FINE := 6  # at most so many
const MANY := 9  # with more people than this in the picture (a market) ...
const FINE_OF_MANY := 2  # ... only so many
const FINE_LOW := 4  # and below High at most so many
const EVERY := [2, 3]  # the others move with every 2nd frame, and every 3rd when they are further than
const FAR := 14.0

var _people: Array[Actor3D] = []
var _late := {}  # Actor3D -> seconds its clip is behind
var _frame := 0


func add(a: Actor3D) -> void:
	_people.append(a)
	_late[a] = 0.0
	a.body._anim_player.callback_mode_process = AnimationMixer.ANIMATION_CALLBACK_MODE_PROCESS_MANUAL
	a.body._anim_player.seek(randf() * a.body._anim_player.current_animation_length)
	_fine(a, false)


func leave(a: Actor3D) -> void:
	_people.erase(a)
	_late.erase(a)


## Moves everybody who can be seen, those near `eye` (the hero) better than the rest.
func step(delta: float, eye: Vector3) -> void:
	_frame += 1
	var close: Array[Actor3D] = []
	for a in _people:
		if a.is_visible_in_tree() and a.position.distance_squared_to(eye) < NEAR * NEAR:
			close.append(a)
	var most := (FINE if Quality3D.step >= Actor3D.LOD_FULL else FINE_LOW) if _people.filter(func(a: Actor3D) -> bool: return a.seen and a.is_visible_in_tree()).size() <= MANY else FINE_OF_MANY
	if close.size() > most:
		close.sort_custom(func(a: Actor3D, b: Actor3D) -> bool: return a.position.distance_squared_to(eye) < b.position.distance_squared_to(eye))
		close.resize(most)
	for i in _people.size():
		var a := _people[i]
		if not a.is_visible_in_tree() or not a.seen:
			continue
		var fine := close.has(a)
		_fine(a, fine)
		_late[a] += delta
		var every := 1 if fine else (EVERY[0] if a.position.distance_squared_to(eye) < FAR * FAR else EVERY[1])
		if (_frame + i) % every == 0:
			a.body._anim_player.advance(minf(_late[a], 0.25))
			_late[a] = 0.0


static func _fine(a: Actor3D, on: bool) -> void:
	var mi := (a.body._mounted_slots["crowd"] as Array[MeshInstance3D])[0]
	var m: Mesh = mi.get_meta("meshes")[1 if not on else 0 if Quality3D.step >= Actor3D.LOD_FULL else 2]
	if mi.mesh != m:
		mi.mesh = m
	a.throw_shadow(on)


## "m_blacksmith" for a look of PeopleLook.townsperson.
static func id_of(look: Dictionary) -> String:
	return String(look.get("outfit", "")).trim_prefix(PeopleLook.PREFIX)


## The clip for an animation of the old picture ("run_se"). Townsfolk stroll: the old pictures had only a run for it.
static func clip_of(anim: String) -> String:
	var kind := anim.left(anim.rfind("_"))
	return "walk" if kind == "run" else (kind if ActorRig.CLIP_MAP.has(kind) else "stance")


## Is there a body for a sheet of data/looks.json ("m_blacksmith")?
static func has(id: String) -> bool:
	return ResourceLoader.exists(DIR + id + ".glb")


## Puts the look on a rig in place of whatever it wore. `skin`, `hair`: html colours.
static func dress(rig: ActorRig, id: String, skin: String, hair: String) -> MeshInstance3D:
	var female := id.begins_with("f_")
	if rig._skeleton == null or rig._female != female:
		rig._load_rig(female)
	rig._clear_mounted()
	var about := _look(id, rig)
	var mi := MeshInstance3D.new()
	mi.name = "crowd_" + id
	mi.mesh = about.near
	mi.skin = about.skin
	mi.set_meta("meshes", [about.near, about.far, about.middle])
	mi.set_meta(ShadowBody.READY, about.thrown)
	rig._skeleton.add_child(mi)
	mi.skeleton = NodePath("..")
	var m := ShaderMaterial.new()
	m.shader = rig.lit_shader
	for k: String in about.pictures:
		m.set_shader_parameter(k, about.pictures[k])
	m.set_shader_parameter("zones", true)
	m.set_shader_parameter("selective_metal", false)
	m.set_shader_parameter("skin_tint", Color(skin))
	m.set_shader_parameter("hair_tint", Color(hair))
	mi.material_override = m
	rig._mounted_slots["crowd"] = [mi] as Array[MeshInstance3D]
	var held: Dictionary = (PeopleLook.data()["sheets"][id] as Dictionary).get("holds", {})
	if held.has("weapon"):
		rig._mounted_weapon.append_array(rig._mount_item(rig._resolve_item_name(held.weapon, ""), rig._right_hand_socket, true))
		var ore := Hero.ore_colors(held.weapon)
		if ore[0].a > 0.0:
			rig._dye_item(rig._weapon_meshes, rig._resolve_item_name(held.weapon, ""), held.weapon, ore[0], 0.85, 1.75)
	var was := rig._current_kind if rig._current_kind != "" else "stance"
	rig._current_kind = ""
	rig.play_anim(was)
	return mi


static func _look(id: String, rig: ActorRig) -> Dictionary:
	if _made.has(id):
		return _made[id]
	var out := {}
	var scene := (load(DIR + id + ".glb") as PackedScene).instantiate()
	for n in ActorRig._walk_tree(scene):
		if n is MeshInstance3D:
			var mi := n as MeshInstance3D
			out["far" if mi.name.begins_with("far") else "near"] = mi.mesh
			if not out.has("skin"):
				out["skin"] = _skin_for(mi.skin, rig)
	scene.free()
	out["middle"] = _middle(id, out.near)
	if ResourceLoader.exists(AFAR + id + ".res"):
		out["far"] = load(AFAR + id + ".res")
	out["thrown"] = _thrown(id, out.near, out.far)
	out["pictures"] = {"albedo_tex": load(DIR + id + "_col.webp"), "normal_tex": load(DIR + id + "_nrm.webp"), "orm_tex": load(DIR + id + "_orm.webp")}
	_made[id] = out
	return out


## The fine body with half its triangles, 4,000 to 7,000 (tools/world3d/crowd_middle.gd): what is seen below High, where a person is some hundred points tall.
## The fine one itself when its triangles are not those that the list was made for.
static func _middle(id: String, near: ArrayMesh) -> ArrayMesh:
	if DisplayServer.get_name() == "headless":
		return near
	var one: Array = _book("bodies").get(id, [])
	if one.is_empty():
		return near
	if ResourceLoader.exists(AFAR + id + "_half.res"):
		return load(AFAR + id + "_half.res")
	var a := near.surface_get_arrays(0)
	if not fits(a, one):
		return near
	a[Mesh.ARRAY_INDEX] = one[2]
	var out := ArrayMesh.new()
	out.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, a, [], {}, Mesh.ARRAY_FLAG_USE_8_BONE_WEIGHTS if (a[Mesh.ARRAY_BONES] as PackedInt32Array).size() == int(one[0]) * 8 else 0)
	return out


## What throws their shadow (ShadowBody): made of the body seen from afar, ready in the same file.
static func _thrown(id: String, near: ArrayMesh, far: ArrayMesh) -> ArrayMesh:
	var one: Array = _book("thrown").get(id, [])
	if one.is_empty() or not fits(near.surface_get_arrays(0), one):
		return ShadowBody.mesh_of([far])
	var out := ArrayMesh.new()
	out.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, one[2])
	return out


static func _book(page: String) -> Dictionary:
	if _pages == null and ResourceLoader.exists(MIDDLE):
		_pages = load(MIDDLE)
	return _pages.get_meta(page, {}) if _pages != null else {}


static func fits(a: Array, one: Array) -> bool:
	return (a[Mesh.ARRAY_VERTEX] as PackedVector3Array).size() == int(one[0]) and hash(a[Mesh.ARRAY_INDEX]) == int(one[1])


## The mesh lies where the bones of the clips' own skeleton rest: bound to that, by name, whatever Blender did to the bones' axes.
static func _skin_for(from: Skin, rig: ActorRig) -> Skin:
	var out := Skin.new()
	var into := rig._skeleton_place().affine_inverse()
	for i in from.get_bind_count():
		var bone := rig._skeleton.find_bone(from.get_bind_name(i))
		if bone < 0:
			bone = rig._find_bone(String(from.get_bind_name(i)).replace(":", "_"))
		out.add_bind(bone, rig._skeleton.get_bone_global_rest(bone).affine_inverse() * into)
	return out
