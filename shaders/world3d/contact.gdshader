shader_type spatial;
// The dark where a thing meets the ground (PieceLayer): a soft spot laid flat under it that takes light away, by day as by night.
render_mode unshaded, blend_mix, depth_draw_never, shadows_disabled, fog_disabled, cull_disabled;

uniform float dark = 0.52;  // how much light the middle loses

void fragment() {
	float r = length(UV * 2.0 - 1.0);
	float s = 1.0 - smoothstep(0.15, 1.0, r);
	ALBEDO = vec3(0.0);  // (mixed, not multiplied: the phone's renderer stores light at half its strength, and a multiplied 1 would leave a dark square)
	ALPHA = dark * s;
}
