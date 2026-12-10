extends RefCounted
## The HUD's Milestones tab (scripts/ui/milestones_page.gd): builds with an empty and a populated catch log.
## Returns a list of failure messages.


static func check() -> Array[String]:
	var bad: Array[String] = []
	# Empty log: 30 cards, all unknown, trophies locked 0/24 and 0/6.
	var box := VBoxContainer.new()
	var empty := {"kinds": Fishing.milestones({}), "trophies": [], "normal_caught": 0, "normal_total": 24, "super_caught": 0, "super_total": 6}
	MilestonesPage.build(box, empty, "", func(_id: String) -> void: pass)
	var cards := _cards(box)
	if cards.size() != 30:
		bad.append("empty log: %d fish cards, want 30" % cards.size())
	for c: Button in cards:
		if (c.find_child("Name", true, false) as Label).text != "?":
			bad.append("empty log: %s shows a name" % c.name)
			break
	var t := (box.find_child("Trophy_master_angler", true, false) as Control)
	if t == null or not _text(t).contains("0/24") or not _text(t).contains("locked"):
		bad.append("empty log: Master Angler should read locked 0/24")
	box.free()
	# Populated: all normal fish plus one super rare caught.
	var log := {}
	var supers := 0
	for f: Dictionary in Fishing.all_fish():
		if f["rarity"] == "super_rare":
			if supers == 0:
				log[f["id"]] = 2
			supers += 1
		else:
			log[f["id"]] = 3
	var ms := {"kinds": Fishing.milestones(log), "trophies": ["master_angler"], "normal_caught": 24, "normal_total": 24, "super_caught": 1, "super_total": 6}
	box = VBoxContainer.new()
	MilestonesPage.build(box, ms, "sardine", func(_id: String) -> void: pass)
	t = box.find_child("Trophy_master_angler", true, false) as Control
	if t == null or not _text(t).contains("24/24") or not _text(t).contains("earned"):
		bad.append("populated: Master Angler should be earned 24/24")
	t = box.find_child("Trophy_legendary_angler", true, false) as Control
	if t == null or not _text(t).contains("1/6") or not _text(t).contains("locked"):
		bad.append("populated: Legendary Angler should be locked 1/6")
	var named := 0
	for c: Button in _cards(box):
		if (c.find_child("Name", true, false) as Label).text != "?":
			named += 1
	if named != 25:
		bad.append("populated: %d named cards, want 25" % named)
	if box.find_child("Detail", true, false) == null:
		bad.append("populated: the picked fish shows no detail")
	box.free()
	return bad


static func _cards(box: Node) -> Array[Button]:
	var out: Array[Button] = []
	for n: Node in box.find_children("Fish_*", "Button", true, false):
		out.append(n as Button)
	return out


static func _text(n: Node) -> String:
	var s := ""
	for l: Node in n.find_children("*", "Label", true, false):
		s += (l as Label).text + " "
	return s
