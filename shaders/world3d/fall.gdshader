shader_type spatial;
// The water of a waterfall (WaterFalls, tools/world3d/pieces/falls.py). Its sheet is the front of water that was let run over this very cliff:
// UV: from where across the river the water here came (units), how long ago it left the lip (seconds); UV2: how far off the rock, how fast; COLOR: how torn it
// is by what it struck, how thick, how much of it is there, how far off the rock. The picture drifts along UV.y with the clock, so it speeds up as falling
// water does, bends with it and parts with it round the stones.
render_mode ambient_light_disabled, blend_mix, depth_draw_never, cull_disabled;
global uniform vec3 w3_sky;
global uniform vec3 w3_sun;
global uniform vec3 w3_sun_dir;
global uniform vec4 w3_grid_rect;
global uniform sampler2D w3_grid : filter_linear, repeat_disable;
uniform sampler2D fall : filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D noise : filter_linear, repeat_enable;
uniform float dice = 0.0;
const vec3 EYE = vec3(0.6123724, 0.5, 0.6123724);
const vec3 RIGHT_ = vec3(0.70710678, 0.0, -0.70710678);
const float LONG = 1.6;  // seconds in the picture
const float WIDE = 4.0;  // units
varying vec3 at;
varying vec3 out_;

vec2 where_(vec2 uv, float now) {
	return vec2(uv.x / WIDE + dice, (uv.y - now) / LONG);
}

void vertex() {
	at = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	out_ = normalize(mat3(MODEL_MATRIX) * NORMAL);
	float ropes = textureLod(fall, where_(UV, TIME), 3.0).r;  // clumps stand out before the rest
	float air = smoothstep(0.02, 0.35, UV.y);
	vec3 push = EYE * (ropes - 0.45) * 0.20 * air * COLOR.b;
	VERTEX += (inverse(mat3(MODEL_MATRIX)) * push);
	at += push;
}

