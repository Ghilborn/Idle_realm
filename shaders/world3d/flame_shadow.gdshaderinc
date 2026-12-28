// What flame_shadow.gdshader and flame_shadow_card.gdshader share.
global uniform vec4 w3_grid_rect;
global uniform sampler2D w3_grid : filter_linear, repeat_disable;
global uniform vec3 w3_sky;
global uniform vec3 w3_sun;

uniform vec3 feet;  // where they stand
uniform vec3 lean = vec3(0.0, 1.0, 0.0);  // the ground's own up
uniform vec3 flame;  // x, z, and how high over the ground (never lower than FlameShadow allows)
uniform vec4 burn;  // the flame's strength (mean of its colours), its reach and the width of its bright middle in units; w: 0..1 fades in
uniform float tall = 1.65;

varying float along;  // 0 at the feet, 1 at the top of the head
varying vec2 spot;

vec3 laid(vec3 p, mat4 view, mat4 back) {
	p.y = feet.y + 0.03 - dot(p.xz - feet.xz, lean.xz) / max(lean.y, 0.3);
	p += back[2].xyz * 0.35;  // straight at the camera, over blades and pebbles
	return (view * vec4(p, 1.0)).xyz;
}

// How much of the light that lies there comes from this flame: only that much is taken away.
float depth_of(vec2 at, float up) {
	float d = distance(at, flame.xy);
	float k = min(d / burn.y, 1.0);
	float mine = burn.x * (1.0 - k * k) * (1.0 - k * k) * exp(-d / (burn.z * 1.10));  // (as light_grid.gdshader)
	vec2 g = (at - w3_grid_rect.xy) * w3_grid_rect.z;
	float all = dot(texture(w3_grid, g).rgb, vec3(0.3333)) + dot(w3_sky + w3_sun * 0.5, vec3(0.3333));
	return smoothstep(0.04, 0.42, mine / max(all, 0.0001)) * mix(0.80, 0.42, clamp(up, 0.0, 1.0)) * burn.w;
}
