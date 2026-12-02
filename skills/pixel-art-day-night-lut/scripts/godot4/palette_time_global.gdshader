// Global-uniform variant of palette_time.gdshader.
// Register `time_of_day` (float, default 0.0) in Project Settings -> Globals -> Shader Globals
// so a single clock drives every affected sprite, tilemap, and layer simultaneously.
shader_type canvas_item;

uniform sampler2D lut : filter_nearest;
global uniform float time_of_day;

varying vec4 tint;

void vertex() {
	tint = COLOR;
}

void fragment() {
	vec4 index = texture(TEXTURE, UV);
	int column = int(round(index.r * 255.0));
	int rows = textureSize(lut, 0).y;
	float t = mod(time_of_day, float(rows));
	int a = int(floor(t));
	int b = (a + 1) % rows;
	vec3 from = texelFetch(lut, ivec2(column, a), 0).rgb;
	vec3 to = texelFetch(lut, ivec2(column, b), 0).rgb;
	COLOR = vec4(mix(from, to, t - float(a)), index.a) * tint;
}
