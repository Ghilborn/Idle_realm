class_name SpriteBaker
extends RefCounted
## PROTOTYPE: bakes the male hero's default look into sprite sheets on the device, from compact 3D
## voxel-part data (data/bake/hero_m_default.json, written by tools/blender/bake_export.py) instead of
## shipping Blender-rendered sheets. Same camera as tools/blender/common.py camera() (2:1 diamonds,
## 30 degree elevation, 90.51 px per world unit = art scale 2, 256 px frames, feet at (128, 196)),
## light from the upper left, same sheet format as assets/rendered/layers (trimmed frames, shelf-packed
## pages, marker alpha 254/253/252/247/248 for the tint zones).
##
## Off by default: data/baking.json {"enabled": false}; the launch option --bake turns it on for one run.
## `Renderer` (a Node) does the drawing, one frame per three ticks, never blocking the main thread
## for more than one 256x256 readback. The logic here (data, poses, camera, packing) is plain RefCounted
## code and runs headless, which is what tests/test_sprite_baker.gd checks.

const CONFIG_PATH := "res://data/baking.json"
const DATA_PATH := "res://data/bake/hero_m_default.json"
const DISK_DIR := "user://looks"
const BAKE_VERSION := 1
const FRAME := 256
const ANCHOR := Vector2i(128, 196)
const PX_PER_UNIT := 64.0 / 1.41421356237 * 2.0  # TILE_W / sqrt(2), at art scale 2
const PAGE := 4096
const MARKERS: Array[int] = [254, 253, 252, 247, 248]  # colour zones 0..4 (hero_base/rig.py MARKERS)
const DEFAULT_LOOK: Array[String] = ["hero_m_base", "hero_m_shirt_traveller", "hero_m_legs_traveller", "hero_m_hair_tousled"]
const ANIM_ORDER: Array[String] = ["stance", "fish_wait"]
const DIR_NAMES: Array[String] = ["w", "nw", "n", "ne", "e", "se", "s", "sw"]

static var active: bool = _flag()
static var yaw_sign := 1.0
static var yaw_offset := 45.0  # found by sweeping against the Blender sheets (silhouette mismatch 12k px -> 1.3k)
static var _data: SpriteBaker
static var _sheets: Dictionary = {}  # look key -> {pages: Array[Image], anims: Dictionary}
static var _renderer: Renderer
static var _pending: Dictionary = {}

# ---- one look's data (instance) ---------------------------------------------------------------
var joint_parent: PackedInt32Array = PackedInt32Array()
var joint_names: Array[String] = []
var yaws: PackedFloat64Array = PackedFloat64Array()
var anim_data: Dictionary = {}  # name -> {n, m: Array[PackedFloat32Array], s: Array}
var parts: Array[Dictionary] = []  # {j, z, n, v: PackedVector3Array (unique), q: PackedInt32Array, c: PackedByteArray, w, skinned}
var data_md5 := ""


## True when the flag is on (data/baking.json or --bake).
static func _flag() -> bool:
	if OS.get_cmdline_user_args().has("--bake"):
		return true
	var f := FileAccess.open(CONFIG_PATH, FileAccess.READ)
	if f == null:
		return false
	var d: Variant = JSON.parse_string(f.get_as_text())
	return d is Dictionary and bool((d as Dictionary).get("enabled", false))


static func data() -> SpriteBaker:
	if _data == null:
		_data = SpriteBaker.new()
		_data.load_file(DATA_PATH)
	return _data


## Godot's axes from Blender's: (x, y, z) -> (x, z, -y), a proper rotation.
static func axes() -> Basis:
	return Basis(Vector3(1, 0, 0), Vector3(0, 0, -1), Vector3(0, 1, 0))


static func to_godot(v: Vector3) -> Vector3:
	return Vector3(v.x, v.z, -v.y)


## The camera basis (columns: screen right, screen up, toward the viewer) in Godot axes.
static func camera_basis() -> Basis:
	var r := Basis(Vector3(0, 0, 1), deg_to_rad(45.0)) * Basis(Vector3(1, 0, 0), deg_to_rad(90.0 - 30.0))
	return Basis(to_godot(r.x), to_godot(r.y), to_godot(r.z))


