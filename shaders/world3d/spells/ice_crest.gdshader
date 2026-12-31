shader_type spatial;
// The breaker of the Frost Wave: water that freezes as it curls over. A back that rises, a lip that hangs over in icicles, a hollow face.
render_mode unshaded, cull_disabled, shadows_disabled, fog_disabled;
#include "res://shaders/world3d/spells/kit.gdshaderinc"
#include "res://shaders/world3d/spells/frost.gdshaderinc"
uniform sampler2D frost : filter_linear_mipmap, repeat_enable;
uniform sampler2D flow : filter_linear_mipmap, repeat_enable;
uniform vec3 hot : source_color;
uniform vec3 mid : source_color;
uniform vec3 low : source_color;
instance uniform float age = 0.0;
varying vec3 at;
varying vec3 face;
varying float broken;

// From behind over the lip and down the hollow face (forward, up), one unit high.
const vec2 LINE[9] = {vec2(-2.05, 0.0), vec2(-1.40, 0.10), vec2(-0.85, 0.34), vec2(-0.42, 0.68), vec2(-0.12, 0.98), vec2(0.24, 1.10), vec2(0.52, 0.94), vec2(-0.16, 0.46), vec2(0.84, 0.0)};

vec2 line(float v) {
	float f = clamp(v, 0.0, 0.9999) * 8.0;
	int i = int(f);
	float t = fract(f);
	vec2 b = LINE[i], c = LINE[i + 1];
	vec2 a = i > 0 ? LINE[i - 1] : b * 2.0 - c, d = i < 7 ? LINE[i + 2] : c * 2.0 - b;
	return 0.5 * (2.0 * b + (c - a) * t + (2.0 * a - 5.0 * b + 4.0 * c - d) * t * t + (3.0 * b - a - 3.0 * c + d) * t * t * t);
}

vec3 crest(vec2 uv) {
	float s = age - start, gone = clamp(s * speed, 0.0, reach), x = uv.x * 2.0 - 1.0;
	float grows = smoothstep(0.0, 0.18, s) * (1.0 - 0.75 * smoothstep(reach / speed - 0.05, reach / speed + 0.30, s));
	float swell = ring > 0.5 ? sin(uv.x * 43.9823 + gone * 0.8) * 0.5 + sin(uv.x * 81.6814 - gone + 1.7) * 0.3 : sin(x * 4.2 + gone * 0.8) * 0.30 + sin(x * 11.0 - gone * 1.1 + 1.7) * 0.18;
	float broken_ = textureLod(flow, vec2(ring > 0.5 ? uv.x * 2.0 : uv.x * 0.7 + 0.2, gone * 0.03), 2.0).r;
	float h = mix(ring > 0.5 ? 0.30 : 0.98, ring > 0.5 ? 1.45 : 1.14, smoothstep(0.25, 0.75, broken_)) * (tallest * (ring > 0.5 ? 1.0 : pow(max(1.0 - x * x, 0.0), 0.85)) + swell * 0.115 * tallest) * grows;
	vec2 l = line(uv.y);
	float curl = smoothstep(0.58, 0.74, uv.y) * (1.0 - smoothstep(0.76, 0.86, uv.y));
	float fingers = curl * (ring > 0.5 ? 0.15 * sin(uv.x * 169.646) + 0.12 * sin(uv.x * 295.31 + 1.0) : 0.17 * pow(abs(sin(uv.x * 17.0 + 0.9 * sin(uv.x * 7.0))), 2.0) + 0.10 * abs(sin(uv.x * 41.0 + 1.0)));
	if (ring < 0.5) {  // no two teeth alike
		fingers *= mix(0.35, 1.55, smoothstep(0.30, 0.72, textureLod(flow, vec2(uv.x * 1.7 + 0.1, 0.37), 1.0).r));
	}
	float z = l.x * mix(0.65, 1.0, h / tallest) * tallest / 1.75 + fingers * 0.35 - (ring > 0.5 ? 0.0 : x * x * 1.75) + swell * 0.12 - 0.1;
	if (ring > 0.5) {
		float a = uv.x * 6.2831853;
		return vec3(cos(a), 0.0, sin(a)) * max(gone + z, 0.0) + vec3(0.0, (l.y - max(fingers, 0.0) * 0.9) * h + 0.02, 0.0);
	}
	return way * (gone + z) + side * x * wide * 0.56 + vec3(0.0, (l.y - max(fingers, 0.0) * 0.9) * h + 0.02, 0.0);
}

