class_name PropArt
extends Node2D
## A small prop drawn in code (placeholder art): grave, fence, tent, campfire, furniture
## inside buildings (forge, anvil, counter, beds, looms...), town walls, towers and gates,
## altar, standing stone, palisade stake or crate. Sits on its cell (Y-sorted with the
## hero), hidden until that cell has been explored. Campfires flicker; altars glow.

var kind := ""
var cell: Vector2i
var _world: WorldMap
var dungeons: Dungeons  # set for chests, which show open once looted
var cemetery_kit_chest := false  # set by PoiManager when CemeteryKit is active
var kit_chest := false  # set by PoiManager when a surface Kit v3 POI (e.g. CampKit) renders a chest
var kit_chest_facing := ""  # optional explicit N/E/S/W facing for surface Kit v3 chests
var _t := 0.0
var _seed := 0.0
var _was_open := false
var _frame := -1  # the fountain's water frame on show
var _stall_shown := 0  # what of the hero's the stall was last drawn with
var _fountain_shadow: Sprite2D  # the fountain's multiply shadow
## Pixels the prop is drawn up by the height level of its cell (roadmap 14.2/14.3); its position
## (and so its Y-sort) stays on level 0, like walkers.
var lift := 0.0
## Mine timbers and wall torches sort this many px nearer than their cell: they stand against the rock and are drawn over the wall pieces and ribs round them.
var sort_shift := 0.0


func setup(world: WorldMap, at: Vector2i, prop_kind: String) -> void:
	_world = world
	kind = prop_kind
	cell = at
	# Floor-level crypt & corrupted_oasis stairs, plus mine mouths, declines, and rails sit flush with the floor/wall
	# and nobody can walk behind them; skip see_through ghost fade so the hero's circle never cuts into them.
	var kit_stairs := (_is_crypt() or _is_corrupted_oasis()) and (kind == "stairs_up" or kind == "stairs_down")
	var mine_no_fade: bool = bool(get_meta("mine", false)) and kind in ["tunnel_mouth", "decline", "rails"]
	material = null if (kit_stairs or mine_no_fade) else WorldMap.see_through
	position = world.map_to_local(at)
	if not world.draws:  # (only remembers what stands where: the hero's bed, the fence)
		set_process(false)
		return
	lift = world.generator.height_at(at) * Heights.level_px()
	if bool(get_meta("mine", false)):
		if kind in ["tunnel_mouth", "decline"]:
			sort_shift = 20.0
		elif kind in ["timber", "wall_torch"]:
			sort_shift = 15.0
		elif kind == "stalagmite":
			sort_shift = 14.5
	elif (kind == "chest" or kind == "stalagmite") and dungeons != null and Dungeons.is_dungeon(at) and Dungeons.is_cave_style(dungeons.style_at(at)):
		sort_shift = 14.5
	if sort_shift != 0.0:
		position.y += sort_shift
	_seed = float(posmod(hash([at.x, at.y]), 1000)) / 1000.0
	if Building.in_front_band(at) and not kind.begins_with("wall") and not kind.begins_with("gate") and not kind.ends_with("tower"):
		z_index = 1  # just in front of a building's front walls: never half hidden by them
	if Building.hidden_indoors(at) or _indoor_rect(at):
		add_to_group("building_parts")  # redrawn when the hero goes in or out
	if not sprite_for(kind).is_empty() or not sprite_for(kind.trim_suffix("_y") + "_x").is_empty() or _is_crypt() or _is_corrupted_oasis() or cemetery_kit_chest or kit_chest:
		texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS
	if kind == "chest":
		_was_open = dungeons != null and dungeons.opened.has(cell)
	set_process(kind in ["stall", "fountain", "campfire", "altar", "chest", "forge", "cauldron", "orb", "hearth", "lantern", "torch", "wall_torch", "brazier", "candles", "round_table"])
	if kind == "wall_torch" and get_meta("mine", false) and MineProps.ready() and Lighting.PROP_LIGHTS.has(kind):
		var tf: Vector2i = get_meta("face", Vector2i.ZERO) as Vector2i
		var l2: Array = Lighting.PROP_LIGHTS[kind]
		Lighting.add(self, float(l2[0]) * 0.72, l2[1], _sdir(tf) * 0.5 + MineProps.flame("torch_" + MineProps.facing(tf)), float(l2[2]), float(l2[4]) * 0.85)  # (scaled for 50% smaller mine/cave wall torch)
	elif Lighting.PROP_LIGHTS.has(kind):
		var l: Array = Lighting.PROP_LIGHTS[kind]
		Lighting.add(self, float(l[0]), l[1], Vector2(0, -float(l[3])), float(l[2]), float(l[4]))
	elif kind == "round_table":
		Lighting.add(self, 90.0, Color(1.0, 0.82, 0.55), Vector2(0, -26), 0.06, 0.8)
	elif _is_crypt() and kind == "stairs_up":
		Lighting.add(self, 120.0, Color(0.82, 0.88, 1.0), Vector2(0, -18), 0.0, 0.7)
	elif _is_crypt() and kind == "stairs_down":
		Lighting.add(self, 110.0, Color(0.65, 0.72, 1.0), Vector2(0, -10), 0.04, 0.6)
	queue_redraw()


## The market's 4x4 fountain draws the rendered art (FountainArt) once its texture is loaded; the 2x2 ones stay code-drawn.
func _big_fountain() -> bool:
	return kind == "fountain" and int(get_meta("size", 2)) >= 4 and FountainArt.ready()


func _ready() -> void:
	if kind == "fountain" and int(get_meta("size", 2)) >= 4 and FountainArt.frame_count() > 0:
		# off screen: no frame stepping, no redraws (it comes back with the first frame it is seen again)
		var vn := VisibleOnScreenNotifier2D.new()
		var vb := FountainArt.bounds().grow(24.0)
		vn.rect = Rect2(vb.position + Vector2(0, -16.0 - lift), vb.size)
		vn.screen_entered.connect(set_process.bind(true))
		vn.screen_exited.connect(set_process.bind(false))
		add_child(vn)
		set_process(false)
		texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS


func _process(delta: float) -> void:
	_t += delta
	if kind == "stall":
		var shown := 0
		if _is_hero_stall():
			var h := _world.hero
			shown = hash([h.cell == h.stall.get("cell"), h.stall.get("items", {})])
		if shown != _stall_shown:
			_stall_shown = shown
			queue_redraw()
		return
	if _big_fountain():
		if _fountain_shadow == null:
			_fountain_shadow = FountainArt.make_shadow(Vector2(0, -16.0 - lift))
			add_child(_fountain_shadow)
		var f := FountainArt.frame_at(_t)
		if f != _frame:
			_frame = f
			queue_redraw()
		return
	if kind == "chest":
		var open := dungeons != null and dungeons.opened.has(cell)
		if open != _was_open:
			_was_open = open
			queue_redraw()
		return
	queue_redraw()


## Isometric helper: a box `w` x `d` tiles (fractions) and `h` pixels tall, centred on the cell.
func _box(w: float, d: float, h: float, top: Color, left: Color, right: Color, raise: float = 0.0) -> void:
	var hw := 32.0 * w
	var hd := 16.0 * d
	var base := Vector2(0, -raise)
	var n := base + Vector2(0, -hd)
	var e := base + Vector2(hw, 0)
	var s := base + Vector2(0, hd)
	var wv := base + Vector2(-hw, 0)
	var up := Vector2(0, -h)
	draw_colored_polygon(PackedVector2Array([wv, s, s + up, wv + up]), left)
	draw_colored_polygon(PackedVector2Array([s, e, e + up, s + up]), right)
	draw_colored_polygon(PackedVector2Array([n + up, e + up, s + up, wv + up]), top)


## Voxel prop sprites (tools/blender/render_props.py: props.png + props.json), by kind:
## [texture, region, offset from the cell centre at 2x], or {} when there are none.
static var _sprites: Dictionary = {}
static var _sprites_loaded := false
static var _stall_count := 0
static var _stall_item_count := 0
static var _merchant_sprs: Array = []
const STALL_SELLERS: Array[String] = ["m_desert", "f_common", "m_common_long", "f_tailor"]  # sheets of data/looks.json


static func _merchant_sprite(variant: int) -> Array:
	if _merchant_sprs.is_empty():
		for i in STALL_SELLERS.size():
			var layer := PeopleLook.PREFIX + STALL_SELLERS[i]
			if not HeroSprites.has_layer(layer):
				continue
			var m := HeroSprites._meta(layer)
			var imgs: Array = m.get("images", [])
			var anims: Dictionary = m.get("anims", {})
			if imgs.is_empty() or not anims.has("stance"):
				continue
			var dirs: Array = anims["stance"]
			# Direction 5 faces SW toward the front display table / customer
			var d_idx := 5 if dirs.size() > 5 and not (dirs[5] as Array).is_empty() else 0
			var e: Array = (dirs[d_idx] as Array)[0]
			var copy := (imgs[int(e[0])] as Image).duplicate() as Image
			copy.generate_mipmaps()
			var tex := ImageTexture.create_from_image(copy)
			_merchant_sprs.append([tex, Rect2(e[1], e[2], e[3], e[4]), Vector2(e[5], e[6])])
			HeroSprites.release_layer(layer)
	if _merchant_sprs.is_empty():
		return []
	return _merchant_sprs[posmod(variant, _merchant_sprs.size())]


const ATLASES: Array[String] = ["props", "props2", "props3", "stalls", "stall_items", "kit", "roofs_thatch", "roofs_red", "roofs_slate", "roofs_blue"]  # stalls: market stall variants (stall_0..)
static var _published: Dictionary = {}  # atlas -> true


static func sprite_for(k: String) -> Array:
	if not _sprites_loaded:
		FountainArt.warm()  # the market fountain's art, on a worker thread
		for atlas in ATLASES:
			if not _published.has(atlas):
				_publish(atlas, _read_atlas(atlas))
		_finish_sprites()
	return _sprites.get(k, [])


