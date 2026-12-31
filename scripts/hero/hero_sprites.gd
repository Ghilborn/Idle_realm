class_name HeroSprites
extends RefCounted
## Builds SpriteFrames for townsfolk, monsters and animals from their sheets, and the blank timing frames under the live
## 3D hero (hero_clips; Hero3DSprite draws the hero).
##
## An old-style layer is its own 4096x1024 sheet:
## 8 rows = facing directions, 32 columns = frames of all animations, 128x128 per frame.
## We stack the chosen layers into one sheet, then cut it into SpriteFrames.

const DIR := "res://assets/third_party/flare_hero/isometric_hero/"
## Our own pre-rendered sheets (tools/blender/render_characters.py), same layout; used
## per layer when present. Heads and weapons there are already masked where the body is
## in front, so they always stack body, head, weapon.
const RENDERED_DIR := "res://assets/rendered/characters/"
static var use_rendered := true
## Layers the old pack lacks, and what to show instead.
const OLD_STAND_INS := {
	"sword": "longsword", "battle_axe": "shortsword", "spear": "longsword", "bardiche": "greatsword",
	"quarterstaff": "staff", "mage_staff": "greatstaff", "bow": "longbow", "spell_focus": "staff",
	"hatchet": "shortsword",
}
const FRAME := 128
const COLUMNS := 32
const ROWS := 8
## Where the hero's feet touch the ground inside a 128x128 frame.
const ANCHOR := Vector2(64, 98)

## Facing directions in sheet-row order (screen directions).
const DIR_NAMES: Array[String] = ["w", "nw", "n", "ne", "e", "se", "s", "sw"]

## name: [first column, frame count, frames per second, loops]
const ANIMS := {
	"stance": [0, 4, 4.0, true],
	"run": [4, 8, 13.0, true],
	"swing": [12, 4, 10.0, false],
	"block": [16, 2, 6.0, false],
	"die": [18, 6, 8.0, false],
	"cast": [24, 4, 8.0, false],
	"shoot": [28, 4, 8.0, false],
}
## Custom 34-frame boss dancer layout (`crimson_wendigo`, tools/blender/desert_boss/export_wendigo_crouch.py):
## stance 0..5, run 6..13, wide_slash (one-claw lunge) 14..19, lunge_bite (two-hand slam) 20..27, die 28..33.
const DANCER_ANIMS := {
	"stance": [0, 6, 6.0, true],
	"run": [6, 8, 13.0, true],
	"wide_slash": [14, 6, 16.0, false],
	"lunge_bite": [20, 8, 16.0, false],
	"die": [28, 6, 10.0, false],
	"swing": [14, 6, 16.0, false],
}

## Rows where the weapon hand is on the far side of the body, so the weapon is drawn behind.
const WEAPON_BEHIND_ROWS: Array[int] = [0, 1, 2]


## Columns needed for just standing and running (enough for townsfolk).
const WALK_ONLY_COLUMNS := 12

static var _cache: Dictionary = {}  # look key -> SpriteFrames
static var _meta_lock := Mutex.new()  # looks are composed on worker threads


## Like build(), but shares SpriteFrames between characters with the same look,
## so a town full of NPCs doesn't build (and hold in memory) a sheet per person.
static func build_cached(body_layers: Array[String], weapon: String, columns: int = COLUMNS) -> SpriteFrames:
	var key := _look_key(body_layers, weapon, columns)
	if not _cache.has(key):
		_cache[key] = build(body_layers, weapon, columns)
	return _cache[key]


## True when build_cached() has these frames already.
static func is_cached(body_layers: Array[String], weapon: String, columns: int = COLUMNS) -> bool:
	return _cache.has(_look_key(body_layers, weapon, columns))


## Keeps frames made with build() (e.g. on a worker thread) for build_cached(). Main thread only.
static func put_cached(body_layers: Array[String], weapon: String, frames: SpriteFrames, columns: int = COLUMNS) -> void:
	_cache[_look_key(body_layers, weapon, columns)] = frames


static func _look_key(body_layers: Array[String], weapon: String, columns: int = COLUMNS) -> String:
	return "%s|%s|%d" % [",".join(body_layers), weapon, columns]


