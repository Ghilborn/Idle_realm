// What the spells share (scripts/world3d/spells/, S5-22): the light round them, the fire's colours, blocks.
global uniform vec3 w3_sky;
global uniform vec3 w3_sun;
global uniform vec4 w3_grid_rect;
global uniform sampler2D w3_grid : filter_linear, repeat_disable;
global uniform float w3_voxel;

// The light smoke, ice and gas stand in: sky, sun and lamps (the spell's own lamp too).
vec3 light_at(vec3 at) {
	vec3 lamp = textureLod(w3_grid, (at.xz - w3_grid_rect.xy) * w3_grid_rect.z, 0.0).rgb * w3_grid_rect.w;
	vec3 all = w3_sky * 1.2 + w3_sun * 0.55 + lamp * 0.75;
	return all / (1.0 + 0.35 * max(all.r, max(all.g, all.b)));  // (its own lamp is near: no flat white)
}

// The same for things with a colour of their own: never so bright that they turn white.
vec3 calm(vec3 light) {
	return light / (1.0 + 0.55 * max(light.r, max(light.g, light.b)));
}

// Heat 0 to 1 -> colour: glowing edge, body, white heart.
vec3 ramp(float h, vec3 low, vec3 mid, vec3 hot) {
	return mix(mix(low, mid, smoothstep(0.10, 0.46, h)), hot, smoothstep(0.52, 0.95, h)) * (0.35 + 1.75 * h);
}

// In the blocky look everything is drawn in squares of a block's size (in units).
vec2 blocks(vec2 p, float per_unit) {
	float s = max(w3_voxel, 0.0) * per_unit;
	return s > 0.0 ? (floor(p / s) + 0.5) * s : p;
}

float dice(float n) {
	return fract(sin(n * 91.345 + 3.17) * 47453.5453);
}
