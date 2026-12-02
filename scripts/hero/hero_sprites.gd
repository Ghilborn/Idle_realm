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
	"hatchet": "shortsword", "mace": "staff", "pickaxe": "staff", "fishing_rod": "staff",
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
## Custom 32-frame boss dancer layout (`crimson_wendigo`): stance 0..3, run 4..13,
## wide_slash 14..19, lunge_bite 20..25, die 26..31.
const DANCER_ANIMS := {
	"stance": [0, 4, 6.0, true],
	"run": [4, 10, 16.0, true],
	"wide_slash": [14, 6, 16.0, false],
	"lunge_bite": [20, 6, 16.0, false],
	"die": [26, 6, 10.0, false],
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
	var anim_table: Dictionary = DANCER_ANIMS if (columns >= 32 and not body_layers.is_empty() and body_layers[0] == "crimson_wendigo") else ANIMS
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
	"stand": 1.0, "walk": 0.9, "graze": 1.6}
## Which rendered animation plays as each game animation (first one the layer has).
const SOURCES := {"stance": ["stance"], "run": ["run"], "block": ["block"], "die": ["die"], "cast": ["throw", "cast"],
	"shoot": ["shoot"], "swing": ["swing"], "wide_slash": ["wide_slash", "slash", "swing"],
	"lunge_bite": ["lunge_bite", "stab", "swing"], "stand": ["stand"], "walk": ["walk"], "graze": ["graze"]}
## The attack each weapon swings with (tools/blender/hero_anims.py WEAPON_ANIM).
const WEAPON_ANIM := {
	"dagger": "stab", "sword": "slash", "battle_axe": "chop", "spear": "stab",
	"mace": "slash", "quarterstaff": "bash", "mage_staff": "bash", "bardiche": "heavy",
	"bow": "shoot", "spell_focus": "throw", "pickaxe": "mine", "fishing_rod": "fish",
}
const LOOPS := ["stance", "run", "stand", "walk", "graze"]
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
		var tex := load(LAYER_DIR + p) as Texture2D
		var img := tex.get_image() if tex else Image.create(1, 1, false, Image.FORMAT_RGBA8)
		if img.is_compressed():
			img.decompress()
		img.convert(Image.FORMAT_RGBA8)
		pages.append(img)
	m["images"] = pages
	var masks: Array[Image] = []
	for p: String in m.get("masks", []):  # metal weapon pixels (alpha 253), restored after blending
		var mt := load(LAYER_DIR + p) as Texture2D
		var mi := mt.get_image() if mt else Image.create(1, 1, false, Image.FORMAT_RGBA8)
		if mi.is_compressed():
			mi.decompress()
		mi.convert(Image.FORMAT_RGBA8)
		masks.append(mi)
	m["mask_images"] = masks
	_meta_lock.lock()
	_meta_cache[layer] = m
	_meta_lock.unlock()
	return m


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


static func _source(m: Dictionary, game_anim: String, weapon: String) -> String:
	var anims: Dictionary = m.get("anims", {})
	var names: Array = SOURCES.get(game_anim, [game_anim])
	if game_anim == "swing" and weapon != "":
		names = [WEAPON_ANIM.get(weapon, "slash")] + names
	elif game_anim == "swing":
		names = ["slash", "swing", "wide_slash", "lunge_bite"]
	for n: String in names:
		if anims.has(n):
			return n
	return ""


## Composes voxel layers into one trimmed atlas and cuts it into SpriteFrames (also used
## for animals: their animations are stand / walk / graze).
static func _build_voxel(body_layers: Array[String], weapon: String, walk_only: bool, offhand: String = "") -> SpriteFrames:
	var layers: Array[String] = []
	for l in body_layers:
		if has_layer(l):
			layers.append(l)
	var weapon_layer := weapon if weapon != "" and has_layer(weapon) else ""
	if weapon_layer != "":
		layers.append(weapon_layer)
	var offhand_layer := offhand if offhand != "" and has_layer(offhand) else ""
	if offhand_layer != "":
		layers.append(offhand_layer)
	var metas: Array = layers.map(func(l: String) -> Dictionary: return _meta(l))
	var base: Dictionary = metas[0]
	var sc := ArtScale.sheet_scale(base, "art_scale")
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
		game_anims = ["stand", "walk", "graze"]
	# Compose every frame: union of the layers' rects, then each layer blended in order.
	var out_frames: Array = []  # [game_anim, row, i, Image, ox, oy]
	for ga: String in game_anims:
		var src := _source(base, ga, weapon_layer)
		if src == "":
			continue
		for row in ROWS:
			var base_rows: Array = (base["anims"][src] as Array)[row]
			for i in base_rows.size():
				var parts: Array = []
				var r := Rect2i()
				for k in metas.size():
					var m: Dictionary = metas[k]
					var s := src if k == 0 else _source(m, ga, weapon_layer)
					if s == "" or not (m["anims"] as Dictionary).has(s):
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
	var texes: Array[ImageTexture] = []
	for p in pages:
		p.generate_mipmaps()
		texes.append(ImageTexture.create_from_image(p))
	var frames := SpriteFrames.new()
	frames.remove_animation("default")
	frames.set_meta("voxel", true)
	if sc != 1.0:
		frames.set_meta("char_scale", sc)
	for k in out_frames.size():
		var f: Array = out_frames[k]
		var anim_name := "%s_%s" % [f[0], DIR_NAMES[(int(f[1]) + 1) % 8 if animal_rows else int(f[1])]]
		if not frames.has_animation(anim_name):
			frames.add_animation(anim_name)
			frames.set_animation_loop(anim_name, LOOPS.has(f[0]))
		var at := AtlasTexture.new()
		var img: Image = f[3]
		if img == null:
			at.atlas = texes[0]
			at.region = Rect2(0, 0, 1, 1)
			at.margin = Rect2(0, 0, virtual.x - 1, virtual.y - 1)
		else:
			at.atlas = texes[place[k][0]]
			at.region = Rect2(place[k][1], place[k][2], img.get_width(), img.get_height())
			at.margin = Rect2(Vector2(f[4], f[5]) + virtual_anchor, virtual - Vector2(img.get_size()))
		at.filter_clip = true
		frames.add_frame(anim_name, at)
	var fps_override: Dictionary = base.get("fps", {})
	for anim_name in frames.get_animation_names():
		var ga := String(anim_name).rsplit("_", true, 1)[0]
		if fps_override.has(ga):
			frames.set_animation_speed(anim_name, float(fps_override[ga]))
		elif is_dancer and DANCER_ANIMS.has(ga):
			frames.set_animation_speed(anim_name, float((DANCER_ANIMS[ga] as Array)[2]))
		else:
			frames.set_animation_speed(anim_name, frames.get_frame_count(anim_name) / float(DURATION.get(ga, 0.6)) * Walker.PACE)
	return frames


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
