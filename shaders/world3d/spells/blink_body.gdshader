shader_type spatial;
// The hero as he blinks: a figure of light. He comes apart from his feet up; what comes loose is drawn upwards in strands.
render_mode unshaded, blend_premul_alpha, depth_draw_always, cull_back, shadows_disabled, fog_disabled;
#include "res://shaders/world3d/spells/kit.gdshaderinc"
uniform sampler2D flow : filter_linear_mipmap, repeat_enable;
uniform vec3 hot : source_color;
uniform vec3 mid : source_color;
uniform vec3 low : source_color;
instance uniform float gone : instance_index(13) = 0.0;  // (the last places: his own looks use the first ones, and both are on him while he cools)
instance uniform float still : instance_index(14) = 1.0;  // how much of the light is left
instance uniform vec3 feet : instance_index(15) = vec3(0.0);
varying vec3 at;
varying float loose;

void vertex() {
	vec3 w = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	at = w - feet;
	vec2 cell_ = floor(at.xz * 16.0);
	float d = fract(sin(dot(cell_, vec2(41.3, 289.1))) * 43758.5453);
	loose = smoothstep(0.0, 1.0, clamp(gone * 2.1 - at.y * 0.55 - 0.30 * d, 0.0, 1.0));
	VERTEX += inverse(mat3(MODEL_MATRIX)) * vec3(0.0, loose * loose * (0.35 + 1.3 * d), 0.0);
}

void fragment() {
	vec2 p = blocks(vec2(at.x + at.z, at.y), 1.0);
	float n = texture(flow, vec2(p.x * 1.1, p.y * 0.35 - TIME * 0.6)).b * 0.6 + texture(flow, p * 1.7).r * 0.4;
	float cut = loose * 1.25 - 0.10;
	if (n < cut) {
		discard;
	}
	float edge = 1.0 - smoothstep(0.0, 0.16, n - cut);
	float look = clamp(dot(normalize(NORMAL), normalize(VIEW)), 0.0, 1.0);
	float rim = pow(1.0 - look, 2.2);
	float runs = smoothstep(0.55, 0.85, texture(flow, vec2(p.x * 0.7 + 0.4, p.y * 0.22 - TIME * 1.1)).b);
	vec3 col = mix(low, mid, 0.55 + 0.45 * look) * 0.34 + mid * runs * 0.9 + mix(mid, hot, 0.7) * rim * 1.9 + hot * edge * step(0.02, loose) * 1.8;
	ALBEDO = col * still;
	ALPHA = clamp(0.66 + rim + edge * 0.4, 0.0, 1.0) * still;
	PREMUL_ALPHA_FACTOR = 1.0;
}
