shader_type canvas_item;
// Water that really moves, round whoever wades in it (WakeLayer): one step of waves on a small field that drifts along with the current.
// r how high the water stands, g how high it stood a step ago, b froth. Two fields take turns: each reads the other.
render_mode unshaded, blend_disabled;
uniform sampler2D before : filter_nearest, repeat_disable;
uniform vec2 shift;  // how far the field has moved on since, in texels
uniform float fresh = 0.0;  // 1: start with still water
uniform float wave = 0.3;  // (speed x time / texel) squared
uniform float keep = 0.99;
uniform float froth_keep = 0.98;
uniform vec4 legs[4];  // texel x, y, which way it is pushed through the water and how hard (x, y)
uniform vec4 leg_more[4];  // radius in texels, froth, how hard it strikes the water now, unused

void fragment() {
	ivec2 size = textureSize(before, 0);
	ivec2 p = ivec2(FRAGCOORD.xy);
	ivec2 q = p + ivec2(round(shift));
	vec4 mid = vec4(0.0);
	float round_ = 0.0;
	float froth = 0.0;
	if (fresh < 0.5) {
		for (int y = -1; y <= 1; y++) {
			for (int x = -1; x <= 1; x++) {
				ivec2 k = q + ivec2(x, y);
				vec4 t = any(lessThan(k, ivec2(0))) || any(greaterThanEqual(k, size)) ? vec4(0.0) : texelFetch(before, k, 0);
				if (x == 0 && y == 0) {
					mid = t;
				} else {
					float w = abs(x) + abs(y) == 2 ? 0.05 : 0.20;
					round_ += t.r * w;
					froth += t.b * w;
				}
			}
		}
	}
	float h = mid.r + (mid.r - mid.g) * keep + (round_ - mid.r) * wave;
	h *= mix(1.0, keep, 0.35);
	float b = mix(mid.b, froth, 0.045) * froth_keep;
	b += clamp(abs(round_ - mid.r) * 1.6 - 0.02, 0.0, 0.05);  // it froths where it is steep
	for (int i = 0; i < 4; i++) {
		if (leg_more[i].x > 0.0) {
			vec2 d = (vec2(p) + 0.5 - legs[i].xy) / leg_more[i].x;
			float r = dot(d, d);
			float g = exp(-r);
			h += dot(d, legs[i].zw) * g;  // piled up before it, a hollow behind it
			h += leg_more[i].z * (1.0 - r) * g;  // a splash: down in the middle, up round it
			b += leg_more[i].y * exp(-r * 0.55) * (0.35 + 0.65 * smoothstep(-0.2, 0.9, dot(d, normalize(legs[i].zw + vec2(1e-5)))));
		}
	}
	vec2 rim = min(vec2(p), vec2(size) - vec2(p)) / vec2(size);
	float in_ = smoothstep(0.0, 0.07, min(rim.x, rim.y));
	COLOR = vec4(clamp(h, -1.5, 1.5) * mix(0.90, 1.0, in_), mid.r * mix(0.90, 1.0, in_), clamp(b, 0.0, 1.6) * in_, 1.0);
}
