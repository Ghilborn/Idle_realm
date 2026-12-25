class_name TextureSizes
extends RefCounted
## Guard for texture sizes: phone GPUs only guarantee 4096 px on a side for 2D textures (many Mali / PowerVR stop at 8192,
## see HANDOVER_tile_sheets.md). Lists the exported PNGs under res://assets with their sizes (export_presets.cfg's exclude
## filters apply), and checks at startup that no atlas the game loaded exceeds what this GPU can make.

const LIMIT := 4096

## The exclude filters of the first export preset, as glob patterns relative to the project folder.
static func export_excludes() -> PackedStringArray:
	var cfg := ConfigFile.new()
	if cfg.load("res://export_presets.cfg") != OK:
		return PackedStringArray()
	for section in cfg.get_sections():
		if section.ends_with(".options"):
			continue
		var raw := String(cfg.get_value(section, "exclude_filter", ""))
		var out := PackedStringArray()
		for p in raw.split(","):
			p = p.strip_edges()
			if p != "":
				out.append(p)
		return out
	return PackedStringArray()


static func is_excluded(path: String, excludes: PackedStringArray) -> bool:
	var rel := path.trim_prefix("res://")
	for p in excludes:
		if rel.match(p):
			return true
	return false


## Width and height from a PNG file's header (IHDR: bytes 16-23), or Vector2i.ZERO if it is not a PNG.
static func png_size(path: String) -> Vector2i:
	var f := FileAccess.open(path, FileAccess.READ)
	if f == null or f.get_length() < 24:
		return Vector2i.ZERO
	f.big_endian = true
	var head := f.get_buffer(8)
	if head.size() < 8 or head[0] != 0x89 or head[1] != 0x50 or head[2] != 0x4E or head[3] != 0x47:
		return Vector2i.ZERO
	f.seek(16)
	var w := f.get_32()
	var h := f.get_32()
	return Vector2i(w, h)


## [{path, size: Vector2i}] of every exported PNG under `root`.
static func list_exported(root: String = "res://assets") -> Array[Dictionary]:
	var out: Array[Dictionary] = []
	var excludes := export_excludes()
	var stack: Array[String] = [root]
	while not stack.is_empty():
		var dir: String = stack.pop_back()
		for sub in DirAccess.get_directories_at(dir):
			stack.append(dir.path_join(sub))
		for file in DirAccess.get_files_at(dir):
			if file.get_extension().to_lower() != "png":
				continue
			var path := dir.path_join(file)
			if is_excluded(path, excludes):
				continue
			out.append({"path": path, "size": _on_gpu(path, png_size(path))})
	out.sort_custom(func(a: Dictionary, b: Dictionary) -> bool: return String(a["path"]) < String(b["path"]))
	return out


## A picture imported as a stack of layers never reaches the GPU as one sheet: what counts is one layer.
static func _on_gpu(path: String, size: Vector2i) -> Vector2i:
	var how := ConfigFile.new()
	if how.load(path + ".import") != OK or how.get_value("remap", "importer", "") != "2d_array_texture":
		return size
	return size / Vector2i(maxi(1, int(how.get_value("params", "slices/horizontal", 1))), maxi(1, int(how.get_value("params", "slices/vertical", 1))))


## Problems found: an exported PNG over LIMIT on a side (there is no allow list any more).
static func violations(list: Array[Dictionary]) -> Array[String]:
	var bad: Array[String] = []
	for e in list:
		var path: String = e["path"]
		var s: Vector2i = e["size"]
		var big := maxi(s.x, s.y)
		if big > LIMIT:
			bad.append("%s is %dx%d (over %d)" % [path, s.x, s.y, LIMIT])
	return bad


## The largest 2D texture this GPU makes (0 when unknown, e.g. headless).
static func gpu_limit() -> int:
	var rd := RenderingServer.get_rendering_device()
	if rd == null:
		return 0
	return rd.limit_get(RenderingDevice.LIMIT_MAX_TEXTURE_SIZE_2D)


## Once at startup: logs the GPU's limit, and warns for every atlas source of `tile_set` whose texture is larger than that.
static func check_loaded(tile_set: TileSet) -> void:
	var lim := gpu_limit()
	print("Idle Realm: GPU max 2D texture size ", lim if lim > 0 else "unknown")
	if lim <= 0 or tile_set == null:
		return
	for i in tile_set.get_source_count():
		var src := tile_set.get_source(tile_set.get_source_id(i)) as TileSetAtlasSource
		if src == null or src.texture == null:
			continue
		var s := src.texture.get_size()
		if maxf(s.x, s.y) > lim:
			push_warning("Texture %s is %dx%d, over this GPU's max 2D texture size (%d): it will not draw" % [src.texture.resource_path, int(s.x), int(s.y), lim])
