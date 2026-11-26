extends RefCounted
## Open cities: the hero stays visible. A building that really covers the hero on screen is cut low
## (BuildingKit.hides_hero / update_cover, pure logic), and the default camera is 1.4x further out.
## Each check returns a list of failure messages (tests/run_tests.gd runs it).


static func _b(rect: Rect2i, storeys: int, parts: Array = []) -> Dictionary:
	var b := {"id": "t", "rect": rect, "type": "house", "stories": storeys, "box_stories": storeys, "placeholder": true, "vseed": 1, "sid": 1, "district": "common"}
	if not parts.is_empty():
		b["parts"] = parts
	return b


static func check() -> Array[String]:
	var f: Array[String] = []
	# A cut-low building shows nothing tall inside: tall furniture sprites are left out of the occluded view
	# (its stair boxes and placeholder boxes are capped at the wall stubs' height, see InteriorView).
	var sheet := BuildingKit.sheet("furniture")
	var tall_n := 0
	var low_n := 0
	for id: String in sheet:
		var m: Dictionary = sheet[id]
		if InteriorView.tall_piece(m, 1.0):
			tall_n += 1
		else:
			low_n += 1
	if tall_n == 0 or low_n == 0:
		f.append("the furniture sheet has tall (%d) and low (%d) pieces: the occluded view keeps only the low ones" % [tall_n, low_n])
	var occ: Dictionary = BuildingKit.cfg()["occlusion"]
	var street_saved: Variant = occ.get("street_cells")
	occ["street_cells"] = []  # (the street cells just in front of the hero are checked at the end)
	var one := _b(Rect2i(10, 10, 4, 4), 1)
	var two := _b(Rect2i(10, 10, 4, 4), 3)  # (the kit's looks may add a loft: judge by the drawn height)
	# Hero straight behind (-x,-y of) the building, close: both cut it.
	for hero in [Vector2i(9, 9), Vector2i(8, 8), Vector2i(8, 10), Vector2i(10, 8)]:
		if not BuildingKit.hides_hero(one, hero):
			f.append("low building should cut for a hero at %s" % hero)
		if not BuildingKit.hides_hero(two, hero):
			f.append("tall building should cut for a hero at %s" % hero)
	# The reach follows the drawn height: a hero d cells behind the corner is covered while 34 + 32 (d - 0.5) <= H.
	var h1 := BuildingKit.cover_height(one)
	var h2 := BuildingKit.cover_height(two)
	if h2 <= h1:
		f.append("a taller building should draw taller")
	var cap := int(BuildingKit.cfg()["occlusion"].get("max_cells", 8))
	for pair: Array in [[one, h1], [two, h2]]:
		var d := mini(int(floor((float(pair[1]) - 34.0) / 32.0 + 0.5)), cap)
		if not BuildingKit.hides_hero(pair[0], Vector2i(10 - d, 10 - d)):
			f.append("a building %.0f px tall should cover a hero %d cells behind it" % [pair[1], d])
		if d < cap and BuildingKit.hides_hero(pair[0], Vector2i(10 - d - 1, 10 - d - 1)):
			f.append("a building %.0f px tall should not cover a hero %d cells behind it" % [pair[1], d + 1])
	if BuildingKit.hides_hero(two, Vector2i(-6, -6)):
		f.append("a hero far behind is not covered")
	# In front of it, beside it, or inside it: no cut.
	for hero in [Vector2i(15, 15), Vector2i(16, 12), Vector2i(12, 15), Vector2i(5, 12), Vector2i(12, 5), Vector2i(20, 3), Vector2i(11, 11)]:
		if BuildingKit.hides_hero(two, hero):
			f.append("tall building should not cut for a hero at %s (in front, beside or inside)" % hero)
	# L shape: the parts count, not the bounding box.
	var l := _b(Rect2i(0, 0, 6, 6), 1, [Rect2i(0, 0, 6, 2), Rect2i(0, 2, 2, 4)])
	if not BuildingKit.hides_hero(l, Vector2i(-2, -2)):
		f.append("an L building should cut for a hero behind its corner")
	if not BuildingKit.hides_hero(l, Vector2i(-2, 3)):
		f.append("an L building should cut for a hero behind its long arm")
	if BuildingKit.hides_hero(l, Vector2i(3, 3)):
		f.append("the notch of an L is not covered (the hero is in front of the arms)")
	if BuildingKit.hides_hero(l, Vector2i(4, 4)):
		f.append("a hero in the L's notch is not covered")
	# Hysteresis: a building cut already stays cut a little further out than one that is not cut yet.
	var reach_in := -1
	var reach_out := -1
	for k in range(1, 10):
		var hero := Vector2i(10 - k, 10 - k)
		var fresh := not BuildingKit.update_cover([one], hero, {}).is_empty()
		var kept := not BuildingKit.update_cover([one], hero, {one["rect"]: true}).is_empty()
		if fresh and not kept:
			f.append("hysteresis: a kept building dropped where a fresh one cuts (%d)" % k)
		if fresh:
			reach_in = k
		if kept:
			reach_out = k
	if reach_in < 1:
		f.append("a building should cut at some distance")
	if reach_out <= reach_in and reach_in < cap:
		f.append("hysteresis should hold the cut a little longer (%d vs %d)" % [reach_out, reach_in])
	# The hero inside a building (not tested here: caller passes no list) and unrelated buildings stay uncut.
	var other := _b(Rect2i(40, 40, 3, 3), 2)
	if not BuildingKit.update_cover([other], Vector2i(9, 9), {}).is_empty():
		f.append("a faraway building must not be cut")

	# The street cells right in front of the hero count too: a little more reach than the body alone.
	occ["street_cells"] = street_saved
	var tall_d := mini(int(floor((h2 - 34.0) / 32.0 + 0.5)), cap) + 1
	if tall_d <= cap and not BuildingKit.hides_hero(two, Vector2i(10 - tall_d, 10 - tall_d)):
		f.append("a building covering the street cell in front of the hero should be cut")

	# Camera: the default view is 1/1.4 of the old one and the zoom-in limit is where it was.
	var hero_cfg := GameData.load_json("res://data/hero.json")
	var z := ArtScale.zoom(GameData.num(hero_cfg, "camera_zoom", 1.0))
	if absf(z * 1.4 - ArtScale.zoom(1.0)) > 0.003 * ArtScale.zoom(1.0):
		f.append("default camera zoom should be 1/1.4 of the old default (%f)" % z)
	if ArtScale.zoom(2.6) / z < 1.8:
		f.append("zooming in must still reach the old maximum")

	# Settings: an old stored zoom is dropped once, then kept.
	var cfg := ConfigFile.new()
	cfg.set_value("game", "zoom_level", 2.0)
	if not Settings.migrate_zoom_in(cfg) or cfg.has_section_key("game", "zoom_level"):
		f.append("an old stored zoom_level should be reset once")
	cfg.set_value("game", "zoom_level", 1.7)
	if Settings.migrate_zoom_in(cfg) or not cfg.has_section_key("game", "zoom_level"):
		f.append("a zoom_level saved after the reset must be respected")
	return f
