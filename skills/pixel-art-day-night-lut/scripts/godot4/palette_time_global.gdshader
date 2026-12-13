shader_type canvas_item;
render_mode unshaded;

uniform sampler2D palette_lut : filter_nearest, repeat_disable;
global uniform float time_of_day;

varying vec4 sprite_tint;

void vertex() {
	sprite_tint = COLOR;
}

void fragment() {
	vec4 index_pixel = texture(TEXTURE, UV);
	ivec2 dimensions = textureSize(palette_lut, 0);
	int columns = max(dimensions.x, 1);
	int rows = max(dimensions.y, 1);
	int column = clamp(int(round(index_pixel.r * 255.0)), 0, columns - 1);
	float row_position = mod(time_of_day, float(rows));
	int row = int(row_position);
	vec3 current = texelFetch(palette_lut, ivec2(column, row), 0).rgb;
	vec3 next = texelFetch(palette_lut, ivec2(column, (row + 1) % rows), 0).rgb;
	COLOR = vec4(mix(current, next, fract(row_position)), index_pixel.a) * sprite_tint;
}
