extends SceneTree
## What a townsperson of data/looks.json wears, put together by the game's own rules (ActorRig), as a list for lod_actor.py:
##   godot --headless --path . --script res://tools/world3d/look_parts.gd -- --look=m_blacksmith --out=/tmp/m_blacksmith.json
## parts: [{glb, node, zone: "skin" | "hair" | "cloth", params: {what ActorRig set on its material}}], masks: the skin they hide.


func _initialize() -> void:
	var args := {}
	for a in OS.get_cmdline_user_args():
		args[a.trim_prefix("--").get_slice("=", 0)] = a.get_slice("=", 1)
	var id: String = args.look
	var def: Dictionary = PeopleLook.data()["sheets"][id]
	var female := id.begins_with("f_")
	var worn := HeroLook.dress({}, String(def.outfit), female)
	for slot: String in def.get("without", []):
		worn.erase(slot)
	var rig := ActorRig.new()
	root.add_child(rig)
	rig.apply_look(female, worn, String(def.get("hair", "")), "", "")
	var parts: Array = []
	for slot: String in rig._mounted_slots:
		for mi: MeshInstance3D in rig._mounted_slots[slot]:
			var mat := mi.get_surface_override_material(0) as ShaderMaterial
			var params := {}
			for k: String in ["exposure", "rough_min", "metal_amount", "metal_lift", "specular_amount", "tint_mix", "tint_gain", "tint_contrast", "selective_metal"]:
				var v: Variant = mat.get_shader_parameter(k)
				if v != null:
					params[k] = v
			var c: Variant = mat.get_shader_parameter("tint_color")
			if c != null:
				params["tint_color"] = [c.r, c.g, c.b]
			parts.append({"glb": mi.mesh.resource_path.get_slice("::", 0).trim_prefix("res://"), "node": String(mi.name), "slot": slot,
				"zone": "skin" if slot == "body" else ("hair" if slot == "hair" else "cloth"), "params": params, "surfaces": mi.mesh.get_surface_count(),
				"triangles": mi.mesh.get_faces().size() / 3})
	var masks: Array = []
	var sheets := ""
	for slot: String in worn:
		var stem := Gear.meshy_of(String(worn[slot]), female)
		var file := "assets/hero3d/masks/%s_%s.png" % [id.left(1), stem]
		if stem != "" and not stem.ends_with("_head") and FileAccess.file_exists("res://" + file):
			masks.append(file)
		sheets = String(Gear.def_of(String(worn[slot])).get("body_sheets", sheets))
	var f := FileAccess.open(args.out, FileAccess.WRITE)
	f.store_string(JSON.stringify({"look": id, "female": female, "parts": parts, "masks": masks, "body_sheets": sheets}, "\t"))
	print("LOOK ", id, " ", parts.size(), " parts, ", parts.reduce(func(n: int, p: Dictionary) -> int: return n + int(p.triangles), 0), " triangles")
	quit()
