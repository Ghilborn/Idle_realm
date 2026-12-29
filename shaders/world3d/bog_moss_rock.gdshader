shader_type spatial;
// AAA Lush Moss-Blanketed Wet Swamp Cavern Rock Shader (S5-13, BogOasis3D, v7 — lush velvety wall moss!).
// Dark damp charcoal-brown cavern rock blanketed in thick, velvety, cascading dark-emerald & olive moss mats,
// vertical hanging moss curtains dripping down crevices, fuzzy velvety Fresnel rim on moss cushions,
// and wet dark glossy stone peeking through crevices (matched directly to Swamp Cave reference art!).
render_mode ambient_light_disabled, cull_disabled;

global uniform vec4 w3_grid_rect;
global uniform sampler2D w3_grid : filter_linear, repeat_disable;

uniform sampler2D rock_n : repeat_disable, filter_linear_mipmap_anisotropic;
uniform sampler2D rock_c : source_color, repeat_disable, filter_linear_mipmap_anisotropic;
uniform sampler2D grain : repeat_enable, filter_linear_mipmap_anisotropic;

uniform vec3 rock_tint = vec3(0.145, 0.148, 0.145);
uniform vec3 moss_deep = vec3(0.036, 0.088, 0.034);
uniform vec3 moss_mid = vec3(0.072, 0.148, 0.052);
uniform vec3 moss_tip = vec3(0.125, 0.215, 0.075);
uniform vec3 ambient_col = vec3(0.118, 0.148, 0.142);

const vec3 TO_CAMERA = vec3(0.6123724, 0.5, 0.6123724);
const vec3 RIGHT_ = vec3(0.70710678, 0.0, -0.70710678);
const vec3 UP_ = vec3(-0.35355339, 0.8660254, -0.35355339);
const vec3 LUMA = vec3(0.30, 0.59, 0.11);

varying vec3 at_;
varying vec3 geo_wn;
varying flat vec3 ax;
varying flat vec3 ay;
varying flat vec3 az;
varying flat float foot;
varying flat float dice;
varying flat float tall;
varying flat float mirrored;
varying flat float cutaway_mode;
varying flat float stalag_mode;

float h21(vec2 p) {
	p = fract(p * vec2(127.1, 311.7));
	p += dot(p, p + 34.1);
	return fract(p.x * p.y);
}

float vn(vec2 p) {
	vec2 i = floor(p);
	vec2 f = fract(p);
	vec2 u = f * f * (3.0 - 2.0 * f);
	return mix(mix(h21(i), h21(i + vec2(1.0, 0.0)), u.x), mix(h21(i + vec2(0.0, 1.0)), h21(i + vec2(1.0, 1.0)), u.x), u.y);
}

void vertex() {
	at_ = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	geo_wn = normalize((MODEL_MATRIX * vec4(NORMAL, 0.0)).xyz);
	ax = normalize(MODEL_MATRIX[0].xyz);
	ay = normalize(MODEL_MATRIX[1].xyz);
	az = normalize(MODEL_MATRIX[2].xyz);
	foot = INSTANCE_CUSTOM.x;
	dice = INSTANCE_CUSTOM.y;
	tall = max(INSTANCE_CUSTOM.z, 0.25);
	float flags = INSTANCE_CUSTOM.w;
	mirrored = mod(flags, 2.0) >= 0.5 ? 1.0 : 0.0;
	cutaway_mode = mod(floor(flags * 0.5), 2.0) >= 0.5 ? 1.0 : 0.0;
	stalag_mode = flags >= 3.5 ? 1.0 : 0.0;
}

