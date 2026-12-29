shader_type spatial;
// AAA Stratified Terracotta Sandstone Canyon Cliff & Boulder Shader (S5-14, BogOasis3D, v9).
// Pure sedimentary horizontal sandstone strata + isotropic mineral grain (ZERO brick seams, ZERO black ink cracks!)
// + dusty ochre sand on upward ledges + soft wrapped Lambertian sunlight & warm canyon bounce GI!
render_mode ambient_light_disabled, cull_disabled;

global uniform vec4 w3_grid_rect;
global uniform sampler2D w3_grid : filter_linear, repeat_disable;

uniform sampler2D rock_n : repeat_disable, filter_linear_mipmap_anisotropic;
uniform sampler2D grain : repeat_enable, filter_linear_mipmap_anisotropic;

uniform vec3 strata_light : source_color = vec3(0.47, 0.300, 0.202);
uniform vec3 strata_mid : source_color = vec3(0.37, 0.222, 0.148);
uniform vec3 strata_dark : source_color = vec3(0.28, 0.165, 0.112);
uniform vec3 dust_top : source_color = vec3(0.56, 0.380, 0.255);
uniform vec3 shadow_ambient = vec3(0.188, 0.120, 0.086);
uniform float sun_boost = 0.92;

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
}

void fragment() {
	vec3 at = at_;
	vec4 a = texture(rock_n, UV);
	vec3 o = a.xyz * 2.0 - 1.0;
	o.x *= 1.0 - 2.0 * mirrored;
	vec3 baked_wn = normalize(ax * o.x + ay * o.y + az * o.z);
	vec3 wn = normalize(mix(normalize(geo_wn), baked_wn, 0.50));
	vec2 seen = vec2(dot(at, RIGHT_), dot(at, UP_));
	vec3 g = texture(grain, vec2(seen.x, -seen.y) * 0.36 + dice).xyz;
	vec3 g2 = texture(grain, vec2(seen.x, -seen.y) * 0.92 - dice * 1.7).xyz;

	float strata_h = at.y * 3.1 + sin(at.x * 0.50 + at.z * 0.44) * 0.55 + (g.z - 0.5) * 0.32;
	float band_a = 0.5 + 0.5 * sin(strata_h * 2.3);
	float band_b = 0.5 + 0.5 * cos(strata_h * 5.8 + dice * 6.28);
	vec3 bn = normalize(wn + vec3(0.0, cos(strata_h * 5.8) * 0.14, 0.0) + (RIGHT_ * (g.x * 2.0 - 1.0) + UP_ * (g.y * 2.0 - 1.0)) * 0.34);

	float high = at.y - foot;
	float ao = mix(0.68, 1.0, smoothstep(0.08, 0.80, a.w)) * mix(0.76, 1.0, smoothstep(-0.08, 0.30, high / tall));

	vec3 stone = mix(strata_dark, strata_mid, smoothstep(0.18, 0.84, band_a * 0.56 + g2.z * 0.44));
	stone = mix(stone, strata_light, smoothstep(0.40, 0.88, band_b * 0.46 + g.z * 0.54));
	stone *= (0.80 + 0.38 * g.z) * (0.88 + 0.24 * g2.z);
	stone *= 0.92 + 0.16 * fract(dice * 5.7);

	float up_dust = smoothstep(0.42, 0.86, bn.y + (g.z - 0.5) * 0.22);
	vec3 alb = mix(stone, dust_top * (0.82 + 0.34 * g.z), up_dust * 0.76);
	alb *= ao;

	vec2 g_uv = (at.xz + bn.xz * 0.26 - w3_grid_rect.xy) * w3_grid_rect.z;
	vec2 ge = smoothstep(vec2(0.01), vec2(0.07), g_uv) * smoothstep(vec2(0.99), vec2(0.93), g_uv);
	float in_g = ge.x * ge.y;
	vec3 l0 = texture(w3_grid, clamp(g_uv, vec2(0.01), vec2(0.99))).rgb * w3_grid_rect.w * in_g;
	vec3 grid_lit = (l0 * (0.45 + 0.55 * clamp(dot(bn, TO_CAMERA), 0.15, 1.0))) / (1.0 + dot(l0, LUMA) * 0.78);

	// Warm sunlit-canyon bounce GI (both sky-fill from above AND warm sand-bounce from below on overhang undersides!).
	float sky_dir = clamp(dot(bn, normalize(vec3(-0.30, 0.82, -0.35))) * 0.55 + 0.52, 0.30, 1.15);
	float sand_bounce = clamp(-bn.y * 0.75 + 0.25, 0.0, 1.0) * (1.0 - smoothstep(0.1, 3.4, high)) * 0.55;
	vec3 amb = (shadow_ambient * sky_dir + vec3(0.135, 0.068, 0.042) * sand_bounce) * (0.68 + 0.32 * ao);

	ALBEDO = alb;
	ROUGHNESS = 0.92;
	SPECULAR = 0.04;
	NORMAL = normalize((VIEW_MATRIX * vec4(bn, 0.0)).xyz);
	EMISSION = alb * (amb + grid_lit * 0.24);
}

void light() {
	float ndl = clamp(dot(NORMAL, LIGHT) * 0.78 + 0.22, 0.0, 1.0);
	DIFFUSE_LIGHT += ndl * ATTENUATION * LIGHT_COLOR * sun_boost / PI;
}
