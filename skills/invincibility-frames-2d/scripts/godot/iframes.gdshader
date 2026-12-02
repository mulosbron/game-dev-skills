// The i-frame looks that change pixels. iframes.gd puts this on the sprite during the window and sets the uniforms.
shader_type canvas_item;

uniform int mode = 0;                 // 0 off, 1 tint, 2 fill, 3 ring outside the shape
uniform vec4 color = vec4(1.0);
uniform float amount = 0.6;           // how far the tint goes toward color
uniform float outline_level = 60.0;   // pixels this dark (of 255) are the outline and keep their colour
uniform int ring = 1;                 // ring distance in px
uniform vec2 center;                  // middle of the sprite, in its own pixels
uniform vec2 flip = vec2(1.0);        // -1 on a flipped axis
varying vec4 modulate;

void vertex() {
	modulate = COLOR;
	if (mode == 3) {                  // grow the quad so the ring has room outside the sprite
		vec2 dir = sign(VERTEX - center);
		VERTEX += dir * float(ring);
		UV += dir * flip * float(ring) * TEXTURE_PIXEL_SIZE;
	}
}

// True for UVs inside this frame of the texture (the grown quad reaches past it). Flipped frames have a negative size.
bool inside(vec2 uv, vec4 frame) {
	return all(greaterThanEqual(uv, frame.xy)) && all(lessThan(uv, frame.xy + abs(frame.zw)));
}

void fragment() {
	vec4 c = texture(TEXTURE, UV);
	c.a *= float(inside(UV, REGION_RECT));
	bool outline = dot(c.rgb, vec3(0.3, 0.59, 0.11)) * 255.0 <= outline_level + 0.01;
	if (mode == 1 && c.a > 0.0 && !outline) {
		c.rgb = mix(c.rgb, color.rgb, amount);
	} else if (mode == 2 && c.a > 0.0) {
		c.rgb = color.rgb;
	} else if (mode == 3 && c.a == 0.0) {
		// nearest opaque texel, counting steps left, right, up and down
		int nearest = ring + 1;
		for (int dy = -ring; dy <= ring; dy++) {
			int reach = ring - abs(dy);
			for (int dx = -reach; dx <= reach; dx++) {
				vec2 uv = UV + vec2(float(dx), float(dy)) * TEXTURE_PIXEL_SIZE;
				if (inside(uv, REGION_RECT) && texture(TEXTURE, uv).a > 0.0) {
					nearest = min(nearest, abs(dx) + abs(dy));
				}
			}
		}
		if (nearest == ring) {
			c = color;
		}
	}
	COLOR = c * modulate;
}
