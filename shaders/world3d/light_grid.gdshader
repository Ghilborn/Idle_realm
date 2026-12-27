shader_type canvas_item;
// The light grid: light from live flames on a flat map of the ground, stopped by walls.
// Drawn over a small square; every pixel walks towards each light and loses light where a wall stands.
render_mode unshaded, blend_disabled;
uniform sampler2D walls : filter_linear, repeat_disable;  // r: 1 = wall, 0 = open; g: how high what is low stands here; a little larger than the grid
uniform vec4 wall_at = vec4(0.0, 0.0, 1.0, 1.0);  // the grid's corner and size on that picture
uniform sampler2D before : filter_linear, repeat_disable; // last frame's grid, for the bounce
uniform vec2 moved = vec2(0.0);  // how far the grid has moved since then, in grid sizes
uniform int count = 0;
uniform vec4 lamp[32];   // x, y on the grid (0..1), reach (0..1), size of the flame (0..1)
uniform vec4 tone[32];   // colour x strength; w: where the flame stands for its shadows, see LightGrid.burn
uniform float high[32];  // how high the flames are; as the heights in walls.g
uniform float bounce = 0.55;
uniform float texels = 128.0;  // pixels along one side of the grid
const int MOST = 64;
const int CLOSE = 24;  // of these near the flame, half a pixel apart: a small thing there throws a long shadow
const float SHAKE = 0.006;  // how far a flame wanders each way, on the grid (0.14 units)

float wall(vec2 p) {
	return texture(walls, wall_at.xy + p * wall_at.zw).r;
}

void fragment() {
	vec3 sum = vec3(0.0);
	float here = wall(UV);
	float own = texture(walls, wall_at.xy + UV * wall_at.zw).g;
	if (own > 0.04) {  // on a hedge: as high as its top, which its own leaves do not shade; all of its width, or its edges are striped
		vec2 px = wall_at.zw / texels;
		own = max(own, max(max(texture(walls, wall_at.xy + UV * wall_at.zw + vec2(px.x, 0.0)).g, texture(walls, wall_at.xy + UV * wall_at.zw - vec2(px.x, 0.0)).g),
				max(texture(walls, wall_at.xy + UV * wall_at.zw + vec2(0.0, px.y)).g, texture(walls, wall_at.xy + UV * wall_at.zw - vec2(0.0, px.y)).g)));
	}
	for (int i = 0; i < count; i++) {
		vec2 d = lamp[i].xy - UV;
		float dist = length(d);
		float reach = lamp[i].z;
		if (dist < reach) {
			float shut = 0.0;
			float low = 0.0;
			vec2 to = d + (vec2(floor(tone[i].w) / 254.0, fract(tone[i].w) / 0.99) * 2.0 - 1.0) * SHAKE * smoothstep(0.0, 0.05, dist);
			// Short steps, outwards from the flame: every place asks at the same distances from it, or the edges of the shadows are
			// ragged and hop about; and a wall two pixels thick is never stepped over.
			float stride = max(1.25 / texels, (dist - 0.5 * float(CLOSE) / texels) / float(MOST - CLOSE));
			float gone = 0.0;
			for (int s = 1; s <= MOST; s++) {
				gone += s <= CLOSE ? 0.5 / texels : stride;
				if (gone >= dist) {
					break;
				}
				float on = dist - gone;
				float f = on / dist;
				vec2 w = texture(walls, wall_at.xy + (UV + to * f) * wall_at.zw).rg;
				shut = max(shut, w.r * step(0.02, on));
				// what is low stops the light only while it reaches over the line from this place to the flame
				low = max(low, smoothstep(0.0, 0.07, w.g - mix(own, high[i], f)) * smoothstep(0.008, 0.020, gone));
			}
			float k = dist / reach;
			float fall = (1.0 - k * k) * (1.0 - k * k) * exp(-dist / (lamp[i].w * 1.10));  // (halves every so many steps: bright near the fire, and a dim light far out)
			sum += tone[i].rgb * fall * (1.0 - smoothstep(0.25, 0.75, shut)) * (1.0 - 0.95 * low);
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
