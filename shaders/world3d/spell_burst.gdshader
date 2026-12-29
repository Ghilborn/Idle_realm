shader_type spatial;
// AAA volumetric multi-lobe pyroclastic explosion & rising smoke plume (CombatFx, S5-22, v6).
// Driven by a 7-lobe clustered sphere mesh: COLOR.r = lobe tier (0 = inner core, 1 = outer billowing crown),
// COLOR.g = per-lobe random phase [0..1], COLOR.b = lobe height bias [0..1].
// Premultiplied alpha allows blinding incandescent white-gold plasma fissures to burn right inside
// rolling dark-charcoal soot clouds — the signature AgX contrast of AAA fireballs.
render_mode unshaded, blend_premul_alpha, depth_draw_never, cull_disabled, shadows_disabled, fog_disabled;

global uniform vec3 w3_sky;
global uniform float w3_voxel;

uniform vec3 core_color : source_color = vec3(1.0, 0.96, 0.84);
uniform vec3 mid_color : source_color = vec3(1.0, 0.50, 0.08);
uniform vec3 edge_color : source_color = vec3(0.84, 0.14, 0.02);
uniform vec3 smoke_color : source_color = vec3(0.055, 0.042, 0.048);

instance uniform float power = 1.0;
instance uniform float burst_u = 0.0;   // 0..1 normalized explosion lifetime (~0.88s)
instance uniform float age = 0.0;
instance uniform float phase = 0.0;

varying float v_tier;
varying float v_lobe;
varying float v_hbias;
varying vec3 v_local;
varying vec3 v_norm;
varying vec3 v_view;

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
	v += noise2(p * 2.11 + vec2(7.3, 4.1)) * 0.30;
	v += noise2(p * 4.37 + vec2(15.7, 11.9)) * 0.16;
	return v;
}

void vertex() {
	v_tier = COLOR.r;
	v_lobe = COLOR.g;
	v_hbias = COLOR.b;

	float u = clamp(burst_u, 0.0, 1.0);
	float t = age * 2.6 + (phase + v_lobe) * 9.7;

	// Fast violent initial snap, then buoyant decelerating billow.
	float expand = mix(0.28, 1.24, pow(u, 0.42)) * mix(0.76, 1.18, v_tier);
	// Outer billows roll outward and rise thermally as smoke forms.
	vec3 pos = VERTEX * expand;
	pos.y += (0.14 + 0.58 * v_hbias) * pow(u, 0.72);

	// Boiling cauliflower displacement along vertex normal (stronger as fire turns to churning smoke).
	float ang1 = UV.x * 6.2831853 + v_lobe * 6.2831853;
	float ang2 = UV.y * 6.2831853 - t * 1.4;
	float boil = sin(ang1 * 3.0 + ang2 * 2.0) * 0.50 + cos(ang1 * 5.0 - ang2 * 3.0 + t) * 0.32 + sin(ang2 * 4.0 + t * 1.8) * 0.18;
	float disp_amp = mix(0.08, 0.24, v_tier) * (0.45 + 0.85 * u);
	pos += NORMAL * (boil * disp_amp);

	VERTEX = pos;
	v_local = pos;
	v_norm = normalize((MODELVIEW_MATRIX * vec4(NORMAL, 0.0)).xyz);
	v_view = normalize(-(MODELVIEW_MATRIX * vec4(VERTEX, 1.0)).xyz);
}

