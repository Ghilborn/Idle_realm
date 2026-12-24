shader_type spatial;
// A flame on one upright quad that faces the camera: tongues in three colours, each inside the one before, licking upwards.
render_mode unshaded, blend_mix, depth_draw_never, cull_disabled, shadows_disabled;
instance uniform float power = 1.0;  // the same noise as the light of its fire (SetNode.fire)
instance uniform float phase = 0.0;
uniform float tongues = 3.0;  // 1 for a candle
uniform vec3 outer : source_color = vec3(0.98, 0.36, 0.05);
uniform vec3 middle : source_color = vec3(1.0, 0.60, 0.10);
uniform vec3 core : source_color = vec3(1.0, 0.86, 0.42);

float hash(vec2 p) {
	return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453);
}

float noise(vec2 p) {
	vec2 i = floor(p);
	vec2 f = fract(p);
	f = f * f * (3.0 - 2.0 * f);
	return mix(mix(hash(i), hash(i + vec2(1, 0)), f.x), mix(hash(i + vec2(0, 1)), hash(i + vec2(1, 1)), f.x), f.y);
}

// how far inside the flame (over 0 = inside) at x -1..1, y 0 (foot) .. 1
float body(vec2 p, float t, float small) {
	float best = -1.0;
	for (float i = 0.0; i < tongues; i += 1.0) {
		float mid = (i - (tongues - 1.0) * 0.5);
		float high = (tongues < 1.5 ? 0.92 : 0.62 + 0.36 * noise(vec2(t * 1.9 + i * 7.0, i * 3.0)) - 0.14 * abs(mid)) * small;
		float y = p.y / max(high, 0.05);
		float sway = (noise(vec2(i * 5.0, p.y * 2.6 - t * 2.4)) - 0.5) * p.y * (tongues < 1.5 ? 0.5 : 1.0);
		float wide = (tongues < 1.5 ? 0.62 : 0.52) * small * pow(max(1.0 - y, 0.0), 0.8) * pow(clamp((y + 0.04) * 4.0, 0.0, 1.0), 0.6);
		best = max(best, wide - abs(p.x - mid * 0.52 - sway));
	}
	return best;
}

void fragment() {
	vec2 p = vec2((UV.x - 0.5) * 2.0, 1.0 - UV.y);
	float t = TIME + phase * 13.7;
	float s = 0.86 + 0.14 * power;
	float a = body(p, t, s);
	float b = body(p + vec2(0.0, 0.01), t + 0.05, s * 0.72);
	float c = body(p + vec2(0.0, 0.02), t + 0.1, s * 0.46);
	vec3 col = mix(outer, middle, smoothstep(0.0, 0.05, b));
	col = mix(col, core, smoothstep(0.0, 0.05, c));
	ALBEDO = col * (1.15 + 0.35 * smoothstep(0.0, 0.05, c)) * power;
	ALPHA = smoothstep(0.0, 0.05, a) * mix(0.92, 0.25, smoothstep(0.45, 1.0, p.y)) * clamp(power * 2.0, 0.0, 1.0);
}
