shader_type canvas_item;
render_mode unshaded;

uniform float progress : hint_range(0.0, 1.0) = 0.0;
uniform float pixel_size : hint_range(1.0, 32.0) = 1.0;
uniform vec2 center = vec2(0.5);

void fragment() {
	float scale = max(pixel_size, 1.0);
	vec2 bounds = 1.0 / (SCREEN_PIXEL_SIZE * scale);
	vec2 origin = clamp(center, vec2(0.0), vec2(1.0)) * bounds;
	vec2 opposing_corner = max(origin, bounds - origin);
	vec2 point = floor(FRAGCOORD.xy / scale) + 0.5;
	float radius = length(opposing_corner) * (1.0 - progress);
	bool obscured = progress >= 1.0 || distance(point, origin) > radius;
	COLOR = vec4(0.0, 0.0, 0.0, obscured ? 1.0 : 0.0);
}
