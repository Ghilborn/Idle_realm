class_name HeroSprites
extends RefCounted
## Builds the hero's animations from Clint Bellanger's pre-rendered "Isometric Hero"
## sprite sheets (CC-BY 3.0, see CREDITS.md).
##
## Each layer (body armour, head, weapon...) is its own 4096x1024 sheet:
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
const OUTFITS_KEPT := 3
static var _outfits: Array[String] = []  # look keys of the hero's last outfits, newest last
static var _meta_lock := Mutex.new()  # outfits are composed on worker threads


## Like build(), but shares SpriteFrames between characters with the same look,
## so a town full of NPCs doesn't build (and hold in memory) a sheet per person.
static func build_cached(body_layers: Array[String], weapon: String, columns: int = COLUMNS, offhand: String = "") -> SpriteFrames:
	var key := _look_key(body_layers, weapon, columns, offhand)
	if not _cache.has(key):
		_cache[key] = build(body_layers, weapon, columns, offhand)
	return _cache[key]


## True when build_cached() has these frames already.
static func is_cached(body_layers: Array[String], weapon: String, columns: int = COLUMNS, offhand: String = "") -> bool:
	return _cache.has(_look_key(body_layers, weapon, columns, offhand))


## Keeps frames made with build() (e.g. on a worker thread) for build_cached(). Main thread only.
static func put_cached(body_layers: Array[String], weapon: String, frames: SpriteFrames, columns: int = COLUMNS, offhand: String = "") -> void:
	_cache[_look_key(body_layers, weapon, columns, offhand)] = frames


static func _look_key(body_layers: Array[String], weapon: String, columns: int = COLUMNS, offhand: String = "") -> String:
	return "%s|%s|%s|%d" % [",".join(body_layers), weapon, offhand, columns]


## The hero's frames for a look, handed to `done(frames)`: at once when they are already made (or
## nothing is drawn), else composed on a worker thread (about a second for a full outfit), so
## changing clothes never stalls the game. Only the last few outfits are kept: each is tens of MB.
static func build_outfit(body_layers: Array[String], weapon: String, done: Callable, offhand: String = "") -> void:
	var key := _look_key(body_layers, weapon, COLUMNS, offhand)
	_outfits.erase(key)
	_outfits.append(key)
	while _outfits.size() > OUTFITS_KEPT:
		_cache.erase(_outfits.pop_front())
	if _cache.has(key) or DisplayServer.get_name() == "headless":
		done.call(build_cached(body_layers, weapon, COLUMNS, offhand))
		return
	var layers := body_layers.duplicate()
	ThreadJobs.start(func() -> void:
		var frames := build(layers, weapon, COLUMNS, offhand)
		_outfit_ready.call_deferred(key, frames, done))


static func _outfit_ready(key: String, frames: SpriteFrames, done: Callable) -> void:
	if _outfits.has(key):
		_cache[key] = frames
	if done.is_valid():
		done.call(frames)


## Builds SpriteFrames with animations named "<anim>_<dir>", e.g. "run_se".
## `body_layers` are drawn in order (e.g. ["clothes", "male_head1"]); `weapon` and `offhand` may be "".
## `columns` limits how many frames are composed (animations beyond it are skipped).
static func build(body_layers: Array[String], weapon: String, columns: int = COLUMNS, offhand: String = "") -> SpriteFrames:
	LoadDetail.note("Drawing a figure: " + ", ".join(body_layers) + (" + " + weapon if weapon != "" else ""))
	var frames := _build_plain(body_layers, weapon, columns, offhand)
	return SpriteBaker.overlay(frames, body_layers, weapon) if SpriteBaker.active else frames  # on-device baking prototype (data/baking.json)


