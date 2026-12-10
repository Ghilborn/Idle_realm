class_name WideScroll
extends RefCounted
## The thumb-sized scroll bar of the Hud (48 px wide, a long grabber) for any ScrollContainer: the default bar is a
## few pixels wide, too thin for a finger. Used by the menus; the Hud's own tabs style theirs the same way.

const WIDTH := 48.0


static func widen(scroll: ScrollContainer) -> void:
	var bar := scroll.get_v_scroll_bar()
	var track := StyleBoxFlat.new()
	track.bg_color = Color(1, 1, 1, 0.07)
	track.set_corner_radius_all(8)
	track.set_content_margin_all(WIDTH / 2.0)
	var grab := StyleBoxFlat.new()
	grab.bg_color = Color("d9b44a", 0.75)
	grab.set_corner_radius_all(8)
	grab.set_content_margin_all(WIDTH / 2.0)
	grab.content_margin_top = 56  # a long grabber that is easy to catch
	grab.content_margin_bottom = 56
	var hot := grab.duplicate() as StyleBoxFlat
	hot.bg_color = Color("f0d68a", 0.95)
	bar.add_theme_stylebox_override("scroll", track)
	bar.add_theme_stylebox_override("scroll_focus", track)
	bar.add_theme_stylebox_override("grabber", grab)
	bar.add_theme_stylebox_override("grabber_highlight", hot)
	bar.add_theme_stylebox_override("grabber_pressed", hot)
	bar.custom_minimum_size.x = WIDTH
