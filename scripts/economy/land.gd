class_name Land
extends RefCounted
## The hero's land (owner 2026-12-20): a house stands only on a plot of land the hero has bought outside the city
## limits, never in the city. The plot is fully fenced in wood: the fence runs along its border cells (they block, and
## are drawn as PropArt "plot_fence" pieces) with one gate ("plot_gate") in the +y side, in front of the house door.
## The first plot holds a Log Cabin; more land is bought a strip at a time, and the fence moves out to enclose it
## (data/land.json). `hero.land` = {rect: Rect2i (the fence included), paid: int (gold paid for land and fence)};
## {} = no land yet. The fence's cells are world structures (saved with the world); the drawn pieces are remade on load.

const DATA_PATH := "res://data/land.json"
const SIDES: Array[Vector2i] = [Vector2i(1, 0), Vector2i(-1, 0), Vector2i(0, 1), Vector2i(0, -1)]

static var _data: Dictionary = {}
## The fence cells laid last (one hero per game): TerrainArt draws their ground as grass, not as a building's earth.
static var _fence: Dictionary = {}


## True on a cell of the hero's wood fence (TerrainArt: grass under the rails).
static func fence_at(cell: Vector2i) -> bool:
	return _fence.has(cell)


static func data() -> Dictionary:
	if _data.is_empty():
		_data = GameData.load_json(DATA_PATH)
	return _data


static func _vec(key: String, fallback: Vector2i) -> Vector2i:
	var a: Array = data().get(key, [fallback.x, fallback.y])
	return Vector2i(int(a[0]), int(a[1]))


static func start_size() -> Vector2i:
	return _vec("start_size", Vector2i(13, 13))


static func max_size() -> Vector2i:
	return _vec("max_size", Vector2i(40, 40))


static func margin() -> int:
	return int(data().get("house_margin", 3))


static func step() -> int:
	return maxi(1, int(data().get("expand_step", 2)))


static func first_deed() -> String:
	return String(data().get("first_deed", "deed_log_cabin"))


static func has_land(hero: Hero) -> bool:
	return not hero.land.is_empty()


static func rect_of(hero: Hero) -> Rect2i:
	return hero.land.get("rect", Rect2i()) if not hero.land.is_empty() else Rect2i()


# --- Fitting a house -------------------------------------------------------------------------

## The land (fence included) a house of `size` needs: the house, house_margin clear cells round it, and the fence.
static func needed(size: Vector2i) -> Vector2i:
	return size + Vector2i.ONE * 2 * (1 + margin())


static func fits(land: Rect2i, size: Vector2i) -> bool:
	var n := needed(size)
	return land.size.x >= n.x and land.size.y >= n.y


## Where a house of `size` stands on `land`: centred across, at the back (house_margin clear cells from the back
## fence), so the front yard runs down to the gate.
static func house_rect(land: Rect2i, size: Vector2i) -> Rect2i:
	return Rect2i(Vector2i(land.position.x + (land.size.x - size.x) / 2, land.position.y + 1 + margin()), size)


## The size of a first plot for a house of `size`: start_size, or more when the house needs it.
static func first_size(size: Vector2i) -> Vector2i:
	return start_size().max(needed(size))


# --- Prices ------------------------------------------------------------------------------------

## Gold a cell of land costs at `at`: price_per_cell next to the city, falling to far_share of it farther out.
static func cell_price(gen: WorldGenerator, at: Vector2i) -> float:
	var cfg := data()
	var base := float(cfg.get("price_per_cell", 2.0))
	if gen == null or gen.town == null:
		return base
	var edge := maxf(gen.town.clearing.size.x, gen.town.clearing.size.y) / 2.0
	var d := Vector2(at - gen.town.bounds.get_center()).length() - edge
	var near := float(cfg.get("near_distance", 30))
	var far := maxf(near + 1.0, float(cfg.get("far_distance", 200)))
	var t := clampf((d - near) / (far - near), 0.0, 1.0)
	return base * lerpf(1.0, float(cfg.get("far_share", 0.4)), t)


