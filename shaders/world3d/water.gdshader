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
uniform sampler2D streams : filter_linear, repeat_enable, hint_default_black;  // Ground3D: b how much of the water is still a great river's own (river.gdshader)
uniform bool open_water = false;  // seas and lakes: wide shallows, surf, a swell
uniform float surf = 0.0;  // 1 = breakers roll in over the shallows (S5-06)
uniform float sea = 0.0;  // 1 = the open sea out of sea_waves.png and sea_foam.png (S5-06)
uniform sampler2D sea_waves : filter_linear_mipmap_anisotropic, repeat_enable;  // how steep, how high, where the crests fold over
uniform sampler2D sea_foam : filter_linear_mipmap_anisotropic, repeat_enable;  // lace, bubbles, clouds, strips
uniform float rivers = 0.0;  // 1 = rivers run into the ponds: their water goes out softly where such a one comes in
uniform float still = 0.0;  // 1 = the open water here is a pond or a lake among trees: hardly a wave, no surf, clear down to its bed by the bank, green and calm in the middle (S4-07)
uniform vec3 pond_near = vec3(0.052, 0.150, 0.098);  // the still water's own look (Water3D.POND): its colour where it is thin, where it is deep,
uniform vec3 pond_far = vec3(0.007, 0.056, 0.060);
uniform vec4 pond_how = vec4(1.9, 1.7, 0.16, 0.42);  // how fast it hides its bed as it gets deeper, and towards the middle; how much it hides at the least; duckweed
uniform vec4 pond_light = vec4(1.0, 1.0, 1.0, 1.0);  // ruffled patches, the sky in it, the sun's net on the bed, waves
uniform float spring = 0.0;  // 1 = an oasis: clear and turquoise (S5-05)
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
#include "res://shaders/world3d/wake.gdshaderinc"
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
		wash = sin(TIME * 0.75 + ragged * 14.0) * 0.035 * (1.0 - still * 0.85) * smoothstep(0.35, 0.6, share(c));  // it runs up the beach and back
	}
	float deep = at.y + wash - bed(c);
	if (only == 2) {  // the bog's edge wanders in and out of the moss
		deep += ((texture(noise, c / 5.0).r - 0.5) * 0.12 + (texture(noise, c.yx / 1.9).g - 0.5) * 0.07) * smoothstep(0.20, 0.0, deep);
	}
	if (deep < 0.0) {
		discard;
	}
	float meet = 1.0;
	float own = 0.0;
	if (only > 0) {  // is there water in or beside this cell? (a dry hollow has none)
		ivec2 cell = ivec2(floor(c));
		int mine = 0;
		int other = 0;
		float both = 0.0;
		float most = 0.0;
		vec2 bent = c + (vec2(texture(noise, c * 0.071).r, texture(noise, c.yx * 0.083 + 0.4).g) - 0.5) * 1.5;  // (where a bog meets the sea they part along a winding line and run into each other)
		for (int y = -1; y <= 1; y++) {
			for (int x = -1; x <= 1; x++) {
				int k = int(texelFetch(map, (cell + ivec2(x, y)) & ivec2(255), 0).r * 255.0 + 0.5);
				vec2 to = (vec2(cell + ivec2(x, y)) + 0.5 - bent) / 1.9;
				float w = max(1.0 - dot(to, to), 0.0);
				mine += int(k == (only == 1 ? 0 : 11));
				vec2 off_ = (vec2(cell + ivec2(x, y)) + 0.5 - c) / 1.9;
				most = max(most, k == 0 ? 1.0 - dot(off_, off_) : 0.0);
				other += int(k == (only == 1 ? 11 : 0));
				both += k == (only == 1 ? 0 : 11) ? w : k == (only == 1 ? 11 : 0) ? -w : 0.0;
			}
		}
		meet = other == 0 ? 1.0 : smoothstep(-0.45, 0.45, both);
		if (rivers > 0.0 && only == 1) {
			meet *= mix(rivers > 1.5 ? smoothstep(0.38, 0.86, most) : 1.0, smoothstep(0.38, 0.74, most), still);
		}
		if (only == 1) {  // before the mouth of a great river the two waters pass into each other, with nothing left out between them
			own = textureLod(streams, c / 256.0, 0.0).b;
			if (own > 0.002) {
				mine += 1;
				meet = max(meet, smoothstep(0.0, 0.20, own));
			}
		}
		if (mine == 0 || meet < 0.01) {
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
	vec4 stirred = wake(at.xz);
	lean += stirred.xy * 1.6 / (1.0 + length(stirred.xy) * 4.0);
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
		lean = lean * mix(0.30, 0.42, still) + swell * mix(1.5, 0.22, still);
		lean *= mix(1.0, mix(pond_light.w, 1.0, spring), still);
		if (still * (1.0 - spring) > 0.01) {  // a pond: a breath of wind, no more
			lean += (texture(sea_waves, c / 5.6 - vec2(0.80, 0.60) * TIME * 0.010).rg - 0.5 + (texture(sea_waves, c.yx / 2.3 + TIME * 0.012).gr - 0.5) * 0.5) * 0.42 * pond_light.w * still * (1.0 - spring);
		}
		n = normalize(vec3(lean.x, 1.0, lean.y));
	}
	float out_ = 0.0;  // how far out: 0 at the shore, 1 where nothing but water is about
	float high = 0.0;
	float caps = 0.0;
	if (sea > 0.5) {
		const mat2 ASIDE = mat2(vec2(0.848, 0.530), vec2(-0.530, 0.848));
		const vec2 WIND = vec2(0.80, 0.60);
		vec2 q = c + vec2(sin(c.y * 0.31 + TIME * 0.10) + 0.6 * sin(c.x * 0.19 - 1.3), sin(c.x * 0.27 - TIME * 0.08) + 0.6 * sin(c.y * 0.17 + 0.7)) * 0.55;  // (no wave comes twice in one picture)
		vec4 one = texture(sea_waves, q / 13.0 - WIND * TIME * 0.026);
		vec4 two = texture(sea_waves, ASIDE * q / 5.7 - WIND * TIME * 0.041);
		vec4 few = texture(sea_waves, q.yx / 2.1 - WIND * TIME * 0.075);
		out_ = smoothstep(0.46, 0.97, textureLod(shoal, c / 256.0, 4.0).r + ragged * 0.05);
		float blow = mix(0.30, 1.0, max(out_, off * 0.6)) * (0.72 + 0.56 * texture(noise, c * 0.013 + flow * TIME * 0.006).g);  // the wind lies in patches on it
		vec2 steep = (one.rg - 0.5) * 1.25 + ((two.rg - 0.5) * ASIDE) * 0.80 + (few.gr - 0.5) * 0.42;
		high = ((one.b - 0.5) * 1.5 + (two.b - 0.5) * 0.6) * blow;
		caps = clamp(one.a * 1.1 + two.a * 0.35 - 0.62, 0.0, 1.0) * blow * smoothstep(0.35, 0.9, max(out_, off * 0.7));
		lean = lean * 0.16 - steep * blow;
		n = normalize(vec3(lean.x, 1.0, lean.y));
	}
	float thick = 1.0 - exp(-deep * murk);
	if (open_water) {
		thick = 1.0 - exp(-(deep * mix(1.1, mix(pond_how.x, 2.6, spring), still) + off * off * mix(3.4, mix(pond_how.y, 2.2, spring), still)));
	}
	vec3 body = mix(mix(shallow, mix(pond_near, vec3(0.070, 0.235, 0.165), spring), still), mix(deeper, mix(pond_far, vec3(0.006, 0.070, 0.072), spring), still), smoothstep(0.0, 1.0, thick));
	if (sea > 0.5) {  // clear green over the sand, then blue-green, then the deep
		thick = 1.0 - exp(-(deep * 1.3 + (off * off * 0.95 + out_ * out_ * 3.2) * smoothstep(0.0, 0.34, deep)));  // (thin water is clear, however far out)
		body = mix(vec3(0.052, 0.300, 0.262), vec3(0.014, 0.148, 0.182), smoothstep(0.10, 0.62, thick));
		body = mix(body, vec3(0.0045, 0.054, 0.090), smoothstep(0.52, 0.97, thick));
		body *= 1.0 + 0.75 * high;
		body += vec3(0.006, 0.075, 0.062) * pow(clamp(high * 1.7, 0.0, 1.0), 2.0) * (0.35 + 0.65 * thick);  // light comes through a crest
	}
	vec3 col = body * (w3_sky * 1.3 + w3_sun * 0.42);
	float mirror = 0.02 + 0.42 * pow(1.0 - clamp(dot(n, TO_CAMERA), 0.0, 1.0), 2.6);
	vec3 back = reflect(-TO_CAMERA, n);
	col += w3_sky * mirror * (1.0 - 0.45 * still) * mix(1.0, mix(pond_light.y, 1.0, spring), still) * (0.55 + 1.1 * smoothstep(0.2, 0.9, back.y));
	if (sea > 0.5) {  // the sky in it: hardly any where one looks down into a wave, much on its far side
		float over = clamp(dot(n, TO_CAMERA), 0.0, 1.0);
		col -= w3_sky * mirror * (0.55 + 1.1 * smoothstep(0.2, 0.9, back.y));
		col += w3_sky * (0.022 + 0.46 * pow(1.0 - over, 3.2)) * mix(vec3(0.80, 0.98, 1.10), vec3(1.25, 1.18, 1.08), smoothstep(0.75, 0.30, back.y));
		col *= 0.90 + 0.20 * texture(noise, c * 0.017 - flow * TIME * 0.004).r;
	} else if (open_water) {  // the sky in the waves: their backs lighter, their fronts dark; far out patches of wind
		float side = dot(lean, vec2(0.7071));
		col *= 1.0 + clamp(side * 1.5, -0.32, 0.55);
		float peak = smoothstep(0.13, 0.30, side + (texture(noise, c * 1.1 + flow * TIME * 0.3).r - 0.5) * 0.22);
		col += (w3_sky * 0.45 + w3_sun * 0.12) * peak * 0.17 * off * (1.0 - still);
		if (still > 0.0) {  // calm: only broad soft patches where a breath of wind has ruffled it
			float breath = smoothstep(0.35, 0.65, textureLod(noise, c * 0.028 + flow * TIME * 0.012, 2.0).r);
			col += (w3_sky * vec3(0.007, 0.014, 0.015) + w3_sun * vec3(0.002, 0.005, 0.005)) * breath * thick * still * mix(pond_light.x, 0.4, spring);
			col *= 1.0 - still * 0.45 * smoothstep(0.07, 0.0, deep);  // the wet rim under the bank
		}
	}
	float glint = pow(max(dot(back, -w3_sun_dir), 0.0), 220.0) + 0.25 * pow(max(dot(back, -w3_sun_dir), 0.0), 40.0);
	if (sea > 0.5) {
		glint = smoothstep(0.86, 0.985, dot(back, normalize(-w3_sun_dir + vec3(0.0, 0.25, 0.0)))) * smoothstep(0.52, 0.72, texture(sea_foam, c / 1.9 + flow * TIME * 0.09).b * 0.55 + texture(sea_waves, c / 0.9 - flow * TIME * 0.12).b * 0.45) * 0.55;
	}
	col += w3_sun * glint * 0.8 * mix(1.0, mix(pond_light.y, 1.0, spring), still);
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
		float surf_ = 0.0;
		float foam_run = 0.0;
		float lines = smoothstep(0.80, 0.97, line) * smoothstep(1.0, 0.985, line) + 0.45 * smoothstep(0.45, 0.90, line) * smoothstep(0.52, 0.62, lace);
		lines *= smoothstep(0.62, 0.10, off) * smoothstep(0.02, 0.10, share(c) - 0.42) * smoothstep(0.30, 0.52, lace);
		if (surf > 0.5) {  // breakers: each a bright broken front, clear green water standing up behind it, foam it drags along
			float roll = 0.0;
			float glass = 0.0;
			for (float k = 0.0; k < 1.5; k += 1.0) {
				float beat = TIME * 0.078 + texture(noise, c * 0.021).r * 1.3 + k * 0.5;
				float age = fract(beat);
				float d = off - mix(0.60, 0.015, age) + (texture(noise, c * 0.16 + floor(beat) * 0.31).r - 0.5) * 0.10;
				float up = smoothstep(0.02, 0.30, age) * smoothstep(1.0, 0.90, age);
				float torn = smoothstep(0.30, 0.50, lace + 0.10);
				roll = max(roll, up * smoothstep(-0.010, 0.002, d) * (exp(-max(d, 0.0) * 75.0) + 0.55 * exp(-max(d, 0.0) * 14.0) * smoothstep(0.46, 0.58, lace)) * torn);
				glass = max(glass, up * exp(-pow((d - 0.045) * 26.0, 2.0)));
			}
			surf_ = roll * smoothstep(0.02, 0.10, share(c) - 0.40);
			col += vec3(0.020, 0.115, 0.095) * (w3_sky + w3_sun * 0.5) * glass * (1.0 - surf_);
			foam_run = max(foam_run, surf_);
		}
		float edge_ = smoothstep(0.075, 0.015, deep) * smoothstep(0.34, 0.50, lace + 0.12) * (1.0 - 0.75 * surf);  // (with breakers the sheet runs on up the sand: Ground3D draws its rim)
		foam = clamp(max(max(lines * 0.85, foam_run), edge_ * 0.80) * (1.0 - still * 0.90) + crest * 0.75, 0.0, 1.0);
		if (sea > 0.5) {  // breakers that run in along the shore: a bright front, behind it the foam comes apart into lace and is gone before the next
			vec4 web = texture(sea_foam, c / 6.2 + lean * 0.03 + flow * TIME * 0.004);
			vec4 fizz = texture(sea_foam, c.yx / 2.7 + lean * 0.05 - flow * TIME * 0.008);
			float lace_ = web.r * 0.72 + fizz.r * 0.30 + fizz.g * 0.16;
			float much = 0.0;
			float glass = 0.0;
			float bend = (texture(noise, c * 0.075).r - 0.5) * 0.20 + (texture(noise, c * 0.23 + 0.4).g - 0.5) * 0.045;
			for (float k = 0.0; k < 2.5; k += 1.0) {
				float beat = TIME * 0.055 + texture(noise, c * 0.013).g * 1.1 + k / 3.0;
				float age = fract(beat);
				float d = off - mix(0.74, 0.0, pow(age, 0.85)) + bend * (0.5 + 0.5 * age) + (texture(noise, c * 0.05 + floor(beat) * 0.37).r - 0.5) * 0.12;
				float up = smoothstep(0.05, 0.34, age) * smoothstep(1.0, 0.93, age);
				float gap = smoothstep(0.30, 0.52, texture(noise, c * 0.034 + floor(beat) * 0.61 + k * 0.3).g);  // (no front is whole from end to end)
				float front = smoothstep(-0.012, 0.003, d) * exp(-max(d, 0.0) * mix(46.0, 24.0, age));
				float tail = smoothstep(-0.004, 0.02, d) * exp(-max(d, 0.0) * 6.5) * (0.30 + 0.55 * age);
				much = max(much, up * max(front * (0.45 + 0.75 * gap), tail * (0.35 + 0.65 * gap)));
				glass = max(glass, up * gap * exp(-pow((d + 0.022) * 34.0, 2.0)));  // the clear wall of water before it breaks
			}
			much *= smoothstep(0.01, 0.08, share(c) - 0.38);
			much = max(much, smoothstep(0.040, 0.006, deep) * 0.46);
			float torn = smoothstep(1.02 - much, 1.22 - much * 0.75, lace_ + 0.34 * much);
			float white_ = smoothstep(0.62, 0.95, caps * 0.95 + lace_ * 0.42) * smoothstep(0.05, 0.25, caps) + 0.40 * smoothstep(0.04, 0.5, caps) * smoothstep(0.42, 0.75, lace_);
			foam = clamp(max(torn, white_ * 0.85) + crest * 0.6, 0.0, 1.0);
			col += vec3(0.012, 0.130, 0.105) * (w3_sky + w3_sun * 0.5) * glass * (1.0 - foam);
		}
		float c1 = texture(noise, c * 0.62 + flow * TIME * 0.16).r - 0.5;  // the sun through the waves, on the bed
		float c2 = texture(noise, c.yx * 0.57 - flow * TIME * 0.13).r - 0.5;
		float net = pow(max(1.0 - abs(c1 + c2) * 5.0, 0.0), 3.0);
		if (still * (1.0 - spring) > 0.01 || sea > 0.5) {
			vec2 q = c + vec2(sin(c.y * 1.1 + TIME * 0.5), sin(c.x * 1.3 - TIME * 0.4)) * 0.10;
			net = mix(net, 0.75 * texture(sea_foam, q / 7.0 + TIME * 0.004).r + 0.45 * texture(sea_foam, q.yx / 4.6 - TIME * 0.005).r, max(still * (1.0 - spring), sea));
		}
		col += w3_sun * vec3(0.10, 0.13, 0.10) * net * exp(-thick * mix(3.2, 2.7, still * (1.0 - spring))) * smoothstep(0.02, 0.15, deep) * mix(1.0, mix(pond_light.z, 1.0, spring), still);
	}
	float stirs = 0.0;
	if (wake_rect.w > 0.0) {  // whoever wades in it (as in river.gdshader)
		float side = dot(stirred.xy, vec2(-0.7071)) * 7.5;
		side /= 1.0 + abs(side) * 1.3;
		col *= 1.0 + min(side, 0.0) * 0.85;
		col += (w3_sky * vec3(0.85, 1.0, 1.1) * 0.34 + w3_sun * 0.09) * max(side - 0.03, 0.0);
		stirs = abs(side) * 0.80;
		vec2 wp = wake_place(at.xz);
		float lace = only == 2 ? texture(noise, wp * 0.9).r : texture(sea_foam, wp * 0.42 + lean * 0.03).r * 0.62 + texture(sea_foam, wp.yx * 0.95 + 0.3).r * 0.38;
		foam = max(foam, wake_white(stirred, lace) * (only == 2 ? 0.35 : 0.85));
	}
	col = mix(col, vec3(0.62, 0.68, 0.68) * (w3_sky + w3_sun * 0.55), foam);
	float mat_ = 0.0;
	float weeds = weed + still * mix(pond_how.w, 0.32, spring) * smoothstep(0.42, 0.14, off) * float(open_water);
	if (weeds > 0.0) {  // rafts of small leaves; a step pushes them apart
		float raft = texture(noise, c * 0.045 + flow * TIME * 0.004).r * 0.65 + texture(noise, c.yx * 0.17).r * 0.35 - crest * 0.35;
		float leafs = texture(noise, c * 2.6).r;
		mat_ = smoothstep(0.0, 0.05, raft - (1.0 - weeds) + (leafs - 0.5) * 0.28);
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
	ALPHA = clamp(max(mix(mix(0.10, mix(pond_how.z, 0.34, spring), still * float(open_water)), open_water ? 0.97 : 0.84, thick), max(max(max(foam * 0.8, stirs), mat_), black * 0.90)), 0.0, 1.0) * smoothstep(0.0, 0.025, deep);
	ALPHA = 1.0 - pow(1.0 - min(ALPHA, 0.995), 1.0 - own);  // (as much as the river leaves: together the two hide the bed as one would)
	ALPHA *= meet;
	ROUGHNESS = 1.0;
}
void light() {
}
