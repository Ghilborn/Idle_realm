shader_type spatial;
// A small flame, alone: a candle's, or the one in a lantern. One drop on an upright quad that faces the camera: blue where it
// clings to the wick, white-gold in its belly, orange and see-through towards its tip. It stands nearly still, leans, and now and
// then trembles. Works in a MultiMesh too: each finds its own time by where it stands.
render_mode unshaded, blend_premul_alpha, depth_draw_never, cull_disabled, shadows_disabled;
instance uniform float power = 1.0;  // the light of this fire now, about 1 (FireLight)
instance uniform float phase = 0.0;
varying flat float beat;

float dice(float i) {
	uint n = uint(int(i) + 100000);  // whole numbers: the same on every phone
	n = (n ^ 61u) ^ (n >> 16u);
	n *= 9u;
	n = n ^ (n >> 4u);
	n *= 668265261u;
	n = n ^ (n >> 15u);
	return float(n & 65535u) / 65535.0;
}

float wave(float x) {  // 0 to 1
	float f = fract(x);
	return mix(dice(floor(x)), dice(floor(x) + 1.0), f * f * (3.0 - 2.0 * f));
}

void vertex() {
	beat = mod(TIME, 1000.0) + phase * 13.7 + fract(dot(floor(MODEL_MATRIX[3].xz * 8.0), vec2(0.137, 0.271))) * 40.0;
}

void fragment() {
	float y = 1.0 - UV.y;
	float uneasy = smoothstep(0.62, 0.90, wave(beat * 0.45 + 30.0));  // a breath of air, now and then
	float tall = 0.74 + (0.08 + 0.14 * uneasy) * wave(beat * 3.1) + 0.06 * power;
	float v = y / tall;
	float lean = (wave(beat * 0.9 + 7.0) - 0.5) * 0.40 + (wave(beat * 4.7 - y * 1.6) - 0.5) * (0.12 + 0.55 * uneasy);
	float x = (UV.x - 0.5) * 2.0 - lean * v * v;
	float wide = 1.02 * pow(v + 0.03, 0.62) * pow(clamp(1.0 - v, 0.0, 1.0), 0.92);
	float h = 1.0 - x * x / max(wide * wide, 0.0001);
	if (h <= 0.0 || v >= 1.0) {
		discard;
	}
	h = sqrt(h);
	float foot = smoothstep(0.24, 0.02, v);
	vec3 c = mix(vec3(1.70, 0.60, 0.08), vec3(2.20, 1.72, 0.86), smoothstep(0.45, 1.05, h + 0.10 - 0.70 * smoothstep(0.35, 1.0, v)));
	c = mix(c, vec3(0.16, 0.24, 0.85), foot * 0.85);
	float a = smoothstep(0.0, 0.55, h) * mix(1.0, 0.12, smoothstep(0.30, 1.0, v)) * mix(1.0, 0.30, foot);
	float burns = clamp(power * 2.0, 0.0, 1.0);
	ALBEDO = c * a * burns * (0.80 + 0.20 * power);
	ALPHA = a * burns * 0.92;
	PREMUL_ALPHA_FACTOR = 1.0;
}
