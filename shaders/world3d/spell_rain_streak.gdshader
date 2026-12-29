shader_type spatial;
// AAA Diablo 4 / Path of Exile 2 Angled Meteor Rain Streaks & Jagged Molten Impact Bursts (CombatFx, S5-22, v3).
// One MultiMeshInstance3D (16 staggered plunging meteors + 16 jagged fiery molten impact flares, 1 draw call).
render_mode unshaded, blend_add, depth_draw_never, cull_disabled, shadows_disabled, fog_disabled;

uniform vec3 core_color : source_color = vec3(1.0, 0.96, 0.82);
uniform vec3 mid_color : source_color = vec3(1.0, 0.52, 0.08);
uniform vec3 edge_color : source_color = vec3(0.78, 0.14, 0.02);

instance uniform float power = 1.0;
instance uniform float life_u = 0.0;
instance uniform float radius = 2.6;
instance uniform float phase = 0.0;

varying float v_phase_id;
varying float v_u;
varying float v_alpha;
varying float v_seed;

float snoise(vec2 p) {
	float v = sin(p.x * 1.43 + cos(p.y * 1.29 + 0.7)) * 0.45;
	v += cos(p.y * 1.81 - sin(p.x * 1.57 - 1.1)) * 0.35;
	v += sin((p.x + p.y) * 2.31 - cos(p.x - p.y) * 1.93) * 0.20;
	return v * 0.5 + 0.5;
}

void vertex() {
	vec4 r = INSTANCE_CUSTOM;
	bool is_splash = r.w >= 0.5;
	v_phase_id = is_splash ? 1.0 : 0.0;
	v_seed = fract(r.x * 7.31 + r.y * 13.7 + phase);

	float ang = r.x * 6.2831853 + phase * 6.2831853;
	float dist = sqrt(r.y) * radius * 0.88;
	vec3 landing = vec3(cos(ang) * dist, 0.04, sin(ang) * dist);

	float spawn_u = r.z * 0.56;
	float fall_dur = 0.22;
	float hit_u = spawn_u + fall_dur;

	if (!is_splash) {
		float fu = (life_u - spawn_u) / fall_dur;
		v_u = clamp(fu, 0.0, 1.0);
		if (fu <= 0.0 || fu >= 1.02) {
			v_alpha = 0.0;
			vec4 hp = VIEW_MATRIX * MODEL_MATRIX * vec4(landing, 1.0);
			POSITION = PROJECTION_MATRIX * hp;
			VERTEX = hp.xyz;
		} else {
			// Steep dramatic diagonal plunge straight out of the overhead volcanic storm rift!
			vec3 sky_off = vec3(-2.35, 5.1, -1.55);
			vec3 head = mix(landing + sky_off, landing, pow(v_u, 1.35));
			vec3 fall_dir = normalize(-sky_off);

			vec4 vp = VIEW_MATRIX * MODEL_MATRIX * vec4(head, 1.0);
			vec3 vdir = (VIEW_MATRIX * MODEL_MATRIX * vec4(fall_dir, 0.0)).xyz;
			vec2 d2 = length(vdir.xy) > 0.001 ? normalize(vdir.xy) : vec2(0.0, -1.0);
			vec2 p2 = vec2(-d2.y, d2.x);

			float w = 0.24;
			float tail_len = 2.05;
			float along = (VERTEX.y + 0.5);
			vp.xy += p2 * (VERTEX.x * w * 2.0) - d2 * (along * tail_len);
			POSITION = PROJECTION_MATRIX * vp;
			VERTEX = vp.xyz;
			v_alpha = smoothstep(0.0, 0.12, v_u) * (1.0 - smoothstep(0.92, 1.0, v_u));
		}
	} else {
		float su = (life_u - hit_u) / 0.28;
		v_u = clamp(su, 0.0, 1.0);
		if (su <= 0.0 || su >= 1.0) {
			v_alpha = 0.0;
			vec4 hp = VIEW_MATRIX * MODEL_MATRIX * vec4(landing, 1.0);
			POSITION = PROJECTION_MATRIX * hp;
			VERTEX = hp.xyz;
		} else {
			float sz = mix(0.36, 1.32, pow(v_u, 0.42));
			vec4 vp = VIEW_MATRIX * MODEL_MATRIX * vec4(landing + vec3(0.0, 0.22, 0.0), 1.0);
			vp.xy += VERTEX.xy * sz;
			POSITION = PROJECTION_MATRIX * vp;
			VERTEX = vp.xyz;
			v_alpha = 1.0 - smoothstep(0.24, 1.0, v_u);
		}
	}
}

void fragment() {
	if (v_alpha <= 0.005) {
		discard;
	}
	if (v_phase_id < 0.5) {
		float along = 1.0 - UV.y;
		float across = abs(UV.x * 2.0 - 1.0);
		float n = snoise(vec2(along * 8.0 - v_u * 6.0 + v_seed * 11.0, across * 5.0));
		float head_core = exp(-(along * along * 30.0 + across * across * 13.0));
		float tail_w = mix(0.68, 0.08, along) * (0.75 + 0.5 * n);
		float tail = (1.0 - smoothstep(tail_w * 0.20, tail_w, across)) * (1.0 - smoothstep(0.0, 1.0, along));
		float e = head_core * 2.45 + tail * (0.85 + 0.65 * n);
		vec3 col = mix(edge_color * 1.75, mid_color * 2.30, smoothstep(0.14, 0.62, e));
		col = mix(col, core_color * 3.15, smoothstep(0.92, 1.95, e));
		ALBEDO = col * e * v_alpha * power;
	} else {
		// Organic jagged fiery molten splatter-burst (ZERO geometric circle or evenly-spaced citrus spokes!)
		vec2 p = UV * 2.0 - 1.0;
		float r = length(p);
		if (r >= 1.0) {
			discard;
		}
		float ang = atan(p.y, p.x);
		float n1 = snoise(vec2(cos(ang) * 3.6 + v_seed * 19.0, sin(ang) * 3.6 + r * 3.2 - v_u * 5.0));
		float n2 = snoise(vec2(cos(ang) * 8.2 - v_seed * 11.0, sin(ang) * 8.2 + r * 4.5 - v_u * 8.0));
		// Irregular tearing fiery blast lances shooting asymmetrically outward from impact point
		float spikes = pow(max(n1 * 0.55 + n2 * 0.45, 0.0001), 2.35);
		float reach = mix(0.35, 0.96, pow(max(v_u, 0.0001), 0.45));
		float lances = spikes * (1.0 - smoothstep(reach * 0.20, reach, r)) * smoothstep(0.04, 0.18, r) * 2.35;
		// Boiling fiery heart + ragged ember splash cloud
		float fire_ball = exp(-pow(r + (n1 - 0.5) * 0.24, 2.0) * mix(10.0, 4.5, v_u)) * (1.0 - smoothstep(0.35, 0.95, v_u));
		float flash = exp(-r * r * 18.0) * exp(-v_u * 7.5);
		float e = (flash * 2.0 + fire_ball * 1.35 + lances * 0.95) * (1.0 - smoothstep(0.75, 1.0, r));
		vec3 col = mix(edge_color * 1.65, mid_color * 2.25, smoothstep(0.14, 0.62, e));
		col = mix(col, core_color * 2.95, smoothstep(0.88, 1.65, e));
		ALBEDO = col * e * v_alpha * power;
	}
}