## Builds SpriteFrames with animations named "<anim>_<dir>", e.g. "run_se".
## `body_layers` are drawn in order (e.g. ["clothes", "male_head1"]); `weapon` may be "".
## `columns` limits how many frames are composed (animations beyond it are skipped).
static func build(body_layers: Array[String], weapon: String, columns: int = COLUMNS) -> SpriteFrames:
	LoadDetail.note("Drawing a figure: " + ", ".join(body_layers) + (" + " + weapon if weapon != "" else ""))
	if weapon == "" and body_layers.size() == 1 and body_layers[0].begins_with(PeopleLook.PREFIX) and _in_models(body_layers[0]):
		return clips_of(body_layers[0], columns <= WALK_ONLY_COLUMNS)
	if not body_layers.is_empty() and has_layer(body_layers[0]):
		return _build_voxel(body_layers, weapon, columns <= WALK_ONLY_COLUMNS)
	var sc := layer_scale(body_layers[0]) if not body_layers.is_empty() else 1.0
	var fs := roundi(FRAME * sc)  # frame size in sheet pixels
	var sheet := compose(body_layers, weapon, columns, fs)
	var tex := ImageTexture.create_from_image(sheet)
	var frames := SpriteFrames.new()
	frames.remove_animation("default")
	if sc != 1.0:
		frames.set_meta("char_scale", sc)
	var anim_table: Dictionary = DANCER_ANIMS if (columns >= 34 and not body_layers.is_empty() and body_layers[0] == "crimson_wendigo") else ANIMS
	var pace := 1.0 if anim_table == DANCER_ANIMS else Walker.PACE
	for anim: String in anim_table:
		var spec: Array = anim_table[anim]
		if int(spec[0]) + int(spec[1]) > columns:
			continue
		for row in ROWS:
			var anim_name := "%s_%s" % [anim, DIR_NAMES[row]]
			frames.add_animation(anim_name)
			frames.set_animation_speed(anim_name, float(spec[2]) * pace)
			frames.set_animation_loop(anim_name, spec[3])
			for i in int(spec[1]):
				var at := AtlasTexture.new()
				at.atlas = tex
				at.region = Rect2((int(spec[0]) + i) * fs, row * fs, fs, fs)
				frames.add_frame(anim_name, at)
	return frames


## Stacks layer sheets into one image, row by row so the weapon can go behind or in front.
## `fs` is the frame size in sheet pixels (FRAME x the sheet's scale).
static func compose(body_layers: Array[String], weapon: String, columns: int = COLUMNS, fs: int = FRAME) -> Image:
	var body: Array[Image] = []
	for layer in body_layers:
		body.append(_load(layer))
	var weapon_img: Image = _load_optional(weapon) if weapon != "" else null
	var behind_rows: Array[int] = []
	if weapon != "" and not is_rendered(weapon):
		behind_rows = WEAPON_BEHIND_ROWS

	var out := Image.create(fs * columns, fs * ROWS, false, Image.FORMAT_RGBA8)
	for row in ROWS:
		var order: Array[Image] = []
		if weapon_img and behind_rows.has(row):
			order.append(weapon_img)
		order.append_array(body)
		if weapon_img and not behind_rows.has(row):
			order.append(weapon_img)
		var strip := Rect2i(0, row * fs, fs * columns, fs)
		for img in order:
			out.blend_rect(img, strip, strip.position)
	return out


## Screen-space direction index (row) for a movement vector on the isometric map.
static func dir_for(screen_delta: Vector2) -> int:
	# Undo the 2:1 isometric squash so map diagonals map onto the 8 rendered directions.
	var angle := atan2(screen_delta.y * 2.0, screen_delta.x)
	return posmod(roundi(angle / (PI / 4.0)) + 4, 8)


## Path of a layer's sheet: our own rendered one when present, else the old pack's
## (with stand-ins for layers the old pack never had).
static func layer_path(layer: String) -> String:
	if use_rendered and ResourceLoader.exists(RENDERED_DIR + layer + ".png"):
		return RENDERED_DIR + layer + ".png"
	return DIR + String(OLD_STAND_INS.get(layer, layer)) + ".png"


## The ART_SCALE of a layer's sheet (default 1): the optional "scale" key of its JSON (voxel
## layers: <name>.json in LAYER_DIR; old-style sheets: <name>.json next to the PNG). Heavier
## sheets are drawn at 1/scale. Painted critter sheets and the old Flare pack are always 1.
static func layer_scale(layer: String) -> float:
	if CritterArt.has(layer):
		return 1.0
	if has_layer(layer):
		return ArtScale.sheet_scale(_meta(layer), "art_scale")
	var path := layer_path(layer)
	if path.begins_with(RENDERED_DIR):
		return ArtScale.sheet_scale(path.get_basename() + ".json")
	return 1.0


## The scale a built SpriteFrames' sheet was rendered at.
static func frames_scale(frames: SpriteFrames) -> float:
	return float(frames.get_meta("char_scale", 1.0)) if frames != null else 1.0


static func is_rendered(layer: String) -> bool:
	return layer_path(layer).begins_with(RENDERED_DIR)


