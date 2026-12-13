// Silhouette ghost: every texel at least half opaque becomes one flat color.
// Use on the copy of the character that the occluder clips (clip_children).
shader_type canvas_item;

uniform vec4 color : source_color = vec4(1.0);

void fragment() {
	float a = texture(TEXTURE, UV).a;
	COLOR = a >= 0.5 ? color : vec4(0.0);
}
