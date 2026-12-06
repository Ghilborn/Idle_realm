// Water of lakes, rivers and swamp pools (scripts/world/water_view.gd). One Polygon2D per chunk covers the chunk's
// diamond; its TEXTURE is the chunk's small field (R: how wet, softened, 0.5 is the shore; G: depth*wet; B: swamp*wet),
// one texel a cell, sampled bilinearly. Everything else is made here from the ground-plane coordinate `pp`
// (map cells, so ripples foreshorten like the ground): no screen-texture reads, no per-frame tile changes.
// The bed is SUNK: the view ray is followed below the surface to a bank that drops at about 45 degrees to a flat
// floor, and the bed is drawn here (sand, lit by its slope), with the water over it, opaque from `opaque_at` cells
// in. How far a place is from the shore comes from `bed_tex` (a wrapping texel-a-cell window, WaterView).
// Desert oases keep their own sunken mesh underneath (translucent, as before).
shader_type canvas_item;

uniform vec2 inv_u;
uniform vec2 inv_v;
uniform vec2 origin;
uniform vec3 shallow_col = vec3(0.30, 0.66, 0.66);
uniform vec3 mid_col = vec3(0.05, 0.50, 0.62);
uniform vec3 deep_col = vec3(0.03, 0.14, 0.36);
uniform vec3 swamp_shallow_col = vec3(0.28, 0.40, 0.22);
uniform vec3 swamp_deep_col = vec3(0.07, 0.15, 0.12);
uniform vec3 oasis_shallow_col = vec3(0.16, 0.80, 0.76);
uniform vec3 oasis_mid_col = vec3(0.06, 0.65, 0.67);
uniform vec3 oasis_deep_col = vec3(0.03, 0.36, 0.48);
uniform vec3 ocean_shallow_col = vec3(0.10, 0.72, 0.74);
uniform vec3 ocean_mid_col = vec3(0.04, 0.40, 0.64);
uniform vec3 ocean_deep_col = vec3(0.02, 0.11, 0.30);
uniform vec3 foam_col = vec3(0.93, 0.97, 0.98);
uniform vec3 sky_col = vec3(0.62, 0.80, 0.98);
uniform vec3 wet_sand_col = vec3(0.36, 0.29, 0.20);
uniform float alpha_shallow = 0.3;
uniform float alpha_deep = 0.93;
uniform float swamp_alpha_shallow = 0.62;
uniform float swamp_alpha_deep = 0.96;
uniform float oasis_alpha_shallow = 0.18;
uniform float oasis_alpha_mid = 0.44;
uniform float oasis_alpha_deep = 0.74;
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
uniform float swamp_calm = 1.0;  // 0..1: how much of the wave slope a swamp keeps (1 = as a lake, low = still, murky)
uniform float swamp_weed = 0.7;  // baked duckweed blotches in swamp water (0 = none: lily pads and duckweed are floating sprites, see water_view.gd)
uniform float foam_break = 0.5;  // 0..1: more of the surf line is broken away

uniform sampler2D bed_tex : filter_linear, repeat_enable;
uniform sampler2D bed_sand : filter_linear, repeat_enable;
uniform float bed_window = 192.0;  // cells a side of bed_tex
uniform float bed_depth = 1.5;  // cells down to the floor
uniform float swamp_bed_depth = 0.7;
uniform float bed_slope = 1.0;  // drop per cell outwards: 1 = 45 degrees
uniform float opaque_at = 3.0;  // cells in from the shore where nothing shows through
uniform float bed_clear = 0.2;  // how much water covers the bed right at the line
uniform vec3 swamp_bed_col = vec3(0.17, 0.18, 0.11);

varying vec2 pp;

// Cells in from the shore (below 0 is land).
float inland(vec2 p) {
	return texture(bed_tex, (p + 0.5) / bed_window).r * 4.0 - 0.5;
}