void fragment() {
	float t = max(UV.y, 0.0);
	float thick = COLOR.g * 0.5;
	float torn = COLOR.r * 3.0 * smoothstep(0.02, 0.22, UV.y);
	float now = TIME;
	float weave = (texture(noise, vec2(UV.x * 0.05 + dice, (UV.y - now) * 0.10)).r - 0.5) * 0.35 * smoothstep(0.0, 0.5, t);
	vec2 q = vec2(UV.x + weave, UV.y);
	vec4 a = texture(fall, where_(q, now));
	vec4 b = texture(fall, where_(vec2(q.x * 1.63 + 1.7, q.y * 1.25), now * 1.25));
	vec4 c = texture(fall, where_(vec2(q.x * 2.9 + 0.9, q.y * 1.9), now * 1.75));
	//  how far it has broken up: clear at the lip, white after half a second of falling or after a blow
	float brink = smoothstep(-0.16, 0.10, UV.y) * smoothstep(0.34, 0.74, texture(fall, where_(vec2(q.x * 1.3 + 0.6, q.y * 0.55), now * 0.55)).r * 0.6 + b.g * 0.5);  // where it bends over the edge it tears
	float white = 1.0 - exp(-(t * t * 9.0 + t * 2.6 + torn * 0.85 + brink * 0.95));
	float body = clamp(thick / 0.16, 0.0, 1.35);
	float ropes = a.r * 0.62 + b.r * 0.38;
	float fine = a.g * 0.45 + b.g * 0.35 + c.g * 0.35;
	float much = body * 0.95 + (ropes - 0.42) * 1.15 + (fine - 0.40) * 0.55;
	float veil = smoothstep(0.10, 0.62, much);  // thin: the rock shows through
	float full = smoothstep(0.42, 1.05, much);  // thick ropes
	float drops = smoothstep(0.35, 0.80, c.b + a.b * 0.8) * smoothstep(-0.55, 0.25, much) * smoothstep(0.0, 0.05, thick);
	//  each rope is round: which way its side looks
	vec2 px = vec2(1.0 / 512.0, 1.0 / 1024.0) * 2.5;
	vec2 w = where_(q, now);
	float across = textureLod(fall, w + vec2(px.x, 0.0), 1.0).r - textureLod(fall, w - vec2(px.x, 0.0), 1.0).r + (texture(fall, w * vec2(1.63, 1.25) + vec2(px.x, 0.0)).g - b.g) * 0.8;
	float along = textureLod(fall, w + vec2(0.0, px.y * 2.0), 1.0).r - textureLod(fall, w - vec2(0.0, px.y * 2.0), 1.0).r;
	vec3 n = normalize(out_ * 0.6 + EYE * 0.4 - RIGHT_ * across * 2.6 * white + vec3(0.0, along * 1.6, 0.0) * white);
	vec3 lamp = texture(w3_grid, (at.xz + EYE.xz * 0.4 - w3_grid_rect.xy) * w3_grid_rect.z).rgb * w3_grid_rect.w;
	//  white water: bright where it lies thick, blue in its hollows; the sun behind it glows through what is thin
	float front = max(dot(n, -w3_sun_dir), 0.0);
	float through = max(dot(EYE, w3_sun_dir), 0.0);
	float open_ = mix(0.42, 1.0, smoothstep(0.10, 0.85, ropes * 0.6 + fine * 0.5));
	vec3 lit = w3_sky * (0.98 + 0.34 * n.y) * open_ + w3_sun * (front * 0.52 * open_ + 0.20 + through * 0.30 * (1.0 - 0.55 * full));
	lit += lamp * (0.55 + 0.6 * max(dot(n, EYE), 0.0));
	vec3 foam = mix(vec3(0.27, 0.39, 0.44), vec3(0.74, 0.79, 0.81), smoothstep(0.10, 1.05, full * 0.50 + fine * 0.42 + ropes * 0.30)) * lit * 0.88;
	//  clear water: dark, with the sky drawn out along it
	vec3 m = normalize(out_ + RIGHT_ * (a.g - b.g) * 0.34 + vec3(0.0, along * 0.5, 0.0));
	vec3 off = reflect(-EYE, m);
	float fres = 0.02 + 0.30 * pow(1.0 - clamp(dot(m, EYE), 0.0, 1.0), 3.2);
	float hid = 1.0 - exp(-thick * 2.4);
	vec3 clear = mix(vec3(0.050, 0.120, 0.098), vec3(0.010, 0.052, 0.058), hid) * (w3_sky * 1.3 + w3_sun * 0.42);
	clear += w3_sky * vec3(0.9, 1.0, 1.08) * fres * (0.25 + 0.9 * smoothstep(0.3, 0.95, off.y));
	clear += w3_sun * 0.65 * pow(max(dot(off, -w3_sun_dir), 0.0), 34.0) + w3_sun * through * vec3(0.04, 0.07, 0.055) * smoothstep(0.06, 0.35, t);
	clear += lamp * (0.10 + 0.4 * smoothstep(0.55, 0.9, a.g));
	float streak = smoothstep(0.55, 0.95, fine) * smoothstep(0.02, 0.22, UV.y);  // the first white threads run down the glass
	float w_ = clamp(white * mix(0.55, 1.0, veil) + streak * 0.55, 0.0, 1.0) * smoothstep(-0.16, 0.04, UV.y);
	float a_clear = clamp(mix(0.14, 0.84, hid) * 0.85 + fres * 0.5, 0.0, 0.80) * smoothstep(0.004, 0.05, thick);
	float a_foam = clamp(veil * (0.34 + 0.62 * full) + drops * 0.55, 0.0, 0.98) * smoothstep(0.004, 0.040, thick);
	vec3 col = mix(clear, foam, w_);
	float alpha = mix(a_clear, a_foam, w_) * COLOR.b;
	ALBEDO = vec3(0.0);
	EMISSION = col;
	ALPHA = alpha;
	ROUGHNESS = 1.0;
}
void light() {
}