# --- Voxel layers (tools/blender/render_layers.py) ----------------------------------------
# Each layer is a trimmed frame atlas (<name>.png, more pages <name>_1.png...) and
# <name>.json: per animation, per direction row, per frame [page, x, y, w, h, ox, oy], where
# (ox, oy) is the frame's top-left from the anchor (between the feet), in texture pixels at
# TEX_SCALE times world size. Layers stack in order (later ones were rendered with the
# earlier ones held out, so they need no depth sorting); each look is composed once into
# its own atlas. Plate pixels carry alpha 254 so ORE_TINT can recolour them to the metal.

const LAYER_DIR := "res://assets/rendered/layers/"
const TEX_SCALE := 2.0
## Every composed frame sits in a virtual frame this big, anchor at VIRTUAL_ANCHOR.
const VIRTUAL := Vector2(768, 768)
const VIRTUAL_ANCHOR := Vector2(384, 512)
const PAGE := 4096
## Seconds each game animation lasts (frame rates follow from each layer's frame count).
const DURATION := {"stance": 1.0, "run": 0.62, "swing": 0.6, "block": 0.5, "die": 0.8, "cast": 0.55, "shoot": 0.55,
	"wide_slash": 0.38, "lunge_bite": 0.38,
	"fish": 1.0, "fish_wait": 1.6, "fish_nibble": 0.6, "fish_fight": 0.5, "fish_hoist": 0.5, "fish_carry": 0.62,
	"stand": 1.0, "walk": 0.9, "graze": 1.6, "gallop": 0.66}
## Which rendered animation plays as each game animation (first one the layer has).
const SOURCES := {"stance": ["stance"], "run": ["run"], "block": ["block"], "die": ["die"], "cast": ["throw", "cast"],
	"shoot": ["shoot"], "swing": ["swing"], "wide_slash": ["wide_slash", "slash", "swing"],
	"lunge_bite": ["lunge_bite", "stab", "swing"], "stand": ["stand"], "walk": ["walk"], "graze": ["graze"], "gallop": ["gallop"]}
## (Which attack each weapon plays, and what a sheet without it plays instead: data/hero_anim.json.)
const LOOPS := ["stance", "run", "stand", "walk", "graze", "gallop"]
static var _meta_cache: Dictionary = {}
static var _ore_shader: Shader


static func has_layer(layer: String) -> bool:
	return use_rendered and FileAccess.file_exists(LAYER_DIR + layer + ".json")


static func _meta(layer: String) -> Dictionary:
	# The lock guards the cache only, never the loading: a worker's get_image() needs the main thread.
	_meta_lock.lock()
	var known: Dictionary = _meta_cache.get(layer, {})
	_meta_lock.unlock()
	if not known.is_empty():
		return known
	var f := FileAccess.open(LAYER_DIR + layer + ".json", FileAccess.READ)
	var m: Dictionary = JSON.parse_string(f.get_as_text()) if f else {}
	var pages: Array[Image] = []
	for p: String in m.get("pages", []):
		pages.append(_page_image(p, m))
	m["images"] = pages
	var masks: Array[Image] = []
	for p: String in m.get("masks", []):  # metal weapon pixels (alpha 253), restored after blending
		masks.append(_page_image(p, m))
	m["mask_images"] = masks
	_meta_lock.lock()
	if not m.has("broken"):  # (a page that couldn't be read is tried again next time)
		_meta_cache[layer] = m
	_meta_lock.unlock()
	return m


## A layer page as RGBA8 pixels. If it can't be read (get_image can come back empty on a worker while the
## game is busy or closing) the page is left clear and `m` is marked "broken".
static func _page_image(page: String, m: Dictionary) -> Image:
	var tex: Texture2D = _brought.get(page)
	if tex == null:
		tex = load(LAYER_DIR + page) as Texture2D
	var img: Image = tex.get_image() if tex != null else null
	if img == null:
		push_warning("HeroSprites: could not read layer page %s" % page)
		m["broken"] = true
		var w := tex.get_width() if tex != null else 1
		var h := tex.get_height() if tex != null else 1
		return Image.create(w, h, false, Image.FORMAT_RGBA8)
	if img.is_compressed():
		img.decompress()
	img.convert(Image.FORMAT_RGBA8)
	return img


static var _brought := {}  # page -> its texture, or null while it loads


