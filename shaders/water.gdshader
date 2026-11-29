// Water of lakes, rivers and swamp pools (scripts/world/water_view.gd). One Polygon2D per chunk covers the chunk's
// diamond; its TEXTURE is the chunk's small field (R: how wet, softened, 0.5 is the shore; G: depth*wet; B: swamp*wet),
// one texel a cell, sampled bilinearly. Everything else is made here from the ground-plane coordinate `pp`
// (map cells, so ripples foreshorten like the ground): no screen-texture reads, no per-frame tile changes.
// The bed is the ground tile underneath; this layer is a translucent tint, caustics, foam and glints over it.
shader_type canvas_item;

uniform vec2 inv_u;
uniform vec2 inv_v;
uniform vec2 origin;
uniform vec3 shallow_col = vec3(0.30, 0.66, 0.66);
uniform vec3 deep_col = vec3(0.03, 0.14, 0.36);
uniform vec3 swamp_shallow_col = vec3(0.28, 0.40, 0.22);
uniform vec3 swamp_deep_col = vec3(0.07, 0.15, 0.12);
uniform vec3 foam_col = vec3(0.93, 0.97, 0.98);
uniform vec3 sky_col = vec3(0.62, 0.80, 0.98);
uniform vec3 wet_sand_col = vec3(0.36, 0.29, 0.20);
uniform float alpha_shallow = 0.3;
uniform float alpha_deep = 0.93;
uniform float swamp_alpha_shallow = 0.62;
uniform float swamp_alpha_deep = 0.96;
uniform float alpha_curve = 0.8;
uniform float shore_threshold = 0.5;
uniform float shore_wobble = 0.14;
uniform float shore_lap = 0.035;
uniform float foam_width = 0.3;
uniform float wet_sand_width = 0.13;
uniform float wet_sand_alpha = 0.5;
uniform float ripple_scale = 3.2;
uniform float ripple_strength = 0.55;
uniform float ripple_speed = 0.35;
uniform float caustic_scale = 1.1;
uniform float caustic_strength = 0.55;
uniform float caustic_speed = 0.45;
uniform float sparkle_strength = 1.0;
uniform float sparkle_density = 0.78;
uniform float sky_strength = 0.22;

varying vec2 pp;

void vertex() {
	vec2 d = VERTEX - origin;
	pp = inv_u * d.x + inv_v * d.y;
}

float hash12(vec2 p) {
	vec3 p3 = fract(vec3(p.xyx) * 0.1031);
	p3 += dot(p3, p3.yzx + 33.33);
	return fract((p3.x + p3.y) * p3.z);
}

// Value noise (x) and its derivative (yz).
vec3 noised(vec2 x) {
	vec2 i = floor(x);
	vec2 f = fract(x);
	vec2 u = f * f * f * (f * (f * 6.0 - 15.0) + 10.0);
	vec2 du = 30.0 * f * f * (f * (f - 2.0) + 1.0);
	float a = hash12(i);
	float b = hash12(i + vec2(1.0, 0.0));
	float c = hash12(i + vec2(0.0, 1.0));
	float d = hash12(i + vec2(1.0, 1.0));
	float k1 = b - a;
	float k2 = c - a;
	float k4 = a - b - c + d;
	return vec3(a + k1 * u.x + k2 * u.y + k4 * u.x * u.y, du * vec2(k1 + k4 * u.y, k2 + k4 * u.x));
}

// Caustic web (the well-known sine feedback loop), 0..1.
float caustic(vec2 uv, float t) {
	vec2 p = mod(uv * 6.28318, 6.28318) - 250.0;
	vec2 i = p;
	float c = 1.0;
	for (int n = 0; n < 3; n++) {
		float tt = t * (1.0 - 3.5 / float(n + 1));
		i = p + vec2(cos(tt - i.x) + sin(tt + i.y), sin(tt - i.y) + cos(tt + i.x));
		c += 1.0 / length(vec2(p.x / (sin(i.x + tt) / 0.005), p.y / (cos(i.y + tt) / 0.005)));
	}
	c /= 3.0;
	c = 1.17 - pow(c, 1.4);
	return clamp(pow(abs(c), 12.0) * 1.4, 0.0, 1.0);
}