void fragment() {
	vec2 uv = UV;
	if (w3_voxel > 0.0) {
		float step_uv = clamp(w3_voxel * 1.3, 0.03, 0.11);
		uv = floor(uv / step_uv) * step_uv + step_uv * 0.5;
	}
	float u = clamp(burst_u, 0.0, 1.0);
	float t = age + (phase + v_lobe) * 5.3;
	float ndv = abs(dot(normalize(v_norm), normalize(v_view)));

	// Seamless spherical-band domain-warped billowing noise (churns outward/upward).
	float ang = uv.x * 6.2831853;
	vec2 p = vec2(cos(ang) * 2.1 + v_lobe * 4.7, uv.y * 4.4 - t * 2.4 + sin(ang) * 2.1);
	vec2 warp = vec2(fbm(p + vec2(2.1, 6.4)), fbm(p * 1.45 + vec2(11.3, -t * 1.5))) - 0.5;
	float n = fbm(p + warp * 1.65);
	float ridge = pow(clamp(1.0 - abs(n * 2.0 - 1.0), 0.0, 1.0), 1.85);

	// Soft spherical feather so lobe edges dissolve into volumetric billows (zero hard sphere rims!).
	float rim_soft = smoothstep(0.14 + u * 0.16, 0.66, ndv + (n - 0.5) * 0.36);

	// --- Heat & Soot Evolution across burst_u (AgX-calibrated: ZERO clipped white marshmallow!) ---
	// Inner core (v_tier=0) flashes bright gold-white briefly (u < 0.22), while outer billowing lobes (v_tier=1)
	// immediately churn into dark volcanic charcoal smoke torn open by roaring molten orange-crimson fire cracks!
	float is_core = 1.0 - smoothstep(0.0, 0.55, v_tier);
	float core_bias = is_core * 0.52 + (1.0 - v_hbias) * 0.14;
	float heat_decay = clamp(0.88 - u * 1.15 + core_bias + (n - 0.50) * 0.68 + ridge * 0.42 - (1.0 - ndv) * 0.38, 0.0, 1.15);

	// --- Layer 1: Dense Rolling Dark Charcoal Smoke (strongest on outer lobes right from ignition!) ---
	float smoke_life = smoothstep(0.04, 0.16, u) * (1.0 - smoothstep(0.56, 1.0, u + (0.5 - n) * 0.30));
	float smoke_cut = smoothstep(0.24 + u * 0.26, 0.52 + u * 0.20, n + rim_soft * 0.28);
	float a_smoke = smoke_life * smoke_cut * rim_soft * mix(0.28, 0.90, v_tier);
	// Warm crimson-amber under-lighting from the dying fireball core inside the dark soot billows!
	float backlit = smoothstep(0.76, 0.10, u) * smoothstep(0.16, 0.80, ndv) * (0.35 + 0.65 * ridge);
	vec3 smoke_rgb = smoke_color * (0.28 + w3_sky * 1.2) + edge_color * backlit * (0.55 + 0.45 * (1.0 - v_tier));

	// --- Layer 2: Sculpted Molten Fire & Incandescent Fissures (carved tightly so dark soot contrasts!) ---
	float fire_thresh = mix(0.28, 0.80, smoothstep(0.06, 0.68, u)) - core_bias * 0.34 + v_tier * 0.14;
	float fire_mask = smoothstep(fire_thresh, fire_thresh + 0.14, n + ridge * 0.46 + (1.0 - u) * 0.22);
	float fire_fade = (1.0 - smoothstep(0.36, 0.80, u)) * smoothstep(0.0, 0.025, u + 0.025);
	float a_fire = clamp(fire_mask * fire_fade * smoothstep(0.18, 0.66, ndv + ridge * 0.20), 0.0, 0.94);

	// Rich AgX-calibrated 4-stop blackbody ramp (deep ruby -> fiery orange -> molten gold -> hot core).
	vec3 f1 = mix(edge_color * 1.25, mid_color * 1.72, smoothstep(0.16, 0.54, heat_decay));
	vec3 fire_rgb = mix(f1, core_color * 2.15, smoothstep(0.68, 1.05, heat_decay) * (0.35 + 0.65 * is_core));
	// Crisp brief ignition flash ONLY in first 0.09s (u < 0.10) on the inner core!
	float flash_punch = exp(-u * 14.0) * (0.85 * is_core + 0.20);
	fire_rgb *= (1.0 + flash_punch);

	// Composite fire glowing THROUGH dark smoke (premultiplied alpha).
	vec3 premul = fire_rgb * a_fire + (1.0 - a_fire) * (smoke_rgb * a_smoke);
	float alpha = a_fire + (1.0 - a_fire) * a_smoke;

	float vis = clamp(power, 0.0, 1.6);
	ALBEDO = premul * vis;
	ALPHA = clamp(alpha * min(vis, 1.0), 0.0, 1.0);
	PREMUL_ALPHA_FACTOR = 1.0;
}
