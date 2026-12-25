shader_type spatial;
// The dark where a thing meets the ground (PieceLayer): a soft spot laid flat under it that takes light away, by day as by night.
render_mode unshaded, blend_mul, depth_draw_never, shadows_disabled, fog_disabled, cull_disabled;

uniform float dark = 0.52;  // how much light the middle loses

void fragment() {
	float r = length(UV * 2.0 - 1.0);
	float s = 1.0 - smoothstep(0.15, 1.0, r);
	ALBEDO = mix(vec3(1.0), vec3(1.0 - dark) * vec3(0.92, 0.96, 1.08), s);
}
