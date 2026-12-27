class_name SeeThrough
extends RefCounted
## What stands between the hero and the camera goes evenly see-through in a circle round him (see_through.gdshaderinc). Where a pixel has two
## samples or more (from quality step "Med" on), half a pixel can be drawn, and it looks like a real fade without a dot to be seen. That is
## asked for by another way of drawing, so what may come to stand before him wears a copy of its material that is drawn so: `of`.

static var _shaders := {}  # shader -> the same, for what fades
static var _materials := {}  # material -> its copy


## The same material for things that may stand before the hero. Its shader has a part for `SEE_THROUGH`.
static func of(m: ShaderMaterial) -> ShaderMaterial:
	if not _materials.has(m):
		if not _shaders.has(m.shader):
			var s := Shader.new()
			s.code = "#define SEE_THROUGH\n" + m.shader.code
			_shaders[m.shader] = s
		var copy := m.duplicate() as ShaderMaterial
		copy.shader = _shaders[m.shader]
		_materials[m] = copy
	return _materials[m]


## Does something reach into the circle round the hero, on his near side? `foot`: where it stands; `side`, `high`: how far it reaches;
## `room`: how far he may go before one asks again.
static func reaches(foot: Vector3, side: float, high: float, hero: Vector3, room: float) -> bool:
	var way := foot - hero - Vector3.UP * 0.9
	if way.x + way.z < -room * 1.5 - side:
		return false
	var far := World3DView.CROWNS * 1.05 + room
	var at := ScreenSieve.on_screen(way)
	return absf(at.x) < side + far and at.y - side * 0.5 < far and at.y + high * 0.866 + side * 0.5 > -far
