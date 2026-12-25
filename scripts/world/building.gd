class_name Building
extends Node2D
## Draws one building in code with pre-rendered wall and roof textures: walls, a roof in
## one of several styles, door, windows, timber framing, chimney, awning, corner tower, a
## hanging shop sign and the shop's name. Lives inside WorldMap so it Y-sorts with the
## hero, NPCs and trees.
##
## Town buildings have an inside (UO style): a floor people walk on, an open doorway, and
## the shopkeeper working there. So a building is two parts that Y-sort separately:
##   - the back part (sitting on the back-most cell): ground shadow and the inner faces of
##     the back walls, drawn *behind* anyone inside;
##   - the front part (on the front-most cell): front walls, roof and the rest, drawn in
##     front of them. While the hero is inside, the front part is cut away (low wall
##     stubs, no roof) so the room and everyone in it can be seen.
## The outer Building node is just a Y-sorted holder for the two parts.
##
## Settlement buildings (roadmap 14.3, info "placeholder") are plain boxes until the new
## modular kit (14.11): flat shaded walls, a simple gable roof along the longer side and a door,
## in neutral colours tinted a little by district; box_stories x STORY_HEIGHT tall, and lifted
## by the height level ("level") of the ground they stand on. The cut-away works as for any
## building with an inside. Roadmap 14.11: they are drawn with the modular art kit (BuildingKit,
## docs/plans/14_11_ingame.md) whenever every piece they need is there; the box is the fallback.
##
## Geometry works in map space: u along +x cells, v along +y cells, z = height in pixels.
## Roof styles (info "roof_style"): gable, hip, jetty (gable with an overhanging upper
## floor), flat (battlements) and spire. Extras: "chimney", "awning", "tower".

const HALF_W := 32.0  # half a tile's screen width
const HALF_H := 16.0  # half a tile's screen height
## A storey is about 1.3x a person's height (people are ~65 px tall).
const STORY_HEIGHT := 84.0
const DOOR_H := 62.0
const TEX := 32  # fallback material texture size
const STUB := 14.0  # wall height left standing when cut away

var info: Dictionary
var part := ""  # "" = holder, "back" or "front"
var _u0: float
var _u1: float
var _v0: float
var _v1: float
var _wall_h: float
var _shift := Vector2.ZERO  # this part's offset from the anchor cell, in pixels
var _lift := 0.0  # pixels the whole building is raised (its ground's height level)
var _reported := 0

static var _textures: Dictionary = {}  # material name -> Texture2D
var window_points: Array = []  # where the windows are (lit at night by Lighting)
static var _inside := Rect2i()  # the building the hero is standing in, if any
## How far in front (+x, +y) of the hero's building a settlement building still hides its inside:
## those are cut down too, so a packed street of tall boxes doesn't cover the room (14.3).
## (The reach depends on the building's drawn height: BuildingKit.occlude_reach.)
static var _hero_at := Vector2i(-999999, -999999)  # where the hero was last seen (buildings made later)
static var _with_interior: Array[Rect2i] = []
static var _footprints: Array[Rect2i] = []  # every building's cells (for sorting walkers and props)
const FRONT_BAND := 3  # cells beyond a front wall where someone is still drawn over the building
## Settlement interiors (roadmap 14.4): the world's Interiors, and the hero's ground-floor room in
## the building they are in (its cells), for the per-room cut-away.
static var _ins: Interiors
static var _hero_room := -1
static var _room_cells: Dictionary = {}
var _world_ref: WorldMap  # (holder) the world, for the interior view
var _view: InteriorView  # (holder) furniture, room walls and stairs while the hero is inside
var doors: Array[DoorNode] = []  # (holder) one per ground-floor door of the layout
## Roadmap 14.11: drawn with the modular kit (BuildingKit) instead of the placeholder box.
var _kit := false
var _closed := false  # (holder) a shop locked for the night: kit parts show its shop_closed front
var _door_open := false  # (holder) the street door's kit piece is the open one
static var _kit_ready: Dictionary = {}  # building rect -> every kit piece it needs is there
## Open cities: settlement buildings that stand in front of the hero and are drawn cut low (rect -> true;
## BuildingKit.update_cover). `_covering` is what is shown (it flips in the middle of the cross-fade),
## `_cover_want` what the last test decided. `_holders`: rect -> the building node, for the test.
static var _covering: Dictionary = {}
static var _cover_want: Dictionary = {}
static var _holders: Dictionary = {}
var _fade: Tween
static var _shaped: Dictionary = {}  # building rect -> parts, for L/T/U/court buildings in play (the rect is their bounding box)


## True when `c` is a cell of the building on bounding rect `r` (not one of a shaped building's notches).
static func covers(r: Rect2i, c: Vector2i) -> bool:
	if not r.has_point(c):
		return false
	var parts: Array = _shaped.get(r, [])
	return parts.is_empty() or BuildingShape.contains(parts, c)


## True when settlement building `b` can be drawn with the kit (every piece it needs in every view
## is in the index and its pages load). Cached per rect.
static func kit_ready(b: Dictionary) -> bool:
	if not (bool(b.get("placeholder", false)) or (bool(b.get("kit_house", false)) and BuildingKit.k4_on())) \
			or bool(b.get("plot", false)):
		return false  # (settlement buildings, and the player's house once kit v4 is on)
	var rect: Rect2i = b["rect"]
	if _kit_ready.has(rect):
		return _kit_ready[rect]
	var ok := true
	for view: Dictionary in [{"mode": "full"}, {"mode": "full", "door_open": true}, {"mode": "inside"}, {"mode": "occluded"}]:
		for p in BuildingKit.assemble(b, view):
			var m := BuildingKit.meta(p)
			if m.is_empty() or BuildingKit.page(m) == null:
				ok = false
				break
		if not ok:
			break
	_kit_ready[rect] = ok
	return ok


## True when `c` is outside every building but just in front of one's front walls (its +x or
## +y side): the building's single sort point would wrongly draw it over them, so things there
## draw on top instead (z 1).
static func in_front_band(c: Vector2i) -> bool:
	var near := false
	for r in _footprints:
		if r.has_point(c):
			return false
		var e := r.end
		if (c.x >= e.x and c.x < e.x + FRONT_BAND and c.y >= r.position.y - 1 and c.y < e.y + FRONT_BAND) 				or (c.y >= e.y and c.y < e.y + FRONT_BAND and c.x >= r.position.x - 1 and c.x < e.x + FRONT_BAND):
			near = true
	return near


## Bumped whenever hidden_indoors may answer differently (the hero went in or out, a building with an
## inside came or went), so walkers can cache it per cell.
static var indoors_version := 0


## True when `c` is inside a building with an inside that isn't cut away right now: its indoor
## props stay hidden (they would show on the walls), and so do townsfolk there (Npc).
static func hidden_indoors(c: Vector2i) -> bool:
	for r in _with_interior:
		if covers(r, c):
			if r == _inside:
				return false
			# A building cut away in front of the hero shows the people inside (owner 2026-12-08).
			var h: Variant = _holders.get(r)  # (may have been freed: not typed)
			return not (is_instance_valid(h) and (h as Building)._cut_away())
	return false


func setup(world: WorldMap, building: Dictionary) -> void:
	info = building
	var rect: Rect2i = building["rect"]
	if BuildingShape.is_shaped(building):
		_shaped[rect] = BuildingShape.parts_of(building)
	var anchor := rect.end - Vector2i.ONE  # front-most cell
	position = world.map_to_local(anchor)
	y_sort_enabled = true
	name = "%s_%d_%d" % [String(building["id"]), rect.position.x, rect.position.y]
	var front: Building
	if world.draws:  # (else a bare holder: its doors, and who is inside; no pieces and none of their art)
		var back := Building.new()
		back._init_part(building, "back", world.map_to_local(rect.position) - position)
		add_child(back)
		front = Building.new()
		front._init_part(building, "front", Vector2.ZERO)
		add_child(front)
		_kit = kit_ready(building)
	if world.draws and bool(building.get("placeholder", false)):
		_holders[rect] = self
		if _hero_at.x > -900000 and not _inside.has_area() and _hides_hero_now(building):
			_covering[rect] = true  # (streamed in covering the hero: cut from the start, no fade)
			_cover_want[rect] = true
			for ch in get_children():
				(ch as Building).queue_redraw()
	if building.has("interior"):
		_with_interior.append(rect)
		indoors_version += 1
		if covers(rect, _hero_at) and _inside != rect:
			_inside = rect  # (streamed in with the hero already inside: cut away from the start)
			var tree := Engine.get_main_loop() as SceneTree
			if tree != null:
				tree.call_group("building_parts", "queue_redraw")
	if world.draws and not _kit:
		_footprints.append(rect)  # (kit buildings sort per piece: no front band needed)
	if world.draws and (not bool(building.get("placeholder", false)) or String(building.get("sign", "")) != ""):
		Lighting.add_building(front)
	_world_ref = world
	if Interiors.handles(building):
		_ins = world.generator.interiors
		var e := _ins.activate(building)
		if not e.is_empty():
			world.refresh_cells(rect)  # (its chunk may have been drawn before the layout was known)
			add_to_group("building_holders")
			_closed = _ins.is_locked(building)  # streamed in at night: the shopfront starts shut
			for d: Dictionary in e["doors"]:
				var dn := DoorNode.new()
				dn.setup(world, self, d)
				dn.visible = world.draws  # (it still opens, shuts and locks)
				add_child(dn)
				doors.append(dn)
			if _inside == rect:
				_hero_moved.call_deferred()


func _exit_tree() -> void:
	if part == "" and info.has("interior"):
		_with_interior.erase(info["rect"])
		indoors_version += 1
	if part == "":
		if not is_instance_valid(_holders.get(info["rect"])) or _holders[info["rect"]] == self:  # (not a newer node of the same building)
			_holders.erase(info["rect"])
			_covering.erase(info["rect"])
			_cover_want.erase(info["rect"])
		_footprints.erase(info["rect"])  # (no-op for kit buildings)
		_shaped.erase(info["rect"])
		if _view != null:
			_view.queue_free()
			_view = null


func _init_part(building: Dictionary, which: String, offset: Vector2) -> void:
	info = building
	part = which
	position = offset
	_shift = offset
	material = WorldMap.see_through
	texture_repeat = CanvasItem.TEXTURE_REPEAT_ENABLED
	texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS  # 2x voxel art, drawn at half size
	var rect: Rect2i = building["rect"]
	# Footprint edges relative to the anchor (front-most) cell's centre, inset a little.
	var inset := 0.04
	_u0 = -(rect.size.x - 1) - 0.5 + inset
	_u1 = 0.5 - inset
	_v0 = -(rect.size.y - 1) - 0.5 + inset
	_v1 = 0.5 - inset
	_wall_h = STORY_HEIGHT * int(building.get("box_stories", building.get("stories", 1))) + 10.0
	_lift = Heights.level_px() * int(building.get("level", 0))
	_kit = kit_ready(building)
	add_to_group("building_parts")
	queue_redraw()


## Tells buildings where the hero is, so the one they're standing in is cut away.
static func note_hero_cell(tree: SceneTree, cell: Vector2i) -> void:
	_hero_at = cell
	var now := Rect2i()
	for r in _with_interior:
		if covers(r, cell):
			now = r
			break
	var room := -1
	if now.has_area() and _ins != null:
		room = _ins.room_at(cell)
	if now != _inside or room != _hero_room:
		if now != _inside:
			indoors_version += 1
		_inside = now
		_set_room(room)
		tree.call_group("building_parts", "queue_redraw")
		tree.call_group("building_holders", "_hero_moved")
	_update_cover(cell)


## True when the occlusion tunables have the "hero stays visible" cut on.
static func _cover_on() -> bool:
	return bool((BuildingKit.cfg().get("occlusion", {}) as Dictionary).get("cover", true))


static func _hides_hero_now(b: Dictionary) -> bool:
	return _cover_on() and BuildingKit.hides_hero(b, _hero_at)


