shader_type spatial;
// All the small parts of a spell in one draw (SpellMotes): sparks, smoke, flames, glints, bubbles, splinters, soft light. The processor lays
// them out once; from then on only `age` changes.
//   The instance's matrix: x = speed; y = (born, life, size); z = (grows to, drag, pull upwards); origin = where it starts
//   INSTANCE_CUSTOM: (what it is, dice, stretch along its way, turns a second); COLOR: its tint and how much
render_mode unshaded, blend_premul_alpha, depth_draw_never, cull_disabled, shadows_disabled, fog_disabled, skip_vertex_transform;
#include "res://shaders/world3d/spells/kit.gdshaderinc"

uniform sampler2D puffs : filter_linear_mipmap, repeat_disable;
uniform sampler2D flames : filter_linear_mipmap, repeat_disable;
uniform vec3 hot : source_color = vec3(1.0, 0.95, 0.8);
uniform vec3 mid : source_color = vec3(1.0, 0.45, 0.1);
uniform vec3 low : source_color = vec3(0.7, 0.1, 0.02);
uniform vec3 smoke : source_color = vec3(0.2, 0.18, 0.17);  // its own colour, lit by the place
uniform float inner = 1.0;  // how much the smoke shines from within, in `mid`

uniform float thick = 0.0;  // 1: its smoke is a heavy cloud with firm edges, bright on top and dark below

instance uniform float age = 0.0;
instance uniform float over = 0.0;  // > 0: all of it runs round in so many seconds
instance uniform float floor_y = -1000.0;
instance uniform float power = 1.0;

varying flat vec4 tint;
varying flat vec4 about;  // what, dice, share of its life, seconds
varying flat vec3 here;
varying float high;  // over the ground
varying flat float cells;  // blocky look: so many squares across it

void vertex() {
	vec3 way = MODEL_MATRIX[0].xyz, life = MODEL_MATRIX[1].xyz, more = MODEL_MATRIX[2].xyz;
	vec3 at = MODEL_MATRIX[3].xyz;
	float what = floor(INSTANCE_CUSTOM.x + 0.5), d = INSTANCE_CUSTOM.y;
	float t = age - life.x;
	if (over > 0.0) {
		t = mod(t, over);
	}
	float u = t / max(life.y, 0.001);
	tint = COLOR;
	about = vec4(what, d, u, t);
	bool gone = t < 0.0 || u >= 1.0;
	u = clamp(u, 0.0, 1.0);
	t = clamp(t, 0.0, life.y);
	vec3 v = way;
	if (more.y < 0.0) {  // drawn in: from its place over `way`, faster and faster, turning round the middle
		float k = pow(u, -more.y);
		vec3 to_go = -way * (1.0 - k);
		float a = more.z * k;
		to_go.xz = mat2(vec2(cos(a), sin(a)), vec2(-sin(a), cos(a))) * to_go.xz;
		v = -to_go;
		at += way + to_go;
	} else {
		float slow = more.y > 0.001 ? (1.0 - exp(-more.y * t)) / more.y : t;
		at += way * slow + vec3(0.0, 0.5 * more.z * t * t, 0.0);
		v = way * exp(-more.y * t) + vec3(0.0, more.z * t, 0.0);
		if (what == 1.0) {  // smoke wanders
			at += vec3(sin(t * 1.7 + d * 40.0), 0.35 * sin(t * 1.3 + d * 23.0), cos(t * 1.5 + d * 31.0)) * 0.10 * life.z * min(t, 1.5);
		}
		if (at.y < floor_y + 0.03 && what != 2.0) {
			at.y = floor_y + 0.03 + min((floor_y - at.y) * 0.35, 0.22) * step(what, 0.5);
		}
	}
	here = calm(light_at(at)) * 1.35;
	float size = life.z * mix(1.0, more.x, sqrt(u)) * (gone ? 0.0 : 1.0);
	cells = clamp(floor(size / max(w3_voxel * 1.1, 0.001)), 3.0, 40.0);
	vec4 p = VIEW_MATRIX * vec4(at, 1.0);
	vec2 q = VERTEX.xy;
	if (what == 2.0) {  // a flame stands on its foot
		float d2 = fract(d * 17.31);
		q = vec2(q.x * mix(0.72, 1.05, d2) * (d > 0.5 ? 1.0 : -1.0), (q.y + 0.46) * mix(1.40, 1.05, d2));
		q.x += q.y * (fract(d * 7.77) - 0.5) * 0.55 + 0.05 * sin(age * 7.0 + d * 30.0) * q.y;
		p.z += size * 0.25;
	} else if (INSTANCE_CUSTOM.z > 0.0) {
		vec2 along = (VIEW_MATRIX * vec4(v, 0.0)).xy;
		float fast = length(along);
		along = fast > 0.001 ? along / fast : vec2(0.0, 1.0);
		q = along * q.y * (1.0 + INSTANCE_CUSTOM.z * fast) + vec2(-along.y, along.x) * q.x;
		p.z += size * 0.5;
	} else {
		float a = w3_voxel > 0.0 && what != 6.0 ? 0.0 : d * 6.2831853 * step(0.5, what) + INSTANCE_CUSTOM.w * t;  // (blocks do not turn)
		q = mat2(vec2(cos(a), sin(a)), vec2(-sin(a), cos(a))) * q;
		p.z += size * 0.42;
	}
	p.xy += q * size;
	high = at.y + q.y * size * 0.85 - floor_y;
	VERTEX = p.xyz;
	POSITION = PROJECTION_MATRIX * p;
}

