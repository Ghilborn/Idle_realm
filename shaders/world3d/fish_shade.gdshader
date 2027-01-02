shader_type spatial;
// The soft dark under a fish on the bed of its water (FishLayer): drawn before the sheets of water, so that they lie over it.
render_mode unshaded, blend_mix, depth_draw_never, cull_disabled, shadows_disabled;
global uniform vec3 w3_sun;
varying float there;
void vertex() {
	VERTEX = vec3(VERTEX.x, 0.0, VERTEX.y);
	NORMAL = vec3(0.0, 1.0, 0.0);
	there = INSTANCE_CUSTOM.x;
}
void fragment() {
	vec2 p = (UV - 0.5) * 2.0;
	float r = length(vec2(p.x / (0.35 + 0.65 * sqrt(max(1.0 - p.y * p.y, 0.0))), p.y));
	ALBEDO = vec3(0.0, 0.004, 0.006);
	ALPHA = smoothstep(1.0, 0.25, r) * 0.75 * there * clamp(0.25 + dot(w3_sun, vec3(0.3)), 0.0, 1.0);
}
