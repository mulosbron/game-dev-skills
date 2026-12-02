shader_type canvas_item;
// Diagonal wipe: a black edge sweeps from the top left corner in stairs of step_size game pixels.
uniform float progress : hint_range(0.0, 1.0) = 0.0;
uniform float pixel_size = 1.0;
uniform float step_size = 6.0;
uniform bool reverse = false;   // true while the next room comes in, so the black leaves the way it came

void fragment() {
	vec2 size = 1.0 / SCREEN_PIXEL_SIZE / pixel_size;
	vec2 p = floor(floor(FRAGCOORD.xy / pixel_size) / step_size) * step_size;
	float w = (p.x + p.y + step_size) / (size.x + size.y);         // 0 to 1, top left to bottom right
	bool covered = reverse ? w > 1.0 - progress : w < progress;
	COLOR = vec4(0.0, 0.0, 0.0, covered ? 1.0 : 0.0);
}
