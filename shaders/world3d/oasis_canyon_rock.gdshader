shader_type spatial;
// Corrupted Oasis Desert Mountain & Stalagmite Shader (S5-14, v22 pass 2).
// Drives Idle Realm's approved Desert Mountain kit (mk_*, mirrored ~) AND fluted desert canyon stalagmites
// (mi_rock_stalag_a/b, mi_rock_boulder_a/b/c, st_rock_pile_a/b) with unified DesertCity.hue() stratified sandstone,
// painterly warm ochre-terracotta tone (zero noisy black speckles), sandy horizontal ledge dust, and warm desert bounce GI!
render_mode ambient_light_disabled, cull_back;

global uniform vec4 w3_grid_rect;
global uniform sampler2D w3_grid : filter_linear, repeat_disable;

uniform sampler2D rock_n : repeat_disable, filter_linear_mipmap_anisotropic;
uniform sampler2D rock_c : source_color, repeat_disable, filter_linear_mipmap_anisotropic;
uniform sampler2D grain : repeat_enable, filter_linear_mipmap_anisotropic;
uniform vec4 stone_hue = vec4(1.8291, 1.2051, 0.5876, 0.90);

uniform vec3 dust_top : source_color = vec3(0.76, 0.52, 0.32);
uniform vec3 shadow_ambient = vec3(0.21, 0.125, 0.082);
uniform float sun_boost = 1.06;

const vec3 TO_CAMERA = vec3(0.6123724, 0.5, 0.6123724);
const vec3 RIGHT_ = vec3(0.70710678, 0.0, -0.70710678);
const vec3 UP_ = vec3(-0.35355339, 0.8660254, -0.35355339);
const vec3 LUMA = vec3(0.30, 0.55, 0.15);

varying vec3 at_;
varying vec3 geo_wn;
varying flat vec3 ax;
varying flat vec3 ay;
varying flat vec3 az;
varying flat float foot;
varying flat float dice;
varying flat float tall;
varying flat float mirrored;
varying flat float stalag_mode;

vec3 desert_sandstone(vec3 c, float up, float own) {
	float l = dot(c, LUMA);
	float band = 0.5 + 0.5 * sin(up * 2.45 + own * 3.0 + sin(up * 0.82) * 1.55);
	float fine_band = 0.5 + 0.5 * cos(up * 5.8 + own * 5.1);
	vec3 strata_tint = mix(vec3(0.95, 0.82, 0.70), vec3(1.06, 1.03, 1.00), band * 0.72 + fine_band * 0.28);
	return mix(c, l * stone_hue.rgb * strata_tint, stone_hue.a);
}

