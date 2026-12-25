shader_type spatial;
// The soft dark spot under somebody's feet (Actor3D).
render_mode unshaded, blend_mix, depth_draw_never, shadows_disabled, ambient_light_disabled;

instance uniform float dark = 0.5;

void fragment() {
	float r = length(UV - 0.5) * 2.0;
	ALBEDO = vec3(0.0);
	ALPHA = min(dark * pow(clamp(1.0 - r, 0.0, 1.0), 0.8), 0.9);
}
