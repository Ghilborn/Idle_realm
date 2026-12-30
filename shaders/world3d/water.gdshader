shader_type spatial;
// Streams and ponds (Water3D): a level sheet over the bed that the ground's heights make. Shallow water is clear, deep water keeps the
// bed's colour back; it foams a little at the bank, and rings run out from the feet that wade in it.
render_mode ambient_light_disabled, blend_mix, depth_draw_never, cull_disabled;
global uniform vec3 w3_sky;
global uniform vec3 w3_sun;
global uniform vec3 w3_sun_dir;
global uniform float w3_rain;
global uniform vec4 w3_grid_rect;
global uniform sampler2D w3_grid : filter_linear, repeat_disable;
uniform sampler2D heights : filter_nearest, repeat_enable;
uniform sampler2D noise : filter_linear, repeat_enable;
uniform sampler2D map : filter_nearest, repeat_enable;  // Ground3D: the kind of ground of every cell
uniform sampler2D shoal : filter_linear_mipmap, repeat_enable;  // Ground3D: how much of the land about is water
uniform bool open_water = false;  // seas and lakes: wide shallows, surf, a swell
uniform int only = 0;  // 0: wherever the ground is lower, 1: at clear water, 2: at bog water
uniform vec2 origin;
uniform float level_high = 0.8165;
uniform vec2 flow = vec2(0.25, -0.25);
uniform vec3 shallow = vec3(0.060, 0.115, 0.080);
uniform vec3 deeper = vec3(0.010, 0.060, 0.050);
uniform float murk = 3.0;  // how fast the depth hides the bed
uniform float lamps = 0.10;  // how much of the lamps' light it gives back
uniform float glimmers = 0.0;  // broken pictures of lamps
uniform float froth = 1.0;
uniform float weed = 0.0;  // duckweed: the share of the face it covers
uniform vec4 foul = vec4(0.0);  // a place round which the water is black: x, z, how far (0: none)
uniform vec4 rings[16];  // world x, z, seconds since the step, how hard (0: none)
varying vec3 at;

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
}
float share(vec2 c) {  // of water round a place, without steps
	const float O = 1.6;
	return 0.25 * (textureLod(shoal, (c + vec2(O, O)) / 256.0, 2.0).r + textureLod(shoal, (c + vec2(-O, O)) / 256.0, 2.0).r
			+ textureLod(shoal, (c + vec2(O, -O)) / 256.0, 2.0).r + textureLod(shoal, (c + vec2(-O, -O)) / 256.0, 2.0).r);
}
const vec2 WAY1 = vec2(0.45, 0.893);
const vec2 WAY2 = vec2(0.80, 0.60);
const vec2 WAY3 = vec2(-0.25, 0.968);
const vec2 WAY4 = vec2(0.97, 0.243);
vec2 waves(vec2 c) {
	vec2 a = texture(noise, c * 0.23 + flow * TIME * 0.20).rg - 0.5;
	vec2 b = texture(noise, c.yx * 0.41 + flow.yx * TIME * 0.33 + 0.4).rg - 0.5;
	return a + b * 0.7;
}
void fragment() {
	vec2 c = at.xz + origin;
	float off = 0.0;  // from the shore out: 0 to 1
	float ragged = texture(noise, c * 0.055 + 0.2).r - 0.5;
	float wash = 0.0;
	if (open_water) {
		off = smoothstep(0.42, 0.98, share(c) + ragged * 0.10);
		wash = sin(TIME * 0.75 + ragged * 14.0) * 0.035 * smoothstep(0.35, 0.6, share(c));  // it runs up the beach and back
	}
	float deep = at.y + wash - bed(c);
	if (only == 2) {  // the bog's edge wanders in and out of the moss
		deep += ((texture(noise, c / 5.0).r - 0.5) * 0.12 + (texture(noise, c.yx / 1.9).g - 0.5) * 0.07) * smoothstep(0.20, 0.0, deep);
	}
	if (deep < 0.0) {
		discard;
	}
	if (only > 0) {  // is there water in or beside this cell? (a dry hollow has none)
		ivec2 cell = ivec2(floor(c));
		int mine = 0;
		int other = 0;
		for (int y = -1; y <= 1; y++) {
			for (int x = -1; x <= 1; x++) {
				int k = int(texelFetch(map, (cell + ivec2(x, y)) & ivec2(255), 0).r * 255.0 + 0.5);
				int w = (x == 0 && y == 0) ? 20 : 1;
				mine += (k == (only == 1 ? 0 : 11)) ? w : 0;
				other += (k == (only == 1 ? 11 : 0)) ? w : 0;
			}
		}
		if (mine == 0 || mine < other || (mine == other && only == 2)) {
			discard;
		}
	}
	vec2 lean = waves(c) * 0.24 + (texture(noise, c * 0.9 + flow * TIME * 0.45).rg - 0.5) * 0.30;
	float crest = 0.0;
	for (int i = 0; i < 16; i++) {
		vec4 r = rings[i];
		if (r.w <= 0.0) {
			continue;
		}
		vec2 d = at.xz - r.xy;
		float far = length(d);
		float front = 0.12 + r.z * 0.85;
		float wave = (far - front) * 15.0;
		float amp = r.w * exp(-wave * wave * 0.05) * exp(-r.z * 1.35);
		lean += d / max(far, 0.05) * cos(wave) * amp * 0.75;
		crest += max(sin(wave), 0.0) * amp;
	}
	if (w3_rain > 0.05) {
		// Delicate raindrop-sized concentric rings (15..30 cm radius) pattering organically across all open water!
		for (int ri = 0; ri < 3; ri++) {
			float scale = (ri == 0) ? 1.25 : ((ri == 1) ? 1.80 : 2.45);
			vec2 rp = c * scale + vec2(float(ri) * 19.7, float(ri) * 11.3);
			vec2 rc = floor(rp);
			vec2 rf = fract(rp) - 0.5;
			float h1 = fract(sin(dot(rc + vec2(float(ri) * 17.3, 4.1), vec2(127.1, 311.7))) * 43758.5453);
			float rate = 1.15 + 0.35 * float(ri) + 0.25 * h1;
			float cyc = floor(TIME * rate + h1 * 13.0);
			float age = fract(TIME * rate + h1 * 13.0);
			float act_h = fract(sin(dot(rc + vec2(cyc * 7.3, float(ri) * 29.1), vec2(269.5, 183.3))) * 43758.5453);
			float active = step(1.0 - (0.34 + 0.34 * w3_rain), act_h);
			vec2 jit = vec2(
				fract(sin(dot(rc + vec2(cyc * 3.1, 1.7), vec2(12.9898, 78.233))) * 43758.5453),
				fract(sin(dot(rc + vec2(cyc * 5.7, 9.3), vec2(39.346, 11.135))) * 43758.5453)
			) - 0.5;
			vec2 rd_v = rf - jit * 0.42;
			float rd = length(rd_v);
			float front = 0.03 + age * 0.34;
			float w1 = (rd - front) * 44.0;
			float w2 = (rd - max(0.01, front - 0.095)) * 44.0;
			float env = active * w3_rain * (1.0 - age) * (1.0 - age) * smoothstep(0.01, 0.07, age);
			float r1 = exp(-w1 * w1 * 0.24);
			float r2 = exp(-w2 * w2 * 0.28) * 0.48 * smoothstep(0.14, 0.30, age);
			float bead = exp(-rd * rd * 220.0) * smoothstep(0.18, 0.0, age) * 0.90;
			vec2 rdir = rd_v / max(rd, 0.004);
			lean += rdir * (cos(w1) * r1 + cos(w2) * r2 * 0.6) * env * 0.34;
			crest += (max(sin(w1), 0.0) * r1 * 0.48 + r2 * 0.26 + bead * 0.55) * env;
		}
	}
	vec3 n = normalize(vec3(lean.x, 1.0, lean.y));
	const vec3 TO_CAMERA = vec3(0.6123724, 0.5, 0.6123724);
	vec2 swell = vec2(0.0);
	if (open_water) {  // a long swell under the small waves
		vec2 q = c + (texture(noise, c * 0.05 + TIME * 0.004).rg - 0.5) * 3.0;
		float big = 0.35 + 0.65 * off;
		swell = WAY1 * cos(dot(q, WAY1) * 1.9 + TIME * 1.15) * 0.100
				+ WAY2 * cos(dot(q, WAY2) * 3.1 + TIME * 1.50 + ragged * 5.0) * 0.080
				+ WAY3 * cos(dot(q, WAY3) * 5.3 - TIME * 1.95 + ragged * 8.0) * 0.060
				+ WAY4 * cos(dot(q, WAY4) * 9.1 + TIME * 2.60) * 0.040;
		swell *= big * (0.55 + 0.9 * texture(noise, c * 0.021 + flow * TIME * 0.01).g);
		lean = lean * 0.30 + swell * 1.5;
		n = normalize(vec3(lean.x, 1.0, lean.y));
	}
	float thick = 1.0 - exp(-deep * murk);
	if (open_water) {
		thick = 1.0 - exp(-(deep * 1.1 + off * off * 3.4));
	}
	vec3 body = mix(shallow, deeper, smoothstep(0.0, 1.0, thick));
	vec3 col = body * (w3_sky * 1.3 + w3_sun * 0.42);
	float mirror = 0.02 + 0.42 * pow(1.0 - clamp(dot(n, TO_CAMERA), 0.0, 1.0), 2.6);
	vec3 back = reflect(-TO_CAMERA, n);
	col += w3_sky * mirror * (0.55 + 1.1 * smoothstep(0.2, 0.9, back.y));
	if (open_water) {  // the sky in the waves: their backs lighter, their fronts dark; far out patches of wind
		float side = dot(lean, vec2(0.7071));
		col *= 1.0 + clamp(side * 1.5, -0.32, 0.55);
		float peak = smoothstep(0.13, 0.30, side + (texture(noise, c * 1.1 + flow * TIME * 0.3).r - 0.5) * 0.22);
		col += (w3_sky * 0.45 + w3_sun * 0.12) * peak * 0.17 * off;
	}
	float glint = pow(max(dot(back, -w3_sun_dir), 0.0), 220.0) + 0.25 * pow(max(dot(back, -w3_sun_dir), 0.0), 40.0);
	col += w3_sun * glint * 0.8;
	col += texture(w3_grid, (at.xz + lean * 1.5 - w3_grid_rect.xy) * w3_grid_rect.z).rgb * w3_grid_rect.w * lamps * (open_water ? 0.10 + 0.45 * exp(-thick * 3.0) : 1.0);  // (deep water is no floor: a lamp shows on the bed near the shore, farther out only as broken pictures)
	if (glimmers > 0.0) {  // broken pictures of the lights on the far side, on the crests that lean to them
		vec2 m = at.xz - vec2(0.7071) * 1.5 + lean * 2.0;
		vec2 lie = vec2((c.x - c.y) * 0.045, (c.x + c.y) * 0.13);  // long across the view
		float slow = texture(noise, lie + flow * TIME * 0.10).r;
		float side_ = texture(noise, lie * 1.7 + 0.3 - flow * TIME * 0.08).r;
		float bands = sin((at.x + at.z) * 4.2 + slow * 15.0 + TIME * 0.9) * 0.6 + sin((at.x + at.z) * 7.8 + (at.x - at.z) * 0.6 - side_ * 13.0 - TIME * 1.3) * 0.4;
		float glimmer = smoothstep(0.15, 0.95, bands) * smoothstep(0.35, 0.60, side_) + crest * 0.5;
		col += texture(w3_grid, (m - w3_grid_rect.xy) * w3_grid_rect.z).rgb * w3_grid_rect.w * glimmer * glimmers;
	}
	float bubbles = texture(noise, c * 1.9 + flow * TIME * 0.5).r;
	float rim = smoothstep(0.085, 0.0, deep + (bubbles - 0.5) * 0.10);
	float foam = clamp(rim * 0.55 * froth + crest * 0.75, 0.0, 1.0);
	if (open_water) {
		float lace = texture(noise, c * 0.55 + lean * 0.10).r * 0.6 + texture(noise, c.yx * 1.3 - flow * TIME * 0.1).g * 0.4;
		float run = off * 3.2 + ragged * 1.1 + TIME * 0.075;  // lines of surf that come in and break up
		float line = fract(run);
		float surf = smoothstep(0.80, 0.97, line) * smoothstep(1.0, 0.985, line) + 0.45 * smoothstep(0.45, 0.90, line) * smoothstep(0.52, 0.62, lace);
		surf *= smoothstep(0.62, 0.10, off) * smoothstep(0.02, 0.10, share(c) - 0.42) * smoothstep(0.30, 0.52, lace);
		float edge_ = smoothstep(0.075, 0.015, deep) * smoothstep(0.34, 0.50, lace + 0.12);
		foam = clamp(max(surf * 0.85, edge_ * 0.80) + crest * 0.75, 0.0, 1.0);
		float c1 = texture(noise, c * 0.62 + flow * TIME * 0.16).r - 0.5;  // the sun through the waves, on the bed
		float c2 = texture(noise, c.yx * 0.57 - flow * TIME * 0.13).r - 0.5;
		float net = pow(max(1.0 - abs(c1 + c2) * 5.0, 0.0), 3.0);
		col += w3_sun * vec3(0.10, 0.13, 0.10) * net * exp(-thick * 3.2) * smoothstep(0.02, 0.15, deep);
	}
	col = mix(col, vec3(0.62, 0.68, 0.68) * (w3_sky + w3_sun * 0.55), foam);
	float mat_ = 0.0;
	if (weed > 0.0) {  // rafts of small leaves; a step pushes them apart
		float raft = texture(noise, c * 0.045 + flow * TIME * 0.004).r * 0.65 + texture(noise, c.yx * 0.17).r * 0.35 - crest * 0.35;
		float leafs = texture(noise, c * 2.6).r;
		mat_ = smoothstep(0.0, 0.05, raft - (1.0 - weed) + (leafs - 0.5) * 0.28);
		vec3 lamp = texture(w3_grid, (at.xz - w3_grid_rect.xy) * w3_grid_rect.z).rgb * w3_grid_rect.w;
		col = mix(col, vec3(0.050, 0.085, 0.022) * (0.5 + 1.1 * leafs) * (w3_sky + w3_sun * 0.4 + lamp), mat_);
	}
	if (only == 2) {  // where the bog begins must be seen at a glance, and not as a drawn line: scum that gathers here and is gone there, clear dark water behind it
		float crumbs = texture(noise, c * 1.4 + flow * TIME * 0.10).r;
		float lap = sin(TIME * 0.8 + ragged * 20.0) * 0.006;
		float drift_ = smoothstep(0.36, 0.62, texture(noise, c * 0.21 + 0.6).g);  // how much of it the water has washed together here
		float line1 = smoothstep(0.030 + 0.075 * drift_, 0.010, deep + lap + (crumbs - 0.5) * 0.070) * (0.30 + 0.70 * drift_);
		float line2 = smoothstep(0.022, 0.006, abs(deep + lap * 2.0 - 0.125 + (crumbs - 0.5) * 0.05)) * smoothstep(0.42, 0.58, crumbs);
		float near = smoothstep(0.30, 0.08, deep);
		col = mix(col, vec3(0.006, 0.016, 0.018) * (w3_sky + w3_sun) + w3_sky * mirror * 0.8, near * 0.75 * (1.0 - mat_ * 0.4));
		vec3 light = w3_sky * 1.25 + w3_sun * 0.8 + texture(w3_grid, (at.xz - w3_grid_rect.xy) * w3_grid_rect.z).rgb * w3_grid_rect.w * 0.5;
		foam = clamp(max(line1, line2 * 0.55), 0.0, 1.0);
		col = mix(col, vec3(0.42, 0.48, 0.32) * light, foam * (0.55 + 0.35 * crumbs));
	}
	float black = 0.0;
	if (foul.z > 0.0) {
		black = smoothstep(foul.z, foul.z * 0.45, distance(at.xz, foul.xy) + ragged * 5.0);
		col = mix(col, col * vec3(0.16, 0.20, 0.17) + w3_sky * pow(mirror, 1.5) * 0.12, black * 0.93);
	}
	ALBEDO = vec3(0.0);
	EMISSION = col;
	ALPHA = clamp(max(mix(0.10, open_water ? 0.97 : 0.84, thick), max(max(foam * 0.8, mat_), black * 0.90)), 0.0, 1.0) * smoothstep(0.0, 0.025, deep);
	ROUGHNESS = 1.0;
}
void light() {
}