void vertex() {
	at_ = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	geo_wn = normalize((MODEL_MATRIX * vec4(NORMAL, 0.0)).xyz);
	ax = normalize(MODEL_MATRIX[0].xyz);
	ay = normalize(MODEL_MATRIX[1].xyz);
	az = normalize(MODEL_MATRIX[2].xyz);
	foot = INSTANCE_CUSTOM.x;
	dice = INSTANCE_CUSTOM.y;
	tall = max(INSTANCE_CUSTOM.z, 0.35);
	float flags = INSTANCE_CUSTOM.w;
	mirrored = mod(flags, 2.0) >= 0.5 ? 1.0 : 0.0;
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

	// Painterly view-aligned desert rock micro-grain (crisp carved strata without harsh black pepper noise!)
	vec2 seen = vec2(dot(at, RIGHT_), dot(at, UP_));
	vec3 g = texture(grain, vec2(seen.x, -seen.y) * 0.22 + dice).xyz;
	vec3 g2 = texture(grain, vec2(seen.x, -seen.y) * 0.64 - dice * 1.4).xyz;
	vec3 bn = normalize(wn + (RIGHT_ * (g.x * 2.0 - 1.0) + UP_ * (g.y * 2.0 - 1.0)) * mix(0.64, 0.72, stalag_mode));

	float high = at.y - foot;
	float c_lum = dot(c.rgb, LUMA);
	vec3 base_c = mix(c.rgb, vec3(c_lum * 0.94), clamp(c.a * 1.15, 0.0, 1.0));
	// Rich fractured sandstone value on stalagmites & rock piles matching Desert Mountain cliffs 1:1!
	float flute_crack = 0.5 + 0.5 * sin(at.x * 5.2 + at.z * 4.8 + g.z * 3.8);
	float strata_v = 0.5 + 0.5 * sin(at.y * 4.6 + sin(at.x * 0.9 + at.z * 0.8) * 1.4);
	vec3 stalag_c = vec3(0.38 + 0.16 * g2.z + 0.08 * flute_crack + 0.06 * strata_v);
	vec3 raw_c = mix(base_c, stalag_c, stalag_mode);

	// Smooth, monumental sandstone contrast (softens dark speckled cracks from mk_rock_c while preserving sculpted relief!)
	vec3 alb = raw_c * mix(0.50 + 0.92 * g.z, 0.52 + 0.92 * g.z, stalag_mode);
	alb *= 0.92 + 0.16 * fract(dice * 7.3);
	alb *= mix(vec3(1.03, 0.99, 0.95), vec3(0.97, 1.00, 1.03), fract(dice * 3.7));
	alb *= mix(0.76, 1.0, smoothstep(-0.08, 0.34, high / tall));
	alb = desert_sandstone(alb, at.y, dice);

	// Soft golden desert sand settling onto horizontal rock shelves & boulder tops!
	float shelf_dust = smoothstep(0.42, 0.84, bn.y + (g.z - 0.5) * 0.22);
	alb = mix(alb, dust_top * (0.86 + 0.26 * g2.z), shelf_dust * 0.56);

	// Softened baked Cycles crevice AO (rich warm shadowed crevices, ZERO black charcoal dots!)
	float raw_ao = mix(a.w, mix(0.48, 0.96, smoothstep(-0.04, 0.42, high / tall)) * (0.76 + 0.24 * flute_crack), stalag_mode);
	float ao = mix(0.62, 1.0, smoothstep(0.06, 0.84, raw_ao)) * mix(0.74, 1.0, smoothstep(-0.06, 0.24, high / tall));
	alb *= ao;

	// Local crimson/violet crystal & upper-left torch LightGrid bounce
	vec2 g_uv = (at.xz + bn.xz * 0.26 - w3_grid_rect.xy) * w3_grid_rect.z;
	vec2 ge = smoothstep(vec2(0.01), vec2(0.07), g_uv) * smoothstep(vec2(0.99), vec2(0.93), g_uv);
	float in_g = ge.x * ge.y;
	vec3 l0 = texture(w3_grid, clamp(g_uv, vec2(0.01), vec2(0.99))).rgb * w3_grid_rect.w * in_g;
	vec3 grid_lit = (l0 * (0.44 + 0.56 * clamp(dot(bn, TO_CAMERA), 0.15, 1.0))) / (1.0 + dot(l0, LUMA) * 0.82);

	// Warm canyon skylight + terracotta sand-bounce GI inside deep cliff shadows!
	float sky_dir = clamp(dot(bn, normalize(vec3(-0.32, 0.84, -0.32))) * 0.52 + 0.54, 0.36, 1.12);
	float sand_bounce = clamp(-bn.y * 0.65 + 0.35, 0.0, 1.0) * (1.0 - smoothstep(0.2, 4.8, high)) * 0.64;
	vec3 amb = (shadow_ambient * sky_dir + vec3(0.19, 0.108, 0.065) * sand_bounce) * (0.70 + 0.30 * ao);

	// Soft golden-dust sunlit haze strictly in the far upper canyon pass
	float far_sy = ((at.x - 13.0) + (at.z - 13.0)) * 0.70710678;
	float dust_haze = 1.0 - smoothstep(-16.5, -8.5, far_sy);
	vec3 haze_col = vec3(0.46, 0.28, 0.175);

	ALBEDO = alb * (1.0 - dust_haze * 0.24);
	ROUGHNESS = 0.90;
	SPECULAR = 0.12;
	NORMAL = normalize((VIEW_MATRIX * vec4(bn, 0.0)).xyz);
	EMISSION = mix(alb * (amb + grid_lit * 0.22), haze_col, dust_haze * 0.24);
}

void light() {
	float ndl = clamp(dot(NORMAL, LIGHT) * 0.84 + 0.16, 0.0, 1.0);
	DIFFUSE_LIGHT += ndl * ATTENUATION * LIGHT_COLOR * sun_boost / PI;
}
