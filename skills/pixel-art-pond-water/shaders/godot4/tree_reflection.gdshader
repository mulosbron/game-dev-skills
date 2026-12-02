shader_type canvas_item;

// Attach to flipped + squashed (scale.y = -0.55) tree/bush sprites rendered inside
// the reflection SubViewport. Encodes quantized reflection tone (0, 1, or 2) into R.

uniform float dark_cut = 64.0;          // 15th percentile luminance of all tree/bush pixels
uniform float mid_luma_cut = 110.0;     // Threshold between tone 1 and tone 2

void fragment() {
    vec4 tex = texture(TEXTURE, UV);
    if (tex.a < 0.5) {
        discard;
    }
    float lum = (0.3 * tex.r + 0.59 * tex.g + 0.11 * tex.b) * 255.0;
    float encoded_tone = (lum < dark_cut) ? 0.0 : ((lum < mid_luma_cut) ? 0.1 : 0.2);
    COLOR = vec4(encoded_tone, 0.0, 0.0, 1.0);
}
