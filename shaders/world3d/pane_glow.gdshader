shader_type spatial;
// The light behind a hut's window (SwampLayer). A shader of its own, so that FrontLayer can take it along when the hut goes see-through before the hero.
render_mode unshaded, shadows_disabled;
uniform vec3 tone = vec3(1.0);

void fragment() {
	ALBEDO = tone;
}
