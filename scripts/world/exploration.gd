class_name Exploration
extends RefCounted
## Remembers which world cells the hero has seen (fog of war). Pure data, no nodes,
## so it can be saved, tested and used by the offline simulation.
## Stored per chunk as a byte array (1 = explored) to stay compact over a huge world.

var chunk_size: int
var explored_count := 0

var _chunks: Dictionary = {}  # Vector2i chunk -> PackedByteArray


func _init(size: int = 16) -> void:
	chunk_size = size


func is_explored(cell: Vector2i) -> bool:
	var data: PackedByteArray = _chunks.get(_chunk_of(cell), PackedByteArray())
	return not data.is_empty() and data[_index_of(cell)] == 1


## Marks every cell within `radius` of `center` as explored.
## Returns the cells that were newly revealed.
func reveal(center: Vector2i, radius: int) -> Array[Vector2i]:
	var fresh: Array[Vector2i] = []
	var r2 := radius * radius + radius  # slightly rounder circle than r*r
	for dy in range(-radius, radius + 1):
		for dx in range(-radius, radius + 1):
			if dx * dx + dy * dy > r2:
				continue
			var cell := center + Vector2i(dx, dy)
			if _mark(cell):
				fresh.append(cell)
	return fresh


## Marks every cell in `rect` as explored (e.g. the home town, known from the start).
func reveal_rect(rect: Rect2i) -> Array[Vector2i]:
	var fresh: Array[Vector2i] = []
	for y in range(rect.position.y, rect.end.y):
		for x in range(rect.position.x, rect.end.x):
			var cell := Vector2i(x, y)
			if _mark(cell):
				fresh.append(cell)
	return fresh


## How many unexplored cells lie within `radius` of `center`, sampling every `step` cells.
## Used by the hero to judge how much new land a spot would reveal.
func unexplored_near(center: Vector2i, radius: int, step: int = 2) -> int:
	var count := 0
	var r2 := radius * radius
	for dy in range(-radius, radius + 1, step):
		for dx in range(-radius, radius + 1, step):
			if dx * dx + dy * dy <= r2 and not is_explored(center + Vector2i(dx, dy)):
				count += 1
	return count


func _mark(cell: Vector2i) -> bool:
	var chunk := _chunk_of(cell)
	if not _chunks.has(chunk):
		var data := PackedByteArray()
		data.resize(chunk_size * chunk_size)
		_chunks[chunk] = data
	var i := _index_of(cell)
	if _chunks[chunk][i] == 1:
		return false
	_chunks[chunk][i] = 1  # PackedByteArray in a Dictionary is modified in place
	explored_count += 1
	return true


func _chunk_of(cell: Vector2i) -> Vector2i:
	return Vector2i(floori(float(cell.x) / chunk_size), floori(float(cell.y) / chunk_size))


func _index_of(cell: Vector2i) -> int:
	return posmod(cell.y, chunk_size) * chunk_size + posmod(cell.x, chunk_size)
