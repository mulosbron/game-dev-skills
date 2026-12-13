shader_type canvas_item;
render_mode unshaded;

uniform sampler2D snow_map : filter_nearest, repeat_disable;
uniform int snow_stage : hint_range(0, 4) = 0;
uniform float cool_amount : hint_range(0.0, 1.0) = 0.0;

const vec3 COLORS[5] = {
	vec3(84.0, 96.0, 136.0) / 255.0,
	vec3(128.0, 144.0, 186.0) / 255.0,
	vec3(184.0, 198.0, 228.0) / 255.0,
	vec3(226.0, 233.0, 247.0) / 255.0,
	vec3(248.0, 250.0, 255.0) / 255.0
};

varying vec4 tint;

void vertex() {
	tint = COLOR;
}

void fragment() {
	vec4 original = texture(TEXTURE, UV);
	vec2 packed_data = texture(snow_map, UV).rg * 255.0;
	int arrival_stage = int(round(packed_data.r));
	int tone = clamp(int(round(packed_data.g)), 0, 4);
	float grey = dot(original.rgb, vec3(0.30, 0.59, 0.11));
	vec3 shift = vec3(-0.12, -0.05, 0.10) * cool_amount;
	vec3 cooled = mix(original.rgb, vec3(grey), cool_amount * 0.35) * (1.0 + shift);
	vec3 rgb = arrival_stage > 0 && arrival_stage <= snow_stage ? COLORS[tone] : cooled;
	COLOR = vec4(rgb, original.a) * tint;
}
