shader_type canvas_item;
// The light grid: light from live flames on a flat map of the ground, stopped by walls.
// Drawn over a small square; every pixel walks towards each light and loses light where a wall stands.
render_mode unshaded, blend_disabled;
uniform sampler2D walls : filter_linear, repeat_disable;  // 1 = wall, 0 = open; a little larger than the grid
uniform vec4 wall_at = vec4(0.0, 0.0, 1.0, 1.0);  // the grid's corner and size on that picture
uniform sampler2D before : filter_linear, repeat_disable; // last frame's grid, for the bounce
uniform vec2 moved = vec2(0.0);  // how far the grid has moved since then, in grid sizes
uniform int count = 0;
uniform vec4 lamp[32];   // x, y on the grid (0..1), reach (0..1), size of the flame (0..1)
uniform vec4 tone[32];   // colour x strength
uniform float bounce = 0.55;
uniform float texels = 128.0;  // pixels along one side of the grid
const int MOST = 48;

float wall(vec2 p) {
	return texture(walls, wall_at.xy + p * wall_at.zw).r;
}

void fragment() {
	vec3 sum = vec3(0.0);
	float here = wall(UV);
	for (int i = 0; i < count; i++) {
		vec2 d = lamp[i].xy - UV;
		float dist = length(d);
		float reach = lamp[i].z;
		if (dist < reach) {
			int n = clamp(int(dist * texels / 1.25), 2, MOST);  // short steps: a wall two pixels thick is never stepped over
			float shut = 0.0;
			for (int s = 1; s < n; s++) {
				shut = max(shut, wall(UV + d * (float(s) / float(n))) * step(0.02, dist * float(s) / float(n)));
			}
			float k = dist / reach;
			float fall = (1.0 - k * k) * (1.0 - k * k) / (1.0 + dist * dist / (lamp[i].w * lamp[i].w));
			sum += tone[i].rgb * fall * (1.0 - smoothstep(0.25, 0.75, shut));
		}
	}
	vec3 near = vec3(0.0);
	for (int i = 0; i < 8 && bounce > 0.0; i++) {  // what the floor round about already has, passed on once more each frame
		float t = float(i) * 0.7854;
		vec2 p = UV + vec2(cos(t), sin(t)) * (i % 2 == 0 ? 0.022 : 0.055);
		near += texture(before, p + moved).rgb * (1.0 - wall(p));
	}
	COLOR = vec4(sum + near * 0.125 * bounce * (1.0 - here), 1.0);
}
