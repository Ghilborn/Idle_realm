// Continuous smooth desert dune & sunken oasis lakebed shader.
// Samples seamless world-space sand albedo (extracted directly from terrain.png SHORE_SAND)
// and optional 256x256 voxel wind-ripple normal map (desert_ripple_normal.png, with procedural
// ripple fallback). At flat level 0 (normal = up), output color matches SHORE_SAND 1:1 with
// zero color jump; windward slopes lift to pale sunlit cream-gold, leeward slip-faces shade
// to warm golden-ochre, and negative submerged oasis lakebeds darken/dampen smoothly with depth
// (wet golden sand near rim -> rich wet ochre-teal bed at bottom) beneath translucent WaterView.
shader_type canvas_item;

uniform sampler2D sand_albedo : repeat_enable, filter_linear_mipmap;
uniform sampler2D ripple_normal : repeat_enable, filter_linear_mipmap;
uniform float has_ripple_normal = 0.0;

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

void fragment() {
	float alpha = dune_data.a;
	if (alpha <= 0.002) {
		discard;
	}

	// World-space sand albedo (3x2 seamless torus unwrapped from terrain.png SHORE_SAND).
	vec2 sand_uv = (world_cell + vec2(0.5)) / vec2(3.0, 2.0);
	vec3 base = texture(sand_albedo, sand_uv).rgb;

	// Reconstruct macro analytical surface normal (z up, world cell axes).
	vec2 nxy = dune_data.rg * 2.0 - 1.0;
	float nz = sqrt(max(0.04, 1.0 - dot(nxy, nxy)));
	vec3 n_macro = normalize(vec3(nxy, nz));

	// Signed height decoded around 0.5: h_pos in [0..1] for raised dunes, h_sub in [0..1] for sunken lakebeds.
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
	float rip_w = ripple_strength * smoothstep(0.02, 0.22, h_pos + slope_mag * 0.35) * dry_mask;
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
	float crest_w = smoothstep(0.50, 0.95, h_pos) * smoothstep(-0.04, 0.22, dl);
	grade = mix(grade, crest_glow, crest_w * 0.42);

	// Smoothly match flat SHORE_SAND right at zero relief so edges blend with zero seam.
	float relief_blend = smoothstep(0.0, 0.10, h_pos + h_sub + slope_mag * 0.25);
	vec3 col = clamp(base * mix(vec3(1.0), grade, relief_blend), vec3(0.0), vec3(1.0));

	// Submerged oasis lakebed darkening/dampening: wet golden sand at rim -> rich ochre-teal floor at depth.
	if (h_sub > 0.001) {
		float wet_w = smoothstep(0.0, 0.26, h_sub);
		float deep_w = smoothstep(0.18, 0.92, h_sub);
		vec3 bed_tint = mix(vec3(1.0), wet_rim_tint, wet_w);
		bed_tint = mix(bed_tint, deep_bed_tint, deep_w);
		// Underwater slope lighting emphasizes the 3D sunken far bank descending into the pool.
		float sub_light = 1.0 + clamp(dl, -0.35, 0.30) * 0.65;
		col = clamp(base * bed_tint * sub_light, vec3(0.0), vec3(1.0));
	}

	// Subtle sunlit silica sparkle on upper sunlit dry dune slopes.
	float glint_hash = fract(sin(dot(floor(world_cell * 16.0), vec2(127.1, 311.7))) * 43758.5453);
	float glint = step(0.993, glint_hash) * smoothstep(0.0, 0.2, dl) * smoothstep(0.25, 0.7, h_pos) * 0.12 * dry_mask;
	col = clamp(col + vec3(1.0, 0.97, 0.88) * glint, vec3(0.0), vec3(1.0));

	COLOR = vec4(col, alpha);
}
