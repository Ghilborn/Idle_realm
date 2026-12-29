shader_type spatial;
// AAA Diablo 4 / Path of Exile 2 Ornate Arcane Summoning Pentagram & Healing Mandala (CombatFx, S5-22).
// mode = 0: Occult/Arcane Summoning Sigil (rotating counter-spinning rune rings, 6-point hexagram, pulsing center)
// mode = 1: Radiant Healing / Cure Blessing Mandala (blooming botanical/sacred filigree lotus & golden halo)
render_mode unshaded, blend_premul_alpha, depth_draw_never, cull_disabled, shadows_disabled, fog_disabled;

uniform vec3 core_color : source_color = vec3(0.94, 0.86, 1.0);
uniform vec3 mid_color : source_color = vec3(0.62, 0.30, 1.0);
uniform vec3 edge_color : source_color = vec3(0.28, 0.08, 0.56);

instance uniform float power = 1.0;
instance uniform float life_u = 0.0;
instance uniform float age = 0.0;
instance uniform float phase = 0.0;
instance uniform float mode = 0.0; // 0 = arcane summon sigil, 1 = sacred healing mandala

// Distance to regular triangle edges (used twice rotated 180 deg to form crisp 6-point arcane hexagram!)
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
	float fade = smoothstep(0.0, 0.12, u) * (1.0 - smoothstep(0.76, 1.0, u));

	if (mode < 0.5) {
		// --- Arcane Summoning Sigil ---
		float charge = smoothstep(0.0, 0.58, u);
		float flash = exp(-pow((u - 0.58) * 8.0, 2.0));

		// Outer double geometric circle + rotating glyph ticks
		float ring_out = exp(-pow(r - 0.90, 2.0) * 750.0);
		float ring_mid = exp(-pow(r - 0.74, 2.0) * 850.0);
		float ring_in = exp(-pow(r - 0.36, 2.0) * 720.0);

		float glyph_band = smoothstep(0.75, 0.78, r) * (1.0 - smoothstep(0.86, 0.89, r));
		float g_ang = ang - t * 0.75;
		float g_cell = fract((g_ang + 3.14159) / 6.28318 * 16.0);
		float g_bars = step(0.18, g_cell) * step(g_cell, 0.82) * step(0.25, abs(sin(g_ang * 24.0 + r * 35.0)));
		float glyphs = glyph_band * g_bars * 0.95;

		// Counter-rotating crisp 6-pointed hexagram inside r = 0.74!
		vec2 p_star = rot2(p, t * 0.45);
		float d_tri1 = tri_edges(p_star, 0.62);
		float d_tri2 = tri_edges(vec2(p_star.x, -p_star.y), 0.62);
		float hexagram = (1.0 - smoothstep(0.008, 0.032, min(d_tri1, d_tri2))) * (1.0 - smoothstep(0.72, 0.76, r));

		// 6 glowing ritual vertex orbs on the star points
		float a6 = mod(ang - t * 0.45 + 3.14159 / 6.0, 6.2831853 / 6.0) - 3.14159 / 6.0;
		vec2 node_p = vec2(cos(a6) * r - 0.72, sin(a6) * r);
		float nodes = exp(-dot(node_p, node_p) * 280.0);

		float core_well = exp(-r * r * 6.5) * (0.28 + 0.55 * charge + 1.35 * flash);
		float dark_void = (1.0 - smoothstep(0.25, 0.76, r)) * 0.52 * fade * (0.65 + 0.35 * charge);

		float e = (ring_out * 1.15 + ring_mid * 0.95 + ring_in * 0.85 + glyphs * 0.92 + hexagram * 1.18 + nodes * 1.35 + core_well) * (0.72 + 0.55 * charge + 0.95 * flash) * fade;
		vec3 col = mix(edge_color * 1.65, mid_color * 2.25, smoothstep(0.15, 0.62, e));
		col = mix(col, core_color * 2.95, smoothstep(0.85, 1.65, e + flash * 0.6));

		ALBEDO = vec3(0.035, 0.012, 0.065) * dark_void + col * e * power;
		ALPHA = clamp(dark_void + clamp(e * 0.18, 0.0, 0.25), 0.0, 0.78);
		PREMUL_ALPHA_FACTOR = 1.0;
	} else {
		// --- Sacred Healing / Cure Ground Mandala ---
		float bloom = smoothstep(0.0, 0.22, u);
		float rr = r / max(mix(0.45, 1.0, bloom), 0.1);
		if (rr >= 1.0) {
			discard;
		}
		float ring1 = exp(-pow(rr - 0.88, 2.0) * 520.0);
		float ring2 = exp(-pow(rr - 0.54, 2.0) * 480.0);
		// Delicate 8-petal glowing sacred lotus curves!
		float pet_r = 0.56 + 0.24 * abs(sin(ang * 4.0 + t * 0.65));
		float petals = exp(-pow(rr - pet_r, 2.0) * 420.0);
		float rays = pow(max(0.5 + 0.5 * cos(ang * 8.0 - t * 1.1), 0.0001), 4.0) * (1.0 - smoothstep(0.35, 0.92, rr)) * smoothstep(0.12, 0.38, rr);
		float center_glow = exp(-rr * rr * 5.0) * 0.65;

		float pulse = 0.84 + 0.16 * sin(t * 6.0 - rr * 5.0);
		float e = (ring1 * 1.05 + ring2 * 0.85 + petals * 1.15 + rays * 0.52 + center_glow) * pulse * fade;
		vec3 col = mix(edge_color * 1.45, mid_color * 2.05, smoothstep(0.12, 0.55, e));
		col = mix(col, core_color * 2.75, smoothstep(0.75, 1.35, e));

		ALBEDO = col * e * power;
		ALPHA = 0.0; // Pure luminous blessing light on cobblestones (never darkens floor!)
		PREMUL_ALPHA_FACTOR = 1.0;
	}
}