static func _build_plain(body_layers: Array[String], weapon: String, columns: int = COLUMNS, offhand: String = "") -> SpriteFrames:
	if not body_layers.is_empty() and has_layer(body_layers[0]):
		return _build_voxel(body_layers, weapon, columns <= WALK_ONLY_COLUMNS, offhand)
	var sc := layer_scale(body_layers[0]) if not body_layers.is_empty() else 1.0
	var fs := roundi(FRAME * sc)  # frame size in sheet pixels
	var sheet := compose(body_layers, weapon, columns, fs, offhand)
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
static func compose(body_layers: Array[String], weapon: String, columns: int = COLUMNS, fs: int = FRAME, offhand: String = "") -> Image:
	var body: Array[Image] = []
	for layer in body_layers:
		body.append(_load(layer))
	var weapon_img: Image = _load_optional(weapon) if weapon != "" else null
	var offhand_img: Image = _load_optional(offhand) if offhand != "" else null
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
		if offhand_img:
			order.append(offhand_img)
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
## The angler's pose (tools/blender/hero_anims.py FISH_POSE_ANIMS): rendered for the hero's body layers and the rod
## (layers `<layer>_fish` pages, tools/merge_anims.py); drawn only while a fishing rod is held.
const FISH_ANIMS: Array[String] = ["fish", "fish_wait", "fish_nibble", "fish_fight", "fish_hoist", "fish_carry"]
const LOOPS := ["stance", "run", "stand", "walk", "graze", "gallop", "fish_wait", "fish_nibble", "fish_fight", "fish_carry"]
static var _meta_cache: Dictionary = {}
static var _ore_shader: Shader


## Dev (tools/review/make_review.py, scripts/dev/outfit_review.gd): layers named "rvt__*" are recoloured copies kept here.
const REVIEW_DIR := "res://build/review/layers/"
static func _dir(layer: String) -> String:
	return REVIEW_DIR if layer.begins_with("rvt__") else LAYER_DIR


static func has_layer(layer: String) -> bool:
	return use_rendered and FileAccess.file_exists(_dir(layer) + layer + ".json")


static func _meta(layer: String) -> Dictionary:
	# The lock guards the cache only, never the loading: a worker's get_image() needs the main thread.
	_meta_lock.lock()
	var known: Dictionary = _meta_cache.get(layer, {})
	_meta_lock.unlock()
	if not known.is_empty():
		return known
	var f := FileAccess.open(_dir(layer) + layer + ".json", FileAccess.READ)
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
	if page.begins_with("rvt__"):  # (review copies are not imported: read the file)
		var raw := Image.load_from_file(ProjectSettings.globalize_path(REVIEW_DIR + page))
		raw.convert(Image.FORMAT_RGBA8)
		return raw
	var tex := load(LAYER_DIR + page) as Texture2D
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
	_outfits.clear()
	release_layers()


## Places a sprite showing `frames` so the feet land on its node's position.
static func fit(sprite: AnimatedSprite2D) -> void:
	var f := sprite.sprite_frames
	HeadSprite.follow(sprite)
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


## A weapon layer's entry in the data/hero_anim.json table `key`: by the layer's name, or by its item's name for a
## Meshy layer (meshy_sword, meshy_f_sword: "sword"). `other` when there is none.
static func _weapon_entry(key: String, weapon: String, other: String) -> String:
	var table: Dictionary = anim_config().get(key, {})
	if table.has(weapon):
		return String(table[weapon])
	var stem := weapon.trim_prefix("meshy_f_").trim_prefix("meshy_m_").trim_prefix("meshy_")
	return String(table.get(stem, other))


## The attack a weapon layer swings with ("weapon_anim"). With a torch in the off hand some tools have their own
## ("weapon_anim_torch": the pickaxe's one-handed swing instead of the two-handed chop).
static func attack_of(weapon: String, offhand: String = "") -> String:
	var attack := _weapon_entry("weapon_anim", weapon, "slash")
	if offhand.ends_with("torch"):
		return _weapon_entry("weapon_anim_torch", weapon, attack)
	return attack


## The sheet animations that can play as `game_anim`, best first.
static func source_names(game_anim: String, weapon: String, offhand: String = "") -> Array:
	var names: Array = SOURCES.get(game_anim, [game_anim])
	if game_anim == "swing" and weapon != "":
		var attack := attack_of(weapon, offhand)
		names = [attack] + (anim_config().get("attack_fallback", {}) as Dictionary).get(attack, []) + names + ["slash"]
	elif game_anim == "swing":
		names = ["slash", "swing", "wide_slash", "lunge_bite"]
	elif game_anim == "cast" and weapon != "":
		var own := _weapon_entry("cast_anim", weapon, "")  # (the spell focus has its own casting clip)
		if own != "":
			names = [own] + names
	return names


