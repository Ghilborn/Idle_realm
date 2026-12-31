shader_type spatial;
// The sheet of flame the whip leaves in the air: streaks along its way, torn and lifted as they burn out.
render_mode unshaded, blend_premul_alpha, depth_draw_never, cull_disabled, shadows_disabled, fog_disabled;
#include "res://shaders/world3d/spells/kit.gdshaderinc"
#include "res://shaders/world3d/spells/lash.gdshaderinc"
uniform sampler2D flow : filter_linear_mipmap, repeat_enable;
uniform vec3 hot : source_color;
uniform vec3 mid : source_color;
uniform vec3 low : source_color;
instance uniform float age = 0.0;
instance uniform vec3 hand = vec3(0.0, 1.1, 0.0);
varying float since;

void vertex() {
	float r = mix(0.5, reach * 1.03, UV.y);
	float a = (0.5 - UV.x) * arc;
	since = age - when(a, r);
	float t = max(since, 0.0);
	float n = textureLod(flow, vec2(UV.x * 1.3, UV.y * 0.5 + t * 0.25), 2.0).r - 0.5;
	r += n * 0.35 + t * 0.55;
	float up = mix(hand.y, 0.62, smoothstep(0.0, 0.8, UV.y)) + 0.16 * sin(UV.y * 5.0 + a * 2.0) + t * (0.9 + 1.5 * n);
	VERTEX = vec3(sin(yaw + a) * r, up, cos(yaw + a) * r);
}

void fragment() {
	float t = since;
	if (t < 0.0 || t > 0.62) {
		discard;
	}
	vec2 uv = w3_voxel > 0.0 ? (floor(UV * vec2(70.0, 26.0)) + 0.5) / vec2(70.0, 26.0) : UV;
	// v of the streaks runs along the arc
	float warp = texture(flow, vec2(uv.y * 0.9 + t * 0.4, uv.x * 0.9)).r - 0.5;
	float s = texture(flow, vec2(uv.y * 1.5 + warp * 0.22, uv.x * 0.62 - t * 0.55)).b;
	float f = texture(flow, vec2(uv.y * 3.1 - warp * 0.3, uv.x * 1.55 - t * 0.9)).b;
	float body = s * 0.62 + f * 0.38;
	float lead = exp(-t * 26.0);
	float dies = smoothstep(0.0, 0.62, t);
	float rim = smoothstep(0.05, 0.42, uv.y) * (1.0 - smoothstep(0.90, 1.0, uv.y + (f - 0.5) * 0.10)) * smoothstep(0.0, 0.05, uv.x) * (1.0 - smoothstep(0.95, 1.0, uv.x));
	float h = body * 1.15 + lead * 0.85 + (uv.y - 0.6) * 0.25 - dies * 1.12 - 0.30;
	h = clamp(h, 0.0, 1.0) * rim;
	float cover = smoothstep(0.02, 0.30, h);
	ALBEDO = ramp(h, low, mid, hot) * cover * 0.95;
	ALPHA = cover * 0.50;
	PREMUL_ALPHA_FACTOR = 1.0;
}
