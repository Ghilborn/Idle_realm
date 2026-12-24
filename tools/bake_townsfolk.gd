extends Node
## Makes the townsfolk's sprite sheets from the installed 3D outfits (assets/hero3d), drawn by the hero's own renderer
## (Hero3DSprite): one sheet per entry of data/looks.json "sheets" -> assets/rendered/layers/folk_<id>.png + .json, in the format of
## HeroSprites' voxel layers. Skin and hair carry the colour-zone markers (alpha 248 and 247), so people get their own colours in game.
## Run it again for an outfit that changed, then import:
##   Godot --path A:\IdleRealm --resolution 320x240 res://tools/bake_townsfolk.tscn -- [--sheets=m_common_short,f_common] [--part=1/3]

const DIRS := 8
const RES := 256  # a 128 px virtual frame at HeroSprites.TEX_SCALE
const FEET := Vector2i(128, 196)
const PAGE_W := 2048
const OUT := "res://assets/rendered/layers/"
const SKIN := "e5c4a1"  # (a light skin and a mid-brown hair: what the tint shader expects to recolour)
const HAIR := "7a5230"
## Game animation -> [clip, frames, frames per second in game].
const ANIMS := {"stance": ["Stand_and_Drink", 8, 2.8], "run": ["Walking", 12, 10.0]}
const MINE := {"swing": ["swing", 12, 9.0]}
const ZONE_CODE := "shader_type spatial;
render_mode unshaded, cull_disabled, fog_disabled;
uniform vec3 zone = vec3(0.0);
uniform sampler2D body_mask_tex : hint_default_black, filter_linear;
uniform bool use_body_mask = false;
void fragment() {
	if (use_body_mask && texture(body_mask_tex, UV).r > 0.45) { discard; }
	ALBEDO = zone;
}"

var _seen: Array[Hero3DSprite] = []  # one per direction, as in the game
var _zones: Array[Hero3DSprite] = []  # the same in flat zone colours


func _ready() -> void:
	var only := PackedStringArray()
	var part := [1, 1]
	for a: String in OS.get_cmdline_user_args():
		if a.begins_with("--sheets="):
			only = a.get_slice("=", 1).split(",", false)
		elif a.begins_with("--part="):
			part = [int(a.get_slice("=", 1).get_slice("/", 0)), int(a.get_slice("/", 1))]
	for list: Array[Hero3DSprite] in [_seen, _zones]:
		for d in DIRS:
			var h := Hero3DSprite.new()
			add_child(h)
			h.apply_quality_tier(4)
			h.set_resolution(RES)
			h._viewport.scaling_3d_scale = 2.0
			h._viewport.mesh_lod_threshold = 0.0  # (the full model in both passes, or the marks would not fit the picture)
			h._viewport.msaa_3d = Viewport.MSAA_4X if list == _seen else Viewport.MSAA_DISABLED
			list.append(h)
	var sheets: Dictionary = PeopleLook.data()["sheets"]
	var ids := sheets.keys()
	for k in ids.size():
		if (only.is_empty() and k % int(part[1]) == int(part[0]) - 1) or String(ids[k]) in only:
			await _bake(String(ids[k]), sheets[ids[k]])
	print("Townsfolk sheets: DONE")
	get_tree().quit()


func _bake(id: String, def: Dictionary) -> void:
	var female := id.begins_with("f_")
	var worn := HeroLook.dress({}, String(def["outfit"]), female)
	for slot: String in def.get("without", []):
		worn.erase(slot)
	worn.merge(def.get("holds", {}) as Dictionary, true)
	var tool_id := String(def.get("tool", ""))
	for list: Array[Hero3DSprite] in [_seen, _zones]:
		for d in DIRS:
			list[d].apply_look(female, worn, String(def.get("hair", "")), SKIN, HAIR, tool_id)
			list[d].set_facing(d)
	for h in _zones:
		_flatten(h)
	var anims := ANIMS.duplicate()
	if tool_id == "pickaxe":
		anims.merge(MINE)
	var shots: Array = []  # [anim, dir, frame, Image, ox, oy]
	for anim: String in anims:
		var spec: Array = anims[anim]
		for f in int(spec[1]):
			for h: Hero3DSprite in _seen + _zones:
				var p := h._anim_player
				p.play(String(spec[0]), 0.0)
				p.seek(p.get_animation(String(spec[0])).length * float(f) / float(spec[1]), true)
				p.pause()
			await get_tree().process_frame
			await RenderingServer.frame_post_draw
			for d in DIRS:
				shots.append(_shot(anim, d, f))
	_save(id, shots, anims)