## When the hero is outside, every building in front of them that really covers them on screen is cut
## low (the "occluded" view); one that stops covering them goes back to full. Runs when the hero changes
## cell: only the nearby buildings are tested, and a changed building cross-fades (out, switch, in).
static func _update_cover(cell: Vector2i) -> void:
	var want := {}
	if _cover_on() and not _inside.has_area():
		var list: Array = []
		for r: Rect2i in _holders.keys():
			if is_instance_valid(_holders[r]):
				list.append((_holders[r] as Building).info)
			else:
				_holders.erase(r)  # (freed without ever being in the tree)
		want = BuildingKit.update_cover(list, cell, _cover_want)
	for r: Rect2i in _cover_want:
		if not want.has(r) and is_instance_valid(_holders.get(r)):
			(_holders[r] as Building)._cover_to(false)
	for r: Rect2i in want:
		if not _cover_want.has(r) and is_instance_valid(_holders.get(r)):
			(_holders[r] as Building)._cover_to(true)
	_cover_want = want


## (holder) Cross-fade to the cut-low view (`on`) or back: the building fades out, switches its drawing
## and views at the dip, and fades in again (BuildingKit "occlusion" fade_s in all).
func _cover_to(on: bool) -> void:
	var rect: Rect2i = info["rect"]
	if _fade != null and _fade.is_valid():
		_fade.kill()
	if not is_inside_tree() or _covering.has(rect) == on:
		_apply_cover(on)
		modulate.a = 1.0
		return
	var half := float((BuildingKit.cfg().get("occlusion", {}) as Dictionary).get("fade_s", 0.2)) * 0.5
	_fade = create_tween()
	_fade.tween_property(self, "modulate:a", 0.0, half * (modulate.a if modulate.a > 0.0 else 1.0))
	_fade.tween_callback(_apply_cover.bind(on))
	_fade.tween_property(self, "modulate:a", 1.0, half)


func _apply_cover(on: bool) -> void:
	var rect: Rect2i = info["rect"]
	if on:
		_covering[rect] = true
	else:
		_covering.erase(rect)
	for ch in get_children():
		if ch is Building:
			(ch as Building).queue_redraw()
	indoors_version += 1  # (the people inside show while it is cut away: hidden_indoors)
	_hero_moved()


## The hero's room (its cells), for wall_cut.
static func _set_room(room: int) -> void:
	_hero_room = room
	_room_cells = {}
	if room < 0 or _ins == null:
		return
	var e := _ins.entry_for(_inside)
	if e.is_empty():
		return
	for rm: Dictionary in e["layout"]["floors"][0]["rooms"]:
		if int(rm["id"]) == room:
			for c: Vector2i in rm["cells"]:
				_room_cells[c] = true
	var fl: Dictionary = e.get("flight", {})
	if not fl.is_empty() and _room_cells.has(fl["foot"]):
		for c: Vector2i in fl["cells"]:
			_room_cells[c] = true


## Per-room cut-away (roadmap 14.4): true when the wall on the edge between cell `a` and `a + d`
## stands in front of the hero's room (on its viewer side, over its cells on screen), so it is cut
## down to a stub. `d` is a unit step (either side of the wall may be given).
static func wall_cut(a: Vector2i, d: Vector2i) -> bool:
	return BuildingKit.cut_for_room(_room_cells, a, d)


## (holder) The hero went in, out, or into another room: the interior view follows.
func _hero_moved() -> void:
	if part != "" or _ins == null or (_world_ref != null and not _world_ref.draws):
		return
	var rect: Rect2i = info["rect"]
	var e := _ins.entry_for(rect)
	# Inside it, or it stands cut away in front of the hero's building: its furniture shows (B4).
	var view_mode := "inside" if _inside == rect else ("occluded" if _cut_away() else "")
	if view_mode != "" and not e.is_empty():
		if _view == null:
			_view = InteriorView.new()
			add_child(_view)
			_view.setup(_world_ref, self, e, view_mode)
		elif _view.mode != view_mode or view_mode == "inside":
			_view.mode = view_mode
			_view.rebuild()
	elif _view != null:
		_view.queue_free()
		_view = null
	for dn in doors:
		dn.queue_redraw()


## (holder) The night locks changed (Interiors.set_night): a shop opens or closes its shopfront. Called once
## per change, never per frame.
func _night_changed() -> void:
	if part != "" or _ins == null or not _kit:
		return
	var c := _ins.is_locked(info)
	if c == _closed:
		return
	_closed = c
	for ch in get_children():
		if ch is Building and (ch as Building).part == "front":
			(ch as Building).queue_redraw()


## (holder) How tall a door's leaf is drawn now (0: not drawn). Interior doors show only while the
## hero is inside; a door in a cut-down wall is a stub too.
func door_leaf_height(dn: DoorNode) -> float:
	var rect: Rect2i = info["rect"]
	var cell: Vector2i = dn.door["cell"]
	var to: Vector2i = dn.door["to"]
	if not dn.is_street():
		return 0.0  # (room doors are not drawn: plain brown slabs on the floor, owner 2026-12-07)
	var out: Vector2i = cell - to
	if _kit and cell == (info["door"] as Vector2i):
		# The kit's wall piece has the leaf (open or closed, from the door's state).
		var o := dn.state.open > 0.3
		if o != _door_open:
			_door_open = o
			for c in get_children():
				if c is Building and (c as Building).part == "front":
					(c as Building).queue_redraw()
		return 0.0
	if out.x < 0 or out.y < 0:
		return DOOR_H if _inside == rect else 0.0  # a back wall: seen from inside only
	if _inside == rect:
		return STUB + 2.0 if wall_cut(cell, out) else DOOR_H
	if _cut_away():
		return STUB + 2.0
	return DOOR_H


func _cut_away() -> bool:
	var r: Rect2i = info["rect"]
	if _inside == r:
		return info.has("interior")
	if not bool(info.get("placeholder", false)):
		return false
	return _covering.has(r) or _occludes(info, _inside)


## True if a building on `r` stands in front of `inside` (the hero's building) close enough to
## hide its room.
static func _occludes(b: Dictionary, inside: Rect2i) -> bool:
	var r: Rect2i = b["rect"]
	if not inside.has_area() or r == inside:
		return false
	var reach := BuildingKit.occlude_reach(b)
	var zone := Rect2i(inside.position, inside.size + Vector2i(reach, reach))
	return r.intersects(zone) and r.end.x + r.end.y > inside.end.x + inside.end.y


## Map-space point to local screen position (relative to this part's own position).
func _p(u: float, v: float, z: float) -> Vector2:
	return Vector2((u - v) * HALF_W, (u + v) * HALF_H - z - _lift) - _shift


func _draw() -> void:
	var tb := Time.get_ticks_usec()
	_draw_body()
	var took := Time.get_ticks_usec() - tb
	if _spent_frame == Engine.get_process_frames():
		_spent_us += took
	else:
		_spent_frame = Engine.get_process_frames()
		_spent_us = took
	Prof.add("Building._draw", tb)


## Rebuilding a building's slabs costs a few ms each; when the hero's move changes the view of many buildings
## at once, only some are rebuilt a frame (the rest keep showing what they showed, and follow on the next).
const REBUILD_BUDGET_US := 8000
static var _spent_frame := -1
static var _late: Array[int] = []  # instance ids of buildings waiting for their rebuild


## Redraws the buildings that waited for a free frame (called once a frame).
static func flush_late() -> void:
	if _late.is_empty():
		return
	var ids := _late
	_late = []
	for id in ids:
		var o := instance_from_id(id)
		if o != null and is_instance_valid(o):
			(o as Building).queue_redraw()

static var _spent_us := 0


func _draw_body() -> void:
	if _kit:
		_draw_kit()
		return
	if bool(info.get("placeholder", false)):
		if part == "back":
			_draw_block_back()
		elif part == "front":
			_draw_block_front()
		return
	if part == "back":
		_draw_back()
	elif part == "front":
		_draw_front()


# --- Modular kit (settlement buildings, roadmap 14.11) -------------------------------------------

## The kit pieces, shadows and glows of the view, shared by the building's parts (back and front ask for the same
## ones one after the other, usually in one frame; read only). Not for the inside: its cut depends on the hero.
static var _shared: Array = []  # [info, view key, [pieces, shadows, glows], config, frame made]


func _pieces_of(view: Dictionary, key: Array) -> Array:
	if _shared.size() == 5 and is_same(_shared[0], info) and is_same(_shared[3], BuildingKit.cfg()) and Engine.get_process_frames() - int(_shared[4]) < 3 and _shared[1] == key and view["mode"] != "inside":
		return _shared[2]
	var pieces := BuildingKit.assemble(info, view)
	for p in pieces:
		p["fp"] = BuildingKit.footprint(p)  # (copied into its glow and shadow twins)
	var shadows: Array[Dictionary] = []
	var glows: Array[Dictionary] = []
	if view["mode"] == "full":
		shadows = BuildingKit.shadow_pieces(pieces)  # kit v3: sprites that fall on the neighbours and the ground
	if BuildingKit.kit_version() >= 3:
		glows = BuildingKit.glow_pieces(pieces)  # emissive panes and fire: additive, by night and indoors
	_shared = [info, key, [pieces, shadows, glows], BuildingKit.cfg(), Engine.get_process_frames()]
	return _shared[2]


