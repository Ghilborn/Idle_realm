shader_type spatial;
// AAA Diablo 4 / Path of Exile 2 Subtle Cobblestone Rime-Frost Web & Smoldering Meteor Zone (CombatFx, S5-22, v3).
// mode = 0: Frost Nova delicate crystalline rime-frost cracks creeping over cobblestones (NO bright neon circle!)
// mode = 1: Meteor Rain subtle charred ash & smoldering ember perimeter (NO glowing orange neon pizza!)
render_mode unshaded, blend_premul_alpha, depth_draw_never, cull_disabled, shadows_disabled, fog_disabled;

uniform vec3 core_color : source_color = vec3(0.92, 0.98, 1.0);
uniform vec3 mid_color : source_color = vec3(0.36, 0.76, 1.0);
uniform vec3 edge_color : source_color = vec3(0.10, 0.32, 0.78);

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

float fbm(vec2 p) {
	return vnoise2(p) * 0.56 + vnoise2(p * 2.25 + vec2(4.1, -3.7)) * 0.28 + vnoise2(p * 4.6 + vec2(-2.9, 6.3)) * 0.16;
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
		// Subtle realistic crystalline rime-frost creeping across the actual cobblestones!
		float front_r = mix(0.14, 0.96, pow(max(u, 0.0001), 0.40));
		float n_crisp = fbm(p * 6.8 + phase * 9.0);
		float n_fine = vnoise2(p * 16.0 - phase * 4.0);
		float jagged_r = r + (n_crisp - 0.5) * 0.14;

		float d_front = abs(jagged_r - front_r);
		float front_wave = exp(-d_front * d_front * 280.0) * (1.0 - smoothstep(0.32, 0.80, u));
		float inside = (1.0 - smoothstep(front_r - 0.06, front_r + 0.04, jagged_r)) * smoothstep(0.10, 0.26, r);

		// Organic dendritic ice fractures (true hash ridge cracks, NOT uniform geometric spokes!)
		float ridge1 = pow(max(1.0 - abs(n_crisp * 2.0 - 1.0), 0.0001), 3.8);
		float ridge2 = pow(max(1.0 - abs(n_fine * 2.0 - 1.0), 0.0001), 4.2) * 0.65;
		float frost_veins = (ridge1 + ridge2) * inside;
		float rime_glaze = inside * smoothstep(0.34, 0.78, n_crisp) * 0.34;

		float fade = smoothstep(0.0, 0.04, u) * (1.0 - smoothstep(0.66, 1.0, u));
		float e = (front_wave * 0.78 + frost_veins * 0.68) * fade;

		vec3 col = mix(edge_color * 0.95, mid_color * 1.25, smoothstep(0.08, 0.55, e));
		col = mix(col, core_color * 1.65, smoothstep(0.65, 1.15, front_wave * 0.9 + ridge1 * inside * 0.6));

		float a_glaze = clamp(rime_glaze * fade, 0.0, 0.38);
		vec3 glaze_col = mix(edge_color * 0.22, mid_color * 0.38, n_fine);
		vec3 premul = glaze_col * a_glaze + col * e * power;
		float alpha = clamp(a_glaze + clamp(e * 0.14, 0.0, 0.22), 0.0, 0.62);
		if (alpha < 0.01 && length(premul) < 0.01) {
			discard;
		}
		ALBEDO = premul;
		ALPHA = alpha;
		PREMUL_ALPHA_FACTOR = 1.0;
	} else {
		// Subtle smoldering meteor impact zone (dark soot + hairline cooling ember cracks — ZERO neon orange circle!)
		float n = fbm(p * 5.6 + phase * 7.0);
		float fade = smoothstep(0.0, 0.14, u) * (1.0 - smoothstep(0.76, 1.0, u));
		float soot = (1.0 - smoothstep(0.28, 0.92, r + (n - 0.5) * 0.26)) * (0.35 + 0.45 * n) * 0.42 * fade;
		float cracks = pow(max(1.0 - abs(n * 2.0 - 1.0), 0.0001), 4.6) * (1.0 - smoothstep(0.35, 0.88, r));
		float ember_rim = exp(-pow(r - 0.88 + (n - 0.5) * 0.06, 2.0) * 620.0) * smoothstep(0.38, 0.72, n) * 0.45;
		float e = (cracks * 0.65 + ember_rim) * fade * (0.78 + 0.22 * sin(t * 6.5 + n * 5.0));

		vec3 fire_rgb = mix(edge_color * 1.25, mid_color * 1.65, smoothstep(0.12, 0.58, e));
		ALBEDO = vec3(0.022, 0.014, 0.012) * soot + fire_rgb * e * power;
		ALPHA = clamp(soot + clamp(e * 0.10, 0.0, 0.16), 0.0, 0.55);
		PREMUL_ALPHA_FACTOR = 1.0;
	}
}