## The camera's transform: the world origin lands at ANCHOR in a FRAME x FRAME image.
static func camera_transform() -> Transform3D:
	var b := camera_basis()
	var lift := float(ANCHOR.y - FRAME / 2) / PX_PER_UNIT  # the origin is 68 px below the centre: look that far above it
	return Transform3D(b, b.y * lift + b.z * 60.0)


## Where a point (Godot axes, world units, the hero's feet at the origin) lands in the frame, in pixels.
static func project(p: Vector3) -> Vector2:
	var b := camera_basis()
	return Vector2(ANCHOR.x + p.dot(b.x) * PX_PER_UNIT, ANCHOR.y - p.dot(b.y) * PX_PER_UNIT)


func load_file(path: String) -> void:
	var f := FileAccess.open(path, FileAccess.READ)
	assert(f != null, "SpriteBaker: missing " + path)
	var text := f.get_as_text()
	data_md5 = text.md5_text()
	var d: Dictionary = JSON.parse_string(text)
	var scale := float(d["pos_scale"])
	yaws = PackedFloat64Array(d["yaws"])
	for i in yaws.size():
		yaws[i] = yaw_sign * yaws[i] + deg_to_rad(yaw_offset)
	for j: Dictionary in d["joints"]:
		joint_names.append(String(j["n"]))
		joint_parent.append(int(j["p"]))
	for name: String in d["anims"]:
		var a: Dictionary = d["anims"][name]
		var ms: Array = []
		for fr: Array in a["m"]:
			ms.append(PackedFloat32Array(fr))
		anim_data[name] = {"n": int(a["n"]), "m": ms, "s": a.get("s", [])}
	for p: Dictionary in d["parts"]:
		var raw := Marshalls.base64_to_raw(String(p["v"]))
		var verts := PackedVector3Array()
		verts.resize(raw.size() / 6)
		for i in verts.size():
			verts[i] = to_godot(Vector3(raw.decode_s16(i * 6), raw.decode_s16(i * 6 + 2), raw.decode_s16(i * 6 + 4)) / scale)
		var qraw := Marshalls.base64_to_raw(String(p["q"]))
		var idx := PackedInt32Array()
		idx.resize(qraw.size() / 2)
		for i in idx.size():
			idx[i] = qraw.decode_u16(i * 2)
		var part := {"j": int(p["j"]), "z": int(p["z"]), "n": int(p["n"]), "v": verts, "q": idx,
			"c": Marshalls.base64_to_raw(String(p["c"])), "skinned": p.has("w")}
		if p.has("w"):
			part["w"] = Marshalls.base64_to_raw(String(p["w"]))
			part["nb"] = (p["bones"] as Array).size()
		parts.append(part)


## The part's mesh in joint space: four own vertices a quad (a colour each), two triangles, linear colours.
## Skinned parts carry their five bone weights in CUSTOM0 (4) and CUSTOM1 (1).
func part_mesh(part: Dictionary) -> ArrayMesh:
	var n: int = part["n"]
	var uv: PackedVector3Array = part["v"]
	var q: PackedInt32Array = part["q"]
	var cb: PackedByteArray = part["c"]
	var verts := PackedVector3Array()
	verts.resize(n * 4)
	var cols := PackedColorArray()
	cols.resize(n * 4)
	var idx := PackedInt32Array()
	idx.resize(n * 6)
	var skinned: bool = part["skinned"]
	var w: PackedByteArray = part.get("w", PackedByteArray())
	var nb: int = part.get("nb", 0)
	var c0 := PackedFloat32Array()
	var c1 := PackedFloat32Array()
	if skinned:
		c0.resize(n * 16)
		c1.resize(n * 16)
	for k in n:
		var col := Color(cb[k * 3] / 255.0, cb[k * 3 + 1] / 255.0, cb[k * 3 + 2] / 255.0).srgb_to_linear()
		for c in 4:
			var vi := q[k * 4 + c]
			verts[k * 4 + c] = uv[vi]
			cols[k * 4 + c] = col
			if skinned:
				var o := (k * 4 + c) * 4
				for b in 4:
					c0[o + b] = w[vi * nb + b] / 255.0
				c1[o] = w[vi * nb + 4] / 255.0
		idx[k * 6] = k * 4
		idx[k * 6 + 1] = k * 4 + 1
		idx[k * 6 + 2] = k * 4 + 2
		idx[k * 6 + 3] = k * 4
		idx[k * 6 + 4] = k * 4 + 2
		idx[k * 6 + 5] = k * 4 + 3
	var arrays: Array = []
	arrays.resize(Mesh.ARRAY_MAX)
	arrays[Mesh.ARRAY_VERTEX] = verts
	arrays[Mesh.ARRAY_COLOR] = cols
	arrays[Mesh.ARRAY_INDEX] = idx
	var flags := 0
	if skinned:
		arrays[Mesh.ARRAY_CUSTOM0] = c0  # four weights a vertex; CUSTOM1 holds the fifth in its x
		arrays[Mesh.ARRAY_CUSTOM1] = c1
		flags = (Mesh.ARRAY_CUSTOM_RGBA_FLOAT << Mesh.ARRAY_FORMAT_CUSTOM0_SHIFT) | (Mesh.ARRAY_CUSTOM_RGBA_FLOAT << Mesh.ARRAY_FORMAT_CUSTOM1_SHIFT)
	var mesh := ArrayMesh.new()
	mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays, [], {}, flags)
	return mesh


