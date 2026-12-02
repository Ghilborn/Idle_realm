// Continuous smooth desert dune, sunken oasis lakebed, AND Corrupted Oasis scorched crater bowl shader.
// Samples seamless world-space sand albedo (extracted directly from terrain.png SHORE_SAND)
// and optional 256x256 voxel wind-ripple normal map (desert_ripple_normal.png, with procedural
// ripple fallback). At flat level 0 (normal = up), output color matches SHORE_SAND 1:1 with
// zero color jump; windward slopes lift to pale sunlit cream-gold, leeward slip-faces shade
// to warm golden-ochre, negative submerged oasis lakebeds darken/dampen smoothly with depth,
// and Corrupted Oasis craters transform continuously into dark cracked volcanic charcoal/obsidian
// earth (#231d1f..#382f32) with organic soot-streaked feathering out into sunlit golden desert sand.
shader_type canvas_item;

uniform sampler2D sand_albedo : repeat_enable, filter_linear_mipmap;
uniform sampler2D ripple_normal : repeat_enable, filter_linear_mipmap;
uniform float has_ripple_normal = 0.0;

uniform sampler2D scorch_tex : repeat_disable, filter_linear;
uniform float has_scorch = 0.0;
uniform vec2 scorch_origin = vec2(0.0);
uniform float scorch_size = 19.0;

uniform vec3 sunlit_tint = vec3(1.10, 1.09, 1.06);
uniform vec3 shade_tint = vec3(0.74, 0.66, 0.54);
uniform vec3 crest_glow = vec3(1.13, 1.11, 1.04);
uniform vec3 sky_fill = vec3(0.95, 0.97, 1.03);
uniform vec3 wet_rim_tint = vec3(0.82, 0.76, 0.65);
uniform vec3 deep_bed_tint = vec3(0.40, 0.54, 0.52);
uniform float ripple_scale = 0.45;
uniform float ripple_strength = 0.34;
uniform float ridge_cos = 0.8829;
uniform float ridge_sin = 0.4695;

varying vec2 world_cell;
varying vec4 dune_data;  // r,g = macro normal xy (0..1), b = signed height (0.5 = 0, >0.5 raised, <0.5 sunken), a = edge alpha

void vertex() {
	world_cell = UV;
	dune_data = COLOR;
}

vec2 procedural_ripple(vec2 p) {
	float w = sin(p.y * 0.45 + sin(p.x * 0.35) * 0.9) * 0.35;
	float a = (p.x + w) * 6.28318;
	float b = (p.x * 1.85 - p.y * 0.32 + w * 0.6) * 6.28318;
	float dx = cos(a + 0.3 * sin(a)) * 0.72 + cos(b) * 0.28;
	float dy = sin(p.y * 0.45) * 0.14 - cos(b) * 0.09;
	return vec2(dx, dy) * 0.55;
}

float s_hash(vec2 p) {
	vec3 p3 = fract(vec3(p.xyx) * 0.1031);
	p3 += dot(p3, p3.yzx + 33.33);
	return fract((p3.x + p3.y) * p3.z);
}

vec2 s_hash2(vec2 p) {
	return vec2(s_hash(p), s_hash(p + vec2(41.7, 23.1)));
}

float s_vnoise(vec2 p) {
	vec2 i = floor(p);
	vec2 f = fract(p);
	vec2 u = f * f * (3.0 - 2.0 * f);
	float a = s_hash(i);
	float b = s_hash(i + vec2(1.0, 0.0));
	float c = s_hash(i + vec2(0.0, 1.0));
	float d = s_hash(i + vec2(1.0, 1.0));
	return mix(mix(a, b, u.x), mix(c, d, u.x), u.y);
}

float s_fbm(vec2 p) {
	float v = s_vnoise(p) * 0.62;
	v += s_vnoise(p * 2.07 + vec2(13.7, 7.1)) * 0.38;
	return v;
}

// Voronoi polygonal plate bisector distance (returns (edge_dist, cell_hash)) for volcanic mudcracks.
vec2 voronoi_cracks(vec2 p) {
	vec2 n = floor(p);
	vec2 f = fract(p);
	float d1 = 8.0;
	float d2 = 8.0;
	float ch = 0.0;
	for (int j = -1; j <= 1; j++) {
		for (int i = -1; i <= 1; i++) {
			vec2 g = vec2(float(i), float(j));
			vec2 o = 0.16 + 0.68 * s_hash2(n + g);
			vec2 r = g + o - f;
			float d = length(r);
			if (d < d1) {
				d2 = d1;
				d1 = d;
				ch = s_hash(n + g + vec2(9.2, 5.4));
			} else if (d < d2) {
				d2 = d;
			}
		}
	}
	return vec2((d2 - d1) * 0.5, ch);
}

