shader_type canvas_item;
// Reads the shared trail canvas and renders top-left lit snow footprints.

uniform sampler2D trail : filter_nearest, repeat_disable;
uniform vec2 trail_origin = vec2(0.0);
uniform vec2 trail_size = vec2(160.0, 104.0);
uniform vec2 ground_origin = vec2(0.0);

uniform int shallow = 90;
uniform int deep = 166;

// No source_color hint so hex colors match raw pixel art values directly
uniform vec3 inside = vec3(0.729, 0.816, 0.957);       // #bad0f4
uniform vec3 inside_deep = vec3(0.573, 0.675, 0.878);  // #92ace0
uniform vec3 wall = vec3(0.392, 0.486, 0.729);         // #647cba
uniform vec3 lip = vec3(0.980, 0.992, 1.000);          // #fafdff

// Optional: snow base color check (replace with a mask texture if preferred)
uniform vec3 snow_key = vec3(0.875, 0.945, 1.000);     // #dff1ff
uniform float snow_tolerance = 0.15;

float canvas_at(vec2 world) {
	vec2 p = world - trail_origin;
	if (p.x < 0.0 || p.y < 0.0 || p.x >= trail_size.x || p.y >= trail_size.y) {
		return 0.0;
	}
	return texture(trail, (p + 0.5) / trail_size).r;
}


varying vec2 world_pos;

void vertex() {
	world_pos = (MODEL_MATRIX * vec4(VERTEX, 0.0, 1.0)).xy;
}

// A game pixel is part of a footprint when the trail is strong enough there
// and the ground under it is snow. Props and paths keep their own pixels.
// `ground` is the sprite's own colour under `world`; TEXTURE is sampled by the caller,
// because Godot does not accept the built-in sampler as a function argument everywhere.
bool pressed(vec2 world, vec4 ground, vec2 uv, int level) {
	// Half a level of slack so 8-bit rounding does not differ between GPUs.
	if (canvas_at(world) * 255.0 <= float(level) - 0.5) {
		return false;
	}
	if (any(lessThan(uv, vec2(0.0))) || any(greaterThanEqual(uv, vec2(1.0)))) {
		return false;
	}
	return ground.a > 0.5 && distance(ground.rgb, snow_key) < snow_tolerance;
}

void fragment() {
	vec2 size = 1.0 / TEXTURE_PIXEL_SIZE;
	vec2 cell = floor(world_pos) + 0.5;
	vec4 col = texture(TEXTURE, UV);
	vec2 uv_here = (cell - ground_origin) / size;
	vec2 uv_up = uv_here - vec2(0.0, 1.0) / size;
	vec2 uv_left = uv_here - vec2(1.0, 0.0) / size;
	vec4 ground_here = texture(TEXTURE, uv_here);
	bool here = pressed(cell, ground_here, uv_here, shallow);
	bool above = pressed(cell - vec2(0.0, 1.0), texture(TEXTURE, uv_up), uv_up, shallow);
	if (here) {
		// Light comes from the top left: the top and left edges are in shadow.
		if (!above) {
			col.rgb = wall;
		} else if (!pressed(cell - vec2(1.0, 0.0), texture(TEXTURE, uv_left), uv_left, shallow)
				|| pressed(cell, ground_here, uv_here, deep)) {
			col.rgb = inside_deep;
		} else {
			col.rgb = inside;
		}
	} else if (above && col.a > 0.5 && distance(col.rgb, snow_key) < snow_tolerance) {
		// The far rim faces the light.
		col.rgb = lip;
	}
	COLOR = col;
}
