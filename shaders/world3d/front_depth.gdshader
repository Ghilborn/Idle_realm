shader_type spatial;
// Writes into FrontLayer's picture how far away each point is, in place of its alpha (which has nothing else to say): 1 near, just above 0 far.
render_mode unshaded, blend_sub, depth_test_disabled, depth_draw_never, cull_disabled, shadows_disabled, fog_disabled;
uniform sampler2D deep : hint_depth_texture, filter_nearest;

void vertex() {
	POSITION = vec4(UV * 2.0 - 1.0, 1.0, 1.0);
}

void fragment() {
	float z = texelFetch(deep, ivec2(FRAGCOORD.xy), 0).r;
	if (z <= 0.0) {
		discard;
	}
	ALBEDO = vec3(0.0);
	ALPHA = sqrt((1.0 - z) * 0.98);  // (taken away from 1, squared by the blending itself)
}