## Draws this part's kit pieces (BuildingKit.assemble) for the current cut-away state.
##
## Layering: a kit part draws nothing itself. Every piece is cut into screen columns (STRIP px), and
## each column goes to the Y-sorted child slab (KitSlab) of its depth: the front-most point of the
## piece's ground box in that column (BuildingKit.footprint / front_at), rounded to the half cell
## between two rows of walkers. So a walker sorts against each column of a building the way it sorts
## against a tree: in front where it stands nearer the camera than the building's ground in its own
## column, behind it elsewhere (an isometric engine cuts big sprites the same way). One sort point
## for the whole building drew people beside its side walls behind it or, with the old "front band"
## (z 1), in front of every building around. Glow sprites are cut with their piece; the surface
## shadows are cut by the building's front line, so they fall after every piece of their column and
## never on a walker in front of it. The name sorts after the part's front-most piece.
func _draw_kit() -> void:
	var rect: Rect2i = info["rect"]
	var holder := get_parent() as Building
	var view := {"mode": "full", "door_open": holder != null and holder._door_open, "closed": holder != null and holder._closed}
	if _inside == rect and info.has("interior"):
		view["mode"] = "inside"
		if _has_view():
			view["cut"] = func(a: Vector2i, d: Vector2i) -> bool: return Building.wall_cut(a, d)
	elif _cut_away():
		view["mode"] = "occluded"
	if part == "back" and not BuildingKit.has_shadows(info):
		_draw_shadow()  # (the part's own drawing: every redraw)
	# Only rebuild the slabs when what this part shows has changed (the hero going in or out redraws every
	# building part; most of them still show the same full view).
	var key := [view["mode"], view["door_open"], view["closed"], _room_cells.hash() if view["mode"] == "inside" else 0, BuildingKit.kit_version()]
	if key == _view_key:
		return
	if _spent_frame == Engine.get_process_frames() and _spent_us > REBUILD_BUDGET_US:
		_late.append(get_instance_id())  # (over this frame's budget: redrawn from WorldMap._process, see flush_late)
		return
	_view_key = key
	_tx = _shift.x / HALF_W + float(rect.end.x - rect.end.y)
	_ry = (0.5 - float(rect.end.x + rect.end.y - 2)) * HALF_H - _shift.y
	var got := _pieces_of(view, key)
	var pieces: Array[Dictionary] = got[0]
	var shadows: Array[Dictionary] = got[1]
	var glows: Array[Dictionary] = got[2]
	if part == "front":
		window_points.clear()
	var anchor := rect.end - Vector2i.ONE
	var slabs := {}  # slab row -> [pieces, glow, shadows] (draw items in this part's coordinates)
	var top_y := INF  # the highest sprite top of the walls and roofs (where the name goes)
	var front_n := -0x7fffffff  # the front-most slab row of this part
	for p in pieces:
		var m := BuildingKit.meta(p)
		var tex := BuildingKit.page(m)
		if tex == null:
			continue
		var at := _p(float(p["u"]) - anchor.x, float(p["v"]) - anchor.y, float(p["z"])).round()
		var dest := BuildingKit.dest_rect(m, at)
		if ["wall", "roof", "crenel"].has(String(p["role"])):
			top_y = minf(top_y, dest.position.y)
		if String(p["part"]) != part:
			continue
		var item: Array = [tex, dest, BuildingKit.src_rect(m), p["id"], p["fp"]]
		if p.has("foot"):  # (kit v4: a gable column on another part's slope, cut off along that slope)
			var fa: Vector3 = p["foot"][0]
			var fb: Vector3 = p["foot"][1]
			item.append([_p(fa.x - anchor.x, fa.y - anchor.y, fa.z).round(), _p(fb.x - anchor.x, fb.y - anchor.y, fb.z).round()])
		front_n = maxi(front_n, _cut(item, p["fp"], slabs, 0))
		if part == "front" and String(p["id"]).contains("window"):
			window_points.append(at + Vector2(0, -50.0))
	var ground_items: Array = []
	var shadow_items: Array = []
	for g in shadows:
		_fx_item(ground_items if String(g["role"]) == "shadow_ground" else shadow_items, g, anchor)
	# Surface shadows: after everything of the building in their column (its parts' front line, the
	# add-ons hung on the walls included).
	var whole: Array = []
	for r: Rect2i in BuildingShape.parts_of(info):
		whole.append([float(r.position.x) - 0.5, float(r.position.y) - 0.5, float(r.end.x) - 0.2, float(r.end.y) - 0.2])
	for it: Array in shadow_items:
		_cut(it, whole, slabs, 2)
	for g in glows:
		var gl: Array = []
		_fx_item(gl, g, anchor)
		for it: Array in gl:
			_cut(it, g["fp"], slabs, 1)
	_sync_slabs(slabs, view["mode"] == "inside")
	_fx_layer("GroundShadows", "ground").set_items(ground_items, false)
	var label_h := -1.0
	if part == "front":
		if view["mode"] == "full":
			if BuildingKit.kit_version() >= 2 and top_y < INF:
				var base_y := _p((_u0 + _u1) / 2.0, (_v0 + _v1) / 2.0, 0.0).y
				label_h = base_y - top_y + 6.0  # (the roof's real top: the kit's heights are not STORY_HEIGHT steps)
			else:
				var stories := int(BuildingKit.look(info)["storeys"])  # (what the kit shows: kit v2 may add a loft)
				label_h = STORY_HEIGHT * stories + 110.0
		else:
			label_h = (STUB if view["mode"] == "occluded" else STORY_HEIGHT) + 30.0
		_set_label(label_h, (_row_y(front_n) if front_n > -0x7fffffff else 0.0) + 1.0)


var _view_key: Array = []  # what the slabs show now: [mode, door open, room, kit version]
var _tx := 0.0  # screen column t = u - v of x = 0 in this part, per HALF_W px
var _ry := 0.0  # this part's y of slab row 0


## Width of the screen columns a kit piece is cut into (world px).
const STRIP := 4.0
## How much nearer than a piece's ground a walker must stand to be drawn in front (a tie goes to the walker).
const SORT_BIAS := 0.02


## The depth of screen column `x` (this part's coordinates) for ground box `fp`, less the bias: its
## slab row is the whole part n (depth n + 0.5, half way between the walkers of rows n and n + 1; a
## walker at cell c has depth c.x + c.y). `fp` may also be a list of boxes (a shaped building's parts):
## the front-most of those that reach the column.
func _depth_at(fp: Array, x: float) -> float:
	var t := x / HALF_W + _tx
	if fp.is_empty() or not fp[0] is Array:
		return BuildingKit.front_at(fp, t) - SORT_BIAS
	var best := -INF
	var clamped := -INF
	for b: Array in fp:
		var f := BuildingKit.front_at(b, t)
		if t >= float(b[0]) - float(b[3]) and t <= float(b[2]) - float(b[1]):
			best = maxf(best, f)
		else:
			clamped = maxf(clamped, f)
	return (best if best > -INF else clamped) - SORT_BIAS


## This part's y of slab row n (on the level-0 grid, like a walker's own position: both are lifted only
## where they are drawn).
func _row_y(n: int) -> float:
	return float(n) * HALF_H + _ry


## Cuts draw item `it` ([texture, dest, src]) into columns (STRIP px on the part's grid) by slab row and
## adds the runs to `slabs` (row -> [pieces, glow, shadows]; `kind` is the index). Returns the front-most
## row it went to. (A depth moves at most 1 per HALF_W px, so columns that cannot reach another row are
## skipped without a look.)
func _cut(it: Array, fp: Array, slabs: Dictionary, kind: int) -> int:
	var dest: Rect2 = it[1]
	var x0 := dest.position.x
	var x1 := dest.end.x
	if x1 <= x0:
		return -0x7fffffff
	var g0 := floorf(x0 / STRIP) * STRIP
	var ncol := ceili((x1 - g0) / STRIP)
	var i := 0
	var run_x := x0
	var cur := 0
	var best := -0x7fffffff
	while i < ncol:
		var a := maxf(x0, g0 + i * STRIP)
		var g := _depth_at(fp, (a + minf(x1, g0 + (i + 1) * STRIP)) * 0.5)
		var n := floori(g)
		if i == 0:
			cur = n
		elif n != cur:
			_put(it, run_x, a, cur, _row_y(cur), slabs, kind)
			best = maxi(best, cur)
			run_x = a
			cur = n
		var room := minf(g - floorf(g), floorf(g) + 1.0 - g)
		i += 1 + maxi(0, floori(room * HALF_W / STRIP - 0.001))
	_put(it, run_x, x1, cur, _row_y(cur), slabs, kind)
	return maxi(best, cur)


## The part of draw item `it` between x `xa` and `xb` into slab row `n` (at y `row_y`: kept relative to it).
static func _put(it: Array, xa: float, xb: float, n: int, row_y: float, slabs: Dictionary, kind: int) -> void:
	var dest: Rect2 = it[1]
	var src: Rect2 = it[2]
	var k := src.size.x / dest.size.x
	if it.size() > 5 and it[5] is Array:
		# a foot line [a, b] (screen points): STRIP wide runs, each cut off below the line at its middle
		var fa: Vector2 = it[5][0]
		var fb: Vector2 = it[5][1]
		var sl := (fb.y - fa.y) / (fb.x - fa.x) if absf(fb.x - fa.x) > 0.01 else 0.0
		var ky := src.size.y / dest.size.y
		var x := xa
		while x < xb - 0.01:
			var e := minf(xb, x + STRIP)
			var h := clampf(fa.y + sl * ((x + e) * 0.5 - fa.x) - dest.position.y, 0.0, dest.size.y)
			if h > 0.5:
				var oc := it.slice(0, 5)
				oc[1] = Rect2(x, dest.position.y - row_y, e - x, h)
				oc[2] = Rect2(src.position.x + (x - dest.position.x) * k, src.position.y, (e - x) * k, h * ky)
				if not slabs.has(n):
					slabs[n] = [[], [], []]
				(slabs[n][kind] as Array).append(oc)
			x = e
		return
	var o := it.duplicate()  # ([texture, dest, src], and for pieces their id and ground box: for tests)
	o[1] = Rect2(xa, dest.position.y - row_y, xb - xa, dest.size.y)
	o[2] = Rect2(src.position.x + (xa - dest.position.x) * k, src.position.y, (xb - xa) * k, src.size.y)
	if not slabs.has(n):
		slabs[n] = [[], [], []]
	(slabs[n][kind] as Array).append(o)


static func _moved(items: Array, by: Vector2) -> Array:
	var out: Array = []
	for it: Array in items:
		var o := it.duplicate()
		o[1] = Rect2((it[1] as Rect2).position + by, (it[1] as Rect2).size)
		out.append(o)
	return out


var _slabs: Dictionary = {}  # slab row -> KitSlab


## Makes this part's slabs match `items` (row -> [pieces, glow, shadows]): reuses the ones still
## needed, frees the rest.
func _sync_slabs(items: Dictionary, always_glow: bool) -> void:
	if not y_sort_enabled:
		y_sort_enabled = true
	for n: int in _slabs.keys():
		if not items.has(n):
			var old: Node = _slabs[n]
			remove_child(old)
			old.queue_free()
			_slabs.erase(n)
	for n: int in items:
		var s: KitSlab = _slabs.get(n)
		if s == null:
			s = KitSlab.new()
			s.material = WorldMap.see_through
			add_child(s)
			_slabs[n] = s
		s.position = Vector2(0.0, _row_y(n))
		var l: Array = items[n]
		s.set_items(l[0], l[1], l[2], always_glow)


## The slabs of this part, for tests: [[sort y, [[texture, dest rect, src rect], ...]], ...] in the
## holder's parent's coordinates (the world map's).
func slab_rects_items() -> Array:
	var out: Array = []
	var base := position + (get_parent() as Node2D).position
	for n: int in _slabs:
		var s: KitSlab = _slabs[n]
		out.append([s.position.y + base.y, _moved(s._items, s.position + base)])
	return out


## One depth row of a kit part: the piece columns that sort there, and their night glow and the
## building's surface shadows in children (they need their own blend).
class KitSlab extends Node2D:
	var _items: Array = []
	var _glow: KitFx
	var _shadow: KitFx

	func set_items(items: Array, glow: Array, shadow: Array, always: bool) -> void:
		_items = items
		queue_redraw()
		_glow = _fx(_glow, "glow", glow, always)
		_shadow = _fx(_shadow, "shadow", shadow, false)

	func _fx(node: KitFx, kind: String, items: Array, always: bool) -> KitFx:
		if items.is_empty():
			if node != null:
				node.queue_free()
			return null
		if node == null:
			node = KitFx.new()
			node.name = kind.capitalize()
			node.setup(kind)
			add_child(node)
		node.set_items(items, always)
		return node

	func _draw() -> void:
		for it: Array in _items:
			draw_texture_rect_region(it[0], it[1], it[2])


var _label_node: Node2D
var _label_h := -1.0


## (kit) The name over the building, drawn by a child that sorts at `sort_y` (after the part's pieces).
func _set_label(height: float, sort_y: float) -> void:
	_label_h = height
	if _label_node == null:
		_label_node = Node2D.new()
		_label_node.name = "Name"
		add_child(_label_node)
		_label_node.draw.connect(_draw_name)
	_label_node.position = Vector2(0.0, sort_y)
	_label_node.queue_redraw()


func _draw_name() -> void:
	if _label_h >= 0.0:
		_label(_label_h, _label_node, -_label_node.position)


## A shadow or glow piece as a draw item of its layer: [texture, destination rect, source rect], in this
## part's coordinates (only this part's pieces).
func _fx_item(items: Array, p: Dictionary, anchor: Vector2i) -> void:
	if String(p["part"]) != part:
		return
	var m := BuildingKit.meta(p)
	var tex := BuildingKit.page(m)
	if tex == null:
		return
	var at := _p(float(p["u"]) - anchor.x, float(p["v"]) - anchor.y, float(p["z"])).round()
	if String(p["role"]) == "shadow_ground":
		# Ground decal: the ground stays on the ground. The sprite was rendered with the ground `ground_z`
		# below the piece's anchor; the piece is lifted by Z, so it is E = Z + ground_z too high, and its
		# shadow slides along the light by E x ground_shift.
		var e := float(p["lift"]) + float(p["ground_z"])
		at = (_p(float(p["u"]) - anchor.x, float(p["v"]) - anchor.y, float(p["lift"]) - e) + e * BuildingKit.ground_shift(String(p["sheet"]))).round()
	items.append([tex, BuildingKit.dest_rect(m, at), BuildingKit.src_rect(m)])


