extends Node
## Makes the sheets of the scenery's horses (tied in town, loose in the fields) from the live 3D horse (Horse3DSprite), in the
## format of HeroSprites' voxel layers: assets/rendered/layers/horse and horse_saddled. The coat and the mane carry the colour-zone
## markers (alpha 254 and 247), so every horse gets its own colours in game. Run it again after the model changed, then import:
##   Godot --path A:\IdleRealm --resolution 320x240 res://tools/bake_horses.tscn

const DIRS := 8
const SCALE := 2
const RES := int(Horses.FRAME) * SCALE
const FEET := Vector2i(RES / 2, RES - int(Horses.FRAME_FEET) * SCALE)
const PAGE_W := 2048
const OUT := "res://assets/rendered/layers/"
## Animation -> [clip, frames, frames per second in game].
const ANIMS := {"stand": ["Stand", 8, 2.6], "walk": ["Walk", 12, 5.0]}
const ZONE_CODE := "shader_type spatial;
render_mode unshaded, cull_disabled, fog_disabled;
uniform vec3 zone = vec3(0.0);
void fragment() { ALBEDO = zone; }"

var _seen: Array[Horse3DSprite] = []
var _zones: Array[Horse3DSprite] = []


func _ready() -> void:
	for list: Array[Horse3DSprite] in [_seen, _zones]:
		for d in DIRS:
			var h := Horse3DSprite.new()
			add_child(h)
			h.set_process(false)
			h.set_resolution(RES)
			h._viewport.render_target_update_mode = SubViewport.UPDATE_ALWAYS
			h._viewport.scaling_3d_scale = 2.0
			h._viewport.mesh_lod_threshold = 0.0  # (the full model in both passes, or the marks would not fit the picture)
			h._viewport.msaa_3d = Viewport.MSAA_4X if list == _seen else Viewport.MSAA_DISABLED
			list.append(h)
	for saddled: bool in [false, true]:
		await _bake(Horses.sheet(saddled), saddled)
	print("Horse sheets: DONE")
	get_tree().quit()


func _bake(layer: String, saddled: bool) -> void:
	for list: Array[Horse3DSprite] in [_seen, _zones]:
		for d in DIRS:
			var h := list[d].horse_3d
			list[d].show_horse({}, d, "stand", saddled)
			h._pivot.scale = Vector3.ONE  # (Horses.dress gives each breed its size)
			for mi in h._meshes:
				if _zone(h, mi) == Vector3(1, 0, 0):
					h._dye(mi, Color("8c8c8c"), 1.0, 2.2, 0.5)  # greys: the tint shader puts the colour in
				elif _zone(h, mi) == Vector3(0, 1, 0):
					h._dye(mi, Color("6e6e6e"), 1.0, 6.0, 0.5)
			if list == _zones:
				_flatten(h)
	var shots: Array = []  # [anim, dir, Image, ox, oy]
	for anim: String in ANIMS:
		var spec: Array = ANIMS[anim]
		for f in int(spec[1]):
			for h: Horse3DSprite in _seen + _zones:
				h.horse_3d.hold(String(spec[0]), float(f) / float(spec[1]))
			await get_tree().process_frame
			await RenderingServer.frame_post_draw
			for d in DIRS:
				shots.append(_shot(anim, d))
	_save(layer, shots)


## Coat red, mane and tail green, the rest (eyes, saddle) blue.
func _zone(h: Horse3D, mi: MeshInstance3D) -> Vector3:
	if not mi in h._meshes or mi.name.contains("eye"):
		return Vector3(0, 0, 1)
	return Vector3(0, 1, 0) if Horse3D.is_hair(mi) else Vector3(1, 0, 0)


func _flatten(h: Horse3D) -> void:
	var shader := Shader.new()
	shader.code = ZONE_CODE
	for mi: MeshInstance3D in h._meshes + h._saddle:
		var mat := ShaderMaterial.new()
		mat.shader = shader
		mat.set_shader_parameter("zone", _zone(h, mi))
		mi.material_override = mat


func _shot(anim: String, d: int) -> Array:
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
			px[i + 3] = 254 if marked and zx[i] > zx[i + 1] and zx[i] > zx[i + 2] else (247 if marked and zx[i + 1] > zx[i] and zx[i + 1] > zx[i + 2] else 255)
	img = Image.create_from_data(RES, RES, false, Image.FORMAT_RGBA8, px)
	var r := img.get_used_rect()
	if r.position.x == 0 or r.position.y == 0 or r.end.x == RES or r.end.y == RES:
		print("  cut off at the frame's edge: ", anim, " ", HeroSprites.DIR_NAMES[d])
	return [anim, d, img.get_region(r), r.position.x - FEET.x, r.position.y - FEET.y]


func _save(layer: String, shots: Array) -> void:
	var order := range(shots.size())
	order.sort_custom(func(a: int, b: int) -> bool: return (shots[a][2] as Image).get_height() > (shots[b][2] as Image).get_height())
	var place := {}
	var x := 0
	var y := 0
	var shelf := 0
	for k: int in order:
		var size := (shots[k][2] as Image).get_size()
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
	for anim: String in ANIMS:
		table[anim] = range(DIRS).map(func(_d: int) -> Array: return [])
		fps[anim] = ANIMS[anim][2]
	for k in shots.size():
		var s: Array = shots[k]
		var img: Image = s[2]
		page.blit_rect(img, Rect2i(Vector2i.ZERO, img.get_size()), place[k])
		# (animal sheets are kept one row, 45 degrees, ahead of the hero's: HeroSprites._build_voxel)
		(table[s[0]][posmod(int(s[1]) - 1, DIRS)] as Array).append([0, place[k].x, place[k].y, img.get_width(), img.get_height(), s[3], s[4]])
	page.save_png(OUT + layer + ".png")
	var out := FileAccess.open(OUT + layer + ".json", FileAccess.WRITE)
	out.store_string(JSON.stringify({"scale": SCALE, "pages": [layer + ".png"], "anims": table, "fps": fps}))
	print(layer, " ", page.get_size())
