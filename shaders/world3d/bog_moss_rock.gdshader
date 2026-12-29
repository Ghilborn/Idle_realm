shader_type spatial;
// AAA Wet Mossy Swamp Cave Rock Kit Shader (S5-13, BogOasis3D, v3).
// Drives Mountains v6 (mk_outcrop_a, mk_buttress_a/b, mk_boulder_a..d, mk_rubble_a) inside the Swamp Cave
// using the 2048px Cycles-baked normal/AO sheet (mk_rock_n.png), albedo + moss sheet (mk_rock_c.png),
// and view-aligned micro-grain (mk_grain.png), coating upward rock shelves & vertical drip streaks in
// thick velvety deep emerald-olive cave moss lit by warm witch-candle fire & bioluminescent teal flora!
render_mode ambient_light_disabled, cull_back;

global uniform vec4 w3_grid_rect;
global uniform float w3_voxel;
global uniform sampler2D w3_grid : filter_linear, repeat_disable;

uniform sampler2D rock_n : repeat_disable, filter_linear_mipmap_anisotropic;
uniform sampler2D rock_c : source_color, repeat_disable, filter_linear_mipmap_anisotropic;
uniform sampler2D grain : repeat_enable, filter_linear_mipmap_anisotropic;

uniform vec3 rock_tint = vec3(0.11, 0.13, 0.14);
uniform vec3 moss_tint = vec3(0.038, 0.082, 0.034);
uniform vec3 moss_tip_tint = vec3(0.075, 0.135, 0.052);
uniform vec3 ambient_col = vec3(0.014, 0.028, 0.038);

const vec3 TO_CAMERA = vec3(0.6123724, 0.5, 0.6123724);
const vec3 RIGHT_ = vec3(0.70710678, 0.0, -0.70710678);
const vec3 UP_ = vec3(-0.35355339, 0.8660254, -0.35355339);
const vec3 LUMA = vec3(0.30, 0.59, 0.11);

varying vec3 at_;
varying flat vec3 ax;
varying flat vec3 ay;
varying flat vec3 az;
varying flat float foot;
varying flat float dice;
varying flat float tall;
varying flat float mirrored;

void vertex() {
	at_ = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	ax = normalize(MODEL_MATRIX[0].xyz);
	ay = normalize(MODEL_MATRIX[1].xyz);
	az = normalize(MODEL_MATRIX[2].xyz);
	foot = INSTANCE_CUSTOM.x;
	dice = INSTANCE_CUSTOM.y;
	tall = max(INSTANCE_CUSTOM.z, 0.25);
	float flags = INSTANCE_CUSTOM.w;
	mirrored = mod(flags, 2.0) >= 0.5 ? 1.0 : 0.0;
}

