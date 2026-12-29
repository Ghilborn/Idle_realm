shader_type spatial;
// The light in the gate of a waystone (PieceLayer._gate): a sheet that fills the pointed arch and goes deep behind it. Four sheets of mist, each farther in,
// turn round a bright heart; seen aslant, as the game sees it, the far ones slide against the near ones. mode 1: the halo of a crystal.
render_mode unshaded, blend_premul_alpha, depth_draw_never, cull_disabled, shadows_disabled;
uniform vec3 deep : source_color = vec3(0.02, 0.07, 0.36);
uniform vec3 rim : source_color = vec3(0.16, 0.50, 1.0);
uniform vec3 heart : source_color = vec3(0.80, 0.94, 1.0);
uniform vec3 odd : source_color = vec3(0.52, 0.22, 1.0);
uniform sampler2D noise : repeat_enable, filter_linear_mipmap;
uniform int mode = 0;
uniform vec2 size = vec2(1.0);  // of the sheet, in units
varying vec3 eye;  // to the eye, in the sheet's own space

void vertex() {
	eye = (inverse(MODEL_MATRIX) * vec4(INV_VIEW_MATRIX[2].xyz, 0.0)).xyz;
	eye = vec3(eye.xy * size, eye.z);  // (the sheet is scaled, and so was its inverse)
}

float mist(vec2 d, float r, float speed, float wound, float own) {
	float a = atan(d.y, d.x) + wound * log(r + 0.10) + TIME * speed;
	vec2 at = vec2(cos(a), sin(a)) * (0.15 + 0.24 * r) + own;
	return texture(noise, at + vec2(0.0, TIME * 0.007)).r * 0.60 + texture(noise, at * 2.4 + 0.37).r * 0.40;
}

// how far inside the arch a place lies (units): straight sides that lean together above the middle to a point
float inside(vec2 p) {
	float up = clamp((p.y - 1.25) / 1.62, 0.0, 1.0);
	float half_ = 0.665 + 0.055 * sin(clamp(p.y / 1.6, 0.0, 1.0) * 3.1416) - 0.70 * pow(up, 2.0);
	return min((half_ - abs(p.x)) * mix(1.0, 0.72, up), p.y);
}

void fragment() {
	float t = mod(TIME, 1000.0);
	vec2 u = (UV - 0.5) * 2.0;
	if (mode > 0) {
		float r = length(u);
		float glow = (exp(-r * r * 9.0) * 0.55 + exp(-r * r * 60.0) * 0.6) * smoothstep(1.0, 0.6, r) * (0.82 + 0.18 * sin(t * 2.2));
		ALBEDO = rim * glow;
		ALPHA = 0.0;
		PREMUL_ALPHA_FACTOR = 1.0;
	} else {
		vec2 p = vec2(u.x * 0.5 * size.x, (1.0 - UV.y) * size.y);
		float wave = (texture(noise, vec2(p.y * 0.22 - t * 0.06, sign(p.x) * 0.3 + t * 0.02)).r - 0.5) * 0.10;
		float in_ = inside(p) + wave;
		vec2 slide = -eye.xy / max(abs(eye.z), 0.25);
		vec3 c = vec3(0.0);
		vec2 mid = vec2(0.0, 1.38);
		for (int i = 3; i >= 0; i--) {  // from the farthest to the nearest
			float f = float(i);
			vec2 q = (p - mid + slide * (0.05 + 0.34 * f)) * vec2(1.18, 0.74) * (1.0 + 0.26 * f);
			float r = length(q);
			float m = mist(q, r, 0.70 - 0.13 * f, 2.6 - 0.35 * f, f * 0.23);
			float band = smoothstep(0.44, 0.72, m);
			vec3 tone = mix(mix(rim, odd, smoothstep(0.45, 0.62, mist(q, r, -0.22, 1.2, 0.61 + f * 0.1))), heart, 0.20 * (3.0 - f) * band);
			c = c * (1.0 - 0.42 * band) + tone * band * (0.34 + 0.16 * f);
			if (i == 3) {
				c += heart * (exp(-r * r * 9.0) * 1.35 + exp(-r * r * 2.2) * 0.30) * (0.92 + 0.08 * sin(t * 2.1)) + deep * 0.7;
			}
		}
		float full = smoothstep(0.0, 0.05, in_);
		float edge = exp(-pow((in_ - 0.045) / 0.040, 2.0));
		float crackle = smoothstep(0.50, 0.70, texture(noise, vec2(p.y * 0.55 + t * 0.35, p.x * 0.4 + t * 0.11)).r);
		c = c * full + rim * edge * 0.9 + heart * edge * (0.15 + 1.5 * crackle);
		c += rim * exp(-max(-in_, 0.0) * 14.0) * 0.30 * (1.0 - full);
		vec2 s = vec2(p.x * 5.5, p.y * 4.6 - t * 0.55);
		vec2 cell = floor(s);
		float dice = fract(sin(dot(cell, vec2(12.99, 78.23))) * 4375.5);
		vec2 off = fract(s) - 0.5 - vec2(sin(t * 1.7 + dice * 20.0) * 0.25, 0.0);
		c += heart * step(0.78, dice) * smoothstep(0.09, 0.0, length(off)) * smoothstep(-0.25, 0.1, in_) * 1.5;
		float ends = smoothstep(1.0, 0.86, abs(u.x)) * smoothstep(1.0, 0.95, UV.y) * smoothstep(0.0, 0.05, UV.y);
		ALBEDO = c * ends;
		ALPHA = clamp(full * 0.96, 0.0, 0.96) * ends;
		PREMUL_ALPHA_FACTOR = 1.0;
	}
}