## Loads the pages of a look ahead, for build() on a worker thread. A picture that a worker loads by itself is never let go again by the engine (44 MB for a
## wolf); one that the main thread asked for is. Main thread only: ask every frame until it says true, and call put_away() when the look is made.
static func bring(body_layers: Array[String], weapon: String, columns: int) -> bool:
	var layers: Array[String] = []
	for l in body_layers + ([weapon] as Array[String]):
		if l != "" and has_layer(l):
			layers.append(l)
	if layers.is_empty() or disk_cache and FileAccess.file_exists(_disk_path(layers, columns <= WALK_ONLY_COLUMNS)):
		return true
	var all := true
	for l in layers:
		var m: Variant = JSON.parse_string(FileAccess.get_file_as_string(LAYER_DIR + l + ".json"))
		for p: String in (m.get("pages", []) + m.get("masks", []) if m is Dictionary else []):
			var path := LAYER_DIR + p
			if not _brought.has(p):
				_brought[p] = null
				ResourceLoader.load_threaded_request(path)
				all = false
			elif _brought[p] == null:
				match ResourceLoader.load_threaded_get_status(path):
					ResourceLoader.THREAD_LOAD_LOADED:
						_brought[p] = ResourceLoader.load_threaded_get(path)
					ResourceLoader.THREAD_LOAD_IN_PROGRESS:
						all = false
	return all


static func put_away() -> void:
	_brought = {}


const UNUSED := 180.0  # seconds
const ONE_HOLDER := 3  # what get_reference_count says of something that only _cache holds (the asking counts twice)
static var _asked_at := {}  # look key -> when somebody last wanted to have it ready, in seconds


## Is the look made? Asked before one is needed: those that nobody wears and nobody asked for in a while are let go (60 MB each; they are made again from the
## disk, on a worker thread).
static func is_ready(key: String) -> bool:
	_asked_at[key] = Time.get_ticks_msec() / 1000.0
	return _cache.has(key)


static func let_go() -> void:
	var now := Time.get_ticks_msec() / 1000.0
	for key: String in _asked_at.keys():
		if now - _asked_at[key] > UNUSED and _cache.has(key) and (_cache[key] as SpriteFrames).get_reference_count() <= ONE_HOLDER:
			_cache.erase(key)
			_asked_at.erase(key)


## Frees one layer's decoded pages (safe while worker threads compose looks).
static func release_layer(layer: String) -> void:
	_meta_lock.lock()
	_meta_cache.erase(layer)
	_meta_lock.unlock()


## Frees the decoded layer pages (each look keeps its own composed atlas).
static func release_layers() -> void:
	_meta_lock.lock()
	_meta_cache = {}
	_meta_lock.unlock()


## Forgets every composed look and decoded layer (tests call it between tests, so one process
## doesn't keep the sprites of every hero it ever built).
static func clear_caches() -> void:
	_cache.clear()
	release_layers()


## Places a sprite showing `frames` so the feet land on its node's position.
static func fit(sprite: AnimatedSprite2D) -> void:
	var f := sprite.sprite_frames
	var sc := frames_scale(f)
	if f != null and f.has_meta("voxel"):
		sprite.scale = Vector2.ONE / (TEX_SCALE * sc)
		sprite.offset = (VIRTUAL / 2.0 - VIRTUAL_ANCHOR) * sc
		sprite.texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS
	else:
		sprite.scale = Vector2.ONE * ArtScale.draw_scale(sc)
		sprite.offset = (Vector2(FRAME / 2.0, FRAME / 2.0) - ANCHOR) * sc


## Slots whose gear shows the colour of the ore or leather it is made of, by the alpha that marks
## their pixels in the sheets: 254, 253, 252, ... (shaders/ore_tint.gdshader, tools/blender/hero_base/pieces_armor.py).
const TINT_SLOTS: Array[String] = ["armor", "weapon", "legs", "hands", "feet", "head", "skin", "hair"]


## Recolours worn pieces on `sprite`: {slot: [color, color2]}, colours with alpha 0 (or slots left
## out) staying as rendered. No material when nothing is tinted.
static func set_tints(sprite: CanvasItem, tints: Dictionary) -> void:
	var c1 := PackedColorArray()
	var c2 := PackedColorArray()
	var on := PackedFloat32Array()
	var two := PackedFloat32Array()
	var any := false
	for slot in TINT_SLOTS:
		var t: Array = tints.get(slot, [])
		var a: Color = t[0] if t.size() > 0 else Color(0, 0, 0, 0)
		var b: Color = t[1] if t.size() > 1 else Color(0, 0, 0, 0)
		any = any or a.a > 0.0
		c1.append(a)
		c2.append(b if b.a > 0.0 else a)
		on.append(1.0 if a.a > 0.0 else 0.0)
		two.append(1.0 if b.a > 0.0 else 0.0)
	if not any:
		sprite.material = null
		return
	if _ore_shader == null:
		_ore_shader = load("res://shaders/ore_tint.gdshader")
	var m := sprite.material as ShaderMaterial
	if m == null or m.shader != _ore_shader:
		m = ShaderMaterial.new()
		m.shader = _ore_shader
		sprite.material = m
	m.set_shader_parameter("tint", c1)
	m.set_shader_parameter("tint2", c2)
	m.set_shader_parameter("on", on)
	m.set_shader_parameter("two_tone", two)