vec4 frame(sampler2D sheet, vec2 uv, float f) {
	f = clamp(f, 0.0, 31.0);
	float a = floor(f), b = min(a + 1.0, 31.0);
	uv = clamp(uv, 0.012, 0.988);
	vec4 one = texture(sheet, (uv + vec2(mod(a, 8.0), floor(a / 8.0))) / vec2(8.0, 4.0));
	return mix(one, texture(sheet, (uv + vec2(mod(b, 8.0), floor(b / 8.0))) / vec2(8.0, 4.0)), f - a);
}

void fragment() {
	float what = about.x, d = about.y, u = clamp(about.z, 0.0, 1.0), t = about.w;
	vec2 uv = UV;
	if (w3_voxel > 0.0) {
		uv = (floor(uv * cells) + 0.5) / cells;
	}
	vec2 p = uv * 2.0 - 1.0;
	float r = length(p);
	vec3 col = vec3(0.0);
	float a = 0.0;
	if (what == 0.0) {  // spark
		float c = exp(-r * r * 5.5) * (1.0 - smoothstep(0.7, 1.0, r));
		float h = clamp(1.15 - u * 1.05, 0.0, 1.0) * (0.75 + 0.25 * sin(t * 40.0 + d * 60.0));
		col = ramp(h, low, mid, hot) * tint.rgb * c * 2.2 * (1.0 - u * u);
		a = c * 0.35 * (1.0 - u);
	} else if (what == 1.0) {  // smoke
		if (d > 0.5) {
			uv.x = 1.0 - uv.x;
		}
		vec4 s = frame(puffs, uv, u * 31.0);
		float grow = smoothstep(0.0, 0.10, u) * (1.0 - smoothstep(0.55, 1.0, u));
		a = mix(s.a, smoothstep(0.10, 0.62, s.a), thick) * grow * tint.a;
		float shade = smoothstep(0.12, 0.92, s.r) * mix(1.0, mix(0.30, 1.28, smoothstep(0.1, 1.9, high)), thick);
		vec3 lit = here * mix(0.07 + 0.66 * dot(smoke, vec3(0.3333)), 1.05, shade * shade);  // (snow is never black inside)
		col = (smoke * tint.rgb * lit + mid * s.g * inner * tint.rgb * (1.0 - 0.75 * u)) * a;
	} else if (what == 2.0) {  // flame
		vec4 s = frame(flames, uv, fract(t * 1.25 + d) * 31.99);
		vec2 fire = fract(d * 31.7) > 0.5 ? s.ba : s.rg;  // heat, soot
		float stay = smoothstep(0.0, 0.10, u) * (1.0 - smoothstep(0.50, 1.0, u));
		float foot = smoothstep(0.99, 0.80, uv.y + 0.35 * p.x * p.x);  // round, and it glows out of the ground
		float h = clamp(fire.x * mix(0.72, 1.12, smoothstep(0.95, 0.55, uv.y)) - (1.0 - stay) * 0.70, 0.0, 1.0) * foot;
		float body = smoothstep(0.03, 0.20, h);
		float soot = smoothstep(0.10, 0.50, fire.y) * (1.0 - body) * smoothstep(0.75, 0.30, uv.y) * smoothstep(0.0, 0.25, u) * (1.0 - smoothstep(0.75, 1.0, u)) * 0.34;
		col = (ramp(h, low, mid, hot) * body + smoke * here * 0.45 * soot) * tint.rgb * tint.a;
		a = clamp(body * mix(0.92, 0.70, h) + soot, 0.0, 1.0) * tint.a;
	} else if (what == 3.0) {  // glint
		float st = exp(-abs(p.x) * 22.0) * exp(-abs(p.y) * 3.6) + exp(-abs(p.y) * 22.0) * exp(-abs(p.x) * 3.6) + 0.55 * exp(-r * r * 16.0);
		st *= 1.0 - smoothstep(0.75, 1.0, r);
		float tw = pow(sin(3.14159 * u), 0.8) * (0.55 + 0.45 * sin(t * (9.0 + 8.0 * d) + d * 50.0));
		col = mix(mid, hot, clamp(st, 0.0, 1.0)) * tint.rgb * st * tw * 2.3 * tint.a;
	} else if (what == 4.0) {  // ring of pressed air
		float a_ = atan(p.y, p.x);
		float torn = 0.5 + 0.5 * sin(a_ * 3.0 + d * 40.0) * sin(a_ * 7.0 - d * 23.0 + u * 3.0);
		float w = mix(0.055, 0.010, u) * (0.5 + torn);
		float ring = exp(-pow((r - 0.90 + 0.03 * torn) / w, 2.0)) * (1.0 - smoothstep(0.95, 1.0, r));
		col = mix(mid, hot, 0.45) * tint.rgb * ring * (0.15 + 1.1 * torn) * pow(1.0 - u, 1.6) * 1.5 * tint.a;
	} else if (what == 5.0) {  // bubble
		float rim = pow(clamp(r / 0.9, 0.0, 1.0), 6.0) * (1.0 - smoothstep(0.88, 0.98, r)) * (0.55 + 0.45 * p.y);
		float shine = exp(-dot(p - vec2(-0.34, -0.40), p - vec2(-0.34, -0.40)) * 26.0);
		float pop = 1.0 - smoothstep(0.86, 1.0, u);
		float in_ = 1.0 - smoothstep(0.90, 0.98, r);
		a = (rim * 0.65 + 0.16 * in_) * pop * tint.a;
		col = (mid * tint.rgb * (0.22 * in_ + 0.75 * rim) + hot * shine * 0.9) * pop * tint.a * (0.35 + min(dot(here, vec3(0.3)), 1.0));
	} else if (what == 6.0) {  // splinter
		vec2 k = vec2(abs(p.x + p.y * (d - 0.5) * 0.4) * mix(2.6, 5.0, fract(d * 9.1)), abs(p.y));
		float in_ = 1.0 - smoothstep(0.80, 0.90, k.x + k.y);
		float face = p.x > (d - 0.5) * 0.25 ? 1.0 : 0.45;
		float flash = pow(0.5 + 0.5 * sin(t * (7.0 + 9.0 * d) + d * 30.0), 6.0);
		float stay = 1.0 - smoothstep(0.70, 1.0, u);
		a = in_ * 0.80 * stay * tint.a;
		col = (mix(low, mid, face) * (0.30 + 0.55 * here * face) + hot * (flash * 1.0 + smoothstep(0.62, 0.8, k.x + k.y) * 0.30)) * tint.rgb * in_ * stay * tint.a;
	} else if (what == 8.0) {  // rolling fire that burns out into smoke
		if (d > 0.5) {
			uv.x = 1.0 - uv.x;
		}
		vec4 s = frame(puffs, uv, 2.0 + u * 29.0);
		float come = smoothstep(0.0, 0.08, u);
		a = s.a * come * (1.0 - smoothstep(0.50, 1.0, u)) * tint.a;
		float h = clamp((s.g * 0.75 + s.r * 0.55) * (1.10 - u * 1.30) + 0.20 * (1.0 - u * 3.0), 0.0, 1.0);
		col = (ramp(h, low, mid, hot) * smoothstep(0.02, 0.25, h) + smoke * tint.rgb * here * (0.15 + 0.9 * s.r * s.r) * (1.0 - h)) * a;
		a *= 0.85;
	} else {  // soft light
		float g = exp(-r * r * 5.0) * (1.0 - smoothstep(0.6, 1.0, r));
		float stay = smoothstep(0.0, 0.12, u) * (1.0 - smoothstep(0.35, 1.0, u));
		col = (mid * g * 0.55 + hot * exp(-r * r * 60.0) * 0.55) * tint.rgb * stay * tint.a;
	}
	ALBEDO = col * power;
	ALPHA = clamp(a, 0.0, 1.0) * min(power, 1.0);
	PREMUL_ALPHA_FACTOR = 1.0;
}
