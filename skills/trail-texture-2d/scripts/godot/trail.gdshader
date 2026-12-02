shader_type canvas_item;
// One frame of the trail canvas. Reads last frame's canvas (prev), shifts by scroll,
// fades by a fixed 8-bit step, and paints this frame's soft Gaussian dots on top.

uniform sampler2D prev : filter_nearest, repeat_disable;
uniform vec2 size;                  // canvas size in pixels (e.g. 160, 104)
uniform vec2 scroll;                // whole pixels the canvas moved since last frame
uniform float fade = 0.0117647;     // 3.0 / 255.0
uniform int count = 0;              // active dots this frame (max 16)
uniform vec4 dots[16];              // xy = canvas px pos, zw = (sx, sy)
uniform float peaks[16];            // center brightness, clamped to 1.0

void fragment() {
	vec2 px = floor(UV * size);
	vec2 src = px + scroll;
	float c = 0.0;
	if (src.x >= 0.0 && src.y >= 0.0 && src.x < size.x && src.y < size.y) {
		c = texture(prev, (src + 0.5) / size).r;
	}
	c = max(c - fade, 0.0);
	for (int i = 0; i < count; i++) {
		vec2 d = (px - dots[i].xy) / dots[i].zw;
		c = max(c, min(1.0, peaks[i] * exp(-dot(d, d))));
	}
	COLOR = vec4(c, c, c, 1.0);
}