static func _round(gold: float) -> int:
	var r := maxi(1, int(data().get("round", 10)))
	return maxi(r, roundi(gold / r) * r)


static func fence_cells(r: Rect2i) -> Array[Vector2i]:
	var out: Array[Vector2i] = []
	if not r.has_area():
		return out
	for x in range(r.position.x, r.end.x):
		out.append(Vector2i(x, r.position.y))
		if r.size.y > 1:
			out.append(Vector2i(x, r.end.y - 1))
	for y in range(r.position.y + 1, r.end.y - 1):
		out.append(Vector2i(r.position.x, y))
		if r.size.x > 1:
			out.append(Vector2i(r.end.x - 1, y))
	return out


static func _on_border(r: Rect2i, c: Vector2i) -> bool:
	return r.has_point(c) and (c.x == r.position.x or c.x == r.end.x - 1 or c.y == r.position.y or c.y == r.end.y - 1)


## Gold for `land` when `old` is what the hero already owns (Rect2i(): a first plot): the new cells at cell_price,
## plus fence_per_cell for each new fence cell.
static func price(gen: WorldGenerator, land: Rect2i, old: Rect2i = Rect2i()) -> int:
	var cells := land.get_area() - (old.get_area() if old.has_area() else 0)
	var fence := 0
	for c in fence_cells(land):
		if not (old.has_area() and _on_border(old, c)):
			fence += 1
	return _round(cell_price(gen, land.get_center()) * cells + float(data().get("fence_per_cell", 3)) * fence)


## Gold to keep back for land before buying deed `size` (a rough guess, at the nearest price): a first plot when the
## hero has none, the strips a bigger house needs when the land is too small, else 0.
static func reserve(hero: Hero, size: Vector2i) -> int:
	var gen := hero.world().generator if hero.world() != null else null
	if not has_land(hero):
		var s := first_size(size)
		var fence := 2 * (s.x + s.y) - 4
		return _round(float(data().get("price_per_cell", 2.0)) * s.x * s.y + float(data().get("fence_per_cell", 3)) * fence)
	var land := rect_of(hero)
	if fits(land, size):
		return 0
	var grown := grow_for(hero, size)
	if grown.has_area():
		return price(gen, grown, land)
	var n := needed(size).max(land.size)
	return price(gen, Rect2i(land.position, n), land)


# --- Finding and growing ------------------------------------------------------------------------

## A first plot of land for a house of `size`: open ground outside the city (Housing.find_plot, so personality
## picks how far out). Rect2i() if none.
static func find_new(hero: Hero, size: Vector2i) -> Rect2i:
	var gen := hero.world().generator
	var keep_off_sand := func(r: Rect2i) -> bool: return _sand_share(gen, r) <= float(data().get("max_sand_share", 0.25))
	var r := Housing.find_plot(hero, first_size(size), Rect2i(), keep_off_sand)
	return r if r.has_area() else Housing.find_plot(hero, first_size(size))  # (all sand round here: take what there is)


## The share of `r` that is sand outside the desert (a beach or a river bank): a farm plot belongs on grass.
static func _sand_share(gen: WorldGenerator, r: Rect2i) -> float:
	if gen.biome_at(r.get_center()) == WorldGenerator.Biome.DESERT:
		return 0.0
	var n := 0
	for y in range(r.position.y, r.end.y):
		for x in range(r.position.x, r.end.x):
			if gen.tile_at(Vector2i(x, y)) == WorldGenerator.Tile.SAND:
				n += 1
	return float(n) / maxf(1.0, r.get_area())


## `land` with one more strip of land on side `dir`, or Rect2i() when that ground can't be had (it must be open land
## by Housing.plot_ok; `owned` is the hero's land, whose cells are fine) or the plot would pass max_size.
static func grown(gen: WorldGenerator, land: Rect2i, dir: Vector2i, owned: Rect2i) -> Rect2i:
	var s := step()
	var r := land
	if dir.x > 0:
		r.size.x += s
	elif dir.x < 0:
		r.position.x -= s
		r.size.x += s
	elif dir.y > 0:
		r.size.y += s
	else:
		r.position.y -= s
		r.size.y += s
	var cap := max_size()
	if r.size.x > cap.x or r.size.y > cap.y:
		return Rect2i()
	return r if Housing.plot_ok(gen, r, owned) else Rect2i()