void fragment() {
	vec2 uv = UV;
	vec3 at = at_;
	vec4 a = texture(rock_n, uv);
	vec4 c = texture(rock_c, uv);
	vec3 o = a.xyz * 2.0 - 1.0;
	o.x *= 1.0 - 2.0 * mirrored;
	vec3 wn = normalize(ax * o.x + ay * o.y + az * o.z);
	vec2 seen = vec2(dot(at, RIGHT_), dot(at, UP_));
	vec3 g = texture(grain, vec2(seen.x, -seen.y) * 0.24 + dice).xyz;
	vec3 bn = normalize(wn + (RIGHT_ * (g.x * 2.0 - 1.0) + UP_ * (g.y * 2.0 - 1.0)) * 0.95);

	float high = at.y - foot;
	float ao = a.w * mix(0.54, 1.0, smoothstep(-0.08, 0.26, high / tall));

	// Dark wet slate-limestone cave base rock.
	float luma_c = dot(c.rgb, LUMA);
	vec3 stone = mix(vec3(luma_c), c.rgb, 0.35) * rock_tint * (0.45 + 1.15 * g.z);
	stone *= 0.90 + 0.20 * fract(dice * 7.3);

	// Lush velvety cave moss: Cycles-baked moss mask (c.a) + upward-facing ledges + vertical hanging moss curtains!
	float curtain = 0.5 + 0.5 * sin(at.x * 3.4 + at.z * 2.9 + sin(at.y * 1.8) * 1.4 + dice * 6.283);
	float up_shelf = smoothstep(0.18, 0.72, wn.y + (g.z - 0.5) * 0.38);
	float drip_moss = smoothstep(0.42, 0.86, curtain) * smoothstep(-0.10, 0.45, wn.y + 0.35) * smoothstep(2.6, 0.1, high);
	float foot_moss = smoothstep(0.62, 0.02, high + (g.z - 0.5) * 0.35);
	float moss = clamp(max(max(c.a * 1.25, up_shelf * 0.92), max(drip_moss * 0.72, foot_moss * 0.78)), 0.0, 1.0);

	vec3 velvety_moss = mix(moss_tint, moss_tip_tint, clamp(g.z * 0.85 + up_shelf * 0.35, 0.0, 1.0)) * (0.68 + 0.64 * g.z);
	vec3 alb = mix(stone, velvety_moss, moss);

	// Directional LightGrid illumination (warm witch candles/cauldron + cool cyan-teal bioluminescent wall plants!).
	vec2 g_uv = (at.xz + bn.xz * 0.32 - w3_grid_rect.xy) * w3_grid_rect.z;
	vec2 ge = smoothstep(vec2(0.01), vec2(0.08), g_uv) * smoothstep(vec2(0.99), vec2(0.92), g_uv);
	float in_g = ge.x * ge.y;
	vec2 eps = vec2(1.25 * w3_grid_rect.z, 0.0);
	vec3 l0 = texture(w3_grid, clamp(g_uv, vec2(0.01), vec2(0.99))).rgb * w3_grid_rect.w * in_g;
	vec3 lpx = texture(w3_grid, clamp(g_uv + eps.xy, vec2(0.01), vec2(0.99))).rgb * w3_grid_rect.w * in_g;
	vec3 lnx = texture(w3_grid, clamp(g_uv - eps.xy, vec2(0.01), vec2(0.99))).rgb * w3_grid_rect.w * in_g;
	vec3 lpz = texture(w3_grid, clamp(g_uv + eps.yx, vec2(0.01), vec2(0.99))).rgb * w3_grid_rect.w * in_g;
	vec3 lnz = texture(w3_grid, clamp(g_uv - eps.yx, vec2(0.01), vec2(0.99))).rgb * w3_grid_rect.w * in_g;

	vec2 grad = vec2(dot(lpx - lnx, LUMA), dot(lpz - lnz, LUMA));
	vec3 l_dir = normalize(vec3(grad.x, max(0.30 * length(grad), 0.14) + 0.36, grad.y));
	float wrap = clamp(dot(bn, l_dir) * 0.92 + 0.32, 0.12, 1.45);
	vec3 direct_raw = l0 * wrap * 1.15;
	vec3 direct = direct_raw / (1.0 + dot(direct_raw, LUMA) * 0.34);

	// Wet rock specular gleam (damped where velvety moss covers the stone).
	vec3 half_v = normalize(l_dir + TO_CAMERA);
	float spec = pow(max(dot(bn, half_v), 0.0001), 54.0) * (1.0 - moss * 0.78) * 0.38;
	vec3 shine = (l0 / (1.0 + dot(l0, LUMA) * 0.45)) * spec * ao;

	// Cool damp cavern ambient so mossy walls read deeply sculpted even outside torch reach.
	float cool_dir = clamp(dot(bn, normalize(vec3(-0.35, 0.78, -0.45))) * 0.75 + 0.42, 0.16, 1.35);
	vec3 amb = ambient_col * cool_dir * (0.45 + 0.85 * ao);

	// Smooth dark cavern ceiling fade strictly above the 2.2m wall crown.
	float top_fade = 1.0 - smoothstep(2.05, 3.15, at.y);
	float vis = top_fade * top_fade;

	ALBEDO = alb * vis;
	ROUGHNESS = mix(0.42, 0.90, moss);
	SPECULAR = 0.0;
	NORMAL = normalize((VIEW_MATRIX * vec4(bn, 0.0)).xyz);
	EMISSION = (alb * (amb + direct * (0.38 + 0.72 * ao)) + shine) * vis;
}

void light() {
	// Sealed damp swamp cavern.
}
