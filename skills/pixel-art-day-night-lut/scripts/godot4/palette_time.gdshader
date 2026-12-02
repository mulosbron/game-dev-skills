// Day and night through a color lookup table. palette_time.gd puts this on the sprite.
// TEXTURE holds each pixel's column in the table (in red, 0 to 255). The table has one row per time of day.
shader_type canvas_item;

uniform sampler2D lut : filter_nearest;
uniform float time_of_day = 0.0;     // 0 is row 0, 1 is row 1, 2.5 is halfway from row 2 to row 3; the last row blends back into row 0

varying vec4 tint;

void vertex() {
	tint = COLOR;                    // the sprite's modulate and self_modulate, so flashes and fades still work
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
