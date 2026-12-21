class_name HeadSprite
extends Sprite2D
## The Meshy hero's head (phase 1 head sprite, docs/plans/handoff_head.md): a child of the body's AnimatedSprite2D that
## shows the head frame (direction and pitch) of the body's current frame on its Head joint. Its frames are the
## "head3_<dir>" animations of the body's SpriteFrames (HeroSprites.head3_split), drawn at 3x pixel density (a third
## of the size), linear filtered, with the body's tint material. `behind` frames (an arm in front of the face) draw it
## under the body.

const NODE := "HeadSprite"

var _body: AnimatedSprite2D


## Adds, updates or removes the head of `body` for its current SpriteFrames (called by HeroSprites.fit).
static func follow(body: AnimatedSprite2D) -> void:
	var f := body.sprite_frames
	var has := f != null and f.has_meta("head3")
	var h := body.get_node_or_null(NODE) as HeadSprite
	if not has:
		if h != null:
			h.queue_free()
			body.remove_child(h)
		return
	if h == null:
		h = HeadSprite.new()
		h.name = NODE
		h._body = body
		body.add_child(h)
		body.frame_changed.connect(h.refresh)
		body.animation_changed.connect(h.refresh)
		body.sprite_frames_changed.connect(h.refresh)
	h.refresh()


func _init() -> void:
	use_parent_material = true
	texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS


## Where the head of `frames`' animation `anim`, frame `i` goes: [dx, dy, row, pitch, behind] or [].
static func place(frames: SpriteFrames, anim: StringName, i: int) -> Array:
	if frames == null or not frames.has_meta("head3"):
		return []
	var track: Dictionary = (frames.get_meta("head3") as Dictionary).get("track", {})
	var t: Array = track.get(String(anim), [])
	if t.is_empty():
		return []
	return t[clampi(i, 0, t.size() - 1)]


func refresh() -> void:
	var f := _body.sprite_frames
	var p := place(f, _body.animation, _body.frame)
	if p.is_empty():
		visible = false
		return
	var hm: Dictionary = f.get_meta("head3")
	var anim := "%s_%s" % [HeroSprites.HEAD_ANIM, HeroSprites.DIR_NAMES[int(p[2])]]
	if not f.has_animation(anim) or int(p[3]) >= f.get_frame_count(anim):
		visible = false
		return
	visible = true
	texture = f.get_frame_texture(anim, int(p[3]))
	var hs := float(hm["scale"])
	var bs := HeroSprites.frames_scale(f)
	# The body sprite draws its texture px at 1/(TEX_SCALE * bs); the head's at 1/(TEX_SCALE * hs): relative bs / hs.
	scale = Vector2.ONE * (bs / hs)
	offset = (HeroSprites.VIRTUAL / 2.0 - HeroSprites.VIRTUAL_ANCHOR) * hs
	# the joint in the body texture's px (from the body's anchor, which fit() puts on the sprite's origin)
	position = Vector2(float(p[0]), float(p[1]))
	show_behind_parent = int(p[4]) == 1
