class_name SeeThrough
extends RefCounted
## What stands between the hero and the camera goes evenly see-through in a circle round him. FrontLayer draws it; here is what can come to
## stand there, and the copies of its materials.

static var _shaders := {}  # shader -> the same, for the layer
static var _materials := {}  # material -> its copy


## The same material for what FrontLayer draws. Its shader has a part for `FRONT_IN`.
static func inside(m: ShaderMaterial) -> ShaderMaterial:
	if not _materials.has(m):
		if not _shaders.has(m.shader):
			var s := Shader.new()
			s.code = "#define FRONT_IN\n" + m.shader.code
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
