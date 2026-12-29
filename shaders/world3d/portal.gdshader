shader_type spatial;
// The gate of a waystone: a tall oval of light on an upright quad that faces the camera. Two sheets of mist turn against each other round
// a bright heart that goes deep; the edge is a ragged rim of light, and sparks climb past it.
render_mode unshaded, blend_premul_alpha, depth_draw_never, cull_disabled, shadows_disabled;
uniform vec3 deep : source_color = vec3(0.03, 0.10, 0.42);
uniform vec3 rim : source_color = vec3(0.22, 0.55, 1.0);
uniform vec3 heart : source_color = vec3(0.80, 0.93, 1.0);
uniform sampler2D noise : repeat_enable, filter_linear_mipmap;
uniform bool lies = false;  // the pool of light on the ground under it

float mist(vec2 d, float r, float speed, float wound) {
	float a = atan(d.y, d.x) + wound * log(r + 0.12) + TIME * speed;
	vec2 at = vec2(cos(a), sin(a)) * (0.16 + 0.22 * r);
	return texture(noise, at + vec2(0.0, TIME * 0.006)).r * 0.62 + texture(noise, at * 2.3 + 0.37).r * 0.38;
}

void fragment() {
	vec2 d = (UV - 0.5) * 2.0;
	float t = mod(TIME, 1000.0);
	if (lies) {
		float r = length(d);
		float glow = pow(clamp(1.0 - r, 0.0, 1.0), 1.7) * (0.85 + 0.15 * sin(t * 1.3));
		ALBEDO = rim * glow * 0.55;
		ALPHA = 0.0;
		PREMUL_ALPHA_FACTOR = 1.0;
	} else {
		d *= vec2(1.22, 1.12);
		float a = atan(d.y, d.x);
		float r = length(d) + (texture(noise, vec2(a * 0.32 + t * 0.02, t * 0.045)).r - 0.5) * 0.16;
		float m1 = mist(d, r, 0.55, 2.2);
		float m2 = mist(d, r, -0.30, 1.4);
		float band = smoothstep(0.42, 0.68, m1) * 0.75 + smoothstep(0.46, 0.74, m2) * 0.45;
		float inside = smoothstep(0.97, 0.84, r);
		float edge = exp(-pow((r - 0.87) / 0.055, 2.0)) * (0.65 + 0.7 * smoothstep(0.40, 0.65, m2));
		float air = exp(-max(r - 0.86, 0.0) * 13.0) * 0.32 * smoothstep(1.12, 0.95, r);
		float core = exp(-r * r * 7.0) * (0.55 + 0.45 * m1) * (0.9 + 0.1 * sin(t * 2.1));
		vec3 c = mix(deep, rim, clamp(band, 0.0, 1.0)) * inside;
		c += heart * (core * 1.05 + band * band * 0.30 * inside) + rim * edge * 1.9 + heart * edge * edge * 0.45 + rim * air;
		vec2 s = vec2(UV.x * 9.0, UV.y * 7.0 + t * 0.55);
		vec2 cell = floor(s);
		float dice = fract(sin(dot(cell, vec2(12.99, 78.23))) * 4375.5);
		vec2 in_ = fract(s) - 0.5 - vec2(sin(t * 1.7 + dice * 20.0) * 0.25, 0.0);
		float spark = step(0.80, dice) * smoothstep(0.09, 0.0, length(in_ * vec2(0.8, 1.0))) * smoothstep(1.10, 0.8, length(d));
		c += heart * spark * 1.6;
		ALBEDO = c;
		ALPHA = clamp(inside * 0.90 + edge * 0.4, 0.0, 0.95);
		PREMUL_ALPHA_FACTOR = 1.0;
	}
}