float hash(vec2 p) {
	return fract(sin(dot(p, vec2(41.3, 289.1))) * 43758.5453) - 0.5;
}

void vertex() {
	vec3 p = crest(UV);
	// every corner a little off its place: it is made of facets, like broken ice
	vec2 id = floor(UV * vec2(ring > 0.5 ? 96.0 : 64.0, 22.0) + 0.5);
	id.x = ring > 0.5 ? mod(id.x, 96.0) : id.x;
	float rough = smoothstep(0.02, 0.15, UV.y) * smoothstep(0.0, 0.2, age - start) * (ring > 0.5 ? 0.17 : 0.035);
	p += vec3(hash(id), hash(id + 7.0), hash(id + 19.0)) * rough;
	vec3 du = crest(UV + vec2(0.015, 0.0)) - crest(UV - vec2(0.015, 0.0));
	vec3 dv = crest(UV + vec2(0.0, 0.02)) - crest(UV - vec2(0.0, 0.02));
	face = normalize(cross(dv, du) + vec3(0.0, 0.0001, 0.0));
	VERTEX = p;
	at = (MODEL_MATRIX * vec4(p, 1.0)).xyz;
	broken = smoothstep(reach / speed - 0.02, reach / speed + 0.34, age - start);
}

void fragment() {
	if (age < start) {
		discard;
	}
	float v = UV.y, x = ring > 0.5 ? 0.0 : abs(UV.x * 2.0 - 1.0);
	vec2 p = blocks(vec2(UV.x * (ring > 0.5 ? floor(reach * 6.28) : wide), v * 2.6), 1.0);
	vec3 e = normalize((INV_VIEW_MATRIX * vec4(0.0, 0.0, 1.0, 0.0)).xyz);
	vec3 flat_n = normalize(cross(dFdx(at), dFdy(at)));
	flat_n *= dot(flat_n, e) < 0.0 ? -1.0 : 1.0;
	vec3 n = normalize(face) * (dot(face, e) < 0.0 ? -1.0 : 1.0);
	n = normalize(mix(n, flat_n, ring > 0.5 ? 0.72 : 0.15));
	vec4 f = texture(frost, p * vec2(0.50, 0.42) + vec2(0.0, -age * 0.12));
	vec4 g = texture(frost, p * 1.1);
	float runs = texture(flow, vec2(p.x * 1.9, p.y * 0.22 - age * 0.55)).r;  // water drawn up its back
	float runs2 = texture(flow, vec2(p.x * 4.5 + 0.4, p.y * 0.35 - age * 0.9)).r;
	float under = smoothstep(0.62, 0.78, v);  // no long drips where it hangs over
	runs = mix(runs, f.g * 0.5 + g.b * 0.5, under * 0.85);
	runs2 = mix(runs2, g.g * 0.5 + f.b * 0.5, under * 0.85);
	n = normalize(n + (vec3(runs, g.a, runs2) - 0.5) * 0.30);
	vec3 light = calm(light_at(at));
	if (ring < 0.5) {  // (ice stays blue beside a warm lamp)
		light = mix(light, vec3(0.86, 1.0, 1.12) * min(dot(light, vec3(0.3333)), 0.85), 0.8);
	}
	float lip = exp(-pow((v - 0.64) / 0.11, 2.0));
	float hollow = smoothstep(0.74, 0.80, v);
	float face_up = clamp((v - 0.76) / 0.24, 0.0, 1.0);  // 0 under the lip, 1 at its foot
	float up = 0.5 + 0.5 * dot(n, normalize(vec3(-0.35, 0.85, 0.30)));
	float stripes = mix(0.35, smoothstep(0.35, 0.75, runs * 0.65 + runs2 * 0.35), 0.45 * (1.0 - 0.7 * hollow));
	vec3 col = mix(low * 0.55, mid * 0.85, clamp(up * 0.80 + stripes * 0.42 + lip * 0.35 - hollow * 0.10 - 0.46, 0.0, 1.0)) * (0.30 + 0.75 * light);
	col += mix(mid, hot, 0.35) * smoothstep(0.66, 0.90, runs * 0.55 + runs2 * 0.5) * (0.06 + 0.16 * light);
	col += mid * lip * 0.55;  // the light comes through where it is thin
	if (ring < 0.5) {  // the hollow face: deep blue at its foot, clear and bright under the lip, with lines that sweep up into the crest
		float bend = (texture(flow, vec2(UV.x * 1.3, face_up * 0.4 + age * 0.5)).r - 0.5) * 0.30 + face_up * face_up * 0.35;
		float lines = texture(flow, vec2(UV.x * wide * 1.9 + bend, face_up * 0.42 + age * 1.1)).b * 0.6 + texture(flow, vec2(UV.x * wide * 4.1 - bend, face_up * 0.8 + age * 1.5)).b * 0.4;
		float deep = 1.0 - smoothstep(0.36, 0.76, face_up);  // it is dark in under the roof, and the light stands in the water below
		vec3 water = mix(mix(mid * 1.05, low * 0.95, smoothstep(0.55, 1.0, face_up)), low * 0.42, deep) * (0.35 + 0.75 * light);
		water += mix(mid, hot, 0.45) * pow(smoothstep(0.46, 0.95, lines), 1.6) * (0.46 - 0.16 * face_up) * (1.0 - 0.72 * deep) * (0.4 + 0.6 * light);
		water += mix(mid, hot, 0.75) * exp(-face_up * 26.0) * 0.45;  // the thin edge of the lip lets the light through
		col = mix(col, water, hollow);
	}
	col += mix(mid, hot, 0.6) * f.r * 0.55 * (0.35 + light);  // cracks
	col += mid * pow(1.0 - up, 3.0) * 0.10;
	float fres = pow(1.0 - clamp(dot(n, e), 0.0, 1.0), 3.0);
	col += mix(mid, hot, 0.6) * fres * 0.30;
	float shine = pow(clamp(dot(reflect(-e, n), normalize(vec3(-0.35, 0.85, 0.30))), 0.0, 1.0), 22.0);
	col += mix(hot, mid, 0.5 * hollow * step(ring, 0.5)) * shine * 0.7 * (1.0 - 0.85 * hollow * step(ring, 0.5));
	float torn = runs2 * 0.6 + g.b * 0.5;
	float foam = smoothstep(0.62, 0.95, exp(-pow((v - 0.73) / 0.075, 2.0)) * 0.95 + torn * 0.42);
	foam = ring < 0.5 ? max(smoothstep(0.52, 0.80, exp(-pow((v - 0.625) / 0.055, 2.0)) * 0.85 + torn * 0.36) * 0.9, 0.55 * smoothstep(0.93, 1.0, v + (torn - 0.5) * 0.14)) : max(foam, smoothstep(0.90, 1.0, v + (torn - 0.5) * 0.22));  // white where the crest breaks
	foam = max(foam, smoothstep(0.86, 1.02, x + torn * 0.15) * 0.6);
	col = mix(col, mix(mid, hot, 0.62) * (0.34 + 0.66 * light), foam * mix(0.10, 0.95, smoothstep(0.42, 0.66, runs2 * 0.55 + g.g * 0.55 + g.b * 0.15)));
	if (ring < 0.5) {  // the shadow of the roof in the hollow
		col *= mix(vec3(1.0), vec3(0.16, 0.24, 0.42), hollow * smoothstep(0.0, 0.05, face_up) * (1.0 - smoothstep(0.44, 0.84, face_up + (torn - 0.5) * 0.22)));
	}
	float edge = smoothstep(0.02, 0.14, v + (runs - 0.5) * 0.16) * (ring > 0.5 ? 1.0 : smoothstep(0.0, 0.08, 1.0 - x + (torn - 0.6) * 0.30));
	if (edge < 0.4 || broken * 1.15 > runs * 0.6 + torn * 0.45 + 0.05) {
		discard;
	}
	ALBEDO = col;
}