## Flat colours: skin red, hair green, everything else blue.
func _flatten(h: Hero3DSprite) -> void:
	var shader := Shader.new()
	shader.code = ZONE_CODE
	for node in h._walk_tree(h._viewport):
		if not (node is MeshInstance3D) or node.is_queued_for_deletion() or (node as MeshInstance3D).mesh == null:
			continue
		var mi := node as MeshInstance3D
		var zone := Vector3(0, 0, 1)
		if mi in h._mounted_slots.get("body", []):
			zone = Vector3(1, 0, 0)
		elif mi in h._mounted_slots.get("hair", []):
			zone = Vector3(0, 1, 0)
		for s in mi.mesh.get_surface_count():
			var was := mi.get_surface_override_material(s) as ShaderMaterial
			var m := ShaderMaterial.new()
			m.shader = shader
			m.set_shader_parameter("zone", zone)
			if was != null and was.get_shader_parameter("use_body_mask") == true:
				m.set_shader_parameter("use_body_mask", true)
				m.set_shader_parameter("body_mask_tex", was.get_shader_parameter("body_mask_tex"))
			mi.set_surface_override_material(s, m)


func _shot(anim: String, d: int, f: int) -> Array:
	var img := _seen[d]._viewport.get_texture().get_image()
	var zones := _zones[d]._viewport.get_texture().get_image()
	img.convert(Image.FORMAT_RGBA8)
	zones.convert(Image.FORMAT_RGBA8)
	var px := img.get_data()
	var zx := zones.get_data()
	for i in range(0, px.size(), 4):
		var a := px[i + 3]
		if a == 0:
			continue
		if a < 10:
			px[i + 3] = 0
		elif a < 247:
			px[i + 3] = mini(a, 240)  # (soft edges never look like a marker)
		else:
			var marked := zx[i + 3] > 200
			px[i + 3] = 248 if marked and zx[i] > zx[i + 1] and zx[i] > zx[i + 2] else (247 if marked and zx[i + 1] > zx[i] and zx[i + 1] > zx[i + 2] else 255)
	img = Image.create_from_data(RES, RES, false, Image.FORMAT_RGBA8, px)
	var r := img.get_used_rect()
	if r.position.x == 0 or r.position.y == 0 or r.end.x == RES or r.end.y == RES:
		print("  cut off at the frame's edge: ", anim, " ", HeroSprites.DIR_NAMES[d], " ", f)
	return [anim, d, f, img.get_region(r), r.position.x - FEET.x, r.position.y - FEET.y]


func _save(id: String, shots: Array, anims: Dictionary) -> void:
	var order := range(shots.size())
	order.sort_custom(func(a: int, b: int) -> bool: return (shots[a][3] as Image).get_height() > (shots[b][3] as Image).get_height())
	var place := {}
	var x := 0
	var y := 0
	var shelf := 0
	for k: int in order:
		var size := (shots[k][3] as Image).get_size()
		if x + size.x > PAGE_W:
			x = 0
			y += shelf + 2
			shelf = 0
		place[k] = Vector2i(x, y)
		x += size.x + 2
		shelf = maxi(shelf, size.y)
	var page := Image.create(PAGE_W, y + shelf, false, Image.FORMAT_RGBA8)
	var table := {}
	var fps := {}
	for anim: String in anims:
		table[anim] = range(DIRS).map(func(_d: int) -> Array: return [])
		fps[anim] = anims[anim][2]
	for k in shots.size():
		var s: Array = shots[k]
		var img: Image = s[3]
		page.blit_rect(img, Rect2i(Vector2i.ZERO, img.get_size()), place[k])
		(table[s[0]][s[1]] as Array).append([0, place[k].x, place[k].y, img.get_width(), img.get_height(), s[4], s[5]])
	var layer := "folk_" + id
	page.save_png(OUT + layer + ".png")
	var out := FileAccess.open(OUT + layer + ".json", FileAccess.WRITE)
	out.store_string(JSON.stringify({"scale": 2, "pages": [layer + ".png"], "anims": table, "fps": fps}))
	print(layer, " ", page.get_size())