## The part's child layer of that name (made on first use): drawn after the part's own pieces, with the
## blend mode of the kind (multiply for shadows, additive for glow).
func _fx_layer(layer_name: String, kind: String) -> KitFx:
	var l := get_node_or_null(layer_name) as KitFx
	if l == null:
		l = KitFx.new()
		l.name = layer_name
		l.setup(kind)
		add_child(l)
	return l


## Shadow or glow sprites of one building part (kit v3), in a child node so it can have its own blend:
## multiply for the cast shadows (faded out as the night comes: no sun), additive for the glow
## (switched on by Lighting.night, and always by the interior view).
class KitFx extends Node2D:
	## Multiply by mix(vec3(1), rgb, a) (the kit v3 shadow encoding); the alpha fades with the modulate.
	const SHADOW_SHADER := "shader_type canvas_item;
render_mode blend_mul, unshaded;
void fragment() {
	COLOR = vec4(mix(vec3(1.0), COLOR.rgb, COLOR.a), 1.0);
}
"
	static var _shadow_mat: ShaderMaterial
	static var _glow_mat: CanvasItemMaterial
	## Every KitFx in the tree, kept up with the night by one FxDriver (not a _process each: a city has
	## thousands of them, one per slab with a shadow or a glow).
	static var _live: Dictionary = {}
	static var _driver: Node
	static var _night_seen := -1.0
	var _items: Array = []
	var _glow := false
	var _always := false  # indoors: glow whatever the hour

	func _enter_tree() -> void:
		_live[self] = true
		if not is_instance_valid(_driver):
			_driver = FxDriver.new()
			_driver.name = "KitFxDriver"
			get_tree().root.add_child.call_deferred(_driver)

	func _exit_tree() -> void:
		_live.erase(self)

	## (FxDriver, every frame) Follows the night: only when it has moved on a little.
	static func follow_night() -> void:
		var n := Lighting.night
		if absf(n - _night_seen) < 0.003:
			return
		_night_seen = n
		for f: KitFx in _live:
			f._refresh()

	func _refresh() -> void:
		if _items.is_empty():
			return
		if _glow:
			var on := _always or Lighting.night > 0.02
			if on != visible:
				visible = on
			if not on:
				return
		_apply()

	## kind: "shadow" (on the building), "ground" (a decal after the terrain, under every building piece)
	## or "glow" (additive).
	func setup(kind: String) -> void:
		if kind == "glow":
			if _glow_mat == null:
				_glow_mat = CanvasItemMaterial.new()
				_glow_mat.blend_mode = CanvasItemMaterial.BLEND_MODE_ADD
				_glow_mat.light_mode = CanvasItemMaterial.LIGHT_MODE_UNSHADED  # 2D lights must not brighten the glow's empty texels
			material = _glow_mat
			_glow = true
		else:
			if _shadow_mat == null:
				_shadow_mat = ShaderMaterial.new()
				var sh := Shader.new()
				sh.code = SHADOW_SHADER
				_shadow_mat.shader = sh
			material = _shadow_mat
		if kind == "ground":
			z_as_relative = false
			z_index = -1  # above the ground and grass layers (-2, -1 earlier in the tree), below everything at 0
		texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS
		visible = false

	func set_items(items: Array, always: bool) -> void:
		_items = items
		_always = always
		visible = not items.is_empty() and (not _glow or always or Lighting.night > 0.02)
		_apply()
		queue_redraw()

	## Shadows: weaker as it darkens (no sun). Glow: strength with the darkness. (The glow sprites are
	## measured against the dusk-darkened day sheet, so they are not boosted against the CanvasModulate.)
	func _apply() -> void:
		if not _glow:
			modulate = Color(1, 1, 1, clampf(1.0 - Lighting.night, 0.0, 1.0))
			return
		var a := 1.0 if _always else clampf(Lighting.night, 0.0, 1.0)
		modulate = Color(1, 1, 1, a * Lighting.glow_gain(Lighting.night))

	func _draw() -> void:
		for it: Array in _items:
			draw_texture_rect_region(it[0], it[1], it[2])


## Runs KitFx.follow_night once a frame (made by the first KitFx to enter the tree).
class FxDriver extends Node:
	func _process(_d: float) -> void:
		KitFx.follow_night()


## A soft shadow round the footprint (the kit has no ground shadows).
func _draw_shadow() -> void:
	var s := 0.9
	var corners := PackedVector2Array()
	for d in [0.0, s]:
		corners.append_array([_p(_u0 + d, _v0 + d * 0.5, 0), _p(_u1 + d, _v0 + d * 0.5, 0), _p(_u1 + d, _v1 + d * 0.5, 0), _p(_u0 + d, _v1 + d * 0.5, 0)])
	_poly(Geometry2D.convex_hull(corners), Color(0, 0, 0, 0.22))


# --- Placeholder boxes (settlement buildings, roadmap 14.3) -------------------------------------

## A slight tint per district over the neutral wall and roof colours.
const DISTRICT_TINT := {
	"castle": Color(0.62, 0.55, 0.78), "market": Color(0.88, 0.72, 0.42), "guilds": Color(0.48, 0.62, 0.84),
	"professions": Color(0.78, 0.52, 0.38), "garden": Color(0.5, 0.78, 0.5), "residential": Color(0.78, 0.72, 0.64),
	"slums": Color(0.5, 0.44, 0.38), "docks": Color(0.38, 0.66, 0.68), "mine": Color(0.5, 0.52, 0.6),
	"village": Color(0.8, 0.68, 0.48),
}
const BLOCK_WALL := Color(0.8, 0.77, 0.72)
const BLOCK_ROOF := Color(0.47, 0.42, 0.4)
const BLOCK_EAVE := 0.18


func _block_colours() -> Array[Color]:
	var tint: Color = DISTRICT_TINT.get(String(info.get("district", "")), BLOCK_WALL)
	var wall := BLOCK_WALL.lerp(tint, 0.2)
	var roof := BLOCK_ROOF.lerp(tint, 0.25)
	return [wall, wall.darkened(0.3), roof.lightened(0.08), roof.darkened(0.25)]


func _draw_block_back() -> void:
	var s := 0.9
	var corners := PackedVector2Array()
	for d in [0.0, s]:
		corners.append_array([_p(_u0 + d, _v0 + d * 0.5, 0), _p(_u1 + d, _v0 + d * 0.5, 0), _p(_u1 + d, _v1 + d * 0.5, 0), _p(_u0 + d, _v1 + d * 0.5, 0)])
	_poly(Geometry2D.convex_hull(corners), Color(0, 0, 0, 0.22))
	if not info.has("interior"):
		return
	# Inner faces of the back walls (seen from inside, or through the faded front). A building cut
	# down because it stands in front of the hero's keeps only knee-high stubs of these too.
	var col := _block_colours()
	var inner: Color = col[0].darkened(0.38)
	var h := _wall_h if _inside == (info["rect"] as Rect2i) or not _cut_away() else STUB
	if _inside == (info["rect"] as Rect2i) and _has_view():
		h = minf(_wall_h, STORY_HEIGHT + 10.0)  # the ground storey only: the upper floor is not drawn
	var t := 0.3
	_poly(PackedVector2Array([_p(_u0 + t, _v0 + t, 0), _p(_u1, _v0 + t, 0), _p(_u1, _v0 + t, h), _p(_u0 + t, _v0 + t, h)]), inner)
	_poly(PackedVector2Array([_p(_u0 + t, _v1, 0), _p(_u0 + t, _v0 + t, 0), _p(_u0 + t, _v0 + t, h), _p(_u0 + t, _v1, h)]), inner.darkened(0.12))
	var top := Color(0.35, 0.33, 0.32)
	_poly(PackedVector2Array([_p(_u0, _v0, h), _p(_u1, _v0, h), _p(_u1, _v0 + t, h), _p(_u0 + t, _v0 + t, h)]), top)
	_poly(PackedVector2Array([_p(_u0, _v0, h), _p(_u0 + t, _v0 + t, h), _p(_u0 + t, _v1, h), _p(_u0, _v1, h)]), top)


func _draw_block_front() -> void:
	var col := _block_colours()
	var lit: Color = col[0]
	var shade: Color = col[1]
	var edge := Color(0, 0, 0, 0.35)
	if _cut_away() and _inside == (info["rect"] as Rect2i) and _has_view():
		_draw_room_cut_front(col)
		return
	if _cut_away():
		# Knee-high front walls with a gap at the doorway, so the inside shows.
		var t := 0.3
		_poly(PackedVector2Array([_p(_u0, _v1, 0), _p(_u1, _v1, 0), _p(_u1, _v1, STUB), _p(_u0, _v1, STUB)]), lit)
		_poly(PackedVector2Array([_p(_u1, _v1, 0), _p(_u1, _v0, 0), _p(_u1, _v0, STUB), _p(_u1, _v1, STUB)]), shade)
		var top := Color(0.35, 0.33, 0.32)
		_poly(PackedVector2Array([_p(_u0, _v1, STUB), _p(_u1, _v1, STUB), _p(_u1 - t, _v1 - t, STUB), _p(_u0, _v1 - t, STUB)]), top)
		_poly(PackedVector2Array([_p(_u1, _v1, STUB), _p(_u1, _v0, STUB), _p(_u1 - t, _v0, STUB), _p(_u1 - t, _v1 - t, STUB)]), top)
		_block_door(STUB + 1.0, Color("3a2c1e"))
		if _inside == (info["rect"] as Rect2i) or String(info.get("sign", "")) != "":
			_label(STUB + 30.0)
		return
	var h := _wall_h
	_poly(PackedVector2Array([_p(_u0, _v1, 0), _p(_u1, _v1, 0), _p(_u1, _v1, h), _p(_u0, _v1, h)]), lit)
	_poly(PackedVector2Array([_p(_u1, _v1, 0), _p(_u1, _v0, 0), _p(_u1, _v0, h), _p(_u1, _v1, h)]), shade)
	draw_line(_p(_u1, _v1, 0), _p(_u1, _v1, h), edge, 1.0)
	_block_door(DOOR_H, Color("2a1d12"))
	# A gable roof along the longer side.
	var rect: Rect2i = info["rect"]
	var rise := roof_rise_px(rect.size.x, rect.size.y)
	var e := BLOCK_EAVE
	var roof_lit: Color = col[2]
	var roof_dark: Color = col[3]
	if rect.size.x >= rect.size.y:
		var vm := (_v0 + _v1) * 0.5
		_poly(PackedVector2Array([_p(_u0 - e, _v0 - e, h), _p(_u1 + e, _v0 - e, h), _p(_u1 + e, vm, h + rise), _p(_u0 - e, vm, h + rise)]), roof_dark)
		_poly(PackedVector2Array([_p(_u1, _v0, h), _p(_u1, _v1, h), _p(_u1, vm, h + rise)]), shade)
		_poly(PackedVector2Array([_p(_u0 - e, vm, h + rise), _p(_u1 + e, vm, h + rise), _p(_u1 + e, _v1 + e, h), _p(_u0 - e, _v1 + e, h)]), roof_lit)
		draw_line(_p(_u0 - e, vm, h + rise), _p(_u1 + e, vm, h + rise), edge, 1.5)
		draw_line(_p(_u0 - e, _v1 + e, h), _p(_u1 + e, _v1 + e, h), edge, 1.0)
	else:
		var um := (_u0 + _u1) * 0.5
		_poly(PackedVector2Array([_p(_u0 - e, _v0 - e, h), _p(um, _v0 - e, h + rise), _p(um, _v1 + e, h + rise), _p(_u0 - e, _v1 + e, h)]), roof_lit)
		_poly(PackedVector2Array([_p(_u0, _v1, h), _p(_u1, _v1, h), _p(um, _v1, h + rise)]), lit)
		_poly(PackedVector2Array([_p(um, _v0 - e, h + rise), _p(_u1 + e, _v0 - e, h), _p(_u1 + e, _v1 + e, h), _p(um, _v1 + e, h + rise)]), roof_dark)
		draw_line(_p(um, _v0 - e, h + rise), _p(um, _v1 + e, h + rise), edge, 1.5)
		draw_line(_p(_u1 + e, _v0 - e, h), _p(_u1 + e, _v1 + e, h), edge, 1.0)
	_label(h + rise + 26.0)


