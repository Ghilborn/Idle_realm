extends SceneTree
## The lab with the set standing as high over the ground as its json's "raised" says (what one line in SetNode.raised() would do in the game).
const LAB := "extends World3DLab
var up := 0.0
func build() -> void:
	super.build()
	up = float(SetLibrary.info(set_id).get('raised', 0.1)) - 0.1
	building.position.y += up
	if walk != null:
		walk.position.y += up
func _ready() -> void:
	super._ready()
	if walk != null and _args.has('hero'):
		var q: PackedStringArray = _args.hero.split(',')
		walk.place_hero(HOME + Vector2i(int(q[0]), int(q[1])))
"
func _initialize() -> void:
	var s := GDScript.new()
	s.source_code = LAB
	s.reload()
	var n: Node3D = s.new()
	n.name = "World3DLab"
	root.add_child.call_deferred(n)
