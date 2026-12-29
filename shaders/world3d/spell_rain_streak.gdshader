shader_type spatial;
// AAA Diablo 4 / Path of Exile 2 Volumetric Meteor Comet Smoke-and-Fire Tails & Pyroclastic Touchdowns (CombatFx, S5-22, v4).
// Paired directly with the 12 3D tumbling meteor boulders (`spell_meteor_rock.gdshader`):
//   w < 0.5: Turbulent fire-to-charcoal-smoke comet tail streaming behind each plunging 3D boulder!
//   w >= 0.5: Boiling volcanic magma & dark smoke touchdown splash detonation on cobblestones!
render_mode unshaded, blend_premul_alpha, depth_draw_never, cull_disabled, shadows_disabled, fog_disabled;

global uniform vec3 w3_sky;

uniform vec3 core_color : source_color = vec3(1.0, 0.95, 0.78);
uniform vec3 mid_color : source_color = vec3(1.0, 0.44, 0.05);
uniform vec3 edge_color : source_color = vec3(0.74, 0.09, 0.015);
uniform vec3 smoke_color : source_color = vec3(0.045, 0.034, 0.038);

instance uniform float power = 1.0;
instance uniform float life_u = 0.0;
instance uniform float radius = 2.4;
instance uniform float phase = 0.0;

varying float v_phase_id;
varying float v_u;
varying float v_alpha;
varying float v_seed;