## True when this building's interior is laid out (InteriorLayout, roadmap 14.4).
func _has_view() -> bool:
	return _ins != null and not _ins.entry_for(info["rect"]).is_empty()


## Per-room cut-away of the front walls (roadmap 14.4): each cell's stretch of the two front walls
## is a stub where it stands in front of the hero's room and one storey high elsewhere (no roof, no
## upper floor).
func _draw_room_cut_front(col: Array[Color]) -> void:
	var rect: Rect2i = info["rect"]
	var anchor := rect.end - Vector2i.ONE
	var full := minf(_wall_h, STORY_HEIGHT + 10.0)
	var top := Color(0.35, 0.33, 0.32)
	var t := 0.3
	for x in range(rect.position.x, rect.end.x):  # the +y wall (front left)
		var h := STUB if wall_cut(Vector2i(x, anchor.y), Vector2i(0, 1)) else full
		var ua := maxf(_u0, float(x - anchor.x) - 0.5)
		var ub := minf(_u1, float(x - anchor.x) + 0.5)
		_poly(PackedVector2Array([_p(ua, _v1, 0), _p(ub, _v1, 0), _p(ub, _v1, h), _p(ua, _v1, h)]), col[0])
		_poly(PackedVector2Array([_p(ua, _v1, h), _p(ub, _v1, h), _p(ub, _v1 - t, h), _p(ua, _v1 - t, h)]), top)
	for y in range(rect.position.y, rect.end.y):  # the +x wall (front right)
		var h := STUB if wall_cut(Vector2i(anchor.x, y), Vector2i(1, 0)) else full
		var va := maxf(_v0, float(y - anchor.y) - 0.5)
		var vb := minf(_v1, float(y - anchor.y) + 0.5)
		_poly(PackedVector2Array([_p(_u1, vb, 0), _p(_u1, va, 0), _p(_u1, va, h), _p(_u1, vb, h)]), col[1])
		_poly(PackedVector2Array([_p(_u1, vb, h), _p(_u1, va, h), _p(_u1 - t, va, h), _p(_u1 - t, vb, h)]), top)
	var door: Vector2i = info["door"]
	var out := (info["door_front"] as Vector2i) - door
	if out.x > 0 or out.y > 0:
		_block_door(STUB + 1.0 if wall_cut(door, out) else DOOR_H, Color("2a1d12"))
	_label(full + 30.0)


## The door on a visible wall (+y front-left, +x front-right), `h` pixels tall.
func _block_door(h: float, fill: Color) -> void:
	if _door_side() == "+x":
		var v := _door_v()
		_poly(PackedVector2Array([_p(_u1, v - 0.34, 0), _p(_u1, v + 0.34, 0), _p(_u1, v + 0.34, h), _p(_u1, v - 0.34, h)]), fill)
	elif _door_side() == "+y":
		var u := _door_u()
		_poly(PackedVector2Array([_p(u - 0.34, _v1, 0), _p(u + 0.34, _v1, 0), _p(u + 0.34, _v1, h), _p(u - 0.34, _v1, h)]), fill)


func _draw_back() -> void:
	# Soft shadow on the ground to the lower right.
	# (The footprint and a copy pushed away from the light, joined by their hull.)
	var s := 0.9
	var corners := PackedVector2Array()
	for d in [0.0, s]:
		corners.append_array([_p(_u0 + d, _v0 + d * 0.5, 0), _p(_u1 + d, _v0 + d * 0.5, 0), _p(_u1 + d, _v1 + d * 0.5, 0), _p(_u0 + d, _v1 + d * 0.5, 0)])
	_poly(Geometry2D.convex_hull(corners), Color(0, 0, 0, 0.22))
	if info.has("design"):  # a baked design: its far walls, cut away while the hero is inside
		if _cut_away():
			_blit_spr(BuildingDesigns.sprite("%s_%s_cutb" % [String(info["design"]), _door_side()]), _p(0.0, 0.0, 0.0))
		return
	if not info.has("interior"):
		return
	# Inner faces of the back walls (seen from inside, or through the faded front).
	var walls := _texture(String(info.get("walls", "plaster")))
	var h := _wall_h
	var inner := Color(0.62, 0.6, 0.6)
	var t := 0.3  # wall thickness
	_wall_face([Vector3(_u0 + t, _v0 + t, 0), Vector3(_u1, _v0 + t, 0), Vector3(_u1, _v0 + t, h), Vector3(_u0 + t, _v0 + t, h)], walls, inner, true)
	_wall_face([Vector3(_u0 + t, _v1, 0), Vector3(_u0 + t, _v0 + t, 0), Vector3(_u0 + t, _v0 + t, h), Vector3(_u0 + t, _v1, h)], walls, inner.darkened(0.12), false)
	# Wall tops.
	var top := Color(0.35, 0.33, 0.32)
	_poly(PackedVector2Array([_p(_u0, _v0, h), _p(_u1, _v0, h), _p(_u1, _v0 + t, h), _p(_u0 + t, _v0 + t, h)]), top)
	_poly(PackedVector2Array([_p(_u0, _v0, h), _p(_u0 + t, _v0 + t, h), _p(_u0 + t, _v1, h), _p(_u0, _v1, h)]), top)


func _draw_front() -> void:
	var walls := _texture(String(info.get("walls", "plaster")))
	var roof_name := String(info.get("roof", "red"))
	var roof := _roof_texture(roof_name, "a")
	_roof_b = _roof_texture(roof_name, "b")
	var lit := Color(1, 1, 1)
	var shade := Color(0.68, 0.68, 0.74)
	if _cut_away():
		if not (info.has("design") and _blit_spr(BuildingDesigns.sprite("%s_%s_cutf" % [String(info["design"]), _door_side()]), _p(0.0, 0.0, 0.0))):
			_draw_stubs(walls, lit, shade)
		_label(STUB + 30.0)
		return
	if info.has("design") and _blit_spr(BuildingDesigns.sprite("%s_%s" % [String(info["design"]), _door_side()]), _p(0.0, 0.0, 0.0)):
		# A baked design (BuildingDesigns): the whole exterior is one voxel render.
		var rect: Rect2i = info["rect"]
		if String(info.get("sign", "")) != "":
			_sign(STORY_HEIGHT)
		_label(_wall_h + roof_rise_px(rect.size.x, rect.size.y) + 60.0)
		return
	var style := String(info.get("roof_style", "hip"))
	var stories := int(info.get("stories", 1))
	if style == "jetty" and stories < 2:
		style = "gable"
	var h := _wall_h
	if style == "jetty":
		# Ground floor, then an upper floor jutting out over the street on beams.
		var h1 := STORY_HEIGHT + 6.0
		_walls(walls, lit, shade, 0.0, h1, 0.0)
		_jetty_beams(h1)
		_walls(walls, lit, shade, h1, h, 0.28)
	else:
		_walls(walls, lit, shade, 0.0, h, 0.0)
	var kit_style := _kit_style()
	if kit_style != "":
		_draw_bays(kit_style, stories, style == "jetty")
	else:
		if String(info.get("walls", "")) == "plaster":
			_timber_frame(h, 0.28 if style == "jetty" else 0.0)
		_windows(h, 0.28 if style == "jetty" else 0.0)
		_door()
	if bool(info.get("awning", false)):
		if not _kit_awning():
			_awning()
	var grow := 0.28 if style == "jetty" else 0.0
	var roof_sprite := _roof_sprite(style, stories)
	if roof_sprite != "":
		_draw_roof_sprite(roof_sprite, style, walls, h, lit, shade)
	else:
		match style:
			"flat":
				_flat_roof(walls, h, lit, shade)
			"spire":
				_hip_roof(roof, h, lit, shade, 0.0, 1.8)
			"gable", "jetty":
				_gable_roof(roof, walls, h, lit, shade, grow)
			_:
				_hip_roof(roof, h, lit, shade, grow, 1.0)
	if bool(info.get("tower", false)):
		_tower(walls, roof, lit, shade, style)
	if String(info.get("sign", "")) != "":
		_sign(minf(h, STORY_HEIGHT))
	_label(h + _roof_rise(1.0) + 26.0)


## The two visible outer walls between heights z0 and z1, pushed out by `out` tiles.
func _walls(tex: Texture2D, lit: Color, shade: Color, z0: float, z1: float, out: float) -> void:
	var u0 := _u0 - out
	var u1 := _u1 + out
	var v0 := _v0 - out
	var v1 := _v1 + out
	_wall_face([Vector3(u0, v1, z0), Vector3(u1, v1, z0), Vector3(u1, v1, z1), Vector3(u0, v1, z1)], tex, lit, true)
	_wall_face([Vector3(u1, v1, z0), Vector3(u1, v0, z0), Vector3(u1, v0, z1), Vector3(u1, v1, z1)], tex, shade, false)


## Cut-away view: knee-high front walls with a gap at the doorway, so the inside shows.
func _draw_stubs(tex: Texture2D, lit: Color, shade: Color) -> void:
	_wall_face([Vector3(_u0, _v1, 0), Vector3(_u1, _v1, 0), Vector3(_u1, _v1, STUB), Vector3(_u0, _v1, STUB)], tex, lit, true)
	_wall_face([Vector3(_u1, _v1, 0), Vector3(_u1, _v0, 0), Vector3(_u1, _v0, STUB), Vector3(_u1, _v1, STUB)], tex, shade, false)
	var top := Color(0.35, 0.33, 0.32)
	var t := 0.3
	_poly(PackedVector2Array([_p(_u0, _v1, STUB), _p(_u1, _v1, STUB), _p(_u1 - t, _v1 - t, STUB), _p(_u0, _v1 - t, STUB)]), top)
	_poly(PackedVector2Array([_p(_u1, _v1, STUB), _p(_u1, _v0, STUB), _p(_u1 - t, _v0, STUB), _p(_u1 - t, _v1 - t, STUB)]), top)
	# The doorway: a dark gap in the stub.
	if _door_side() == "+y":
		var u := _door_u()
		_poly(PackedVector2Array([_p(u - 0.35, _v1, 0), _p(u + 0.35, _v1, 0), _p(u + 0.35, _v1, STUB + 1), _p(u - 0.35, _v1, STUB + 1)]), Color("5a4a36"))
	elif _door_side() == "+x":
		var v := _door_v()
		_poly(PackedVector2Array([_p(_u1, v - 0.35, 0), _p(_u1, v + 0.35, 0), _p(_u1, v + 0.35, STUB + 1), _p(_u1, v - 0.35, STUB + 1)]), Color("5a4a36"))


## Draws a textured wall from its map-space corners (u, v, z).
## `along_u`: the wall runs along u (front-left face) rather than v (front-right face).
func _wall_face(corners: Array[Vector3], tex: Texture2D, tint: Color, along_u: bool) -> void:
	var pts := PackedVector2Array()
	var uvs := PackedVector2Array()
	for c in corners:
		pts.append(_p(c.x, c.y, c.z))
		var along := c.x if along_u else -c.y
		uvs.append(Vector2(along * 36.0, -c.z) / _span(tex))
	_poly(pts, tint, uvs, tex)


