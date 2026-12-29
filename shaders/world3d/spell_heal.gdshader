shader_type spatial;
// AAA Diablo 4 / Path of Exile 2 Twin-Helix Healing Ribbons & Sacred Cross/Star Motes (CombatFx, S5-22, v2).
// mode = 0: Bold braided twin upward-spiraling luminous restoration ribbons wrapping around the Hero
// mode = 1: Crisp luminous rising 4-point sacred cross & star motes (green-gold for Heal, rose-gold for Cure!)
render_mode unshaded, blend_add, depth_draw_never, cull_disabled, shadows_disabled, fog_disabled;

uniform vec3 core_color : source_color = vec3(1.0, 0.98, 0.84);
uniform vec3 mid_color : source_color = vec3(0.38, 0.92, 0.46);
uniform vec3 edge_color : source_color = vec3(0.12, 0.62, 0.26);

instance uniform float power = 1.0;
instance uniform float life_u = 0.0;
instance uniform float age = 0.0;
instance uniform float phase = 0.0;
instance uniform float mode = 0.0; // 0 = ribbon cylinder, 1 = MultiMesh rising sacred cross/star motes
instance uniform float spread = 1.0;

varying float v_alpha;
varying float v_heat;
varying vec2 v_uv;

void vertex() {
	v_uv = UV;
	if (mode < 0.5) {
		v_alpha = 1.0;
		v_heat = 0.8;
	} else {
		vec4 r = INSTANCE_CUSTOM;
		float t = age;
		float u_m = fract(t * (0.64 + 0.42 * r.z) + r.x);
		float env = smoothstep(0.0, 0.14, life_u) * (1.0 - smoothstep(0.72, 1.0, life_u));
		float ang = r.y * 6.2831853 + t * (1.7 + 1.2 * r.z) * (r.w > 0.5 ? 1.0 : -1.0);
		float rad = (0.42 + 0.62 * r.z) * spread * (1.0 - 0.16 * u_m);
		float y = (0.10 + u_m * 2.35) * spread;
		vec3 pos = vec3(cos(ang) * rad, y, sin(ang) * rad);

		float sz = (0.068 + 0.078 * r.w) * spread * (0.78 + 0.30 * sin(t * 7.0 + r.x * 25.0));
		vec4 vp = VIEW_MATRIX * MODEL_MATRIX * vec4(pos, 1.0);
		vp.xy += VERTEX.xy * sz;
		POSITION = PROJECTION_MATRIX * vp;
		VERTEX = vp.xyz;

		float twinkle = 0.68 + 0.32 * sin(t * 13.0 + r.x * 62.8);
		v_alpha = smoothstep(0.0, 0.14, u_m) * (1.0 - smoothstep(0.62, 1.0, u_m)) * twinkle * env;
		v_heat = clamp(0.45 + 0.55 * r.w, 0.0, 1.0);
	}
}

void fragment() {
	if (mode < 0.5) {
		float ang = v_uv.x * 6.2831853;
		float h = v_uv.y;
		float u = clamp(life_u, 0.0, 1.0);
		float t = age + phase * 6.283;

		float rise_win = smoothstep(0.0, 0.20, u);
		float top_env = 1.0 - smoothstep(mix(0.25, 0.98, rise_win) - 0.24, mix(0.25, 0.98, rise_win), h);
		float bot_env = smoothstep(0.0, 0.10, h);
		float fade = smoothstep(0.0, 0.08, u) * (1.0 - smoothstep(0.70, 1.0, u));

		// Bold braided double-helix luminous ribbons wrapping hero unmistakably!
		float w1 = sin(ang * 2.0 + h * 7.2 - t * 5.2);
		float w2 = sin(ang * 2.0 - h * 5.6 - t * 4.4 + 2.1);
		float r1 = pow(max(0.5 + 0.5 * w1, 0.0001), 4.2);
		float r2 = pow(max(0.5 + 0.5 * w2, 0.0001), 5.2) * 0.78;
		float mist = 0.10 * (1.0 - h) * smoothstep(0.0, 0.22, h);
		float shimmer = 0.80 + 0.20 * sin(h * 16.0 - t * 10.0 + ang * 3.0);

		float rib = (r1 + r2 + mist) * shimmer * top_env * bot_env * fade;
		if (rib < 0.012) {
			discard;
		}
		vec3 col = mix(edge_color * 1.45, mid_color * 1.95, smoothstep(0.10, 0.52, rib));
		col = mix(col, core_color * 2.45, smoothstep(0.60, 0.96, rib));
		ALBEDO = col * rib * power;
	} else {
		vec2 p = UV * 2.0 - 1.0;
		float r = length(p);
		if (r >= 1.0) {
			discard;
		}
		float cross_h = (1.0 - smoothstep(0.11, 0.23, abs(p.y))) * (1.0 - smoothstep(0.58, 0.88, abs(p.x)));
		float cross_v = (1.0 - smoothstep(0.11, 0.23, abs(p.x))) * (1.0 - smoothstep(0.58, 0.88, abs(p.y)));
		float cross_s = max(cross_h, cross_v);
		float star = exp(-r * r * 11.0) * 0.78;
		float shape = max(cross_s * 1.25, star) * (1.0 - smoothstep(0.75, 1.0, r));
		vec3 col = mix(mid_color * 2.05, core_color * 2.85, smoothstep(0.32, 0.90, v_heat * shape + star));
		ALBEDO = col * shape * v_alpha * power;
	}
}