// Depth of the bed below the surface, in cells: the slope, eased into the floor.
float bed_at(vec2 p, float deepest) {
	float x = max(inland(p), 0.0) * bed_slope;
	float k = 0.12;  // a fairly sharp foot, so the bank reads as a face
	float h = clamp(0.5 + 0.5 * (deepest - x) / k, 0.0, 1.0);
	return mix(deepest, x, h) - k * h * (1.0 - h);
}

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
	// The baked field: R the CoastField (0.5 is the coast, land above), A the wetness (softened), G and B
	// depth and swamp times it. Four texels a cell, bilinear: the line is smooth and has no cell grid in it.
	vec4 f = texture(TEXTURE, UV);
	float wet = f.a;
	float inv_w = 1.0 / max(wet, 0.02);
	float depth = clamp(f.g * inv_w, 0.0, 1.0);
	// B encodes biome tint centered at 0.5: meadow = 0.5, swamp = 1.0, desert oasis = 0.0.
	float b_norm = clamp(f.b * inv_w, 0.0, 1.0);
	float swamp = smoothstep(0.52, 0.98, b_norm);
	float oasis = smoothstep(0.48, 0.02, b_norm);
	float t = TIME;

	// Slow large-scale warp of the plane, so no pattern keeps the grid's axes.
	vec2 warp = vec2(noised(rot2(pp, 0.9) * 0.55 + vec2(t * 0.03, 3.1)).x, noised(rot2(pp, -0.5) * 0.55 + vec2(11.7, -t * 0.025)).x) - 0.5;
	vec2 wq = pp + warp * warp_amount;

	// Shore line: slow wobble, lapping in and out.
	float wob = noised(rot2(wq, 0.6) * 2.3 + vec2(t * 0.04, -t * 0.03)).x;
	// The coast is the baked CoastField, the one GroundBlend's pictures are drawn from: R is (s + 1.5) / 3 in cells,
	// land above a half. `edge` is cells inside the water times a half (the units the foam and depth ramps are tuned in).
	float sc = (f.r - 0.5) * 3.0;
	float edge = -sc * 0.5;  // > 0 is water
	float body = 1.0 - smoothstep(-0.02, 0.02, sc);

	// Depth: the field's own, but always shallow right at the line.
	float shore_ramp = smoothstep(0.0, 0.30, edge);
	float d = depth * mix(0.15, 1.0, shore_ramp);

	// Clear cyan shallows -> turquoise -> deep saturated blue; desert oases shift to crystal emerald-turquoise.
	vec3 water_c = mix(shallow_col, mid_col, smoothstep(0.0, 0.4, d));
	water_c = mix(water_c, deep_col, smoothstep(0.35, 1.0, d));
	vec3 oasis_c = mix(oasis_shallow_col, oasis_mid_col, smoothstep(0.0, 0.45, d));
	oasis_c = mix(oasis_c, oasis_deep_col, smoothstep(0.4, 1.0, d));
	vec3 murk_c = mix(swamp_shallow_col, swamp_deep_col, smoothstep(0.0, 0.7, d));
	vec3 col = mix(mix(water_c, oasis_c, oasis), murk_c, swamp);
	float a_water = mix(mix(alpha_shallow, alpha_mid, smoothstep(0.0, 0.4, d)), alpha_deep, smoothstep(0.4, 1.0, d));
	float a_oasis = mix(mix(oasis_alpha_shallow, oasis_alpha_mid, smoothstep(0.0, 0.45, d)), oasis_alpha_deep, smoothstep(0.45, 1.0, d));
	float alpha = mix(mix(a_water, a_oasis, oasis), mix(swamp_alpha_shallow, swamp_alpha_deep, d), swamp);

	// Finite-continent deep ocean grading (bed_tex.g = ocean_shelf_depth 0..1; 0 on freshwater).
	float ocean_t = texture(bed_tex, (pp + 0.5) / bed_window).g;
	float ocean_w = smoothstep(0.005, 0.06, ocean_t);
	if (ocean_w > 0.001) {
		vec3 ocean_c = mix(ocean_shallow_col, ocean_mid_col, smoothstep(0.0, 0.35, ocean_t));
		ocean_c = mix(ocean_c, ocean_deep_col, smoothstep(0.30, 1.0, ocean_t));
		col = mix(col, ocean_c, ocean_w);
		alpha = mix(alpha, mix(alpha_shallow, 0.96, smoothstep(0.0, 0.35, ocean_t)), ocean_w);
	}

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
	if (ocean_w > 0.001) {
		vec2 sq = rot2(wq + drift * t * 0.8, 0.65) * vec2(0.55, 0.22);
		sq.x -= t * rs * 0.55;
		vec3 sn = noised(sq + 31.7);
		float sw_crest = 1.0 - abs(2.0 * sn.x - 1.0);
		crest = mix(crest, max(crest, sw_crest * 1.15), ocean_w * 0.6);
		sl += sn.yz * -1.4 * ocean_w * (0.4 + 0.6 * ocean_t);
	}
	vec2 slope = sl * ripple_strength * 0.045 * mix(1.0, swamp_calm, swamp);
	vec3 nrm = normalize(vec3(-slope, 1.0));
	vec3 light = normalize(vec3(-0.55, -0.45, 0.7));  // upper left, like the art
	float shade = dot(nrm, light) - dot(vec3(0.0, 0.0, 1.0), light);
	col *= 1.0 + shade * crest_strength * 2.5;  // lit faces lighter, troughs darker
	col += shallow_col * crest * crest_strength * 0.10 * (1.0 - swamp);
	float spec = pow(max(dot(nrm, normalize(light + vec3(0.0, 0.0, 1.0))), 0.0), 90.0);

	// Sky wash following the slope.
	float sky = sky_strength * (0.3 + 0.7 * smoothstep(0.1, 0.9, d)) * (0.55 + (-slope.x - slope.y) * 6.0);
	col += sky_col * clamp(sky, 0.0, 0.5) * (1.0 - swamp * 0.6);

	// The sunk bed: step down the view ray (2:1 view: 1.2247 cells towards the top of the screen on both axes for
	// each cell of depth) until it meets the bed.
	float deepest = mix(bed_depth, swamp_bed_depth, swamp);
	const vec2 RAY = vec2(-1.2247);
	float step_h = deepest / 20.0;
	float hit = 0.0;
	float gap = bed_at(pp, deepest);
	for (int n = 1; n <= 20; n++) {
		float hh = step_h * float(n);
		float g = bed_at(pp + RAY * hh, deepest) - hh;
		if (g <= 0.0) {
			hit = hh - step_h * (-g) / max(gap - g, 0.0001);
			break;
		}
		gap = g;
		hit = hh;
	}
	vec2 bp = pp + RAY * hit;

	// Caustics on the bed, in the clear shallows (rotated and warped, scale chosen so its repeat is several cells).
	float shallow_w = (1.0 - smoothstep(0.0, 0.55, d)) * smoothstep(0.02, 0.15, edge);
	float cs = caustic(rot2(bp + warp * warp_amount, 0.52) * caustic_scale + drift * t * 0.5, t * caustic_speed + 3.0);
	float caus = cs * caustic_strength * shallow_w * (1.0 - smoothstep(1.0, 2.2, inland(bp))) * (1.0 - swamp * 0.7) * mix(1.0, 1.35, oasis);
	col += vec3(1.0, 0.97, 0.80) * caus;
	alpha = clamp(alpha + caus * 0.35, 0.0, 1.0);

	// Glints: specular on the wave faces, picked out by fast noise so they twinkle.
	float s1 = noised(rot2(wq, 0.37) * 9.0 + vec2(t * 0.55, t * 0.35)).x;
	float s2 = noised(rot2(wq, 1.93) * 13.0 + vec2(-t * 0.45, t * 0.65) + 5.1).x;
	float glint = smoothstep(sparkle_density, sparkle_density + 0.15, s1 * s2 * 1.7) * smoothstep(0.05, 0.5, spec + 0.3 * crest);
	glint += spec * 0.6;
	glint *= sparkle_strength * (1.0 - swamp * 0.7) * mix(1.0, 1.25, oasis) * smoothstep(0.1, 0.4, edge);
	col += vec3(1.0, 0.98, 0.92) * glint;
	alpha = max(alpha, clamp(glint, 0.0, 0.95));

	// Duckweed in swamps.
	float weed = smoothstep(0.58, 0.72, noised(rot2(wq, 0.8) * 1.7 + 9.0).x) * swamp;
	col = mix(col, vec3(0.34, 0.50, 0.16), weed * swamp_weed);
	alpha = mix(alpha, 0.97, weed * swamp_weed);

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
	float ocean_foam_boost = mix(1.0, 1.65, ocean_w * (1.0 - smoothstep(0.0, 0.25, ocean_t)));
	float foam = clamp((line + second * mix(1.0, 1.8, ocean_w) + fleck) * ocean_foam_boost, 0.0, 1.0) * foam_alpha * (1.0 - swamp);
	col = mix(col, foam_col, foam);
	alpha = max(alpha, foam);

	// Opaque with distance from the shore, and the bed drawn under the water (not for oases).
	float far = smoothstep(0.35, opaque_at - 0.3, inland(pp));
	float cover = max(mix(bed_clear, 1.0, far), mix(0.0, alpha, swamp));
	cover = max(cover, max(foam, clamp(glint, 0.0, 0.95)));
	const float GE = 0.3;
	vec2 grad = vec2(bed_at(bp + vec2(GE, 0.0), deepest) - bed_at(bp - vec2(GE, 0.0), deepest),
		bed_at(bp + vec2(0.0, GE), deepest) - bed_at(bp - vec2(0.0, GE), deepest)) / (2.0 * GE);
	vec3 bed_n = normalize(vec3(grad, 1.0));  // (depth grows inwards, so the face looks that way)
	vec3 bed_l = normalize(vec3(-0.75, -0.2, 0.62));
	float lit = clamp(1.0 + (dot(bed_n, bed_l) - bed_l.z) * 0.75, 0.4, 1.35);
	float deep_k = clamp(hit / max(deepest, 0.01), 0.0, 1.0);
	vec2 suv = vec2(bp.x + hit * 0.5, bp.y + hit * 0.5) / vec2(3.0, 2.0);
	vec3 sand = textureGrad(bed_sand, suv, dFdx(pp / vec2(3.0, 2.0)), dFdy(pp / vec2(3.0, 2.0))).rgb;
	vec3 bed_c = mix(sand * 0.82, swamp_bed_col * (0.6 + sand.r * 0.6), swamp);
	// The bank face is cut earth with stones in layers, the floor sand and silt: they meet in a dark crease.
	float face = smoothstep(0.15, 0.75, length(grad));
	float along = bp.x - bp.y;  // runs across the view
	float layer = noised(vec2(along * 2.0, hit * 9.0)).x;
	float stone = smoothstep(0.62, 0.74, noised(vec2(along * 4.0 + bp.y * 1.5 + 3.0, hit * 11.0 + bp.y * 3.0)).x);
	vec3 earth = mix(vec3(0.42, 0.29, 0.16), vec3(0.62, 0.47, 0.27), layer) * (0.8 + sand.r * 0.25);
	earth = mix(earth, vec3(0.55, 0.54, 0.48), stone * 0.8);
	earth = mix(earth, earth * vec3(0.5, 0.55, 0.45), swamp);
	bed_c = mix(bed_c, earth, face * 0.85 * smoothstep(0.03, 0.2, hit));
	bed_c *= lit * mix(1.0, 0.62, deep_k);
	bed_c *= 1.0 - 0.3 * smoothstep(0.55, 0.95, deep_k) * smoothstep(0.02, 0.4, face);
	bed_c = mix(bed_c, bed_c * vec3(0.55, 0.9, 1.0), deep_k * (1.0 - swamp));
	bed_c += vec3(1.0, 0.97, 0.80) * caus * 0.5;
	bed_c *= mix(0.7, 1.0, smoothstep(0.0, 0.12, edge));  // the lip's shadow at the line
	col = mix(mix(bed_c, col, cover), col, oasis);
	alpha = mix(1.0, alpha, oasis);

	// The wet strip of bank just above the line, then nothing.
	float wet_bank = 0.0;  // (no wet-bank band: nothing is drawn on the land side)
	float outa = alpha * body;
	float bank_a = wet_bank * wet_sand_alpha;
	float total = outa + bank_a * (1.0 - outa);
	vec3 rgb = (col * outa + wet_sand_col * bank_a * (1.0 - outa)) / max(total, 0.001);
	COLOR = vec4(rgb, total);
}