## An atlas's frame table and mipmapped pages (safe on a worker thread). {} when there is none.
static func _read_atlas(atlas: String) -> Dictionary:
	if not HeroSprites.has_layer(atlas):
		return {}
	var m := HeroSprites._meta(atlas)
	var pages: Array[Image] = []
	for img: Image in m["images"]:
		var copy := img.duplicate() as Image
		copy.generate_mipmaps()
		pages.append(copy)
	HeroSprites.release_layer(atlas)
	return {"anims": m["anims"], "pages": pages}


static func _publish(atlas: String, data: Dictionary) -> void:
	_published[atlas] = true
	if data.is_empty():
		return
	var texes: Array[ImageTexture] = []
	for img: Image in data["pages"]:
		texes.append(ImageTexture.create_from_image(img))
	for name: String in data["anims"]:
		var e: Array = (data["anims"][name] as Array)[0][0]
		if int(e[3]) > 0:
			_sprites[name] = [texes[int(e[0])], Rect2(e[1], e[2], e[3], e[4]), Vector2(e[5], e[6])]


static func _finish_sprites() -> void:
	_sprites_loaded = true
	if _sprites.has("tower") and not _sprites.has("wall_tower"):
		_sprites["wall_tower"] = _sprites["tower"]  # (one voxel tower for both)
	while _sprites.has("stall_%d" % _stall_count):
		_stall_count += 1
	while _sprites.has("item_%d" % _stall_item_count):
		_stall_item_count += 1


## The same loading cut into pieces for CityArtLoader: each starts reading one atlas on a worker.
static func warm_steps() -> Array[Callable]:
	var out: Array[Callable] = []
	for atlas in ATLASES:
		out.append(func() -> Callable:
			if _sprites_loaded or _published.has(atlas):
				return func() -> bool: return true
			var got: Array = []
			var task := ThreadJobs.start(func() -> void: got.append(_read_atlas(atlas)), "prop atlas")
			return func() -> bool:
				if not ThreadJobs.is_done(task):
					return false
				ThreadJobs.wait(task)
				if not _sprites_loaded and not _published.has(atlas):
					_publish(atlas, got[0])
				return true)
	out.append(func() -> Callable:
		sprite_for("")  # (every atlas is published: this only finishes off)
		return func() -> bool: return true)
	return out


## Draws the voxel sprite for this prop (walls and gates along y are the x ones mirrored).
func _draw_sprite() -> bool:
	var mirror := kind.ends_with("_y") and sprite_for(kind).is_empty()
	var spr := sprite_for(kind.trim_suffix("_y") + "_x" if mirror else kind)
	var is_hero_stall := kind == "stall" and _is_hero_stall()
	var is_stall2 := false
	var stall_key := ""
	if kind == "stall" and _stall_count > 0:  # each stall in the market is a different one
		if is_hero_stall and not sprite_for("stall_hero").is_empty():
			stall_key = "stall_hero"
		else:
			var idx := posmod(hash([cell.x, cell.y]), _stall_count)
			is_stall2 = idx == _stall_count - 1
			stall_key = "stall_%d" % idx
		spr = sprite_for(stall_key)
	if spr.is_empty():
		return false
	var s := 1.0 / HeroSprites.TEX_SCALE
	if kind == "stall":
		var back_spr := sprite_for(stall_key + "_back")
		var front_spr := sprite_for(stall_key + "_front")
		if not back_spr.is_empty() and not front_spr.is_empty():
			draw_set_transform(Vector2(0, -lift), 0.0, Vector2(-s if mirror else s, s))
			draw_texture_rect_region(back_spr[0], Rect2(back_spr[2], (back_spr[1] as Rect2).size), back_spr[1])
			draw_set_transform(Vector2(0, -lift), 0.0, Vector2.ONE)
			_draw_stall_worker(is_hero_stall, is_stall2)
			draw_set_transform(Vector2(0, -lift), 0.0, Vector2(-s if mirror else s, s))
			draw_texture_rect_region(front_spr[0], Rect2(front_spr[2], (front_spr[1] as Rect2).size), front_spr[1])
			draw_set_transform(Vector2(0, -lift), 0.0, Vector2.ONE)
			_draw_stall_items(is_hero_stall, is_stall2)
			return true
	draw_set_transform(Vector2(0, -lift), 0.0, Vector2(-s if mirror else s, s))
	draw_texture_rect_region(spr[0], Rect2(spr[2], (spr[1] as Rect2).size), spr[1])
	draw_set_transform(Vector2(0, -lift), 0.0, Vector2.ONE)
	if kind == "stall":
		_draw_stall_items(is_hero_stall, is_stall2)
	return true


func _is_hero_stall() -> bool:
	if _world == null or not is_instance_valid(_world.hero) or not Stall.rented(_world.hero):
		return false
	var face := Vector2i(_world.hero.stall.get("face", Vector2i(-99999, -99999)))
	return abs(face.x - cell.x) <= 1 and abs(face.y - cell.y) <= 1


func _draw_stall_worker(is_hero: bool, is_stall2: bool = false) -> void:
	if is_hero:
		var stand := Vector2i(_world.hero.stall.get("cell", Vector2i(-99999, -99999)))
		if _world.hero.cell != stand:
			return
	elif Npc.phase == "Night":
		return
	var mspr := _merchant_sprite(posmod(hash([cell.x, cell.y, 7]), 4))
	if not mspr.is_empty():
		var ms := (1.15 if is_stall2 else 1.0) / HeroSprites.TEX_SCALE
		var wpos := Vector2(10.0, 6.0 - lift) if is_stall2 else Vector2(-2.0, 14.0 - lift)
		draw_set_transform(wpos, 0.0, Vector2(ms, ms))
		draw_texture_rect_region(mspr[0], Rect2(mspr[2], (mspr[1] as Rect2).size), mspr[1])
		draw_set_transform(Vector2.ZERO, 0.0, Vector2.ONE)


func _draw_stall_items(is_hero: bool, is_stall2: bool = false) -> void:
	if _stall_item_count <= 0:
		return
	# 3x2 isometric grid on the front wooden display table (1 item centered per cell).
	# Market Stall 2 also has a 3x1 (1x3) grid on its raised upper display counter.
	var slots: Array[Vector2] = []
	var origin := Vector2(-56.0, -25.0 - lift) if is_stall2 else Vector2(-50.0, -15.0 - lift)
	var u_step := Vector2(27.0, 13.5) if is_stall2 else Vector2(23.3, 11.65)
	var v_step := Vector2(-14.5, 7.25) if is_stall2 else Vector2(-12.5, 6.25)
	if is_stall2:
		# Upper 3x1 counter drawn first (further back)
		var origin2 := Vector2(-34.0, -39.0 - lift)
		for col in 3:
			slots.append(origin2 + u_step * float(col))
	for row in 2:
		for col in 3:
			slots.append(origin + u_step * float(col) + v_step * float(row))

	var slot_idx := 0
	var s := 0.42
	var place_item := func(item_idx: int) -> void:
		if slot_idx >= slots.size():
			return
		var ispr := sprite_for("item_%d" % item_idx)
		if ispr.is_empty():
			return
		var sz := (ispr[1] as Rect2).size
		draw_set_transform(slots[slot_idx], 0.0, Vector2(s, s))
		draw_texture_rect_region(ispr[0], Rect2(ispr[2], sz), ispr[1])
		draw_set_transform(Vector2.ZERO, 0.0, Vector2.ONE)
		slot_idx += 1

	if is_hero:
		var items: Dictionary = _world.hero.stall.get("items", {})
		var idx := 0
		for gear_id in items:
			place_item.call(_stall_item_index_for_gear(String(gear_id), idx))
			idx += 1
	else:
		var max_npc := 8 if is_stall2 else 5
		var count := (5 if is_stall2 else 3) + posmod(hash([cell.x, cell.y, 99]), max_npc - (5 if is_stall2 else 3) + 1)
		for i in count:
			place_item.call(posmod(hash([cell.x, cell.y, i]), _stall_item_count))


func _stall_item_index_for_gear(gear_id: String, salt: int) -> int:
	var low := gear_id.to_lower()
	if "bow" in low:
		return 8
	if "sword" in low or "dagger" in low or "axe" in low or "mace" in low or "spear" in low or "staff" in low:
		var weapons := [15, 10, 8]
		return weapons[posmod(hash([gear_id, salt]), weapons.size())]
	if "shield" in low:
		return 2
	if "helm" in low or "hat" in low or "hood" in low:
		return 0
	if "glove" in low or "gauntlet" in low:
		return 18
	if "armor" in low or "plate" in low or "leather" in low or "robe" in low or "tunic" in low or "boots" in low:
		return 3
	if "fish" in low or "trout" in low or "salmon" in low or "perch" in low or "carp" in low or "cod" in low or "bass" in low:
		return 13
	if "bread" in low or "food" in low or "meat" in low or "pie" in low or "stew" in low:
		return 7
	if "potion" in low or "elixir" in low or "flask" in low or "vial" in low:
		var potions := [6, 9, 12, 1]
		return potions[posmod(hash([gear_id, salt]), potions.size())]
	if "scroll" in low or "book" in low or "tome" in low:
		return 16 if "scroll" in low else 5
	return posmod(hash([gear_id, salt]), _stall_item_count)


## True when `c` is inside any building with an inside (indoor props).
static func _indoor_rect(c: Vector2i) -> bool:
	for r in Building._with_interior:
		if r.has_point(c):
			return true
	return false


## True when this prop sits inside a `style == "crypt"` dungeon.
func _is_crypt() -> bool:
	return dungeons != null and Dungeons.is_dungeon(cell) and dungeons.style_at(cell) == "crypt"


## Picks the room-facing direction (N/E/S/W) for a crypt/surface Kit v3 chest so its front faces cleanly.
func _crypt_chest_facing() -> String:
	if kit_chest_facing != "":
		return kit_chest_facing
	if dungeons == null or not Dungeons.is_dungeon(cell):
		return "S"
	var at := Dungeons.locate(cell)
	var lay := dungeons.level(at["region"], at["level"])
	var fc: Dictionary = lay.get("floor_cells", {})
	if not fc.has(cell + Vector2i(0, -1)):
		return "S"
	if not fc.has(cell + Vector2i(-1, 0)):
		return "E"
	if not fc.has(cell + Vector2i(0, 1)):
		return "N"
	if not fc.has(cell + Vector2i(1, 0)):
		return "W"
	return "S"