## Joint transforms of one frame at yaw 0 (Godot axes), in joint order.
func joint_transforms(anim: String, frame: int) -> Array[Transform3D]:
	var m: PackedFloat32Array = (anim_data[anim]["m"] as Array)[frame]
	var out: Array[Transform3D] = []
	for j in joint_names.size():
		out.append(_conv(m, j * 12))
	return out


## Skin matrices (5 bones) of the skinned part `k` (order of skinned parts) at one frame.
func skin_matrices(anim: String, frame: int, k: int) -> Array[Transform3D]:
	var s: Array = (anim_data[anim]["s"] as Array)[frame]
	var m := PackedFloat32Array(s[k])
	var out: Array[Transform3D] = []
	for b in m.size() / 12:
		out.append(_conv(m, b * 12))
	return out


static func _conv(m: PackedFloat32Array, o: int) -> Transform3D:
	var bb := Basis(Vector3(m[o], m[o + 3], m[o + 6]), Vector3(m[o + 1], m[o + 4], m[o + 7]), Vector3(m[o + 2], m[o + 5], m[o + 8]))
	var p := axes()
	return Transform3D(p * bb * p.transposed(), p * Vector3(m[o + 9], m[o + 10], m[o + 11]))


## Cheap fingerprint of one posed frame (anim, facing row, frame): the projected first corner of every
## part, in pixels. No GPU: used by the test for determinism and the camera.
func frame_signature(anim: String, row: int, frame: int) -> int:
	var xf := joint_transforms(anim, frame)
	var yaw := Transform3D(Basis(Vector3.UP, yaws[row]), Vector3.ZERO)
	var h := 17
	var si := 0
	for p: Dictionary in parts:
		var uv: PackedVector3Array = p["v"]
		var t := Transform3D.IDENTITY if int(p["j"]) < 0 else xf[int(p["j"])]
		for pick in [0, uv.size() / 2, uv.size() - 1]:
			var s := project(yaw * (t * uv[pick]))
			h = hash([h, roundi(s.x * 100.0), roundi(s.y * 100.0)])
		if p["skinned"]:
			si += 1
	return h


## Anim names/frame counts the data has.
func frame_count(anim: String) -> int:
	return int(anim_data[anim]["n"])


# ---- sheets ------------------------------------------------------------------------------------

