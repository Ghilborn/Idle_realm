shader_type spatial;
// Everything that belongs to a set: stored light (6 channels in 2 textures) + live sun + the light grid.
// COLOR.rgb = tint, COLOR.a = layer in the shared texture library. UV = tiling, UV2 = place in the stored light.
// Pieces without stored light (walls, fences, props: bake_piece.py) use the same shader with stored = false.
// Layers 61, 62, 63 glow with fire A, B, C (flames, lit windows).
render_mode ambient_light_disabled, cull_back;

global uniform vec3 w3_sky;        // sky light now, colour x strength (linear)
global uniform vec3 w3_sun;        // sun or moon now, colour x strength (linear)
global uniform vec3 w3_sun_dir;    // the way the sun's rays go (world), for pieces without stored light
global uniform float w3_live_sun;  // 1 = a real sun with shadows is on, 0 = use the stored sun
global uniform vec4 w3_grid_rect;  // light grid: world x, z of its corner, 1 / its size in units, strength
global uniform float w3_voxel;      // voxel look: size of a voxel in units (0.04 to 0.08), 0 = off
global uniform sampler2D w3_grid : filter_linear, repeat_disable;

uniform sampler2DArray lib_albedo : source_color, repeat_enable, filter_linear_mipmap_anisotropic;
uniform sampler2DArray lib_nrm : repeat_enable, filter_linear_mipmap_anisotropic;  // normal x, y, roughness, cavity
uniform sampler2D light_a : filter_linear, repeat_disable;  // sqrt of fire A, B, C
uniform sampler2D light_b : filter_linear, repeat_disable;  // sqrt of sky, sun bounce, sun direct
uniform vec3 range_a = vec3(1.0);
uniform vec3 range_b = vec3(1.0);
uniform bool stored = true;
uniform bool probed = false;  // with stored = false: a loose thing in a room (Pieces3D), its light comes in INSTANCE_CUSTOM
uniform vec2 room = vec2(0.0);  // with stored = false: inside a room, how much of fire A and B is everywhere in it; it sees a third of the sky
uniform bool use_skin = false;
uniform int skin[64];  // layer -> the layer drawn instead: one building in plaster, stone or logs (all 64 must be set)
uniform float glow = 5.0;
uniform float detail = 1.0;  // how strongly surface bumps shape the stored light

instance uniform vec3 fire_a = vec3(0.0);  // hearth: colour x strength now (flicker, lit or out)
instance uniform vec3 fire_b = vec3(0.0);  // lamps and candles
instance uniform vec3 fire_c = vec3(0.0);  // anything else (forge, magic)
instance uniform float dissolve = 0.0;     // 1 = gone (roof rows, front walls)

varying vec3 world_pos;
varying flat vec4 air;  // probed: the mean light, and packed in a: which level way it comes from, how one-sided it is

void vertex() {
	world_pos = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	air = INSTANCE_CUSTOM;
}