func _is_corrupted_oasis() -> bool:
	return dungeons != null and Dungeons.is_dungeon(cell) and dungeons.style_at(cell) == "corrupted_oasis"


## Resolves the Kit v3 piece `{sheet, id, opened, dim_fallback}` for crypt & corrupted_oasis
## `stairs_up`, `stairs_down`, and `chest` (or surface cemetery chests when `CemeteryKit` is active,
## swapping opened chests to `dungeon_props/chest_open_{N,E,S,W}`),
## or `{}` when falling back to legacy `layers/props.png`.
func crypt_kit_spec(open_override: Variant = null) -> Dictionary:
	var use_kit_stairs := (kind == "stairs_up" or kind == "stairs_down") and (_is_crypt() or _is_corrupted_oasis())
	var use_kit_chest := kind == "chest" and (_is_crypt() or _is_corrupted_oasis() or cemetery_kit_chest or kit_chest)
	if not use_kit_stairs and not use_kit_chest:
		return {}
	if use_kit_stairs:
		var res := DungeonKit.resolve_prop(kind)
		if res.is_empty():
			return {}
		return {"sheet": res["sheet"], "id": res["id"], "opened": false, "dim_fallback": false}
	if use_kit_chest:
		var is_open: bool = bool(open_override) if open_override != null else (dungeons != null and dungeons.opened.has(cell))
		var f := _crypt_chest_facing()
		if is_open:
			var open_res := DungeonKit.resolve_prop("chest_open", f)
			if not open_res.is_empty():
				return {"sheet": open_res["sheet"], "id": open_res["id"], "opened": true, "dim_fallback": false}
			var fb_res := DungeonKit.resolve_prop("chest", f)
			if not fb_res.is_empty():
				return {"sheet": fb_res["sheet"], "id": fb_res["id"], "opened": true, "dim_fallback": true}
			return {}
		var closed_res := DungeonKit.resolve_prop("chest", f)
		if not closed_res.is_empty():
			return {"sheet": closed_res["sheet"], "id": closed_res["id"], "opened": false, "dim_fallback": false}
	return {}


func _draw_crypt_kit() -> bool:
	var use_kit := ((_is_crypt() or _is_corrupted_oasis()) and kind in ["stairs_up", "stairs_down", "chest"]) \
		or ((cemetery_kit_chest or kit_chest) and kind == "chest")
	if not use_kit:
		return false
	var spec := crypt_kit_spec()
	if spec.is_empty():
		return false
	var m: Dictionary = BuildingKit.sheet(String(spec["sheet"])).get(String(spec["id"]), {})
	var tex := BuildingKit.page(m) if not m.is_empty() else null
	if tex == null:
		return false
	var mod := Color(0.55, 0.52, 0.58, 1.0) if bool(spec["dim_fallback"]) else Color.WHITE
	draw_texture_rect_region(tex, BuildingKit.dest_rect(m, Vector2.ZERO), BuildingKit.src_rect(m), mod)
	return true


## Mine props from the cube sprite sheet (MineProps). False (the code-drawn placeholder follows) when the sheet is missing or the
## wall faces the wrong way (a low rim seen from behind has no sprite).
func _draw_mine() -> bool:
	if not MineProps.ready():
		return false
	var sprite_name := ""
	var at := Vector2.ZERO  # where the sprite's origin lies, relative to the node
	match kind:
		"wall_torch":
			var face: Vector2i = get_meta("face", Vector2i.ZERO) as Vector2i
			var f := MineProps.facing(face)
			sprite_name = "torch_" + f if f != "" else ""
			at = _sdir(face) * 0.5
		"timber", "tunnel_mouth", "decline":
			var d: Vector2i = get_meta("dir", Vector2i.ZERO) as Vector2i
			var f2 := MineProps.facing(-d)
			var base := "timber_" if kind == "timber" else "mouth_" if kind == "tunnel_mouth" else "decline_"
			sprite_name = base + f2 if f2 != "" else ""
			at = _sdir(d) * 0.5
		"minecart":
			sprite_name = "cart_x" if (get_meta("along", Vector2i(1, 0)) as Vector2i).x != 0 else "cart_y"
		"stalagmite":
			sprite_name = "stal_%d" % MineProps.stalagmite_variant(cell)
		"rails":
			return _draw_rails()
	if sprite_name == "":
		return false
	var p := MineProps.piece(sprite_name)
	if p.is_empty():
		return false
	var sc := 1.0 / float(p["scale"])
	var r: Rect2 = p["rect"]
	draw_texture_rect_region(p["tex"] as Texture2D, Rect2(at - (p["anchor"] as Vector2) * sc, r.size * sc), r)
	if kind == "wall_torch":
		_flame(at + MineProps.flame(sprite_name) + Vector2(0, 2), 0.25)  # (halved flame inside the 50% smaller iron cage)
	return true


## The smooth rail curve's piece for this cell (MineProps.plan_track): two rails and the sleepers, no per-cell straight stubs.
func _draw_rails() -> bool:
	if not has_meta("seg"):
		return false
	var seg: PackedVector2Array = get_meta("seg")
	if seg.size() < 2:
		return true
	for t: Array in get_meta("ties", []):
		var pos: Vector2 = t[0]
		var tan: Vector2 = t[1]
		var nrm := Vector2(-tan.y, tan.x)
		draw_line(MineProps.to_px(pos - nrm * 0.27), MineProps.to_px(pos + nrm * 0.27), Color("2c1e12"), 4.0)
	for side in [-1.0, 1.0]:
		var line := PackedVector2Array()
		for i in seg.size():
			var d := seg[mini(i + 1, seg.size() - 1)] - seg[maxi(i - 1, 0)]
			var nrm2 := Vector2(-d.y, d.x).normalized()
			line.append(MineProps.to_px(seg[i] + nrm2 * MineProps.GAUGE * side))
		var shade := line.duplicate()
		for i in shade.size():
			shade[i] += Vector2(0, 1.5)
		draw_polyline(shade, Color("3e3d44"), 2.0)
		draw_polyline(line, Color("8e8f98"), 1.6)
	return true