## The smallest growth of the hero's land that holds a house of `size`, strip by strip (wider first where it needs
## width, deeper where it needs depth, each way tried both sides). Rect2i() if the land around is not free.
static func grow_for(hero: Hero, size: Vector2i) -> Rect2i:
	var owned := rect_of(hero)
	if not owned.has_area():
		return Rect2i()
	var gen := hero.world().generator
	var need := needed(size)
	var r := owned
	for _i in 60:
		if fits(r, size):
			return r
		var dirs: Array[Vector2i] = []
		if r.size.x < need.x:
			dirs.append_array([Vector2i(1, 0), Vector2i(-1, 0)])
		if r.size.y < need.y:
			dirs.append_array([Vector2i(0, -1), Vector2i(0, 1)])
		var nxt := Rect2i()
		for d in dirs:
			nxt = grown(gen, r, d, owned)
			if nxt.has_area():
				break
		if not nxt.has_area():
			return Rect2i()
		r = nxt
	return Rect2i()


## One more strip of land for the hero (the Home tab's "Buy more land"): the shorter side grows first, toward open
## ground. Rect2i() if no side can grow.
static func grow_once(hero: Hero) -> Rect2i:
	var owned := rect_of(hero)
	if not owned.has_area():
		return Rect2i()
	var gen := hero.world().generator
	var order: Array[Vector2i] = [Vector2i(1, 0), Vector2i(-1, 0), Vector2i(0, -1), Vector2i(0, 1)]
	if owned.size.y < owned.size.x:
		order = [Vector2i(0, -1), Vector2i(0, 1), Vector2i(1, 0), Vector2i(-1, 0)]
	for d in order:
		var r := grown(gen, owned, d, owned)
		if r.has_area():
			return r
	return Rect2i()


## True if `land` can still be had: the hero's own land, or open ground (grown from the hero's own).
static func land_ok(hero: Hero, land: Rect2i) -> bool:
	var owned := rect_of(hero)
	if owned.has_area() and owned == land:
		return true
	if owned.has_area() and not land.encloses(owned):
		return false  # (land is only ever added to)
	return Housing.plot_ok(hero.world().generator, land, owned)


# --- Buying ---------------------------------------------------------------------------------------

## Gold the hero would pay to own `land` (0 when it already does).
static func cost(hero: Hero, land: Rect2i) -> int:
	var owned := rect_of(hero)
	if owned == land:
		return 0
	return price(hero.world().generator, land, owned)


## Buys `land` (a first plot, or the hero's land grown) and fences it in. With `free`, nothing is paid (save
## migration, dev options). False if the hero can't pay.
static func buy(hero: Hero, land: Rect2i, free: bool = false) -> bool:
	var owned := rect_of(hero)
	if owned == land:
		return true
	var gold := 0 if free else cost(hero, land)
	if not Economy.pay(hero, gold):
		return false
	var world := hero.world()
	var gen := world.generator
	hero.land = {"rect": land, "paid": int(hero.land.get("paid", 0)) + gold}
	# Trees on the new land are cleared.
	var cleared: Array[Vector2i] = []
	for y in range(land.position.y, land.end.y):
		for x in range(land.position.x, land.end.x):
			var c := Vector2i(x, y)
			if owned.has_area() and owned.has_point(c) and not _on_border(owned, c):
				continue
			if gen.tile_at(c) == WorldGenerator.Tile.TREE or (owned.has_area() and _on_border(owned, c) and int(gen.structures.get(c, -1)) == WorldGenerator.Tile.BUILDING):
				cleared.append(c)  # (and the old fence, where the land grew past it)
	world.set_structure_cells(cleared, WorldGenerator.Tile.GRASS)
	if owned.has_area():
		gen.safe_rects.erase(owned)
	gen.safe_rects.append(land)
	lay_fence(hero)
	world.reveal_rect(land.grow(2))
	if not free:
		var size := "%d×%d" % [land.size.x, land.size.y]
		if owned.has_area():
			hero.stats["land_grown"] = int(hero.stats.get("land_grown", 0)) + 1
			hero.say("land_grown", {"price": gold, "size": size})
		else:
			hero.stats["land_bought"] = int(hero.stats.get("land_bought", 0)) + 1
			hero.say("land_bought", {"price": gold, "size": size, "biome": WorldGenerator.BIOME_NAMES[gen.biome_at(land.get_center())]})
	return true