## Collects rendered 256x256 frames, trims them and shelf-packs them into pages like render_layers.py pack().
class Sheet:
	extends RefCounted
	var crops: Array = []  # [anim, row, i, Image or null, ox, oy]

	func add(anim: String, row: int, i: int, img: Image) -> void:
		var r := img.get_used_rect()
		if r.size == Vector2i.ZERO:
			crops.append([anim, row, i, null, 0, 0])
			return
		crops.append([anim, row, i, img.get_region(r), r.position.x - SpriteBaker.ANCHOR.x, r.position.y - SpriteBaker.ANCHOR.y])

	## {"scale": 2, "images": [Image], "anims": {anim: [[ [page, x, y, w, h, ox, oy] per frame ] per row]}}
	func pack() -> Dictionary:
		var page := SpriteBaker.PAGE
		var x := 0
		var y := 0
		var shelf := 0
		var page_h: Array[int] = [0]
		var place: Array = []
		for c: Array in crops:
			var img: Image = c[3]
			if img == null:
				place.append([0, 0, 0])
				continue
			if x + img.get_width() + 2 > page:
				x = 0
				y += shelf + 2
				shelf = 0
			if y + img.get_height() > page:
				page_h.append(0)
				x = 0
				y = 0
				shelf = 0
			place.append([page_h.size() - 1, x, y])
			page_h[page_h.size() - 1] = maxi(page_h[page_h.size() - 1], y + img.get_height())
			x += img.get_width() + 2
			shelf = maxi(shelf, img.get_height())
		var images: Array[Image] = []
		for h in page_h:
			images.append(Image.create(page, maxi(1, h), false, Image.FORMAT_RGBA8))
		var anims := {}
		for k in crops.size():
			var c: Array = crops[k]
			var img: Image = c[3]
			var e: Array = [0, 0, 0, 0, 0, 0, 0]
			if img != null:
				var pl: Array = place[k]
				images[int(pl[0])].blit_rect(img, Rect2i(Vector2i.ZERO, img.get_size()), Vector2i(int(pl[1]), int(pl[2])))
				e = [int(pl[0]), int(pl[1]), int(pl[2]), img.get_width(), img.get_height(), int(c[4]), int(c[5])]
			var rows: Array = anims.get(c[0], [])
			if rows.is_empty():
				for r in 8:
					rows.append([])
				anims[c[0]] = rows
			(rows[int(c[1])] as Array).append(e)
		return {"scale": 2, "images": images, "anims": anims}


# ---- the look key, cache and the HeroSprites hook ----------------------------------------------

static func is_default_look(layers: Array[String]) -> bool:
	if layers.size() != DEFAULT_LOOK.size():
		return false
	for l in DEFAULT_LOOK:
		if not layers.has(l):
			return false
	return true


static func look_key(layers: Array[String]) -> String:
	var l := layers.duplicate()
	l.sort()
	return ("%s|v%d|%s" % [",".join(l), BAKE_VERSION, data().data_md5]).md5_text()


static func disk_path(key: String) -> String:
	return "%s/bake_%s.look" % [DISK_DIR, key]


## The kept sheet of a look (memory, then user://looks/), or {}.
static func baked(key: String) -> Dictionary:
	if _sheets.has(key):
		return _sheets[key]
	var path := disk_path(key)
	if not FileAccess.file_exists(path):
		return {}
	var bytes := FileAccess.get_file_as_bytes(path)
	if bytes.size() < 8:
		return {}
	var size := bytes.decode_u32(0)
	var raw := bytes.slice(4).decompress(size, FileAccess.COMPRESSION_ZSTD)
	var v: Variant = bytes_to_var(raw) if raw.size() == size else null
	if not (v is Dictionary) or int((v as Dictionary).get("version", 0)) != BAKE_VERSION:
		return {}
	var images: Array[Image] = []
	for p: Array in (v as Dictionary)["pages"]:
		images.append(Image.create_from_data(int(p[0]), int(p[1]), false, Image.FORMAT_RGBA8, p[2]))
	_sheets[key] = {"scale": 2, "images": images, "anims": (v as Dictionary)["anims"]}
	return _sheets[key]


static func store(key: String, sheet: Dictionary) -> void:
	_sheets[key] = sheet
	DirAccess.make_dir_recursive_absolute(DISK_DIR)
	var pages: Array = []
	for img: Image in sheet["images"]:
		pages.append([img.get_width(), img.get_height(), img.get_data()])
	var raw := var_to_bytes({"version": BAKE_VERSION, "pages": pages, "anims": sheet["anims"]})
	var out := PackedByteArray()
	out.resize(4)
	out.encode_u32(0, raw.size())
	out.append_array(raw.compress(FileAccess.COMPRESSION_ZSTD))
	var f := FileAccess.open(disk_path(key), FileAccess.WRITE)
	if f != null:
		f.store_buffer(out)