func _draw() -> void:
	if _world != null and not _world.draws:
		return
	if Building.hidden_indoors(cell) and not Upstairs.is_upstairs(cell):
		return  # indoor things show only while the building is cut away
	if lift != 0.0 or sort_shift != 0.0:
		draw_set_transform(Vector2(0, -lift - sort_shift))
	if _draw_crypt_kit():
		return
	if _big_fountain():
		FountainArt.draw(self, Vector2(0, -16.0 - lift), maxi(_frame, 0))  # (the footprint centre is half a cell up from the cell)
		return
	if get_meta("mine", false) and _draw_mine():
		return  # (before _draw_sprite: the crypt's wall_torch sprite would otherwise win)
	if _draw_sprite():
		return
	if _draw_built():
		return
	match kind:
		# --- Lights ---
		"torch":
			draw_colored_polygon(_ellipse(Vector2(0, 2), 7, 3.5), Color(0, 0, 0, 0.25))
			draw_rect(Rect2(-2, -42, 4, 44), Color("4a3220"))
			draw_rect(Rect2(-3.5, -46, 7, 6), Color("2c2620"))
			_flame(Vector2(0, -48), 1.0)
		"wall_torch":
			draw_rect(Rect2(-1.5, -52, 3, 12), Color("3a2a1a"))
			draw_line(Vector2(0, -44), Vector2(6, -40), Color("2c2620"), 2.0)
			_flame(Vector2(0, -54), 0.8)
		"brazier":
			draw_colored_polygon(_ellipse(Vector2(0, 2), 13, 6), Color(0, 0, 0, 0.25))
			for x in [-8.0, 0.0, 8.0]:
				draw_line(Vector2(x, 0), Vector2(x * 0.6, -18), Color("3a3530"), 2.0)
			draw_colored_polygon(_ellipse(Vector2(0, -20), 13, 6), Color("4a4540"))
			draw_colored_polygon(_ellipse(Vector2(0, -21), 10, 4.5), Color("a8461c"))
			_flame(Vector2(-4, -24), 0.9)
			_flame(Vector2(4, -23), 0.8)
		"candles":
			for i in 3:
				var p := Vector2(-5.0 + i * 5.0, -24.0 + (i % 2) * 2.0)
				draw_rect(Rect2(p.x - 1.2, p.y, 2.4, 6), Color("efe6cc"))
				_flame(p + Vector2(0, -1), 0.3)
		# --- Tavern seating ---
		"bar_counter":
			_box(0.98, 0.5, 20, Color("7a4e2c"), Color("5e3a20"), Color("4a2c18"))
			_box(0.98, 0.56, 3, Color("9a6a3e"), Color("7a5232"), Color("5e3e24"), 20)
			for i in 2:
				var p := Vector2(-8.0 + i * 14.0, -26.0)
				draw_rect(Rect2(p.x - 2.5, p.y, 5, 6), Color("c9a24a"))
				draw_rect(Rect2(p.x - 2.5, p.y - 1.5, 5, 2), Color("f4f0e0"))
		"stool":
			draw_colored_polygon(_ellipse(Vector2(0, 2), 8, 4), Color(0, 0, 0, 0.2))
			for x in [-4.0, 4.0]:
				draw_line(Vector2(x, 2), Vector2(x * 0.7, -14), Color("4a3220"), 2.0)
			draw_colored_polygon(_ellipse(Vector2(0, -15), 7, 3.5), Color("8a5a34"))
		"chair":
			draw_colored_polygon(_ellipse(Vector2(0, 2), 9, 4.5), Color(0, 0, 0, 0.2))
			_box(0.26, 0.26, 3, Color("8a5a34"), Color("6e4628"), Color("54341c"), 12)
			for x in [-6.0, 6.0]:
				draw_line(Vector2(x, 2), Vector2(x, -12), Color("4a3220"), 2.0)
			draw_rect(Rect2(-7, -30, 14, 15), Color("6e4628"))
		"booth":
			_box(0.9, 0.36, 12, Color("7a3a2c"), Color("5e2c20"), Color("4a2218"))
			_box(0.9, 0.12, 30, Color("5e3a20"), Color("4a2c18"), Color("3a2210"), 0)
			draw_rect(Rect2(-26, -40, 52, 6), Color("6e4628"))
		"round_table":
			draw_colored_polygon(_ellipse(Vector2(0, 3), 22, 10), Color(0, 0, 0, 0.22))
			draw_rect(Rect2(-2.5, -16, 5, 18), Color("4a3220"))
			draw_colored_polygon(_ellipse(Vector2(0, -18), 22, 11), Color("8a5a34"))
			draw_colored_polygon(_ellipse(Vector2(0, -19), 19, 9), Color("9a6a3e"))
			draw_rect(Rect2(-9, -27, 5, 7), Color("c9a24a"))
			draw_rect(Rect2(-9, -28.5, 5, 2), Color("f4f0e0"))
			draw_colored_polygon(_ellipse(Vector2(6, -21), 7, 3.5), Color("d9d0c0"))
			draw_circle(Vector2(6, -22), 3.0, Color("b06a3a"))
			for i in 2:
				var p := Vector2(-1.0 + i * 3.0, -26.0)
				draw_rect(Rect2(p.x - 1.0, p.y, 2.0, 5), Color("efe6cc"))
				_flame(p + Vector2(0, -1), 0.25)
		"keg":
			draw_colored_polygon(_ellipse(Vector2(0, 2), 14, 6), Color(0, 0, 0, 0.22))
			_box(0.3, 0.3, 4, Color("4a3220"), Color("3a2410"), Color("2c1a0c"))
			draw_colored_polygon(_ellipse(Vector2(0, -16), 12, 12), Color("8a5a34"))
			draw_arc(Vector2(0, -16), 12.0, 0.0, TAU, 20, Color("3a3530"), 2.0)
			draw_circle(Vector2(0, -16), 3.0, Color("c9a24a"))
		# --- Inside the hero's house ---
		"rug":
			draw_colored_polygon(PackedVector2Array([Vector2(-26, 0), Vector2(0, -13), Vector2(26, 0), Vector2(0, 13)]), Color("8a3a3a"))
			draw_colored_polygon(PackedVector2Array([Vector2(-18, 0), Vector2(0, -9), Vector2(18, 0), Vector2(0, 9)]), Color("c9a24a"))
			draw_colored_polygon(PackedVector2Array([Vector2(-10, 0), Vector2(0, -5), Vector2(10, 0), Vector2(0, 5)]), Color("3a5a8a"))
		"painting":
			draw_rect(Rect2(-14, -52, 28, 22), Color("6e4628"))
			draw_rect(Rect2(-11, -49, 22, 16), Color("6fa0c8"))
			draw_colored_polygon(PackedVector2Array([Vector2(-11, -33), Vector2(-3, -42), Vector2(4, -36), Vector2(11, -43), Vector2(11, -33)]), Color("4f7a3a"))
			draw_circle(Vector2(6, -45), 2.5, Color("f0d068"))
		"curtains":
			draw_rect(Rect2(-16, -56, 32, 3), Color("4a3220"))
			for x in [-14.0, 6.0]:
				draw_colored_polygon(PackedVector2Array([Vector2(x, -53), Vector2(x + 8, -53), Vector2(x + 6, -22), Vector2(x - 1, -22)]), Color("8a2e3e"))
		"table_chairs":
			draw_colored_polygon(_ellipse(Vector2(0, 3), 22, 10), Color(0, 0, 0, 0.2))
			_box(0.5, 0.36, 3, Color("9a6a3e"), Color("7a5232"), Color("5e3e24"), 16)
			for p in [Vector2(-12, 0), Vector2(12, 0), Vector2(0, 6)]:
				draw_line(p, p + Vector2(0, -16), Color("4a3220"), 2.0)
			draw_rect(Rect2(-30, -24, 8, 14), Color("6e4628"))
			draw_rect(Rect2(22, -24, 8, 14), Color("6e4628"))
		# --- Things a hero puts round their house ---
		"flowerbed":
			# The whole tile, edge to edge, so beds side by side join into one; flowers spread to the
			# edges, placed by world position so they carry on across the join.
			_tile_bed(Color("3f5a2a"), Color("3f5a2a"))
			var petals := [Color("e85a6a"), Color("f0c84a"), Color("d98ae0"), Color("f4f0e0"), Color("6aa0f0")]
			for i in 4:
				for j in 4:
					var h := _hash01(cell.x * 4 + i, cell.y * 4 + j)
					var p := _in_tile((i + 0.5 + (h - 0.5) * 0.6) / 4.0, (j + 0.5 + (fposmod(h * 7.3, 1.0) - 0.5) * 0.6) / 4.0)
					draw_line(p, p + Vector2(0, -6), Color("2f5a24"), 1.5)
					draw_circle(p + Vector2(0, -7), 2.4, petals[int(h * 97.0) % petals.size()])
		"stairs":
			# A wooden staircase climbing toward the back wall, with a rail.
			for i in 6:
				var y := 6.0 - i * 7.0
				var x := -10.0 + i * 3.0
				draw_colored_polygon(PackedVector2Array([Vector2(x - 14, y), Vector2(x + 2, y - 8), Vector2(x + 14, y - 2), Vector2(x - 2, y + 6)]), Color("9a6a3e").lightened(i * 0.03))
				draw_colored_polygon(PackedVector2Array([Vector2(x - 14, y), Vector2(x - 2, y + 6), Vector2(x - 2, y + 11), Vector2(x - 14, y + 5)]), Color("6e4628"))
			draw_line(Vector2(4, 10), Vector2(22, -30), Color("4a3020"), 2.5)
			for i in 4:
				var p := Vector2(4, 10).lerp(Vector2(22, -30), i / 3.0)
				draw_line(p, p + Vector2(0, 8), Color("4a3020"), 1.5)
		"stairs_down":
			# A stairwell in the floor, steps going down into the dark, a rail round it.
			draw_colored_polygon(PackedVector2Array([Vector2(-22, 0), Vector2(0, -11), Vector2(22, 0), Vector2(0, 11)]), Color("2a2018"))
			for i in 3:
				var s := 1.0 - i * 0.25
				draw_colored_polygon(PackedVector2Array([Vector2(-16 * s, 2 + i * 2), Vector2(0, -6 * s + i * 2), Vector2(16 * s, 2 + i * 2), Vector2(0, 8 * s + i * 2)]), Color("7a5634").darkened(i * 0.3))
			for c in [Vector2(-22, 0), Vector2(0, -11), Vector2(22, 0)]:
				draw_line(c, c + Vector2(0, -12), Color("4a3020"), 2.0)
			draw_line(Vector2(-22, -12), Vector2(0, -23), Color("6e4628"), 2.0)
			draw_line(Vector2(0, -23), Vector2(22, -12), Color("6e4628"), 2.0)
		"waystone_portal":
			# Trodden earth, and a tall oval of blue light standing on it, softly pulsing.
			draw_colored_polygon(_ellipse(Vector2(0, 2), 30, 14), Color("5a4630"))
			draw_colored_polygon(_ellipse(Vector2(0, 2), 20, 9), Color("4a3826"))
			var pulse := 0.85 + 0.15 * sin(_t * 3.0 + _seed * 6.0)
			for i in 5:
				var s := 1.0 - i * 0.16
				draw_colored_polygon(_ellipse(Vector2(0, -26), 12.0 * s + 3.0, 26.0 * s + 4.0), Color(0.35, 0.5, 1.0, (0.18 + i * 0.16) * pulse))
			draw_colored_polygon(_ellipse(Vector2(-2, -30), 4, 14), Color(0.92, 0.96, 1.0, 0.85 * pulse))
		"cellar_hatch":
			# Stone steps down to a wooden trapdoor thrown open, in a low stone frame.
			draw_colored_polygon(PackedVector2Array([Vector2(-26, 0), Vector2(0, -13), Vector2(26, 0), Vector2(0, 13)]), Color("6d6a64"))
			draw_colored_polygon(PackedVector2Array([Vector2(-18, 0), Vector2(0, -9), Vector2(18, 0), Vector2(0, 9)]), Color("1c1814"))
			for i in 3:
				var s := 1.0 - i * 0.28
				draw_colored_polygon(PackedVector2Array([Vector2(-14 * s, 2 + i * 2), Vector2(0, -5 * s + i * 2), Vector2(14 * s, 2 + i * 2), Vector2(0, 7 * s + i * 2)]), Color("4a4540").darkened(i * 0.25))
			draw_colored_polygon(PackedVector2Array([Vector2(-18, 0), Vector2(0, -9), Vector2(0, -30), Vector2(-18, -21)]), Color("7a5634"))
			for j in 3:
				draw_line(Vector2(-18, -6 - j * 6), Vector2(0, -15 - j * 6), Color("5a3e24"), 1.5)
			draw_circle(Vector2(-10, -14), 1.6, Color("c9a24a"))
		"lantern":
			draw_colored_polygon(_ellipse(Vector2(0, 2), 7, 3.5), Color(0, 0, 0, 0.25))
			draw_rect(Rect2(-1.5, -38, 3, 40), Color("3a332c"))
			draw_rect(Rect2(-5, -50, 10, 12), Color("2c2620"))
			var glow := 0.75 + 0.2 * sin(_t * 5.0 + _seed * 6.0)
			draw_rect(Rect2(-3.5, -48, 7, 8), Color(1.0, 0.82, 0.4, glow))
			draw_circle(Vector2(0, -44), 16.0, Color(1.0, 0.8, 0.4, 0.12 * glow))
		"bench":
			draw_colored_polygon(_ellipse(Vector2(0, 3), 20, 7), Color(0, 0, 0, 0.2))
			_box(0.5, 0.16, 3, Color("9a7044"), Color("7a5634"), Color("5e4126"), 8)
			for x in [-12.0, 12.0]:
				draw_rect(Rect2(x - 1.5, -8 + x * 0.25, 3, 9), Color("5e4126"))
			draw_line(Vector2(-15, -18 - 4), Vector2(15, -18 + 4), Color("8a6038"), 3.0)
		"woodpile":
			draw_colored_polygon(_ellipse(Vector2(0, 3), 20, 8), Color(0, 0, 0, 0.22))
			for row in 3:
				for i in 4 - row:
					var p := Vector2(-12.0 + i * 8.0 + row * 4.0, -2.0 - row * 6.0 + i * 2.0)
					draw_circle(p, 4.2, Color("6b4a2b"))
					draw_circle(p, 2.6, Color("c9a06a"))
		"birdbath":
			draw_colored_polygon(_ellipse(Vector2(0, 2), 11, 5), Color(0, 0, 0, 0.22))
			draw_rect(Rect2(-2.5, -18, 5, 20), Color("9a9790"))
			draw_colored_polygon(_ellipse(Vector2(0, -20), 13, 6), Color("b0ada6"))
			draw_colored_polygon(_ellipse(Vector2(0, -20), 10, 4.2), Color("6fb4d8"))
		"scarecrow":
			draw_colored_polygon(_ellipse(Vector2(0, 2), 8, 4), Color(0, 0, 0, 0.22))
			draw_rect(Rect2(-1.5, -40, 3, 42), Color("6b4a2b"))
			draw_rect(Rect2(-14, -32, 28, 3), Color("6b4a2b"))
			draw_colored_polygon(PackedVector2Array([Vector2(-10, -31), Vector2(10, -31), Vector2(7, -12), Vector2(-7, -12)]), Color("8a5a3a"))
			draw_circle(Vector2(0, -40), 6.0, Color("d9c27a"))
			draw_colored_polygon(PackedVector2Array([Vector2(-9, -44), Vector2(9, -44), Vector2(0, -56)]), Color("5a4630"))
		"veg_patch":
			# Rows of plants along the map axis, lined up across neighbouring patches.
			_tile_bed(Color("5a4128"), Color("5a4128"))
			for i in 4:
				for j in 3:
					var p := _in_tile((i + 0.5) / 4.0, (j + 0.5) / 3.0)
					draw_circle(p + Vector2(0, -2), 3.4, Color("4f8a34").lerp(Color("7fae3a"), _hash01(cell.x * 4 + i, cell.y * 3 + j)))
		"fountain":
			# A round basin with a column and a spout (a 2x2 landmark: drawn round its front cell).
			var c0 := Vector2(0, -16)
			draw_colored_polygon(_ellipse(c0 + Vector2(0, 4), 46, 23), Color(0, 0, 0, 0.22))
			draw_colored_polygon(_ellipse(c0, 42, 21), Color("8e8c86"))
			draw_colored_polygon(_ellipse(c0 + Vector2(0, -8), 42, 21), Color("a6a49d"))
			draw_colored_polygon(_ellipse(c0 + Vector2(0, -8), 35, 17.5), Color("3f6f96"))
			draw_rect(Rect2(c0.x - 5, c0.y - 44, 10, 36), Color("9a988f"))
			draw_colored_polygon(_ellipse(c0 + Vector2(0, -44), 9, 4.5), Color("b4b2aa"))
			var spray := 0.5 + 0.5 * sin(_t * 3.0)
			draw_line(c0 + Vector2(0, -46), c0 + Vector2(-12, -20), Color(0.75, 0.88, 1.0, 0.6 + 0.2 * spray), 2.0)
			draw_line(c0 + Vector2(0, -46), c0 + Vector2(12, -20), Color(0.75, 0.88, 1.0, 0.6 + 0.2 * spray), 2.0)
		"gallows":
			draw_colored_polygon(_ellipse(Vector2(0, -12), 40, 20), Color(0, 0, 0, 0.2))
			_box(1.1, 1.1, 16, Color("7a5a3a"), Color("6a4a2c"), Color("4e361f"), 8.0)
			draw_rect(Rect2(-22, -110, 6, 86), Color("4a3420"))
			draw_rect(Rect2(-22, -112, 44, 6), Color("4a3420"))
			draw_line(Vector2(-16, -96), Vector2(-4, -108), Color("4a3420"), 4.0)
			draw_line(Vector2(14, -106), Vector2(14, -78), Color("c8b48a"), 1.5)
			draw_arc(Vector2(14, -73), 5.0, 0.0, TAU, 12, Color("c8b48a"), 1.5)
		"hitching_post":
			draw_colored_polygon(_ellipse(Vector2(0, 2), 12, 6), Color(0, 0, 0, 0.2))
			for x in [-10.0, 10.0]:
				draw_rect(Rect2(x - 1.5, -26, 3, 27), Color("5b3a1c"))
			draw_rect(Rect2(-13, -26, 26, 4), Color("6b4a2b"))
		"well":
			draw_colored_polygon(_ellipse(Vector2(0, 2), 18, 9), Color(0, 0, 0, 0.25))
			_box(0.34, 0.34, 12, Color("8e8c86"), Color("77756f"), Color("5d5b56"))
			draw_colored_polygon(_ellipse(Vector2(0, -12), 13, 6.5), Color("2a3a4a"))
			for x in [-13.0, 13.0]:
				draw_rect(Rect2(x - 1.5, -38, 3, 26), Color("5b3a1c"))
			draw_colored_polygon(PackedVector2Array([Vector2(-18, -36), Vector2(0, -48), Vector2(18, -36), Vector2(0, -28)]), Color("8a4a2e"))
			draw_line(Vector2(0, -34), Vector2(0, -16), Color("3a2a1a"), 1.0)
			draw_rect(Rect2(-3, -18, 6, 5), Color("6b4a2b"))
		"stall":
			var cloth := [Color("b84a3a"), Color("3a6ab8"), Color("c9a03a"), Color("4a8a4a")][int(_seed * 4.0) % 4] as Color
			draw_colored_polygon(_ellipse(Vector2(0, 2), 20, 10), Color(0, 0, 0, 0.22))
			_box(0.4, 0.3, 10, Color("8a6038"), Color("7a5432"), Color("5e3f24"))
			for x in [-14.0, 14.0]:
				draw_rect(Rect2(x - 1, -34, 2, 26), Color("4a3420"))
			draw_colored_polygon(PackedVector2Array([Vector2(-20, -32), Vector2(0, -42), Vector2(20, -32), Vector2(0, -24)]), cloth)
			draw_colored_polygon(PackedVector2Array([Vector2(-20, -32), Vector2(0, -24), Vector2(0, -21), Vector2(-20, -29)]), cloth.darkened(0.3))
			for i in 4:
				draw_circle(Vector2(-8 + i * 5, -12 + i * 1.5), 2.2, [Color("d9a03a"), Color("8ab84a"), Color("c84a3a"), Color("e8d090")][i])
		"crop":
			# Plants in rows filling the tile, so a field reads as one field, not a grid of tufts.
			var leaf := Color("6a8f3a").lerp(Color("a89a3a"), _seed)
			for i in 4:
				for j in 2:
					var h := _hash01(cell.x * 4 + i, cell.y * 2 + j)
					var p := _in_tile((i + 0.5) / 4.0, (j + 0.5) / 2.0)
					draw_line(p, p + Vector2(-2, -8 - h * 4.0), leaf.darkened(0.2), 2.0)
					draw_line(p, p + Vector2(3, -6 - h * 3.0), leaf, 2.0)
		"grave":
			draw_colored_polygon(_ellipse(Vector2(0, 3), 12, 5), Color(0.25, 0.2, 0.15, 0.6))
			if _seed < 0.35:
				# Wooden cross.
				draw_rect(Rect2(-1.5, -18, 3, 20), Color("6b4a2b"))
				draw_rect(Rect2(-6, -13, 12, 3), Color("6b4a2b"))
			else:
				var stone := Color("8e8c86").lerp(Color("6d6b66"), _seed)
				_box(0.18, 0.08, 16 + _seed * 6, stone.lightened(0.15), stone, stone.darkened(0.3), -2)
				draw_circle(Vector2(0, -16 - _seed * 6), 5.5, stone.lightened(0.1))
		"plot_fence", "plot_gate":
			_draw_plot_fence(kind == "plot_gate")
		"fence":
			var wood := Color("7a5634")
			for x in [-10.0, 10.0]:
				draw_rect(Rect2(x - 1.5, -16 + x * 0.5, 3, 16), wood.darkened(0.2))
			draw_line(Vector2(-11, -12 - 5), Vector2(11, -12 + 5), wood, 2.0)
			draw_line(Vector2(-11, -6 - 5), Vector2(11, -6 + 5), wood, 2.0)
		"tent":
			var canvas := Color("cdbb8f").lerp(Color("a3895c"), _seed)
			var apex := Vector2(0, -34)
			draw_colored_polygon(PackedVector2Array([Vector2(-26, 2), Vector2(0, 14), apex]), canvas)
			draw_colored_polygon(PackedVector2Array([Vector2(0, 14), Vector2(26, 2), apex]), canvas.darkened(0.25))
			draw_colored_polygon(PackedVector2Array([Vector2(-6, 11), Vector2(4, 13), Vector2(-1, -12)]), Color("2b2016"))
			draw_line(apex, apex + Vector2(0, -6), Color("5a3d22"), 2.0)
		"campfire":
			for i in 7:
				var a := TAU * i / 7.0
				draw_circle(Vector2(cos(a) * 9, sin(a) * 4.5), 3.0, Color("6e6a64"))
			draw_line(Vector2(-7, -1), Vector2(7, 2), Color("5a3d22"), 3.0)
			draw_line(Vector2(-6, 3), Vector2(6, -2), Color("4a3220"), 3.0)
			var f := 1.0 + 0.18 * sin(_t * 11.0 + _seed * 6.0) + 0.1 * sin(_t * 23.0)
			draw_colored_polygon(PackedVector2Array([Vector2(-6, 0), Vector2(6, 0), Vector2(0, -18 * f)]), Color("e8672a"))
			draw_colored_polygon(PackedVector2Array([Vector2(-3.5, 0), Vector2(3.5, 0), Vector2(0, -11 * f)]), Color("ffd35a"))
			draw_circle(Vector2(0, -4), 22.0, Color(1.0, 0.6, 0.2, 0.08 * f))
		"altar":
			_box(0.55, 0.55, 12, Color("a9a59b"), Color("8a867c"), Color("6c695f"))
			_box(0.35, 0.35, 6, Color("bdb9ae"), Color("9a968b"), Color("7a776d"), 12)
			var g := 0.75 + 0.25 * sin(_t * 2.2)
			draw_circle(Vector2(0, -26), 6.0, Color(0.6, 0.8, 1.0, 0.9 * g))
			draw_circle(Vector2(0, -26), 13.0, Color(0.6, 0.8, 1.0, 0.18 * g))
		# --- Caves and mines (MineLayout): placeholder art, to be replaced by the kit's pieces ---
		"tunnel_mouth":
			# The inner end of the way out: a timber frame round a dark opening in the back wall.
			var tm := _sdir(get_meta("dir", Vector2i(-1, 0)) as Vector2i)
			var wood_m := Color("7a5634")
			draw_colored_polygon(_ellipse(tm * 0.35 + Vector2(0, 2), 26, 12), Color(0.03, 0.03, 0.04, 0.8))
			draw_colored_polygon(PackedVector2Array([tm * 0.5 + Vector2(-16, 2), tm * 0.5 + Vector2(16, 2), tm * 0.5 + Vector2(14, -30), tm * 0.5 + Vector2(-14, -30)]), Color("0d0b0a"))
			draw_rect(Rect2(tm.x * 0.5 - 19, tm.y * 0.5 - 34, 4, 38), wood_m)
			draw_rect(Rect2(tm.x * 0.5 + 15, tm.y * 0.5 - 34, 4, 38), wood_m.darkened(0.25))
			draw_rect(Rect2(tm.x * 0.5 - 21, tm.y * 0.5 - 38, 42, 5), wood_m.lightened(0.1))
		"decline":
			# A sloping tunnel going down: a dark ramp with timber ribs, ending in the dark.
			var dd := _sdir(get_meta("dir", Vector2i(1, 0)) as Vector2i)
			var side := Vector2(-dd.y, dd.x).normalized() * 14.0
			draw_colored_polygon(PackedVector2Array([-side, side, side + dd * 0.9, -side + dd * 0.9]), Color("0f0d0c"))
			for i in 4:
				var q := dd * (0.15 + i * 0.22)
				draw_line(q - side, q + side, Color("5a3d22"), 3.0)
			draw_line(-side, -side + dd * 0.9, Color("7a5634"), 2.0)
			draw_line(side, side + dd * 0.9, Color("7a5634"), 2.0)
		"timber":
			# A pit prop against the rock: two posts and a cap beam toward the wall.
			var wd := _sdir(get_meta("dir", Vector2i(0, 1)) as Vector2i) * 0.42
			var wood_t := Color("7a5634")
			draw_line(wd + Vector2(0, 0), wd + Vector2(0, -34), wood_t, 4.0)
			draw_line(Vector2(0, 0), Vector2(0, -34), wood_t.darkened(0.2), 4.0)
			draw_line(Vector2(0, -34), wd + Vector2(0, -36), wood_t.lightened(0.1), 4.0)
		"rails":
			var al := _sdir(get_meta("along", Vector2i(1, 0)) as Vector2i)
			var sd := Vector2(-al.y, al.x).normalized() * 5.0
			for k in [-0.5, -0.17, 0.17, 0.5]:
				draw_line(al * k - sd * 1.3, al * k + sd * 1.3, Color("5a3d22"), 2.0)
			draw_line(-al * 0.5 - sd, al * 0.5 - sd, Color("8a8a8a"), 1.5)
			draw_line(-al * 0.5 + sd, al * 0.5 + sd, Color("8a8a8a"), 1.5)
		"stalagmite":
			# A tall spire of cave rock, with a smaller one beside it.
			var st := Color("7d776d").lerp(Color("66615a"), _seed)
			for spire: Array in [[Vector2(-4, 0), 9.0, 38.0 + _seed * 14.0], [Vector2(9, 4), 6.0, 20.0 + _seed * 8.0]]:
				var b: Vector2 = spire[0]
				var w: float = spire[1]
				var h: float = spire[2]
				draw_colored_polygon(PackedVector2Array([b + Vector2(-w, 0), b + Vector2(-w * 0.35, -h * 0.6), b + Vector2(0, -h), b + Vector2(w * 0.4, -h * 0.55), b + Vector2(w, 0)]), st)
				draw_colored_polygon(PackedVector2Array([b + Vector2(0, -h), b + Vector2(w * 0.4, -h * 0.55), b + Vector2(w, 0), b + Vector2(w * 0.2, 0)]), st.darkened(0.3))
		"standing_stone":
			var s := Color("8f8e88").lerp(Color("74726b"), _seed)
			_box(0.22, 0.16, 30 + _seed * 14, s.lightened(0.12), s, s.darkened(0.3))
		"palisade":
			var wood := Color("8a6038").lerp(Color("6b4a2b"), _seed)
			for x in [-12.0, 0.0, 12.0]:
				var h := 26.0 + fposmod(x * 7.0 + _seed * 9.0, 6.0)
				var top := Vector2(x, -h + x * 0.5)
				draw_rect(Rect2(x - 3, top.y + 4, 6, h - 4), wood)
				draw_colored_polygon(PackedVector2Array([Vector2(x - 3, top.y + 4), Vector2(x + 3, top.y + 4), top]), wood.lightened(0.15))
				draw_line(Vector2(x + 2.5, top.y + 4), Vector2(x + 2.5, top.y + h), wood.darkened(0.3), 1.0)
		"cave_mouth":
			draw_colored_polygon(_ellipse(Vector2(0, -6), 22, 16), Color("6e6b63"))
			draw_colored_polygon(_ellipse(Vector2(0, -2), 15, 11), Color("0d0b0a"))
			draw_colored_polygon(_ellipse(Vector2(-4, -14), 8, 4), Color("8f8b81"))
		"mine_entrance":
			var wood := Color("7a5634")
			draw_colored_polygon(PackedVector2Array([Vector2(-16, 4), Vector2(16, 4), Vector2(14, -26), Vector2(-14, -26)]), Color("0d0b0a"))
			draw_rect(Rect2(-18, -30, 4, 34), wood)
			draw_rect(Rect2(14, -30, 4, 34), wood.darkened(0.25))
			draw_rect(Rect2(-20, -34, 40, 5), wood.lightened(0.1))
			draw_line(Vector2(-10, 4), Vector2(-10, 14), Color("8a8a8a"), 2.0)
			draw_line(Vector2(10, 4), Vector2(10, 14), Color("8a8a8a"), 2.0)
		"tomb_entrance":
			_box(0.9, 0.7, 6, Color("8f8c84"), Color("74716a"), Color("5a5852"))
			draw_colored_polygon(PackedVector2Array([Vector2(-12, -6), Vector2(0, -12), Vector2(12, -6), Vector2(0, 0)]), Color("0d0b0a"))
			for i in 3:
				draw_line(Vector2(-10 + i * 3, -6 + i * 1.5), Vector2(-2 + i * 3, -10 + i * 1.5), Color("4a4842"), 1.5)
		"stairs_up", "stairs_down":
			var down := kind == "stairs_down"
			draw_colored_polygon(PackedVector2Array([Vector2(-24, 0), Vector2(0, -12), Vector2(24, 0), Vector2(0, 12)]), Color("1a1714") if down else Color("6a655c"))
			for i in 4:
				var y := -8.0 + i * 4.0 if down else 6.0 - i * 4.0
				var w := 18.0 - i * 3.0
				draw_line(Vector2(-w, y + 2), Vector2(w * 0.2, y - 6), Color("8a8579") if down else Color("b5ae9f"), 2.0)
			draw_circle(Vector2(0, -18), 3, Color(1.0, 0.85, 0.5, 0.7) if not down else Color(0.6, 0.7, 1.0, 0.6))
		"chest":
			var open := dungeons != null and dungeons.opened.has(cell)
			_box(0.4, 0.3, 12, Color("9a6b35"), Color("7a5229"), Color("5c3d1d"))
			if open:
				draw_colored_polygon(PackedVector2Array([Vector2(-13, -12), Vector2(0, -18), Vector2(13, -12), Vector2(0, -6)]), Color("1a120a"))
			else:
				_box(0.4, 0.3, 5, Color("b07a3c"), Color("8c5f2e"), Color("6b4722"), 12)
				draw_rect(Rect2(-2, -12, 4, 4), Color("e0bb4f"))
		"crate":
			_box(0.45, 0.45, 18, Color("b08a55"), Color("8f6a3c"), Color("6e4f2b"))
			draw_line(Vector2(-14, -6), Vector2(0, 2), Color("5a3d22"), 1.5)
			draw_line(Vector2(0, 2), Vector2(14, -6), Color("4a3220"), 1.5)


