shader_type spatial;
// Light that hangs in damp air: under the caps of the great mushrooms, round lanterns.
render_mode unshaded, blend_add, depth_draw_never, shadows_disabled;
uniform vec3 tone = vec3(0.1, 0.8, 0.7);
void fragment() {
	float f = max(1.0 - length(UV * 2.0 - 1.0), 0.0);
	ALBEDO = tone * f * f * (0.9 + 0.1 * sin(TIME * 0.8));
}
