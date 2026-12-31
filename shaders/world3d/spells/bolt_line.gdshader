shader_type spatial;
// Lightning along the bands of chain_bolt.gd: a white thread, wisps round it, a violet breath when it has gone out.
render_mode unshaded, blend_add, depth_draw_never, cull_disabled, shadows_disabled, fog_disabled;
#include "res://shaders/world3d/spells/kit.gdshaderinc"
uniform sampler2D flow : filter_linear_mipmap, repeat_enable;
uniform vec3 hot : source_color;
uniform vec3 mid : source_color;
uniform vec3 low : source_color;
instance uniform float age = 0.0;
instance uniform float power = 1.0;
instance uniform float cool = 0.0;

void fragment() {
	float strong = COLOR.r, born = COLOR.g * 0.5;
	if (age < born) {
		discard;
	}
	float x = UV.y * 2.0 - 1.0;
	float u = UV.x;
	if (w3_voxel > 0.0) {
		u = (floor(u / w3_voxel) + 0.5) * w3_voxel;
		x = (floor((x * 0.5 + 0.5) * 15.0) + 0.5) / 7.5 - 1.0;  // (uneven: one row in the middle)
	}
	float wisp = texture(flow, vec2(u * 0.42 + age * 1.3, x * 0.20 + age * 0.7)).g;
	float d = abs(x);
	float beads = texture(flow, vec2(u * 0.9 - age * 2.0, 0.37)).r;  // it swells and thins as it runs
	float thick = clamp(COLOR.b * mix(0.65, 1.35, beads), 0.02, 1.4);
	float body = 1.0 + (1.0 - COLOR.a) * 3.0;  // (the trunk of a stroke out of the sky fills more of its band)
	float thread = exp(-pow(d / ((0.018 + 0.095 * thick) * body), 2.0)) * (1.0 - cool) * step(0.05, COLOR.b);
	float sheath = exp(-pow(d / (0.07 + 0.17 * thick * body), 2.0)) * mix(0.75, 1.0, beads) * step(0.05, COLOR.b) * (1.0 - smoothstep(0.8, 1.0, d));
	float air = exp(-d * d * 5.0) * (1.0 - smoothstep(0.7, 1.0, d));
	strong *= smoothstep(0.0, 0.014, age - born + (born <= 0.0 ? 1.0 : 0.0));
	float head = exp(-max(age - born, 0.0) * 30.0);  // the leader is brightest where it has just come
	vec3 col = hot * thread * 3.4 + mid * sheath * mix(1.5, 0.35, cool) + mix(mid, low, 0.55) * air * mix(0.30 + 1.1 * wisp, 0.55, smoothstep(0.9, 1.2, strong)) * mix(0.85, 0.6, cool);
	ALBEDO = col * strong * power * (1.0 + head * 1.2);
}
