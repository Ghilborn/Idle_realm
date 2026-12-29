shader_type spatial;
// AAA Diablo 4 / Path of Exile 2 3D Supersonic Mach-20 Bow-Shock Hood & Impact Compression Shockwave Dome (S5-22, v8).
//   mode 0.0 = Sleek curved 3D parabolic Mach-20 plasma shock hood hugging the plunging meteorite's leading nose!
//   mode 1.0 = Ultra-transparent expanding 3D refractive compression shockwave hemisphere snapping out on impact!
render_mode unshaded, blend_premul_alpha, depth_draw_never, cull_disabled, shadows_disabled, fog_disabled;

uniform vec3 core_color : source_color = vec3(1.0, 0.97, 0.85);
uniform vec3 mid_color : source_color = vec3(1.0, 0.48, 0.08);
uniform vec3 edge_color : source_color = vec3(0.82, 0.14, 0.02);

instance uniform float power = 1.0;
instance uniform float life_u = 0.0;
instance uniform float age = 0.0;
instance uniform float phase = 0.0;
instance uniform float mode = 0.0;

varying vec2 v_uv;
varying vec3 v_wnrm;
varying vec3 v_wpos;

float hash21(vec2 p) {
	p = fract(p * vec2(127.1, 311.7));
	p += dot(p, p + 34.5);
	return fract(p.x * p.y);
}

float vnoise2(vec2 p) {
	vec2 i = floor(p);
	vec2 f = fract(p);
	f = f * f * (3.0 - 2.0 * f);
	return mix(
		mix(hash21(i), hash21(i + vec2(1.0, 0.0)), f.x),
		mix(hash21(i + vec2(0.0, 1.0)), hash21(i + vec2(1.0, 1.0)), f.x),
		f.y
	);
}

void vertex() {
	v_uv = UV;
	v_wpos = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	v_wnrm = normalize((MODEL_MATRIX * vec4(NORMAL, 0.0)).xyz);
}

void fragment() {
	vec3 wn = normalize(v_wnrm);
	vec3 vw = normalize(CAMERA_POSITION_WORLD - v_wpos);
	float ndv = abs(dot(wn, vw));
	float fres = pow(1.0 - ndv, 2.3);

	if (mode < 0.5) {
		// MODE 0: Sleek parabolic Mach-20 atmospheric reentry bow-shock plasma sheen hugging the asteroid nose!
		float t = v_uv.y;
		float ang = v_uv.x * 6.2831853;
		float streak = vnoise2(vec2(cos(ang) * 2.5 + sin(ang) * 1.8, t * 5.5 - age * 18.0 + phase * 9.0));
		float nose_hot = exp(-t * 5.4);
		float skirt_fade = 1.0 - smoothstep(0.22, 0.84, t + (streak - 0.5) * 0.22);
		float intensity = (nose_hot * 0.90 + fres * 0.82 * (0.50 + 0.50 * streak)) * skirt_fade;
		if (intensity < 0.015) {
			discard;
		}
		vec3 col = mix(edge_color * 1.5, mid_color * 2.1, smoothstep(0.15, 0.55, intensity));
		col = mix(col, core_color * 2.8, smoothstep(0.60, 1.05, intensity + nose_hot * 0.45));
		ALBEDO = col * intensity * power;
		ALPHA = 0.0;
		PREMUL_ALPHA_FACTOR = 1.0;
	} else {
		// MODE 1: Whisper-thin expanding 3D refractive compression shockwave hemisphere on Meteor touchdown!
		if (life_u <= 0.002 || life_u >= 0.998) {
			discard;
		}
		float dome_h = clamp(v_uv.y, 0.0, 1.0);
		float ripple = vnoise2(vec2(v_uv.x * 12.0, dome_h * 6.0 - age * 10.0 + phase * 7.0));
		float rim = pow(1.0 - ndv, 4.4) * (0.68 + 0.46 * ripple);
		float base_band = exp(-pow(dome_h / 0.11, 2.0)) * 0.42;
		float fade = smoothstep(0.0, 0.05, life_u) * pow(1.0 - life_u, 1.85);
		float sig = (rim * 1.05 + base_band) * fade;
		if (sig < 0.012) {
			discard;
		}
		vec3 col = mix(mid_color * 1.75, core_color * 2.45, clamp(rim * 1.2 + (1.0 - life_u) * 0.35, 0.0, 1.0));
		ALBEDO = col * sig * power;
		ALPHA = 0.0;
		PREMUL_ALPHA_FACTOR = 1.0;
	}
}