## The layer's own animation that plays as `game_anim`. `cls` (a weapon class, "unarmed", or ""): a sheet's
## class animation "<anim>_<cls>" comes before its plain "<anim>" (Meshy sheets per weapon class). A sheet without
## the weapon's own attack plays the first it has of its "attack_fallback" list (sheets rendered before it).
static func _source(m: Dictionary, game_anim: String, weapon: String, cls: String = "", offhand: String = "") -> String:
	var anims: Dictionary = m.get("anims", {})
	var names := source_names(game_anim, weapon, offhand)
	for n: String in names:
		if cls != "" and anims.has(n + "_" + cls):
			return n + "_" + cls
		if anims.has(n):
			return n
	return ""


## The fishing pose is composed only while a fishing rod is held and every worn layer has it drawn (a layer without it
## would stay in the old pose, so the hero keeps the plain stance then). The off-hand layer is left out of it.
## Worn pieces (hair, hats, clothes, armour) with no angler pose drawn yet are held in their stance, until one is rendered for
## each (tools/merge_anims.py): the rod and the body's pose always show.
static func _pose_optional(k: int, layer: String, weapon_layer: String) -> bool:
	return k > 0 and layer != weapon_layer  # (the body and the rod must have it; everything worn over it may fall back)


static func _fish_pose_ok(anim: String, metas: Array, layers: Array[String], weapon_layer: String, offhand_layer: String) -> bool:
	if not weapon_layer.contains("fishing_rod"):  # (fishing_rod, meshy_f_fishing_rod)
		return false
	for k in metas.size():
		if layers[k] == offhand_layer and layers[k] != weapon_layer:
			continue
		if _pose_optional(k, layers[k], weapon_layer):
			continue  # (a worn piece without the pose is drawn in its stance: see _build_voxel)
		if not (metas[k]["anims"] as Dictionary).has(anim):
			return false
	return true


## Composes voxel layers into one trimmed atlas and cuts it into SpriteFrames (also used
## for animals: their animations are stand / walk / graze).
# --- composed sheets kept on disk ---------------------------------------------------------
# Composing a look decodes every layer's atlas and blends each frame (over a second for the
# hero). The packed pages and frame table are kept under user://looks/ and loaded back on the
# next launch. A file is only used while its stamp (app version and the layers' files) matches.

const DISK_DIR := "user://looks"
const DISK_VERSION := 11
const DISK_MAX_BYTES := 160 * 1024 * 1024  # (a hero look is about 20 MB)
## Off in test runs (they compose from nothing).
static var disk_cache := OS.get_environment("IDLEREALM_TEST_CACHE") == ""


static func _disk_path(layers: Array[String], walk_only: bool) -> String:
	return "%s/%s.look" % [DISK_DIR, ("%s|%d" % [",".join(layers), int(walk_only)]).md5_text()]


## What a kept sheet must match: the app version and each layer's files.
static func _disk_stamp(layers: Array[String]) -> String:
	var parts := PackedStringArray([str(DISK_VERSION), str(ProjectSettings.get_setting("application/config/version", ""))])
	for l in layers:
		parts.append(FileAccess.get_md5(_dir(l) + l + ".json"))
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


## data/hero_anim.json: the fallback anims of a layer that lacks one, and the lead-in / lead-out clips.
static var _anim_config: Dictionary = {}


static func anim_config() -> Dictionary:
	if _anim_config.is_empty():
		_anim_config = GameData.load_json("res://data/hero_anim.json")
	return _anim_config


## The anim of a layer's sheet `m` (its json) that stands in for one it lacks: the first of the config's
## "fallback" list (stance, else slash) that it has, or "".
static func anim_fallback(m: Dictionary) -> String:
	var anims: Dictionary = m.get("anims", {})
	for n: String in anim_config().get("fallback", ["stance", "slash"]):
		if anims.has(n):
			return n
	return ""


const _BAYER := [0, 8, 2, 10, 12, 4, 14, 6, 3, 11, 1, 9, 15, 7, 13, 5]
static var _dither: Dictionary = {}  # share (in 1/16) -> a big tiled mask