## Screen offset of one cell step along `d` (isometric 64x32 tiles).
static func _sdir(d: Vector2i) -> Vector2:
	return Vector2((d.x - d.y) * 32.0, (d.x + d.y) * 16.0)


static func _ellipse(c: Vector2, rx: float, ry: float) -> PackedVector2Array:
	var pts := PackedVector2Array()
	for i in 16:
		var a := TAU * i / 16.0
		pts.append(c + Vector2(cos(a) * rx, sin(a) * ry))
	return pts


# --- Furniture, town walls and gates (placeholders) ------------------------------------

const STONE_TOP := Color("8c887e")
const STONE_L := Color("6e6a62")
const STONE_R := Color("524f49")
const WOOD_TOP := Color("9a7048")
const WOOD_L := Color("7a5634")
const WOOD_R := Color("5c3f24")


## Map-space box on this cell: u along +x, v along +y (cell = -0.5..0.5), z up in pixels.
## Draws the two faces toward the viewer and the top.
func _mbox(u0: float, u1: float, v0: float, v1: float, z0: float, z1: float, top: Color, left: Color, right: Color) -> void:
	var p := func(u: float, v: float, z: float) -> Vector2: return Vector2((u - v) * 32.0, (u + v) * 16.0 - z)
	draw_colored_polygon(PackedVector2Array([p.call(u0, v1, z0), p.call(u1, v1, z0), p.call(u1, v1, z1), p.call(u0, v1, z1)]), left)
	draw_colored_polygon(PackedVector2Array([p.call(u1, v1, z0), p.call(u1, v0, z0), p.call(u1, v0, z1), p.call(u1, v1, z1)]), right)
	draw_colored_polygon(PackedVector2Array([p.call(u0, v0, z1), p.call(u1, v0, z1), p.call(u1, v1, z1), p.call(u0, v1, z1)]), top)


