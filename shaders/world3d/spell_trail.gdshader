shader_type spatial;
// Dynamic sweeping fire-and-smoke ribbon wake for spells (CombatFx, S5-22, v2).
// Domain-warped crisp licking fire filaments near the head transitioning into dark
// rolling, amber-underlit charcoal smoke clouds in the wake.
render_mode unshaded, blend_premul_alpha, depth_draw_never, cull_disabled, shadows_disabled, fog_disabled;

global uniform vec3 w3_sky;
global uniform float w3_voxel;

uniform vec3 core_color : source_color = vec3(1.0, 0.96, 0.84);
uniform vec3 mid_color : source_color = vec3(1.0, 0.54, 0.09);
uniform vec3 edge_color : source_color = vec3(0.83, 0.15, 0.02);
uniform vec3 smoke_color : source_color = vec3(0.06, 0.04, 0.05);

instance uniform float power = 1.0;
instance uniform float age = 0.0;
instance uniform float phase = 0.0;

uint stir(uint n) {
	n = (n ^ 61u) ^ (n >> 16u);
	n *= 9u;
	n = n ^ (n >> 4u);
	n *= 668265261u;
	return n ^ (n >> 15u);
}

float cell(vec2 p) {
	return float(stir(uint(int(floor(p.x)) + 100000) + stir(uint(int(floor(p.y)) + 100000))) & 65535u) / 65535.0;
}

float noise2(vec2 p) {
	vec2 i = floor(p);
	vec2 f = fract(p);
	f = f * f * (3.0 - 2.0 * f);
	return mix(
		mix(cell(i), cell(i + vec2(1.0, 0.0)), f.x),
		mix(cell(i + vec2(0.0, 1.0)), cell(i + vec2(1.0, 1.0)), f.x),
		f.y
	);
}

float fbm(vec2 p) {
	float v = noise2(p) * 0.54;
	v += noise2(p * 2.17 + vec2(5.1, 11.3)) * 0.30;
	v += noise2(p * 4.51 + vec2(17.8, 2.7)) * 0.16;
	return v;
}

void fragment() {
	vec2 uv = UV;
	if (w3_voxel > 0.0) {
		float step_uv = clamp(w3_voxel * 1.2, 0.025, 0.10);
		uv = floor(uv / step_uv) * step_uv + step_uv * 0.5;
	}
	float t = age + phase * 7.13;
	float along = uv.x;
	float across = uv.y * 2.0 - 1.0;

	float swirl = sin(along * 14.0 - t * 16.0 + phase * 6.283) * 0.22 * smoothstep(0.04, 0.72, along);
	float dist = abs(across + swirl);

	// Domain-warped turbulence for razor-crisp whipping fire tendrils + billowing smoke puffs.
	vec2 fp = vec2(along * 6.2 - t * 6.4, across * 2.6 + phase * 4.3);
	vec2 fwarp = vec2(fbm(fp + vec2(2.3, 5.1)), fbm(fp * 1.5 - vec2(t * 2.1, 8.7))) - 0.5;
	float n_fire = fbm(fp + fwarp * 1.35);
	float n_smoke = fbm(vec2(along * 3.6 - t * 2.1, across * 2.2 + phase * 9.1) + fwarp * 0.65);

	float head_in = smoothstep(0.0, 0.055, along);
	float tail_out = smoothstep(1.0, 0.25, along);

	// --- Layer 1: Rich dark charcoal smoke plumes (billowing behind fire, warmly backlit near head) ---
	float smoke_width = mix(0.42, 0.96, smoothstep(0.14, 0.85, along));
	float smoke_shape = smoothstep(smoke_width, smoke_width * 0.26, dist + (n_smoke - 0.5) * 0.44);
	float smoke_density = smoke_shape * smoothstep(0.12, 0.36, along) * smoothstep(1.0, 0.42, along) * smoothstep(0.32, 0.62, n_smoke);
	float warm_underlit = smoothstep(0.68, 0.16, along) * smoothstep(0.75, 0.10, dist);
	vec3 smoke_rgb = smoke_color * (0.40 + w3_sky * 2.0) + edge_color * warm_underlit * (0.48 + 0.40 * n_fire);
	float a_smoke = clamp(smoke_density * 0.50, 0.0, 0.55);

	// --- Layer 2: Sculpted molten plasma & helical flame ribbons (tight erosion -> sharp licks!) ---
	float fire_width = mix(0.66, 0.24, smoothstep(0.0, 0.62, along));
	float fire_core = smoothstep(fire_width, fire_width * 0.28, dist + (n_fire - 0.5) * 0.44);
	float fire_len = smoothstep(0.70, 0.06, along + (n_fire - 0.5) * 0.34);
	float helix = smoothstep(0.18, 0.03, abs(across - sin(along * 18.0 - t * 20.0) * 0.34 * smoothstep(0.0, 0.48, along))) * smoothstep(0.62, 0.04, along);
	float crisp_cut = smoothstep(0.33 + along * 0.30, 0.43 + along * 0.27, n_fire + (1.0 - along) * 0.26);
	float fire_mask = clamp((fire_core * fire_len * crisp_cut + helix * 0.68) * head_in, 0.0, 1.0);
	float heat = clamp((1.0 - along * 1.45) * 0.78 + n_fire * 0.42 + helix * 0.38 - dist * 0.42, 0.0, 1.0);
	vec3 fire_rgb = mix(edge_color * 1.55, mid_color * 2.15, smoothstep(0.18, 0.56, heat));
	fire_rgb = mix(fire_rgb, core_color * 2.65, smoothstep(0.64, 0.92, heat));
	float a_fire = clamp(fire_mask * 0.94, 0.0, 0.96);

	vec3 premul = fire_rgb * a_fire + (1.0 - a_fire) * (smoke_rgb * a_smoke);
	float alpha = a_fire + (1.0 - a_fire) * a_smoke;
	float vis = clamp(power, 0.0, 2.0);
	ALBEDO = premul * tail_out * vis;
	ALPHA = clamp(alpha * tail_out * min(vis, 1.0), 0.0, 1.0);
	PREMUL_ALPHA_FACTOR = 1.0;
}