## A mask (alpha 255 on `share` of the pixels, in an ordered 4x4 dither) w x h.
static func _dither_mask(w: int, h: int, share: float) -> Image:
	var key := clampi(roundi(share * 16.0), 0, 16)
	var big: Image = _dither.get(key)
	if big == null or big.get_width() < w or big.get_height() < h:
		var size := 16
		while size < maxi(w, h):
			size *= 2
		var tile := Image.create(4, 4, false, Image.FORMAT_RGBA8)
		for p in 16:
			tile.set_pixel(p % 4, p / 4, Color(1, 1, 1, 1.0 if int(_BAYER[p]) < key else 0.0))
		big = Image.create(size, size, false, Image.FORMAT_RGBA8)
		for y in range(0, size, 4):
			for x in range(0, size, 4):
				big.blit_rect(tile, Rect2i(0, 0, 4, 4), Vector2i(x, y))
		_dither[key] = big
	return big.get_region(Rect2i(0, 0, w, h))


## A frame between frame `a` and frame `b` ([anim, row, i, Image, ox, oy]) with `t` of b in it: a dither of the
## two poses (not an alpha blend: the sheets' colour-zone markers live in the alpha channel and stay exact).
static func blend_frames(a: Array, b: Array, t: float) -> Array:
	var ia: Image = a[3]
	var ib: Image = b[3]
	if ia == null or ib == null:
		return [0, 0, 0, ib if t >= 0.5 else ia, b[4] if t >= 0.5 else a[4], b[5] if t >= 0.5 else a[5]]
	var r := Rect2i(int(a[4]), int(a[5]), ia.get_width(), ia.get_height()).merge(Rect2i(int(b[4]), int(b[5]), ib.get_width(), ib.get_height()))
	var canvas := Image.create(r.size.x, r.size.y, false, Image.FORMAT_RGBA8)
	canvas.blit_rect(ia, Rect2i(Vector2i.ZERO, ia.get_size()), Vector2i(int(a[4]), int(a[5])) - r.position)
	var other := Image.create(r.size.x, r.size.y, false, Image.FORMAT_RGBA8)
	other.blit_rect(ib, Rect2i(Vector2i.ZERO, ib.get_size()), Vector2i(int(b[4]), int(b[5])) - r.position)
	canvas.blit_rect_mask(other, _dither_mask(r.size.x, r.size.y, t), Rect2i(Vector2i.ZERO, r.size), Vector2i.ZERO)
	return [0, 0, 0, canvas, r.position.x, r.position.y]


## Adds the lead-in / lead-out clips (data/hero_anim.json "leads") to the composed frames: `out_frames` entries
## [anim, row, i, Image, ox, oy] of the plain clips are read, "lead_in_<kind>" / "lead_out_<kind>" are appended
## (and their head places in `head_track`, the nearer of the two frames' places).
static func add_leads(out_frames: Array, head_track: Dictionary, with_head: bool) -> void:
	var by := {}  # "<anim>|<row>" -> entry indexes in frame order
	for k in out_frames.size():
		var f: Array = out_frames[k]
		var key := "%s|%d" % [f[0], int(f[1])]
		if not by.has(key):
			by[key] = []
		(by[key] as Array).append(k)
	var leads: Dictionary = anim_config().get("leads", {})
	for kind: String in leads:
		for row in ROWS:
			var idle: Array = by.get("stance|%d" % row, [])
			var clip: Array = by.get("%s|%d" % [kind, row], [])
			if idle.is_empty() or clip.is_empty():
				continue
			var s0: Array = out_frames[idle[0]]
			var c0: Array = out_frames[clip[0]]
			var c1: Array = out_frames[clip[clip.size() - 1]]
			for way: String in ["in", "out"]:
				var shares: Array = (leads[kind] as Dictionary).get(way, [])
				for j in shares.size():
					var t := float(shares[j])
					var made := blend_frames(s0, c0, t) if way == "in" else blend_frames(c1, s0, t)
					made[0] = "lead_%s_%s" % [way, kind]
					made[1] = row
					made[2] = j
					out_frames.append(made)
					if with_head:
						var dir := DIR_NAMES[row]
						var near_clip := (t >= 0.5) == (way == "in")  # (which frame the lead is nearer to)
						var src_track: Array = head_track.get(("%s_%s" % [kind, dir]) if near_clip else ("stance_%s" % dir), [])
						var at := 0 if (way == "in" or not near_clip) else maxi(0, clip.size() - 1)
						var lead_key := "lead_%s_%s_%s" % [way, kind, dir]
						if not head_track.has(lead_key):
							head_track[lead_key] = []
						(head_track[lead_key] as Array).append(src_track[mini(at, src_track.size() - 1)] if not src_track.is_empty() else [])


