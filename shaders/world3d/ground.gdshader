shader_type spatial;
// The ground of the whole world as one surface (Ground3D, docs/plans/world_rebuild/GUIDE.md 5.4, stages/stage_2.md S2-04).
// What lies where comes from `map`: one texel a cell, a window of 256 x 256 cells that wraps round. The light, the sun and the
// blocks are those of set_lit with stored = false, so houses and ground belong together.
render_mode ambient_light_disabled, cull_back;

global uniform vec3 w3_sky;
global uniform vec3 w3_sun;
global uniform vec3 w3_sun_dir;
global uniform float w3_live_sun;
global uniform vec4 w3_grid_rect;
global uniform float w3_voxel;
global uniform sampler2D w3_grid : filter_linear, repeat_disable;

uniform sampler2DArray lib_albedo : source_color, repeat_enable, filter_linear_mipmap_anisotropic;
uniform sampler2DArray lib_nrm : repeat_enable, filter_linear_mipmap_anisotropic;  // normal x, y, roughness, cavity
uniform sampler2D map : filter_nearest, repeat_enable;  // r: kind of ground, g: openness (how much sky the place sees)
uniform sampler2D heights : filter_nearest, repeat_enable;  // 512 x 512: the height at every half cell, 1/255 = 1/64 level
uniform sampler2D noise : filter_linear, repeat_enable;  // r, g: ragged edges, -0.5 to 0.5 round 0.5
uniform sampler2D drifts : filter_linear, repeat_enable;  // r, g: slow drifts round 0, finer steps than 8 bits have
uniform vec2 origin;  // the cell drawn at world (0, 0), modulo PERIOD
uniform float level_high = 0.8165;  // units of one height level
uniform vec4 look[32];  // per kind: layer, layer of its patches, 1 / span, 1 / span of the patches
uniform vec4 tone[32];  // per kind: tint, rank
uniform vec4 spots[32];  // per kind: tint of the patches, how much of them
uniform vec4 edge[32];  // per kind: wetness, half the width of its border, how its repeat is hidden (Ground3D.COPIES), how strongly its bumps show
uniform float rain = 0.0;  // the weather's wetness, 0 to 1
uniform float detail = 1.0;  // how strongly bumps shape the light

const float PARTS = 7.0;

varying vec3 world_pos;
varying vec3 slope;  // the normal of the mesh
varying float gloss;  // how much of the sun is mirrored

float high_at(ivec2 p) {
	return texelFetch(heights, p & ivec2(511), 0).r * 255.0 / 64.0 * level_high;
}

void vertex() {
	vec3 w = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	ivec2 p = ivec2(round((w.xz + origin) * 2.0));
	float h = high_at(p);
	VERTEX.y += h;
	slope = normalize(vec3(high_at(p - ivec2(1, 0)) - high_at(p + ivec2(1, 0)), 1.0, high_at(p - ivec2(0, 1)) - high_at(p + ivec2(0, 1))));
	world_pos = w + vec3(0.0, h, 0.0);
	NORMAL = slope;
}

// One picture: its colour, and its normal as a lean (x, z), roughness and cavity.
void take(float layer, vec2 uv, vec2 dx, vec2 dy, out vec3 alb, out vec4 nr) {
	alb = textureGrad(lib_albedo, vec3(uv, layer), dx, dy).rgb;
	nr = textureGrad(lib_nrm, vec3(uv, layer), dx, dy);
	nr.xy = (nr.xy * 2.0 - 1.0) * vec2(1.0, -1.0);
}

