class_name ItemIcons
extends RefCounted
## Item pictures for the Bag tab and paperdoll (rendered in Blender by
## tools/blender/render_items.py into assets/rendered/items/). Gear uses its base's picture
## (an Iron Longsword and a Mithril Longsword share one, like the classic games'
## same-art-different-name items); deeds share the scroll; gold its coin pile.

const DIR := "res://assets/rendered/items/"

## Fallback to existing rendered item icons while new weapon/offhand icons are being rendered.
const FALLBACK_ICONS := {
	"sword": "longsword",
	"battle_axe": "hatchet",
	"spear": "longsword",
	"bardiche": "greatsword",
	"quarterstaff": "staff",
	"mage_staff": "greatstaff",
	"bow": "longbow",
	"spell_focus": "staff",
	"shield": "kite_shield",
}

static var _cache: Dictionary = {}


static func icon(id: String) -> Texture2D:
	var metal := _metal_tint(id)
	if not metal.is_empty():
		return tinted(_base_icon(String(metal["base"]), id), metal["color"], metal["color2"], float(metal["strength"]))
	return _base_icon(_key(id), id)


## Ores, ingots and metal gear take their metal's colour (gear.json materials: color, color2)
## over a shared picture: {base, color, color2, strength}, or {} for anything else.
static func _metal_tint(id: String) -> Dictionary:
	var mat := ""
	var base := ""
	var strength := 0.85
	if Gear.is_gear(id):
		var g := Gear.parse(id)
		if g.is_empty():
			return {}
		mat = String(g.get("material", ""))
		base = _key(id)
		strength = 0.6
	elif Crafting.ingot_of(id) != "":
		mat = id
		base = "iron_ore"
	elif String(Inventory.item_def(id).get("metal", "")) != "":
		mat = String(Inventory.item_def(id)["metal"])
		base = "iron_ingot"
	var md := Gear.material_def(mat)
	if mat == "" or not md.has("color") or String(md.get("family", "")) != "metal":
		return {}
	if Gear.is_gear(id) and mat == "iron_ore":
		return {}  # (plain iron gear: the picture as it is)
	return {"base": base, "color": Color(String(md["color"])), "color2": Color(String(md["color2"])) if md.has("color2") else Color(0, 0, 0, 0), "strength": strength}


static func _base_icon(key: String, id: String) -> Texture2D:
	if _cache.has(key):
		return _cache[key]
	var path := DIR + key + ".png"
	var tex: Texture2D = load(path) as Texture2D if ResourceLoader.exists(path) else null
	if tex == null and Gear.is_gear(id):
		# A named weapon (a Glacial Staff...) without its own picture shows its kind's (a mage_staff).
		var layer := Gear.layer(id)
		if layer != "" and ResourceLoader.exists(DIR + layer + ".png"):
			tex = load(DIR + layer + ".png") as Texture2D
		elif layer != "" and FALLBACK_ICONS.has(layer):
			var fb_layer := DIR + String(FALLBACK_ICONS[layer]) + ".png"
			if ResourceLoader.exists(fb_layer):
				tex = load(fb_layer) as Texture2D
	if tex == null and FALLBACK_ICONS.has(key):
		var fb_path := DIR + String(FALLBACK_ICONS[key]) + ".png"
		if ResourceLoader.exists(fb_path):
			tex = load(fb_path) as Texture2D
	_cache[key] = tex
	return tex


static func _key(id: String) -> String:
	if id.begins_with("deed_"):
		return "deed"
	if Gear.is_quiver(id):
		return "quiver"  # every quiver shares one picture
	if Gear.is_gear(id) and not Gear.parse(id).is_empty() and String(Gear.parse(id)["def"].get("icon", "")) != "":
		return String(Gear.parse(id)["def"]["icon"])  # a base that borrows a picture (an amulet shows a necklace)
	if Gear.is_gear(id):
		return Gear.weapon_base(id) if not Gear.parse(id).is_empty() else id
	return id


## A picture recoloured to a metal (or wood): its shading kept, its colour swapped. With `color2`
## the shading runs from `color` in the shadows to `color2` in the highlights (lava: red to
## yellow; snow: off-white to white). Cached by base, colours.
static func tinted(base: Texture2D, color: Color, color2: Color = Color(0, 0, 0, 0), strength: float = 0.85) -> Texture2D:
	if base == null:
		return null
	var key := "%s|%s|%s|%.2f" % [base.resource_path, color.to_html(), color2.to_html(), strength]
	if _cache.has(key):
		return _cache[key]
	var img := base.get_image()
	if img.is_compressed():
		img.decompress()
	img.convert(Image.FORMAT_RGBA8)
	var two := color2.a > 0.0
	for y in img.get_height():
		for x in img.get_width():
			var p := img.get_pixel(x, y)
			if p.a <= 0.01:
				continue
			var lum := clampf(p.r * 0.3 + p.g * 0.59 + p.b * 0.11, 0.0, 1.0)
			var shade := clampf(0.35 + lum * 1.6, 0.0, 1.6)
			var c := color.lerp(color2, clampf(pow(lum * 1.6, 1.4), 0.0, 1.0)) if two else color
			var t := Color(minf(1.0, c.r * shade), minf(1.0, c.g * shade), minf(1.0, c.b * shade), p.a)
			img.set_pixel(x, y, p.lerp(t, strength))
	var tex := ImageTexture.create_from_image(img)
	_cache[key] = tex
	return tex