## The lead clip that plays when a hero's animation changes from `before` to `after` ("<kind>_<dir>" names): the
## lead-in when leaving the stance for an action, the lead-out when going back to it; "" when `frames` has none.
static func lead_between(frames: SpriteFrames, before: String, after: String) -> String:
	if frames == null or before == "" or after == "" or before == after or before.begins_with("lead_") or after.begins_with("lead_"):
		return ""
	var b := before.rsplit("_", true, 1)
	var a := after.rsplit("_", true, 1)
	if b.size() < 2 or a.size() < 2:
		return ""
	var leads: Dictionary = anim_config().get("leads", {})
	var name := ""
	if b[0] == "stance" and leads.has(a[0]):
		name = "lead_in_%s_%s" % [a[0], a[1]]
	elif a[0] == "stance" and leads.has(b[0]):
		name = "lead_out_%s_%s" % [b[0], b[1]]
	return name if name != "" and frames.has_animation(name) else ""


static func _build_voxel(body_layers: Array[String], weapon: String, walk_only: bool, offhand: String = "") -> SpriteFrames:
	var layers: Array[String] = []
	for l in body_layers:
		if has_layer(l):
			layers.append(l)
	var weapon_layer := weapon if weapon != "" and has_layer(weapon) else ""
	if weapon_layer == "fishing_rod" and not body_layers.is_empty() and body_layers[0].begins_with("hero_f_") and has_layer("fishing_rod_f"):
		weapon_layer = "fishing_rod_f"  # (the rod as held in her hand: tools/merge_anims.py)
	if weapon_layer != "":
		layers.append(weapon_layer)
	var offhand_layer := offhand if offhand != "" and has_layer(offhand) else ""
	if offhand_layer != "":
		layers.append(offhand_layer)
	# Head sprite (docs/plans/handoff_head.md): the head-less body and the head drawn apart, at 3x pixel density.
	var head_layers := head3_split(layers)
	var disk_path := ""
	var stamp := ""
	if disk_cache and not layers.is_empty():
		var all_layers: Array[String] = layers.duplicate()
		all_layers.append_array(head_layers)
		for l: String in layers.duplicate():  # (the angler's sheets and the plain partners of class sheets are part of the look)
			if weapon_layer.contains("fishing_rod") and has_layer(l + "_fish"):
				all_layers.append(l + "_fish")
			for c: String in HeroLook.CLASS_SHEETS:
				if l.ends_with("_" + c) and has_layer(l.trim_suffix("_" + c)):
					all_layers.append(l.trim_suffix("_" + c))
		for l: String in layers:  # (and the off hand's pose sheets)
			all_layers.append_array(HeroLook.pose_chain(l, weapon_layer, offhand_layer, has_layer))
		disk_path = _disk_path(all_layers, walk_only)
		stamp = _disk_stamp(all_layers)
		var kept := _read_disk(disk_path, stamp)
		if not kept.is_empty():
			return _frames_from(kept)
	var metas: Array = layers.map(func(l: String) -> Dictionary: return _meta(l))
	var base: Dictionary = metas[0]
	var sc := ArtScale.sheet_scale(base, "art_scale")
	# All layers of one look share the base's art scale: one drawn at another (an old weapon or cape on the
	# Meshy hero) would land at the wrong size and place, so it is left out.
	for k in range(metas.size() - 1, 0, -1):
		if not is_equal_approx(ArtScale.sheet_scale(metas[k], "art_scale"), sc):
			if layers[k] == weapon_layer:
				weapon_layer = ""
			if layers[k] == offhand_layer:
				offhand_layer = ""
			metas.remove_at(k)
			layers.remove_at(k)
	var cls := ""  # the weapon class whose own animations come first (Meshy sheets <anim>_<class>)
	if layers[0].begins_with("meshy_"):
		cls = HeroLook.effective_class(weapon_layer, offhand_layer)
	# A class sheet (meshy_<s>_arms_bow) has the class's anims only: the plain sheet draws the others. While a rod is
	# held, the `_fish` sheets draw the angler's anims (the pieces that have none are held in their stance).
	var alts: Array = []
	var posed := {}  # layer index -> drawn from the off hand's pose sheet first
	var fish_metas: Array = []
	var fishing := weapon_layer.contains("fishing_rod") and layers[0].begins_with("meshy_")
	for k in layers.size():
		var alt = null
		if k > 0 and layers[k] != weapon_layer and layers[k] != offhand_layer:
			for c: String in HeroLook.CLASS_SHEETS:
				if layers[k].ends_with("_" + c) and has_layer(layers[k].trim_suffix("_" + c)):
					alt = _meta(layers[k].trim_suffix("_" + c))
		alts.append([alt] if alt != null else [])
		fish_metas.append(_meta(layers[k] + "_fish") if fishing and has_layer(layers[k] + "_fish") else metas[k])
		# The off hand's pose (HeroLook.pose_chain): the first sheet of the chain draws, the rest fill in.
		var chain: Array[String] = []
		if layers[0].begins_with("meshy_"):
			chain = HeroLook.pose_chain(layers[k], weapon_layer, offhand_layer, has_layer)
		if not chain.is_empty():
			posed[k] = true
			metas[k] = _meta(chain[0])
			alts[k] = chain.slice(1).map(func(l: String) -> Dictionary: return _meta(l))
			if not (fishing and has_layer(layers[k] + "_fish")):
				fish_metas[k] = metas[k]
	# Meshy looks mark every voxel of a piece with its zone (a mask page each): composed by _compose_sealed.
	var sealed := layers[0].begins_with("meshy_") and not (base.get("mask_images", []) as Array).is_empty()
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
	elif not walk_only and layers[0].begins_with("meshy_") and base_anims.has("walk"):
		game_anims.append("walk")  # (the Meshy hero walks in town: Hero._town_walk)
	# Compose every frame: union of the layers' rects, then each layer blended in order.
	var out_frames: Array = []  # [game_anim, row, i, Image, ox, oy]
	var head_track := {}  # "<anim>_<dir>" -> per frame [dx, dy, head row, pitch index, behind]
	if not walk_only and not animal_rows:
		for fa in FISH_ANIMS:
			game_anims.append(fa)
	for ga: String in game_anims:
		var is_fish := FISH_ANIMS.has(ga)
		var anim_base: Dictionary = fish_metas[0] if is_fish else base
		var src := _source(anim_base, ga, weapon_layer, cls, offhand_layer)
		if src == "":
			continue
		if is_fish and not _fish_pose_ok(ga, fish_metas, layers, weapon_layer, offhand_layer):
			continue
		for row in ROWS:
			var base_rows: Array = (anim_base["anims"][src] as Array)[row]
			if not head_layers.is_empty():
				var ht: Array = ((anim_base.get("head", {}) as Dictionary).get(src, []) as Array)
				head_track["%s_%s" % [ga, DIR_NAMES[row]]] = ht[row] if row < ht.size() else []
			var order: Array[int] = HeroLook.arm_order(layers, row)  # (the near arm over the far one)
			for i in base_rows.size():
				var parts: Array = []
				var r := Rect2i()
				for k: int in order:
					var m: Dictionary = fish_metas[k] if is_fish else metas[k]
					var s := src if k == 0 else _source(m, ga, weapon_layer, cls, offhand_layer)
					if k > 0:
						for other: Dictionary in alts[k]:
							# (a pose sheet's slash is no stand-in for the body's two-handed swing)
							if s != "" and (m["anims"] as Dictionary).has(s) and (ga != "swing" or s == src or not posed.has(k)):
								break
							m = other  # (the pose or class sheet lacks this anim: the next sheet of the layer draws it)
							s = _source(m, ga, weapon_layer, cls, offhand_layer)
					if is_fish and _pose_optional(k, layers[k], weapon_layer) and not (m["anims"] as Dictionary).has(s):
						m = metas[k]
						s = "stance"  # (a worn piece with no angler pose drawn yet: held in its stance, not left out)
					var fell := false
					if (s == "" or not (m["anims"] as Dictionary).has(s)) and k > 0 and not is_fish and layers[k] != weapon_layer and layers[k] != offhand_layer and layers[0].begins_with("meshy_"):
						s = anim_fallback(m)  # (a worn piece whose sheet lacks this anim draws its stance or slash instead of vanishing)
						fell = s != ""
					if s == "" or not (m["anims"] as Dictionary).has(s):
						continue
					var rows: Array = (m["anims"][s] as Array)[row]
					if rows.is_empty():
						continue
					var e: Array = rows[(i % rows.size()) if fell else mini(i, rows.size() - 1)]
					if int(e[3]) == 0:
						continue
					var er := Rect2i(int(e[5]), int(e[6]), int(e[3]), int(e[4]))
					r = er if r.size == Vector2i.ZERO else r.merge(er)
					parts.append([m, e, er])
				if parts.is_empty():
					out_frames.append([ga, row, i, null, 0, 0])
					continue
				if sealed:
					out_frames.append([ga, row, i, _compose_sealed(parts, r), r.position.x, r.position.y])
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
	if not walk_only and not animal_rows and not is_dancer and layers[0].begins_with("meshy_"):
		add_leads(out_frames, head_track, not head_layers.is_empty())
	var head_sc := 0.0
	if not head_layers.is_empty():  # the head frames: every pitch in every direction, bald head, hair, head piece
		var hmetas: Array = head_layers.map(func(l: String) -> Dictionary: return _meta(l))
		head_sc = ArtScale.sheet_scale(hmetas[0], "art_scale")
		var n_pitch := (hmetas[0]["anims"] as Dictionary).size()
		for row in ROWS:
			for k in n_pitch:
				var parts: Array = []
				var r := Rect2i()
				for m: Dictionary in hmetas:
					var rows: Array = ((m["anims"] as Dictionary).get("p%d" % k, []) as Array)
					if row >= rows.size() or (rows[row] as Array).is_empty():
						continue
					var e: Array = rows[row][0]
					if int(e[3]) == 0:
						continue
					var er := Rect2i(int(e[5]), int(e[6]), int(e[3]), int(e[4]))
					r = er if r.size == Vector2i.ZERO else r.merge(er)
					parts.append([m, e, er])
				if parts.is_empty():
					out_frames.append([HEAD_ANIM, row, k, null, 0, 0])
				else:
					out_frames.append([HEAD_ANIM, row, k, _compose_sealed(parts, r), r.position.x, r.position.y])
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
	if weapon_layer.begins_with("fishing_rod"):
		meta["rod"] = weapon_layer
	if head_sc > 0.0:
		meta["head3"] = {"scale": head_sc, "track": head_track}  # (which rod layer is drawn: FishingShow reads the line's start off it)
	var anims := {}  # name -> [name, loops, fps, frames]
	for k in out_frames.size():
		var f: Array = out_frames[k]
		var anim_name := "%s_%s" % [f[0], DIR_NAMES[(int(f[1]) + 1) % 8 if animal_rows else int(f[1])]]
		if not anims.has(anim_name):
			anims[anim_name] = [anim_name, LOOPS.has(f[0]), 0.0, []]
		var img: Image = f[3]
		var list: Array = anims[anim_name][3]
		var vf := virtual
		var va := virtual_anchor
		if f[0] == HEAD_ANIM:  # (the head's own frame: its joint at the anchor, at the head's art scale)
			vf = VIRTUAL * head_sc
			va = VIRTUAL_ANCHOR * head_sc
		if img == null:
			list.append([0, Rect2(0, 0, 1, 1), Rect2(0, 0, vf.x - 1, vf.y - 1)])
		else:
			list.append([place[k][0], Rect2(place[k][1], place[k][2], img.get_width(), img.get_height()),
				Rect2(Vector2(f[4], f[5]) + va, vf - Vector2(img.get_size()))])
	var fps_override: Dictionary = base.get("fps", {})
	for anim_name: String in anims:
		var ga := anim_name.rsplit("_", true, 1)[0]
		if ga.begins_with("lead_"):
			anims[anim_name][2] = Walker.PACE / maxf(0.01, float(anim_config().get("seconds_per_frame", 0.05)))
		elif fps_override.has(ga):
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


