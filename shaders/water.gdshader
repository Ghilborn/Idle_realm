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
uniform vec3 mid_col = vec3(0.05, 0.50, 0.62);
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
uniform vec2 drift = vec2(0.05, 0.03);  // slow surface drift, cells a second (a river would use its flow)
uniform vec2 wave_dir = vec2(0.8, 0.6);  // waves travel this way
uniform float wave_stretch = 2.2;  // crests are this much longer across than along
uniform float crest_strength = 0.8;
uniform float alpha_mid = 0.4;
uniform float foam_crisp = 1.0;
uniform vec3 wave_angles = vec3(0.45, 1.25, -0.7);  // radians: three wave directions, none on the grid axes
uniform vec3 wave_scales = vec3(1.0, 1.7, 2.6);
uniform float warp_amount = 0.6;  // cells: how far the plane is warped before the waves
uniform float foam_alpha = 0.5;
uniform float foam_break = 0.5;  // 0..1: more of the surf line is broken away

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

vec2 rot2(vec2 p, float a) {
	float c = cos(a);
	float s = sin(a);
	return vec2(c * p.x + s * p.y, -s * p.x + c * p.y);
}

void fragment() {
	// The field, sampled with a cubic B-spline (four bilinear taps) so no texel or cell edges show.
	vec2 tsz = vec2(textureSize(TEXTURE, 0));
	vec2 tp = UV * tsz - 0.5;
	vec2 tf = fract(tp);
	vec2 ti = floor(tp);
	vec2 w1 = (3.0 * tf * tf * tf - 6.0 * tf * tf + 4.0) / 6.0;
	vec2 w3 = tf * tf * tf / 6.0;
	vec2 w0 = (1.0 - tf) * (1.0 - tf) * (1.0 - tf) / 6.0;
	vec2 w2 = 1.0 - w0 - w1 - w3;
	vec2 g0 = w0 + w1;
	vec2 g1 = w2 + w3;
	vec2 h0 = (ti - 1.0 + w1 / g0 + 0.5) / tsz;
	vec2 h1 = (ti + 1.0 + w3 / g1 + 0.5) / tsz;
	vec4 f = (texture(TEXTURE, vec2(h0.x, h0.y)) * g0.x + texture(TEXTURE, vec2(h1.x, h0.y)) * g1.x) * g0.y
		+ (texture(TEXTURE, vec2(h0.x, h1.y)) * g0.x + texture(TEXTURE, vec2(h1.x, h1.y)) * g1.x) * g1.y;
	float wet = f.a;  // (blurred wetness: for depth only; the coast itself is read from the raw cells below)
	float inv_w = 1.0 / max(wet, 0.02);
	float depth = clamp(f.g * inv_w, 0.0, 1.0);
	float swamp = clamp(f.b * inv_w, 0.0, 1.0);
	float t = TIME;

	// Slow large-scale warp of the plane, so no pattern keeps the grid's axes.
	vec2 warp = vec2(noised(rot2(pp, 0.9) * 0.55 + vec2(t * 0.03, 3.1)).x, noised(rot2(pp, -0.5) * 0.55 + vec2(11.7, -t * 0.025)).x) - 0.5;
	vec2 wq = pp + warp * warp_amount;

	// Shore line: slow wobble, lapping in and out.
	float wob = noised(rot2(wq, 0.6) * 2.3 + vec2(t * 0.04, -t * 0.03)).x;
	// The coast: exactly GroundBlend._make_shore's. How much land is about a pixel is a quadratic B-spline blend of the
	// nine cells round it (the raw wet/dry of the cells is in R, a texel a cell), plus its wobble (repeats every 2 cells);
	// the coast is where that is a half. The water ends there, so it fills right up to the drawn shore and no further.
	vec2 cp = UV * tsz;  // (cell k covers texels k..k+1)
	ivec2 kc = ivec2(floor(cp));
	vec2 cl = fract(cp);  // 0..1 across the cell, 0.5 at its centre
	vec3 bu = vec3(0.5 * (1.0 - cl.x) * (1.0 - cl.x), 0.5 + cl.x - cl.x * cl.x, 0.5 * cl.x * cl.x);
	vec3 bv = vec3(0.5 * (1.0 - cl.y) * (1.0 - cl.y), 0.5 + cl.y - cl.y * cl.y, 0.5 * cl.y * cl.y);
	float fl = 0.0;
	for (int j = 0; j < 3; j++) {
		for (int i = 0; i < 3; i++) {
			float land_n = 1.0 - texelFetch(TEXTURE, kc + ivec2(i - 1, j - 1), 0).r;
			fl += land_n * bu[i] * bv[j];
		}
	}
	float sa = (cl.x + float((kc.x + 1) & 1)) * 3.14159265;  // (chunks start on even cells, the field one cell before)
	float sb = (cl.y + float((kc.y + 1) & 1)) * 3.14159265;
	float swob = 0.5 * sin(sa + 2.0 * sb + 0.8) + 0.4 * sin(3.0 * sa - sb + 2.2) + 0.25 * sin(5.0 * sa + 4.0 * sb + 0.3) + 0.12 * sin(13.0 * sa - 11.0 * sb);
	fl += swob * shore_wobble * 4.0 * fl * (1.0 - fl);
	float edge = 0.5 - fl;  // > 0 is water
	float body = 1.0 - smoothstep(0.48, 0.52, fl);

	// Depth: the field's own, but always shallow right at the line.
	float shore_ramp = smoothstep(0.0, 0.30, edge);
	float d = depth * mix(0.15, 1.0, shore_ramp);

	// Clear cyan shallows -> turquoise -> deep saturated blue; alpha follows in three stops.
	vec3 water_c = mix(shallow_col, mid_col, smoothstep(0.0, 0.4, d));
	water_c = mix(water_c, deep_col, smoothstep(0.35, 1.0, d));
	vec3 murk_c = mix(swamp_shallow_col, swamp_deep_col, smoothstep(0.0, 0.7, d));
	vec3 col = mix(water_c, murk_c, swamp);
	float a_water = mix(mix(alpha_shallow, alpha_mid, smoothstep(0.0, 0.4, d)), alpha_deep, smoothstep(0.4, 1.0, d));
	float alpha = mix(a_water, mix(swamp_alpha_shallow, swamp_alpha_deep, d), swamp);

	// Waves: three ridged layers at different angles and scales (none on the grid's axes), the plane warped first,
	// each drifting its own way; normals from the same layers.
	float rs = ripple_speed;
	vec2 sl = vec2(0.0);
	float crest = 0.0;
	float n3x = 0.0;
	for (int k = 0; k < 3; k++) {
		float ang = wave_angles[k];
		float sc = wave_scales[k];
		vec2 q = rot2(wq + drift * t, ang) * ripple_scale * sc;
		q.y /= wave_stretch;
		q.x -= t * rs * (0.7 + 0.5 * float(k));
		vec3 n = noised(q + float(k) * 17.3);
		float sgn = sign(2.0 * n.x - 1.0);
		float wgt = k == 0 ? 0.5 : (k == 1 ? 0.3 : 0.2);
		crest += (1.0 - abs(2.0 * n.x - 1.0)) * wgt;
		vec2 gq = n.yz * sgn * -2.0 * sc * wgt;
		gq.y /= wave_stretch;
		sl += vec2(cos(ang) * gq.x - sin(ang) * gq.y, sin(ang) * gq.x + cos(ang) * gq.y);
		if (k == 2) {
			n3x = n.x;
		}
	}
	vec2 slope = sl * ripple_strength * 0.045;
	vec3 nrm = normalize(vec3(-slope, 1.0));
	vec3 light = normalize(vec3(-0.55, -0.45, 0.7));  // upper left, like the art
	float shade = dot(nrm, light) - dot(vec3(0.0, 0.0, 1.0), light);
	col *= 1.0 + shade * crest_strength * 2.5;  // lit faces lighter, troughs darker
	col += shallow_col * crest * crest_strength * 0.10 * (1.0 - swamp);
	float spec = pow(max(dot(nrm, normalize(light + vec3(0.0, 0.0, 1.0))), 0.0), 90.0);

	// Sky wash following the slope.
	float sky = sky_strength * (0.3 + 0.7 * smoothstep(0.1, 0.9, d)) * (0.55 + (-slope.x - slope.y) * 6.0);
	col += sky_col * clamp(sky, 0.0, 0.5) * (1.0 - swamp * 0.6);

	// Caustics on the bed, in the clear shallows (rotated and warped, scale chosen so its repeat is several cells).
	float shallow_w = (1.0 - smoothstep(0.0, 0.55, d)) * smoothstep(0.02, 0.15, edge);
	float cs = caustic(rot2(wq, 0.52) * caustic_scale + drift * t * 0.5, t * caustic_speed + 3.0);
	float caus = cs * caustic_strength * shallow_w * (1.0 - swamp * 0.7);
	col += vec3(1.0, 0.97, 0.80) * caus;
	alpha = clamp(alpha + caus * 0.35, 0.0, 1.0);

	// Glints: specular on the wave faces, picked out by fast noise so they twinkle.
	float s1 = noised(rot2(wq, 0.37) * 9.0 + vec2(t * 0.55, t * 0.35)).x;
	float s2 = noised(rot2(wq, 1.93) * 13.0 + vec2(-t * 0.45, t * 0.65) + 5.1).x;
	float glint = smoothstep(sparkle_density, sparkle_density + 0.15, s1 * s2 * 1.7) * smoothstep(0.05, 0.5, spec + 0.3 * crest);
	glint += spec * 0.6;
	glint *= sparkle_strength * (1.0 - swamp * 0.7) * smoothstep(0.1, 0.4, edge);
	col += vec3(1.0, 0.98, 0.92) * glint;
	alpha = max(alpha, clamp(glint, 0.0, 0.95));

	// Duckweed in swamps.
	float weed = smoothstep(0.58, 0.72, noised(rot2(wq, 0.8) * 1.7 + 9.0).x) * swamp;
	col = mix(col, vec3(0.34, 0.50, 0.16), weed * 0.7);
	alpha = mix(alpha, 0.97, weed * 0.7);

	// Foam: a thin, blue-tinted, partly transparent surf line that breaks into dashes of varying width, a fainter
	// second line behind it, and a few flecks on the highest crests.
	float lap = 0.5 + 0.5 * sin(t * 1.1 + wob * 8.0);
	float vary = noised(rot2(wq, 1.2) * 3.1 + vec2(t * 0.05, 0.0)).x;  // width varies along the shore
	float line_w = foam_width * mix(0.4, 1.4, vary) * mix(0.6, 1.0, lap);
	float fn = noised(rot2(wq, 2.2) * 9.0 + vec2(t * 0.2, t * 0.12)).x;  // breaks it into dashes
	float line = (1.0 - smoothstep(line_w * (1.0 - 0.6 * foam_crisp), line_w, edge)) * smoothstep(foam_break - 0.08, foam_break + 0.08, fn);
	float ridge = sin(edge * 40.0 - t * 1.4 + wob * 6.0) * 0.5 + 0.5;
	float second = (1.0 - smoothstep(0.0, foam_width * 2.8, edge)) * smoothstep(0.9, 1.0, ridge) * smoothstep(0.55, 0.75, fn) * 0.35;
	float fleck = smoothstep(0.84, 0.96, crest) * smoothstep(0.6, 0.8, n3x) * 0.3 * smoothstep(0.3, 0.8, d);
	float foam = clamp(line + second + fleck, 0.0, 1.0) * foam_alpha * (1.0 - swamp * 0.6);
	col = mix(col, foam_col, foam);
	alpha = max(alpha, foam);

	// The wet strip of bank just above the line, then nothing.
	float wet_bank = 0.0;  // (no wet-bank band: nothing is drawn on the land side)
	float outa = alpha * body;
	float bank_a = wet_bank * wet_sand_alpha;
	float total = outa + bank_a * (1.0 - outa);
	vec3 rgb = (col * outa + wet_sand_col * bank_a * (1.0 - outa)) / max(total, 0.001);
	COLOR = vec4(rgb, total);
}
