class_name PlaceFires
extends RefCounted
## The fires of a place that builds itself (Cave3D, Crypt3D, PoiLayer), under the same rules as those of the towns: the light beats with
## FireLight, its flame with it, what stands round it throws a shadow, and what is lit at dusk is out by day.

const NEAR := 20.0  # units from the hero; farther off nothing stirs
const OWN := 1.7  # a flame this near to a lamp burns as that lamp does
const WIDER := 1.5  # the dark at the foot of a thing, against the thing itself
const STEM := 0.45  # a torch is not in the shadow of the pillar it hangs on
## What throws a shadow from the lamps, by a word of its name; `LampKeeper.AIRY` goes before it.
const SOLID: Array[String] = ["tomb", "statue", "sarcophagus", "pier", "pillar", "cart", "mausoleum", "throne", "altar", "rock_pile", "urns", "boulder", "chest", "barrow", "log_stack", "barrel", "crate", "ore_heap", "dirt_pile", "sack"]

var _places := {}  # key -> {lamps, flames}

static var _boxes := {}  # piece -> AABB


## `lamps`: [{at (cells of the world), color, reach, flame, night: only from dusk to dawn}]. `root` holds the flames (meta "night": the same).
## `instances`: piece -> its places in `root`. Returns the numbers of the lamps in the grid.
func add(key: Variant, view: World3DView, root: Node3D, lamps: Array, instances: Dictionary, corner: Vector2i, meshes: Callable) -> Array[int]:
	var ids: Array[int] = []
	var own: Array[Dictionary] = []
	var o := Vector2(Iso3D.origin)
	for l: Dictionary in lamps:
		var c := _colour(l.color)
		var id := view.grid.add((l.at as Vector2) - o, c, float(l.reach), float(l.flame))
		view.grid.stand(id, STEM)
		ids.append(id)
		own.append({"id": id, "at": l.at, "colour": c, "dice": LampKeeper.dice_of(l.get("cell", Vector2i((l.at as Vector2).floor()))), "fire": c.r > c.g and c.b < c.r * 0.4, "night": bool(l.get("night", false))})
	var flames: Array[Dictionary] = []
	for n: Node in root.get_children():
		if n is GeometryInstance3D and String(n.get_meta("kind", "")) in ["flame", "fire", "candle", "embers", "sparks"]:
			var at := Vector2(corner) + Vector2((n as Node3D).position.x, (n as Node3D).position.z)
			var power: Variant = (n as GeometryInstance3D).get_instance_shader_parameter("power")
			var dice := LampKeeper.dice_of(Vector2i(at.floor()))
			var best := OWN
			for l in own:
				if l.fire and (l.at as Vector2).distance_to(at) < best:
					best = (l.at as Vector2).distance_to(at)
					dice = l.dice
			flames.append({"node": n, "at": at, "power": 1.0 if power == null else float(power), "dice": dice, "night": n.has_meta("night"), "open": n.get_meta("kind") != "candle" and (n as Node3D).scale.x > 0.0 and not n.has_meta("glass")})
	_places[key] = {"lamps": own, "flames": flames}
	var rects: Array[Rect2] = []
	var highs := PackedFloat32Array()
	var spots: Array[Transform3D] = []
	for id: String in instances:
		if not solid(id):
			continue
		if not _boxes.has(id):
			var m: Mesh = meshes.call(id)
			_boxes[id] = AABB() if m == null else m.get_aabb()
		if (_boxes[id] as AABB).size == Vector3.ZERO:
			continue
		for xf: Transform3D in instances[id]:
			var box: AABB = xf * (_boxes[id] as AABB)
			var half := (Vector2(box.size.x, box.size.z) * 0.42).clampf(0.12, 2.5)
			rects.append(Rect2(Vector2(corner) - o + Vector2(box.get_center().x, box.get_center().z) - half, half * 2.0))
			highs.append(box.size.y)
			spots.append(Transform3D(Basis.from_scale(Vector3(box.size.x * WIDER, 1.0, box.size.z * WIDER)), Vector3(box.get_center().x, box.position.y + 0.025, box.get_center().z)))
	view.grid.set_walls(_name(key), rects, highs)
	if not spots.is_empty():
		root.add_child(PieceLayer.shade(spots))
	return ids


func drop(key: Variant, view: World3DView) -> void:
	if not _places.has(key) or view == null or view.grid == null:
		return
	for l: Dictionary in _places[key].lamps:
		view.grid.remove(l.id)
	view.grid.clear_walls(_name(key))
	_places.erase(key)


func step(view: World3DView, hero: Hero) -> void:
	if _places.is_empty() or hero == null:
		return
	var t := Time.get_ticks_msec() / 1000.0
	var lamps := float(view.clock.now.get("lamps", 1.0))
	var dusk := LampKeeper.at_night(lamps)
	var middle := Vector2(hero.cell)
	for p: Dictionary in _places.values():
		for l: Dictionary in p.lamps:
			if (l.at as Vector2).distance_to(middle) > NEAR:
				continue
			var lit := dusk if l.night else 1.0
			if l.fire:
				view.grid.burn(l.id, FireLight.size(t, l.dice), FireLight.shake(t, l.dice))
				lit *= FireLight.at(t, l.dice)
			elif not l.night:
				continue
			view.grid.tint(l.id, l.colour * lit)
		for f: Dictionary in p.flames:
			if (f.at as Vector2).distance_to(middle) < NEAR and is_instance_valid(f.node):
				Fx3D.shine(f.node, float(f.power) * FireLight.at(t, f.dice, f.open) * (dusk if f.night else 1.0))


static func solid(id: String) -> bool:
	return SOLID.any(func(word: String) -> bool: return id.contains(word)) and not LampKeeper.AIRY.any(func(word: String) -> bool: return id.contains(word))


static func _name(key: Variant) -> String:
	return "place %s" % [key]


static func _colour(c: Variant) -> Color:
	return c if c is Color else Color((c as Vector3).x, (c as Vector3).y, (c as Vector3).z)
