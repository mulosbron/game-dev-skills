shader_type canvas_item;

// Layered 6-stage tone-indexed pixel art pond water shader for Godot 4.
// All water math operates on integer tone indices (0..9) and maps to palette colors once at the end.

uniform sampler2D depth_row_tex : filter_nearest;   // R=depth/32, G=row/pond_h, B=lap_dist/16, A=water_mask
uniform sampler2D edge_flags_tex : filter_nearest;  // R=shallow, G=contact, B=near_solid, A=damp
uniform sampler2D along_tex : filter_nearest;       // R=(along + 200)/400
uniform sampler2D reflection_tex : filter_nearest;  // SubViewport output: R=(tone/10) or 1.0 if empty
uniform sampler2D ground_tex : filter_nearest;      // Background ground art for back-bank mirroring

uniform vec2 pond_tex_size = vec2(320.0, 180.0);
uniform float pond_height_px = 60.0;
uniform float loop_seconds = 5.0;
uniform float sky_row_1 = 14.0;
uniform float sky_row_2 = 28.0;

// Default 10-tone palette (replace with your game's water palette if present)
uniform vec3 palette[10] = {
    vec3(0.1137, 0.2275, 0.2667), // 0 #1d3a44
    vec3(0.1412, 0.3137, 0.3529), // 1 #24505a
    vec3(0.1804, 0.3922, 0.4078), // 2 #2e6468
    vec3(0.2471, 0.5176, 0.5176), // 3 #3f8484
    vec3(0.3647, 0.6235, 0.6510), // 4 #5d9fa6
    vec3(0.4353, 0.7020, 0.6588), // 5 #6fb3a8
    vec3(0.7686, 0.9255, 0.8863), // 6 #c4ece2
    vec3(0.3529, 0.5765, 0.5176), // 7 #5a9384 shallow
    vec3(0.1725, 0.2314, 0.2118), // 8 #2c3b36 bank mud
    vec3(0.1765, 0.3216, 0.2745)  // 9 #2d5246 bank grass
};

float phase(float t, float cycles) {
    return 6.28318530718 * cycles * t / loop_seconds;
}

float luma255(vec3 rgb) {
    return (0.3 * rgb.r + 0.59 * rgb.g + 0.11 * rgb.b) * 255.0;
}

void fragment() {
    vec2 px = floor(UV * pond_tex_size);
    vec2 uv_snap = (px + 0.5) / pond_tex_size;

    vec4 dr = texture(depth_row_tex, uv_snap);
    vec4 ef = texture(edge_flags_tex, uv_snap);

    bool is_water = dr.a > 0.5;
    bool is_damp = ef.a > 0.5;

    if (!is_water) {
        if (is_damp) {
            vec4 g = texture(ground_tex, uv_snap);
            COLOR = vec4(g.rgb * 0.82, g.a);
        } else {
            discard;
        }
    } else {
        float depth = dr.r * 32.0;
        float row = round(dr.g * pond_height_px);
        float lap_dist = round(dr.b * 16.0);
        float along = texture(along_tex, uv_snap).r * 400.0 - 200.0;

        bool is_shallow = ef.r > 0.5;
        bool is_contact = ef.g > 0.5;
        bool near_solid = ef.b > 0.5;

        float t = TIME;

        // Layer 1: Depth
        int tone = (depth > 7.0) ? 1 : 2;
        if (depth < 3.0) {
            tone = 3;
        }

        // Layer 2: Sky light on near half
        if (depth >= 3.0) {
            if (row >= sky_row_1) tone = 3;
            if (row >= sky_row_2) tone = 4;
        }

        // Layer 3: Tree reflections with whole-pixel line scroll
        float amp = (row < 3.0) ? 0.0 : ((row < 30.0) ? 1.0 : 2.0);
        float dx = round(amp * sin(px.y * 0.75 - phase(t, 2.0)));
        vec2 ref_uv = (vec2(px.x - dx, px.y) + 0.5) / pond_tex_size;
        vec4 ref_sample = texture(reflection_tex, ref_uv);
        if (ref_sample.a > 0.5 && ref_sample.r < 0.95) {
            int ref_tone = int(round(ref_sample.r * 10.0));
            tone = min(tone, ref_tone);
        }

        // Layer 4: Shore edges (shallow, lapping, solid contact)
        if (is_shallow && tone >= 3) {
            tone = 7;
        }
        float dash_val = sin(along * 0.55 - phase(t, 2.0)) + 0.6 * sin(along * 0.23 + 1.3 - phase(t, 1.0));
        float ring = (sin(phase(t, 2.0)) > 0.35) ? 3.0 : 2.0;
        if (abs(lap_dist - ring) < 0.25 && dash_val > 0.55 && tone >= 2 && !near_solid) {
            tone = 5;
        }
        if (is_contact && sin(px.x * 0.9 + px.y * 0.4 - phase(t, 2.0)) > 0.3 && tone >= 1) {
            tone = 5;
        }

        // Layer 5: Back bank mirror and faint ripples
        int k = int(row);
        if (k == 0) {
            tone = 0;
        } else if (k == 1 || k == 2 || k == 3 || k == 4 || k == 6) {
            float bdx = (k >= 4) ? round(sin(px.y * 0.45 - phase(t, 2.0))) : 0.0;
            vec2 src_uv = (vec2(px.x + bdx, px.y - float(2 * k)) + 0.5) / pond_tex_size;
            vec4 src_dr = texture(depth_row_tex, src_uv);
            if (src_dr.a < 0.5) {
                vec3 gc = texture(ground_tex, src_uv).rgb;
                float lum = luma255(gc);
                if (lum < 36.0) {
                    tone = 0;
                } else if (gc.g * 255.0 > gc.r * 255.0 + 12.0) {
                    tone = 9;
                } else {
                    tone = 8;
                }
            }
        }
        if (k >= 2 && k <= 5) {
            float w = sin(px.x * 0.6 - phase(t, 1.0) + float(k) * 1.7)
                    + 0.6 * sin(px.x * 0.23 + float(k) - phase(t, 1.0));
            if (w > 0.95 && (tone == 0 || tone == 8 || tone == 9)) {
                tone = (tone == 9) ? 0 : 1;
            }
        }

        COLOR = vec4(palette[clamp(tone, 0, 9)], 1.0);
    }
}
