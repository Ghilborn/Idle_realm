// Circle of transparency (like the classic setting): anything drawn with this material
// fades where it comes within `radius` pixels of the hero, so trees and buildings never
// hide them; but only things standing in front of the hero (their base lower on screen than
// the hero's feet). Whatever is behind the hero stays solid. The hero, NPCs and the ground
// don't use it. (Y-sorted tiles are drawn one per cell, so each has its own origin too.)
shader_type canvas_item;

uniform vec2 hero_pos = vec2(0.0, 0.0);  // world-space centre of the circle
uniform float hero_base_y = 0.0;  // world-space y of the hero's feet
uniform float radius = 72.0;
uniform float min_alpha = 0.3;
uniform float enabled = 1.0;
uniform float tint_on = 0.0;
uniform float tint_green_only = 0.0;
uniform vec3 tint_mul = vec3(1.0, 1.0, 1.0);
uniform vec3 tint_add = vec3(0.0, 0.0, 0.0);

varying vec2 world_pos;
varying float base_y;

void vertex() {
	world_pos = (MODEL_MATRIX * vec4(VERTEX, 0.0, 1.0)).xy;
	base_y = (MODEL_MATRIX * vec4(0.0, 0.0, 0.0, 1.0)).y;  // where this object stands
}

void fragment() {
	vec4 c = COLOR;  // already the texture times the vertex colour
	if (tint_on > 0.5) {
		float g_mask = smoothstep(-0.02, 0.06, c.g - c.r * 0.92);
		// Attenuate green lift on already-bright foliage so ferns stay natural sunlit leaf-green, never neon lime.
		float green_soft = g_mask * (1.0 - smoothstep(0.42, 0.76, c.g));
		float mask = mix(1.0, green_soft, tint_green_only);
		vec3 tinted = clamp(c.rgb * tint_mul + tint_add, vec3(0.0), vec3(1.0));
		c.rgb = mix(c.rgb, tinted, mask);
	}
	float d = distance(world_pos, hero_pos);
	float a = mix(min_alpha, 1.0, smoothstep(radius * 0.7, radius, d));
	float in_front = step(hero_base_y + 4.0, base_y);
	c.a *= mix(1.0, a, enabled * in_front);
	COLOR = c;
}
