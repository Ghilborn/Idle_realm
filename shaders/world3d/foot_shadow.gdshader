shader_type spatial;
// The soft dark spot under somebody's feet (Actor3D); those of everybody in a street are one MultiMesh (ActorLayer), with `dark` in its custom data.
render_mode unshaded, blend_mix, depth_draw_never, shadows_disabled, ambient_light_disabled;

instance uniform float dark = 0.5;
varying float deep;

void vertex() {
	deep = dark + INSTANCE_CUSTOM.x;
}

void fragment() {
	float r = length(UV - 0.5) * 2.0;
	ALBEDO = vec3(0.0);
	ALPHA = min(deep * pow(clamp(1.0 - r, 0.0, 1.0), 0.8), 0.9);
}