void fragment() {
	if (dissolve > 0.001) {  // ordered dither: no see-through sorting needed
		const float BAYER[16] = {0.0, 8.0, 2.0, 10.0, 12.0, 4.0, 14.0, 6.0, 3.0, 11.0, 1.0, 9.0, 15.0, 7.0, 13.0, 5.0};
		int px = int(FRAGCOORD.x) % 4;
		int py = int(FRAGCOORD.y) % 4;
		if ((BAYER[py * 4 + px] + 0.5) / 16.0 < dissolve) {
			discard;
		}
	}
	float layer = floor(COLOR.a * 64.0);
	if (use_skin) {
		layer = float(skin[int(layer)]);
	}
	vec2 uv = UV;
	vec2 uv2 = UV2;
	vec3 at = world_pos;
	vec3 wn = normalize((INV_VIEW_MATRIX * vec4(NORMAL, 0.0)).xyz);
	vec2 dx = dFdx(UV);
	vec2 dy = dFdy(UV);
	float block = 1.0;
	vec3 tilt = vec3(0.0);
	if (w3_voxel > 0.0) {  // every point takes the colour and light of its voxel's middle; the camera has no perspective, so this is exact
		vec3 cell = floor((world_pos - wn * w3_voxel * 0.5) / w3_voxel);
		vec3 d = (cell + 0.5) * w3_voxel - world_pos;
		d -= wn * dot(d, wn);
		vec3 px = dFdx(world_pos);
		vec3 py = dFdy(world_pos);
		float xx = dot(px, px);
		float xy = dot(px, py);
		float yy = dot(py, py);
		float det = max(xx * yy - xy * xy, 1e-12);
		float dpx = dot(d, px);
		float dpy = dot(d, py);
		vec2 k = vec2(yy * dpx - xy * dpy, xx * dpy - xy * dpx) / det;
		uv += dx * k.x + dy * k.y;
		uv2 += dFdx(UV2) * k.x + dFdy(UV2) * k.y;
		at += d;
		float rnd = fract(sin(dot(cell, vec3(12.9898, 78.233, 37.719))) * 43758.5453);
		vec3 q = -d / (w3_voxel * 0.5);  // place on the voxel's face, -1..1
		float edge = max(abs(q.x), max(abs(q.y), abs(q.z)));
		block = (0.90 + 0.20 * rnd) * mix(1.0, 0.72, smoothstep(0.70, 0.98, edge));
		tilt = q * smoothstep(0.55, 1.0, edge) * 0.5;
	}
	vec3 alb = textureGrad(lib_albedo, vec3(uv, layer), dx, dy).rgb * COLOR.rgb * block;
	vec4 nr = textureGrad(lib_nrm, vec3(uv, layer), dx, dy);
	vec3 a = texture(light_a, uv2).rgb;
	vec3 b = texture(light_b, uv2).rgb;
	a *= a * range_a;
	b *= b * range_b;
	vec3 lit = a.r * fire_a + a.g * fire_b + a.b * fire_c;
	lit += b.r * w3_sky + (b.g + b.b * (1.0 - w3_live_sun)) * w3_sun;
	if (!stored && probed) {
		float turn = fract(air.a) * 33.0 / 32.0 * TAU;
		lit = air.rgb * max(0.0, 0.85 + 0.3 * wn.y + floor(air.a) / 63.0 * 1.4 * dot(wn.xz, vec2(cos(turn), sin(turn))));
	} else if (!stored) {  // open sky from above, a little light back from the ground, the sun by its angle
		lit = w3_sky * (0.62 + 0.38 * wn.y) * (room.x + room.y > 0.0 ? 0.33 : 1.0) + (fire_a * room.x + fire_b * room.y) * (0.8 + 0.2 * wn.y) + w3_sun * (0.16 + (1.0 - w3_live_sun) * max(dot(wn, -w3_sun_dir), 0.0));
	}
	lit *= mix(1.0, nr.a, detail);
	vec2 g = (at.xz + wn.xz * 0.4 - w3_grid_rect.xy) * w3_grid_rect.z;  // (walls read the grid a little in front of themselves)
	lit += texture(w3_grid, g).rgb * w3_grid_rect.w * exp(-max(at.y - 1.2, 0.0));
	if (layer > 60.5) {
		lit += (layer < 61.5 ? fire_a : (layer < 62.5 ? fire_b : fire_c)) * glow;
	}
	ALBEDO = alb;
	ROUGHNESS = nr.b;
	SPECULAR = 0.35;
	if (w3_voxel > 0.0) {
		NORMAL = normalize((VIEW_MATRIX * vec4(normalize(wn + tilt), 0.0)).xyz);
		lit *= 1.0 + dot(tilt, vec3(-0.35, 0.8, -0.35));
	} else {
		NORMAL_MAP = vec3(nr.rg, 1.0);
		NORMAL_MAP_DEPTH = detail;
	}
	EMISSION = alb * lit;
}

void light() {
	// only the live sun or moon reaches this; the stored light is in EMISSION
	DIFFUSE_LIGHT += max(dot(NORMAL, LIGHT), 0.0) * ATTENUATION * LIGHT_COLOR / PI;
	vec3 h = normalize(LIGHT + VIEW);
	float s = pow(max(dot(NORMAL, h), 0.0), mix(120.0, 4.0, ROUGHNESS));
	SPECULAR_LIGHT += s * (1.0 - ROUGHNESS) * SPECULAR_AMOUNT * ATTENUATION * LIGHT_COLOR / PI;
}