## Head sprite (phase 1, docs/plans/handoff_head.md). A Meshy look whose body has a head-less sheet
## (`meshy_<s>_body_h3`, sprite_render.py --head_track) and whose bald head exists (`meshy_<s>_head3_bald`,
## head_render.py) is drawn as the head-less body plus ONE head sprite (HeadSprite, a child of the body's sprite): the
## bald head, the hair and the head piece composed at 3x pixel density, in 8 directions x the pitches of
## head_rules.json, put on the Head joint of each body frame (the body JSON's `head`). `layers` is changed in place:
## the body swapped for its head-less sheet, the hair and head piece taken out; returns the head layers (bald, hair,
## head piece; a hair or head piece without a head3 sheet is left out), or [] (the old one-sheet look).
const HEAD_ANIM := "head3"
static var head3 := true


static func head3_of(layer: String, pre: String) -> String:
	if layer.begins_with(pre + "hair_"):
		return pre + "head3_" + layer.trim_prefix(pre)
	if layer.begins_with(pre) and layer.ends_with("_head") and not layer.begins_with(pre + "head3_"):
		return pre + "head3_" + layer.trim_prefix(pre).trim_suffix("_head")
	return ""


static func head3_split(layers: Array[String]) -> Array[String]:
	var out: Array[String] = []
	if not head3 or layers.is_empty() or not layers[0].begins_with("meshy_") or not layers[0].ends_with("_body"):
		return out
	var pre := layers[0].trim_suffix("body")
	if not has_layer(layers[0] + "_h3") or not has_layer(pre + "head3_bald"):
		return out
	out.append(pre + "head3_bald")
	var gear: Array[String] = []
	for k in range(layers.size() - 1, 0, -1):
		var h := head3_of(layers[k], pre)
		if h == "":
			continue
		if has_layer(h):
			if layers[k].begins_with(pre + "hair_"):
				out.append(h)
			else:
				gear.append(h)
		layers.remove_at(k)
	out.append_array(gear)
	layers[0] = layers[0] + "_h3"
	return out


