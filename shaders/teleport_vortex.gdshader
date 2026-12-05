shader_type canvas_item;
// The teleport screen's vortex turns: the pixels inside its oval are looked up from a rotated spot, as if the
// oval were a disc seen at a slant. The rest of the picture stays still.

uniform float turn = 0.0;
// Middle and half size of the oval, as shares of the picture (portal_forest.py: 540, 896 and 193 x 329 of 1080 x 1920).
uniform vec2 centre = vec2(0.5, 0.4667);
uniform vec2 radius = vec2(0.1787, 0.1714);

varying vec4 tint;

void vertex() {
	tint = COLOR;  // (the fade's alpha)
}

void fragment() {
	vec2 d = (UV - centre) / radius;
	float r = length(d);
	vec4 shown = texture(TEXTURE, UV);
	if (r < 0.96) {
		float c = cos(turn);
		float s = sin(turn);
		vec2 spun = vec2(d.x * c - d.y * s, d.x * s + d.y * c);
		shown = mix(texture(TEXTURE, centre + spun * radius), shown, smoothstep(0.86, 0.96, r));
	}
	COLOR = shown * tint;
}
