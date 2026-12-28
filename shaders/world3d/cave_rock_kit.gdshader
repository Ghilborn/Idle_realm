shader_type spatial;
// Underground Mine Rock Kit Shader (S5-10 / S5-11: scripts/world3d/cave_3d.gd).
// Drives the owner-approved Mountains v6 rock kit (mk_outcrop_a, mk_buttress_a, mk_boulder_a..d, mk_rubble_a)
// inside underground mines using the shared 2048px object-space normal/AO sheet (mk_rock_n.png),
// albedo sheet (mk_rock_c.png, neutralizing outdoor green moss for subterranean stone), and view-aligned
// repeating micro-grain (mk_grain.png).
// Rich dark charcoal-granite subterranean stone lit by one winning warm torch pool + cool dark slate shadows,
// with smooth top-back void fade above ~1.5-cell walls and exact --voxel=0.0625 block-size parity.
render_mode ambient_light_disabled, cull_back;

global uniform vec4 w3_grid_rect;
global uniform float w3_voxel;
global uniform sampler2D w3_grid : filter_linear, repeat_disable;
global uniform vec4 w3_hero;

uniform sampler2D rock_n : repeat_disable, filter_linear_mipmap_anisotropic; // object-space normal XYZ + Cycles AO in W
uniform sampler2D rock_c : source_color, repeat_disable, filter_linear_mipmap_anisotropic; // albedo RGB + outdoor moss in A
uniform sampler2D grain : repeat_enable, filter_linear_mipmap_anisotropic; // view-aligned micro-grain normal XY + tone Z

uniform vec3 rock_tint = vec3(0.40, 0.40, 0.41);
uniform vec3 ambient_col = vec3(0.068, 0.108, 0.202);
uniform vec3 ore_col = vec3(0.96, 0.58, 0.24);
uniform float ore_amount = 0.26;
uniform float lava_glow = 0.0;

const vec3 TO_CAMERA = vec3(0.6123724, 0.5, 0.6123724);
const vec3 RIGHT_ = vec3(0.70710678, 0.0, -0.70710678);
const vec3 UP_ = vec3(-0.35355339, 0.8660254, -0.35355339);
const float HOLE_R = 4.2;

varying vec3 at_;
varying flat vec3 ax;
varying flat vec3 ay;
varying flat vec3 az;
varying flat float foot;
varying flat float dice;
varying flat float tall;
varying flat float mirrored;
varying flat float is_rim;
varying flat float v_eye;

void vertex() {
	at_ = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	ax = normalize(MODEL_MATRIX[0].xyz);
	ay = normalize(MODEL_MATRIX[1].xyz);
	az = normalize(MODEL_MATRIX[2].xyz);
	foot = INSTANCE_CUSTOM.x;
	dice = INSTANCE_CUSTOM.y;
	tall = max(INSTANCE_CUSTOM.z, 0.25);
	float flags = INSTANCE_CUSTOM.w;
	is_rim = flags >= 1.5 ? 1.0 : 0.0;
	mirrored = mod(flags, 2.0) >= 0.5 ? 1.0 : 0.0;
	v_eye = dot(INV_VIEW_MATRIX[2].xyz, TO_CAMERA) > 0.999 ? 1.0 : 0.0;
}

