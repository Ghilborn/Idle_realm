shader_type spatial;
// The same as flame_shadow.gdshader for a walker who is only an upright picture (ActorCard): its outline, turned square to the light.
render_mode unshaded, blend_mix, depth_draw_never, cull_disabled, shadows_disabled, ambient_light_disabled, skip_vertex_transform, fog_disabled;
stencil_mode read, write, compare_not_equal, 1;

#include "res://shaders/world3d/flame_shadow.gdshaderinc"

uniform sampler2D pic : source_color, filter_linear_mipmap, repeat_disable;
uniform vec4 part = vec4(0.0, 0.0, 1.0, 1.0);
uniform float fold = 1.0;  // as in card.gdshader: what is painted below the feet line throws nothing

void vertex() {
	if (UV.y > 0.4) {
		UV.y = fold;
		VERTEX.y = 0.5 - fold;
	}
	vec3 p = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	float h = max(p.y - feet.y, 0.0);
	along = h / tall;
	vec2 away = normalize(feet.xz - flame.xy + vec2(0.0001, 0.0));
	float side = dot(p.xz - feet.xz, vec2(0.7071068, -0.7071068));
	float far = distance(feet.xz, flame.xy);
	float way = far * min(h / max(flame.z - h, 0.05), 6.0);
	vec2 across = vec2(away.y, -away.x);
	across *= dot(across, vec2(0.7071068, -0.7071068)) < 0.0 ? -1.0 : 1.0;
	p.xz = feet.xz + across * side * (1.0 + way / max(far, 0.3)) + away * way;
	VERTEX = laid(p, VIEW_MATRIX, INV_VIEW_MATRIX);
	spot = p.xz;
}

void fragment() {
	vec4 c = texture(pic, part.xy + UV * part.zw);
	if (c.a < 0.5 || (c.a < 0.93 && max(c.r, max(c.g, c.b)) < 0.006)) {
		discard;
	}
	ALBEDO = vec3(0.0);
	ALPHA = depth_of(spot, along);
}