## The attack a weapon layer swings with (data/hero_anim.json "weapon_anim").
static func attack_of(weapon: String) -> String:
	return String((anim_config().get("weapon_anim", {}) as Dictionary).get(weapon, "slash"))


## The sheet's own animation that plays as `game_anim`, or "". A sheet without the weapon's own attack plays the first it
## has of its "attack_fallback" list.
static func _source(m: Dictionary, game_anim: String, weapon: String) -> String:
	var anims: Dictionary = m.get("anims", {})
	var names: Array = SOURCES.get(game_anim, [game_anim])
	if game_anim == "swing" and weapon != "":
		var attack := attack_of(weapon)
		names = [attack] + (anim_config().get("attack_fallback", {}) as Dictionary).get(attack, []) + names + ["slash"]
	elif game_anim == "swing":
		names = ["slash", "swing", "wide_slash", "lunge_bite"]
	for n: String in names:
		if anims.has(n):
			return n
	return ""


# --- composed sheets kept on disk ---------------------------------------------------------
# Composing a look decodes every layer's atlas and blends each frame (over a second for the
# hero). The packed pages and frame table are kept under user://looks/ and loaded back on the
# next launch. A file is only used while its stamp (app version and the layers' files) matches.

const DISK_DIR := "user://looks"
const DISK_VERSION := 12
const DISK_MAX_BYTES := 160 * 1024 * 1024
## Off in test runs (they compose from nothing).
static var disk_cache := OS.get_environment("IDLEREALM_TEST_CACHE") == ""


static func _disk_path(layers: Array[String], walk_only: bool) -> String:
	return "%s/%s.look" % [DISK_DIR, ("%s|%d" % [",".join(layers), int(walk_only)]).md5_text()]


## What a kept sheet must match: the app version and each layer's files.
static func _disk_stamp(layers: Array[String]) -> String:
	var parts := PackedStringArray([str(DISK_VERSION), str(ProjectSettings.get_setting("application/config/version", ""))])
	for l in layers:
		parts.append(FileAccess.get_md5(LAYER_DIR + l + ".json"))
		if OS.has_feature("editor"):  # (running from source: a re-render can leave the json as it was)
			parts.append(str(FileAccess.get_modified_time(LAYER_DIR + l + ".png")))
	return "|".join(parts)


static func _read_disk(path: String, stamp: String) -> Dictionary:
	if not FileAccess.file_exists(path):
		return {}
	var bytes := FileAccess.get_file_as_bytes(path)
	if bytes.size() < 8:
		return {}
	var size := bytes.decode_u32(0)
	if size == 0 or size > (1 << 30):
		return {}
	var raw := bytes.slice(4).decompress(size, FileAccess.COMPRESSION_ZSTD)
	if raw.size() != size:
		return {}
	var v: Variant = bytes_to_var(raw)
	if not (v is Dictionary) or String((v as Dictionary).get("stamp", "")) != stamp:
		return {}
	return v


## Packs and writes (on a worker when called from the main thread).
static func _write_disk(path: String, packed: Dictionary) -> void:
	var job := func() -> void:
		DirAccess.make_dir_recursive_absolute(DISK_DIR)
		var raw := var_to_bytes(packed)
		var out := PackedByteArray()
		out.resize(4)
		out.encode_u32(0, raw.size())
		out.append_array(raw.compress(FileAccess.COMPRESSION_ZSTD))
		var tmp := "%s.%d.tmp" % [path, OS.get_thread_caller_id()]
		var f := FileAccess.open(tmp, FileAccess.WRITE)
		if f == null:
			return
		f.store_buffer(out)
		f.close()
		if DirAccess.rename_absolute(tmp, path) != OK:  # (another thread has just written it)
			DirAccess.remove_absolute(tmp)
		_trim_disk()
	if OS.get_thread_caller_id() == OS.get_main_thread_id():
		ThreadJobs.start(job, "look cache")
	else:
		job.call()


