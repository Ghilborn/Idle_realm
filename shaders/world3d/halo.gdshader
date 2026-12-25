shader_type spatial;
// The shine in the air round a street lamp (PieceLayer), and its glass that glows. power: 0 by day, 1 when the lamps burn.
render_mode unshaded, blend_add, depth_draw_never, shadows_disabled, fog_disabled;

uniform vec3 tone : source_color = vec3(1.0, 0.62, 0.26);
uniform float power = 0.0;

void fragment() {
	float r = length(UV * 2.0 - 1.0);
	float fall = max(1.0 - r, 0.0);
	float core = 1.0 - smoothstep(0.02, 0.15, r);
	ALBEDO = tone * power * (0.20 * fall * fall * fall + 1.5 * core);
}