# --- The fence ------------------------------------------------------------------------------------

## The gate: in the front (+y) fence, in line with the house door (the middle when there is no house yet).
static func gate(hero: Hero) -> Vector2i:
	var r := rect_of(hero)
	var x := r.position.x + r.size.x / 2
	if hero.house != null and r.encloses(hero.house.rect) and hero.house.side == "+y":
		x = hero.house.door().x
	return Vector2i(x, r.end.y - 1)


## Ground that blocks by itself (water, rock): no fence goes there.
static func _natural_wall(gen: WorldGenerator, c: Vector2i) -> bool:
	if int(gen.structures.get(c, -1)) == WorldGenerator.Tile.BUILDING:
		return false
	var t := gen.tile_at(c)
	return t in [WorldGenerator.Tile.WATER, WorldGenerator.Tile.ROCK, WorldGenerator.Tile.OUTCROP, WorldGenerator.Tile.VOID, WorldGenerator.Tile.WALL]


## (Re)lays the fence round the hero's land: the border cells block, the gate cell is open, and the drawn pieces are
## remade. Safe to call any time (after buying land, building a house, loading).
static func lay_fence(hero: Hero) -> void:
	clear_props(hero)
	var r := rect_of(hero)
	if not r.has_area():
		_fence = {}
		if hero.world() != null:
			hero.world().generator.hero_lot = Rect2i()
		return
	var world := hero.world()
	var gen := world.generator
	# Only short grass on the hero's land (owner 2026-12-20): long grass is cut, and the carpet there drawn short.
	if gen.hero_lot != r:
		gen.hero_lot = r
		if gen.hills != null:
			gen.hills.forget()
			world.cells_changed.emit(r.grow(24))
	var cut: Array[Vector2i] = []
	for y in range(r.position.y, r.end.y):
		for x in range(r.position.x, r.end.x):
			if gen.tile_at(Vector2i(x, y)) == WorldGenerator.Tile.TALL_GRASS:
				cut.append(Vector2i(x, y))
	world.set_structure_cells(cut, WorldGenerator.Tile.GRASS)
	var g := gate(hero)
	var posts: Array[Vector2i] = []
	for c in fence_cells(r):
		if c == g:
			world.set_structure_cells([c] as Array[Vector2i], WorldGenerator.Tile.GRASS)
			continue
		if _natural_wall(gen, c):
			continue
		posts.append(c)
	_fence = {}
	for c in posts:
		_fence[c] = true
	world.set_structure_cells(posts, WorldGenerator.Tile.BUILDING)
	var fence := {}
	for c in posts:
		fence[c] = true
	var laid := Fences3D.plan(fence, Fences3D.WOOD, g)  # (the 3D view)
	fence[g] = true
	for c: Vector2i in fence:
		var links: Array[Vector2i] = []
		for d in SIDES:
			if fence.has(c + d):
				links.append(d)
		var prop := PropArt.new()
		prop.set_meta("links", links)
		prop.set_meta("pieces", laid.get(c, []))
		prop.setup(world, c, "plot_gate" if c == g else "plot_fence")
		world.add_child(prop)
		hero.land_props.append(prop)
	world.refresh_cells(r.grow(2), true)


static func clear_props(hero: Hero) -> void:
	for pr in hero.land_props:
		if is_instance_valid(pr):
			pr.queue_free()
	hero.land_props.clear()


# --- Saves ----------------------------------------------------------------------------------------

static func to_dict(hero: Hero) -> Dictionary:
	if hero.land.is_empty():
		return {}
	var r: Rect2i = hero.land["rect"]
	return {"rect": [r.position.x, r.position.y, r.size.x, r.size.y], "paid": int(hero.land.get("paid", 0))}


