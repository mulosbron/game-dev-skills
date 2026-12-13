shader_type canvas_item;
render_mode unshaded;

uniform float progress : hint_range(0.0, 1.0) = 0.0;
uniform float pixel_size : hint_range(1.0, 32.0) = 1.0;
uniform float step_size : hint_range(1.0, 64.0) = 6.0;
uniform bool reverse = false;

void fragment() {
	float scale = max(pixel_size, 1.0);
	float segment = max(step_size, 1.0);
	vec2 bounds = 1.0 / (SCREEN_PIXEL_SIZE * scale);
	vec2 pixel = floor(FRAGCOORD.xy / scale);
	vec2 stair = floor(pixel / segment) * segment;
	float diagonal = (stair.x + stair.y + segment) / (bounds.x + bounds.y);
	bool covered = reverse ? diagonal > (1.0 - progress) : diagonal < progress;
	float opacity = progress >= 1.0 || (progress > 0.0 && covered) ? 1.0 : 0.0;
	COLOR = vec4(0.0, 0.0, 0.0, opacity);
}
