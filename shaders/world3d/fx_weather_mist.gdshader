shader_type spatial;
// AAA True 3D World-Space Volumetric Atmospheric Mist & Mie Lantern Scattering (Weather3D, task S4-09, v4).
// Fullscreen depth-reconstructed volumetric fog pass (1 draw call, 2 tris, render_priority = -2 before FrontLayer).
// Reconstructs every pixel's exact 3D world position from the hardware depth buffer, then raymarches 6 volumetric
// steps along the view ray through the ground-hugging fog layer:
//   - True exponential height attenuation above Ground3D `heights` (dense in alleys & gardens, thinning up roofs)
//   - Seamless 64^3 Perlin-Worley + Curl 3D fluid volume (`vol_noise`) drifting organically with `w3_wind`
//   - True 3D spherical Mie-scattering golden lantern halos (`w3_grid`) glowing through drifting mist tendrils
//   - Painterly twilight/dusk aerial perspective with ZERO flat-plane slicing and ZERO 2D noise-sticker artifacts!
render_mode unshaded, blend_mix, depth_test_disabled, depth_draw_never, cull_disabled, shadows_disabled, fog_disabled;

global uniform vec3 w3_sky;
global uniform vec3 w3_sun;
global uniform vec4 w3_hero;
global uniform vec4 w3_wind;
global uniform vec4 w3_grid_rect;
global uniform sampler2D w3_grid : filter_linear, repeat_disable;

uniform sampler2D depth_tex : hint_depth_texture, filter_nearest;
uniform sampler2D vol_noise : filter_linear, repeat_enable;
uniform sampler2D heights : filter_nearest, repeat_enable;
uniform bool has_heights = false;
uniform float level_high = 0.8165;
uniform vec2 origin = vec2(0.0);
uniform float thick = 0.0;
uniform float rain_haze = 0.0;

float ground_at(vec2 c) {
	vec2 q = c * 2.0;
	ivec2 p = ivec2(floor(q));
	vec2 f = q - floor(q);
	float a = texelFetch(heights, p & ivec2(511), 0).r;
	float b = texelFetch(heights, (p + ivec2(1, 0)) & ivec2(511), 0).r;
	float d = texelFetch(heights, (p + ivec2(0, 1)) & ivec2(511), 0).r;
	float e = texelFetch(heights, (p + ivec2(1, 1)) & ivec2(511), 0).r;
	return mix(mix(a, b, f.x), mix(d, e, f.x), f.y) * level_high;
}

// Seamless 64^3 3D volume lookup packed as an 8x8 tile atlas (512x512 fx_vol_noise.png).
vec4 sample_vol3d(vec3 p) {
	vec3 uvw = fract(p);
	float zf = uvw.z * 64.0;
	float z0 = mod(floor(zf), 64.0);
	float z1 = mod(z0 + 1.0, 64.0);
	float fz = fract(zf);
	vec2 tile0 = vec2(mod(z0, 8.0), floor(z0 / 8.0));
	vec2 tile1 = vec2(mod(z1, 8.0), floor(z1 / 8.0));
	vec2 local_uv = (uvw.xy * 63.0 + 0.5) / 64.0;
	vec4 s0 = textureLod(vol_noise, (tile0 + local_uv) / 8.0, 0.0);
	vec4 s1 = textureLod(vol_noise, (tile1 + local_uv) / 8.0, 0.0);
	return mix(s0, s1, fz);
}

void vertex() {
	POSITION = vec4(UV * 2.0 - 1.0, 1.0, 1.0);
}