void fragment() {
	vec4 f = texture(TEXTURE, UV);
	float wet = f.r;
	float inv_w = 1.0 / max(wet, 0.02);
	float depth = clamp(f.g * inv_w, 0.0, 1.0);
	float swamp = clamp(f.b * inv_w, 0.0, 1.0);
	float t = TIME;

	// The shore line: wobbled by slow noise and lapping in and out.
	float wob = noised(pp * 2.3 + vec2(t * 0.04, -t * 0.03)).x;
	float thr = shore_threshold + (wob - 0.5) * shore_wobble + shore_lap * sin(t * 0.9 + wob * 6.28);
	float edge = wet - thr;  // > 0 is water
	float aa = max(fwidth(edge), 0.004) * 1.2;
	float body = smoothstep(0.0, aa, edge);

	// Depth: the field's own, but always shallow right at the line.
	float shore_ramp = smoothstep(0.0, 0.30, edge);
	float d = depth * mix(0.2, 1.0, shore_ramp);
	float dc = pow(d, alpha_curve);

	// Colour and see-through-ness fade to deep blue with depth.
	vec3 water_c = mix(shallow_col, deep_col, smoothstep(0.0, 0.85, d));
	vec3 murk_c = mix(swamp_shallow_col, swamp_deep_col, smoothstep(0.0, 0.7, d));
	vec3 col = mix(water_c, murk_c, swamp);
	float a_s = mix(alpha_shallow, swamp_alpha_shallow, swamp);
	float a_d = mix(alpha_deep, swamp_alpha_deep, swamp);
	float alpha = mix(a_s, a_d, dc);

	// Ripples: two scrolling derivative-noise layers make a surface slope.
	vec2 q = pp * ripple_scale;
	float rs = ripple_speed;
	vec3 n1 = noised(q + vec2(t * rs, t * rs * 0.6));
	vec3 n2 = noised(q * 1.9 + vec2(-t * rs * 0.8, t * rs * 0.5) + 17.3);
	vec3 n3 = noised(q * 4.3 + vec2(t * rs * 1.3, -t * rs * 1.1) + 41.7);
	vec2 slope = (n1.yz + n2.yz * 0.5 + n3.yz * 0.25) * ripple_strength * 0.1;
	vec3 nrm = normalize(vec3(-slope, 1.0));
	vec3 light = normalize(vec3(-0.55, -0.45, 0.7));  // upper left, like the art
	float spec = pow(max(dot(nrm, normalize(light + vec3(0.0, 0.0, 1.0))), 0.0), 70.0);
	col *= 1.0 + (slope.x + slope.y) * 2.2;  // light and dark faces of the ripples

	// Sky reflection: a cool wash that moves with the slope, more in deeper water.
	float sky = sky_strength * (0.35 + 0.65 * smoothstep(0.1, 0.9, d)) * (0.55 + (-slope.x - slope.y) * 6.0);
	col += sky_col * clamp(sky, 0.0, 0.5) * (1.0 - swamp * 0.6);

	// Caustics on the bed, strongest in the shallows.
	float shallow_w = (1.0 - smoothstep(0.0, 0.55, d)) * smoothstep(0.02, 0.15, edge);
	float cs = caustic(pp * caustic_scale, t * caustic_speed + 3.0);
	float caus = cs * caustic_strength * shallow_w * (1.0 - swamp * 0.7);
	col += vec3(1.0, 0.97, 0.80) * caus;
	alpha = clamp(alpha + caus * 0.35, 0.0, 1.0);

	// Sky sparkle: glints where the slope catches the light, picked out by fast noise.
	float s1 = noised(pp * 9.0 + vec2(t * 0.55, t * 0.35)).x;
	float s2 = noised(pp * 13.0 + vec2(-t * 0.45, t * 0.65) + 5.1).x;
	float glint = smoothstep(sparkle_density, sparkle_density + 0.2, s1 * s2 * 1.7) * smoothstep(0.08, 0.6, spec + 0.25 * s1);
	glint *= sparkle_strength * (1.0 - swamp * 0.7) * smoothstep(0.1, 0.4, edge);
	col += vec3(1.0, 0.98, 0.92) * glint;
	alpha = max(alpha, glint);
	col += vec3(1.0, 0.98, 0.92) * spec * 0.18;

	// Duckweed patches in swamp water.
	float weed = smoothstep(0.58, 0.72, noised(pp * 1.7 + 9.0).x) * swamp;
	col = mix(col, vec3(0.34, 0.50, 0.16), weed * 0.7);
	alpha = mix(alpha, 0.97, weed * 0.7);

	// Foam: a ragged lapping band on the line, and a few ridges running in from it.
	float fb = 1.0 - smoothstep(0.0, foam_width, edge);
	float fn = noised(pp * 11.0 + vec2(t * 0.25, t * 0.15)).x;
	float foam = fb * smoothstep(0.55, 0.8, fn * 0.8 + fb * 0.4);
	float ridge = sin(edge * 48.0 - t * 1.8 + wob * 6.0) * 0.5 + 0.5;
	foam += (1.0 - smoothstep(0.0, foam_width * 2.2, edge)) * smoothstep(0.85, 1.0, ridge) * smoothstep(0.4, 0.7, fn) * 0.6;
	foam = clamp(foam, 0.0, 1.0) * (1.0 - swamp * 0.6);
	col = mix(col, foam_col, foam);
	alpha = max(alpha, foam * 0.9);

	// The wet strip of bank just above the line (darkened, glossy), then nothing.
	float wet_bank = smoothstep(-wet_sand_width, -0.01, edge) * (1.0 - body);
	float outa = alpha * body;
	float bank_a = wet_bank * wet_sand_alpha;
	float total = outa + bank_a * (1.0 - outa);
	vec3 rgb = (col * outa + wet_sand_col * bank_a * (1.0 - outa)) / max(total, 0.001);
	COLOR = vec4(rgb, total);
}
