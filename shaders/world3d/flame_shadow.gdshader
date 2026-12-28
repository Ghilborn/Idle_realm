shader_type spatial;
// Somebody's own shadow on the ground, thrown by the strongest flame near them (FlameShadow): the moving body once more, each of its corners
// laid on the ground where the light past it would land. The stencil keeps limbs that lie over each other from being darkened twice.
render_mode unshaded, blend_mix, depth_draw_never, cull_disabled, shadows_disabled, ambient_light_disabled, skip_vertex_transform, fog_disabled;
stencil_mode read, write, compare_not_equal, 1;

#include "res://shaders/world3d/flame_shadow.gdshaderinc"

void vertex() {
	vec3 p = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	float h = max(p.y - feet.y, 0.0);
	along = h / tall;
	p.xz += (p.xz - flame.xy) * min(h / max(flame.z - h, 0.05), 6.0);
	VERTEX = laid(p, VIEW_MATRIX, INV_VIEW_MATRIX);
	spot = p.xz;
}

void fragment() {
	ALBEDO = vec3(0.0);
	ALPHA = depth_of(spot, along);
}