// The surface of one kind of ground, without a repeat to be seen. Loose ground: two copies of its picture, one turned by the 3-4-5
// triangle, lie in big ragged patches that melt into each other. Stones keep their courses: every few units another part of the picture
// begins, and the seam is one more joint. `slow`: three drifts round 0. `cut`: how far that seam is.
void ground(int k, vec2 c, vec2 dx, vec2 dy, vec3 slow, float cut, out vec3 alb, out vec4 nr) {
	vec4 l = look[k];
	vec3 a2;
	vec4 n2;
	if (edge[k].z < 0.5) {
		float s = clamp(slow.x * 6.0 + 0.5, 0.0, 1.0);
		if (s < 0.999) {
			take(l.x, c * l.z, dx * l.z, dy * l.z, alb, nr);
		}
		if (s > 0.001) {
			const mat2 TURN = mat2(vec2(0.625, -0.46875), vec2(0.46875, 0.625));  // (0.8, 0.6) / 1.28
			take(l.x, TURN * c * l.z, TURN * dx * l.z, TURN * dy * l.z, a2, n2);
			n2.xy = n2.xy * mat2(vec2(0.8, -0.6), vec2(0.6, 0.8));  // (back again: v * M turns the other way)
			float t = 1.0;
			if (s < 0.999) {
				t = smoothstep(-0.12, 0.12, s * 2.0 - 1.0 + (n2.a - nr.a) * 0.6 * (1.0 - abs(s * 2.0 - 1.0)));
			} else {
				alb = a2;
				nr = n2;
			}
			alb = mix(alb, a2, t);
			nr = mix(nr, n2, t);
		}
	} else {
		float part = edge[k].z > 2.5 ? 0.0 : floor(slow.x * PARTS);
		float side = mod(part, 2.0) < 0.5 ? 1.0 : -1.0;  // every other part stands on its head
		bool bricks = edge[k].z > 1.5;
		vec2 shift = bricks ? vec2(0.25 * part, 0.25 * part + 0.5 * floor(part * 0.5)) : part * vec2(0.37, 0.61);
		take(l.x, c * l.z * side + fract(shift), dx * l.z * side, dy * l.z * side, alb, nr);
		nr.xy *= side;
		float full = smoothstep(0.25, 0.85, nr.a);  // the joints are full of earth, not black gaps
		alb = mix(vec3(0.105, 0.082, 0.060) / max(tone[k].rgb, vec3(0.05)) * 0.75, alb, full);
		nr.a = mix(0.62, nr.a, full);
		if (!bricks) {
			float j = smoothstep(0.018, 0.045, cut);
			alb = mix(vec3(0.105, 0.082, 0.060) / max(tone[k].rgb, vec3(0.05)) * 0.75, alb, j);
			nr = mix(vec4(0.0, 0.0, 0.9, min(nr.a, 0.62)), nr, j);
		}
	}
	if (edge[k].w < 0.99) {  // calmer: nearer to the picture's mean colour, which is its smallest copy
		alb = mix(textureLod(lib_albedo, vec3(0.5, 0.5, l.x), 9.0).rgb, alb, 0.35 + 0.65 * edge[k].w);
	}
	alb *= tone[k].rgb;
	float p = (slow.y - 0.42 + spots[k].a * 0.84) * 5.0;  // patches of something else
	if (p > -0.4) {
		take(l.y, c * l.w, dx * l.w, dy * l.w, a2, n2);
		float t = smoothstep(-0.35, 0.35, p + (n2.a - nr.a) * 0.5);
		alb = mix(alb, a2 * spots[k].rgb, t);
		nr = mix(nr, n2, t);
	}
	nr.xy *= edge[k].w;
	nr.a = mix(1.0 - 0.25 * (1.0 - edge[k].w), nr.a, edge[k].w);
}

