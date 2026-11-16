class_name ItemIcons
extends RefCounted
## Item pictures for the Bag tab and paperdoll (rendered in Blender by
## tools/blender/render_items.py into assets/rendered/items/). Gear uses its base's picture
## (an Iron Longsword and a Mithril Longsword share one, like the classic games'
## same-art-different-name items); deeds share the scroll; gold its coin pile.

const DIR := "res://assets/rendered/items/"

static var _cache: Dictionary = {}


static func icon(id: String) -> Texture2D:
	var key := _key(id)
	if _cache.has(key):
		return _cache[key]
	var path := DIR + key + ".png"
	var tex: Texture2D = load(path) as Texture2D if ResourceLoader.exists(path) else null
	if tex == null and Gear.is_gear(id):
		# A named weapon (a Glacial Staff...) without its own picture shows its kind's (a staff).
		var layer := Gear.layer(id)
		if layer != "" and ResourceLoader.exists(DIR + layer + ".png"):
			tex = load(DIR + layer + ".png") as Texture2D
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