float hash21(vec2 p) {
	p = fract(p * vec2(123.34, 456.21));
	p += dot(p, p + 45.32);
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

float fbm2(vec2 p) {
	return vnoise2(p) * 0.55 + vnoise2(p * 2.17 + vec2(4.3, -5.1)) * 0.30 + vnoise2(p * 4.5 + vec2(-6.7, 3.2)) * 0.15;
}

void vertex() {
	vec4 r = INSTANCE_CUSTOM;
	bool is_splash = r.w >= 0.5;
	v_phase_id = is_splash ? 1.0 : 0.0;
	v_seed = fract(r.x * 7.31 + r.y * 13.7 + phase);

	float ang = r.x * 6.2831853 + phase * 6.2831853;
	float dist = sqrt(r.y) * radius * 0.86;
	vec3 landing = vec3(cos(ang) * dist, 0.06, sin(ang) * dist);

	float spawn_u = r.z * 0.56;
	float fall_dur = 0.24;
	float hit_u = spawn_u + fall_dur;

	if (!is_splash) {
		float fu = (life_u - spawn_u) / fall_dur;
		v_u = clamp(fu, 0.0, 1.0);
		if (fu <= 0.0 || fu >= 1.04) {
			v_alpha = 0.0;
			vec4 hp = VIEW_MATRIX * MODEL_MATRIX * vec4(landing, 1.0);
			POSITION = PROJECTION_MATRIX * hp;
			VERTEX = hp.xyz;
		} else {
			vec3 sky_off = vec3(-2.8, 7.6, -1.9);
			vec3 head = mix(landing + sky_off, landing, pow(v_u, 1.42));
			vec3 fall_dir = normalize(-sky_off);

			vec4 vp = VIEW_MATRIX * MODEL_MATRIX * vec4(head, 1.0);
			vec3 vdir = (VIEW_MATRIX * MODEL_MATRIX * vec4(fall_dir, 0.0)).xyz;
			vec2 d2 = length(vdir.xy) > 0.001 ? normalize(vdir.xy) : vec2(0.0, -1.0);
			vec2 p2 = vec2(-d2.y, d2.x);

			// Wide billowing fire-and-smoke wake streaming behind the 3D tumbling meteor boulder!
			float w = 0.42;
			float tail_len = 2.65;
			float along = (VERTEX.y + 0.5);
			vp.xy += p2 * (VERTEX.x * w * 2.0) - d2 * (along * tail_len);
			POSITION = PROJECTION_MATRIX * vp;
			VERTEX = vp.xyz;
			v_alpha = smoothstep(0.0, 0.10, v_u) * (1.0 - smoothstep(0.92, 1.0, v_u));
		}
	} else {
		float su = (life_u - hit_u) / 0.36;
		v_u = clamp(su, 0.0, 1.0);
		if (su <= 0.0 || su >= 1.0) {
			v_alpha = 0.0;
			vec4 hp = VIEW_MATRIX * MODEL_MATRIX * vec4(landing, 1.0);
			POSITION = PROJECTION_MATRIX * hp;
			VERTEX = hp.xyz;
		} else {
			float sz = mix(0.45, 1.55, pow(v_u, 0.42));
			vec4 vp = VIEW_MATRIX * MODEL_MATRIX * vec4(landing + vec3(0.0, 0.34 + 0.35 * v_u, 0.0), 1.0);
			vp.xy += VERTEX.xy * sz;
			POSITION = PROJECTION_MATRIX * vp;
			VERTEX = vp.xyz;
			v_alpha = 1.0 - smoothstep(0.48, 1.0, v_u);
		}
	}
}

void fragment() {
	if (v_alpha <= 0.005) {
		discard;
	}
	if (v_phase_id < 0.5) {
		// Turbulent fire-to-charcoal-smoke comet tail (true domain-warped FBM, NOT a flat white cone!)
		float along = 1.0 - UV.y; // 0 = right behind boulder, 1 = far smoke tail
		float across = abs(UV.x * 2.0 - 1.0);
		vec2 np = vec2(along * 5.8 - v_u * 8.5 + v_seed * 13.0, across * 3.4 + v_seed * 7.0);
		vec2 warp = vec2(fbm2(np + vec2(1.9, 4.3)), fbm2(np * 1.4 - vec2(v_u * 3.0, 6.2))) - 0.5;
		float n = fbm2(np + warp * 1.35);

		// Dark charcoal smoke widens organically along the wake while crisp fire licks hug the boulder!
		float smoke_w = mix(0.32, 0.92, smoothstep(0.05, 0.88, along));
		float smoke_shape = (1.0 - smoothstep(smoke_w * 0.25, smoke_w, across + (n - 0.5) * 0.48))
			* smoothstep(0.08, 0.28, along) * (1.0 - smoothstep(0.55, 1.0, along)) * smoothstep(0.30, 0.65, n);
		vec3 smoke_rgb = smoke_color * (0.35 + w3_sky * 1.6) + edge_color * (1.0 - smoothstep(0.15, 0.65, along)) * 0.45;
		float a_smoke = clamp(smoke_shape * 0.72 * v_alpha, 0.0, 0.78);

		float fire_w = mix(0.54, 0.14, smoothstep(0.0, 0.62, along));
		float fire_shape = (1.0 - smoothstep(fire_w * 0.20, fire_w, across + (n - 0.5) * 0.42))
			* (1.0 - smoothstep(0.08, 0.68, along + (n - 0.5) * 0.30)) * smoothstep(0.28, 0.62, n + (1.0 - along) * 0.35);
		float heat = clamp((1.0 - along * 1.65) * 0.85 + n * 0.42 - across * 0.35, 0.0, 1.0);
		vec3 fire_rgb = mix(edge_color * 1.6, mid_color * 2.2, smoothstep(0.15, 0.56, heat));
		fire_rgb = mix(fire_rgb, core_color * 2.75, smoothstep(0.68, 0.96, heat));
		float a_fire = clamp(fire_shape * 0.92 * v_alpha, 0.0, 0.94);

		vec3 premul = fire_rgb * a_fire + (1.0 - a_fire * 0.85) * (smoke_rgb * a_smoke);
		float alpha = a_fire + (1.0 - a_fire) * a_smoke;
		if (alpha < 0.015) {
			discard;
		}
		ALBEDO = premul * power;
		ALPHA = clamp(alpha, 0.0, 0.96);
		PREMUL_ALPHA_FACTOR = 1.0;
	} else {
		// Boiling pyroclastic volcanic fireball + dark billowing smoke puff on meteor touchdown!
		vec2 p = UV * 2.0 - 1.0;
		float r = length(p);
		if (r >= 1.0) {
			discard;
		}
		vec2 np = p * 3.4 + vec2(v_seed * 19.0, -v_u * 3.5 + v_seed * 11.0);
		vec2 warp = vec2(fbm2(np + vec2(2.1, 4.8)), fbm2(np * 1.5 - vec2(1.7, v_u * 2.5))) - 0.5;
		float n = fbm2(np + warp * 1.45);
		float crack = pow(max(1.0 - abs(n * 2.0 - 1.0), 0.0001), 2.8);

		float rr = r + (n - 0.5) * 0.34;
		float erode = mix(0.16, 0.82, smoothstep(0.28, 1.0, v_u));
		float puff = (1.0 - smoothstep(0.28, 0.96, rr)) * smoothstep(erode, erode + 0.22, n * 0.72 + (1.0 - r) * 0.45);
		if (puff < 0.015) {
			discard;
		}

		float cool = exp(-v_u * 4.8);
		float heat = clamp((1.0 - r) * 0.75 * cool + crack * (0.85 * cool + 0.22 * exp(-v_u * 2.4)) - r * 0.35, 0.0, 1.25);
		vec3 fire_rgb = mix(edge_color * 1.55, mid_color * 2.15, smoothstep(0.18, 0.58, heat));
		fire_rgb = mix(fire_rgb, core_color * 2.45, smoothstep(0.78, 1.15, heat));
		vec3 soot_rgb = smoke_color * (0.35 + w3_sky * 1.4) + edge_color * cool * (0.45 + 0.55 * crack) * 0.85;

		float fire_w = smoothstep(0.26, 0.64, heat);
		float a_fire = clamp(puff * fire_w * v_alpha * 0.94, 0.0, 0.94);
		float a_soot = clamp(puff * v_alpha * 0.82, 0.0, 0.85);
		vec3 premul = fire_rgb * a_fire + (1.0 - a_fire * 0.85) * (soot_rgb * a_soot);
		float alpha = a_fire + (1.0 - a_fire) * a_soot;
		ALBEDO = premul * power;
		ALPHA = clamp(alpha, 0.0, 0.95);
		PREMUL_ALPHA_FACTOR = 1.0;
	}
}
