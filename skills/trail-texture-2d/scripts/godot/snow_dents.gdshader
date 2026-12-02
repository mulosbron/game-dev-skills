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

bool snow_at(vec2 world, vec2 ground_size) {
	vec2 uv = (world - ground_origin + 0.5) / ground_size;
	if (uv.x < 0.0 || uv.y < 0.0 || uv.x > 1.0 || uv.y > 1.0) {
		return false;
	}
	vec4 col = texture(TEXTURE, uv);
	return col.a > 0.5 && distance(col.rgb, snow_key) < snow_tolerance;
}

bool dent(vec2 world, int level, vec2 ground_size) {
	// Half a level of margin prevents 8-bit rounding flips between renderers
	return canvas_at(world) * 255.0 > float(level) - 0.5 && snow_at(world, ground_size);
}

void fragment() {
	vec2 ground_size = vec2(textureSize(TEXTURE, 0));
	vec2 world = ground_origin + floor(UV * ground_size);
	vec2 up = world - vec2(0.0, 1.0);
	bool d1 = dent(world, shallow, ground_size);
	bool d2 = dent(world, deep, ground_size);
	bool up1 = dent(up, shallow, ground_size);
	bool up2 = dent(up, deep, ground_size);
	bool left1 = dent(world - vec2(1.0, 0.0), shallow, ground_size);

	COLOR = texture(TEXTURE, UV);
	if (d1) {
		COLOR.rgb = d2 ? inside_deep : inside;
		if (!up1) {
			COLOR.rgb = wall;
		} else if (!left1) {
			COLOR.rgb = inside_deep;
		}
		if (d2 && !up2 && up1) {
			COLOR.rgb = wall;
		}
	} else if (up1 && snow_at(world, ground_size)) {
		COLOR.rgb = lip;
	}
}
