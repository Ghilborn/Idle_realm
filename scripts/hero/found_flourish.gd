class_name FoundFlourish
extends Node2D
## The "found something important" moment: a bright flash and spinning rays at the hero's
## chest, sparkles bursting outward, and the item rising from their hands to hover above
## their head in a glowing bubble with a short caption, then fading. Used when a quest item is
## found and whenever a rare item turns up (rare ore and fish, magic loot...).
##
##   FoundFlourish.spawn(world_node, hero.position, "silver_ore", Color("ffd34a"), "Rare find!")

const LIFE := 2.8
const FLASH := 0.45

static func spawn(parent: Node, at: Vector2, item_id: String, color: Color = Color("ffd34a"), caption: String = "") -> void:
	if not ItemPopup.enabled or FloatingText.muted or parent == null:
		return
	var f := FoundFlourish.new()
	f.position = at - Vector2(0.0, Walker.lift_at(parent, at))
	f.z_index = 80
	f._icon = ItemIcons.icon(item_id)
	f._color = color
	f._caption = caption if caption != "" else Inventory.item_name(item_id)
	f._seed = randf() * 100.0
	parent.add_child(f)


var _icon: Texture2D
var _color := Color("ffd34a")
var _caption := ""
var _t := 0.0
var _seed := 0.0


func _process(delta: float) -> void:
	_t += delta
	if _t >= LIFE:
		queue_free()
		return
	queue_redraw()


func _draw() -> void:
	var fade := 1.0 if _t < LIFE - 0.6 else clampf((LIFE - _t) / 0.6, 0.0, 1.0)
	var chest := Vector2(0, -46)
	# 1. The flash: a ring that races outward, and rays that spin and shrink away.
	if _t < 1.2 and not _voxel_flash():
		var u := clampf(_t / FLASH, 0.0, 1.0)
		var ring_r := 8.0 + 62.0 * (1.0 - pow(1.0 - u, 3.0))
		draw_arc(chest, ring_r, 0.0, TAU, 40, Color(1, 1, 0.9, (1.0 - u) * 0.9), 5.0 * (1.0 - u) + 1.0)
		var ray_a := clampf(1.0 - (_t - 0.1) / 1.1, 0.0, 1.0)
		for i in 12:
			var a := TAU * i / 12.0 + _t * 1.6 + _seed
			var long := 58.0 + 26.0 * sin(_t * 9.0 + i * 1.7)
			var d1 := Vector2(cos(a - 0.07), sin(a - 0.07))
			var d2 := Vector2(cos(a + 0.07), sin(a + 0.07))
			var tip := Vector2(cos(a), sin(a)) * long
			draw_colored_polygon(PackedVector2Array([chest + d1 * 10.0, chest + tip, chest + d2 * 10.0]), Color(_color.r, _color.g, _color.b, 0.5 * ray_a))
	# 2. The item: rises from the hands (overshooting a little) and hovers over the head.
	var rise := clampf((_t - 0.15) / 0.75, 0.0, 1.0)
	var eased := 1.0 - pow(1.0 - rise, 3.0)
	var over := 1.0 + 0.18 * sin(rise * PI)  # a little bounce at the top
	var hover := sin(_t * 3.2) * 3.0 if _t > 0.9 else 0.0
	var at := Vector2(0, lerpf(-34.0, -128.0, eased) + hover)
	var s := lerpf(0.5, 1.0, eased) * over
	# The glow behind it, pulsing.
	var pulse := 0.85 + 0.15 * sin(_t * 7.0)
	for k in 5:
		var rr := (42.0 - k * 7.0) * s * pulse
		draw_circle(at, rr, Color(_color.r, _color.g, _color.b, (0.10 + 0.05 * k) * fade))
	# The bubble, like the item popups.
	var half := 21.0 * s
	draw_circle(at, half + 2.6 * s, Color(_color.r * 0.8, _color.g * 0.8, _color.b * 0.6, fade))
	draw_circle(at, half + 0.8 * s, Color(1, 1, 1, 0.98 * fade))
	if _icon != null:
		draw_texture_rect(_icon, Rect2(at - Vector2(half - 3.0 * s, half - 3.0 * s), Vector2((half - 3.0 * s) * 2.0, (half - 3.0 * s) * 2.0)), false, Color(1, 1, 1, fade))
	# 3. Sparkles bursting out and twinkling.
	for i in 14:
		var a := _seed + i * 2.399  # the golden angle: an even scatter
		var born := 0.12 + (i % 5) * 0.09
		var age := _t - born
		if age < 0.0 or age > 1.4:
			continue
		var dist := (26.0 + (i % 4) * 14.0) * (1.0 - pow(1.0 - clampf(age / 0.8, 0.0, 1.0), 2.0)) + 14.0
		var p := at + Vector2(cos(a), sin(a) * 0.8) * dist * 1.5
		var tw := 0.5 + 0.5 * sin(age * 18.0 + i)
		_star(p, (3.0 + (i % 3) * 1.6) * (1.0 - age / 1.4) * (0.7 + 0.5 * tw), Color(1.0, 0.97, 0.75, (1.0 - age / 1.4) * fade))
	# 4. The caption, sliding up under the bubble.
	if _t > 0.5 and _caption != "":
		var font := ThemeDB.fallback_font
		var w := font.get_string_size(_caption, HORIZONTAL_ALIGNMENT_LEFT, -1, 17).x
		var a2 := clampf((_t - 0.5) / 0.3, 0.0, 1.0) * fade
		var tp := Vector2(-w / 2.0, at.y + 44.0 * s + (1.0 - clampf((_t - 0.5) / 0.3, 0.0, 1.0)) * 8.0)
		draw_string_outline(font, tp, _caption, HORIZONTAL_ALIGNMENT_LEFT, -1, 17, 5, Color(0, 0, 0, 0.85 * a2))
		draw_string(font, tp, _caption, HORIZONTAL_ALIGNMENT_LEFT, -1, 17, Color(_color.lightened(0.5).r, _color.lightened(0.5).g, _color.lightened(0.5).b, a2))


## A four-pointed sparkle.
func _star(p: Vector2, r: float, col: Color) -> void:
	if r <= 0.3:
		return
	var pts := PackedVector2Array([p + Vector2(0, -r * 2.0), p + Vector2(r * 0.4, -r * 0.4), p + Vector2(r * 2.0, 0), p + Vector2(r * 0.4, r * 0.4),
		p + Vector2(0, r * 2.0), p + Vector2(-r * 0.4, r * 0.4), p + Vector2(-r * 2.0, 0), p + Vector2(-r * 0.4, -r * 0.4)])
	draw_colored_polygon(pts, col)


## The voxel flash (tools/blender/voxel_fx2.py "found": 8 frames, feet at (128, 196) at 2x).
func _voxel_flash() -> bool:
	var tex := SpellFx._sheet("found")
	if tex == null:
		return false
	var frame := mini(7, int(_t / 1.2 * 8.0))
	var sfs := roundi(256 * SpellFx.fx_scale("found"))
	draw_texture_rect_region(tex, Rect2(Vector2(-64, -98), Vector2(128, 128)), Rect2(frame * sfs, 0, sfs, sfs))
	return true