void fragment() {
	vec3 at = at_;
	vec4 a = texture(rock_n, UV);
	vec4 c = texture(rock_c, UV);
	vec3 o = a.xyz * 2.0 - 1.0;
	o.x *= 1.0 - 2.0 * mirrored;
	vec3 mk_wn = normalize(ax * o.x + ay * o.y + az * o.z);
	vec3 wn = normalize(mix(mk_wn, normalize(geo_wn), stalag_mode));
	float baked_ao = mix(a.w, 0.78, stalag_mode);
	float baked_moss = mix(c.a, 0.35, stalag_mode);
	vec2 seen = vec2(dot(at, RIGHT_), dot(at, UP_));
	vec3 g = texture(grain, vec2(seen.x, -seen.y) * 0.34 + dice).xyz;
	vec3 g_fine = texture(grain, vec2(seen.x, -seen.y) * 1.15 - dice * 1.3).xyz;
	vec3 bn = normalize(wn + (RIGHT_ * (g.x * 2.0 - 1.0) + UP_ * (g.y * 2.0 - 1.0)) * 0.62);

	float high = at.y - foot;
	float ao = mix(0.38, 1.0, smoothstep(0.04, 0.78, baked_ao)) * mix(0.58, 1.0, smoothstep(-0.10, 0.32, high / tall));

	// Dark wet charcoal-brown cavern slate stone.
	float luma_c = mix(0.45, 1.0, clamp(dot(c.rgb, LUMA) * 1.15, 0.0, 1.0));
	luma_c = mix(luma_c, 0.72 + 0.28 * g.z, stalag_mode);
	vec3 stone = rock_tint * luma_c * (0.66 + 0.66 * g.z);
	stone *= 0.88 + 0.22 * fract(dice * 7.3);

	// LUSH, THICK VELVETY CAVERN WALL MOSS (cascading drips + ledges + vertical crevice moss blankets + foot moss!).
	float drip_x = at.x * 1.45 + at.z * 1.35 + sin(at.y * 0.9 + dice * 6.28) * 0.65;
	float curtain_n = vn(vec2(drip_x * 1.8, at.y * 0.42 + dice * 3.1)) * 0.65 + vn(vec2(drip_x * 4.2, at.y * 1.25)) * 0.35;
	float tuft_n = g.z * 0.55 + g_fine.z * 0.45;

	float up_shelf = smoothstep(0.14, 0.66, wn.y + (tuft_n - 0.5) * 0.42);
	float wall_curtain = smoothstep(0.36, 0.76, curtain_n + wn.y * 0.35 + (tuft_n - 0.5) * 0.25) * (1.0 - smoothstep(0.15, 3.8, high));
	float crevice_moss = (1.0 - smoothstep(0.24, 0.68, baked_ao)) * smoothstep(0.32, 0.72, curtain_n) * 0.85;
	float foot_moss = (1.0 - smoothstep(0.02, 0.85, high + (tuft_n - 0.5) * 0.40)) * 0.90;
	float moss = clamp(max(max(baked_moss * 0.85, up_shelf * 0.95), max(wall_curtain * 0.88, max(crevice_moss, foot_moss))), 0.0, 0.94);

	// Velvety fuzzy micro-bump & multi-tone moss cushion shading (deep shadow moss -> velvety olive-emerald tips!).
	float ndv = clamp(dot(bn, TO_CAMERA), 0.0, 1.0);
	float velvet_fuzz = pow(1.0 - ndv, 2.2) * moss;
	vec3 moss_col = mix(moss_deep, moss_mid, smoothstep(0.22, 0.78, tuft_n * 0.75 + up_shelf * 0.35));
	moss_col = mix(moss_col, moss_tip, clamp(velvet_fuzz * 0.75 + smoothstep(0.62, 0.92, tuft_n) * 0.45, 0.0, 1.0));
	moss_col *= (0.72 + 0.56 * g_fine.z);

	vec3 alb = mix(stone, moss_col, moss);
	// Soft mossy normal perturbation so moss blankets read thick & fuzzy!
	bn = normalize(mix(bn, normalize(wn + (RIGHT_ * (g_fine.x - 0.5) + UP_ * (g_fine.y - 0.5)) * 1.35), moss * 0.65));

	// Directional LightGrid illumination from glowing cyan/purple mushrooms & warm candle!
	vec2 g_uv = (at.xz + bn.xz * 0.30 - w3_grid_rect.xy) * w3_grid_rect.z;
	vec2 ge = smoothstep(vec2(0.01), vec2(0.08), g_uv) * smoothstep(vec2(0.99), vec2(0.92), g_uv);
	float in_g = ge.x * ge.y;
	vec2 eps = vec2(1.15 * w3_grid_rect.z, 0.0);
	vec3 l0 = texture(w3_grid, clamp(g_uv, vec2(0.01), vec2(0.99))).rgb * w3_grid_rect.w * in_g;
	vec3 lpx = texture(w3_grid, clamp(g_uv + eps.xy, vec2(0.01), vec2(0.99))).rgb * w3_grid_rect.w * in_g;
	vec3 lnx = texture(w3_grid, clamp(g_uv - eps.xy, vec2(0.01), vec2(0.99))).rgb * w3_grid_rect.w * in_g;
	vec3 lpz = texture(w3_grid, clamp(g_uv + eps.yx, vec2(0.01), vec2(0.99))).rgb * w3_grid_rect.w * in_g;
	vec3 lnz = texture(w3_grid, clamp(g_uv - eps.yx, vec2(0.01), vec2(0.99))).rgb * w3_grid_rect.w * in_g;

	vec2 grad = vec2(dot(lpx - lnx, LUMA), dot(lpz - lnz, LUMA));
	vec3 l_dir = normalize(vec3(grad.x, max(0.30 * length(grad), 0.15) + 0.34, grad.y));
	float wrap = clamp(dot(bn, l_dir) * 0.88 + 0.30, 0.14, 1.32);
	vec3 l0_bal = mix(vec3(dot(l0, LUMA)), l0, 0.72);
	vec3 direct_raw = l0_bal * wrap * 0.86;
	vec3 direct = direct_raw / (1.0 + dot(direct_raw, LUMA) * 0.50);

	// Wet dark slate specular strictly on bare stone crevices (damped where velvety moss blankets the rock!).
	vec3 half_v = normalize(l_dir + TO_CAMERA);
	float spec = pow(max(dot(bn, half_v), 0.0001), 42.0) * (1.0 - moss * 0.88) * 0.38;
	vec3 shine = (l0_bal / (1.0 + dot(l0_bal, LUMA) * 0.55)) * spec * ao;

	// Cool damp cavern skylight bounce + velvety moss sheen so mossy walls read rich & organic everywhere!
	float cool_dir = clamp(dot(bn, normalize(vec3(-0.28, 0.84, -0.40))) * 0.72 + 0.38, 0.22, 1.24);
	float rim = pow(1.0 - ndv, 2.5) * 0.50;
	vec3 amb = ambient_col * (cool_dir + rim) * (0.48 + 0.62 * ao);

	float top_fade = 1.0 - smoothstep(mix(3.85, 1.85, cutaway_mode), mix(5.60, 2.75, cutaway_mode), at.y);
	float vis = mix(mix(0.26, 0.0, cutaway_mode), 1.0, top_fade * top_fade);

	ALBEDO = vec3(0.0);
	ROUGHNESS = mix(0.38, 0.94, moss);
	SPECULAR = 0.0;
	NORMAL = normalize((VIEW_MATRIX * vec4(bn, 0.0)).xyz);
	EMISSION = (alb * (amb + direct * (0.38 + 0.70 * ao)) + shine) * vis;
}

void light() {
	// Sealed damp mossy swamp cavern.
}
