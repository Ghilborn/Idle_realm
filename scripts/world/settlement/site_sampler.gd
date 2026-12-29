class_name SiteSampler
extends RefCounted
## Builds a SettlementSite from the real world (roadmap 14.3): water and rock where the world
## generator puts them (the same rules as WorldGenerator.natural_tile, so water meets the
## settlement's edge seamlessly), and height levels where the land rises into a hill or a
## plateau. Tuned in data/settlements.json "site". Deterministic: everything comes from the
## world's noise, so the same seed always gives the same site.
##
## Levels: the height noise, smoothed (sampled every `coarse` cells and blended between), is
## measured against the site's low ground (a percentile of its land); every `level_step` it
## rises above that by more than `level_offset` is one level, up to `max_level`. The site's
## rim stays level 0 (the world beyond is flat): a cell may be at most one level per
## `edge_flat` cells in from the edge. Patches smaller than `min_patch` cells are levelled.

const DATA_PATH := "res://data/settlements.json"


## Settlements are all one level (layout version >= site.flat_from_version, owner 2026-12-08):
## no plateaus, stairs or ramps anywhere inside a city, town or village, and no raised motte.
static func flat_settlements() -> bool:
	var cfg: Dictionary = GameData.load_json(DATA_PATH).get("site", {})
	return BuildingShape.layout_version >= int(cfg.get("flat_from_version", 1 << 30))


## The site `size` cells across with its top-left cell at world cell `origin`. `ground_step` > 1
## reads water and rock only every that many cells (each block takes its corner's), which is
## plenty for laying a village out: its open ground shows the world's own land anyway.
static func sample(gen: WorldGenerator, origin: Vector2i, size: Vector2i, ground_step: int = 1) -> SettlementSite:
	var cfg: Dictionary = GameData.load_json(DATA_PATH).get("site", {})
	var site := SettlementSite.new(size)
	site.kind = "world"
	if BuildingShape.layout_version >= SettlementLayout.NEW_LOTS:
		site.desert = gen.biome_at(origin + size / 2) == WorldGenerator.Biome.DESERT
	var step := maxi(1, int(cfg.get("coarse", 4)))
	var gw := size.x / step + 2
	var gh := size.y / step + 2
	var coarse := PackedFloat32Array()
	coarse.resize(gw * gh)
	for gy in gh:
		for gx in gw:
			coarse[gy * gw + gx] = gen.raw_height(origin + Vector2i(gx * step, gy * step))
	# Water and rock, cell by cell; the smoothed height of every land cell.
	var smooth := PackedFloat32Array()
	smooth.resize(size.x * size.y)
	var land: Array[float] = []
	for y in size.y:
		var fy := float(y) / step
		var y0 := int(fy)
		var ty := fy - y0
		for x in size.x:
			var fx := float(x) / step
			var x0 := int(fx)
			var tx := fx - x0
			var a := lerpf(coarse[y0 * gw + x0], coarse[y0 * gw + x0 + 1], tx)
			var b := lerpf(coarse[(y0 + 1) * gw + x0], coarse[(y0 + 1) * gw + x0 + 1], tx)
			var h := lerpf(a, b, ty)
			var i := y * size.x + x
			smooth[i] = h
			var ground: int
			if ground_step <= 1 or (x % ground_step == 0 and y % ground_step == 0):
				ground = gen.natural_ground(origin + Vector2i(x, y))
			else:
				var j := (y - y % ground_step) * size.x + (x - x % ground_step)
				ground = WorldGenerator.Tile.WATER if site.water[j] == 1 else (WorldGenerator.Tile.ROCK if site.rock[j] == 1 else WorldGenerator.Tile.GRASS)
			site.water[i] = 1 if ground == WorldGenerator.Tile.WATER else 0
			site.rock[i] = 1 if ground == WorldGenerator.Tile.ROCK else 0
			if ground == WorldGenerator.Tile.GRASS and (x % 3 == 0 and y % 3 == 0):
				land.append(h)
	if BuildingShape.layout_version >= SettlementLayout.NEW_LOTS:
		for body: Array in loose_water(site.water, size):
			for i: int in body:
				site.water[i] = 0
	if land.is_empty():
		land.append(0.0)
	land.sort()
	var base := land[clampi(int(land.size() * float(cfg.get("level_base_pct", 0.25))), 0, land.size() - 1)]
	var offset := float(cfg.get("level_offset", 0.1))
	var lstep := maxf(0.01, float(cfg.get("level_step", 0.12)))
	var max_level := 0 if flat_settlements() else clampi(int(cfg.get("max_level", 2)), 0, 3)
	var edge_flat := maxi(1, int(cfg.get("edge_flat", 10)))
	for y in size.y:
		for x in size.x:
			var i := y * size.x + x
			if site.water[i] == 1:
				site.height[i] = 0
				continue
			if site.rock[i] == 1:
				site.height[i] = 3
				continue
			var lvl := floori((smooth[i] - base - offset) / lstep) + 1
			var edge := mini(mini(x, y), mini(size.x - 1 - x, size.y - 1 - y))
			site.height[i] = clampi(mini(lvl, edge / edge_flat), 0, max_level)
	_level_small_patches(site, int(cfg.get("min_patch", 80)), max_level)
	# Which way rivers run: none on the world (smelly trades go to the edge instead).
	site.flow = Vector2.ZERO
	return site


## The bodies of water under LEAST_WATER cells that lie wholly inside the site: puddles, or scraps of a lake left by
## reading the land in steps (the owner, 28 December: a lake of one tile should not be possible).
const LEAST_WATER := 60


static func loose_water(wet: PackedByteArray, size: Vector2i) -> Array:
	var out := []
	var seen := PackedByteArray()
	seen.resize(wet.size())
	for start in wet.size():
		if wet[start] != 1 or seen[start] == 1:
			continue
		var body: Array[int] = [start]
		seen[start] = 1
		var rim := false
		var head := 0
		while head < body.size():
			var c := Vector2i(body[head] % size.x, body[head] / size.x)
			head += 1
			rim = rim or c.x == 0 or c.y == 0 or c.x == size.x - 1 or c.y == size.y - 1
			for d: Vector2i in SettlementLayout.DIRS:
				var q := c + d
				if q.x < 0 or q.y < 0 or q.x >= size.x or q.y >= size.y:
					continue
				var i := q.y * size.x + q.x
				if wet[i] == 1 and seen[i] == 0:
					seen[i] = 1
					body.append(i)
		if body.size() < LEAST_WATER and not rim:
			out.append(body)
	return out


## Lowers every patch of cells at or above a level that has fewer than `min_cells` cells
## (top level first), so no single-cell bumps or tiny knolls are left.
static func _level_small_patches(site: SettlementSite, min_cells: int, max_level: int) -> void:
	var w := site.size.x
	var n := site.height.size()
	for level in range(max_level, 0, -1):
		var seen := PackedByteArray()
		seen.resize(n)
		seen.fill(0)
		for start in n:
			if seen[start] == 1 or site.rock[start] == 1 or int(site.height[start]) < level:
				continue
			var comp: Array[int] = [start]
			seen[start] = 1
			var head := 0
			while head < comp.size():
				var i := comp[head]
				head += 1
				var x := i % w
				for q in [i - 1 if x > 0 else -1, i + 1 if x < w - 1 else -1, i - w, i + w]:
					if q < 0 or q >= n or seen[q] == 1 or site.rock[q] == 1 or int(site.height[q]) < level:
						continue
					seen[q] = 1
					comp.append(q)
			if comp.size() < min_cells:
				for i in comp:
					site.height[i] = level - 1
