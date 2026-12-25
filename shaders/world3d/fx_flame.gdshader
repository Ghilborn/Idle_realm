shader_type spatial;
// A fire on one upright quad that faces the camera: two sheets of flame that rise at different speeds, each hot and bright low in
// its middle, red and thin at its ragged edge. Thin flame only adds light, thick flame also covers what is behind it.
render_mode unshaded, blend_premul_alpha, depth_draw_never, cull_disabled, shadows_disabled;
instance uniform float power = 1.0;  // the same noise as the light of its fire (SetNode.fire)
instance uniform float phase = 0.0;
uniform float tongues = 3.0;  // 1 for a candle: one still drop
uniform vec3 outer : source_color = vec3(0.86, 0.17, 0.02);
uniform vec3 middle : source_color = vec3(1.0, 0.50, 0.08);
uniform vec3 core : source_color = vec3(1.0, 0.84, 0.46);

float hash(vec2 p) {
	return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453);
}

float noise(vec2 p) {
	vec2 i = floor(p);
	vec2 f = fract(p);
	f = f * f * (3.0 - 2.0 * f);
	return mix(mix(hash(i), hash(i + vec2(1, 0)), f.x), mix(hash(i + vec2(0, 1)), hash(i + vec2(1, 1)), f.x), f.y);
}

// How hot one sheet of the fire is at x -1..1, y 0 (foot) .. 1: 0 = no flame, 1 = the core.
float sheet(vec2 p, float t, float speed, float seed, float high) {
	float y = p.y / high;
	p.x += (noise(vec2(p.y * 2.2 - t * speed * 0.8, seed)) - 0.5) * 0.9 * p.y;  // the whole sheet sways, more at its tips
	float wide = 0.80 * pow(clamp(1.0 - y, 0.0, 1.0), 0.62) * smoothstep(-0.10, 0.16, y);
	float body = 1.0 - abs(p.x) / max(wide, 0.001);
	float lick = noise(vec2(p.x * 3.4 + seed, p.y * 2.4 - t * speed)) * 0.65 + noise(vec2(p.x * 7.5 - seed, p.y * 5.0 - t * speed * 1.9)) * 0.35;
	return clamp(body * 1.25 + 0.30 - lick * (0.55 + 1.15 * y), 0.0, 1.0) * step(0.001, wide);
}

void fragment() {
	vec2 p = vec2((UV.x - 0.5) * 2.0, 1.0 - UV.y);
	float t = TIME + phase * 13.7;
	float s = 0.86 + 0.14 * power;
	float heat;
	if (tongues < 1.5) {
		float y = p.y / (0.92 * s);
		float wide = 0.66 * pow(max(1.0 - y, 0.0), 0.8) * pow(clamp((y + 0.04) * 4.0, 0.0, 1.0), 0.6);
		heat = clamp((1.0 - abs(p.x - (noise(vec2(3.0, p.y * 2.6 - t * 2.4)) - 0.5) * p.y * 0.5) / max(wide, 0.001)) * 1.8, 0.0, 1.0);
	} else {
		float back = sheet(p * vec2(0.92, 1.0) + vec2(0.10, 0.0), t, 1.5, 3.7, 0.98 * s);  // tall and slow, behind
		float front = sheet(p * vec2(1.22, 1.0) - vec2(0.09, 0.0), t, 2.5, 11.3, 0.70 * s);  // low and quick, before it
		heat = max(back * 0.72, front);
		heat *= smoothstep(1.0, 0.80, abs(p.x));
	}
	vec3 col = mix(outer, middle, smoothstep(0.10, 0.50, heat));
	col = mix(col, core, smoothstep(0.55, 0.95, heat));
	float a = smoothstep(0.02, 0.42, heat) * clamp(power * 2.0, 0.0, 1.0);
	ALBEDO = col * (0.95 + 0.65 * smoothstep(0.4, 1.0, heat)) * power;
	PREMUL_ALPHA_FACTOR = a;
	ALPHA = a * mix(0.55, 0.95, smoothstep(0.2, 0.8, heat));
}