## HeroSprites.build() hook. Flag off: returns `frames` untouched (the same object). Flag on and the look
## is the default male one: its stance frames are swapped for the baked ones when they exist, else the
## look is queued to bake (the existing sheets keep showing until a later build finds the baked sheet).
static func overlay(frames: SpriteFrames, layers: Array[String], weapon: String) -> SpriteFrames:
	if not active or frames == null or weapon != "" or not is_default_look(layers):
		return frames
	var key := look_key(layers)
	var sheet := baked(key)
	if sheet.is_empty():
		request(key)
		return frames
	var sc := HeroSprites.frames_scale(frames)
	var virtual := HeroSprites.VIRTUAL * sc
	var anchor := HeroSprites.VIRTUAL_ANCHOR * sc
	var texes: Array[ImageTexture] = []
	for img: Image in sheet["images"]:
		texes.append(ImageTexture.create_from_image(img))
	# (only stance: a fish_wait sheet has no rod, which the old layers add)
	for row in 8:
		var anim_name := "stance_%s" % DIR_NAMES[row]
		if not frames.has_animation(anim_name) or not (sheet["anims"] as Dictionary).has("stance"):
			continue
		var list: Array = ((sheet["anims"] as Dictionary)["stance"] as Array)[row]
		frames.clear(anim_name)
		for e: Array in list:
			var at := AtlasTexture.new()
			at.atlas = texes[int(e[0])]
			at.region = Rect2(int(e[1]), int(e[2]), int(e[3]), int(e[4]))
			at.margin = Rect2(Vector2(int(e[5]), int(e[6])) + anchor, virtual - Vector2(int(e[3]), int(e[4])))
			at.filter_clip = true
			frames.add_frame(anim_name, at)
	return frames


## Queues baking the default look (main thread; deferred when called from a worker). No-op headless.
static func request(key: String) -> void:
	if DisplayServer.get_name() == "headless" or _pending.has(key):
		return
	_pending[key] = true
	_start_job.call_deferred(key)


static func _start_job(key: String) -> void:
	var tree := Engine.get_main_loop() as SceneTree
	if tree == null:
		return
	if _renderer == null or not is_instance_valid(_renderer):
		_renderer = Renderer.new()
		tree.root.add_child(_renderer)
	_renderer.done.connect(_stored.bind(key), CONNECT_ONE_SHOT)
	_renderer.start(data(), ANIM_ORDER)


static func _stored(sheet: Dictionary, _stats: Dictionary, key: String) -> void:
	store(key, sheet)
	_pending.erase(key)


# ---- the SubViewport renderer ------------------------------------------------------------------

const SHADER := """
shader_type spatial;
render_mode unshaded, cull_disabled, depth_draw_opaque;
uniform bool skinned = false;
uniform mat4 skin[5];
uniform bool zone_pass = false;
uniform float zone_value = 0.0;
uniform vec3 sun = vec3(-0.694, 0.509, 0.509);
uniform vec3 fill_dir = vec3(0.6, -0.2, 0.8);
uniform vec3 ambient = vec3(0.32, 0.34, 0.385);
uniform float k_sun = 0.80;
uniform vec3 k_fill = vec3(0.065, 0.072, 0.088);
float lin(float v) { return v <= 0.04045 ? v / 12.92 : pow((v + 0.055) / 1.055, 2.4); }
void vertex() {
	if (skinned) {
		vec4 p = vec4(VERTEX, 1.0);
		float w[5] = float[5](CUSTOM0.x, CUSTOM0.y, CUSTOM0.z, CUSTOM0.w, CUSTOM1.x);
		vec3 acc = vec3(0.0);
		for (int i = 0; i < 5; i++) { acc += w[i] * (skin[i] * p).xyz; }
		VERTEX = acc;
	}
}
void fragment() {
	if (zone_pass) {
		ALBEDO = vec3(lin(zone_value));
	} else {
		vec3 n = normalize(cross(dFdx(VERTEX), dFdy(VERTEX)));
		if (n.z < 0.0) { n = -n; }
		float s = max(dot(n, normalize(sun)), 0.0);
		float f = max(dot(n, normalize(fill_dir)), 0.0);
		ALBEDO = COLOR.rgb * (ambient + k_sun * s + k_fill * f);
	}
}
"""

