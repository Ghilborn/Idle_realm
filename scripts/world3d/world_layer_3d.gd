class_name WorldLayer3D
extends Node3D
## One layer of World3DView: the ground, the buildings, the loose things, the people, the effects. A layer never listens to the
## game itself: the view tells it what came and what went, nearest to the hero first and a little a frame, so nothing here has to
## watch the clock as long as one call stays under about 2 ms.
##
## To write a real layer, make the file that World3DView.LAYERS names (ground_3d.gd, set_layer.gd, ...), `extends WorldLayer3D`,
## and it takes the place of the grey stand-in by itself. All places come from Iso3D (its origin may move later: S2-03).

var view: World3DView
var world: WorldMap
var hero: Hero


## Called once, before the layer is in the tree.
func setup(the_view: World3DView) -> void:
	view = the_view
	world = the_view.world
	hero = the_view.hero


var waiting := false  # set by load_chunk with its false: only another thread can go on, so asking again in this frame is of no use


## A chunk is here. False = not done yet: called again, in the same frame if there is time left.
func load_chunk(_chunk: Vector2i) -> bool:
	return true


func free_chunk(_chunk: Vector2i) -> void:
	pass


## These cells of a chunk that is here changed (something was built or taken away). `rect` lies inside the chunk.
func refresh(_chunk: Vector2i, _rect: Rect2i) -> void:
	pass


## Which kinds of item (WorldMap.item_made) this layer shows. The first layer that wants a kind gets it.
func wants(_kind: String) -> bool:
	return false


## Shows an item. What is returned comes back in drop_item: a node, or whatever finds it again.
func add_item(_item: Dictionary) -> Variant:
	return null


func drop_item(_item: Dictionary, made: Variant) -> void:
	if made is Node and is_instance_valid(made):
		(made as Node).queue_free()


## Every item that comes or goes, whoever shows it: for a layer that only wants to know (LampKeeper).
func saw_item(_item: Dictionary) -> void:
	pass


func lost_item(_item: Dictionary) -> void:
	pass


## Is everything of this chunk really there (nothing still loading)? Behind a loading screen or a fade the view waits for it.
func is_ready(_chunk: Vector2i) -> bool:
	return true


## The building with stored light (SetNode, KitHouse) that a cell lies in, or null: its air() lights whoever is there.
func house_at(_cell: Vector2i) -> Node3D:
	return null


## Iso3D.origin has moved: everything here goes by `by` in the same frame. (What is set anew every frame need not.)
func shift(by: Vector3) -> void:
	for n in get_children():
		if n is Node3D:
			(n as Node3D).position += by


## Every frame, after the hero and the camera have moved.
func step(_delta: float) -> void:
	pass


## The game closes: wait for every thread of this layer.
func finish() -> void:
	pass
