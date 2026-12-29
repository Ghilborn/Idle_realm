shader_type spatial;
// AAA Diablo 4 / Path of Exile 2 Dark Abyssal Occult Summoning Rift & Fine Etched Sigil (CombatFx, S5-22, v3).
// High-contrast ink-black swirling void pool carved with razor-fine eldritch amethyst & spectral-bone runes
// (ZERO washed-out neon purple glow or white blowout!).
render_mode unshaded, blend_premul_alpha, depth_draw_never, cull_disabled, shadows_disabled, fog_disabled;

uniform vec3 core_color : source_color = vec3(0.90, 0.86, 1.0);
uniform vec3 mid_color : source_color = vec3(0.56, 0.24, 0.96);
uniform vec3 edge_color : source_color = vec3(0.24, 0.06, 0.52);

instance uniform float power = 1.0;
instance uniform float life_u = 0.0;
instance uniform float age = 0.0;
instance uniform float phase = 0.0;
instance uniform float mode = 0.0;

float hash21(vec2 p) {
	p = fract(p * vec2(123.34, 456.21));
	p += dot(p, p + 45.32);
	return fract(p.x * p.y);
}

float vnoise2(vec2 p) {
	vec2 i = floor(p);
	vec2 f = fract(p);
	f = f * f * (3.0 - 2.0 * f);
	return mix(
		mix(hash21(i), hash21(i + vec2(1.0, 0.0)), f.x),
		mix(hash21(i + vec2(0.0, 1.0)), hash21(i + vec2(1.0, 1.0)), f.x),
		f.y
	);
}

float tri_edges(vec2 p, float rad) {
	float k = 1.7320508;
	p.x = abs(p.x) - rad;
	p.y = p.y + rad / k;
	if (p.x + k * p.y > 0.0) {
		p = vec2(p.x - k * p.y, -k * p.x - p.y) * 0.5;
	}
	p.x -= clamp(p.x, -2.0 * rad, 0.0);
	return abs(length(p) * sign(p.y));
}

vec2 rot2(vec2 p, float a) {
	float c = cos(a);
	float s = sin(a);
	return vec2(p.x * c - p.y * s, p.x * s + p.y * c);
}

void fragment() {
	vec2 p = UV * 2.0 - 1.0;
	float r = length(p);
	if (r >= 1.0) {
		discard;
	}
	float ang = atan(p.y, p.x);
	float u = clamp(life_u, 0.0, 1.0);
	float t = age + phase * 6.283;
	float fade = smoothstep(0.0, 0.14, u) * (1.0 - smoothstep(0.76, 1.0, u));
	float charge = smoothstep(0.0, 0.58, u);
	float flash = exp(-pow((u - 0.58) * 9.0, 2.0));

	// Swirling ink-black abyssal void pit opening across the cobblestones!
	float swirl_a = ang + r * 2.8 - t * 1.6;
	float n_void = vnoise2(vec2(cos(swirl_a) * r * 3.8, sin(swirl_a) * r * 3.8) + vec2(t * 0.4, -t * 0.3));
	float void_mask = (1.0 - smoothstep(0.32, 0.90, r + (n_void - 0.5) * 0.22)) * fade;
	float a_void = clamp(void_mask * (0.72 + 0.18 * charge), 0.0, 0.86);

	// Razor-thin precision-etched occult circles & counter-rotating hexagram!
	float ring_out = exp(-pow(r - 0.88, 2.0) * 1850.0);
	float ring_mid = exp(-pow(r - 0.74, 2.0) * 2100.0);
	float ring_in = exp(-pow(r - 0.38, 2.0) * 1650.0);

	float glyph_band = smoothstep(0.76, 0.78, r) * (1.0 - smoothstep(0.85, 0.87, r));
	float g_ang = ang - t * 0.55;
	float g_cell = fract((g_ang + 3.14159) / 6.28318 * 18.0);
	float g_bars = step(0.22, g_cell) * step(g_cell, 0.78) * step(0.30, abs(sin(g_ang * 27.0 + r * 38.0)));
	float glyphs = glyph_band * g_bars * 0.78;

	vec2 p_star = rot2(p, t * 0.38);
	float d_tri1 = tri_edges(p_star, 0.61);
	float d_tri2 = tri_edges(vec2(p_star.x, -p_star.y), 0.61);
	float hexagram = (1.0 - smoothstep(0.005, 0.020, min(d_tri1, d_tri2))) * (1.0 - smoothstep(0.72, 0.75, r));

	// Subtle eldritch cracks veining inward through the dark void pit
	float void_vein = pow(max(1.0 - abs(n_void * 2.0 - 1.0), 0.0001), 4.2) * (1.0 - smoothstep(0.20, 0.72, r));

	float line_e = (ring_out * 0.95 + ring_mid * 0.80 + ring_in * 0.68 + glyphs * 0.72 + hexagram * 0.92 + void_vein * 0.75)
		* (0.65 + 0.45 * charge + 0.65 * flash) * fade;

	vec3 rune_col = mix(edge_color * 1.45, mid_color * 1.85, smoothstep(0.10, 0.62, line_e));
	rune_col = mix(rune_col, core_color * 2.15, smoothstep(0.82, 1.45, line_e + flash * 0.45));

	vec3 void_rgb = vec3(0.015, 0.006, 0.032) * a_void;
	ALBEDO = void_rgb + rune_col * line_e * power;
	ALPHA = clamp(a_void + clamp(line_e * 0.20, 0.0, 0.25), 0.0, 0.90);
	PREMUL_ALPHA_FACTOR = 1.0;
}