func _timber_frame(h: float, out: float) -> void:
	var beam := Color("4a3420")
	var u0 := _u0 - out
	var u1 := _u1 + out
	var v0 := _v0 - out
	var v1 := _v1 + out
	for u in [u0, u1]:
		draw_line(_p(u, v1, 0), _p(u, v1, h), beam, 4.0)
	draw_line(_p(u1, v0, 0), _p(u1, v0, h), beam, 4.0)
	var beams: Array[float] = [3.0, h - 3.0]
	for st in range(1, int(info.get("stories", 1))):
		beams.append(STORY_HEIGHT * st + 6.0)
	for z in beams:
		draw_line(_p(u0, v1, z), _p(u1, v1, z), beam, 3.0)
		draw_line(_p(u1, v1, z), _p(u1, v0, z), beam, 3.0)
	var u := u0 + 2.0
	while u < u1 - 0.5:
		draw_line(_p(u, v1, 0), _p(u, v1, h), beam, 3.0)
		# A diagonal brace on every other panel.
		if int(u) % 4 == 0:
			draw_line(_p(u, v1, 4.0), _p(u - 1.0, v1, minf(h, STORY_HEIGHT) - 4.0), beam, 2.0)
		u += 2.0


func _jetty_beams(z: float) -> void:
	var beam := Color("3e2a18")
	var u := _u0 + 0.5
	while u < _u1:
		draw_line(_p(u, _v1, z - 4.0), _p(u, _v1 + 0.28, z), beam, 4.0)
		u += 1.0
	var v := _v0 + 0.5
	while v < _v1:
		draw_line(_p(_u1, v, z - 4.0), _p(_u1 + 0.28, v, z), beam.darkened(0.2), 4.0)
		v += 1.0


func _windows(h: float, out: float) -> void:
	var glass := Color("27384f").lerp(Color("f2b65a"), Lighting.night * 0.9)  # lamplight behind the panes at night
	window_points.clear()
	var frame := Color("d9c9a0")
	var door_u := _door_u()
	for story in int(info.get("stories", 1)):
		var o := out if story > 0 else 0.0
		var z0 := 26.0 + story * STORY_HEIGHT
		var z1 := z0 + 30.0
		if z1 > h - 6.0:
			continue
		# Front-left face: a window every ~1.5 tiles, skipping the door.
		var u := _u0 + 0.9
		while u < _u1 - 0.5:
			if story > 0 or _door_side() != "+y" or absf(u - door_u) > 1.0:
				_quad_on_v(u - 0.22, u + 0.22, z0, z1, glass, frame, _v1 + o)
				window_points.append(_p(u, _v1 + o, (z0 + z1) / 2.0))
			u += 1.5
		var v := _v0 + 0.9
		while v < _v1 - 0.5:
			if story > 0 or _door_side() != "+x" or absf(v - _door_v()) > 1.0:
				_quad_on_u(v - 0.22, v + 0.22, z0, z1, glass.darkened(0.2), frame.darkened(0.25), _u1 + o)
				window_points.append(_p(_u1 + o, v, (z0 + z1) / 2.0))
			v += 1.5


# --- Voxel kit (tools/blender/render_kit.py) ------------------------------------
# Walls are built from one rendered bay per map cell and storey; the textured polygons
# underneath only fill gaps. Pieces are looked up in the "kit" atlas by name.

const KIT_STYLES := {"plaster": "timber", "wood": "wood", "stone": "stone"}
const GROUND_BAY_H := 94.0  # ground storey, footing included


func _kit_style() -> String:
	var s: String = KIT_STYLES.get(String(info.get("walls", "")), "")
	if s != "" and PropArt.sprite_for("%s_a_g_blank0" % s).is_empty():
		return ""
	return s


func _blit(piece: String, at: Vector2) -> bool:
	return _blit_spr(PropArt.sprite_for(piece), at)


func _blit_spr(spr: Array, at: Vector2) -> bool:
	if spr.is_empty():
		return false
	var s := 1.0 / HeroSprites.TEX_SCALE
	var rect: Rect2 = spr[1]
	draw_texture_rect_region(spr[0], Rect2(at + (spr[2] as Vector2) * s, rect.size * s), rect)
	return true


func _draw_bays(style: String, stories: int, jetty: bool) -> void:
	window_points.clear()
	var rect: Rect2i = info["rect"]
	var door_a := -1  # bay index of the door on each face
	var door_b := -1
	if _door_side() == "+y":
		door_a = int(round(-_door_u()))
	elif _door_side() == "+x":
		door_b = int(round(-_door_v()))
	var open := info.has("interior")
	var seed_h := hash(info.get("id", "")) + rect.position.x * 31 + rect.position.y * 17
	for story in stories:
		var z := 0.0 if story == 0 else (GROUND_BAY_H if not jetty else STORY_HEIGHT + 6.0) + STORY_HEIGHT * (story - 1)
		var out := 0.28 if (jetty and story > 0) else 0.0
		var pre := "g_" if story == 0 else "u_"
		# Face A (+y, front-left): bays run along u, cells at u = 0, -1, ...
		for k in rect.size.x:
			var v := "blank%d" % (posmod(hash([k, story, seed_h]), 2))
			var rel := k - door_a if door_a >= 0 else k + 1
			if story == 0 and k == door_a:
				v = "door_open" if open else "door_closed"
			elif posmod(rel, 2) == 0 and (rel != 0 or door_a < 0):
				v = "window%d" % (posmod(hash([k, story, seed_h, 1]), 2))
			var at := _p(-float(k), _v1 + out, z)
			_blit("%s_a_%s%s" % [style, pre, v], at)
			if v.begins_with("window"):
				window_points.append(at + Vector2(0, -62.0 - (0.0 if story == 0 else 26.0)))
		# Face B (+x, front-right): bays run along v, cells at v = 0, -1, ...
		for k in rect.size.y:
			var v := "blank%d" % (posmod(hash([k, story, seed_h, 7]), 2))
			var rel := k - door_b if door_b >= 0 else k
			if story == 0 and k == door_b:
				v = "door_open" if open else "door_closed"
			elif posmod(rel, 2) == 1:
				v = "window%d" % (posmod(hash([k, story, seed_h, 3]), 2))
			var at := _p(_u1 + out, -float(k), z)
			_blit("%s_b_%s%s" % [style, pre, v], at)
			if v.begins_with("window"):
				window_points.append(at + Vector2(0, -62.0 - (0.0 if story == 0 else 26.0)))


func _kit_awning() -> bool:
	var tint := "g" if posmod(hash(info.get("id", "")), 2) == 0 else "r"
	if _door_side() == "+y":
		return _blit("awning_a_%s" % tint, _p(_door_u(), _v1, 0))
	if _door_side() == "+x":
		return _blit("awning_b_%s" % tint, _p(_u1, _door_v(), 0))
	return false


func _door_u() -> float:
	var rect: Rect2i = info["rect"]
	var door: Vector2i = info["door"]
	return float(door.x - (rect.end.x - 1))  # door cell relative to anchor


## Which wall the door is on: "+y" (front-left, facing the camera), "+x" (front-right),
## or "-x"/"-y" (the back walls, out of sight in this view).
func _door_side() -> String:
	return String(info.get("door_side", "+y"))


func _door_v() -> float:
	var rect: Rect2i = info["rect"]
	var door: Vector2i = info["door"]
	return float(door.y - (rect.end.y - 1))


func _door() -> void:
	var open := info.has("interior")
	var fill := Color("1e140c") if open else Color("3b2414")
	if _door_side() == "+x":
		var v := _door_v()
		var pts := PackedVector2Array([_p(_u1, v - 0.34, 0), _p(_u1, v + 0.34, 0), _p(_u1, v + 0.34, DOOR_H), _p(_u1, v - 0.34, DOOR_H)])
		_poly(pts, fill)
		draw_polyline(PackedVector2Array([pts[0], pts[3], pts[2], pts[1]]), Color("6a4828"), 3.0)
		return
	if _door_side() != "+y":
		return  # on a back wall: hidden
	var u := _door_u()
	var pts := PackedVector2Array([_p(u - 0.34, _v1, 0), _p(u + 0.34, _v1, 0), _p(u + 0.34, _v1, DOOR_H), _p(u - 0.34, _v1, DOOR_H)])
	_poly(pts, fill)
	draw_polyline(PackedVector2Array([pts[0], pts[3], pts[2], pts[1]]), Color("7a5530"), 3.0)
	if not open:
		draw_circle(_p(u + 0.22, _v1, 28), 2.0, Color("d9b44a"))


## A striped cloth awning over the door.
func _awning() -> void:
	var stripes := [Color("b8402e"), Color("e8dcc0")]
	if _door_side() == "+y":
		var u := _door_u()
		var n := 6
		for i in n:
			var a := u - 0.9 + 1.8 * i / n
			var b := u - 0.9 + 1.8 * (i + 1) / n
			_poly(PackedVector2Array([_p(a, _v1, DOOR_H + 14), _p(b, _v1, DOOR_H + 14), _p(b, _v1 + 0.7, DOOR_H - 2), _p(a, _v1 + 0.7, DOOR_H - 2)]), stripes[i % 2])
	elif _door_side() == "+x":
		var v := _door_v()
		var n := 6
		for i in n:
			var a := v - 0.9 + 1.8 * i / n
			var b := v - 0.9 + 1.8 * (i + 1) / n
			_poly(PackedVector2Array([_p(_u1, a, DOOR_H + 14), _p(_u1, b, DOOR_H + 14), _p(_u1 + 0.7, b, DOOR_H - 2), _p(_u1 + 0.7, a, DOOR_H - 2)]), (stripes[i % 2] as Color).darkened(0.2))


func _quad_on_v(ua: float, ub: float, z0: float, z1: float, fill: Color, edge: Color, v: float) -> void:
	var pts := PackedVector2Array([_p(ua, v, z0), _p(ub, v, z0), _p(ub, v, z1), _p(ua, v, z1)])
	_poly(pts, fill)
	pts.append(pts[0])
	draw_polyline(pts, edge, 2.0)
	draw_line(_p((ua + ub) / 2.0, v, z0), _p((ua + ub) / 2.0, v, z1), edge, 1.5)  # mullion


func _quad_on_u(va: float, vb: float, z0: float, z1: float, fill: Color, edge: Color, u: float) -> void:
	var pts := PackedVector2Array([_p(u, va, z0), _p(u, vb, z0), _p(u, vb, z1), _p(u, va, z1)])
	_poly(pts, fill)
	pts.append(pts[0])
	draw_polyline(pts, edge, 2.0)
	draw_line(_p(u, (va + vb) / 2.0, z0), _p(u, (va + vb) / 2.0, z1), edge, 1.5)


func _roof_rise(steep: float) -> float:
	var su := _u1 - _u0
	var sv := _v1 - _v0
	return (minf(su, sv) * 12.0 + 10.0) * steep


func _textured(corners: Array, tex: Texture2D, tint: Color, outline := true) -> void:
	var pts := PackedVector2Array()
	var uvs := PackedVector2Array()
	for c: Vector3 in corners:
		var sp := _p(c.x, c.y, c.z)
		if not pts.is_empty() and (sp.distance_to(pts[pts.size() - 1]) < 0.5 or sp.distance_to(pts[0]) < 0.5):
			continue  # a hip roof on a square plan meets in a point: drop the repeat
		pts.append(sp)
		uvs.append(Vector2((c.x - c.y) * HALF_W, (c.x + c.y) * HALF_H - c.z) / _span(tex))
	if pts.size() < 3:
		return
	_poly(pts, tint, uvs, tex)
	if outline:
		var o := pts.duplicate()
		o.append(pts[0])
		draw_polyline(o, Color(0, 0, 0, 0.35), 1.0)


