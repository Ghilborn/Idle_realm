shader_type spatial;
// The ground under a wild plant that can be gathered (ForageLayer): its own soft shade, and round it a faint pale shine that comes and goes, so that the eye finds it in long grass and in a dark
// swamp. On a flat square one unit wide.
render_mode unshaded, blend_premul_alpha, depth_draw_never, cull_disabled, shadows_disabled;
global uniform vec3 w3_sky;
global uniform vec3 w3_sun;
uniform vec3 tone : source_color = vec3(1.0, 0.92, 0.66);
varying flat float own;

void vertex() {
	own = fract(dot(MODEL_MATRIX[3].xz, vec2(0.37, 0.61))) * 6.28;
}
void fragment() {
	vec2 p = (UV - 0.5) * 2.0;
	float r = length(p);
	float beat = 0.80 + 0.20 * sin(TIME * 1.1 + own);
	float shine = smoothstep(1.0, 0.30, r) * smoothstep(0.05, 0.48, r);
	shine *= shine;
	ALBEDO = tone * shine * beat * (w3_sky * 0.30 + w3_sun * 0.055 + 0.075);
	ALPHA = smoothstep(0.62, 0.05, r) * 0.42;
}