void fragment() {
	vec3 at = world_pos;
	vec3 wn = normalize(slope);
	vec2 dx = dFdx(world_pos.xz);
	vec2 dy = dFdy(world_pos.xz);
	float block = 1.0;
	vec3 tilt = vec3(0.0);
	if (w3_voxel > 0.0) {  // as set_lit does it: every point takes the colour and light of its voxel's middle
		vec3 cell = floor((world_pos - wn * w3_voxel * 0.5) / w3_voxel);
		vec3 d = (cell + 0.5) * w3_voxel - world_pos;
		d -= wn * dot(d, wn);
		at += d;
		vec3 same = mod(cell + vec3(origin.x, 0.0, origin.y) / w3_voxel + 0.5, 256.0) - 0.5;  // (the same block after the origin has moved)
		float rnd = fract(sin(dot(round(same), vec3(12.9898, 78.233, 37.719))) * 43758.5453);
		vec3 q = -d / (w3_voxel * 0.5);
		float rim = max(abs(q.x), max(abs(q.y), abs(q.z)));
		rim *= smoothstep(1.0, 3.0, w3_voxel / max(length(dx), 1e-5));  // (blocks smaller than three pixels have no edges: they would only flicker)
		block = (0.90 + 0.20 * rnd) * mix(1.0, 0.72, smoothstep(0.70, 0.98, rim));
		tilt = q * smoothstep(0.55, 1.0, rim) * 0.5;
	}
	vec2 c = at.xz + origin;
	vec2 ragged = texture(noise, c / 24.0).rg;
	vec2 drift = texture(drifts, c / 96.0).rg;
	vec3 slow = vec3(drift.r + (ragged.r - 0.5) * 0.04, texture(drifts, c / 32.0).g, drift.g);
	float cut = 1.0;
	if (w3_voxel == 0.0) {
		vec2 steep = vec2(dFdx(slow.x) / max(length(dx), 1e-5), dFdy(slow.x) / max(length(dy), 1e-5));
		cut = (0.5 - abs(fract(slow.x * PARTS) - 0.5)) / PARTS / max(length(steep), 0.01);
	}

	// The nine cells round the place, each with its share (a quadratic spline: a staircase of cells becomes one smooth line).
	vec2 p = c + (ragged - 0.5) * 1.5;
	vec2 base = floor(p);
	vec2 f = p - base - 0.5;
	vec3 wx = vec3(0.5 * (0.5 - f.x) * (0.5 - f.x), 0.75 - f.x * f.x, 0.5 * (0.5 + f.x) * (0.5 + f.x));
	vec3 wz = vec3(0.5 * (0.5 - f.y) * (0.5 - f.y), 0.75 - f.y * f.y, 0.5 * (0.5 + f.y) * (0.5 + f.y));
	int kind[9];
	float share[9];
	int n = 0;
	float open = 0.0;
	for (int j = 0; j < 3; j++) {
		for (int i = 0; i < 3; i++) {
			vec2 m = texelFetch(map, (ivec2(base) + ivec2(i - 1, j - 1)) & ivec2(255), 0).rg;
			float w = wx[i] * wz[j];
			int k = int(m.r * 255.0 + 0.5);
			open += w * m.g;
			int s = 0;
			while (s < n && kind[s] != k) {
				s++;
			}
			if (s == n) {
				kind[n] = k;
				share[n] = 0.0;
				n++;
			}
			share[s] += w;
		}
	}
	int first = kind[0];
	int second = -1;
	float most = share[0] + tone[first].a;
	float next = -9.0;
	for (int s = 1; s < n; s++) {
		float v = share[s] + tone[kind[s]].a;
		if (v > most) {
			next = most;
			second = first;
			most = v;
			first = kind[s];
		} else if (v > next) {
			next = v;
			second = kind[s];
		}
	}
	vec3 alb;
	vec4 nr;
	ground(first, c, dx, dy, slow, cut, alb, nr);
	float wet = edge[first].x;
	if (second >= 0) {
		float soft = 0.5 * (edge[first].y + edge[second].y);
		bool loose1 = edge[first].z < 0.5;
		bool loose2 = edge[second].z < 0.5;
		if (most - next < (loose1 || loose2 ? 0.8 : 0.45) + soft) {
			vec3 a2;
			vec4 n2;
			ground(second, c, dx, dy, slow, cut, a2, n2);
			float lead = most - next + (nr.a - n2.a) * 0.45;  // the higher stone or blade wins: grass creeps along the joints
			float t = smoothstep(-soft, soft, lead);
			float worn = 1.0 - smoothstep(0.0, 0.75, abs(lead));
			if (loose1 && loose2) {  // earth and sand get into the grass, thin grass into the earth: the colours pass over further than the border goes
				vec3 a1 = mix(alb, a2, worn * 0.42);
				a2 = mix(a2, alb, worn * 0.42);
				alb = a1;
			} else if (loose1 != loose2) {  // beside paving the ground is trodden bare, and earth is carried onto the outer stones
				vec3 earth = vec3(0.080, 0.062, 0.043) * (0.75 + 0.5 * (loose1 ? nr.a : n2.a));
				alb = mix(alb, earth, worn * (loose1 ? 0.75 : 0.40));
				a2 = mix(a2, earth, worn * (loose2 ? 0.75 : 0.40));
			}
			alb = mix(a2, alb, t);
			nr = mix(n2, nr, t);
			nr.a *= 1.0 - 0.35 * t * (1.0 - t) * 4.0;  // a little shade where one lies on the other
			wet = mix(edge[second].x, wet, t);
		}
	}
	wet = clamp(max(wet, rain), 0.0, 1.0);
	alb *= (1.0 + slow.z * 0.36 + slow.y * 0.22) * (1.0 - 0.3 * wet) * block;

	vec2 lean = nr.xy * detail;
	vec3 nw = normalize(wn + vec3(lean.x, 0.0, lean.y));
	if (w3_voxel > 0.0) {
		nw = normalize(wn + tilt);
		lean = vec2(0.0);
	}
	vec3 lit = w3_sky * (0.62 + 0.38 * wn.y) * open;
	lit += w3_sun * (0.16 * open + (1.0 - w3_live_sun) * max(dot(nw, -w3_sun_dir), 0.0) * mix(0.35, 1.0, open));
	lit *= mix(1.0, nr.a, detail);
	vec2 g = (at.xz + lean * 0.7 - w3_grid_rect.xy) * w3_grid_rect.z;  // (a stone's side that leans to the lamp gets more of it)
	lit += texture(w3_grid, g).rgb * w3_grid_rect.w * mix(1.0, nr.a, 0.7 * detail);
	if (w3_voxel > 0.0) {
		lit *= 1.0 + dot(tilt, vec3(-0.35, 0.8, -0.35));
	}
	vec3 shine = vec3(0.0);
	if (wet > 0.01) {  // a lamp mirrored in wet ground: seen on the camera's side of it, drawn out along the view, broken by the bumps
		vec2 m = (at.xz - vec2(0.7071) * (1.1 + ragged.r) + lean * 2.2 - w3_grid_rect.xy) * w3_grid_rect.z;
		vec3 far = texture(w3_grid, m).rgb * w3_grid_rect.w;
		shine = (far * 0.30 + w3_sky * 0.025 * open) * wet * smoothstep(0.35, 0.75, ragged.g * 0.5 + nr.a * 0.45) * (1.1 - nr.b);
	}
	ALBEDO = alb;
	ROUGHNESS = nr.b * (1.0 - 0.5 * wet);
	gloss = 0.05 + 0.22 * wet;
	NORMAL = normalize((VIEW_MATRIX * vec4(nw, 0.0)).xyz);
	EMISSION = alb * lit + shine;
}

void light() {
	DIFFUSE_LIGHT += max(dot(NORMAL, LIGHT), 0.0) * ATTENUATION * LIGHT_COLOR / PI;
	vec3 h = normalize(LIGHT + VIEW);
	float s = pow(max(dot(NORMAL, h), 0.0), mix(120.0, 4.0, ROUGHNESS));
	SPECULAR_LIGHT += s * (1.0 - ROUGHNESS) * gloss * ATTENUATION * LIGHT_COLOR / PI;
}