## One frame of a look whose layers carry exact zone markers (alpha 254, 253, 252, 248, 247 on every marked
## voxel, the mask page saying which; ore_tint.gdshader). Blending a soft edge over a marked pixel would leave an
## alpha of 247..254, read as a zone (stray tinted pixels on outlines). So the colours are blended with every marked
## pixel made opaque (255: no zone), then each layer, bottom up, puts back the clean colour where it covers the ones
## below and stamps its own markers exactly. `parts` as in _build_voxel: [meta, entry, rect in anchor space].
static func _compose_sealed(parts: Array, r: Rect2i) -> Image:
	var full := Rect2i(Vector2i.ZERO, r.size)
	var clean := Image.create(r.size.x, r.size.y, false, Image.FORMAT_RGBA8)
	var pieces: Array = []  # [layer pixels in frame space, its marker mask or null]
	for p: Array in parts:
		var m: Dictionary = p[0]
		var e: Array = p[1]
		var page := int(e[0])
		var rect := Rect2i(int(e[1]), int(e[2]), int(e[3]), int(e[4]))
		var at := (p[2] as Rect2i).position - r.position
		var piece := Image.create(r.size.x, r.size.y, false, Image.FORMAT_RGBA8)
		piece.blit_rect((m["images"] as Array)[page], rect, at)
		var masks: Array = m.get("mask_images", [])
		var mask: Image = null
		var flat := piece
		if page < masks.size():
			mask = Image.create(r.size.x, r.size.y, false, Image.FORMAT_RGBA8)
			mask.blit_rect(masks[page], rect, at)
			var opaque := piece.duplicate() as Image
			opaque.convert(Image.FORMAT_RGB8)
			opaque.convert(Image.FORMAT_RGBA8)
			flat = piece.duplicate() as Image
			flat.blit_rect_mask(opaque, mask, full, Vector2i.ZERO)
		clean.blend_rect(flat, full, Vector2i.ZERO)
		pieces.append([piece, mask])
	var out := clean.duplicate() as Image
	for k in pieces.size():
		if k > 0:
			out.blit_rect_mask(clean, pieces[k][0], full, Vector2i.ZERO)
		if pieces[k][1] != null:
			out.blit_rect_mask(pieces[k][0], pieces[k][1], full, Vector2i.ZERO)
	return out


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