## Brings the land back from a save (its fence cells are already in the world's structures; this redraws them).
static func restore(hero: Hero, d: Dictionary) -> void:
	hero.land = {}
	if d.is_empty() or not d.has("rect"):
		return
	var a: Array = d["rect"]
	hero.land = {"rect": Rect2i(int(a[0]), int(a[1]), int(a[2]), int(a[3])), "paid": int(d.get("paid", 0))}
	if not hero.world().generator.safe_rects.has(hero.land["rect"]):
		hero.world().generator.safe_rects.append(hero.land["rect"])
	lay_fence(hero)


## A save from before land (VERSION 16), once the house is back: a house in the city moves out onto free land near
## the city (the city plot was paid for); a house in the wilds keeps its place and gets its land round it free; a
## city plot with no house is paid back. Returns {text: a log line ("" when nothing changed), moved_from: the rect the
## house stood on when it moved (else Rect2i())}.
static func migrate(hero: Hero) -> Dictionary:
	var gen := hero.world().generator
	var plot := hero.city_plot.duplicate()
	hero.city_plot = {}
	var h := hero.house
	if h == null:
		if not plot.is_empty():
			hero.bank_gold += int(plot.get("price", 0))
			return {"text": "The city no longer sells house plots: the %d gold paid for %s's is back in the bank." % [int(plot.get("price", 0)), hero.hero_name], "moved_from": Rect2i()}
		return {"text": "", "moved_from": Rect2i()}
	var in_city := (not plot.is_empty() and (plot["rect"] as Rect2i).encloses(h.rect)) or (gen.town != null and gen.town.clearing.grow(2).intersects(h.rect))
	if not in_city:
		var land := Rect2i(Vector2i(h.rect.position.x - (needed(h.rect.size).x - h.rect.size.x) / 2, h.rect.position.y - 1 - margin()), needed(h.rect.size))
		if house_rect(land, h.rect.size) != h.rect:
			land.position.x += h.rect.position.x - house_rect(land, h.rect.size).position.x
		buy(hero, land, true)
		Housing.sync_props(hero)
		return {"text": "%s's %s now stands on its own fenced plot of land, %d×%d." % [hero.hero_name, h.kind_name().to_lower(), land.size.x, land.size.y], "moved_from": Rect2i()}
	# Out of the city: the house moves onto free land, with everything in it.
	var deed := h.deed_id
	var keep := {"storage": h.storage.items.duplicate(), "furniture": h.furniture.duplicate(), "built_at": h.built_at}
	var size := h.rect.size
	var land := find_new(hero, size)
	if not land.has_area() and gen.town != null:
		land = Housing.find_plot_near(gen, first_size(size), gen.town.bounds.get_center() + Vector2i(0, gen.town.clearing.size.y / 2 + 40), 400)
	if not land.has_area():
		return {"text": "", "moved_from": Rect2i()}  # nowhere to go (never seen): the house stays where it stands
	var world := hero.world()
	var old_rect := h.rect
	world.clear_structure(h.rect)
	gen.safe_rects.erase(h.rect.grow(int(Housing.data().get("plot", {}).get("margin", 2))))
	if h.node != null and is_instance_valid(h.node):
		h.node.queue_free()
	for pr in h.props:
		if is_instance_valid(pr):
			pr.queue_free()
	hero.house = null
	buy(hero, land, true)
	hero.bag.add(deed, 1)
	var built := Housing.place(hero, deed, house_rect(land, size))
	built.built_at = float(keep["built_at"])
	built.furniture = keep["furniture"]
	built.storage.items = keep["storage"]
	built.storage.capacity = built.capacity()
	Housing.sync_props(hero)
	return {"text": "The city no longer has room for heroes' houses: %s's %s has moved out onto a fenced plot of land in the %s, given free, with everything in it." % [
		hero.hero_name, built.kind_name().to_lower(), WorldGenerator.BIOME_NAMES[gen.biome_at(land.get_center())]], "moved_from": old_rect}
