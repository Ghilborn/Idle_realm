shader_type spatial;
// The water of a fountain (FountainWater): two pools and a basin that mirror the stone above them and ring where water strikes, and the
// water that falls between them in strands. COLOR.r: what this corner belongs to. 0 the basin, 0.25 the bowl, 0.5 the small bowl, 1 falling water.
render_mode ambient_light_disabled, blend_mix, depth_draw_never, cull_disabled;
global uniform vec3 w3_sky;
global uniform vec3 w3_sun;
global uniform vec3 w3_sun_dir;
global uniform vec4 w3_grid_rect;
global uniform sampler2D w3_grid : filter_linear, repeat_disable;
uniform vec3 clear_water = vec3(0.036, 0.120, 0.105);
uniform vec3 deep_water = vec3(0.006, 0.040, 0.042);
uniform vec3 stone = vec3(0.30, 0.27, 0.22);
uniform float lit = 0.0;  // the oil lamps under the rims, 0 by day
uniform vec3 lamp_tone = vec3(1.0, 0.52, 0.19);
varying vec3 at;
varying vec3 lp;
const vec3 TO_CAMERA = vec3(0.6123724, 0.5, 0.6123724);

float hash(vec2 p) {
	p = fract(p * vec2(0.1031, 0.1130));
	p += dot(p, p.yx + 33.33);
	return fract((p.x + p.y) * p.x * 17.0);
}
float value(vec2 p, float wrap) {  // smooth noise; wrap: it closes after so many cells along x (0: never)
	vec2 i = floor(p);
	vec2 f = p - i;
	f = f * f * (3.0 - 2.0 * f);
	vec2 a = i;
	vec2 b = i + vec2(1.0, 0.0);
	if (wrap > 0.0) {
		a.x = mod(a.x, wrap);
		b.x = mod(b.x, wrap);
	}
	return mix(mix(hash(a), hash(b), f.x), mix(hash(a + vec2(0.0, 1.0)), hash(b + vec2(0.0, 1.0)), f.x), f.y);
}
void vertex() {
	lp = VERTEX;
	at = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
}
void fragment() {
	vec3 lamps = texture(w3_grid, (at.xz - w3_grid_rect.xy) * w3_grid_rect.z).rgb * w3_grid_rect.w;
	if (COLOR.r > 0.75) {  // falling: strands that thin out, brighter where they tear
		float turns = UV.x;
		float u = UV.y;
		float lobes = COLOR.g * 255.0;
		float fall = sqrt(u);  // (its way in the time it has fallen)
		float a;
		float bright;
		if (lobes > 0.5) {  // one stream from each notch in the lip: it draws together as it falls, frays, and ends in drops
			float n = turns * lobes;
			float who = floor(n);
			float x = fract(n) - 0.5;
			float gust = value(vec2(who * 7.3, TIME * 0.9), 0.0) - 0.5;
			x += gust * 0.05 * u + (value(vec2(who * 3.1, fall * 5.0 - TIME * 3.4), 0.0) - 0.5) * 0.05 * u;
			float w = mix(0.215, 0.105, smoothstep(0.0, 0.55, u)) + 0.05 * smoothstep(0.6, 1.0, u) + (value(vec2(who * 5.0 + 11.0, fall * 9.0 - TIME * 6.8), 0.0) - 0.5) * 0.075;
			float in_ = 1.0 - smoothstep(w * 0.05, w, abs(x));
			float thread = value(vec2(x * 46.0 + who * 19.0, fall * 3.0 - TIME * 3.1), 0.0);
			float bead = value(vec2(x * 60.0 + who * 13.0, fall * 24.0 - TIME * 17.0), 0.0);
			float loose = smoothstep(0.35, 1.0, u);
			float strand = smoothstep(0.35, 0.85, thread * 0.7 + bead * 0.35);
			a = in_ * mix(0.16 + 0.50 * strand, 0.05 + 0.85 * smoothstep(0.42, 0.72, bead * 0.6 + thread * 0.45), loose);
			float drop = smoothstep(0.87, 0.95, value(vec2(n * 34.0, fall * 26.0 - TIME * 16.0), 0.0)) * (1.0 - smoothstep(w, w * 1.7, abs(x))) * loose;  // drops that left it
			a = max(a, drop * 0.45);
			bright = max(strand * in_, drop);
		} else {  // a thin sheet: clear at the lip, torn into threads and drops below
			float fine = value(vec2(turns * 120.0, fall * 1.6 - TIME * 1.8), 120.0);
			float wide = value(vec2(turns * 38.0, fall * 1.1 - TIME * 1.2), 38.0);
			float bead = value(vec2(turns * 130.0, fall * 16.0 - TIME * 14.0), 130.0);
			float strand = smoothstep(0.36, 0.80, fine * 0.55 + wide * 0.60);
			a = mix(0.24 + 0.50 * strand, strand * (0.42 + 0.75 * smoothstep(0.3, 0.7, bead)), smoothstep(0.05, 0.75, u));
			bright = strand * (0.45 + 0.55 * bead);
		}
		ALBEDO = vec3(0.0);
		SPECULAR = 0.0;
		ROUGHNESS = 1.0;
		EMISSION = (w3_sky * 0.82 + w3_sun * (0.08 + 0.34 * bright)) * (0.30 + 0.66 * bright) * vec3(0.90, 0.97, 1.0) + lamps * 0.13 + lamp_tone * lit * (0.10 + 0.34 * bright) * smoothstep(1.5, 0.45, lp.y);
		ALPHA = clamp(a, 0.0, 0.92);
	} else {
		bool basin = COLOR.r < 0.1;
		bool bowl = !basin && COLOR.r < 0.4;
		float strike = basin ? 0.962 : (bowl ? 0.445 : 0.215);  // where the water from above comes down
		float edge = basin ? 1.45 : (bowl ? 0.72 : 0.325);
		float r = length(lp.xz);
		vec2 out_ = lp.xz / max(r, 0.001);
		float turn = atan(lp.z, lp.x);
		float busy = basin ? pow(0.5 - 0.5 * cos(turn * 12.0), 1.4) : 1.0;
		float away = r - strike;
		float way = abs(away);
		float own = 1.0;
		if (basin) {  // the nearest stream, and how far from where it strikes
			float who = floor(turn * 1.9098593) + 0.5;
			float near = who / 1.9098593;
			vec2 from = lp.xz - vec2(cos(near), sin(near)) * strike;
			away = length(from);
			way = away;
			out_ = from / max(away, 0.001);
			own = 0.55 + 0.75 * hash(vec2(who * 3.7, 1.3)) * (0.7 + 0.6 * value(vec2(who * 9.1, TIME * 1.7), 0.0));
			busy = own;
		}
		vec2 lean = out_ * sign(away) * cos(way * 46.0 - TIME * 9.5 + value(lp.xz * 9.0, 0.0) * 1.6) * exp(-way * 5.2) * 0.24 * busy;
		vec2 q = lp.xz * 6.5;
		lean += vec2(value(q + vec2(TIME * 0.55, 3.1), 0.0) - value(q + vec2(-TIME * 0.45, 9.7), 0.0), value(q.yx + vec2(TIME * 0.5, 5.3), 0.0) - value(q.yx + vec2(1.7, -TIME * 0.6), 0.0)) * 0.13;
		vec3 n = normalize(vec3(lean.x, 1.0, lean.y));
		vec3 back = reflect(-TO_CAMERA, n);
		// what the mirror shows: the sky, or the stone the ray meets on its way up
		vec3 seen = w3_sky * (0.75 + 0.5 * smoothstep(0.2, 0.9, back.y));
		vec2 go = back.xz / max(back.y, 0.12);
		float high = basin ? 0.80 : (bowl ? 0.42 : 9.0);
		float wide_ = basin ? 0.73 : (bowl ? 0.33 : 0.0);
		float post = basin ? 0.26 : (bowl ? 0.11 : 0.085);
		vec3 rock = stone * (w3_sky * 0.55 + w3_sun * 0.10);
		float under = 1.0 - smoothstep(wide_ - 0.16, wide_ + 0.16, length(lp.xz + go * high));
		vec2 g = normalize(go);
		float along = clamp(-dot(lp.xz, g), 0.0, length(go) * high);
		float pillar = (1.0 - smoothstep(post - 0.07, post + 0.09, length(lp.xz + g * along))) * step(0.001, along);
		float wall = smoothstep(edge - 0.02, edge + 0.02, length(lp.xz + go * (basin ? 0.19 : 0.035)));
		seen = mix(seen, rock * 0.60, under * 0.85);
		seen = mix(seen, rock * 1.15, max(pillar, wall));
		float mirror = 0.12 + 0.70 * pow(1.0 - clamp(dot(n, TO_CAMERA), 0.0, 1.0), 2.0);
		seen = mix(seen, w3_sky * 0.9, 0.75 * exp(-way * 9.0) * busy);  // (broken water mirrors nothing)
		// the floor shows through: paler and greener where it is shallow at the wall and round the foot, dark between
		float shelf = max(smoothstep(edge - (basin ? 0.42 : 0.25), edge, r), basin ? 1.0 - smoothstep(0.30, 0.62, r) : 0.0);
		float weeds = value(lp.xz * 5.0, 0.0) * 0.6 + value(lp.xz * 13.0, 0.0) * 0.4;
		vec3 body = mix(mix(clear_water, deep_water, basin ? 0.85 : 0.25), stone * 0.42 * vec3(0.72, 0.95, 0.66), 0.55 * shelf);
		body *= (0.80 + 0.40 * weeds) * (w3_sky * 1.2 + w3_sun * 0.40);
		vec3 col = mix(body, seen, mirror);
		float glint = pow(max(dot(back, -w3_sun_dir), 0.0), 160.0) + 0.18 * pow(max(dot(back, -w3_sun_dir), 0.0), 28.0);
		col += w3_sun * glint * 0.9;
		col += lamps * (0.05 + 0.10 * mirror);
		float lumps = value(lp.xz * 34.0 + TIME * vec2(1.3, -0.9), 0.0);
		float froth = basin ? smoothstep(0.30, 0.95, exp(-way * way * 210.0 / own) * (0.55 + 0.75 * lumps) + 0.55 * exp(-way * way * 1400.0)) * own : 0.85 * exp(-way * way * 900.0) * smoothstep(0.22, 0.70, value(lp.xz * 26.0 + TIME * vec2(1.1, -0.8), 0.0) * 0.8 + 0.25 * lumps);
		froth += 0.22 * busy * pow(max(0.0, cos(way * 46.0 - TIME * 9.5)), 3.0) * exp(-way * 6.0);  // rings run out from it
		if (basin) {
			froth += 0.30 * exp(-pow((r - 0.315) * 48.0, 2.0)) * smoothstep(0.38, 0.72, value(lp.xz * 30.0 + TIME * vec2(0.5, 0.4), 0.0));  // a rim of foam round the foot
		}
		froth += 0.16 * exp(-way * 9.0) * busy * smoothstep(0.45, 0.85, value(lp.xz * 26.0 + TIME * vec2(0.9, -0.7), 0.0));
		froth += 0.30 * smoothstep(edge - 0.045, edge, r) * smoothstep(0.45, 0.75, value(vec2(turn * 22.0, TIME * 0.6), 0.0));
		if (basin) {  // eight lamps under the rim shine into the water, and their light swims on it
			float each = pow(0.5 + 0.5 * cos(turn * 8.0), 3.0);
			float swim = 0.75 + 0.5 * value(lp.xz * 7.0 + TIME * vec2(0.8, -0.6), 0.0);
			col += lamp_tone * lit * swim * (0.95 * each * smoothstep(edge - 0.75, edge, r) + 0.16 * smoothstep(0.2, edge, r));
		}
		froth = clamp(froth, 0.0, 0.9);
		col = mix(col, w3_sky * 0.95 + w3_sun * 0.22 + lamps * 0.12, froth);
		ALBEDO = vec3(0.0);
		SPECULAR = 0.0;
		ROUGHNESS = 1.0;
		EMISSION = col;
		ALPHA = clamp((basin ? 0.80 : 0.62) + froth * 0.3 + glint * 0.4, 0.0, 1.0);
	}
}
