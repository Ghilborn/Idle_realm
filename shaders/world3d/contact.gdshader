shader_type spatial;
// The dark where a thing meets the ground (PieceLayer, ContactShade): laid flat under it, it takes light away, by day as by night.
render_mode unshaded, blend_mix, depth_draw_never, shadows_disabled, fog_disabled, cull_disabled;

uniform float dark = 0.52;  // how much light the middle of a round spot loses
uniform bool outline = false;  // ContactShade: UV is the way from the middle, UV2 half the size of what stands here, COLOR a quarter of the roundness of its corners, how far the dark reaches past it, how dark, and 1 for what is solid down to the ground

void fragment() {
	float s;
	float most = dark;
	if (outline) {
		float round_ = COLOR.r * 4.0;
		vec2 q = abs(UV) - UV2 + round_;
		float d = length(max(q, vec2(0.0))) + min(max(q.x, q.y), 0.0) - round_;
		s = 1.0 - clamp(d / COLOR.g, 0.0, 1.0);
		s *= s;
		if (COLOR.a > 0.5) {  // solid: seen aslant, the plane would lie before its lowest edge as a black band
			s *= smoothstep(-0.004, 0.026, d);
		}
		most = COLOR.b;
	} else {
		s = 1.0 - smoothstep(0.15, 1.0, length(UV * 2.0 - 1.0));
	}
	ALBEDO = vec3(0.0);  // (mixed, not multiplied: the phone's renderer stores light at half its strength, and a multiplied 1 would leave a dark square)
	ALPHA = most * s;
}