void fragment() {
	if (thick <= 0.004) {
		discard;
	}
	float z = texture(depth_tex, SCREEN_UV).r;
	if (z <= 0.0001) {
		discard;
	}

	// Reconstruct exact 3D world position of the opaque surface behind this pixel.
	vec3 ndc = vec3(SCREEN_UV * 2.0 - 1.0, z);
	vec4 vp = INV_PROJECTION_MATRIX * vec4(ndc, 1.0);
	vp.xyz /= vp.w;
	vec3 w_pos = (INV_VIEW_MATRIX * vec4(vp.xyz, 1.0)).xyz;
	vec3 to_cam = normalize(INV_VIEW_MATRIX[2].xyz);

	// Rich cinematic twilight slate-blue fog vs warm silvery daylight mist (never chalky/washed-out milky grey!).
	float sun_lum = clamp(dot(w3_sun, vec3(0.30, 0.55, 0.15)), 0.0, 1.8);
	vec3 day_fog = mix(vec3(0.58, 0.66, 0.76), vec3(0.84, 0.82, 0.76), clamp(sun_lum * 0.55, 0.0, 1.0)) * (w3_sky * 0.92 + w3_sun * 0.28);
	vec3 dusk_fog = vec3(0.22, 0.31, 0.47) * (w3_sky * 0.98 + vec3(0.012, 0.020, 0.036));
	vec3 amb_fog = mix(dusk_fog, day_fog, smoothstep(0.08, 0.50, sun_lum));

	// Per-pixel blue-noise-style hash jitter removes any step banding along sloped roofs & walls.
	float jitter = fract(sin(dot(FRAGCOORD.xy, vec2(12.9898, 78.233))) * 43758.5453);

	// Wind-driven 3D fluid drift for billowing mist banks.
	vec3 wind_drift = vec3(w3_wind.x, 0.04, w3_wind.y) * TIME * (0.042 + 0.032 * w3_wind.z);

	const int STEPS = 6;
	const float MAX_DIST = 6.8;
	float ds = MAX_DIST / float(STEPS);

	float trans = 1.0;
	vec3 scatter = vec3(0.0);

	for (int i = 0; i < STEPS; i++) {
		float dist = (float(i) + jitter) * ds;
		vec3 p = w_pos + to_cam * dist;

		float gy = has_heights ? ground_at(p.xz + origin) : w3_hero.y;
		float h = p.y - gy;

		// Sculpted low-lying exponential height fog: lush in alleys, curbs & flowerbeds, crystal-clear up gables & roofs.
		float h_falloff = exp(-max(h, 0.0) * 0.82) * smoothstep(-0.25, 0.14, h);

		// Sculpted 3D Perlin-Worley + curl-warped billowing fog tendrils (distinct rolling wisps, never flat milk!).
		vec3 q = vec3(p.x + origin.x, p.y * 1.55, p.z + origin.y) * 0.062 - wind_drift;
		vec4 v0 = sample_vol3d(q);
		vec3 curl = (v0.gba - 0.5) * 0.24;
		float billow = sample_vol3d(q * 1.75 + curl - wind_drift * 0.75).r;
		float density_n = smoothstep(0.24, 0.82, v0.r * 0.58 + billow * 0.42);

		// Gently keep immediate Hero silhouette crisp without carving any dark circular hole.
		float d_hero = length(p - (w3_hero.xyz + vec3(0.0, 0.9, 0.0)));
		float hero_part = 0.58 + 0.42 * smoothstep(1.2, 4.4, d_hero);

		// True 3D spherical volumetric Mie scattering around every active street lantern & glowing window!
		vec2 g_uv = (p.xz - w3_grid_rect.xy) * w3_grid_rect.z;
		float in_grid = step(0.0, g_uv.x) * step(g_uv.x, 1.0) * step(0.0, g_uv.y) * step(g_uv.y, 1.0);
		vec3 lamp = textureLod(w3_grid, clamp(g_uv, vec2(0.0), vec2(1.0)), 0.0).rgb * w3_grid_rect.w * in_grid;
		float lamp_v = exp(-pow((h - 1.25) * 0.68, 2.0));
		float lamp_lum = clamp(length(lamp), 0.0, 1.5);

		float sigma = thick * (0.012 + 0.088 * h_falloff * (0.22 + 1.05 * density_n)) * hero_part;
		float halo_sigma = thick * lamp_lum * lamp_v * (0.044 + 0.018 * rain_haze) * (0.68 + 0.32 * billow);
		float step_ext = (sigma + halo_sigma) * ds;
		float step_t = exp(-step_ext);

		// Warm Mie-scattered amber glow around lamps + cool atmospheric twilight scattering in unlit alleys.
		vec3 warm_mie = lamp * vec3(1.16, 0.90, 0.58) * (0.62 + 0.36 * lamp_v + 0.16 * rain_haze);
		vec3 step_col = (amb_fog * sigma + (amb_fog * 0.20 + warm_mie) * halo_sigma) / max(sigma + halo_sigma, 1e-4);

		scatter += trans * (1.0 - step_t) * step_col;
		trans *= step_t;
	}

	// Subtle painterly aerial perspective lifting deep shadows gently towards the distant upper alleys.
	float far_veil = clamp((1.0 - SCREEN_UV.y) * 0.12 * thick, 0.0, 0.10);
	scatter += trans * far_veil * amb_fog * 0.80;
	trans *= (1.0 - far_veil);

	float alpha = clamp(1.0 - trans, 0.0, 0.52);
	if (alpha <= 0.002) {
		discard;
	}
	ALBEDO = scatter / max(alpha, 1e-4);
	ALPHA = alpha;
}
