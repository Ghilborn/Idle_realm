shader_type spatial;
// AAA Dark Wet Charcoal-Slate Swamp Cavern Rock Shader (S5-13, BogOasis3D, v8 — readable sculpted dark slate to screen edges!).
// Deep damp charcoal-brown cavern rock with cool bluish-teal cavern rim fill so EVERY jagged wall & overhang reads
// clearly all the way to the phone edges (ZERO pitch-black #000000 dead voids!), with muted dark olive crevice moss!
render_mode ambient_light_disabled, cull_back;

global uniform vec4 w3_grid_rect;
global uniform sampler2D w3_grid : filter_linear, repeat_disable;

uniform sampler2D rock_n : repeat_disable, filter_linear_mipmap_anisotropic;
uniform sampler2D rock_c : source_color, repeat_disable, filter_linear_mipmap_anisotropic;
uniform sampler2D grain : repeat_enable, filter_linear_mipmap_anisotropic;

uniform vec3 rock_tint = vec3(0.18, 0.20, 0.21);
uniform vec3 moss_tint = vec3(0.055, 0.098, 0.048);
uniform vec3 moss_tip_tint = vec3(0.090, 0.145, 0.068);
uniform vec3 ambient_col = vec3(0.115, 0.148, 0.162);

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
	vec3 at = at_;
	vec4 a = texture(rock_n, UV);
	vec4 c = texture(rock_c, UV);
	vec3 o = a.xyz * 2.0 - 1.0;
	o.x *= 1.0 - 2.0 * mirrored;
	vec3 wn = normalize(ax * o.x + ay * o.y + az * o.z);
	vec2 seen = vec2(dot(at, RIGHT_), dot(at, UP_));
	vec3 g = texture(grain, vec2(seen.x, -seen.y) * 0.30 + dice).xyz;
	vec3 bn = normalize(wn + (RIGHT_ * (g.x * 2.0 - 1.0) + UP_ * (g.y * 2.0 - 1.0)) * 0.58);

	float high = at.y - foot;
	float ao = mix(0.42, 1.0, smoothstep(0.04, 0.78, a.w)) * mix(0.60, 1.0, smoothstep(-0.10, 0.34, high / tall));

	// Dark damp charcoal-slate stone (avoiding dark ink cracks in rock_c!).
	float luma_c = mix(0.45, 1.0, clamp(dot(c.rgb, LUMA) * 1.15, 0.0, 1.0));
	vec3 stone = rock_tint * luma_c * (0.68 + 0.64 * g.z);
	stone *= 0.88 + 0.22 * fract(dice * 7.3);

	// Muted dark velvety moss on upward shelves & wet wall bases (NEVER neon green!).
	float up_shelf = smoothstep(0.36, 0.80, wn.y + (g.z - 0.5) * 0.28);
	float foot_moss = smoothstep(0.55, 0.02, high + (g.z - 0.5) * 0.28) * 0.68;
	float moss = clamp(max(c.a * 0.55, max(up_shelf * 0.68, foot_moss)), 0.0, 0.72);
	vec3 dark_moss = mix(moss_tint, moss_tip_tint, clamp(g.z * 0.8 + up_shelf * 0.3, 0.0, 1.0));
	vec3 alb = mix(stone, dark_moss, moss);

	// Directional LightGrid illumination from glowing cyan/purple mushroom bouquets & warm candle shrine!
	vec2 g_uv = (at.xz + bn.xz * 0.32 - w3_grid_rect.xy) * w3_grid_rect.z;
	vec2 ge = smoothstep(vec2(0.01), vec2(0.08), g_uv) * smoothstep(vec2(0.99), vec2(0.92), g_uv);
	float in_g = ge.x * ge.y;
	vec2 eps = vec2(1.2 * w3_grid_rect.z, 0.0);
	vec3 l0 = texture(w3_grid, clamp(g_uv, vec2(0.01), vec2(0.99))).rgb * w3_grid_rect.w * in_g;
	vec3 lpx = texture(w3_grid, clamp(g_uv + eps.xy, vec2(0.01), vec2(0.99))).rgb * w3_grid_rect.w * in_g;
	vec3 lnx = texture(w3_grid, clamp(g_uv - eps.xy, vec2(0.01), vec2(0.99))).rgb * w3_grid_rect.w * in_g;
	vec3 lpz = texture(w3_grid, clamp(g_uv + eps.yx, vec2(0.01), vec2(0.99))).rgb * w3_grid_rect.w * in_g;
	vec3 lnz = texture(w3_grid, clamp(g_uv - eps.yx, vec2(0.01), vec2(0.99))).rgb * w3_grid_rect.w * in_g;

	vec2 grad = vec2(dot(lpx - lnx, LUMA), dot(lpz - lnz, LUMA));
	vec3 l_dir = normalize(vec3(grad.x, max(0.30 * length(grad), 0.15) + 0.34, grad.y));
	float wrap = clamp(dot(bn, l_dir) * 0.88 + 0.30, 0.12, 1.32);
	vec3 l0_bal = mix(vec3(dot(l0, LUMA)), l0, 0.76);
	vec3 direct_raw = l0_bal * wrap * 0.88;
	vec3 direct = direct_raw / (1.0 + dot(direct_raw, LUMA) * 0.48);

	// Damp wet stone specular catching both mushroom glow and subtle cool cavern rim light!
	vec3 half_v = normalize(l_dir + TO_CAMERA);
	float spec = pow(max(dot(bn, half_v), 0.0001), 38.0) * (1.0 - moss * 0.72) * 0.36;
	vec3 shine = (l0_bal / (1.0 + dot(l0_bal, LUMA) * 0.55)) * spec * ao;

	// Sculpted cool damp cavern fill + subtle ridge rim so walls NEVER collapse into dead #000000 void!
	float cool_dir = clamp(dot(bn, normalize(vec3(-0.28, 0.82, -0.42))) * 0.72 + 0.38, 0.20, 1.25);
	float rim = pow(1.0 - clamp(dot(bn, TO_CAMERA), 0.0, 1.0), 2.6) * 0.55;
	vec3 amb = ambient_col * (cool_dir + rim) * (0.48 + 0.62 * ao);

	// Gentle dark cavern roof fade ONLY high above the visible cliff tops (no mid-wall blackout!).
	float top_fade = 1.0 - smoothstep(3.65, 5.40, at.y);
	float vis = mix(0.28, 1.0, top_fade * top_fade);

	ALBEDO = vec3(0.0);
	ROUGHNESS = mix(0.42, 0.88, moss);
	SPECULAR = 0.0;
	NORMAL = normalize((VIEW_MATRIX * vec4(bn, 0.0)).xyz);
	EMISSION = (alb * (amb + direct * (0.38 + 0.70 * ao)) + shine) * vis;
}

void light() {
	// Sealed damp swamp cavern.
}
