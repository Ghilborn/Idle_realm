shader_type spatial;
// Crystals that shoot up behind the Frost Wave. INSTANCE_CUSTOM: (when, dice, when it melts, how tall).
render_mode unshaded, cull_disabled, shadows_disabled, fog_disabled;
#include "res://shaders/world3d/spells/kit.gdshaderinc"
#include "res://shaders/world3d/spells/frost.gdshaderinc"
instance uniform vec3 at_middle = vec3(0.0);
uniform float hover = 0.0;  // those that ride wait so long before they go
uniform sampler2D frost : filter_linear_mipmap, repeat_enable;
uniform vec3 hot : source_color;
uniform vec3 mid : source_color;
uniform vec3 low : source_color;
instance uniform float age = 0.0;
varying vec3 at;
varying vec3 face;
varying float high;
varying vec3 own;
varying flat vec4 about;
varying flat float left;
varying vec3 corner;

void vertex() {
	about = INSTANCE_CUSTOM;
	float t = age - about.x;
	float up = t < 0.0 ? 0.0 : 1.0 - exp(-t * 20.0) * cos(t * 26.0);
	bool rides = about.x < -0.5;  // on the lip of the wave, as fast as the wave (about: -1 - when it starts, dice, when it breaks, speed)
	if (rides) {
		t = age - (-1.0 - about.x);
		up = smoothstep(0.0, 0.16, t);
	}
	left = 1.0 - smoothstep(0.0, rides ? 0.18 : 0.85, age - about.z);
	VERTEX *= vec3(mix(0.6, 1.0, up), up, mix(0.6, 1.0, up)) * mix(vec3(0.8, 1.0, 0.8), vec3(1.0), left);
	VERTEX.y -= (1.0 - left) * 1.05;  // it sinks away
	if (rides) {
		VERTEX *= left;
	}
	high = UV.y;
	corner = COLOR.rgb;
	if (hover > 0.0) {
		VERTEX.xz *= mix(0.05, 1.0, smoothstep(0.0, 0.30, UV.y));  // pointed at both ends
	}
	own = mat3(MODEL_MATRIX) * VERTEX;
	at = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	if (rides) {
		float gone = clamp(t - hover, 0.0, max(about.z + 0.1 - hover - (-1.0 - about.x), 0.0)) * about.w;
		vec3 go = ring > 0.5 ? normalize(vec3(MODEL_MATRIX[3].x, 0.0, MODEL_MATRIX[3].z) - vec3(at_middle.x, 0.0, at_middle.z)) : way;
		vec3 off = go * gone;
		at += off;
		VERTEX = inverse(mat3(MODEL_MATRIX)) * (at - MODEL_MATRIX[3].xyz);
	}
	face = normalize(mat3(MODEL_MATRIX) * NORMAL);
	if (t < 0.0) {
		VERTEX = vec3(0.0, -50.0, 0.0);
	}
}

void fragment() {
	vec3 e = normalize((INV_VIEW_MATRIX * vec4(0.0, 0.0, 1.0, 0.0)).xyz);
	vec3 n = normalize(face);
	n *= dot(n, e) < 0.0 ? -1.0 : 1.0;
	vec3 light = calm(light_at(at));
	vec4 f = texture(frost, blocks(vec2(own.x * 0.9 + own.z * 0.7 + about.y * 5.0, own.y * 0.55), 0.5));
	float side_ = 0.5 + 0.5 * dot(n, normalize(vec3(-0.55, 0.55, 0.62)));
	float fres = pow(1.0 - clamp(dot(n, e), 0.0, 1.0), 2.0);
	float lit = smoothstep(0.15, 1.0, side_);
	vec3 col = mix(low * 1.1, mid * 1.1, 0.30 + 0.70 * lit * (0.45 + 0.55 * high)) * (0.24 + 0.85 * light * (0.35 + 0.85 * lit));
	col += mix(mid, hot, 0.65) * f.r * (0.12 + 0.35 * light);
	col += hot * (fres * 0.25 * lit + smoothstep(0.70, 1.10, high) * 0.30 * lit) * (0.35 + 0.65 * light);
	float shine = pow(clamp(dot(reflect(-e, n), normalize(vec3(-0.35, 0.85, 0.30))), 0.0, 1.0), 14.0);
	col += hot * shine * 0.55 * (0.3 + light);
	col = mix(col, hot * (0.25 + 0.75 * light), (1.0 - smoothstep(0.0, 0.20, high)) * 0.40);  // rime at its foot
	col += (mid + hot * 0.6) * exp(-max(age - max(about.x, 0.0), 0.0) * 6.0) * 0.5;
	if (hover > 0.0) {  // the shards of Frost Nova: clear ice, dark facets beside light ones, bright edges, a light inside
		float rim = 1.0 - smoothstep(0.0, 0.10, min(corner.r, min(corner.g, corner.b)));
		float deep = texture(frost, vec2(own.x * 1.4 + about.y * 3.0, own.z * 1.4 + own.y)).r;
		float side2 = 0.5 + 0.5 * dot(n, normalize(vec3(0.35, 0.45, 0.82)));
		col = mix(low * 0.55, mid * 1.05, pow(clamp(max(side_, side2 * 0.85), 0.0, 1.0), 3.6)) * (0.40 + 0.70 * light);
		col += mix(mid, hot, 0.75) * smoothstep(0.80, 0.97, max(side_, side2)) * (0.30 + 0.55 * light);  // a facet that catches the light
		col += mix(mid, hot, 0.5) * (deep * 0.30 + pow(high, 3.0) * 0.35);
		col += mix(mid, hot, 0.6) * rim * (0.35 + 0.65 * light) * 0.38 + hot * shine * 1.1;
	}
	ALBEDO = col;
}
