shader_type spatial;
// Sculpted multi-shell volumetric spell projectile head (CombatFx, S5-22, v3).
// Smooth silhouette feathering eliminates any geometric shell edge while domain-warped
// turbulence carves razor-sharp licking flame tongues around a blinding white-gold core.
render_mode unshaded, blend_premul_alpha, depth_draw_never, cull_disabled, shadows_disabled, fog_disabled;

global uniform float w3_voxel;

uniform vec3 core_color : source_color = vec3(1.0, 0.96, 0.84);
uniform vec3 mid_color : source_color = vec3(1.0, 0.54, 0.09);
uniform vec3 edge_color : source_color = vec3(0.83, 0.15, 0.02);
uniform vec3 smoke_color : source_color = vec3(0.07, 0.04, 0.05);

instance uniform float power = 1.0;
instance uniform float age = 0.0;
instance uniform float phase = 0.0;
instance uniform float flare = 0.0;

varying float v_shell;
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
	v += noise2(p * 2.13 + vec2(7.4, 3.1)) * 0.30;
	v += noise2(p * 4.47 + vec2(13.2, 19.7)) * 0.16;
	return v;
}

void vertex() {
	v_shell = COLOR.r;
	float t = age + phase * 11.3;
	float tail = UV.y;
	float twist = UV.x * 6.2831853 + tail * 5.6 - t * 14.0;
	float n1 = sin(twist) * 0.55 + sin(twist * 2.0 + tail * 9.0 - t * 20.0) * 0.35;
	float n2 = cos(UV.x * 18.8495 - tail * 12.0 + t * 18.0);
	float amp = mix(0.018, 0.17, v_shell) * smoothstep(0.04, 0.74, tail) * (1.0 + flare * 1.45);
	vec3 disp = NORMAL * (n1 * 0.65 + n2 * 0.35) * amp;
	disp += NORMAL * (sin(UV.x * 12.566 + tail * 12.0 - t * 15.0) * 0.14 * flare * (0.35 + v_shell));
	disp.y += smoothstep(0.22, 1.0, tail) * mix(0.01, 0.12, v_shell) * (0.65 + 0.35 * sin(t * 16.0 + UV.x * 6.283));
	VERTEX += disp;
	v_norm = normalize((MODELVIEW_MATRIX * vec4(NORMAL, 0.0)).xyz);
	v_view = normalize(-(MODELVIEW_MATRIX * vec4(VERTEX, 1.0)).xyz);
}

void fragment() {
	vec2 uv = UV;
	if (w3_voxel > 0.0) {
		float step_uv = clamp(w3_voxel * 1.4, 0.03, 0.12);
		uv = floor(uv / step_uv) * step_uv + step_uv * 0.5;
	}
	float t = age + phase * 11.3;
	float tail = uv.y;
	float ndv = abs(dot(normalize(v_norm), normalize(v_view)));
	// Soft view-angle feather prevents any geometric shell silhouette from ever showing.
	float soft_rim = smoothstep(0.10, 0.56, ndv);

	// Seamless domain-warped flame turbulence flowing swiftly nose -> tail.
	float ang = uv.x * 6.2831853;
	vec2 ring = vec2(cos(ang), sin(ang));
	vec2 base_p = vec2(ring.x * 2.2 + tail * 1.4, tail * 5.8 - t * 8.2 + ring.y * 2.2);
	vec2 warp = vec2(fbm(base_p + vec2(3.1, 7.2)), fbm(base_p * 1.45 + vec2(11.7, -t * 3.4))) - 0.5;
	float flame_n = fbm(base_p + warp * 1.55 + vec2(phase * 3.1, 0.0));
	float ridge = pow(clamp(1.0 - abs(flame_n * 2.0 - 1.0), 0.0, 1.0), 1.7);

	float alpha = 0.0;
	vec3 col = vec3(0.0);

	if (v_shell < 0.25) {
		// Shell 0: silky boiling white-gold plasma nucleus (noise-feathered rim -> zero polygon facets).
		float nose_hot = smoothstep(0.84, 0.04, tail);
		float core_mask = smoothstep(0.32, 0.80, ndv + (flame_n - 0.5) * 0.28) * nose_hot;
		float hot = clamp(ndv * 0.78 + (1.0 - tail) * 0.42 + (flame_n - 0.5) * 0.38, 0.0, 1.0);
		// it boils: white-gold cells between orange seams, darker towards its rim (polish of 2026-12-31: it was one flat white disc)
		float seam = smoothstep(0.30, 0.62, flame_n) * smoothstep(0.10, 0.75, ndv);
		vec3 ramp = mix(mix(edge_color * 1.2, mid_color * 1.15, smoothstep(0.10, 0.50, ndv)), core_color * 1.25, smoothstep(0.50, 1.02, hot * (0.40 + 0.75 * seam)));
		col = ramp * (1.0 + 0.45 * flare);
		alpha = core_mask * 0.98;
	} else if (v_shell < 0.75) {
		// Shell 1: roaring molten fire mantle with crisp turbulent licking tongues.
		float body = smoothstep(0.94, 0.14, tail + (flame_n - 0.5) * (0.56 + 0.32 * flare));
		float thresh = 0.32 + tail * 0.36 + flare * 0.08;
		float erosion = smoothstep(thresh, thresh + 0.15, flame_n + (1.0 - tail) * 0.24 + ridge * 0.22);
		alpha = body * erosion * smoothstep(0.16, 0.52, ndv + (flame_n - 0.5) * 0.55) * 0.92;
		float heat = clamp((1.0 - tail) * 0.72 + flame_n * 0.48 + ridge * 0.28 - (1.0 - ndv) * 0.36, 0.0, 1.0);
		vec3 c1 = mix(edge_color * 1.35, mid_color * 1.35, smoothstep(0.24, 0.66, heat));
		col = mix(c1, core_color * 1.45, smoothstep(0.74, 1.06, heat - 0.55 * smoothstep(0.42, 0.60, 1.0 - flame_n)));
	} else {
		// Shell 2: wispy licking outer flame tips & dark smoky crimson curls (strong turbulent break-up on impact!).
		float thresh = 0.48 + tail * 0.24 + flare * 0.12;
		float tongues = smoothstep(thresh, thresh + 0.14, flame_n + ridge * 0.26);
		float nose_cut = smoothstep(0.08, 0.28, tail) * smoothstep(0.96, 0.56, tail);
		float feather = smoothstep(0.28 + flare * 0.10, 0.74, ndv);
		alpha = tongues * nose_cut * feather * (0.72 - 0.18 * flare);
		float heat = clamp(flame_n * 0.80 + ridge * 0.25 - tail * 0.48, 0.0, 1.0);
		vec3 tip_col = mix(smoke_color * 1.2, edge_color * 1.55, smoothstep(0.14, 0.44, heat));
		col = mix(tip_col, mid_color * 1.60, smoothstep(0.48, 0.86, heat));
	}

	float vis = clamp(power, 0.0, 2.5);
	alpha = clamp(alpha * min(vis, 1.0), 0.0, 1.0);
	ALBEDO = col * alpha * (0.82 + 0.18 * vis);
	ALPHA = alpha;
	PREMUL_ALPHA_FACTOR = 1.0;
}
