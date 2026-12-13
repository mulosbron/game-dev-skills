shader_type canvas_item;
render_mode unshaded;

uniform sampler2D frame_tex : hint_screen_texture, filter_nearest, repeat_disable;
uniform float progress : hint_range(0.0, 1.0) = 0.0;
uniform float pixel_size : hint_range(1.0, 32.0) = 1.0;

void fragment() {
	float level = floor(progress * 6.0);
	vec4 output_color = vec4(0.0, 0.0, 0.0, 1.0);
	if (progress <= 0.0) {
		output_color.a = 0.0;
	} else if (level < 5.0) {
		float scale = max(pixel_size, 1.0);
		float block_width = exp2(level);
		vec2 pixel = floor(FRAGCOORD.xy / scale);
		vec2 midpoint = floor(pixel / block_width) * block_width + floor(block_width * 0.5);
		vec2 last_pixel = 1.0 / (SCREEN_PIXEL_SIZE * scale) - 1.0;
		vec2 source = (min(midpoint, last_pixel) + 0.5) * scale * SCREEN_PIXEL_SIZE;
		output_color.rgb = texture(frame_tex, source).rgb;
	}
	COLOR = output_color;
}