## Hipped roof (or, steep, a spire), overhanging the walls.
func _hip_roof(tex: Texture2D, h: float, lit: Color, shade: Color, grow: float, steep: float) -> void:
	var o := 0.25 + grow
	var a0 := _u0 - o
	var a1 := _u1 + o
	var b0 := _v0 - o
	var b1 := _v1 + o
	var su := a1 - a0
	var sv := b1 - b0
	var top := h + _roof_rise(steep)
	var vm := (b0 + b1) / 2.0
	var um := (a0 + a1) / 2.0
	var r0: Vector3
	var r1: Vector3
	if steep > 1.5:
		r0 = Vector3(um, vm, top)
		r1 = r0
	elif su >= sv:
		r0 = Vector3(a0 + sv / 2.0, vm, top)
		r1 = Vector3(a1 - sv / 2.0, vm, top)
	else:
		r0 = Vector3(um, b0 + su / 2.0, top)
		r1 = Vector3(um, b1 - su / 2.0, top)
	var e00 := Vector3(a0, b0, h)
	var e10 := Vector3(a1, b0, h)
	var e11 := Vector3(a1, b1, h)
	var e01 := Vector3(a0, b1, h)
	if su >= sv:
		_textured([e00, e10, r1, r0], tex, shade.darkened(0.15))
		_textured([e00, r0, e01], tex, shade.darkened(0.1))
		_textured([e10, e11, r1], _roof_b, lit)
		_textured([e01, e11, r1, r0], tex, lit)
	else:
		_textured([e00, e01, r1, r0], tex, shade.darkened(0.15))
		_textured([e00, e10, r0], tex, shade.darkened(0.1))
		_textured([e01, e11, r1], tex, lit)
		_textured([e10, e11, r1, r0], _roof_b, lit)
	_eave(e01, e11)
	_eave(e11, e10)
	if steep <= 1.5:
		_cap(r0, r1)
		if su >= sv:
			_cap(e01, r0)
			_cap(e11, r1)
			_cap(e10, r1)
		else:
			_cap(e01, r1)
			_cap(e11, r1)
			_cap(e10, r0)
		if bool(info.get("dormers", true)) and int(info.get("stories", 1)) >= 1 and su >= sv and String(info.get("id", "")) != "tower":
			_dormers(h, top, a0 + 1.5, a1 - 1.5, vm, b1)
	if steep > 1.5:
		draw_line(_p(r0.x, r0.y, r0.z), _p(r0.x, r0.y, r0.z + 26), Color("d9b44a"), 2.0)  # finial
	elif bool(info.get("chimney", false)):
		_chimney(a1 - su * 0.28, vm, h + _roof_rise(steep) * 0.55)


## Gable roof: the ridge along the longer side, triangular wall ends.
func _gable_roof(tex: Texture2D, walls: Texture2D, h: float, lit: Color, shade: Color, grow: float) -> void:
	var o := 0.25 + grow
	var w0 := _u0 - grow
	var w1 := _u1 + grow
	var x0 := _v0 - grow
	var x1 := _v1 + grow
	var su := w1 - w0
	var sv := x1 - x0
	var top := h + _roof_rise(1.15)
	if su >= sv:
		var vm := (x0 + x1) / 2.0
		var r0 := Vector3(w0 - 0.1, vm, top)
		var r1 := Vector3(w1 + 0.1, vm, top)
		# Gable end wall on the right (u = w1), then the slopes.
		_wall_face([Vector3(w1, x1, h), Vector3(w1, x0, h), Vector3(w1, vm, top)], walls, shade, false)
		_textured([Vector3(w0 - 0.1, x0 - o, h - 6), Vector3(w1 + 0.1, x0 - o, h - 6), r1, r0], tex, shade.darkened(0.15))
		_textured([Vector3(w0 - 0.1, x1 + o, h - 6), Vector3(w1 + 0.1, x1 + o, h - 6), r1, r0], tex, lit)
		_textured([Vector3(w1 + 0.1, x1 + o, h - 6), Vector3(w1 + 0.1, x0 - o, h - 6), r1], _roof_b, lit, false)
		_eave(Vector3(w0 - 0.1, x1 + o, h - 6), Vector3(w1 + 0.1, x1 + o, h - 6))
		_eave(Vector3(w1 + 0.1, x1 + o, h - 6), Vector3(w1 + 0.1, x0 - o, h - 6))
		_rake(Vector3(w1 + 0.1, x1 + o, h - 6), r1)
		_rake(Vector3(w1 + 0.1, x0 - o, h - 6), r1)
		_cap(r0, r1)
		if bool(info.get("dormers", true)) and su >= 6.0:
			_dormers(h, top, w0 + 1.5, w1 - 1.5, vm, x1 + o)
		draw_line(_p(r0.x, r0.y, r0.z), _p(r1.x, r1.y, r1.z), Color(1, 1, 1, 0.3), 2.0)
		if bool(info.get("chimney", false)):
			_chimney(w1 - su * 0.25, vm - 0.3, top - 18)
	else:
		var um := (w0 + w1) / 2.0
		var r0 := Vector3(um, x0 - 0.1, top)
		var r1 := Vector3(um, x1 + 0.1, top)
		# Gable end wall at the front (v = x1), lit.
		_textured([Vector3(w0 - o, x0 - 0.1, h - 6), Vector3(w0 - o, x1 + 0.1, h - 6), r1, r0], tex, shade.darkened(0.15))
		_wall_face([Vector3(w0, x1, h), Vector3(w1, x1, h), Vector3(um, x1, top)], walls, lit, true)
		_textured([Vector3(w1 + o, x0 - 0.1, h - 6), Vector3(w1 + o, x1 + 0.1, h - 6), r1, r0], _roof_b, lit)
		_eave(Vector3(w1 + o, x0 - 0.1, h - 6), Vector3(w1 + o, x1 + 0.1, h - 6))
		_rake(Vector3(w0 - o, x1 + 0.1, h - 6), r1)
		_rake(Vector3(w1 + o, x1 + 0.1, h - 6), r1)
		_cap(r0, r1)
		draw_line(_p(r0.x, r0.y, r0.z), _p(r1.x, r1.y, r1.z), Color(1, 1, 1, 0.3), 2.0)
		# A small round window in the gable.
		draw_circle(_p(um, x1, h + (top - h) * 0.4), 6.0, Color("27384f"))
		if bool(info.get("chimney", false)):
			_chimney(um + 0.3, x0 + sv * 0.25, top - 18)


## Flat roof behind a crenellated parapet.
func _flat_roof(walls: Texture2D, h: float, lit: Color, shade: Color) -> void:
	var p := 18.0
	_textured([Vector3(_u0, _v0, h), Vector3(_u1, _v0, h), Vector3(_u1, _v1, h), Vector3(_u0, _v1, h)], _texture("slate"), Color(0.5, 0.5, 0.55))
	_walls(walls, lit, shade, h, h + p * 0.5, 0.0)
	# Merlons along the two front edges.
	var u := _u0
	while u < _u1 - 0.2:
		_wall_face([Vector3(u, _v1, h + p * 0.5), Vector3(u + 0.45, _v1, h + p * 0.5), Vector3(u + 0.45, _v1, h + p), Vector3(u, _v1, h + p)], walls, lit, true)
		u += 0.9
	var v := _v0
	while v < _v1 - 0.2:
		_wall_face([Vector3(_u1, v + 0.45, h + p * 0.5), Vector3(_u1, v, h + p * 0.5), Vector3(_u1, v, h + p), Vector3(_u1, v + 0.45, h + p)], walls, shade, false)
		v += 0.9


## A square tower at the far-right corner, taller than the building.
func _tower(walls: Texture2D, roof: Texture2D, lit: Color, shade: Color, style: String) -> void:
	var cap := "flat" if style == "flat" else String(info.get("roof", "red"))
	if _blit("tower_%d_%s" % [clampi(int(info.get("stories", 1)), 1, 2), cap], _p(_u1 - 0.4, _v0 + 0.4, 0.0)):
		return
	var s := 1.5
	var u1 := _u1 + 0.35
	var u0 := u1 - s
	var v0 := _v0 - 0.35
	var v1 := v0 + s
	var th := _wall_h + STORY_HEIGHT * 0.9
	_wall_face([Vector3(u0, v1, 0), Vector3(u1, v1, 0), Vector3(u1, v1, th), Vector3(u0, v1, th)], walls, lit.darkened(0.04), true)
	_wall_face([Vector3(u1, v1, 0), Vector3(u1, v0, 0), Vector3(u1, v0, th), Vector3(u1, v1, th)], walls, shade, false)
	# Arrow slits.
	for z in [th * 0.45, th * 0.75]:
		draw_line(_p(u0 + s / 2.0, v1, z), _p(u0 + s / 2.0, v1, z + 16), Color("1a1410"), 3.0)
	if style == "flat":
		_textured([Vector3(u0, v0, th), Vector3(u1, v0, th), Vector3(u1, v1, th), Vector3(u0, v1, th)], _texture("slate"), Color(0.45, 0.45, 0.5))
		var u := u0
		while u < u1 - 0.1:
			_wall_face([Vector3(u, v1, th), Vector3(u + 0.35, v1, th), Vector3(u + 0.35, v1, th + 14), Vector3(u, v1, th + 14)], walls, lit, true)
			u += 0.7
	else:
		var o := 0.2
		var apex := Vector3((u0 + u1) / 2.0, (v0 + v1) / 2.0, th + s * 46.0)
		_textured([Vector3(u0 - o, v0 - o, th), Vector3(u1 + o, v0 - o, th), apex], roof, shade.darkened(0.15))
		_textured([Vector3(u0 - o, v1 + o, th), Vector3(u1 + o, v1 + o, th), apex], roof, lit)
		_textured([Vector3(u1 + o, v1 + o, th), Vector3(u1 + o, v0 - o, th), apex], _roof_b, lit)
		draw_line(_p(apex.x, apex.y, apex.z), _p(apex.x, apex.y, apex.z + 18), Color("d9b44a"), 2.0)


func _chimney(cu: float, cv: float, cz: float) -> void:
	if _blit("chimney", _p(cu, cv, cz - 12.0)):
		return
	var w := 0.22
	var hgt := 34.0
	_poly(PackedVector2Array([_p(cu - w, cv + w, cz), _p(cu + w, cv + w, cz), _p(cu + w, cv + w, cz + hgt), _p(cu - w, cv + w, cz + hgt)]), Color("7c6f66"))
	_poly(PackedVector2Array([_p(cu + w, cv + w, cz), _p(cu + w, cv - w, cz), _p(cu + w, cv - w, cz + hgt), _p(cu + w, cv + w, cz + hgt)]), Color("5a504a"))
	_poly(PackedVector2Array([_p(cu - w, cv - w, cz + hgt), _p(cu + w, cv - w, cz + hgt), _p(cu + w, cv + w, cz + hgt), _p(cu - w, cv + w, cz + hgt)]), Color("2a2420"))