func _shadow(rx: float = 18.0, ry: float = 9.0) -> void:
	draw_colored_polygon(_ellipse(Vector2(0, 2), rx, ry), Color(0, 0, 0, 0.22))


## Draws the furniture, wall and farm kinds. Returns false for kinds it doesn't know.
func _draw_built() -> bool:
	match kind:
		# --- Town wall, towers and gates ---
		"wall_x":
			_mbox(-0.5, 0.5, -0.3, 0.3, 0, 72, STONE_TOP, STONE_L, STONE_R)
			for u in [-0.4, 0.1]:
				_mbox(u, u + 0.25, -0.3, 0.3, 72, 86, STONE_TOP, STONE_L, STONE_R)
		"wall_y":
			_mbox(-0.3, 0.3, -0.5, 0.5, 0, 72, STONE_TOP, STONE_L, STONE_R)
			for v in [-0.4, 0.1]:
				_mbox(-0.3, 0.3, v, v + 0.25, 72, 86, STONE_TOP, STONE_L, STONE_R)
		"tower", "wall_tower":
			var big := kind == "tower"
			var s := 0.55 if big else 0.45
			var h := 116.0 if big else 96.0
			_shadow(28, 14)
			_mbox(-s, s, -s, s, 0, h, STONE_TOP, STONE_L, STONE_R)
			for c: Vector2 in [Vector2(-s, -s), Vector2(s - 0.22, -s), Vector2(-s, s - 0.22), Vector2(s - 0.22, s - 0.22)]:
				_mbox(c.x, c.x + 0.22, c.y, c.y + 0.22, h, h + 18, STONE_TOP, STONE_L, STONE_R)
			draw_line(Vector2(0, -h * 0.55), Vector2(0, -h * 0.55 + 16), Color("1a1410"), 3.0)  # arrow slit
			if big:
				draw_line(Vector2(0, -h - 18), Vector2(0, -h - 52), Color("4a3420"), 2.0)  # banner pole
				draw_colored_polygon(PackedVector2Array([Vector2(0, -h - 52), Vector2(16, -h - 46), Vector2(0, -h - 40)]), Color("b8402e"))
		"gate_x", "gate_y":
			# An arch over the road: a lintel high above, people walk underneath.
			var gx := kind == "gate_x"
			if gx:
				_mbox(-0.5, 0.5, -0.3, 0.3, 74, 96, STONE_TOP, STONE_L, STONE_R)
			else:
				_mbox(-0.3, 0.3, -0.5, 0.5, 74, 96, STONE_TOP, STONE_L, STONE_R)
			for i in 3:
				var o := -0.3 + i * 0.3
				var a := Vector2((o - (0.31 if gx else 0.0)) * 32.0, (o + (0.31 if gx else 0.0)) * 16.0 - 84) if gx else Vector2((0.31 - o) * 32.0, (0.31 + o) * 16.0 - 84)
				draw_line(a, a + Vector2(0, 14), Color("2a2420"), 2.0)  # portcullis teeth
		# --- Smithy ---
		"forge":
			_shadow(24, 12)
			_mbox(-0.42, 0.42, -0.42, 0.42, 0, 30, Color("8a8279"), Color("6e675f"), Color("54504a"))
			var glow := 0.75 + 0.25 * sin(_t * 6.0 + _seed * 5.0)
			draw_colored_polygon(_ellipse(Vector2(0, -30), 16, 7), Color(1.0, 0.45 * glow, 0.1, 1.0))
			draw_colored_polygon(_ellipse(Vector2(0, -30), 8, 3.5), Color(1.0, 0.85, 0.4 * glow))
			_mbox(-0.15, 0.15, -0.15, 0.15, 54, 110, Color("5e5850"), Color("4a453f"), Color("3a3630"))  # chimney hood
			draw_circle(Vector2(0, -40), 26.0, Color(1.0, 0.5, 0.15, 0.08 * glow))
		"anvil":
			_shadow(12, 6)
			_mbox(-0.12, 0.12, -0.12, 0.12, 0, 14, WOOD_TOP, WOOD_L, WOOD_R)  # stump
			_mbox(-0.3, 0.3, -0.1, 0.1, 14, 24, Color("4a4c52"), Color("34363a"), Color("26282c"))
		"tool_rack":
			_mbox(-0.45, 0.45, -0.45, -0.38, 0, 52, WOOD_TOP, WOOD_L, WOOD_R)
			for i in 4:
				var x := -18.0 + i * 12.0
				draw_line(Vector2(x, -46 + x * 0.5), Vector2(x, -22 + x * 0.5), Color("9aa0a8"), 2.0)
				draw_rect(Rect2(x - 3, -24 + x * 0.5, 6, 4), Color("5a3d22"))
		"ingot_pile":
			_shadow(14, 6)
			for i in 5:
				var o := Vector2(-8 + (i % 3) * 7, -2 - (i / 3) * 5)
				draw_colored_polygon(PackedVector2Array([o + Vector2(-5, 0), o + Vector2(3, -3), o + Vector2(8, 0), o + Vector2(0, 3)]), [Color("c87a40"), Color("9a9ea8"), Color("e0c050")][i % 3])
		"grindstone":
			_mbox(-0.2, 0.2, -0.1, 0.1, 0, 14, WOOD_TOP, WOOD_L, WOOD_R)
			draw_colored_polygon(_ellipse(Vector2(0, -22), 9, 12), Color("8a867c"))
			draw_circle(Vector2(0, -22), 2.0, Color("4a3420"))
		# --- Shops ---
		"counter":
			_shadow(26, 11)
			_mbox(-0.48, 0.48, -0.22, 0.22, 0, 30, Color("a07a4a"), Color("7a5634"), Color("5c3f24"))
			draw_circle(Vector2(-6, -34), 3.0, Color("e0bb4f"))  # coins / scales
			draw_line(Vector2(6, -32), Vector2(6, -42), Color("8a8a8a"), 1.5)
		"strongbox":
			_shadow(14, 7)
			_mbox(-0.25, 0.25, -0.2, 0.2, 0, 18, Color("4a4a50"), Color("38383d"), Color("2a2a2e"))
			draw_rect(Rect2(-2, -14, 4, 5), Color("e0bb4f"))
		"bookshelf", "shelf":
			_mbox(-0.45, 0.45, -0.45, -0.3, 0, 62, WOOD_TOP, WOOD_L, WOOD_R)
			for row in 3:
				for i in 6:
					var x := -22.0 + i * 7.0
					var y := -14.0 - row * 17.0 + x * 0.5
					var col: Color = [Color("8a2a20"), Color("2a4a7a"), Color("4a6a2a"), Color("c8a040"), Color("6a3a6a")][(i + row) % 5] if kind == "bookshelf" else [Color("c8b890"), Color("9a7a4a"), Color("b04a3a"), Color("6a8a4a")][(i + row) % 4]
					draw_rect(Rect2(x, y - 10, 5, 10), col)
		"crates":
			_shadow(16, 8)
			_box(0.4, 0.4, 16, Color("b08a55"), Color("8f6a3c"), Color("6e4f2b"))
			_box(0.3, 0.3, 13, Color("b89462"), Color("957046"), Color("745332"), 16)
		"sacks":
			for p in [Vector2(-7, -6), Vector2(6, -5), Vector2(0, -13)]:
				draw_colored_polygon(_ellipse(p, 8, 7), Color("c8b088"))
				draw_line(p + Vector2(-2, -6), p + Vector2(2, -7), Color("8a6a40"), 1.5)
		"barrel":
			_shadow(10, 5)
			draw_rect(Rect2(-9, -22, 18, 22), Color("7a5432"))
			draw_colored_polygon(_ellipse(Vector2(0, -22), 9, 4), Color("9a7048"))
			draw_colored_polygon(_ellipse(Vector2(0, 0), 9, 4), Color("5c3f24"))
			for y in [-17.0, -5.0]:
				draw_line(Vector2(-9, y), Vector2(9, y), Color("3a3a3a"), 1.5)
		"table":
			_shadow(18, 8)
			for c: Vector2 in [Vector2(-0.3, -0.25), Vector2(0.27, -0.25), Vector2(-0.3, 0.22), Vector2(0.27, 0.22)]:
				_mbox(c.x, c.x + 0.04, c.y, c.y + 0.04, 0, 22, WOOD_TOP, WOOD_L, WOOD_R)
			_mbox(-0.34, 0.34, -0.28, 0.28, 22, 26, Color("a07a4a"), Color("7a5634"), Color("5c3f24"))
			draw_circle(Vector2(-4, -30), 3.0, Color("d8d0b8"))  # a mug
		"workbench":
			_shadow(22, 9)
			_mbox(-0.45, 0.45, -0.25, 0.25, 0, 26, Color("a88050"), Color("7a5634"), Color("5c3f24"))
			draw_line(Vector2(-10, -32), Vector2(6, -28), Color("c9ccd6"), 2.0)  # saw
			draw_rect(Rect2(8, -34, 6, 3), Color("5a3d22"))
		"lumber":
			_shadow(22, 9)
			for i in 6:
				var y := -4.0 - (i / 3) * 8.0
				var x := -14.0 + (i % 3) * 10.0 + (i / 3) * 5.0
				draw_line(Vector2(x - 8, y - 4), Vector2(x + 10, y + 5), Color("8a6440"), 7.0)
				draw_circle(Vector2(x - 8, y - 4), 3.5, Color("c8a878"))
		"sawhorse":
			draw_line(Vector2(-14, 0), Vector2(-10, -18), WOOD_R, 2.5)
			draw_line(Vector2(14, 6), Vector2(10, -12), WOOD_R, 2.5)
			draw_line(Vector2(-12, -18), Vector2(12, -10), WOOD_L, 4.0)
		# --- Tailor ---
		"loom":
			_mbox(-0.4, 0.4, -0.2, 0.2, 0, 8, WOOD_TOP, WOOD_L, WOOD_R)
			for x in [-14.0, 14.0]:
				draw_line(Vector2(x, x * 0.5 * 0.0 - 4), Vector2(x, -44), WOOD_L, 3.0)
			draw_line(Vector2(-14, -44), Vector2(14, -44), WOOD_L, 3.0)
			for i in 7:
				draw_line(Vector2(-12 + i * 4, -42), Vector2(-12 + i * 4, -10), Color("d8c8a0"), 1.0)
			draw_rect(Rect2(-12, -26, 24, 10), Color("6a3a8a"))
		"cloth_bolts":
			for i in 3:
				var p := Vector2(-10 + i * 10, -6 - (i % 2) * 6)
				draw_line(p + Vector2(-8, -4), p + Vector2(8, 4), [Color("b84a3a"), Color("3a6ab8"), Color("c9a03a")][i], 8.0)
		"spinning_wheel":
			draw_line(Vector2(-10, 0), Vector2(-4, -16), WOOD_R, 2.5)
			draw_line(Vector2(8, 4), Vector2(2, -14), WOOD_R, 2.5)
			draw_arc(Vector2(0, -24), 11.0, 0, TAU, 20, WOOD_L, 2.0)
			draw_circle(Vector2(0, -24), 2.0, WOOD_R)
		# --- Healer ---
		"bed":
			_shadow(22, 10)
			_mbox(-0.45, 0.45, -0.25, 0.25, 0, 14, WOOD_TOP, WOOD_L, WOOD_R)
			_mbox(-0.42, 0.42, -0.22, 0.22, 14, 18, Color("8a3a2e"), Color("6e2e24"), Color("56241c"))  # blanket
			_mbox(-0.42, -0.2, -0.2, 0.2, 18, 22, Color("e8e2d2"), Color("cfc8b6"), Color("b0aa98"))  # pillow
		"herbs":
			_mbox(-0.3, 0.3, -0.2, 0.2, 0, 22, WOOD_TOP, WOOD_L, WOOD_R)
			for i in 4:
				draw_circle(Vector2(-10 + i * 7, -28 + i), 4.0, Color("4a8a3a").lightened(i * 0.08))
		"cauldron":
			_shadow(14, 7)
			draw_colored_polygon(_ellipse(Vector2(0, -10), 13, 10), Color("2a2a2e"))
			var bubble := 0.6 + 0.4 * sin(_t * 4.0 + _seed * 3.0)
			draw_colored_polygon(_ellipse(Vector2(0, -18), 11, 4.5), Color(0.3, 0.8 * bubble, 0.3) if _seed < 0.5 else Color(0.5, 0.3, 0.9 * bubble))
		# --- Guilds ---
		"weapon_rack", "bow_rack":
			_mbox(-0.45, 0.45, -0.45, -0.38, 0, 48, WOOD_TOP, WOOD_L, WOOD_R)
			for i in 4:
				var x := -18.0 + i * 12.0
				if kind == "bow_rack":
					draw_arc(Vector2(x, -30 + x * 0.5), 12.0, -PI * 0.4, PI * 0.4, 8, Color("7a5226"), 2.0)
				else:
					draw_line(Vector2(x, -10 + x * 0.5), Vector2(x, -46 + x * 0.5), Color("c4c8cc"), 2.0)
					draw_line(Vector2(x - 4, -16 + x * 0.5), Vector2(x + 4, -16 + x * 0.5), Color("8a7040"), 2.0)
		"dummy":
			_shadow(10, 5)
			draw_line(Vector2(0, 0), Vector2(0, -50), WOOD_R, 3.0)
			draw_colored_polygon(_ellipse(Vector2(0, -32), 9, 13), Color("c8b070"))
			draw_circle(Vector2(0, -50), 6.0, Color("c8b070"))
			draw_line(Vector2(-14, -38), Vector2(14, -38), WOOD_L, 3.0)
		"armor_stand":
			draw_line(Vector2(0, 0), Vector2(0, -52), WOOD_R, 3.0)
			draw_colored_polygon(PackedVector2Array([Vector2(-11, -44), Vector2(11, -44), Vector2(8, -22), Vector2(-8, -22)]), Color("9a9ea8"))
			draw_circle(Vector2(0, -50), 6.0, Color("7a7e88"))
		"orb":
			_mbox(-0.15, 0.15, -0.15, 0.15, 0, 26, STONE_TOP, STONE_L, STONE_R)
			var g := 0.7 + 0.3 * sin(_t * 2.5)
			draw_circle(Vector2(0, -34), 7.0, Color(0.5, 0.75, 1.0, 0.95 * g))
			draw_circle(Vector2(0, -34), 15.0, Color(0.5, 0.75, 1.0, 0.15 * g))
		"target":
			draw_line(Vector2(-8, 4), Vector2(0, -20), WOOD_R, 2.5)
			draw_line(Vector2(8, 4), Vector2(0, -20), WOOD_R, 2.5)
			for i in 3:
				draw_colored_polygon(_ellipse(Vector2(0, -26), 14 - i * 4.5, 15 - i * 5.0), [Color("e8e0c8"), Color("b8402e"), Color("e0bb4f")][i])
		# --- Homes ---
		"hearth":
			_mbox(-0.4, 0.4, -0.45, -0.25, 0, 40, STONE_TOP, STONE_L, STONE_R)
			var f := 0.8 + 0.2 * sin(_t * 9.0 + _seed * 4.0)
			draw_colored_polygon(PackedVector2Array([Vector2(-6, -14), Vector2(6, -14), Vector2(0, -14 - 14 * f)]), Color("e8672a"))
		_:
			return false
	return true


