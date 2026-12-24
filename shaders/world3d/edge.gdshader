shader_type canvas_item;
// The eye must not fall out of the picture: nothing in the middle, `most` in the corners (GUIDE.md 6.1, rule 3).
render_mode unshaded;
uniform float most = 0.35;

void fragment() {
	vec2 q = (UV - 0.5) * 2.0;
	float d = dot(q, q) * 0.5;  // 0 in the middle, 1 in a corner
	COLOR = vec4(0.004, 0.006, 0.012, most * smoothstep(0.22, 1.0, d));
}