## Keeps the newest sheets, up to DISK_MAX_BYTES in all.
static func _trim_disk() -> void:
	var files := Array(DirAccess.get_files_at(DISK_DIR)).filter(func(f: String) -> bool: return f.ends_with(".look"))
	files.sort_custom(func(a: String, b: String) -> bool:
		return FileAccess.get_modified_time(DISK_DIR + "/" + a) > FileAccess.get_modified_time(DISK_DIR + "/" + b))
	var total := 0
	for f: String in files:
		var h := FileAccess.open(DISK_DIR + "/" + f, FileAccess.READ)
		total += h.get_length() if h != null else 0
		h = null
		if total > DISK_MAX_BYTES:
			DirAccess.remove_absolute(DISK_DIR + "/" + f)


## SpriteFrames from a packed look: {pages: [[w, h, mipmapped RGBA8 data]], meta, anims}.
static func _frames_from(packed: Dictionary) -> SpriteFrames:
	var texes: Array[ImageTexture] = []
	for p: Array in packed["pages"]:
		texes.append(ImageTexture.create_from_image(Image.create_from_data(int(p[0]), int(p[1]), true, Image.FORMAT_RGBA8, p[2])))
	var frames := SpriteFrames.new()
	frames.remove_animation("default")
	var meta: Dictionary = packed["meta"]
	for k: String in meta:
		frames.set_meta(k, meta[k])
	for a: Array in packed["anims"]:  # [name, loops, fps, [[page, region, margin], ...]]
		var anim_name := String(a[0])
		frames.add_animation(anim_name)
		frames.set_animation_loop(anim_name, bool(a[1]))
		frames.set_animation_speed(anim_name, float(a[2]))
		for fr: Array in a[3]:
			var at := AtlasTexture.new()
			at.atlas = texes[int(fr[0])]
			at.region = fr[1]
			at.margin = fr[2]
			at.filter_clip = true
			frames.add_frame(anim_name, at)
	return frames


## data/hero_anim.json: which attack each weapon plays.
static var _anim_config: Dictionary = {}


static func anim_config() -> Dictionary:
	if _anim_config.is_empty():
		_anim_config = GameData.load_json("res://data/hero_anim.json")
	return _anim_config


## The hero's clips: [frames, loops] (lengths: DURATION). The last six are played with a fishing rod in hand.
const HERO_CLIPS := {"stance": [8, true], "walk": [16, true], "run": [16, true], "swing": [12, false], "block": [8, false], "die": [16, false],
	"cast": [10, false], "shoot": [12, false], "fish": [12, false], "fish_wait": [4, true], "fish_nibble": [4, true],
	"fish_fight": [4, true], "fish_hoist": [5, false], "fish_carry": [8, true]}
static var _hero_clips: Dictionary = {}  # rod held -> SpriteFrames


## The frames of the hero's own sprite: clear pictures that only keep the time of each clip. What is seen is Hero3DSprite;
## fishing, effects and tests without a screen read the clip and frame off this sprite.
static func hero_clips(rod: bool) -> SpriteFrames:
	if not _hero_clips.has(rod):
		var clear := PlaceholderTexture2D.new()
		clear.size = Vector2.ONE
		var frames := SpriteFrames.new()
		frames.remove_animation("default")
		frames.set_meta("voxel", true)
		for clip: String in HERO_CLIPS:
			if clip.begins_with("fish") and not rod:
				continue
			for dir in DIR_NAMES:
				var anim := "%s_%s" % [clip, dir]
				frames.add_animation(anim)
				frames.set_animation_loop(anim, HERO_CLIPS[clip][1])
				frames.set_animation_speed(anim, float(HERO_CLIPS[clip][0]) / float(DURATION[clip]) * Walker.PACE)
				for i in int(HERO_CLIPS[clip][0]):
					frames.add_frame(anim, clear)
		_hero_clips[rod] = frames
	return _hero_clips[rod]


## Is this person of a town drawn as a model (the 3D view)? Then nobody sees the pictures: a dozen megabytes for each look.
static func _in_models(layer: String) -> bool:
	return World3DView.wanted() and DisplayServer.get_name() != "headless" and Crowd.has(layer.trim_prefix(PeopleLook.PREFIX))


## The clips of a sheet as hero_clips() has them: as long as the real ones, clear pictures.
static func clips_of(layer: String, walk_only: bool) -> SpriteFrames:
	var m: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(LAYER_DIR + layer + ".json"))
	var clear := PlaceholderTexture2D.new()
	clear.size = Vector2.ONE
	var frames := SpriteFrames.new()
	frames.remove_animation("default")
	frames.set_meta("voxel", true)
	var sc := ArtScale.sheet_scale(m, "art_scale")
	if sc != 1.0:
		frames.set_meta("char_scale", sc)
	for clip: String in (["stance", "run"] if walk_only else ANIMS.keys()):
		var src := _source(m, clip, "")
		if src == "":
			continue
		for row in ROWS:
			var many: int = (m.anims[src][row] as Array).size()
			var anim := "%s_%s" % [clip, DIR_NAMES[row]]
			frames.add_animation(anim)
			frames.set_animation_loop(anim, LOOPS.has(clip))
			frames.set_animation_speed(anim, float((m.get("fps", {}) as Dictionary).get(clip, many / float(DURATION.get(clip, 0.6)) * Walker.PACE)))
			for i in many:
				frames.add_frame(anim, clear)
	return frames


