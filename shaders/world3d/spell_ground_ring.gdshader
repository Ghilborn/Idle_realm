shader_type spatial;
// AAA Diablo 4 / Path of Exile 2 Expanding Ground Shockwave, Hazard Zone & Overhead Storm Rift (CombatFx, S5-22, v2).
// mode = 0: Crisp Frost Nova / Knockback dendritic ice fracture mandala (AgX-balanced so every rune & vein pops!)
// mode = 1: Atmospheric Meteor Rain smoldering ember target circle (clean thin fiery rim, subtle glowing fissures)
// mode = 2: Ominous swirling dark volcanic storm cloud / fiery sky-rift overhead (NO geometric star!)
render_mode unshaded, blend_premul_alpha, depth_draw_never, cull_disabled, shadows_disabled, fog_disabled;

uniform vec3 core_color : source_color = vec3(0.92, 0.98, 1.0);
uniform vec3 mid_color : source_color = vec3(0.42, 0.78, 1.0);
uniform vec3 edge_color : source_color = vec3(0.14, 0.38, 0.85);

instance uniform float power = 1.0;
instance uniform float life_u = 0.0;
instance uniform float age = 0.0;
instance uniform float phase = 0.0;
instance uniform float mode = 0.0; // 0 = nova, 1 = ground hazard rim, 2 = smoky overhead sky-rift

float snoise(vec2 p) {
	float v = sin(p.x * 1.31 + cos(p.y * 1.17 + 0.4)) * 0.44;
	v += cos(p.y * 1.53 - sin(p.x * 1.29 - 0.9)) * 0.34;
	v += sin((p.x + p.y) * 2.07 - cos(p.x - p.y) * 1.63) * 0.22;
	return v * 0.5 + 0.5;
}

float fbm(vec2 p) {
	return snoise(p) * 0.58 + snoise(p * 2.25 + vec2(4.1, -3.7)) * 0.28 + snoise(p * 4.6 + vec2(-2.9, 6.3)) * 0.14;
}