## Hanging sign by the door with a simple icon for the trade.
func _sign(h: float) -> void:
	var mount: Vector2
	if _door_side() == "+x":
		mount = _p(_u1, clampf(_door_v() - 1.0, _v0 + 0.3, _v1 - 0.2), minf(h - 6.0, DOOR_H + 14.0))
	else:
		mount = _p(clampf(_door_u() + 1.0, _u0 + 0.3, _u1 - 0.2), _v1, minf(h - 6.0, DOOR_H + 14.0))
	var arm_end := mount + Vector2(-16, 8)
	draw_line(mount, arm_end, Color("2a2a2a"), 3.0)
	var board := Rect2(arm_end + Vector2(-14, 3), Vector2(28, 20))
	draw_line(arm_end, board.position + Vector2(4, 0), Color("2a2a2a"), 1.5)
	draw_line(arm_end, board.position + Vector2(24, 0), Color("2a2a2a"), 1.5)
	draw_rect(board, Color("8a5a2b"))
	draw_rect(board, Color("3d2614"), false, 1.5)
	var c := board.get_center()
	var ink := Color("f0e2b6")
	draw_set_transform(c, 0.0, Vector2(1.5, 1.5))
	c = Vector2.ZERO
	match String(info["sign"]):
		"coin":
			draw_circle(c, 4.0, Color("e7c14c"))
			draw_circle(c, 2.0, Color("b38e22"))
		"bag":
			draw_circle(c + Vector2(0, 1), 4.0, ink)
			draw_line(c + Vector2(-2, -4), c + Vector2(2, -4), ink, 2.0)
		"mug":
			draw_rect(Rect2(c + Vector2(-4, -3), Vector2(7, 8)), Color("c9a24a"))
			draw_rect(Rect2(c + Vector2(-4, -5), Vector2(7, 3)), Color("f4f0e0"))
			draw_arc(c + Vector2(4, 1), 3.0, -PI / 2.0, PI / 2.0, 8, Color("c9a24a"), 1.5)
		"bread":
			draw_rect(Rect2(c - Vector2(5, 2.5), Vector2(10, 5)), Color("e3b36b"))
			draw_line(c + Vector2(-3, -2), c + Vector2(-1, 2), Color("8a5a2b"), 1.0)
			draw_line(c + Vector2(1, -2), c + Vector2(3, 2), Color("8a5a2b"), 1.0)
		"anvil":
			draw_rect(Rect2(c + Vector2(-5, -3), Vector2(10, 3)), Color("2e2e33"))
			draw_rect(Rect2(c + Vector2(-2, 0), Vector2(4, 2)), Color("2e2e33"))
			draw_rect(Rect2(c + Vector2(-4, 2), Vector2(8, 2)), Color("2e2e33"))
		"saw":
			draw_rect(Rect2(c + Vector2(-5, -2), Vector2(9, 4)), Color("c9ccd6"))
			draw_rect(Rect2(c + Vector2(3, -3), Vector2(3, 6)), Color("5b3a1c"))
		"spool":
			draw_rect(Rect2(c + Vector2(-3, -4), Vector2(6, 8)), Color("c64d4d"))
			draw_line(c + Vector2(-4, -4), c + Vector2(4, -4), ink, 1.5)
			draw_line(c + Vector2(-4, 4), c + Vector2(4, 4), ink, 1.5)
		"cross":
			draw_rect(Rect2(c + Vector2(-1.5, -4.5), Vector2(3, 9)), Color("e8e8e8"))
			draw_rect(Rect2(c + Vector2(-4.5, -1.5), Vector2(9, 3)), Color("e8e8e8"))
		"sword":
			draw_line(c + Vector2(-4, 4), c + Vector2(4, -4), Color("d8dbe3"), 2.0)
			draw_line(c + Vector2(-4, 0), c + Vector2(0, 4), Color("d9b44a"), 2.0)
		"star":
			var pts := PackedVector2Array()
			for i in 10:
				var r := 5.0 if i % 2 == 0 else 2.2
				var a := -PI / 2 + i * PI / 5
				pts.append(c + Vector2(cos(a), sin(a)) * r)
			_poly(pts, Color("9fc2ff"))
		"home":
			_poly(PackedVector2Array([c + Vector2(-5, 0), c + Vector2(0, -5), c + Vector2(5, 0)]), Color("c64d4d"))
			draw_rect(Rect2(c + Vector2(-3.5, 0), Vector2(7, 5)), ink)
			draw_rect(Rect2(c + Vector2(-1, 2), Vector2(2, 3)), Color("5b3a1c"))
		"bow":
			draw_arc(c + Vector2(2, 0), 5.0, PI * 0.6, PI * 1.4, 10, ink, 1.5)
			draw_line(c + Vector2(-2, -4), c + Vector2(-2, 4), ink, 1.0)
	draw_set_transform(Vector2.ZERO)


## The building's name above it, with a dark outline for readability.
func _label(height: float, ci: CanvasItem = null, off := Vector2.ZERO) -> void:
	if String(info.get("sign", "")) == "" and not _cut_away():
		return
	if ci == null:
		ci = self
	var font := ThemeDB.fallback_font
	var text := String(info["name"])
	var size := 15
	var top := _p((_u0 + _u1) / 2.0, (_v0 + _v1) / 2.0, height)
	var w := font.get_string_size(text, HORIZONTAL_ALIGNMENT_LEFT, -1, size).x
	var pos := top - Vector2(w / 2.0, 0) + off
	ci.draw_string_outline(font, pos, text, HORIZONTAL_ALIGNMENT_LEFT, -1, size, 4, Color(0, 0, 0, 0.8))
	ci.draw_string(font, pos, text, HORIZONTAL_ALIGNMENT_LEFT, -1, size, Color("f3e3b5"))


# --- Materials ----------------------------------------------------------------

static func _texture(mat_name: String) -> Texture2D:
	if _textures.has(mat_name):
		return _textures[mat_name]
	# Pre-rendered materials (tools/blender/render_materials.py) when present.
	var rendered := "res://assets/rendered/materials/%s.png" % mat_name
	if ResourceLoader.exists(rendered):
		_textures[mat_name] = load(rendered) as Texture2D
		return _textures[mat_name]
	var img := Image.create(TEX, TEX, false, Image.FORMAT_RGBA8)
	var rng := RandomNumberGenerator.new()
	rng.seed = hash(mat_name)
	match mat_name:
		"stone":
			_noise_fill(img, Color("8c8a83"), 0.08, rng)
		"plaster":
			_noise_fill(img, Color("d8ccb0"), 0.05, rng)
		"wood":
			_noise_fill(img, Color("8a6038"), 0.08, rng)
		"red":
			_noise_fill(img, Color("a64a32"), 0.06, rng)
		"slate":
			_noise_fill(img, Color("4f5966"), 0.06, rng)
		"blue":
			_noise_fill(img, Color("3e5f96"), 0.06, rng)
		"thatch":
			_noise_fill(img, Color("b8964f"), 0.12, rng)
		_:
			_noise_fill(img, Color("999999"), 0.05, rng)
	var tex := ImageTexture.create_from_image(img)
	_textures[mat_name] = tex
	return tex


static func _noise_fill(img: Image, base: Color, amount: float, rng: RandomNumberGenerator) -> void:
	for y in TEX:
		for x in TEX:
			img.set_pixel(x, y, base.lightened(rng.randf_range(-amount, amount)) if rng.randf() < 0.5 else base.darkened(rng.randf_range(0.0, amount)))


## draw_colored_polygon, skipping shapes that collapse to a line on screen (a roof face
## seen edge-on, for instance), which can't be filled.
func _poly(pts: PackedVector2Array, col: Color, uvs := PackedVector2Array(), tex: Texture2D = null) -> void:
	if Geometry2D.triangulate_polygon(pts).is_empty():
		if OS.is_debug_build() and _reported < 3:
			_reported += 1
			print("Building %s (%s): skipped flat polygon %s" % [info.get("id", "?"), info.get("roof_style", "?"), pts])
		return
	draw_colored_polygon(pts, col, uvs, tex)


## World pixels one repeat of a material covers: the voxel materials are drawn at twice
## the world's resolution (128 px per 64 world px).
static func _span(tex: Texture2D) -> float:
	return tex.get_width() / (2.0 if tex.get_width() >= 128 else 1.0)


## The voxel roof texture for a slope facing front-left ("a") or front-right ("b")
## (tools/blender/render_roofs.py); the flat material when it isn't there.
var _roof_b: Texture2D


static func _roof_texture(roof_name: String, side: String) -> Texture2D:
	var key := "roof_%s_%s" % [roof_name, side]
	if _textures.has(key):
		return _textures[key]
	var path := "res://assets/rendered/materials/%s.png" % key
	var tex: Texture2D = load(path) if ResourceLoader.exists(path) else _texture(roof_name)
	_textures[key] = tex
	return tex


# --- Roof trim: eaves with a thick lip, ridge and hip caps, pale rake boards ----------------------
# (the approved voxel buildings have chunky overhanging eaves, capped ridges and white-washed
# gable edges that flat textured slopes lack).

const ROOF_TRIM := {
	"red": [Color("6e2a1c"), Color("b25a3e")], "blue": [Color("1e3052"), Color("4a6aa0")],
	"slate": [Color("2a2e34"), Color("5a626c")], "thatch": [Color("6a5430"), Color("b49a58")],
}


func _trim_colors() -> Array:
	return ROOF_TRIM.get(String(info.get("roof", "red")), ROOF_TRIM["red"])


## A thick lip under an eave running from a to b.
func _eave(a: Vector3, b: Vector3) -> void:
	var pa := _p(a.x, a.y, a.z)
	var pb := _p(b.x, b.y, b.z)
	var c: Color = _trim_colors()[0]
	_poly(PackedVector2Array([pa, pb, pb + Vector2(0, 7), pa + Vector2(0, 7)]), c)
	draw_line(pa, pb, (_trim_colors()[1] as Color).darkened(0.1), 2.0)
	draw_line(pa + Vector2(0, 7), pb + Vector2(0, 7), c.darkened(0.45), 1.5)


## A ridge or hip cap along a to b.
func _cap(a: Vector3, b: Vector3) -> void:
	var pa := _p(a.x, a.y, a.z)
	var pb := _p(b.x, b.y, b.z)
	var c: Color = _trim_colors()[1]
	draw_line(pa + Vector2(0, 1.5), pb + Vector2(0, 1.5), (_trim_colors()[0] as Color).darkened(0.2), 5.0)
	draw_line(pa, pb, c, 3.5)


## A pale board along a gable's sloping edge.
func _rake(a: Vector3, b: Vector3) -> void:
	var pa := _p(a.x, a.y, a.z)
	var pb := _p(b.x, b.y, b.z)
	draw_line(pa + Vector2(0, 1.5), pb + Vector2(0, 1.5), Color("6e5a40"), 5.0)
	draw_line(pa, pb, Color("e0d4b8"), 3.5)


## A dormer window on the front slope (the voxel dormer pieces of the kit).
func _dormers(h: float, top: float, a0: float, a1: float, vm: float, v_eave: float) -> void:
	var name := "dormer_%s" % String(info.get("roof", "red"))
	if PropArt.sprite_for(name).is_empty() or a1 - a0 < 6.0:
		return
	var n := clampi(int((a1 - a0) / 4.5), 1, 3)
	var t := 0.5  # how far up the slope
	var v := v_eave + (vm - v_eave) * t
	var z := (h - 6.0) + (top - (h - 6.0)) * t
	for i in n:
		var u := a0 + (a1 - a0) * (i + 0.5) / n
		if bool(info.get("chimney", false)) and u > a1 - (a1 - a0) * 0.35 and u < a1 - (a1 - a0) * 0.1:
			continue
		_blit(name, _p(u, v, z))


# --- Whole voxel roofs (tools/blender/render_roof_sprites.py) ------------------------------------

const PX_Z := 39.19  # screen pixels per unit of height
const ROOF_STYLES := ["gable", "hip", "jetty"]


## The pitch the roof sprites were rendered with: rise in pixels for a footprint (matches render_roof_sprites.py).
static func roof_rise_px(w: int, d: int) -> float:
	return clampf(0.5 * minf(float(w), float(d)), 2.0, 3.4) * PX_Z


## Name of the roof sprite for this building, or "" when there is none (then the roof is drawn in code).
func _roof_sprite(style: String, stories: int) -> String:
	if not ROOF_STYLES.has(style):
		return ""
	var rect: Rect2i = info["rect"]
	var kind := String(info.get("roof", "red"))
	var chimney := bool(info.get("chimney", false))
	for c in [chimney, not chimney]:
		var key := "roof_%dx%d_%s_%s_%d%s" % [rect.size.x, rect.size.y, kind, style, stories, "c" if c else ""]
		if not PropArt.sprite_for(key).is_empty():
			return key
	return ""


func _draw_roof_sprite(sprite_name: String, style: String, walls: Texture2D, h: float, lit: Color, shade: Color) -> void:
	var rect: Rect2i = info["rect"]
	var top := h + roof_rise_px(rect.size.x, rect.size.y) + (0.0 if style != "jetty" else 6.0)
	if style != "hip":  # the gable's end wall: the sprite is only the roof
		if _u1 - _u0 >= _v1 - _v0:
			var vm := (_v0 + _v1) / 2.0
			_wall_face([Vector3(_u1, _v1, h), Vector3(_u1, _v0, h), Vector3(_u1, vm, top)], walls, shade, false)
		else:
			var um := (_u0 + _u1) / 2.0
			_wall_face([Vector3(_u0, _v1, h), Vector3(_u1, _v1, h), Vector3(um, _v1, top)], walls, lit, true)
	_blit(sprite_name, _p(0.0, 0.0, 0.0))
