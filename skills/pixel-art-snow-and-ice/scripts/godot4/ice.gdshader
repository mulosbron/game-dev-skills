shader_type canvas_item;
// Ice layer over a STILL copy of the water.
// ice_map (baked by snow_bake.gd or tools/snow_ice_baker.py):
//   R = normalized jittered shore distance in 1..255 (0 = non-water)
//   G = bit-packed: bits 0..2 = ice tone (0..4), bits 3..4 = snow stage (0..3), bit 5 = glare (0/1)
//   B = crack progress threshold 1..255 (0 = no crack)

uniform sampler2D ice_map : filter_nearest;
uniform float freeze = 0.0;      // 0 = open water, 1 = fully frozen
uniform int snow_stage = 0;      // 0..3 snow drifts on ice
uniform vec3 ice_tones[5];       // #426280, #6890ac, #92bace, #bedce9, #eaf6fb

void fragment() {
	vec4 base = texture(TEXTURE, UV);
	vec4 m = texture(ice_map, UV);
	int r_byte = int(round(m.r * 255.0));
	if (freeze <= 0.0 || r_byte == 0) {
		COLOR = vec4(base.rgb, 0.0);
		return;
	}

	float norm_dj = float(r_byte - 1) / 254.0;
	if (norm_dj > freeze) {
		COLOR = vec4(base.rgb, 0.0);
		return;
	}

	int g_byte = int(round(m.g * 255.0));
	int tone_idx = clamp(g_byte & 7, 0, 4);
	int drift_st = (g_byte >> 3) & 3;
	bool is_glare = ((g_byte >> 5) & 1) == 1;
	int crack_byte = int(round(m.b * 255.0));

	vec3 col = ice_tones[tone_idx];

	if (is_glare) {
		col = ice_tones[min(tone_idx + 1, 4)];
	}
	if (drift_st > 0 && drift_st <= snow_stage) {
		col = ice_tones[min(tone_idx + 1, 4)];
	}
	// Advancing light rim where ice meets open water
	if (freeze < 0.999 && (freeze - norm_dj) <= 0.04) {
		col = ice_tones[4];
	}
	// Procedural cracks draw over the last 20% of freeze
	if (freeze > 0.8 && crack_byte > 0) {
		float crack_t = (freeze - 0.8) / 0.2;
		float crack_norm = float(crack_byte - 1) / 254.0;
		if (crack_t >= crack_norm) {
			col = ice_tones[0];
		}
	}

	COLOR = vec4(col, base.a);
}
