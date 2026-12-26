class_name FlowerBeds
extends RefCounted
## The flowers along the inside of an island's kerb in every town (docs/plans/world_rebuild, S2-37; approved by the owner on 2026-12-25):
## white ones in front, roses behind them, here and there tall ones. things.json, "beds", has the numbers; PieceLayer draws them with what
## else grows in a chunk. The same seed gives the same beds, whichever chunk is made first.

const PIECE := 24  # places along a kerb in one go


## The work for one chunk, for go_on().
static func begin(view: World3DView, chunk: Vector2i) -> Dictionary:
	var n := view.world.chunk_size
	var rect := Rect2i(chunk * n, Vector2i(n, n))
	var kerb: KerbLines = view.ground.kerb if view.ground != null else null
	if kerb == null:
		return {"rings": [], "at": 0, "rect": rect}
	kerb.kind(rect.position)  # (a town's islands are known from the first cell on that is asked for)
	kerb.kind(rect.end)
	return {"rings": kerb.rings_in(Rect2(rect)), "at": 0, "rect": rect}


## A few places more into `into`: piece -> Array of Transform3D in the chunk. True when all are done.
static func go_on(view: World3DView, job: Dictionary, into: Dictionary) -> bool:
	if (job.rings as Array).is_empty():
		return true
	var c: Dictionary = PieceLayer.cfg().beds
	var line: Dictionary = job.rings[-1]
	var start := Vector2i((line.at[0] as Vector2).floor())
	var gen := view.world.generator
	var many := int(line.long / float(c.step))
	if gen.cell_random(start, 300) < float(c.bare):
		job.at = many
	var share := lerpf(float(c.least), 1.0, float(Quality3D.now.get("grass", 1.0)))
	for i in range(int(job.at), mini(int(job.at) + PIECE, many)):
		if gen.cell_random(start + Vector2i(int(i * float(c.step) / float(c.patch)), 0), 303) < float(c.gaps) or gen.cell_random(start + Vector2i(i, 0), 309) > share:
			continue
		var on := KerbLines.place(line, i * float(c.step))
		if (job.rect as Rect2i).grow(2).has_point(Vector2i((on[0] as Vector2).floor())):
			for row in (c.rows as Array).size():
				_put(gen, start + Vector2i(i, row * 7), on, c.rows[row], job.rect, into)
	job.at += PIECE
	if job.at >= many:
		(job.rings as Array).pop_back()
		job.at = 0
	return (job.rings as Array).is_empty()


static func _put(gen: WorldGenerator, dice: Vector2i, on: Array, row: Array, rect: Rect2i, into: Dictionary) -> void:
	var roll := gen.cell_random(dice, 304)
	for k: Array in row:
		roll -= float(k[1])
		if roll >= 0.0:
			continue
		var way: Vector2 = on[1]
		var p: Vector2 = on[0] + Vector2(-way.y, way.x) * lerpf(k[2], k[3], gen.cell_random(dice, 301))
		var cell := Vector2i(p.floor())
		if not rect.has_point(cell) or not grows(gen, cell, p):
			return
		if not into.has(k[0]):
			into[k[0]] = []
		var up := Iso3D.up_of_px((gen.height_at(cell) + gen.land_level(p - Vector2(0.5, 0.5))) * Heights.level_px())
		into[k[0]].append(Transform3D(Basis(Vector3.UP, gen.cell_random(dice, 306) * TAU).scaled(Vector3.ONE * lerpf(k[4], k[5], gen.cell_random(dice, 305))), Vector3(p.x - rect.position.x - 0.5, up, p.y - rect.position.y - 0.5)))
		return


## The flowers of a garden cell between the houses, where the town's planting has some (SettlementPlanting.FLOWERS): one plant or two
## of the kind that its patch of ground has.
static func lawn(gen: WorldGenerator, cell: Vector2i, at: Vector2, into: Dictionary) -> void:
	var c: Dictionary = PieceLayer.cfg().beds
	var share := lerpf(float(c.least), 1.0, float(Quality3D.now.get("grass", 1.0)))
	var patch := Vector2i((Vector2(cell) / float(c.patch)).floor())
	var kind := gen.cell_random(patch, 310)
	var p: Array = c.lawn[0]
	for q: Array in c.lawn:
		p = q
		kind -= float(q[1])
		if kind < 0.0:
			break
	if not into.has(p[0]):
		into[p[0]] = []
	var up := Iso3D.up_of_px((gen.height_at(cell) + gen.land_level(Vector2(cell))) * Heights.level_px())
	var turn := gen.cell_random(cell, 311) * TAU
	for i in int(c.each):
		if gen.cell_random(cell, 312 + i) > (share * 0.8 if i > 0 else share * 2.0):
			continue
		var off := Vector2.from_angle(turn + TAU * i / float(c.each)) * 0.24
		into[p[0]].append(Transform3D(Basis(Vector3.UP, turn * (i + 2)).scaled(Vector3.ONE * lerpf(p[2], p[3], gen.cell_random(cell, 316 + i))), Vector3(at.x + off.x, up, at.y + off.y)))


## Only on an island, and not in the trunk of its tree.
static func grows(gen: WorldGenerator, cell: Vector2i, p: Vector2) -> bool:
	var town := TerrainArt.town_at(gen, cell)
	return town != null and town.is_island(cell) and not (SettlementPlanting.is_blocking(town.plant_at(cell)) and p.distance_to(Vector2(cell) + Vector2(0.5, 0.5)) < 0.55)
