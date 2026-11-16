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
const OLD_STAND_INS := {"hatchet": "shortsword", "mace": "staff", "pickaxe": "staff", "fishing_rod": "staff"}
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

## Rows where the weapon hand is on the far side of the body, so the weapon is drawn behind.
const WEAPON_BEHIND_ROWS: Array[int] = [0, 1, 2]


## Columns needed for just standing and running (enough for townsfolk).
const WALK_ONLY_COLUMNS := 12

static var _cache: Dictionary = {}  # look key -> SpriteFrames


## Like build(), but shares SpriteFrames between characters with the same look,
## so a town full of NPCs doesn't build (and hold in memory) a sheet per person.
static func build_cached(body_layers: Array[String], weapon: String, columns: int = COLUMNS) -> SpriteFrames:
	var key := "%s|%s|%d" % [",".join(body_layers), weapon, columns]
	if not _cache.has(key):
		_cache[key] = build(body_layers, weapon, columns)
	return _cache[key]


## Builds SpriteFrames with animations named "<anim>_<dir>", e.g. "run_se".
## `body_layers` are drawn in order (e.g. ["clothes", "male_head1"]); `weapon` may be "".
## `columns` limits how many frames are composed (animations beyond it are skipped).
static func build(body_layers: Array[String], weapon: String, columns: int = COLUMNS) -> SpriteFrames:
	var sheet := compose(body_layers, weapon, columns)
	var tex := ImageTexture.create_from_image(sheet)
	var frames := SpriteFrames.new()
	frames.remove_animation("default")
	for anim: String in ANIMS:
		var spec: Array = ANIMS[anim]
		if int(spec[0]) + int(spec[1]) > columns:
			continue
		for row in ROWS:
			var anim_name := "%s_%s" % [anim, DIR_NAMES[row]]
			frames.add_animation(anim_name)
			frames.set_animation_speed(anim_name, float(spec[2]) * Walker.PACE)
			frames.set_animation_loop(anim_name, spec[3])
			for i in int(spec[1]):
				var at := AtlasTexture.new()
				at.atlas = tex
				at.region = Rect2((int(spec[0]) + i) * FRAME, row * FRAME, FRAME, FRAME)
				frames.add_frame(anim_name, at)
	return frames


## Stacks layer sheets into one image, row by row so the weapon can go behind or in front.
static func compose(body_layers: Array[String], weapon: String, columns: int = COLUMNS) -> Image:
	var body: Array[Image] = []
	for layer in body_layers:
		body.append(_load(layer))
	var weapon_img: Image = _load(weapon) if weapon != "" else null
	var behind_rows: Array[int] = []
	if weapon != "" and not is_rendered(weapon):
		behind_rows = WEAPON_BEHIND_ROWS

	var out := Image.create(FRAME * columns, FRAME * ROWS, false, Image.FORMAT_RGBA8)
	for row in ROWS:
		var order: Array[Image] = []
		if weapon_img and behind_rows.has(row):
			order.append(weapon_img)
		order.append_array(body)
		if weapon_img and not behind_rows.has(row):
			order.append(weapon_img)
		var strip := Rect2i(0, row * FRAME, FRAME * columns, FRAME)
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


static func is_rendered(layer: String) -> bool:
	return layer_path(layer).begins_with(RENDERED_DIR)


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
