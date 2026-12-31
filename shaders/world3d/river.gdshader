shader_type spatial;
// Running water (RiverLayer): a sheet along the river that lies over its bed. UV: how far to the side of its middle (1 = its edge), how far
// up from its end, in cells; UV2: how wide the half of it is, and how near the sea; COLOR: r foam, g how near the lip of a fall, b how much of it is there at all, a how great a river it is; TANGENT: the way it runs. Its falls: fall.gdshader.
render_mode ambient_light_disabled, blend_mix, depth_draw_never, cull_disabled;
global uniform vec3 w3_sky;
global uniform vec3 w3_sun;
global uniform vec3 w3_sun_dir;
global uniform float w3_rain;
global uniform vec4 w3_grid_rect;
global uniform sampler2D w3_grid : filter_linear, repeat_disable;
uniform sampler2D heights : filter_nearest, repeat_enable;
uniform sampler2D noise : filter_linear, repeat_enable;
uniform sampler2D sea_waves : filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D sea_foam : filter_linear_mipmap_anisotropic, repeat_enable;
uniform vec2 origin;
uniform float level_high = 0.8165;
uniform sampler2D streams : filter_linear, repeat_enable, hint_default_black;  // Ground3D: b how much of the water is the river's own: what is left is the sea's
uniform float running = 0.0;  // 1 = one sees at a glance which way a great river runs, and that it does
uniform vec4 rings[8];  // world x, z, seconds since the step, how hard (0: none)
#include "res://shaders/world3d/wake.gdshaderinc"
const vec3 TO_CAMERA = vec3(0.6123724, 0.5, 0.6123724);
varying vec3 at;
varying vec3 down;

float bed(vec2 c) {
	vec2 q = c * 2.0;
	ivec2 p = ivec2(floor(q));
	vec2 f = q - floor(q);
	float a = texelFetch(heights, p & ivec2(511), 0).r;
	float b = texelFetch(heights, (p + ivec2(1, 0)) & ivec2(511), 0).r;
	float d = texelFetch(heights, (p + ivec2(0, 1)) & ivec2(511), 0).r;
	float e = texelFetch(heights, (p + ivec2(1, 1)) & ivec2(511), 0).r;
	return mix(mix(a, b, f.x), mix(d, e, f.x), f.y) * level_high;
}

void vertex() {
	at = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	down = TANGENT;
}