void fragment() {
	// Hero cutout dither when behind tall rock walls
	if (is_rim < 0.5 && w3_hero.w > 0.0 && v_eye > 0.5 && at_.y > w3_hero.y + 0.45) {
		vec3 d_hero = at_ - w3_hero.xyz - vec3(0.0, 0.9, 0.0);
		if (dot(d_hero, TO_CAMERA) > 0.35) {
			float dist2 = length(vec2(dot(d_hero, RIGHT_), dot(d_hero, UP_)));
			float hole_off = 0.92 * (1.0 - smoothstep(0.75, 1.0, dist2 / HOLE_R));
			if (hole_off > 0.01) {
				const float BAYER[16] = {0.0, 8.0, 2.0, 10.0, 12.0, 4.0, 14.0, 6.0, 3.0, 11.0, 1.0, 9.0, 15.0, 7.0, 13.0, 5.0};
				int px = int(FRAGCOORD.x) % 4;
				int py = int(FRAGCOORD.y) % 4;
				if ((BAYER[py * 4 + px] + 0.5) / 16.0 < hole_off) {
					discard;
				}
			}
		}
	}

	vec2 uv = UV;
	vec3 at = at_;
	float block = 1.0;
	vec3 tilt = vec3(0.0);
	bool blocky = w3_voxel > 0.0;

	if (blocky) {
		// Exact rock_kit.gdshader --voxel=0.0625 block-size snapping
		vec3 fn = normalize((INV_VIEW_MATRIX * vec4(NORMAL, 0.0)).xyz);
		vec3 cell = floor((at - fn * w3_voxel * 0.5) / w3_voxel);
		vec3 d = (cell + 0.5) * w3_voxel - at;
		d -= fn * dot(d, fn);
		vec3 px = dFdx(at_);
		vec3 py = dFdy(at_);
		float xx = dot(px, px);
		float xy = dot(px, py);
		float yy = dot(py, py);
		float det = max(xx * yy - xy * xy, 1e-12);
		vec2 k = vec2(yy * dot(d, px) - xy * dot(d, py), xx * dot(d, py) - xy * dot(d, px)) / det;
		uv += dFdx(UV) * k.x + dFdy(UV) * k.y;
		at += d;
		float rnd = fract(sin(dot(cell, vec3(12.9898, 78.233, 37.719))) * 43758.5453);
		vec3 q = -d / (w3_voxel * 0.5);
		float rim = max(abs(q.x), max(abs(q.y), abs(q.z)));
		block = (0.90 + 0.20 * rnd) * mix(1.0, 0.75, smoothstep(0.70, 0.98, rim));
		tilt = q * smoothstep(0.55, 1.0, rim) * 0.5;
	}

	vec4 a = texture(rock_n, uv);
	vec4 c = texture(rock_c, uv);
	vec3 o = a.xyz * 2.0 - 1.0;
	o.x *= 1.0 - 2.0 * mirrored;
	vec3 wn = normalize(ax * o.x + ay * o.y + az * o.z);

	// View-aligned repeating micro-grain scaled for underground mine distance (zero stretching!)
	vec2 seen = vec2(dot(at, RIGHT_), dot(at, UP_));
	vec3 g = texture(grain, vec2(seen.x, -seen.y) * 0.42 + dice).xyz;
	vec3 bn = normalize(wn + (RIGHT_ * (g.x * 2.0 - 1.0) + UP_ * (g.y * 2.0 - 1.0)) * 0.88);

	float high = at.y - foot;

	// Neutralize outdoor green meadow moss (c.a) into dark damp subterranean cavern slate while preserving
	// 100% of the sculpted mountain granite ribs, fractured slabs, mineral ochre veins, and runoff streaks!
	float moss = clamp(c.a, 0.0, 1.0);
	const vec3 LUMA = vec3(0.30, 0.59, 0.11);
	float cl = dot(c.rgb, LUMA);
	vec3 stone_c = mix(c.rgb, vec3(cl) * vec3(0.84, 0.86, 0.90) * 0.84, clamp(moss * 1.18, 0.0, 1.0));

	// Rich subterranean granite value (crisp torchlit amber ridges + deep sculptural crevices, zero pale blowout!)
	vec3 style_hue = rock_tint / max(dot(rock_tint, LUMA), 0.15);
	vec3 alb = stone_c * (0.34 + 1.26 * g.z) * style_hue * 0.80;
	alb *= 0.90 + 0.20 * fract(dice * 7.3);
	alb *= mix(vec3(1.04, 0.99, 0.94), vec3(0.95, 0.98, 1.04), fract(dice * 3.7));

	// Earthy ground-contact patina & darkening right at the wall-to-floor foot
	float foot_t = smoothstep(-0.04, 0.26, high);
	alb *= mix(vec3(0.52, 0.46, 0.40), vec3(1.0), foot_t);

	// Rich baked Cycles crevice/crack AO from mk_rock_n.a
	float ao = clamp(a.w * mix(0.58, 1.0, smoothstep(-0.04, 0.18, high / tall)), 0.06, 1.0);
	float ao_curve = ao * ao * 0.55 + ao * 0.45;

	// Subtle exposed metallic ore glints on weathered rib ridges in mid-wall bands
	float ore_glint = 0.0;
	if (ore_amount > 0.01 && is_rim < 0.5) {
		float band = smoothstep(0.22, 0.48, high) * (1.0 - smoothstep(1.15, 1.52, high));
		float speck = smoothstep(0.78, 0.94, g.z) * smoothstep(0.52, 0.85, ao) * smoothstep(0.32, 0.76, fract(sin(dot(floor(at * 5.0), vec3(12.9, 78.2, 37.7))) * 43758.5));
		ore_glint = clamp(speck * band * ore_amount * 1.15, 0.0, 0.48);
		alb = mix(alb, ore_col * 0.65, ore_glint * 0.60);
	}

	alb *= block;
	if (blocky) {
		bn = normalize(wn + tilt);
	}

	// --- Strictly monotonic black void fade on upper crests of tall back walls (~1.5-cell height rule!) ---
	// Monotonic in at.y so a steep upper lip can NEVER float detached above a blacked-out lower shelf!
	float void_fade = 0.0;
	if (is_rim < 0.5) {
		float base_fade = smoothstep(1.48, 1.96, at.y);
		float back_boost = smoothstep(0.32, -0.22, dot(wn, TO_CAMERA)) * smoothstep(1.18, 1.62, at.y) * 0.48;
		void_fade = clamp(base_fade + back_boost, 0.0, 1.0);
	}

	// --- Underground Directional LightGrid Warm Torchlight + Cool Slate Cavern Ambient ---
	// Smaller normal offset on foreground rims (0.12 vs 0.32) prevents rim boulders in adjacent rooms
	// behind a thin divider wall from reaching across into this room's torchlight!
	vec2 g_at = at.xz + wn.xz * mix(0.32, 0.12, is_rim);
	vec2 g_uv = (g_at - w3_grid_rect.xy) * w3_grid_rect.z;
	vec2 g_edge = smoothstep(vec2(0.01), vec2(0.08), g_uv) * smoothstep(vec2(0.99), vec2(0.92), g_uv);
	float in_grid = g_edge.x * g_edge.y;

	vec2 eps = vec2(1.35 * w3_grid_rect.z, 0.0);
	vec3 l0 = texture(w3_grid, clamp(g_uv, vec2(0.01), vec2(0.99))).rgb * w3_grid_rect.w * in_grid;
	vec3 lpx = texture(w3_grid, clamp(g_uv + eps.xy, vec2(0.01), vec2(0.99))).rgb * w3_grid_rect.w * in_grid;
	vec3 lnx = texture(w3_grid, clamp(g_uv - eps.xy, vec2(0.01), vec2(0.99))).rgb * w3_grid_rect.w * in_grid;
	vec3 lpz = texture(w3_grid, clamp(g_uv + eps.yx, vec2(0.01), vec2(0.99))).rgb * w3_grid_rect.w * in_grid;
	vec3 lnz = texture(w3_grid, clamp(g_uv - eps.yx, vec2(0.01), vec2(0.99))).rgb * w3_grid_rect.w * in_grid;

	// Strictly wall-occluded light-proximity envelope using local LightGrid l0 (NEVER sample across walls!):
	// Inside any lit chamber (including cool-shadowed front rims & corners), LightGrid delivers smooth falloff;
	// behind solid rock walls in disconnected unlit corridors, l0 drops to 0 -> pure pitch-black #000000 void!
	float local_luma = dot(l0, LUMA);
	float room_vis = smoothstep(0.015, 0.14, local_luma);

	vec2 grad = vec2(dot(lpx - lnx, LUMA), dot(lpz - lnz, LUMA));
	float g_len = length(grad);
	vec3 l_dir = normalize(vec3(grad.x, max(0.32 * g_len, 0.08) + clamp(1.14 - at.y, -0.35, 0.65) * 0.28, grad.y));

	// Crisp raking diffuse across faceted mountain slabs & clefts with cinematic warm highlight compression
	float ndotl = dot(bn, l_dir);
	float wrap_diff = clamp(ndotl * 1.06 + 0.22, 0.06, 1.48);
	float h_falloff = exp(-max(at.y - 1.40, 0.0) * 0.42);
	vec3 warm_raw = l0 * wrap_diff * h_falloff * 1.3;
	vec3 warm_diff = warm_raw / (1.0 + dot(warm_raw, LUMA) * 0.38);  // (by its brightness, not each colour by itself: firelight stays orange)

	// Subtle matte granite mineral glint & grazing rim (zero wet-plastic sheen!)
	vec3 half_v = normalize(l_dir + TO_CAMERA);
	float fres = pow(1.0 - max(dot(bn, TO_CAMERA), 0.0), 3.0);
	float rough = mix(0.90, 0.36, ore_glint);
	float spec_pow = mix(38.0, 92.0, ore_glint);
	float spec = pow(max(dot(bn, half_v), 0.0), spec_pow) * (0.12 + 0.18 * fres + 0.72 * ore_glint);
	vec3 shine = (l0 / (vec3(1.0) + l0 * 0.45)) * spec * h_falloff * ao_curve;

	// Cool blue-slate cavern ambient inside active lit chambers; pure black void in distant unlit corridors!
	float near_fire = smoothstep(0.0, 0.28, dot(l0, LUMA));
	float cool_dir = clamp(dot(bn, normalize(vec3(-0.42, 0.78, -0.48))) * 0.96 + 0.34, 0.12, 1.45);
	vec3 cool_amb = ambient_col * mix(0.76, 1.32, near_fire) * cool_dir * mix(0.22, 1.34, ao_curve) * room_vis;
	float rim_catch = pow(max(bn.y, 0.0), 1.8) * (1.0 - void_fade);
	cool_amb += ambient_col * vec3(0.90, 1.04, 1.22) * rim_catch * mix(0.32, 0.72, near_fire) * ao_curve * room_vis;

	float fire_luma = dot(warm_diff, LUMA);
	float cool_luma = dot(cool_amb, LUMA);
	float fire_share = fire_luma / (fire_luma + cool_luma * 2.15 + 0.03);
	vec3 final_alb = mix(vec3(dot(alb, LUMA)) * vec3(0.76, 0.88, 1.12), alb, clamp(fire_share * 1.45 + 0.18, 0.0, 1.0));

	vec3 total_lit = cool_amb + warm_diff * mix(0.20, 1.0, ao_curve);
	if (blocky) {
		total_lit *= 0.94 + 0.14 * max(dot(bn, vec3(-0.35, 0.82, -0.35)), -0.35);
	}

	float vis = (1.0 - void_fade) * smoothstep(0.005, 0.055, local_luma);
	vis = vis * vis;

	ALBEDO = final_alb * vis;
	ROUGHNESS = rough;
	SPECULAR = 0.15;
	NORMAL = normalize((VIEW_MATRIX * vec4(bn, 0.0)).xyz);
	EMISSION = (final_alb * total_lit + shine) * vis;
}

void light() {
	// Underground mines are sealed from outdoor sunlight/moonlight; all lighting comes from EMISSION.
}
