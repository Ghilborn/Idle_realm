shader_type spatial;
// Light falling in through a window: a pale slanted sheet, only as strong as the sun or moon outside.
render_mode unshaded, blend_add, depth_draw_never, cull_disabled, shadows_disabled;
global uniform vec3 w3_sun;
uniform float most = 0.10;

void fragment() {
	float side = smoothstep(0.0, 0.25, UV.x) * (1.0 - smoothstep(0.75, 1.0, UV.x));
	float fall = 1.0 - smoothstep(0.1, 1.0, UV.y);
	ALBEDO = w3_sun * most * side * fall * (0.85 + 0.15 * sin(UV.x * 14.0 + TIME * 0.3));
}
