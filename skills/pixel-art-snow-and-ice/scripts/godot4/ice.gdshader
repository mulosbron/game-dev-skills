shader_type canvas_item;
render_mode unshaded;

// Store a still water image on the sprite and the packed shoreline map here.
uniform sampler2D ice_map : filter_nearest, repeat_disable;
uniform float freeze : hint_range(0.0, 1.0) = 0.0;
uniform int snow_stage : hint_range(0, 3) = 0;

const vec3 COLORS[5] = {
	vec3(66.0, 98.0, 128.0) / 255.0,
	vec3(104.0, 144.0, 172.0) / 255.0,
	vec3(146.0, 186.0, 206.0) / 255.0,
	vec3(190.0, 220.0, 233.0) / 255.0,
	vec3(234.0, 246.0, 251.0) / 255.0
};

varying vec4 tint;

void vertex() {
	tint = COLOR;
}

void fragment() {
	vec4 still_water = texture(TEXTURE, UV);
	ivec3 data = ivec3(round(texture(ice_map, UV).rgb * 255.0));
	float shore = float(data.r - 1) / 254.0;
	vec3 rgb = still_water.rgb;
	if (data.r > 0 && freeze > 0.0 && shore <= freeze) {
		int tone = data.g & 7;
		int drift = (data.g >> 3) & 3;
		bool glare = (data.g & 32) != 0;
		bool snowed = drift > 0 && drift <= snow_stage;
		if (glare || snowed) {
			tone++;
		}
		if (freeze < 0.999 && freeze - shore <= 0.04) {
			tone = 4;
		}
		float crack_threshold = float(data.b - 1) / 254.0;
		if (data.b > 0 && freeze > 0.8 && (freeze - 0.8) / 0.2 >= crack_threshold) {
			tone = 0;
		}
		rgb = COLORS[clamp(tone, 0, 4)];
	}
	COLOR = vec4(rgb, still_water.a) * tint;
}
