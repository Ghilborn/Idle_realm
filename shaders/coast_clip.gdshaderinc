// The visual coast as a world-space lookup, for anything that must stop at the rim: the grass carpet, later the sway.
// WaterView keeps `coast_tex` up to date (a window of COAST_N x COAST_N cells, a cell a texel, wrapping: R is the
// quantised signed distance of CoastField, G its rim width) and binds the uniforms with WaterView.bind_coast(material).
// Include this file, then call coast_grass_cover(world_pos): 0 where the sand rim and the water are, 1 on the grass beyond
// the rim contour (a soft 0.06 cell between). world_pos is the canvas position of the pixel (MODEL_MATRIX * VERTEX).
uniform sampler2D coast_tex : filter_nearest, repeat_disable;
uniform vec2 coast_origin;
uniform vec2 coast_inv_u;
uniform vec2 coast_inv_v;
uniform float coast_rim_min = 0.15;
uniform float coast_rim_max = 0.35;
const int COAST_N = 192;

vec2 coast_cell_sv(ivec2 cell) {
	ivec2 t = ivec2(((cell.x % COAST_N) + COAST_N) % COAST_N, ((cell.y % COAST_N) + COAST_N) % COAST_N);
	vec4 c = texelFetch(coast_tex, t, 0);
	float s = floor(c.r * 255.0 / 8.0 + 0.5) / 31.0 * 3.0 - 1.5;
	float w = mix(coast_rim_min, coast_rim_max, floor(c.g * 255.0 / 36.0 + 0.5) / 7.0);
	return vec2(s, w);
}

float coast_grass_cover(vec2 world_pos) {
	vec2 d = world_pos - coast_origin;
	vec2 c = coast_inv_u * d.x + coast_inv_v * d.y;  // cell coordinates, a whole number is a cell's centre
	ivec2 i0 = ivec2(floor(c));
	vec2 f = c - vec2(i0);
	vec2 a = coast_cell_sv(i0);
	vec2 b = coast_cell_sv(i0 + ivec2(1, 0));
	vec2 e = coast_cell_sv(i0 + ivec2(0, 1));
	vec2 g = coast_cell_sv(i0 + ivec2(1, 1));
	float s = mix(mix(a.x, b.x, f.x), mix(e.x, g.x, f.x), f.y);
	float rim = a.y;  // (the cell's own: as in GroundBlend, which keys a cell's picture on it)
	return smoothstep(rim, rim + 0.06, s);
}
