shader_type spatial;
// The shine in the air round a street lamp (PieceLayer), and its glass that glows. power: 0 by day, 1 when the lamps burn.
render_mode unshaded, blend_add, depth_draw_never, shadows_disabled, fog_disabled;

uniform vec3 tone : source_color = vec3(1.0, 0.62, 0.26);
uniform float power = 0.0;
uniform float glass = 1.0;
uniform float tended = 0.0;  // 1: a street lamp, lit and put out by the lamplighter (LampKeeper.tended has the same)
uniform float sparse = 0.0;  // 1: one that he puts out after midnight
uniform float hour = 12.0;
uniform vec2 zero = vec2(0.0);  // the cell that lies at the middle of the picture
varying flat float burns;
varying flat float beat;

float dice(float i) {
	return fract(sin(i * 12.9898) * 43758.5453) * 2.0 - 1.0;
}

float noise(float x) {
	float f = fract(x);
	return mix(dice(floor(x)), dice(floor(x) + 1.0), f * f * (3.0 - 2.0 * f));
}

void vertex() {  // like FireLight.at: every flame by itself
	float o = dot(floor(MODEL_MATRIX[3].xz), vec2(7.7, 3.1));
	beat = mod(TIME, 1000.0) + o;
	burns = 1.0 + 0.05 * clamp(noise(TIME * 2.3 + o) * 0.75 + noise(TIME * 5.1 + o * 1.7) * 0.55 + noise(TIME * 9.0 + o * 2.3) * 0.30, -1.0, 1.0);
	if (tended > 0.0) {
		vec2 at = MODEL_MATRIX[3].xz + zero;
		float walk = abs(mod((at.x + at.y) / 64.0, 2.0) - 1.0);
		float dusk = 0.30 + 0.025 * walk;
		burns *= smoothstep(dusk, dusk + 0.008, power);
		if (sparse > 0.0 && hour < 12.0) {
			burns *= 1.0 - smoothstep(0.0, 0.03, hour - walk / 6.0);
		}
		if (burns < 0.01) {
			VERTEX = vec3(0.0);
		}
	}
}

void fragment() {
	float r = length(UV * 2.0 - 1.0);
	float fall = max(1.0 - r, 0.0);
	float core = 1.0 - smoothstep(0.0, 0.15, r);
	vec3 light = tone * (0.20 * fall * fall * fall + 0.55 * core * glass);
	if (glass > 0.0 && r < 0.26) {  // the flame in the lantern, seen through its glass: one drop that leans and trembles (as fx_candle)
		float v = (0.070 - (UV.y * 2.0 - 1.0)) / (0.220 + 0.029 * noise(beat * 3.1));
		float x = UV.x * 2.0 - 1.0 - (noise(beat * 0.9) * 0.024 + noise(beat * 4.7 - v * 0.5) * 0.013) * v * v;
		if (v > 0.0 && v < 1.0) {
			float wide = 0.088 * pow(v + 0.03, 0.62) * pow(1.0 - v, 0.92);
			float h = sqrt(max(1.0 - x * x / (wide * wide), 0.0));
			light += mix(vec3(1.5, 0.50, 0.07), vec3(2.0, 1.5, 0.75), smoothstep(0.45, 1.05, h + 0.10 - 0.70 * smoothstep(0.35, 1.0, v))) * smoothstep(0.0, 0.5, h) * (1.0 - 0.8 * v * v);
		}
	}
	ALBEDO = light * power * burns;
}