void fragment() {
	vec2 p = UV * 2.0 - 1.0;
	float r = length(p);
	if (r >= 1.0) {
		discard;
	}
	float ang = atan(p.y, p.x);
	float u = clamp(life_u, 0.0, 1.0);
	float t = age + phase * 9.3;

	if (mode < 0.5) {
		// --- Frost Nova / Shockwave Expanding Dendritic Mandala (crisp glacial blue, zero white wash!) ---
		float front_r = mix(0.14, 0.94, pow(max(u, 0.0001), 0.42));
		float n_ang = fbm(vec2(cos(ang) * 4.8 + phase * 6.0, sin(ang) * 4.8 + r * 3.8));
		float jagged_r = r + (n_ang - 0.5) * 0.095;

		float d_front = abs(jagged_r - front_r);
		float front_sharp = exp(-d_front * d_front * 340.0) * (1.0 - smoothstep(0.45, 0.96, u));
		float front_glow = exp(-d_front * d_front * 48.0) * (1.0 - smoothstep(0.35, 0.92, u));

		float inside = (1.0 - smoothstep(front_r - 0.04, front_r + 0.04, jagged_r)) * smoothstep(0.08, 0.24, r);
		float rays8 = abs(sin(ang * 4.0 + (n_ang - 0.5) * 1.85 + phase * 6.283));
		float rays16 = abs(sin(ang * 8.0 - (n_ang - 0.5) * 2.4 - r * 3.2));
		float cracks = (1.0 - smoothstep(0.015, 0.11, rays8)) * 0.82 + (1.0 - smoothstep(0.015, 0.09, rays16)) * 0.52;
		float ring_inner = exp(-pow(r - front_r * 0.56, 2.0) * 220.0) * (0.55 + 0.45 * sin(ang * 12.0 + t * 4.0));
		float frost_sheen = inside * (0.14 + 0.22 * n_ang) * smoothstep(0.05, 0.45, r) * (1.0 - smoothstep(0.55, 1.0, u));

		float rune_band = exp(-pow(r - (front_r - 0.09), 2.0) * 380.0);
		float rune_seg = step(0.34, fract((ang + 3.14159) / 6.28318 * 18.0 + t * 0.25)) * step(0.15, sin(ang * 36.0));
		float runes = rune_band * rune_seg * (1.0 - smoothstep(0.55, 1.0, u));

		float fade = smoothstep(0.0, 0.04, u) * (1.0 - smoothstep(0.68, 1.0, u));
		float ice_energy = (front_sharp * 1.15 + front_glow * 0.42 + cracks * inside * 0.65 + ring_inner * 0.52 + runes * 0.85) * fade;

		vec3 col = mix(edge_color * 1.25, mid_color * 1.55, smoothstep(0.10, 0.55, ice_energy));
		col = mix(col, core_color * 1.95, smoothstep(0.75, 1.25, front_sharp * 1.1 + runes * 0.55));

		float a_glaze = clamp(frost_sheen * 0.46 * fade, 0.0, 0.48);
		vec3 glaze_col = mix(edge_color * 0.28, mid_color * 0.48, n_ang);
		vec3 premul = glaze_col * a_glaze + col * ice_energy * power;
		float alpha = clamp(a_glaze + clamp(ice_energy * 0.20, 0.0, 0.30), 0.0, 0.78);

		if (alpha < 0.01 && length(premul) < 0.01) {
			discard;
		}
		ALBEDO = premul;
		ALPHA = alpha;
		PREMUL_ALPHA_FACTOR = 1.0;
	} else if (mode < 1.5) {
		// --- Meteor Rain Atmospheric Ground Hazard Rim (thin crisp molten perimeter + subtle ground fissures!) ---
		float n = fbm(p * 4.8 + vec2(t * 0.32, -t * 0.24) + phase * 7.0);
		float fade = smoothstep(0.0, 0.10, u) * (1.0 - smoothstep(0.76, 1.0, u));
		float pulse = 0.84 + 0.16 * sin(t * 7.5 + n * 4.0);

		float rim = exp(-pow(r - 0.90 + (n - 0.5) * 0.035, 2.0) * 520.0);
		float ticks = exp(-pow(r - 0.83, 2.0) * 620.0) * smoothstep(0.25, 0.65, sin(ang * 16.0 - t * 2.2));
		float cracks = pow(max(1.0 - abs(n * 2.0 - 1.0), 0.0001), 4.0) * (1.0 - smoothstep(0.55, 0.88, r));
		float soot = (1.0 - smoothstep(0.30, 0.88, r)) * (0.30 + 0.45 * n) * 0.42 * fade;

		float e = (rim * 0.95 + ticks * 0.55 + cracks * 0.58) * pulse * fade;
		vec3 fire_rgb = mix(edge_color * 1.35, mid_color * 1.75, smoothstep(0.15, 0.60, e));
		fire_rgb = mix(fire_rgb, core_color * 2.1, smoothstep(0.82, 1.35, e));

		ALBEDO = vec3(0.025, 0.014, 0.012) * soot + fire_rgb * e * power;
		ALPHA = clamp(soot + clamp(e * 0.14, 0.0, 0.22), 0.0, 0.65);
		PREMUL_ALPHA_FACTOR = 1.0;
	} else {
		// --- Swirling Dark Volcanic Sky-Rift / Storm Vortex Overhead (NO geometric star!) ---
		float swirl_a = ang + r * 3.4 - t * 2.2;
		vec2 sp = vec2(cos(swirl_a) * r * 2.8, sin(swirl_a) * r * 2.8) + vec2(t * 0.25, -t * 0.18);
		float n1 = fbm(sp + phase * 6.0);
		float n2 = fbm(sp * 2.1 - vec2(t * 0.6, -t * 0.5));
		float fade = smoothstep(0.0, 0.12, u) * (1.0 - smoothstep(0.75, 1.0, u));
		float cloud_mask = (1.0 - smoothstep(0.35, 0.96, r + (n1 - 0.5) * 0.28)) * fade;
		if (cloud_mask < 0.015) {
			discard;
		}
		float rift_vein = pow(max(1.0 - abs(n2 * 2.0 - 1.0), 0.0001), 3.0) * (1.0 - smoothstep(0.25, 0.82, r));
		float core_ember = exp(-r * r * 5.2) * (0.55 + 0.45 * n1);
		vec3 cloud_col = vec3(0.035, 0.022, 0.026) * cloud_mask;
		vec3 fire_col = mix(edge_color * 1.45, mid_color * 1.85, clamp(core_ember + rift_vein, 0.0, 1.0)) * (core_ember * 0.85 + rift_vein * 1.15) * fade;
		ALBEDO = cloud_col * 0.82 + fire_col * power;
		ALPHA = clamp(cloud_mask * 0.84, 0.0, 0.88);
		PREMUL_ALPHA_FACTOR = 1.0;
	}
}