void fragment() {
	float alpha = dune_data.a;
	if (alpha <= 0.002) {
		discard;
	}

	// Sample continuous per-chunk scorch field (0 = clean golden desert, 1 = solid scorched crater bowl).
	float scorch_raw = 0.0;
	if (has_scorch > 0.5) {
		vec2 suv = (world_cell - scorch_origin + vec2(0.5)) / scorch_size;
		scorch_raw = texture(scorch_tex, clamp(suv, vec2(0.0), vec2(1.0))).r;
	}

	// World-space sand albedo (3x2 seamless torus unwrapped from terrain.png SHORE_SAND).
	vec2 sand_uv = (world_cell + vec2(0.5)) / vec2(3.0, 2.0);
	vec3 base = texture(sand_albedo, sand_uv).rgb;

	// Reconstruct macro analytical surface normal (z up, world cell axes).
	vec2 nxy = dune_data.rg * 2.0 - 1.0;
	float nz = sqrt(max(0.04, 1.0 - dot(nxy, nxy)));
	vec3 n_macro = normalize(vec3(nxy, nz));

	// Signed height decoded around 0.5: h_pos in [0..1] for raised dunes, h_sub in [0..1] for sunken bowls.
	float h_pos = clamp((dune_data.b - 0.5) * 2.0, 0.0, 1.0);
	float h_sub = clamp((0.5 - dune_data.b) * 2.0, 0.0, 1.0);
	float dry_mask = 1.0 - smoothstep(0.0, 0.14, h_sub);

	// Rotate into wind/ridge coordinates for wind-ripple micro-normals (dry dunes only).
	vec2 rp = vec2(
		world_cell.x * ridge_cos - world_cell.y * ridge_sin,
		world_cell.x * ridge_sin + world_cell.y * ridge_cos
	) * ripple_scale;

	vec2 micro_xy;
	if (has_ripple_normal > 0.5) {
		vec3 nm = texture(ripple_normal, rp).rgb * 2.0 - 1.0;
		micro_xy = nm.xy;
	} else {
		micro_xy = procedural_ripple(rp);
	}

	// Rotate micro-normal perturbation back into world axes and blend with macro normal.
	vec2 m_world = vec2(
		micro_xy.x * ridge_cos + micro_xy.y * ridge_sin,
		-micro_xy.x * ridge_sin + micro_xy.y * ridge_cos
	);
	float slope_mag = clamp(length(nxy) * 1.4, 0.0, 1.0);
	float scorch_dry = 1.0 - smoothstep(0.15, 0.65, scorch_raw);
	float rip_w = ripple_strength * smoothstep(0.02, 0.22, h_pos + slope_mag * 0.35) * dry_mask * scorch_dry;
	vec3 n = normalize(vec3(n_macro.xy + m_world * rip_w, n_macro.z));

	// Cycles-matched warm upper-left sun key light.
	// Neutral at flat slope (dl = 0 -> grade = 1.0) so flat ground matches SHORE_SAND exactly!
	vec3 sun_dir = normalize(vec3(-0.46, 0.56, 0.69));
	float dl = dot(n, sun_dir) - sun_dir.z;
	vec3 grade = vec3(1.0);
	if (dl >= 0.0) {
		grade = mix(vec3(1.0), sunlit_tint, smoothstep(0.0, 0.28, dl));
	} else {
		grade = mix(vec3(1.0), shade_tint, smoothstep(0.0, 0.40, -dl));
		grade = mix(grade, grade * sky_fill, smoothstep(0.08, 0.40, -dl) * 0.16);
	}

	// Crisp pale cream-gold ridge crest highlight on upper sunlit ridges.
	float crest_w = smoothstep(0.50, 0.95, h_pos) * smoothstep(-0.04, 0.22, dl) * scorch_dry;
	grade = mix(grade, crest_glow, crest_w * 0.42);

	// Smoothly match flat SHORE_SAND right at zero relief so edges blend with zero seam.
	float relief_blend = smoothstep(0.0, 0.10, h_pos + h_sub + slope_mag * 0.25);
	vec3 col = clamp(base * mix(vec3(1.0), grade, relief_blend), vec3(0.0), vec3(1.0));

	// Submerged oasis lakebed darkening/dampening (suppressed cleanly inside dry scorched crater bowls!).
	float oasis_wet_mask = 1.0 - smoothstep(0.02, 0.24, scorch_raw);
	if (h_sub > 0.001 && oasis_wet_mask > 0.001) {
		float wet_w = smoothstep(0.0, 0.26, h_sub);
		float deep_w = smoothstep(0.18, 0.92, h_sub);
		vec3 bed_tint = mix(vec3(1.0), wet_rim_tint, wet_w);
		bed_tint = mix(bed_tint, deep_bed_tint, deep_w);
		float sub_light = 1.0 + clamp(dl, -0.35, 0.30) * 0.65;
		vec3 wet_col = clamp(base * bed_tint * sub_light, vec3(0.0), vec3(1.0));
		col = mix(col, wet_col, oasis_wet_mask);
	}

	// Subtle sunlit silica sparkle on upper sunlit dry dune slopes (non-scorched sand only).
	float glint_hash = fract(sin(dot(floor(world_cell * 16.0), vec2(127.1, 311.7))) * 43758.5453);
	float glint = step(0.993, glint_hash) * smoothstep(0.0, 0.2, dl) * smoothstep(0.25, 0.7, h_pos) * 0.12 * dry_mask * scorch_dry;
	col = clamp(col + vec3(1.0, 0.97, 0.88) * glint, vec3(0.0), vec3(1.0));

	// Corrupted Oasis scorched crater bowl: rich cracked charred volcanic charcoal/ash earth inside the bowl,
	// feathering organically through soot-streaked dusky tan sand out into clean golden desert sand.
	if (scorch_raw > 0.002) {
		float sn_macro = s_fbm(world_cell * 0.36 + vec2(4.1, 9.7));
		float sn_fine = s_fbm(world_cell * 1.35 + vec2(17.3, 2.9));
		float sn_grit = s_vnoise(world_cell * 4.2 + vec2(31.4, 12.8));
		vec2 crack_warp = vec2(sn_macro - 0.5, sn_fine - 0.5) * 0.32;

		// Two-scale Voronoi volcanic mudcracks & heat-baked basalt fissure network.
		vec2 v1 = voronoi_cracks(world_cell * 0.95 + crack_warp);
		vec2 v2 = voronoi_cracks(world_cell * 2.25 + crack_warp * 1.3);
		float main_crack = 1.0 - smoothstep(0.018, 0.105, v1.x);
		float fine_crack = (1.0 - smoothstep(0.012, 0.070, v2.x)) * 0.55;
		float crack = clamp(main_crack + fine_crack, 0.0, 1.0);
		float lip_bevel = smoothstep(0.075, 0.145, v1.x) * (1.0 - smoothstep(0.145, 0.23, v1.x));

		// Rich volcanic charcoal/ash palette (#231d1f .. #382f32) with per-plate tonal shift & fine ash grit.
		vec3 char_deep = vec3(0.137, 0.114, 0.122);  // #231d1f
		vec3 char_mid = vec3(0.188, 0.157, 0.169);   // #30282b
		vec3 char_ash = vec3(0.228, 0.192, 0.200);   // #3a3133
		vec3 fissure_col = vec3(0.055, 0.043, 0.051); // #0e0b0d
		float plate_tone = clamp(v1.y * 0.45 + sn_macro * 0.35 + sn_grit * 0.20, 0.0, 1.0);
		vec3 scorched = mix(char_deep, char_mid, smoothstep(0.15, 0.65, plate_tone));
		scorched = mix(scorched, char_ash, smoothstep(0.55, 0.92, plate_tone) * 0.72 + lip_bevel * 0.25);

		// Downhill crater bowl 3D slope shading (sunlit far rim ash vs shadowed near lip).
		float dl_bowl = dot(n_macro, sun_dir) - sun_dir.z;
		float bowl_light = clamp(1.0 + dl_bowl * 0.88, 0.62, 1.36);
		// Deepen floor slightly toward the bottom of the empty sunken crater bowl.
		float depth_shade = mix(1.0, 0.80, smoothstep(0.08, 0.90, h_sub));
		scorched *= bowl_light * depth_shade;

		// Carve crisp dark volcanic fissure cracks + subtle warm ember heat deep inside the crater bowl floor.
		vec3 crack_tint = fissure_col + vec3(0.11, 0.022, 0.018) * smoothstep(0.58, 0.95, h_sub) * main_crack;
		scorched = mix(scorched, crack_tint, crack * 0.86);

		// Two-stage organic feathering (ZERO hard circular edge!):
		//   1) Outer soot_veil: dusts golden desert sand into soot-streaked dusky tan sand.
		//   2) Inner scorch_core: full solid cracked volcanic charcoal earth inside r <= ~10..11.
		float band_noise = (sn_macro - 0.5) * 0.34 + (sn_fine - 0.5) * 0.18;
		float mid_env = smoothstep(0.0, 0.20, scorch_raw) * (1.0 - smoothstep(0.84, 0.99, scorch_raw));
		float soot_veil = smoothstep(0.02, 0.50, scorch_raw + band_noise * 0.85 * mid_env) * smoothstep(0.004, 0.08, scorch_raw);
		float scorch_core = smoothstep(0.28, 0.74, scorch_raw + band_noise * mid_env);

		vec3 dusky_sand = col * mix(vec3(1.0), vec3(0.54, 0.45, 0.40), soot_veil * 0.76);
		// Faint ash cracks begin emerging in the outer soot transition before full charcoal solidifies.
		dusky_sand = mix(dusky_sand, fissure_col * 1.6, crack * soot_veil * (1.0 - scorch_core) * 0.34);
		col = clamp(mix(dusky_sand, scorched, scorch_core), vec3(0.0), vec3(1.0));
	}

	COLOR = vec4(col, alpha);
}