## A small flickering flame at `p`, `s` times the size of a torch's.
func _flame(p: Vector2, s: float) -> void:
	var f := 1.0 + 0.2 * sin(_t * 12.0 + _seed * 7.0) + 0.1 * sin(_t * 27.0 + _seed)
	draw_colored_polygon(PackedVector2Array([p + Vector2(-5, 0) * s, p + Vector2(5, 0) * s, p + Vector2(0, -16 * f) * s]), Color("e8672a"))
	draw_colored_polygon(PackedVector2Array([p + Vector2(-3, 0) * s, p + Vector2(3, 0) * s, p + Vector2(0, -10 * f) * s]), Color("ffd35a"))


## A point on this prop's tile at map-local (u, v) in 0..1 (u along map +x, v along map +y),
## relative to the tile's centre (where the prop stands).
func _in_tile(u: float, v: float) -> Vector2:
	return Vector2((u - v) * 32.0, (u + v - 1.0) * 16.0)


## A bed covering the whole tile diamond (soil, then a slightly inset planting colour), so
## beds on neighbouring tiles meet without a gap.
func _tile_bed(soil: Color, inner: Color) -> void:
	draw_colored_polygon(PackedVector2Array([Vector2(-32, 0), Vector2(0, -16), Vector2(32, 0), Vector2(0, 16)]), soil)
	if inner != soil:
		draw_colored_polygon(PackedVector2Array([Vector2(-29, 0), Vector2(0, -14.5), Vector2(29, 0), Vector2(0, 14.5)]), inner)