## Composes voxel layers into one trimmed atlas and cuts it into SpriteFrames (also used
## for animals: their animations are stand / walk / graze).
static func _build_voxel(body_layers: Array[String], weapon: String, walk_only: bool) -> SpriteFrames:
	var layers: Array[String] = []
	for l in body_layers:
		if has_layer(l):
			layers.append(l)
	var weapon_layer := weapon if weapon != "" and has_layer(weapon) else ""
	if weapon_layer != "":
		layers.append(weapon_layer)
	var disk_path := ""
	var stamp := ""
	if disk_cache and not layers.is_empty():
		disk_path = _disk_path(layers, walk_only)
		stamp = _disk_stamp(layers)
		var kept := _read_disk(disk_path, stamp)
		if not kept.is_empty():
			return _frames_from(kept)
	var metas: Array = layers.map(func(l: String) -> Dictionary: return _meta(l))
	var base: Dictionary = metas[0]
	var sc := ArtScale.sheet_scale(base, "art_scale")
	# All layers of one look share the base's art scale: one drawn at another would land at the wrong size and place, so it is left out.
	for k in range(metas.size() - 1, 0, -1):
		if not is_equal_approx(ArtScale.sheet_scale(metas[k], "art_scale"), sc):
			metas.remove_at(k)
			layers.remove_at(k)
	var virtual := VIRTUAL * sc
	var virtual_anchor := VIRTUAL_ANCHOR * sc
	var game_anims: Array = ["stance", "run"] if walk_only else ANIMS.keys()
	var base_anims: Dictionary = base.get("anims", {})
	var is_dancer := not walk_only and (base_anims.has("wide_slash") or base_anims.has("lunge_bite"))
	if is_dancer:
		for extra_anim: String in ["wide_slash", "lunge_bite"]:
			if base_anims.has(extra_anim) and not game_anims.has(extra_anim):
				game_anims.append(extra_anim)
	var animal_rows := base_anims.has("stand")  # animal sheets were rendered one row (45 degrees) ahead of the hero's
	if animal_rows:
		game_anims = ["stand", "walk", "graze", "gallop"]
	# Compose every frame: union of the layers' rects, then each layer blended in order.
	var out_frames: Array = []  # [game_anim, row, i, Image, ox, oy]
	for ga: String in game_anims:
		var src := _source(base, ga, weapon_layer)
		if src == "":
			continue
		for row in ROWS:
			var base_rows: Array = (base_anims[src] as Array)[row]
			for i in base_rows.size():
				var parts: Array = []
				var r := Rect2i()
				for k in metas.size():
					var m: Dictionary = metas[k]
					var s := src if k == 0 else _source(m, ga, weapon_layer)
					if s == "":
						continue
					var rows: Array = (m["anims"][s] as Array)[row]
					if rows.is_empty():
						continue
					var e: Array = rows[mini(i, rows.size() - 1)]
					if int(e[3]) == 0:
						continue
					var er := Rect2i(int(e[5]), int(e[6]), int(e[3]), int(e[4]))
					r = er if r.size == Vector2i.ZERO else r.merge(er)
					parts.append([m, e, er])
				if parts.is_empty():
					out_frames.append([ga, row, i, null, 0, 0])
					continue
				var img := Image.create(r.size.x, r.size.y, false, Image.FORMAT_RGBA8)
				# The base's own markers (skin) are put back at the end, where nothing covers it: blending
				# over marked pixels would leave edges that look like another slot's.
				var bare: Image = null
				for k in parts.size():
					var p: Array = parts[k]
					var e: Array = p[1]
					var src_img: Image = (p[0]["images"] as Array)[int(e[0])]
					var at := (p[2] as Rect2i).position - r.position
					var rect := Rect2i(int(e[1]), int(e[2]), int(e[3]), int(e[4]))
					if k == 0:
						img.blit_rect(src_img, rect, at)  # keeps the plate marker alpha
						var bm: Array = p[0].get("mask_images", [])
						if parts.size() > 1 and int(e[0]) < bm.size():
							bare = Image.create(r.size.x, r.size.y, false, Image.FORMAT_RGBA8)
							bare.blit_rect_mask(src_img, bm[int(e[0])], rect, at)
							img.blend_rect_mask(src_img, bm[int(e[0])], rect, at)
					else:
						img.blend_rect(src_img, rect, at)
						if bare != null:
							var over := src_img.get_region(rect)
							var none := Image.create(over.get_width(), over.get_height(), false, Image.FORMAT_RGBA8)
							bare.blit_rect_mask(none, over, Rect2i(Vector2i.ZERO, over.get_size()), at)
						var mks: Array = p[0].get("mask_images", [])
						if int(e[0]) < mks.size():
							img.blit_rect_mask(src_img, mks[int(e[0])], rect, at)  # keep the weapon marker alpha
				if bare != null:
					img.blit_rect_mask(bare, bare, Rect2i(Vector2i.ZERO, r.size), Vector2i.ZERO)
				out_frames.append([ga, row, i, img, r.position.x, r.position.y])
	# Shelf-pack into pages.
	var pages: Array[Image] = []
	var place: Array = []
	var x := 0
	var y := 0
	var shelf := 0
	var page_h: Array[int] = [0]
	for f: Array in out_frames:
		var img: Image = f[3]
		if img == null:
			place.append([-1, 0, 0])
			continue
		if x + img.get_width() + 2 > PAGE:
			x = 0
			y += shelf + 2
			shelf = 0
		if y + img.get_height() > PAGE:
			page_h.append(0)
			x = 0
			y = 0
			shelf = 0
		place.append([page_h.size() - 1, x, y])
		page_h[page_h.size() - 1] = maxi(page_h[page_h.size() - 1], y + img.get_height())
		x += img.get_width() + 2
		shelf = maxi(shelf, img.get_height())
	for h in page_h:
		pages.append(Image.create(PAGE, maxi(1, h), false, Image.FORMAT_RGBA8))
	for k in out_frames.size():
		var img: Image = out_frames[k][3]
		if img != null:
			pages[place[k][0]].blit_rect(img, Rect2i(Vector2i.ZERO, img.get_size()), Vector2i(place[k][1], place[k][2]))
	var packed_pages: Array = []
	for p in pages:
		p.generate_mipmaps()
		packed_pages.append([p.get_width(), p.get_height(), p.get_data()])
	var meta := {"voxel": true}
	if sc != 1.0:
		meta["char_scale"] = sc
	var anims := {}  # name -> [name, loops, fps, frames]
	for k in out_frames.size():
		var f: Array = out_frames[k]
		var anim_name := "%s_%s" % [f[0], DIR_NAMES[(int(f[1]) + 1) % 8 if animal_rows else int(f[1])]]
		if not anims.has(anim_name):
			anims[anim_name] = [anim_name, LOOPS.has(f[0]), 0.0, []]
		var img: Image = f[3]
		var list: Array = anims[anim_name][3]
		if img == null:
			list.append([0, Rect2(0, 0, 1, 1), Rect2(0, 0, virtual.x - 1, virtual.y - 1)])
		else:
			list.append([place[k][0], Rect2(place[k][1], place[k][2], img.get_width(), img.get_height()),
				Rect2(Vector2(f[4], f[5]) + virtual_anchor, virtual - Vector2(img.get_size()))])
	var fps_override: Dictionary = base.get("fps", {})
	for anim_name: String in anims:
		var ga := anim_name.rsplit("_", true, 1)[0]
		if fps_override.has(ga):
			anims[anim_name][2] = float(fps_override[ga])
		elif is_dancer and DANCER_ANIMS.has(ga):
			anims[anim_name][2] = float((DANCER_ANIMS[ga] as Array)[2])
		else:
			anims[anim_name][2] = (anims[anim_name][3] as Array).size() / float(DURATION.get(ga, 0.6)) * Walker.PACE
	var packed := {"stamp": stamp, "pages": packed_pages, "meta": meta, "anims": anims.values()}
	var built := _frames_from(packed)
	if disk_path != "" and not metas.any(func(m: Dictionary) -> bool: return m.has("broken")):
		_write_disk(disk_path, packed)
	return built


static func _load_optional(layer: String) -> Image:
	var path := layer_path(layer)
	if not ResourceLoader.exists(path):
		return null
	return _load(layer)


static func _load(layer: String) -> Image:
	if CritterArt.has(layer):
		return CritterArt.sheet(layer)  # painted in code (no rendered sheet)
	var tex := load(layer_path(layer)) as Texture2D
	if tex == null:
		push_error("HeroSprites: missing layer %s" % layer)
		return Image.create(FRAME * COLUMNS, FRAME * ROWS, false, Image.FORMAT_RGBA8)
	var img := tex.get_image()
	if img.is_compressed():
		img.decompress()
	img.convert(Image.FORMAT_RGBA8)
	return img
