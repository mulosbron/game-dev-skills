shader_type canvas_item;
// One-pass CRT for pixel art. Mirrors render_crt() in tools/crt_shader.py.
// Setup: draw the game into a SubViewport at native size, show that texture on a
// TextureRect scaled by a whole number (4x-6x), and put this material on it.

uniform sampler2D game : filter_nearest, repeat_disable;
uniform vec2 game_size = vec2(320.0, 180.0);
uniform bool enabled = true;

uniform float luma_blur = 0.45;
uniform float chroma_blur = 1.2;
uniform float beam_min = 0.21;
uniform float beam_max = 0.40;
uniform float beam_gain = 1.32;
uniform float mask_px = 2.0;
uniform float mask_dark = 0.62;
uniform float mask_light = 1.22;
uniform float glow = 0.26;
uniform float boost = 1.5;
uniform vec2 warp = vec2(0.031, 0.041);
uniform float vignette = 0.22;
uniform float gamma_in = 2.4;
uniform float gamma_out = 2.2;

vec3 fetch_px(int x, int y) {
	ivec2 last = ivec2(game_size) - ivec2(1);
	return texelFetch(game, clamp(ivec2(x, y), ivec2(0), last), 0).rgb;
}

vec3 to_yiq(vec3 c) {
	return vec3(
		dot(c, vec3(0.299, 0.587, 0.114)),
		dot(c, vec3(0.596, -0.274, -0.322)),
		dot(c, vec3(0.211, -0.523, 0.312)));
}

vec3 from_yiq(vec3 c) {
	return vec3(
		dot(c, vec3(1.0, 0.956, 0.621)),
		dot(c, vec3(1.0, -0.272, -0.647)),
		dot(c, vec3(1.0, -1.106, 1.703)));
}

// One game row seen through the composite signal: horizontal blur only.
// Luma goes through a [1 2 1] pre-filter so one-pixel dithers melt together.
vec3 signal_at(int row, float x) {
	int x0 = int(floor(x));
	vec3 tap[9];
	for (int i = 0; i < 9; i++) {
		tap[i] = to_yiq(fetch_px(x0 - 4 + i, row));
	}
	float y_sum = 0.0;
	vec2 iq_sum = vec2(0.0);
	float y_weight = 0.0;
	float c_weight = 0.0;
	for (int k = 1; k < 8; k++) {
		float d = float(x0 - 4 + k) + 0.5 - x;
		float wl = exp(-0.5 * d * d / (luma_blur * luma_blur));
		float wc = exp(-0.5 * d * d / (chroma_blur * chroma_blur));
		y_sum += (0.25 * tap[k - 1].x + 0.5 * tap[k].x + 0.25 * tap[k + 1].x) * wl;
		iq_sum += tap[k].yz * wc;
		y_weight += wl;
		c_weight += wc;
	}
	return clamp(from_yiq(vec3(y_sum / y_weight, iq_sum / c_weight)), 0.0, 1.0);
}

vec3 linear_px(int x, int y) {
	return pow(fetch_px(x, y), vec3(gamma_in));
}

vec3 halo(vec2 p) {
	// Soft bloom: a 5x5 Gaussian (variance 2.56 game px) around the sample, in linear light.
	ivec2 base = ivec2(floor(p)) - ivec2(2);
	vec4 sum = vec4(0.0);   // rgb = weighted colour, a = total weight
	for (int n = 0; n < 25; n++) {
		ivec2 q = base + ivec2(n % 5, n / 5);
		vec2 off = vec2(q) + 0.5 - p;
		sum += exp(-dot(off, off) / 5.12) * vec4(linear_px(q.x, q.y), 1.0);
	}
	return sum.rgb / sum.a;
}

void fragment() {
	if (!enabled) {
		COLOR = vec4(texture(game, UV).rgb, 1.0);
	} else {
		// Curved glass first; everything outside the tube stays black.
		vec2 c = UV * 2.0 - 1.0;
		vec2 bent = c * (1.0 + c.yx * c.yx * warp);
		vec2 uv = bent * 0.5 + 0.5;
		vec3 out_rgb = vec3(0.0);
		if (all(greaterThanEqual(uv, vec2(0.0))) && all(lessThanEqual(uv, vec2(1.0)))) {
			vec2 p = uv * game_size;
			float y = p.y - 0.5;
			int top = int(floor(y));
			vec3 col = vec3(0.0);
			for (int k = 0; k < 2; k++) {
				vec3 lin = pow(signal_at(top + k, p.x), vec3(gamma_in));
				vec3 sigma = mix(vec3(beam_min), vec3(beam_max), pow(lin, vec3(0.6)));
				vec3 dist = vec3(y - float(top + k));
				col += lin * exp(-0.5 * dist * dist / (sigma * sigma));
			}
			col *= beam_gain;

			int stripe = int(floor(FRAGCOORD.x / mask_px)) % 3;
			vec3 mask = vec3(mask_dark);
			mask[stripe] = mask_light;
			col *= mask;

			col += glow * halo(p);
			float r = clamp(dot(bent, bent) * 0.5, 0.0, 1.0);
			col *= 1.0 - vignette * pow(r, 1.5);
			out_rgb = pow(clamp(col * boost, 0.0, 1.0), vec3(1.0 / gamma_out));
		}
		COLOR = vec4(out_rgb, 1.0);
	}
}
