class_name SettlementRelief
extends HeightProvider
## The world's height levels (roadmap 14.3): the home city's and the villages' layouts
## (SettlementTown.relief_at: levels, ramps on the lower side of every street that changes
## level). Everywhere else is level 0. `extra` adds another provider on top (the
## --demo=heights patch). has_relief_in answers per settlement, so the pathfinder keeps its
## fast flat search everywhere except on raised parts of a settlement.

var extra: HeightProvider = null
var _gen_ref: WeakRef


func _init(gen: WorldGenerator) -> void:
	_gen_ref = weakref(gen)


func _g() -> WorldGenerator:
	return _gen_ref.get_ref() as WorldGenerator


func relief_at(cell: Vector2i) -> int:
	if extra != null:
		var r := extra.relief_at(cell)
		if r != 0:
			return r
	var g := _g()
	if g == null:
		return 0
	if g.town != null and g.town.contains(cell):
		return g.town.relief_at(cell)
	var v := _village_at(g, cell)
	if v != null:
		var vr := v.relief_at(cell)
		if vr != 0:
			return vr
	return 0


func has_relief_in(rect: Rect2i) -> bool:
	if extra != null and extra.has_relief_in(rect):
		return true
	var g := _g()
	if g == null:
		return false
	if g.town != null and g.town.has_relief_in(rect):
		return true
	if g.pois == null or Dungeons.is_dungeon(rect.position) or Upstairs.is_upstairs(rect.position):
		return false
	for p in g.pois.pois_in_rect(rect):
		var t: Variant = p.get("town")
		if t != null and (t as SettlementTown).has_relief_in(rect):
			return true
	return false


func bounds() -> Rect2i:
	var g := _g()
	var b := g.town.relief_rect() if g != null and g.town != null else Rect2i()
	if extra != null and extra.bounds().size != Vector2i.ZERO:
		b = extra.bounds() if b.size == Vector2i.ZERO else b.merge(extra.bounds())
	return b


## Never dropped: villages may raise ground anywhere.
func is_flat() -> bool:
	return false


func _village_at(g: WorldGenerator, cell: Vector2i) -> SettlementTown:
	if g.pois == null or Dungeons.is_dungeon(cell) or Upstairs.is_upstairs(cell):
		return null
	var p := g.pois.poi_at(cell)
	if p.is_empty():
		return null
	var t: Variant = p.get("town")
	return t as SettlementTown if t != null else null
