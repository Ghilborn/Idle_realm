class_name SleepFigure
extends Node2D
## The hero asleep: on a house bed (body, quilt, hair, drawn over the bed prop from its cell) or on the floor
## when there is no bed (body on its side with a rolled pack, hair). Sheet "sleep" by tools/blender/render_sleep.py,
## rendered with the props' camera, so every piece shares the bed's anchor.

const SHEET := "res://assets/rendered/layers/sleep"
const SORT_UP := 2.0  # just in front of the bed in the y-sort

static var _meta: Dictionary = {}

var on_bed := false


## The sheet entries to draw, bottom first.
static func pieces(female: bool, style: String, bed: bool) -> Array[String]:
	var sex := "f" if female else "m"
	var where := "bed" if bed else "ground"
	var out: Array[String] = [sex + "_" + where]
	if bed:
		out.append(sex + "_quilt")
	var hair := PeopleLook.hair_layer(female, style).trim_prefix("hero_%s_hair_" % sex)
	out.append("%s_hair_%s_%s" % [sex, hair, where])
	return out


static func meta() -> Dictionary:
	if _meta.is_empty():
		_meta = GameData.load_json(SHEET + ".json")
	return _meta


## `at` is the bed prop's (or the floor cell's) position in the world, `lift` its height.
func setup(female: bool, style: String, bed: bool, at: Vector2, lift: float, tints: Dictionary) -> void:
	on_bed = bed
	position = at + Vector2(0, SORT_UP)
	var tex := load(SHEET + ".png") as Texture2D
	for name in pieces(female, style, bed):
		var e: Array = (meta()["anims"] as Dictionary)[name][0][0]
		var s := Sprite2D.new()
		s.name = name
		s.texture = tex
		s.region_enabled = true
		s.region_rect = Rect2(float(e[1]), float(e[2]), float(e[3]), float(e[4]))
		s.centered = false
		s.scale = Vector2.ONE / HeroSprites.TEX_SCALE
		s.position = Vector2(float(e[5]), float(e[6])) / HeroSprites.TEX_SCALE - Vector2(0, SORT_UP + lift)
		HeroSprites.set_tints(s, tints)
		add_child(s)