## A repeatable 0..1 number for a pair of integers (world-positioned details).
static func _hash01(a: int, b: int) -> float:
	var h := (a * 374761393 + b * 668265263) & 0x7fffffff
	h = ((h ^ (h >> 13)) * 1274126177) & 0x7fffffff
	return float(h % 1000) / 1000.0


## The wood fence round the hero's land (Land.lay_fence; placeholder art drawn in code, owner 2026-12-20): a post on
## the cell with split rails running half a cell toward each fenced neighbour (meta "links": the directions), so the
## pieces join into one rail fence. The gate is an open plank gate between two taller posts, swung into the plot.
func _draw_plot_fence(is_gate: bool) -> void:
	var wood := Color("8a6440").lerp(Color("6e4c2e"), _seed * 0.6)
	var dark := wood.darkened(0.35)
	var links: Array = get_meta("links", [])
	var half := {Vector2i(1, 0): Vector2(16, 8), Vector2i(-1, 0): Vector2(-16, -8), Vector2i(0, 1): Vector2(-16, 8), Vector2i(0, -1): Vector2(16, -8)}
	draw_colored_polygon(_ellipse(Vector2(0, 2), 6, 3), Color(0, 0, 0, 0.22))
	if is_gate:
		# Two tall posts at the cell's ends along the fence line, a cross beam, and the gate leaf swung inward.
		var along: Vector2 = Vector2(16, 8)
		for d in links:
			along = half.get(d, along)
			break
		var a := along * 0.85
		for p: Vector2 in [a, -a]:
			draw_rect(Rect2(p.x - 2.5, p.y - 26, 5, 26), dark)
			draw_rect(Rect2(p.x - 1.5, p.y - 26, 3, 26), wood)
		draw_line(a + Vector2(0, -24), -a + Vector2(0, -24), wood.darkened(0.15), 3.0)
		var hinge := -a
		var tip := hinge + Vector2(16, -8) * 1.6  # the leaf opened into the plot (toward -y: the gate is in the front fence)
		for h: float in [-14.0, -6.0]:
			draw_line(hinge + Vector2(0, h), tip + Vector2(0, h), wood.lightened(0.08), 2.5)
		draw_line(hinge + Vector2(0, -15), tip + Vector2(0, -5), dark, 1.5)
		return
	# Rails: two split rails half a cell toward each link, the back ones first.
	for d in links:
		var e: Vector2 = half.get(d, Vector2.ZERO)
		for h: float in [-15.0, -8.0]:
			draw_line(Vector2(0, h), e + Vector2(0, h), dark, 3.5)
			draw_line(Vector2(0, h - 0.5), e + Vector2(0, h - 0.5), wood.lightened(0.1), 2.0)
	# The post.
	draw_rect(Rect2(-2.5, -20, 5, 21), dark)
	draw_rect(Rect2(-1.5, -20, 3, 20), wood)
	draw_rect(Rect2(-2.5, -21, 5, 2), wood.lightened(0.15))
