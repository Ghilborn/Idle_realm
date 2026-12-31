shader_type spatial;
// The lower water where a fall strikes it (WaterFalls): it boils up, and foam drives outwards and down the river, thinning into lace.
// UV: units from the middle of the fall; UV2: which way and how fast the foam drives there; COLOR: how much foam, how much it boils, its rim.
render_mode ambient_light_disabled, blend_mix, depth_draw_never, cull_disabled;
global uniform vec3 w3_sky;
global uniform vec3 w3_sun;
global uniform vec3 w3_sun_dir;
global uniform vec4 w3_grid_rect;
global uniform sampler2D w3_grid : filter_linear, repeat_disable;
uniform sampler2D sea_foam : filter_linear_mipmap_anisotropic, repeat_enable;  // lace, bubbles, clouds, strips
uniform sampler2D noise : filter_linear, repeat_enable;
uniform float dice = 0.0;
const vec3 EYE = vec3(0.6123724, 0.5, 0.6123724);
varying vec3 at;

float swell(vec2 p, float now) {
	return textureLod(noise, p * 0.23 + vec2(now * 0.21, -now * 0.13) + dice, 0.0).r + textureLod(noise, p.yx * 0.41 + vec2(-now * 0.33, now * 0.27), 0.0).g - 1.0;
}

void vertex() {
	VERTEX.y += 0.03 + COLOR.g * (0.10 + 0.34 * swell(UV, TIME)) * COLOR.b;
	at = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
}

vec4 drift(vec2 p, vec2 v, float size, float now, float every) {  // the picture is carried along and begins anew, two of them by turns
	float a = fract(now / every);
	float b = fract(now / every + 0.5);
	vec4 x = texture(sea_foam, (p - v * a * every) * size + floor(now / every) * 0.37);
	vec4 y = texture(sea_foam, (p - v * b * every) * size + floor(now / every + 0.5) * 0.37 + 0.5);
	return mix(x, y, abs(a * 2.0 - 1.0));
}

void fragment() {
	vec2 v = UV2;
	vec4 big = drift(UV, v, 0.42, TIME, 1.3);
	vec4 small = drift(UV + 7.3, v * 1.15, 0.95, TIME + 0.4, 0.9);
	float foam = COLOR.r;
	float boil = COLOR.g;
	float lace = big.r * 0.55 + small.r * 0.45;
	float cloud = big.b * 0.5 + small.g * 0.5;
	float much = foam * 1.25 + (lace - 0.5) * 0.9 + (cloud - 0.5) * 0.5 + boil * 0.35;
	float cover = smoothstep(0.42, 0.92, much);
	float thick = smoothstep(0.75, 1.45, much);
	vec2 e = vec2(0.02, 0.0);
	float hx = drift(UV + e.xy, v, 0.42, TIME, 1.3).r - big.r;
	float hz = drift(UV + e.yx, v, 0.42, TIME, 1.3).r - big.r;
	float sx = swell(UV + vec2(0.10, 0.0), TIME) - swell(UV - vec2(0.10, 0.0), TIME);
	float sz = swell(UV + vec2(0.0, 0.10), TIME) - swell(UV - vec2(0.0, 0.10), TIME);
	vec3 n = normalize(vec3(0.70710678 * (hx + hz) * -1.6 - (sx + sz) * boil * 1.4, 1.0, 0.70710678 * (hz - hx) * -1.6 - (sz - sx) * boil * 1.4));
	vec3 lamp = texture(w3_grid, (at.xz - w3_grid_rect.xy) * w3_grid_rect.z).rgb * w3_grid_rect.w;
	vec3 lit = w3_sky * (0.72 + 0.42 * n.y) + w3_sun * (0.10 + 0.55 * max(dot(n, -w3_sun_dir), 0.0)) + lamp * 0.85;
	vec3 col = mix(vec3(0.34, 0.48, 0.52), vec3(0.76, 0.80, 0.81), thick * (0.45 + 0.55 * cloud) + 0.15 * lace) * lit * mix(0.72, 1.0, lace) * 0.92;
	//  between the foam: water full of air, pale and green
	vec3 airy = vec3(0.105, 0.235, 0.215) * (w3_sky * 1.3 + w3_sun * 0.42) + lamp * 0.10;
	float air = clamp(boil * 1.1 + foam * 0.55, 0.0, 0.80);
	ALBEDO = vec3(0.0);
	EMISSION = mix(airy, col, cover);
	ALPHA = max(air, cover * 0.97) * COLOR.b;
	ROUGHNESS = 1.0;
}
void light() {
}