void fragment() {
	float x = UV.x * UV2.x;  // cells from its middle
	float s = UV.y;
	float go = TIME * 0.55;
	vec3 light = w3_sky + w3_sun * 0.55;
	vec3 lamp = texture(w3_grid, (at.xz - w3_grid_rect.xy) * w3_grid_rect.z).rgb * w3_grid_rect.w;
	float deep = at.y - bed(at.xz + origin);
	deep = mix(deep, clamp(deep, 0.12, 0.26), COLOR.g);  // (at the lip of a fall it runs shallow over rock)
	vec2 way = normalize(down.xz + vec2(1e-4));
	vec2 q = vec2(x + sin(s * 1.7 + x * 2.0) * 0.10, s);
	// on its way: clear, quick over the shallows, slow in the pools
	float quick = 0.55 + 0.45 * texture(noise, vec2(s * 0.031, 0.37)).r + 0.35 * smoothstep(0.30, 0.08, deep) + 0.5 * COLOR.r + 0.45 * COLOR.g;
	float great = COLOR.a;
	float wide = mix(1.0, 0.42, great);  // (what drifts on a great river is larger)
	vec4 long1 = texture(sea_waves, vec2(q.x * 0.52 * wide, (q.y + go) * 0.16 * mix(1.0, 0.8, great)));
	vec4 long2 = texture(sea_waves, vec2(q.x * 0.93 * wide + 0.3, (q.y + go * 1.5) * 0.27));
	vec4 small = texture(sea_waves, vec2(q.x * 1.7, (q.y + go * 1.1) * 0.70));
	vec2 s_ = ((long1.rg - 0.5) + (long2.rg - 0.5) * 0.7 + (small.rg - 0.5) * 0.5) * (0.35 + 0.65 * quick);
	vec2 tilt = vec2(-way.y, way.x) * s_.x + way * s_.y * 0.55;
	float crest = 0.0;
	for (int i = 0; i < 8; i++) {
		if (rings[i].w > 0.0) {
			vec2 d = at.xz - rings[i].xy;
			float far = length(d);
			float wave = (far - 0.12 - rings[i].z * 0.85) * 15.0;
			float amp = rings[i].w * exp(-wave * wave * 0.05) * exp(-rings[i].z * 1.35);
			tilt += d / max(far, 0.05) * cos(wave) * amp * 0.75;
			crest += max(sin(wave), 0.0) * amp * (1.0 - 0.6 * COLOR.a);
		}
	}
	vec4 stirred = wake(at.xz);
	tilt += stirred.xy * 1.6 / (1.0 + length(stirred.xy) * 4.0);
	if (w3_rain > 0.05) {
		vec2 rp = (at.xz + origin) * 1.9;
		vec2 rc = floor(rp);
		float h = fract(sin(dot(rc, vec2(127.1, 311.7))) * 43758.5453);
		float age = fract(TIME * 1.3 + h * 13.0);
		float rd = length(fract(rp) - 0.5 - vec2(h - 0.5, fract(h * 7.3) - 0.5) * 0.4);
		float ring = exp(-pow((rd - 0.03 - age * 0.34) * 40.0, 2.0)) * (1.0 - age) * (1.0 - age) * w3_rain * step(0.35, fract(h * 17.0));
		crest += ring * 0.5;
	}
	vec3 m = normalize(vec3(tilt.x, 1.0, tilt.y));
	vec3 off = reflect(-TO_CAMERA, m);
	float hid = 1.0 - exp(-max(deep, 0.0) * 3.0);
	vec3 col = mix(vec3(0.050, 0.120, 0.098), vec3(0.010, 0.052, 0.058), hid) * (w3_sky * 1.3 + w3_sun * 0.42);
	if (UV2.y > 0.0) {  // where it runs into the sea it takes on the sea's clear green (water.gdshader)
		float t = 1.0 - exp(-deep * 2.2);
		vec3 sea = mix(vec3(0.052, 0.300, 0.262), vec3(0.014, 0.148, 0.182), smoothstep(0.10, 0.62, t)) * (w3_sky * 1.3 + w3_sun * 0.42);
		col = mix(col, sea, UV2.y);
		hid = mix(hid, t, UV2.y);
	}
	float riffle = great * smoothstep(0.30, 0.12, deep) * smoothstep(0.015, 0.07, deep);  // it breaks over its shallows
	if (great > 0.0) {  // a great river: what it hides is dark at once, wet sand and mud first, then green depth
		float t = 1.0 - exp(-max(deep, 0.0) * 3.4);
		vec3 body = mix(vec3(0.040, 0.040, 0.023), vec3(0.008, 0.052, 0.046), smoothstep(0.10, 0.62, t));
		body = mix(body, vec3(0.005, 0.036, 0.042), smoothstep(0.60, 0.92, t));
		body = mix(body, mix(vec3(0.038, 0.080, 0.058), vec3(0.008, 0.086, 0.104), smoothstep(0.25, 0.85, t)), UV2.y * 0.7);
		float silt = texture(noise, vec2(q.x * 0.045, (q.y + go * 0.8) * 0.020)).r;  // clouds that the current carries
		body *= 0.78 + 0.44 * silt;
		col = mix(col, body * (w3_sky * 1.3 + w3_sun * 0.42), great);
		hid = mix(hid, t, great);
	}
	float fres = 0.03 + 0.50 * pow(1.0 - clamp(dot(m, TO_CAMERA), 0.0, 1.0), 2.4);
	col += w3_sky * vec3(0.88, 1.02, 1.12) * fres * (0.35 + 1.0 * smoothstep(0.35, 0.95, off.y));
	col += w3_sun * pow(max(dot(off, normalize(-w3_sun_dir + vec3(0.0, 0.3, 0.0))), 0.0), 90.0) * 0.45;
	col += lamp * (0.10 + 0.5 * smoothstep(0.12, 0.34, dot(tilt, vec2(0.7071))));
	float threads = texture(sea_foam, vec2(q.x * 0.55 + 0.1, (q.y + go) * 0.15)).r * 0.6 + texture(sea_foam, vec2(q.x * 0.9, (q.y + go * 1.3) * 0.34)).r * 0.4;
	float white = smoothstep(0.52, 0.76, threads + 0.22 * (quick - 0.75)) * smoothstep(0.55, 1.1, quick) * 0.55;
	white *= 1.0 - great;
	white = max(white, riffle * smoothstep(0.58, 0.76, threads + 0.12 * (small.b - 0.5)) * smoothstep(0.30, 0.52, texture(noise, vec2(q.x * 0.07, q.y * 0.05)).r) * 0.75);
	white = max(white, smoothstep(0.060, 0.012, deep) * smoothstep(0.32 + 0.16 * great, 0.55 + 0.12 * great, threads) * 0.45);
	float boil = texture(sea_foam, vec2(x, s) * 0.62 + vec2(sin(TIME * 0.7), -TIME * 0.5) * 0.10).r * 0.6 + texture(sea_foam, vec2(s, x) * 1.1 + TIME * vec2(0.17, 0.05)).g * 0.5;
	float churn = COLOR.r * COLOR.r;
	white = max(white, smoothstep(0.98 - churn * 0.62, 1.16 - churn * 0.42, boil + 0.10 * churn) * 0.92);
	white = max(white, smoothstep(0.86, 0.985, COLOR.r) * smoothstep(0.34, 0.66, boil + 0.25 * smoothstep(0.94, 1.0, COLOR.r)));  // where it strikes
	col = mix(col, vec3(0.055, 0.210, 0.205) * (w3_sky * 1.4 + w3_sun * 0.5), churn * 0.65);  // (air in the water makes it pale and green)
	float net = 0.75 * texture(sea_foam, vec2(q.x * 0.32, (q.y + go * 0.3) * 0.21)).r;
	col += w3_sun * vec3(0.11, 0.12, 0.08) * net * exp(-hid * 2.4) * smoothstep(0.02, 0.10, deep);
	if (great > 0.0) {  // the sky lies on it in long smooth streaks
		float glide = texture(noise, vec2(q.x * 0.26, (q.y + go * 0.9) * 0.021 + 0.3)).g;
		col += w3_sky * vec3(0.85, 1.0, 1.12) * great * (0.018 + 0.060 * smoothstep(0.46, 0.80, glide + (long1.b - 0.5) * 0.5) + 0.050 * smoothstep(0.55, 0.85, long2.b)) * smoothstep(0.03, 0.25, deep);
		col += w3_sun * great * smoothstep(0.80, 0.97, dot(off, normalize(-w3_sun_dir + vec3(0.0, 0.35, 0.0)))) * smoothstep(0.56, 0.74, small.b * 0.5 + long2.b * 0.5) * 0.30;
	}
	float stir = 0.0;
	float swell = 0.0;
	if (wake_rect.w > 0.0) {  // whoever wades in it: the waves he makes catch the light on one side and are dark on the other, his froth tears open and drifts off
		float side = dot(stirred.xy, vec2(-0.7071)) * 7.5;
		side /= 1.0 + abs(side) * 1.3;
		col *= 1.0 + min(side, 0.0) * 0.85;
		col += (w3_sky * vec3(0.85, 1.0, 1.1) * 0.34 + w3_sun * 0.09) * max(side - 0.03, 0.0);
		swell = abs(side) * 0.80;
		vec2 wp = wake_place(at.xz);
		float lace = texture(sea_foam, wp * 0.42 + tilt * 0.03).r * 0.62 + texture(sea_foam, wp.yx * 0.95 + 0.3).r * 0.38;
		stir = wake_white(stirred, lace);
		white = max(white, stir * 0.85);
	}
	if (great * running > 0.0) {  // threads of froth that the current has drawn out, quickest in the middle, and between them glassy lanes
		float mid = smoothstep(1.0, 0.35, abs(UV.x)) * smoothstep(0.0, 7.0, s);  // (gone where the waves take over)
		float run = TIME * 0.62;
		float bend = 0.55 * sin(q.y * 0.21 + run * 0.25) + 0.22 * sin(q.y * 0.63 - run * 0.4 + q.x * 0.5);
		vec2 lane = vec2(q.x + bend, q.y + run * 1.45);
		float drawn = texture(sea_foam, vec2(lane.x * 0.23, lane.y * 0.040)).r * 0.58 + texture(sea_foam, vec2(lane.x * 0.61 + 0.37, (q.y + run * 1.75) * 0.085)).r * 0.42;
		float where_ = smoothstep(0.40, 0.64, texture(noise, vec2(lane.x * 0.11, lane.y * 0.022 + 0.21)).r);
		float thread = smoothstep(0.50, 0.70, drawn + 0.05 * small.b) * where_ * mix(0.25, 1.0, mid) * smoothstep(0.10, 0.30, deep) * smoothstep(1.0, 9.0, s);
		white = max(white, thread * 0.36);
		float glass = texture(noise, vec2(lane.x * 0.33, lane.y * 0.030 + 0.6)).g;
		col += w3_sky * vec3(0.80, 1.0, 1.14) * great * 0.10 * smoothstep(0.52, 0.72, glass) * mid * smoothstep(0.2, 0.5, deep);
		col *= 1.0 - 0.22 * great * smoothstep(0.50, 0.34, glass) * mid;
	}
	float alpha = clamp(max(mix(mix(0.14 + 0.20 * UV2.y, mix(0.20, 0.60, smoothstep(0.03, 0.26, deep)), great), mix(0.84, 0.94, great), hid) + fres * 0.30, max(max(white, swell), crest * 0.6)), 0.0, 1.0) * smoothstep(0.0, mix(mix(0.03, 0.13, UV2.y), 0.022, great), deep);
	col = mix(col, vec3(0.62, 0.68, 0.68) * light + lamp * 0.5, clamp(white + crest * 0.6, 0.0, 1.0));
	// beside it the stones are wet
	float damp = smoothstep(mix(-0.11, -0.34, UV2.y), mix(-0.01, 0.02, UV2.y), deep) * step(deep, 0.0) * step(mix(0.8, 0.3, UV2.y), abs(UV.x));
	if (deep <= 0.0) {
		col = vec3(0.0);
		alpha = damp * mix(0.42, 0.50, UV2.y);
		if (great > 0.0) {  // the sand and the gravel of its banks are dark where it has just been, and shine
			float wander = (texture(noise, (at.xz + origin) * 0.16).r - 0.5) * 0.10 + (texture(noise, (at.zx + origin.yx) * 0.6).g - 0.5) * 0.05;
			float shore = (abs(UV.x) - 1.0) * UV2.x + wander * 4.0;  // cells from the water
			float soaked = max(smoothstep(-0.20, -0.07, deep + wander), smoothstep(2.2, 0.9, shore)) * smoothstep(-0.40, -0.22, deep + wander) * smoothstep(2.6, 2.1, shore);
			float fresh = smoothstep(-0.055, -0.005, deep + wander * 0.4);
			vec3 mud = vec3(0.018, 0.013, 0.008) * light + w3_sky * vec3(0.85, 1.0, 1.1) * 0.05 * fresh;
			col = mix(col, mud, great);
			alpha = mix(alpha, 0.50 * soaked + 0.24 * fresh, great);
		}
	}
	ALBEDO = vec3(0.0);
	EMISSION = col;
	if (COLOR.a > 0.0 && s < 18.0) {
		alpha = 1.0 - pow(1.0 - min(alpha, 0.995), mix(textureLod(streams, (at.xz + origin) / 256.0, 0.0).b, 1.0, smoothstep(10.0, 18.0, s)));
	}
	ALPHA = alpha * COLOR.b;
	ROUGHNESS = 1.0;
}
void light() {
}