const COMPOSE := """
shader_type canvas_item;
uniform sampler2D col : filter_nearest;
uniform sampler2D zon : filter_nearest;
uniform bool unpremultiply = false;
void fragment() {
	vec4 c = texture(col, UV);
	vec4 z = texture(zon, UV);
	float a = c.a;
	vec3 rgb = (unpremultiply && a > 0.0) ? min(c.rgb / a, vec3(1.0)) : c.rgb;
	float zm = z.a > 0.5 ? floor(z.r * 255.0 + 0.5) : 0.0;
	float oa = (zm > 0.0 && a > 0.95) ? zm / 255.0 : (a > 0.9 ? 1.0 : a);
	COLOR = vec4(rgb, oa);
}
"""


class Renderer:
	extends Node
	## Renders the poses one frame per three ticks: tick 1 draws colour and zone passes, tick 2 composes them,
	## tick 3 reads the 256x256 result back (the only wait on the GPU) and packs it.
	signal done(sheet: Dictionary, stats: Dictionary)
	var bake: SpriteBaker
	var col_vp: SubViewport
	var zon_vp: SubViewport
	var cmp_vp: SubViewport
	var col_fig: Node3D
	var zon_fig: Node3D
	var col_inst: Array[MeshInstance3D] = []
	var zon_inst: Array[MeshInstance3D] = []
	var col_mats: Array[ShaderMaterial] = []
	var zon_mats: Array[ShaderMaterial] = []
	var cmp_mat: ShaderMaterial
	var jobs: Array = []  # [anim, row, i]
	var sheet := SpriteBaker.Sheet.new()
	var state := 0
	var cur: Array = []
	var running := false
	var unpremultiply := false
	var stats := {"frames": 0, "pose_us": 0, "read_us": 0, "pack_us": 0, "wall_us": 0, "setup_ms": 0.0}
	var t_start := 0

	func _ready() -> void:
		process_mode = Node.PROCESS_MODE_ALWAYS

	func setup(b: SpriteBaker) -> void:
		var t0 := Time.get_ticks_usec()
		bake = b
		var shader := Shader.new()
		shader.code = SpriteBaker.SHADER
		var meshes: Array[ArrayMesh] = []
		for p: Dictionary in b.parts:
			meshes.append(b.part_mesh(p))
		col_vp = _viewport(true)
		zon_vp = _viewport(false)
		col_fig = _fill(col_vp, meshes, shader, false)
		zon_fig = _fill(zon_vp, meshes, shader, true)
		cmp_vp = SubViewport.new()
		cmp_vp.size = Vector2i(SpriteBaker.FRAME, SpriteBaker.FRAME)
		cmp_vp.transparent_bg = true
		cmp_vp.disable_3d = true
		cmp_vp.render_target_update_mode = SubViewport.UPDATE_DISABLED
		var rect := ColorRect.new()
		rect.size = Vector2(SpriteBaker.FRAME, SpriteBaker.FRAME)
		cmp_mat = ShaderMaterial.new()
		cmp_mat.shader = Shader.new()
		cmp_mat.shader.code = SpriteBaker.COMPOSE
		cmp_mat.set_shader_parameter("col", col_vp.get_texture())
		cmp_mat.set_shader_parameter("zon", zon_vp.get_texture())
		cmp_mat.set_shader_parameter("unpremultiply", unpremultiply)
		rect.material = cmp_mat
		cmp_vp.add_child(rect)
		add_child(cmp_vp)
		stats["setup_ms"] = (Time.get_ticks_usec() - t0) / 1000.0

	func _viewport(aa: bool) -> SubViewport:
		var vp := SubViewport.new()
		vp.size = Vector2i(SpriteBaker.FRAME, SpriteBaker.FRAME)
		vp.transparent_bg = true
		vp.own_world_3d = true
		vp.msaa_3d = Viewport.MSAA_8X if aa else Viewport.MSAA_DISABLED
		vp.render_target_update_mode = SubViewport.UPDATE_DISABLED
		var cam := Camera3D.new()
		cam.projection = Camera3D.PROJECTION_ORTHOGONAL
		cam.keep_aspect = Camera3D.KEEP_HEIGHT
		cam.size = float(SpriteBaker.FRAME) / SpriteBaker.PX_PER_UNIT
		cam.near = 0.1
		cam.far = 200.0
		cam.transform = SpriteBaker.camera_transform()
		vp.add_child(cam)
		add_child(vp)
		cam.make_current()
		return vp

	func _fill(vp: SubViewport, meshes: Array[ArrayMesh], shader: Shader, zone: bool) -> Node3D:
		var fig := Node3D.new()
		vp.add_child(fig)
		for k in meshes.size():
			var p: Dictionary = bake.parts[k]
			var mi := MeshInstance3D.new()
			mi.mesh = meshes[k]
			mi.extra_cull_margin = 2.0
			var mat := ShaderMaterial.new()
			mat.shader = shader
			mat.set_shader_parameter("skinned", p["skinned"])
			mat.set_shader_parameter("zone_pass", zone)
			if zone:
				mat.set_shader_parameter("zone_value", 0.0 if int(p["z"]) < 0 else SpriteBaker.MARKERS[int(p["z"])] / 255.0)
			mi.material_override = mat
			fig.add_child(mi)
			if zone:
				zon_inst.append(mi)
				zon_mats.append(mat)
			else:
				col_inst.append(mi)
				col_mats.append(mat)
		return fig

	func start(b: SpriteBaker, anims: Array) -> void:
		if bake == null:
			setup(b)
		jobs.clear()
		for a: String in anims:
			for row in 8:
				for i in b.frame_count(a):
					jobs.append([a, row, i])
		sheet = SpriteBaker.Sheet.new()
		stats["frames"] = 0
		stats["pose_us"] = 0
		stats["read_us"] = 0
		stats["pack_us"] = 0
		state = 0
		running = true
		t_start = Time.get_ticks_usec()

	func pose(anim: String, row: int, i: int) -> void:
		var xf := bake.joint_transforms(anim, i)
		var fig_t := Transform3D(Basis(Vector3.UP, bake.yaws[row]), Vector3.ZERO)
		col_fig.transform = fig_t
		zon_fig.transform = fig_t
		var skin_k := 0
		for k in bake.parts.size():
			var p: Dictionary = bake.parts[k]
			var t := Transform3D.IDENTITY if int(p["j"]) < 0 else xf[int(p["j"])]
			col_inst[k].transform = t
			zon_inst[k].transform = t
			if p["skinned"]:
				var sm := bake.skin_matrices(anim, i, skin_k)
				var arr: Array = []
				for m in sm:
					arr.append(Projection(m))
				col_mats[k].set_shader_parameter("skin", arr)
				zon_mats[k].set_shader_parameter("skin", arr)
				skin_k += 1

	## One tick of work. Public so tools can drive it without waiting for the engine's loop.
	func tick() -> void:
		if not running:
			return
		match state:
			0:
				var t0 := Time.get_ticks_usec()
				cur = jobs[0]
				pose(cur[0], cur[1], cur[2])
				col_vp.render_target_update_mode = SubViewport.UPDATE_ONCE
				zon_vp.render_target_update_mode = SubViewport.UPDATE_ONCE
				stats["pose_us"] += Time.get_ticks_usec() - t0
				state = 1
			1:
				cmp_vp.render_target_update_mode = SubViewport.UPDATE_ONCE
				state = 2
			2:
				var t0 := Time.get_ticks_usec()
				var img := cmp_vp.get_texture().get_image()
				var t1 := Time.get_ticks_usec()
				img.convert(Image.FORMAT_RGBA8)
				sheet.add(cur[0], cur[1], cur[2], img)
				var t2 := Time.get_ticks_usec()
				stats["read_us"] += t1 - t0
				stats["pack_us"] += t2 - t1
				stats["frames"] += 1
				jobs.pop_front()
				state = 0
				if jobs.is_empty():
					running = false
					stats["wall_us"] = Time.get_ticks_usec() - t_start
					done.emit(sheet.pack(), stats)

	func _process(_delta: float) -> void:
		tick()

	## The last composed frame as an Image (tools).
	func read_frame() -> Image:
		return cmp_vp.get_texture().get_image()
